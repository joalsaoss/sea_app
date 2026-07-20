"""
seed_data.py — Pobla la base de datos con datos de demostración del período 2024-2.
Ejecutar una sola vez: python seed_data.py
"""

import sqlite3
import random
from datetime import date
from database import get_conn, init_db, db_is_seeded
from calculations import calc_vaa

random.seed(42)


def seed():
    init_db()
    if db_is_seeded():
        print("Base de datos ya tiene datos. Omitiendo seed.")
        return

    conn = get_conn()
    c = conn.cursor()

    # ── Períodos ──────────────────────────────────────────────────────────
    c.executemany(
        "INSERT INTO periodo (codigo, anio, semestre, fecha_inicio, fecha_cierre, activo) VALUES (?,?,?,?,?,?)",
        [
            ("2024-1", 2024, 1, "2024-01-15", "2024-06-15", 0),
            ("2024-2", 2024, 2, "2024-07-15", "2024-12-15", 1),
        ],
    )

    # ── Dimensiones ───────────────────────────────────────────────────────
    dimensiones = [
        (1, "Razonamiento y Argumentación / Explicación de Fenómenos",
         "Matemática / Ciencias Naturales",
         "Competencias base del primer tercio: razonamiento, argumentación y explicación de fenómenos."),
        (2, "Razonamiento Cuantitativo / Evaluación de Fenómenos",
         "Matemática / Ciencias Naturales",
         "Competencias del segundo tercio: análisis cuantitativo y evaluación crítica de fenómenos."),
        (3, "Optimización y Modelamiento / Validación Técnica",
         "Matemática / Ingeniería",
         "Competencias avanzadas del tercer tercio: modelamiento robusto y validación profesional."),
    ]
    c.executemany(
        "INSERT INTO dimension (tercio, nombre_dim, comp_icfes, descripcion) VALUES (?,?,?,?)",
        dimensiones,
    )

    # ── Docentes ─────────────────────────────────────────────────────────
    docentes = [
        ("García Moreno, Luis Fernando", "lgarcia@universidad.edu.co"),
        ("Martínez Pérez, Sandra Milena", "smartinez@universidad.edu.co"),
        ("Rodríguez Torres, Carlos Alberto", "crodriguez@universidad.edu.co"),
        ("López Gómez, Andrés Felipe", "alopez@universidad.edu.co"),
        ("Vargas Suárez, Diana Patricia", "dvargas@universidad.edu.co"),
        ("Herrera Castro, Juan Manuel", "jherrera@universidad.edu.co"),
        ("Reyes Mora, Claudia Elena", "creyes@universidad.edu.co"),
        ("Jiménez Ruiz, Pablo Andrés", "pjimenez@universidad.edu.co"),
    ]
    c.executemany(
        "INSERT INTO docente (nombre, email) VALUES (?,?)", docentes
    )

    # ── Espacios académicos ───────────────────────────────────────────────
    # (nombre, semestre, tercio, comp_icfes_base, creditos)
    espacios = [
        ("Fundamentos de Electrónica",          1, 1, "Ciencias Naturales", 3),
        ("Herramientas de Software y Hardware",  1, 1, "Matemática",         3),
        ("Análisis de Circuitos",                2, 1, "Matemática",         4),
        ("Sistemas Digitales",                   2, 1, "Matemática",         3),
        ("Circuitos en Frecuencia",              3, 1, "Matemática",         4),
        ("Control",                              4, 2, "Matemática",         4),
        ("Programación Web",                     4, 2, "Matemática",         3),
        ("Investigación en Ingeniería Electrónica", 6, 2, "Lectura Crítica", 3),
    ]
    c.executemany(
        "INSERT INTO espacio_academico (nombre, semestre, tercio, comp_icfes_base, creditos) VALUES (?,?,?,?,?)",
        espacios,
    )

    # ── Resultados de Aprendizaje ─────────────────────────────────────────
    # (id_espacio, descripcion_ra, id_dimension, comp_icfes_asoc)
    ras = [
        # Fundamentos de Electrónica (esp 1, tercio 1 → dim 1)
        (1, "Analiza componentes electrónicos básicos y sus características en circuitos DC.", 1, "Ciencias Naturales"),
        (1, "Aplica leyes fundamentales de circuitos para resolver problemas de análisis.", 1, "Matemática"),
        # Herramientas SW/HW (esp 2, tercio 1 → dim 1)
        (2, "Utiliza herramientas de simulación y prototipado en proyectos de ingeniería.", 1, "Matemática"),
        (2, "Implementa soluciones básicas de programación aplicadas a sistemas electrónicos.", 1, "Matemática"),
        # Análisis de Circuitos (esp 3, tercio 1 → dim 1)
        (3, "Aplica métodos de análisis nodal y de mallas en circuitos complejos.", 1, "Matemática"),
        (3, "Resuelve problemas de circuitos con fuentes dependientes usando teoremas de redes.", 1, "Matemática"),
        # Sistemas Digitales (esp 4, tercio 1 → dim 1)
        (4, "Diseña circuitos combinacionales y secuenciales a partir de especificaciones.", 1, "Matemática"),
        (4, "Implementa sistemas digitales en lenguajes de descripción de hardware.", 1, "Matemática"),
        # Circuitos en Frecuencia (esp 5, tercio 1 → dim 1)
        (5, "Analiza respuesta en frecuencia de circuitos usando diagramas de Bode.", 1, "Matemática"),
        (5, "Diseña filtros analógicos activos y pasivos para especificaciones de banda.", 1, "Matemática"),
        # Control (esp 6, tercio 2 → dim 2)
        (6, "Modela sistemas dinámicos usando función de transferencia y espacio de estados.", 2, "Matemática"),
        (6, "Diseña controladores PID para cumplir criterios de estabilidad y desempeño.", 2, "Matemática"),
        # Programación Web (esp 7, tercio 2 → dim 2)
        (7, "Desarrolla aplicaciones web full-stack integrando frontend y backend modernos.", 2, "Matemática"),
        (7, "Implementa APIs RESTful con autenticación y gestión de bases de datos.", 2, "Matemática"),
        # Investigación (esp 8, tercio 2 → dim 2)
        (8, "Formula proyectos de investigación con metodología científica apropiada.", 2, "Lectura Crítica"),
        (8, "Comunica resultados de investigación mediante artículos y presentaciones técnicas.", 2, "Lectura Crítica"),
    ]
    c.executemany(
        "INSERT INTO resultado_aprendizaje (id_espacio, descripcion_ra, id_dimension, comp_icfes_asoc) VALUES (?,?,?,?)",
        ras,
    )

    # ── Estudiantes con puntajes ICFES ────────────────────────────────────
    # Nombre, documento, cohorte, puntaje_mat
    estudiantes_raw = [
        ("López Yonatan Stiven",            "1020123001", "2022-2", 65),
        ("Casas Reyes Diego Alejandro",     "1020123002", "2022-2", 54),
        ("Torres Solís Juan David",         "1020123003", "2022-2", 71),
        ("Rodríguez Guzmán Diego Alejandro","1020123004", "2022-2", 64),
        ("Torres Montoya Kevin Steven",     "1020123005", "2022-2", 59),
        ("Pedraza Contreras Juan Pablo",    "1020123006", "2022-2", 64),
        ("Culma Díaz Juver Andreid",        "1020123007", "2022-2", 67),
        ("Beltrán Baquero Mariana",         "1020123008", "2022-2", 56),
        ("Castillo Guapacha Julián David",  "1020123009", "2022-2", 63),
        ("Garzón Gómez Jaime Alexander",    "1020123010", "2022-2", 55),
        ("Rodríguez Acuña María Angélica",  "1020123011", "2022-2", 49),
        ("Hernández Ávila Santiago",        "1020123012", "2022-2", None),
        ("Prieto Rodríguez Johan Steven",   "1020123013", "2022-2", 55),
        ("Vargas Sánchez Nicol Daniela",    "1020123014", "2022-2", 56),
        ("López Domínguez Mateo",           "1020123015", "2022-2", 50),
        ("Díaz Suesca David Felipe",        "1020123016", "2022-2", 59),
        ("Cárdenas Rodríguez Juan Pablo",   "1020123017", "2022-2", None),
        ("Casas Reyes Ángel David",         "1020123018", "2022-2", 47),
        ("Bernal Acuña Diana Catalina",     "1020123019", "2022-2", None),
        ("López Fernández Yonatan",         "1020123020", "2022-2", 45),
        ("Mora Quintero Sebastián",         "1020123021", "2022-1", 61),
        ("Peña Vargas Laura Sofía",         "1020123022", "2022-1", 58),
        ("Castro Niño Andrés Felipe",       "1020123023", "2022-1", 72),
        ("Rincón Ortega Valentina",         "1020123024", "2022-1", 53),
        ("Suárez Rojas Miguel Ángel",       "1020123025", "2022-1", 68),
    ]

    for nombre, doc, cohorte, mat in estudiantes_raw:
        c.execute(
            "INSERT INTO estudiante (nombre, documento, cohorte_ingreso) VALUES (?,?,?)",
            (nombre, doc, cohorte),
        )
        id_est = c.lastrowid
        if mat is not None:
            pond = round(1.5 + (mat / 100.0) * 3.5, 2)
            lect = mat + random.randint(-8, 8)
            cien = mat + random.randint(-10, 10)
            pond_l = round(1.5 + (lect / 100.0) * 3.5, 2)
            pond_c = round(1.5 + (cien / 100.0) * 3.5, 2)
            c.execute(
                """INSERT INTO icfes_estudiante
                   (id_estudiante, puntaje_mat, puntaje_lect, puntaje_cien,
                    pond_mat, pond_lect, pond_cien)
                   VALUES (?,?,?,?,?,?,?)""",
                (id_est, mat, lect, cien, pond, pond_l, pond_c),
            )

    # ── Planillas por espacio / período 2024-2 (id_periodo=2) ─────────────
    id_periodo = 2
    planillas_data = [
        # (id_espacio, id_docente, nombre_archivo)
        (1, 1, "Planilla_SEA_01_Fundamentos_de_Electrónica_20242.xlsx"),
        (2, 2, "Planilla_SEA_01_Herramientas_de_Software_y_Hardware_20242.xlsx"),
        (3, 3, "Planilla_SEA_02_Análisis_de_Circuitos_20242.xlsx"),
        (4, 4, "Planilla_SEA_02_Sistemas_Digitales_20242.xlsx"),
        (5, 5, "Planilla_SEA_03_Circuitos_en_Frecuencia_20242.xlsx"),
        (6, 6, "Planilla_SEA_04_Control_20242.xlsx"),
        (7, 7, "Planilla_SEA_04_Programación_Web_20242.xlsx"),
        (8, 8, "Planilla_SEA_06_Investigación_en_Ingeniería_Electrónica_20242.xlsx"),
    ]
    for id_esp, id_doc, fname in planillas_data:
        c.execute(
            """INSERT INTO planilla_control
               (id_espacio, id_periodo, id_docente, nombre_archivo,
                fecha_generacion, fecha_retorno, estado)
               VALUES (?,?,?,?,?,?,?)""",
            (id_esp, id_periodo, id_doc, fname,
             "2024-08-01", "2024-11-20", "consolidada"),
        )

    conn.commit()

    # ── Evaluaciones 2024-2 ───────────────────────────────────────────────
    # Distribución objetivo similar al dashboard:
    # H1: 42% Rec, 44% Com, 14% Log
    # H2: 22% Rec, 50% Com, 28% Log
    # H3:  8% Rec, 47% Com, 45% Log
    H1_DIST = [1.5]*42 + [3.5]*44 + [5.0]*14
    H2_DIST = [1.5]*22 + [3.5]*50 + [5.0]*28
    H3_DIST = [1.5]*8  + [3.5]*47 + [5.0]*45

    # Obtener IDs de estudiantes y RAs
    est_rows = c.execute("SELECT id_estudiante FROM estudiante ORDER BY id_estudiante").fetchall()
    ra_rows  = c.execute("SELECT id_ra, id_espacio FROM resultado_aprendizaje ORDER BY id_ra").fetchall()

    # Planilla por espacio
    plan_rows = {
        r[0]: r[1]
        for r in c.execute(
            "SELECT id_espacio, id_planilla FROM planilla_control WHERE id_periodo=?",
            (id_periodo,)
        ).fetchall()
    }

    today = str(date.today())
    for est in est_rows:
        id_est = est[0]
        for ra in ra_rows:
            id_ra, id_esp = ra
            h1 = random.choice(H1_DIST)
            h2 = random.choice(H2_DIST)
            h3 = random.choice(H3_DIST)
            vaa = calc_vaa(h1, h2, h3)
            id_plan = plan_rows.get(id_esp)
            try:
                c.execute(
                    """INSERT INTO evaluacion_hito
                       (id_estudiante, id_ra, id_periodo, id_planilla,
                        h1, h2, h3, vaa, fecha_registro)
                       VALUES (?,?,?,?,?,?,?,?,?)""",
                    (id_est, id_ra, id_periodo, id_plan,
                     h1, h2, h3, vaa, today),
                )
            except sqlite3.IntegrityError:
                pass

    conn.commit()
    conn.close()
    print("Seed completado exitosamente.")


if __name__ == "__main__":
    seed()
