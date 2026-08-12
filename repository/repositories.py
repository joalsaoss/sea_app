"""
repositories.py — Capa de acceso a datos. ÚNICO punto que ejecuta SQL de negocio.
Aplica el filtrado por rol (capa 3 del RBAC) en las consultas.
Devuelve datos (listas de dict); no contiene lógica de negocio ni de presentación.
"""
from __future__ import annotations
import pandas as pd

from repository.db import get_conn
from security.rbac import UsuarioSesion, filtro_por_rol
from security import auth as _auth  # para autenticación
from domain import calculations as calc


# ── Autenticación ────────────────────────────────────────────────────────
def autenticar(correo: str, clave: str) -> UsuarioSesion | None:
    conn = get_conn()
    row = conn.execute("""
        SELECT u.*, r.nombre AS rol_nombre, r.ve_pii AS rol_ve_pii
        FROM usuario u JOIN rol_acceso r ON r.id_rol_acceso = u.id_rol_acceso
        WHERE u.correo = ? AND u.estado = 'activo'
    """, (correo,)).fetchone()
    conn.close()
    if row is None or not _auth.verifica_clave(clave, row["hash_clave"]):
        return None
    from security.rbac import Rol
    return UsuarioSesion(
        id_usuario=row["id_usuario"], correo=row["correo"], nombre=row["nombre"],
        rol=Rol(row["rol_nombre"]), id_docente=row["id_docente"],
        id_programa=row["id_programa"], id_facultad=row["id_facultad"],
        ve_pii=bool(row["rol_ve_pii"]),
    )


# ── Consultas con filtrado por rol ───────────────────────────────────────
def asignaciones_de(u: UsuarioSesion, id_periodo: int | None = None) -> pd.DataFrame:
    """Espacios que el usuario puede ver, según su rol (capa 3)."""
    where, params = filtro_por_rol(u)
    sql = f"""
        SELECT asig.id_asignacion, asig.grupo,
               esp.id_espacio, esp.nombre AS espacio, esp.semestre, esp.tercio,
               esp.comp_icfes, esp.dimension,
               per.codigo AS periodo, per.id_periodo,
               (SELECT COUNT(*) FROM matricula m WHERE m.id_asignacion = asig.id_asignacion) AS n_estudiantes
        FROM asignacion_docente asig
        JOIN espacio_academico esp ON esp.id_espacio = asig.id_espacio
        JOIN periodo per ON per.id_periodo = asig.id_periodo
        WHERE {where}
    """
    p = dict(params)
    if id_periodo is not None:
        sql += " AND asig.id_periodo = :per"
        p["per"] = id_periodo
    sql += " ORDER BY esp.semestre, esp.nombre"
    conn = get_conn()
    df = pd.read_sql_query(sql, conn, params=p)
    conn.close()
    return df


def estudiantes_de_asignacion(u: UsuarioSesion, id_asignacion: int) -> pd.DataFrame:
    """Estudiantes matriculados en una asignación, con su ICFES y RA del espacio.
    Verifica que la asignación esté dentro del alcance del rol."""
    where, params = filtro_por_rol(u)
    conn = get_conn()
    # Chequeo de alcance: la asignación debe pasar el filtro del rol
    permitido = conn.execute(f"""
        SELECT COUNT(*) FROM asignacion_docente asig
        JOIN espacio_academico esp ON esp.id_espacio = asig.id_espacio
        WHERE asig.id_asignacion = :a AND {where}
    """, {**params, "a": id_asignacion}).fetchone()[0]
    if not permitido:
        conn.close()
        return pd.DataFrame()
    df = pd.read_sql_query("""
        SELECT m.id_matricula, m.id_estudiante,
               pii.nombre, pii.documento,
               ic.puntaje_cien, ic.puntaje_mat, ic.puntaje_lect
        FROM matricula m
        JOIN estudiante_pii pii ON pii.id_estudiante = m.id_estudiante
        LEFT JOIN icfes ic ON ic.id_estudiante = m.id_estudiante
        WHERE m.id_asignacion = ?
        ORDER BY pii.nombre
    """, conn, params=(id_asignacion,))
    conn.close()
    return df


def ras_de_espacio(id_espacio: int) -> pd.DataFrame:
    conn = get_conn()
    df = pd.read_sql_query(
        "SELECT id_ra, codigo, descripcion FROM resultado_aprendizaje WHERE id_espacio = ? ORDER BY codigo",
        conn, params=(id_espacio,))
    conn.close()
    return df


def evaluacion(id_matricula: int, id_ra: int) -> dict | None:
    conn = get_conn()
    row = conn.execute(
        "SELECT * FROM evaluacion_hito WHERE id_matricula = ? AND id_ra = ?",
        (id_matricula, id_ra)).fetchone()
    conn.close()
    return dict(row) if row else None


def guardar_evaluacion(u: UsuarioSesion, id_matricula: int, id_ra: int,
                       h1, h2, h3) -> None:
    """Inserta o actualiza una evaluación (upsert por matricula+RA). Registra auditoría."""
    from datetime import datetime
    ahora = datetime.now().isoformat(timespec="seconds")
    conn = get_conn()
    existe = conn.execute(
        "SELECT id_eval FROM evaluacion_hito WHERE id_matricula = ? AND id_ra = ?",
        (id_matricula, id_ra)).fetchone()
    if existe:
        conn.execute("""
            UPDATE evaluacion_hito SET h1=?, h2=?, h3=?, modificado_por=?, modificado_en=?
            WHERE id_matricula=? AND id_ra=?
        """, (h1, h2, h3, u.correo, ahora, id_matricula, id_ra))
    else:
        conn.execute("""
            INSERT INTO evaluacion_hito (id_matricula, id_ra, h1, h2, h3, creado_por, creado_en)
            VALUES (?,?,?,?,?,?,?)
        """, (id_matricula, id_ra, h1, h2, h3, u.correo, ahora))
    conn.commit()
    conn.close()


def resumen_asignacion(u: UsuarioSesion, id_asignacion: int) -> dict:
    """Indicadores del espacio: evaluados, promedio VAA, distribución semáforo."""
    conn = get_conn()
    evals = pd.read_sql_query("""
        SELECT ev.id_matricula, ev.h1, ev.h2, ev.h3
        FROM evaluacion_hito ev
        JOIN matricula m ON m.id_matricula = ev.id_matricula
        WHERE m.id_asignacion = ?
    """, conn, params=(id_asignacion,))
    total_matriculas = conn.execute(
        "SELECT COUNT(*) FROM matricula WHERE id_asignacion = ?", (id_asignacion,)).fetchone()[0]
    conn.close()
    if evals.empty:
        return {"evaluados": 0, "total": total_matriculas, "vaa_prom": None,
                "logrado": 0, "comprension": 0, "recuperacion": 0}
    evals["vaa"] = evals.apply(lambda r: calc.calc_vaa(r["h1"], r["h2"], r["h3"]), axis=1)
    evals = evals.dropna(subset=["vaa"])
    # Promedio de VAA por estudiante (matricula), luego nivel por estudiante
    por_est = evals.groupby("id_matricula")["vaa"].mean().round(2)
    niveles = por_est.apply(calc.nivel_vaa)
    return {
        "evaluados": int(por_est.shape[0]), "total": total_matriculas,
        "vaa_prom": round(por_est.mean(), 2) if len(por_est) else None,
        "logrado": int((niveles == "Logrado").sum()),
        "comprension": int((niveles == "Comprensión").sum()),
        "recuperacion": int((niveles == "Recuperación").sum()),
    }


def kpis_globales(u: UsuarioSesion, id_periodo: int) -> dict:
    """KPIs del dashboard, respetando el alcance del rol."""
    where, params = filtro_por_rol(u)
    conn = get_conn()
    df = pd.read_sql_query(f"""
        SELECT ev.h1, ev.h2, ev.h3
        FROM evaluacion_hito ev
        JOIN matricula m ON m.id_matricula = ev.id_matricula
        JOIN asignacion_docente asig ON asig.id_asignacion = m.id_asignacion
        JOIN espacio_academico esp ON esp.id_espacio = asig.id_espacio
        WHERE asig.id_periodo = :per AND {where}
    """, conn, params={**params, "per": id_periodo})
    conn.close()
    if df.empty:
        return {"n_eval": 0, "vaa_prom": None, "pct_logrado": 0, "pct_refuerzo": 0}
    df["vaa"] = df.apply(lambda r: calc.calc_vaa(r["h1"], r["h2"], r["h3"]), axis=1)
    df = df.dropna(subset=["vaa"])
    niveles = df["vaa"].apply(calc.nivel_vaa)
    n = len(df)
    return {
        "n_eval": n,
        "vaa_prom": round(df["vaa"].mean(), 2),
        "pct_logrado": round((niveles == "Logrado").mean() * 100, 1),
        "pct_refuerzo": round((niveles == "Recuperación").mean() * 100, 1),
    }


def periodo_activo() -> dict | None:
    conn = get_conn()
    row = conn.execute("SELECT * FROM periodo WHERE estado='activo' LIMIT 1").fetchone()
    conn.close()
    return dict(row) if row else None
