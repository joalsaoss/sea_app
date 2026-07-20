"""
database.py — Esquema SQLite y operaciones CRUD para el SEA.
"""

import sqlite3
import os
import pandas as pd
from pathlib import Path

DB_PATH = Path(__file__).parent / "sea.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.executescript("""
    CREATE TABLE IF NOT EXISTS periodo (
        id_periodo   INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo       TEXT UNIQUE NOT NULL,
        anio         INTEGER,
        semestre     INTEGER CHECK (semestre IN (1,2)),
        fecha_inicio TEXT,
        fecha_cierre TEXT,
        activo       INTEGER DEFAULT 0
    );

    CREATE TABLE IF NOT EXISTS dimension (
        id_dim        INTEGER PRIMARY KEY AUTOINCREMENT,
        tercio        INTEGER CHECK (tercio IN (1,2,3)),
        nombre_dim    TEXT,
        comp_icfes    TEXT,
        descripcion   TEXT
    );

    CREATE TABLE IF NOT EXISTS espacio_academico (
        id_espacio      INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre          TEXT NOT NULL,
        semestre        INTEGER,
        tercio          INTEGER,
        comp_icfes_base TEXT,
        creditos        INTEGER DEFAULT 3
    );

    CREATE TABLE IF NOT EXISTS resultado_aprendizaje (
        id_ra             INTEGER PRIMARY KEY AUTOINCREMENT,
        id_espacio        INTEGER REFERENCES espacio_academico(id_espacio),
        descripcion_ra    TEXT,
        id_dimension      INTEGER REFERENCES dimension(id_dim),
        comp_icfes_asoc   TEXT
    );

    CREATE TABLE IF NOT EXISTS docente (
        id_docente INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre     TEXT NOT NULL,
        email      TEXT
    );

    CREATE TABLE IF NOT EXISTS estudiante (
        id_estudiante   INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre          TEXT NOT NULL,
        documento       TEXT UNIQUE,
        programa        TEXT DEFAULT 'Ingeniería Electrónica',
        cohorte_ingreso TEXT
    );

    CREATE TABLE IF NOT EXISTS icfes_estudiante (
        id_icfes        INTEGER PRIMARY KEY AUTOINCREMENT,
        id_estudiante   INTEGER UNIQUE REFERENCES estudiante(id_estudiante),
        puntaje_mat     REAL,
        puntaje_lect    REAL,
        puntaje_cien    REAL,
        puntaje_ing     REAL,
        puntaje_soc     REAL,
        pond_mat        REAL,
        pond_lect       REAL,
        pond_cien       REAL
    );

    CREATE TABLE IF NOT EXISTS planilla_control (
        id_planilla      INTEGER PRIMARY KEY AUTOINCREMENT,
        id_espacio       INTEGER REFERENCES espacio_academico(id_espacio),
        id_periodo       INTEGER REFERENCES periodo(id_periodo),
        id_docente       INTEGER REFERENCES docente(id_docente),
        nombre_archivo   TEXT,
        fecha_generacion TEXT,
        fecha_retorno    TEXT,
        estado           TEXT DEFAULT 'generada'
                         CHECK (estado IN ('generada','devuelta','consolidada','error'))
    );

    CREATE TABLE IF NOT EXISTS evaluacion_hito (
        id_eval       INTEGER PRIMARY KEY AUTOINCREMENT,
        id_estudiante INTEGER REFERENCES estudiante(id_estudiante),
        id_ra         INTEGER REFERENCES resultado_aprendizaje(id_ra),
        id_periodo    INTEGER REFERENCES periodo(id_periodo),
        id_planilla   INTEGER REFERENCES planilla_control(id_planilla),
        h1            REAL CHECK (h1 IN (1.5, 3.5, 5.0)),
        h2            REAL CHECK (h2 IN (1.5, 3.5, 5.0)),
        h3            REAL CHECK (h3 IN (1.5, 3.5, 5.0)),
        vaa           REAL,
        observacion   TEXT,
        fecha_registro TEXT,
        UNIQUE (id_estudiante, id_ra, id_periodo)
    );

    CREATE TABLE IF NOT EXISTS rol_estudiante (
        id_rol              INTEGER PRIMARY KEY AUTOINCREMENT,
        id_estudiante       INTEGER REFERENCES estudiante(id_estudiante),
        id_periodo          INTEGER REFERENCES periodo(id_periodo),
        rol                 TEXT CHECK (rol IN ('regular','monitor','inv_junior')),
        criterio_asignacion TEXT,
        UNIQUE (id_estudiante, id_periodo)
    );
    """)

    conn.commit()
    conn.close()


# ── Queries de lectura ──────────────────────────────────────────────────────

def q(sql: str, params=()) -> pd.DataFrame:
    conn = get_conn()
    df = pd.read_sql_query(sql, conn, params=params)
    conn.close()
    return df


def get_periodos() -> pd.DataFrame:
    return q("SELECT * FROM periodo ORDER BY anio DESC, semestre DESC")


def get_periodo_activo() -> dict | None:
    df = q("SELECT * FROM periodo WHERE activo=1 LIMIT 1")
    return df.iloc[0].to_dict() if not df.empty else None


def get_espacios() -> pd.DataFrame:
    return q("""
        SELECT e.*, COUNT(r.id_ra) as n_ras
        FROM espacio_academico e
        LEFT JOIN resultado_aprendizaje r ON r.id_espacio = e.id_espacio
        GROUP BY e.id_espacio
        ORDER BY e.semestre, e.nombre
    """)


def get_ras(id_espacio: int | None = None) -> pd.DataFrame:
    if id_espacio:
        return q("""
            SELECT r.*, e.nombre as espacio, d.nombre_dim as dimension
            FROM resultado_aprendizaje r
            JOIN espacio_academico e ON e.id_espacio = r.id_espacio
            LEFT JOIN dimension d ON d.id_dim = r.id_dimension
            WHERE r.id_espacio = ?
            ORDER BY r.id_ra
        """, (id_espacio,))
    return q("""
        SELECT r.*, e.nombre as espacio, d.nombre_dim as dimension
        FROM resultado_aprendizaje r
        JOIN espacio_academico e ON e.id_espacio = r.id_espacio
        LEFT JOIN dimension d ON d.id_dim = r.id_dimension
        ORDER BY e.semestre, r.id_ra
    """)


def get_estudiantes() -> pd.DataFrame:
    return q("""
        SELECT e.*, i.puntaje_mat, i.puntaje_lect, i.puntaje_cien,
               i.pond_mat, i.pond_lect, i.pond_cien
        FROM estudiante e
        LEFT JOIN icfes_estudiante i ON i.id_estudiante = e.id_estudiante
        ORDER BY e.nombre
    """)


def get_evaluaciones(id_periodo: int) -> pd.DataFrame:
    return q("""
        SELECT ev.*,
               est.nombre as estudiante,
               est.documento,
               r.descripcion_ra,
               e.nombre as espacio,
               e.semestre,
               e.tercio,
               d.nombre_dim as dimension
        FROM evaluacion_hito ev
        JOIN estudiante est ON est.id_estudiante = ev.id_estudiante
        JOIN resultado_aprendizaje r ON r.id_ra = ev.id_ra
        JOIN espacio_academico e ON e.id_espacio = r.id_espacio
        LEFT JOIN dimension d ON d.id_dim = r.id_dimension
        WHERE ev.id_periodo = ?
        ORDER BY est.nombre, e.semestre, r.id_ra
    """, (id_periodo,))


def get_kpis(id_periodo: int) -> dict:
    df = get_evaluaciones(id_periodo)
    if df.empty:
        return {"vaa_prom": 0, "n_estudiantes": 0, "pct_logrado": 0, "pct_refuerzo": 0, "total_eval": 0}
    vaa = df["vaa"].dropna()
    n_est = df["id_estudiante"].nunique()
    return {
        "vaa_prom": round(vaa.mean(), 2),
        "n_estudiantes": n_est,
        "pct_logrado": round((vaa >= 4.5).mean() * 100, 1),
        "pct_refuerzo": round((vaa < 3.0).mean() * 100, 1),
        "total_eval": len(df),
    }


def get_docentes() -> pd.DataFrame:
    return q("SELECT * FROM docente ORDER BY nombre")


def get_planillas(id_periodo: int | None = None) -> pd.DataFrame:
    sql = """
        SELECT p.*, e.nombre as espacio, d.nombre as docente,
               per.codigo as periodo
        FROM planilla_control p
        JOIN espacio_academico e ON e.id_espacio = p.id_espacio
        LEFT JOIN docente d ON d.id_docente = p.id_docente
        JOIN periodo per ON per.id_periodo = p.id_periodo
    """
    if id_periodo:
        sql += " WHERE p.id_periodo = ?"
        return q(sql + " ORDER BY p.fecha_generacion DESC", (id_periodo,))
    return q(sql + " ORDER BY p.fecha_generacion DESC")


def get_resumen_por_espacio(id_periodo: int) -> pd.DataFrame:
    return q("""
        SELECT e.nombre as espacio, e.semestre, e.tercio,
               COUNT(DISTINCT ev.id_estudiante) as n_estudiantes,
               ROUND(AVG(ev.vaa), 2) as vaa_prom,
               ROUND(100.0 * SUM(CASE WHEN ev.vaa >= 4.5 THEN 1 ELSE 0 END) / COUNT(*), 1) as pct_logrado,
               ROUND(100.0 * SUM(CASE WHEN ev.vaa < 3.0 THEN 1 ELSE 0 END) / COUNT(*), 1) as pct_refuerzo
        FROM evaluacion_hito ev
        JOIN resultado_aprendizaje r ON r.id_ra = ev.id_ra
        JOIN espacio_academico e ON e.id_espacio = r.id_espacio
        WHERE ev.id_periodo = ?
        GROUP BY e.id_espacio
        ORDER BY vaa_prom DESC
    """, (id_periodo,))


def get_resumen_por_estudiante(id_periodo: int) -> pd.DataFrame:
    df = q("""
        SELECT ev.id_estudiante,
               est.nombre as estudiante,
               est.documento,
               ROUND(AVG(ev.vaa), 2) as vaa_prom,
               ROUND(100.0 * SUM(CASE WHEN ev.vaa >= 4.5 THEN 1 ELSE 0 END) / COUNT(*), 1) as pct_logrado,
               ROUND(100.0 * SUM(CASE WHEN ev.vaa < 3.0 THEN 1 ELSE 0 END) / COUNT(*), 1) as pct_refuerzo,
               SUM(CASE WHEN ev.h2 < ev.h1 THEN 1 ELSE 0 END) as regresiones,
               i.puntaje_mat
        FROM evaluacion_hito ev
        JOIN estudiante est ON est.id_estudiante = ev.id_estudiante
        LEFT JOIN icfes_estudiante i ON i.id_estudiante = ev.id_estudiante
        WHERE ev.id_periodo = ?
        GROUP BY ev.id_estudiante
        ORDER BY vaa_prom DESC
    """, (id_periodo,))

    if df.empty:
        return df

    # Brecha = VAA_prom - ICFES_mat_ponderado (escala aproximada 1.5-5.0)
    # ICFES mat en escala 0-100 → normalizar a 1.5-5.0: val = 1.5 + (puntaje/100)*3.5
    df["icfes_norm"] = df["puntaje_mat"].apply(
        lambda x: round(1.5 + (x / 100.0) * 3.5, 2) if pd.notna(x) else None
    )
    df["brecha"] = df.apply(
        lambda r: round(r["vaa_prom"] - r["icfes_norm"], 2)
        if pd.notna(r["icfes_norm"]) else None,
        axis=1,
    )

    def semaforo(b):
        if b is None:
            return "Sin ICFES"
        if b > 1.0:
            return "Verde"
        if b >= 0:
            return "Amarillo"
        if b >= -1.5:
            return "Naranja"
        return "Rojo"

    df["semaforo_brecha"] = df["brecha"].apply(semaforo)

    def estado(row):
        if row["regresiones"] >= 3:
            return "Alerta"
        if row["vaa_prom"] >= 3.7:
            return "Monitor"
        return "Regular"

    df["estado"] = df.apply(estado, axis=1)
    return df


def get_progresion_hitos(id_periodo: int) -> pd.DataFrame:
    return q("""
        SELECT
            SUM(CASE WHEN h1=1.5 THEN 1 ELSE 0 END) as h1_rec,
            SUM(CASE WHEN h1=3.5 THEN 1 ELSE 0 END) as h1_com,
            SUM(CASE WHEN h1=5.0 THEN 1 ELSE 0 END) as h1_log,
            SUM(CASE WHEN h2=1.5 THEN 1 ELSE 0 END) as h2_rec,
            SUM(CASE WHEN h2=3.5 THEN 1 ELSE 0 END) as h2_com,
            SUM(CASE WHEN h2=5.0 THEN 1 ELSE 0 END) as h2_log,
            SUM(CASE WHEN h3=1.5 THEN 1 ELSE 0 END) as h3_rec,
            SUM(CASE WHEN h3=3.5 THEN 1 ELSE 0 END) as h3_com,
            SUM(CASE WHEN h3=5.0 THEN 1 ELSE 0 END) as h3_log
        FROM evaluacion_hito
        WHERE id_periodo = ?
    """, (id_periodo,))


def get_regresion_cognitiva(id_periodo: int) -> pd.DataFrame:
    return q("""
        SELECT
            SUM(CASE WHEN h2 > h1 THEN 1 ELSE 0 END) as progreso,
            SUM(CASE WHEN h2 = h1 THEN 1 ELSE 0 END) as estancamiento,
            SUM(CASE WHEN h2 < h1 THEN 1 ELSE 0 END) as regresion
        FROM evaluacion_hito
        WHERE id_periodo = ?
    """, (id_periodo,))


# ── Escritura ───────────────────────────────────────────────────────────────

def upsert_evaluacion(id_estudiante, id_ra, id_periodo, h1, h2, h3,
                       id_planilla=None, observacion=None):
    from calculations import calc_vaa
    vaa = calc_vaa(h1, h2, h3)
    from datetime import date
    fecha = str(date.today())
    conn = get_conn()
    conn.execute("""
        INSERT INTO evaluacion_hito
            (id_estudiante, id_ra, id_periodo, id_planilla, h1, h2, h3, vaa, observacion, fecha_registro)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id_estudiante, id_ra, id_periodo) DO UPDATE SET
            h1=excluded.h1, h2=excluded.h2, h3=excluded.h3,
            vaa=excluded.vaa, observacion=excluded.observacion,
            fecha_registro=excluded.fecha_registro
    """, (id_estudiante, id_ra, id_periodo, id_planilla, h1, h2, h3, vaa, observacion, fecha))
    conn.commit()
    conn.close()


def delete_evaluacion(id_eval: int):
    conn = get_conn()
    conn.execute("DELETE FROM evaluacion_hito WHERE id_eval=?", (id_eval,))
    conn.commit()
    conn.close()


def insert_estudiante(nombre, documento, cohorte, mat=None, lect=None, cien=None):
    conn = get_conn()
    try:
        c = conn.execute(
            "INSERT INTO estudiante (nombre, documento, cohorte_ingreso) VALUES (?,?,?)",
            (nombre, documento, cohorte)
        )
        id_est = c.lastrowid
        if any(v is not None for v in (mat, lect, cien)):
            pond_mat  = round(1.5 + (mat  / 100.0) * 3.5, 2) if mat  else None
            pond_lect = round(1.5 + (lect / 100.0) * 3.5, 2) if lect else None
            pond_cien = round(1.5 + (cien / 100.0) * 3.5, 2) if cien else None
            conn.execute("""
                INSERT INTO icfes_estudiante
                    (id_estudiante, puntaje_mat, puntaje_lect, puntaje_cien,
                     pond_mat, pond_lect, pond_cien)
                VALUES (?,?,?,?,?,?,?)
            """, (id_est, mat, lect, cien, pond_mat, pond_lect, pond_cien))
        conn.commit()
        return id_est
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def update_icfes(id_estudiante, mat, lect, cien):
    pond_mat  = round(1.5 + (mat  / 100.0) * 3.5, 2) if mat  else None
    pond_lect = round(1.5 + (lect / 100.0) * 3.5, 2) if lect else None
    pond_cien = round(1.5 + (cien / 100.0) * 3.5, 2) if cien else None
    conn = get_conn()
    conn.execute("""
        INSERT INTO icfes_estudiante
            (id_estudiante, puntaje_mat, puntaje_lect, puntaje_cien,
             pond_mat, pond_lect, pond_cien)
        VALUES (?,?,?,?,?,?,?)
        ON CONFLICT(id_estudiante) DO UPDATE SET
            puntaje_mat=excluded.puntaje_mat,
            puntaje_lect=excluded.puntaje_lect,
            puntaje_cien=excluded.puntaje_cien,
            pond_mat=excluded.pond_mat,
            pond_lect=excluded.pond_lect,
            pond_cien=excluded.pond_cien
    """, (id_estudiante, mat, lect, cien, pond_mat, pond_lect, pond_cien))
    conn.commit()
    conn.close()


def set_periodo_activo(id_periodo: int):
    conn = get_conn()
    conn.execute("UPDATE periodo SET activo=0")
    conn.execute("UPDATE periodo SET activo=1 WHERE id_periodo=?", (id_periodo,))
    conn.commit()
    conn.close()


def insert_planilla(id_espacio, id_periodo, id_docente, nombre_archivo):
    from datetime import date
    conn = get_conn()
    c = conn.execute("""
        INSERT INTO planilla_control
            (id_espacio, id_periodo, id_docente, nombre_archivo, fecha_generacion, estado)
        VALUES (?,?,?,?,?,?)
    """, (id_espacio, id_periodo, id_docente, nombre_archivo, str(date.today()), "generada"))
    pid = c.lastrowid
    conn.commit()
    conn.close()
    return pid


def update_planilla_estado(id_planilla, estado, fecha_retorno=None):
    conn = get_conn()
    if fecha_retorno:
        conn.execute(
            "UPDATE planilla_control SET estado=?, fecha_retorno=? WHERE id_planilla=?",
            (estado, fecha_retorno, id_planilla)
        )
    else:
        conn.execute(
            "UPDATE planilla_control SET estado=? WHERE id_planilla=?",
            (estado, id_planilla)
        )
    conn.commit()
    conn.close()


def db_is_seeded() -> bool:
    df = q("SELECT COUNT(*) as n FROM estudiante")
    return int(df["n"].iloc[0]) > 0
