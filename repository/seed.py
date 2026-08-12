"""
seed.py — Datos de muestra para probar la app de inmediato.
DEMO: reemplazar por datos institucionales reales (el piloto es la aplicación).
Incluye usuarios de los distintos roles para probar el RBAC.
"""
from __future__ import annotations
import random
from datetime import datetime

from repository.db import get_conn, tabla_vacia
from security.auth import hash_clave

random.seed(42)

NOMBRES = ["Ana", "Carlos", "Diana", "Esteban", "Felipe", "Gabriela", "Hugo", "Irene",
           "Julián", "Karen", "Luis", "María", "Nicolás", "Olga", "Pablo", "Rocío",
           "Santiago", "Tatiana", "Uriel", "Valentina", "William", "Ximena", "Yeison", "Zoe"]
APELLIDOS = ["Rodríguez", "Martínez", "Gómez", "López", "Díaz", "Vargas", "Sánchez",
             "Castro", "Ramírez", "Torres", "Niño", "Peña", "Rojas", "Acuña", "Prieto"]


def _clave(c="clave123"):
    return hash_clave(c)


def sembrar():
    """Puebla las tablas base. Idempotente: solo siembra si está vacío."""
    if not tabla_vacia("periodo"):
        return "ya sembrado"
    conn = get_conn()
    cur = conn.cursor()
    ahora = datetime.now().isoformat(timespec="seconds")

    # Referencia
    cur.execute("INSERT INTO tipo_vinculacion (id_vinculacion,codigo,nombre,dedicacion) VALUES (1,'PLANTA','Planta','Tiempo completo')")
    cur.execute("INSERT INTO periodo (id_periodo,codigo,anio,semestre,estado) VALUES (1,'2024-2',2024,2,'activo')")

    # Maestros: jerarquía
    cur.execute("INSERT INTO universidad (id_universidad,nombre) VALUES (1,'Universidad Santo Tomás')")
    cur.execute("INSERT INTO facultad (id_facultad,id_universidad,nombre) VALUES (1,1,'Facultad de Ingeniería')")
    cur.execute("INSERT INTO programa (id_programa,id_facultad,nombre,snies) VALUES (1,1,'Ingeniería Electrónica','12345')")

    # Competencias / dimensiones
    comps = [(1,1,'RA-CN','Explicación de fenómenos',1),(2,1,'RA-MAT','Razonamiento cuantitativo',1),(3,1,'RA-LC','Dimensión sistémica',1)]
    cur.executemany("INSERT INTO competencia (id_competencia,id_programa,codigo,nombre,tercio) VALUES (?,?,?,?,?)", comps)

    # Espacios académicos (comp_icfes = competencia base a normalizar)
    espacios = [
        (1,1,'Fundamentos de Electrónica',1,1,3,'Ciencias Naturales','Explicación de Fenómenos'),
        (2,1,'Lógica Computacional',1,1,3,'Matemáticas','Razonamiento y Argumentación'),
        (3,1,'Arquitectura de Computadores',3,1,3,'Lectura Crítica','Dimensión Sistémica'),
    ]
    cur.executemany("INSERT INTO espacio_academico (id_espacio,id_programa,nombre,semestre,tercio,creditos,comp_icfes,dimension) VALUES (?,?,?,?,?,?,?,?)", espacios)

    # RAs por espacio (2 c/u)
    ra_id = 1; ras = []
    for esp in (1,2,3):
        for k in (1,2):
            ras.append((ra_id, esp, (1 if esp==1 else 2 if esp==2 else 3), f'RA{k}', f'Resultado de aprendizaje {k} del espacio {esp}'))
            ra_id += 1
    cur.executemany("INSERT INTO resultado_aprendizaje (id_ra,id_espacio,id_competencia,codigo,descripcion) VALUES (?,?,?,?,?)", ras)

    # Hito config (3 por RA)
    hid = 1; hitos = []
    for (rid, *_ ) in ras:
        for numero, peso in ((1,0.20),(2,0.35),(3,0.45)):
            hitos.append((hid, rid, numero, peso)); hid += 1
    cur.executemany("INSERT INTO hito_config (id_hito,id_ra,numero,peso) VALUES (?,?,?,?)", hitos)

    # Docentes (3)
    docentes = [(1,1,1),(2,1,1),(3,1,1)]
    cur.executemany("INSERT INTO docente (id_docente,id_facultad,id_vinculacion) VALUES (?,?,?)", docentes)

    # Estudiantes + PII + ICFES (40)
    for i in range(1, 41):
        cur.execute("INSERT INTO estudiante (id_estudiante,id_programa,cohorte,estado) VALUES (?,?,?,?)",
                    (i, 1, '2024', 'activo'))
        nombre = f"{random.choice(APELLIDOS)} {random.choice(APELLIDOS)} {random.choice(NOMBRES)}"
        doc = f"10{random.randint(10000000,99999999)}"
        cur.execute("INSERT INTO estudiante_pii (id_estudiante,nombre,documento,contacto) VALUES (?,?,?,?)",
                    (i, nombre, doc, f"est{i}@usta.edu.co"))
        cur.execute("INSERT INTO icfes (id_icfes,id_estudiante,puntaje_mat,puntaje_lect,puntaje_cien) VALUES (?,?,?,?,?)",
                    (i, i, random.randint(45,80), random.randint(45,80), random.randint(45,80)))

    # Asignaciones: D01 orienta espacios 1 y 3; D02 el 2
    asigs = [(1,1,1,1,'G1'),(2,1,3,1,'G1'),(3,2,2,1,'G1')]
    for a in asigs:
        cur.execute("INSERT INTO asignacion_docente (id_asignacion,id_docente,id_espacio,id_periodo,grupo,creado_por,creado_en) VALUES (?,?,?,?,?,?,?)",
                    (*a, 'seed', ahora))

    # Matrículas: repartir estudiantes por asignación
    mid = 1
    reparto = {1:list(range(1,21)), 2:list(range(21,31)), 3:list(range(31,41))}
    asig_espacio = {1:1, 2:3, 3:2}
    for id_asig, ests in reparto.items():
        for e in ests:
            cur.execute("INSERT INTO matricula (id_matricula,id_estudiante,id_espacio,id_periodo,id_asignacion,creado_por,creado_en) VALUES (?,?,?,?,?,?,?)",
                        (mid, e, asig_espacio[id_asig], 1, id_asig, 'seed', ahora))
            mid += 1

    # Algunas evaluaciones de ejemplo en la asignación 1 (primeros 12 estudiantes, RA 1 y 2)
    niveles = [1.5,3.5,5.0]
    for id_mat in range(1,13):
        for id_ra in (1,2):
            h1,h2,h3 = random.choice(niveles), random.choice(niveles), random.choice(niveles)
            cur.execute("INSERT INTO evaluacion_hito (id_matricula,id_ra,h1,h2,h3,creado_por,creado_en) VALUES (?,?,?,?,?,?,?)",
                        (id_mat, id_ra, h1, h2, h3, 'seed', ahora))

    # Seguridad: roles de acceso
    roles = [
        (1,'docente','asignacion',0),(2,'coordinador','programa',1),
        (3,'decano','facultad',1),(4,'admin','universidad',1),(5,'analista','universidad',0),
    ]
    cur.executemany("INSERT INTO rol_acceso (id_rol_acceso,nombre,alcance,ve_pii) VALUES (?,?,?,?)", roles)

    # Usuarios de prueba (clave para todos: clave123)
    usuarios = [
        (1,'docente1@usta.edu.co','Docente Uno',1,1,None,None),
        (2,'coordinador@usta.edu.co','Coordinador Programa',2,None,1,1),
        (3,'decano@usta.edu.co','Decano Ingeniería',3,None,None,1),
        (4,'admin@usta.edu.co','Administrador',4,None,None,None),
        (5,'analista@usta.edu.co','Analista',5,None,None,None),
    ]
    for (idu,correo,nombre,rol,iddoc,idprog,idfac) in usuarios:
        cur.execute("""INSERT INTO usuario (id_usuario,correo,nombre,hash_clave,id_rol_acceso,id_docente,id_programa,id_facultad,estado)
                       VALUES (?,?,?,?,?,?,?,?,'activo')""",
                    (idu,correo,nombre,_clave(),rol,iddoc,idprog,idfac))

    # Calidad / metadatos: un par de reglas y fuentes de ejemplo
    cur.execute("INSERT INTO regla_calidad (id_regla,entidad,dimension,expresion,severidad) VALUES (1,'evaluacion_hito','validez','h1,h2,h3 IN (1.5,3.5,5.0)','bloqueante')")
    cur.execute("INSERT INTO fuente_datos (id_fuente,nombre,tipo,responsable,frecuencia_sync) VALUES (1,'ICFES','externa','Admisiones','al ingreso')")

    conn.commit()
    conn.close()
    return "sembrado"
