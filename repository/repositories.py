"""
repositories.py — Capa de acceso a datos. ÚNICO punto que ejecuta SQL de negocio.
Aplica el filtrado por rol (capa 3 del RBAC) en las consultas.
Devuelve datos (listas de dict); no contiene lógica de negocio ni de presentación.
"""
from __future__ import annotations
import pandas as pd

from repository.db import get_conn
from security.rbac import UsuarioSesion, filtro_por_rol, enmascara_pii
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


# ══════════ Agregaciones para dashboards diferenciados por rol ══════════
def evaluaciones_en_alcance(u: UsuarioSesion, id_periodo: int) -> pd.DataFrame:
    """Todas las evaluaciones que el rol puede ver, enriquecidas con VAA, ICFES
    normalizado y brecha. Base común de los dashboards. Respeta filtro_por_rol."""
    where, params = filtro_por_rol(u)
    conn = get_conn()
    df = pd.read_sql_query(f"""
        SELECT prog.id_programa, prog.nombre AS programa,
               esp.id_espacio, esp.nombre AS espacio, esp.comp_icfes,
               asig.id_docente, m.id_matricula, ev.id_ra,
               ev.h1, ev.h2, ev.h3,
               ic.puntaje_mat, ic.puntaje_lect, ic.puntaje_cien
        FROM evaluacion_hito ev
        JOIN matricula m ON m.id_matricula = ev.id_matricula
        JOIN asignacion_docente asig ON asig.id_asignacion = m.id_asignacion
        JOIN espacio_academico esp ON esp.id_espacio = asig.id_espacio
        JOIN programa prog ON prog.id_programa = esp.id_programa
        LEFT JOIN icfes ic ON ic.id_estudiante = m.id_estudiante
        WHERE asig.id_periodo = :per AND {where}
    """, conn, params={**params, "per": id_periodo})
    conn.close()
    if df.empty:
        return df
    df["vaa"] = df.apply(lambda r: calc.calc_vaa(r["h1"], r["h2"], r["h3"]), axis=1)
    df = df.dropna(subset=["vaa"])
    # ICFES base según la competencia del espacio
    col = {"Matemáticas": "puntaje_mat", "Lectura Crítica": "puntaje_lect", "Ciencias Naturales": "puntaje_cien"}
    df["icfes_base"] = df.apply(lambda r: r.get(col.get(r["comp_icfes"], "puntaje_cien")), axis=1)
    df["icfes_pond"] = df["icfes_base"].apply(calc.icfes_a_escala_sea)
    df["nivel"] = df["vaa"].apply(calc.nivel_vaa)
    df["brecha"] = df.apply(lambda r: calc.brecha(r["vaa"], r["icfes_pond"]), axis=1)
    return df


def dash_docente(u: UsuarioSesion, id_periodo: int) -> dict:
    """Vista operativa: estudiantes concretos en riesgo + desglose por RA."""
    df = evaluaciones_en_alcance(u, id_periodo)
    if df.empty:
        return {"vacio": True}
    # VAA por estudiante (promedio de sus RA)
    por_est = df.groupby(["id_matricula", "espacio"])["vaa"].mean().round(2).reset_index()
    por_est["nivel"] = por_est["vaa"].apply(calc.nivel_vaa)
    en_riesgo = por_est[por_est["nivel"] == "Recuperación"].sort_values("vaa")
    # Añadir nombre (con enmascarado si aplica)
    nombres = _nombres_por_matricula(list(en_riesgo["id_matricula"]))
    en_riesgo = en_riesgo.copy()
    en_riesgo["estudiante"] = en_riesgo["id_matricula"].map(
        lambda m: enmascara_pii(u, {"nombre": nombres.get(m, "—")})["nombre"])
    # Desglose por RA (promedio VAA por RA)
    por_ra = df.groupby("id_ra")["vaa"].mean().round(2)
    return {"vacio": False, "en_riesgo": en_riesgo[["estudiante", "espacio", "vaa"]],
            "n_riesgo": len(en_riesgo), "por_ra": por_ra,
            "vaa_prom": round(df["vaa"].mean(), 2)}


def dash_coordinador(u: UsuarioSesion, id_periodo: int) -> dict:
    """Vista táctica: comparación entre espacios del programa."""
    df = evaluaciones_en_alcance(u, id_periodo)
    if df.empty:
        return {"vacio": True}
    g = df.groupby("espacio").agg(
        vaa_prom=("vaa", "mean"),
        evaluaciones=("vaa", "size"),
        pct_recuperacion=("nivel", lambda s: (s == "Recuperación").mean() * 100),
    ).round(2).sort_values("vaa_prom")
    return {"vacio": False, "por_espacio": g,
            "vaa_prom": round(df["vaa"].mean(), 2),
            "n_espacios": df["espacio"].nunique()}


def dash_decano(u: UsuarioSesion, id_periodo: int) -> dict:
    """Vista estratégica: comparación entre programas de la facultad."""
    df = evaluaciones_en_alcance(u, id_periodo)
    if df.empty:
        return {"vacio": True}
    g = df.groupby("programa").agg(
        vaa_prom=("vaa", "mean"),
        brecha_prom=("brecha", "mean"),
        pct_recuperacion=("nivel", lambda s: (s == "Recuperación").mean() * 100),
    ).round(2).sort_values("vaa_prom")
    return {"vacio": False, "por_programa": g,
            "vaa_prom": round(df["vaa"].mean(), 2),
            "n_programas": df["programa"].nunique()}


def _nombres_por_matricula(matriculas: list) -> dict:
    if not matriculas:
        return {}
    conn = get_conn()
    q = ",".join("?" * len(matriculas))
    rows = conn.execute(f"""
        SELECT m.id_matricula, pii.nombre
        FROM matricula m JOIN estudiante_pii pii ON pii.id_estudiante = m.id_estudiante
        WHERE m.id_matricula IN ({q})
    """, matriculas).fetchall()
    conn.close()
    return {r["id_matricula"]: r["nombre"] for r in rows}
