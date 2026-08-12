"""
db.py — Conexión y esquema del SEA (modelo v3.1, 28 tablas en 7 dominios).
La conexión vive aquí; es el ÚNICO módulo que conoce SQLite.
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "sea.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ── Esquema completo: 28 tablas en 7 dominios de gobierno ────────────────
SCHEMA = """
-- ═══════════ DOMINIO 1 · REFERENCIA (5) ═══════════
CREATE TABLE IF NOT EXISTS tipo_vinculacion (
    id_vinculacion INTEGER PRIMARY KEY,
    codigo TEXT UNIQUE NOT NULL,
    nombre TEXT NOT NULL,
    dedicacion TEXT,
    vigente INTEGER DEFAULT 1
);
CREATE TABLE IF NOT EXISTS competencia (
    id_competencia INTEGER PRIMARY KEY,
    id_programa INTEGER,
    codigo TEXT NOT NULL,
    nombre TEXT NOT NULL,
    tercio INTEGER,
    version INTEGER DEFAULT 1,
    FOREIGN KEY (id_programa) REFERENCES programa(id_programa)
);
CREATE TABLE IF NOT EXISTS dimension (
    id_dim INTEGER PRIMARY KEY,
    id_competencia INTEGER,
    tercio INTEGER,
    nombre TEXT NOT NULL,
    id_dim_previa INTEGER,
    FOREIGN KEY (id_competencia) REFERENCES competencia(id_competencia)
);
CREATE TABLE IF NOT EXISTS hito_config (
    id_hito INTEGER PRIMARY KEY,
    id_ra INTEGER,
    numero INTEGER NOT NULL CHECK (numero IN (1,2,3)),
    peso REAL NOT NULL CHECK (peso IN (0.20, 0.35, 0.45)),
    descripcion_logro TEXT,
    version INTEGER DEFAULT 1,
    FOREIGN KEY (id_ra) REFERENCES resultado_aprendizaje(id_ra)
);
CREATE TABLE IF NOT EXISTS periodo (
    id_periodo INTEGER PRIMARY KEY,
    codigo TEXT UNIQUE NOT NULL,
    anio INTEGER,
    semestre INTEGER,
    fecha_inicio TEXT,
    fecha_cierre TEXT,
    estado TEXT DEFAULT 'planificado' CHECK (estado IN ('planificado','activo','cerrado'))
);

-- ═══════════ DOMINIO 2 · MAESTROS (8) ═══════════
CREATE TABLE IF NOT EXISTS universidad (
    id_universidad INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS facultad (
    id_facultad INTEGER PRIMARY KEY,
    id_universidad INTEGER,
    nombre TEXT NOT NULL,
    FOREIGN KEY (id_universidad) REFERENCES universidad(id_universidad)
);
CREATE TABLE IF NOT EXISTS programa (
    id_programa INTEGER PRIMARY KEY,
    id_facultad INTEGER,
    nombre TEXT NOT NULL,
    snies TEXT,
    FOREIGN KEY (id_facultad) REFERENCES facultad(id_facultad)
);
CREATE TABLE IF NOT EXISTS espacio_academico (
    id_espacio INTEGER PRIMARY KEY,
    id_programa INTEGER,
    nombre TEXT NOT NULL,
    semestre INTEGER,
    tercio INTEGER,
    creditos INTEGER,
    comp_icfes TEXT,
    dimension TEXT,
    FOREIGN KEY (id_programa) REFERENCES programa(id_programa)
);
CREATE TABLE IF NOT EXISTS estudiante (
    id_estudiante INTEGER PRIMARY KEY,
    id_programa INTEGER,
    cohorte TEXT,
    estado TEXT DEFAULT 'activo',
    FOREIGN KEY (id_programa) REFERENCES programa(id_programa)
);
CREATE TABLE IF NOT EXISTS docente (
    id_docente INTEGER PRIMARY KEY,
    id_facultad INTEGER,
    id_vinculacion INTEGER,
    FOREIGN KEY (id_facultad) REFERENCES facultad(id_facultad),
    FOREIGN KEY (id_vinculacion) REFERENCES tipo_vinculacion(id_vinculacion)
);
CREATE TABLE IF NOT EXISTS objetivo (
    id_objetivo INTEGER PRIMARY KEY,
    id_espacio INTEGER,
    descripcion TEXT,
    FOREIGN KEY (id_espacio) REFERENCES espacio_academico(id_espacio)
);
CREATE TABLE IF NOT EXISTS resultado_aprendizaje (
    id_ra INTEGER PRIMARY KEY,
    id_espacio INTEGER,
    id_competencia INTEGER,
    codigo TEXT,
    descripcion TEXT,
    FOREIGN KEY (id_espacio) REFERENCES espacio_academico(id_espacio),
    FOREIGN KEY (id_competencia) REFERENCES competencia(id_competencia)
);

-- ═══════════ DOMINIO 3 · TRANSACCIONALES (3) ═══════════
CREATE TABLE IF NOT EXISTS asignacion_docente (
    id_asignacion INTEGER PRIMARY KEY,
    id_docente INTEGER,
    id_espacio INTEGER,
    id_periodo INTEGER,
    grupo TEXT,
    creado_por TEXT, creado_en TEXT,
    FOREIGN KEY (id_docente) REFERENCES docente(id_docente),
    FOREIGN KEY (id_espacio) REFERENCES espacio_academico(id_espacio),
    FOREIGN KEY (id_periodo) REFERENCES periodo(id_periodo)
);
CREATE TABLE IF NOT EXISTS matricula (
    id_matricula INTEGER PRIMARY KEY,
    id_estudiante INTEGER,
    id_espacio INTEGER,
    id_periodo INTEGER,
    id_asignacion INTEGER,
    estado TEXT DEFAULT 'cursando',
    creado_por TEXT, creado_en TEXT,
    FOREIGN KEY (id_estudiante) REFERENCES estudiante(id_estudiante),
    FOREIGN KEY (id_espacio) REFERENCES espacio_academico(id_espacio),
    FOREIGN KEY (id_periodo) REFERENCES periodo(id_periodo),
    FOREIGN KEY (id_asignacion) REFERENCES asignacion_docente(id_asignacion)
);
CREATE TABLE IF NOT EXISTS evaluacion_hito (
    id_eval INTEGER PRIMARY KEY,
    id_matricula INTEGER,
    id_ra INTEGER,
    h1 REAL CHECK (h1 IN (1.5,3.5,5.0)),
    h2 REAL CHECK (h2 IN (1.5,3.5,5.0)),
    h3 REAL CHECK (h3 IN (1.5,3.5,5.0)),
    creado_por TEXT, creado_en TEXT,
    modificado_por TEXT, modificado_en TEXT,
    UNIQUE (id_matricula, id_ra),
    FOREIGN KEY (id_matricula) REFERENCES matricula(id_matricula),
    FOREIGN KEY (id_ra) REFERENCES resultado_aprendizaje(id_ra)
);

-- ═══════════ DOMINIO 4 · MÉTRICAS (4) ═══════════
CREATE TABLE IF NOT EXISTS metrica_vaa (
    id_vaa INTEGER PRIMARY KEY,
    id_matricula INTEGER,
    id_ra INTEGER,
    vaa REAL,
    FOREIGN KEY (id_matricula) REFERENCES matricula(id_matricula),
    FOREIGN KEY (id_ra) REFERENCES resultado_aprendizaje(id_ra)
);
CREATE TABLE IF NOT EXISTS metrica_ila (
    id_ila INTEGER PRIMARY KEY,
    id_estudiante INTEGER,
    id_competencia INTEGER,
    ila REAL,
    iva REAL,
    FOREIGN KEY (id_estudiante) REFERENCES estudiante(id_estudiante),
    FOREIGN KEY (id_competencia) REFERENCES competencia(id_competencia)
);
CREATE TABLE IF NOT EXISTS metrica_brecha (
    id_brecha INTEGER PRIMARY KEY,
    id_matricula INTEGER,
    brecha REAL,
    semaforo TEXT,
    FOREIGN KEY (id_matricula) REFERENCES matricula(id_matricula)
);
CREATE TABLE IF NOT EXISTS rol_estudiante (
    id_rol INTEGER PRIMARY KEY,
    id_estudiante INTEGER,
    id_periodo INTEGER,
    rol TEXT,
    FOREIGN KEY (id_estudiante) REFERENCES estudiante(id_estudiante),
    FOREIGN KEY (id_periodo) REFERENCES periodo(id_periodo)
);

-- ═══════════ DOMINIO 5 · BÓVEDA / SENSIBLES (2) ═══════════
CREATE TABLE IF NOT EXISTS estudiante_pii (
    id_estudiante INTEGER PRIMARY KEY,
    nombre TEXT NOT NULL,
    documento TEXT UNIQUE NOT NULL,
    contacto TEXT,
    FOREIGN KEY (id_estudiante) REFERENCES estudiante(id_estudiante)
);
CREATE TABLE IF NOT EXISTS icfes (
    id_icfes INTEGER PRIMARY KEY,
    id_estudiante INTEGER UNIQUE,
    puntaje_mat REAL,
    puntaje_lect REAL,
    puntaje_cien REAL,
    puntaje_soc REAL,
    puntaje_ing REAL,
    FOREIGN KEY (id_estudiante) REFERENCES estudiante(id_estudiante)
);

-- ═══════════ DOMINIO 6 · SEGURIDAD Y ACCESO (2) ═══════════
CREATE TABLE IF NOT EXISTS rol_acceso (
    id_rol_acceso INTEGER PRIMARY KEY,
    nombre TEXT UNIQUE NOT NULL,
    alcance TEXT NOT NULL,
    ve_pii INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS usuario (
    id_usuario INTEGER PRIMARY KEY,
    correo TEXT UNIQUE NOT NULL,
    nombre TEXT NOT NULL,
    hash_clave TEXT NOT NULL,
    id_rol_acceso INTEGER,
    id_docente INTEGER,
    id_programa INTEGER,
    id_facultad INTEGER,
    estado TEXT DEFAULT 'activo',
    FOREIGN KEY (id_rol_acceso) REFERENCES rol_acceso(id_rol_acceso),
    FOREIGN KEY (id_docente) REFERENCES docente(id_docente)
);

-- ═══════════ DOMINIO 7 · CALIDAD Y METADATOS (4) ═══════════
CREATE TABLE IF NOT EXISTS regla_calidad (
    id_regla INTEGER PRIMARY KEY,
    entidad TEXT,
    dimension TEXT,
    expresion TEXT,
    severidad TEXT
);
CREATE TABLE IF NOT EXISTS excepcion_calidad (
    id_excepcion INTEGER PRIMARY KEY,
    id_regla INTEGER,
    entidad TEXT,
    id_registro INTEGER,
    detectada_en TEXT,
    estado TEXT DEFAULT 'abierta',
    FOREIGN KEY (id_regla) REFERENCES regla_calidad(id_regla)
);
CREATE TABLE IF NOT EXISTS fuente_datos (
    id_fuente INTEGER PRIMARY KEY,
    nombre TEXT,
    tipo TEXT,
    responsable TEXT,
    frecuencia_sync TEXT
);
CREATE TABLE IF NOT EXISTS catalogo_metadatos (
    id_metadato INTEGER PRIMARY KEY,
    entidad TEXT,
    campo TEXT,
    tipo_metadato TEXT,
    clasificacion TEXT,
    sensibilidad TEXT,
    fuente_origen TEXT,
    custodio TEXT,
    definicion_negocio TEXT,
    retencion TEXT
);
"""

# Tablas del modelo, por dominio (para verificación y documentación)
TABLAS_POR_DOMINIO = {
    "Referencia": ["tipo_vinculacion", "competencia", "dimension", "hito_config", "periodo"],
    "Maestros": ["universidad", "facultad", "programa", "espacio_academico",
                 "estudiante", "docente", "objetivo", "resultado_aprendizaje"],
    "Transaccionales": ["asignacion_docente", "matricula", "evaluacion_hito"],
    "Métricas": ["metrica_vaa", "metrica_ila", "metrica_brecha", "rol_estudiante"],
    "Bóveda/sensibles": ["estudiante_pii", "icfes"],
    "Seguridad": ["rol_acceso", "usuario"],
    "Calidad/metadatos": ["regla_calidad", "excepcion_calidad", "fuente_datos", "catalogo_metadatos"],
}


def init_db():
    """Crea las 28 tablas si no existen."""
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()


def contar_tablas() -> int:
    conn = get_conn()
    n = conn.execute(
        "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
    ).fetchone()[0]
    conn.close()
    return n


def tabla_vacia(tabla: str) -> bool:
    conn = get_conn()
    n = conn.execute(f"SELECT COUNT(*) FROM {tabla}").fetchone()[0]
    conn.close()
    return n == 0
