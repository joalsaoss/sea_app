"""
seed.py — Datos de muestra ENRIQUECIDOS para ver la diferenciación por rol.
2 programas (para el decano), espacios con perfiles de desempeño distintos
(para el coordinador), y estudiantes en riesgo concretos (para el docente).
DEMO: reemplazar por datos institucionales reales.
"""
from __future__ import annotations
import random
from datetime import datetime

from repository.db import get_conn, tabla_vacia
from security.auth import hash_clave

random.seed(42)

NOMBRES = ["Ana","Carlos","Diana","Esteban","Felipe","Gabriela","Hugo","Irene","Julián",
           "Karen","Luis","María","Nicolás","Olga","Pablo","Rocío","Santiago","Tatiana",
           "Uriel","Valentina","William","Ximena","Yeison","Zoe","Andrés","Beatriz"]
APELLIDOS = ["Rodríguez","Martínez","Gómez","López","Díaz","Vargas","Sánchez","Castro",
             "Ramírez","Torres","Niño","Peña","Rojas","Acuña","Prieto","Cárdenas","Mora"]

# Perfil de desempeño por espacio → sesga el sorteo de hitos
PERFIL = {"alto":[5.0,5.0,5.0,3.5,3.5,1.5], "medio":[5.0,3.5,3.5,3.5,1.5,1.5],
          "bajo":[3.5,1.5,1.5,1.5,3.5,1.5]}


def _hito(perfil): return random.choice(PERFIL[perfil])
def _clave(c="clave123"): return hash_clave(c)
def _nombre(): return f"{random.choice(APELLIDOS)} {random.choice(APELLIDOS)} {random.choice(NOMBRES)}"


def sembrar():
    if not tabla_vacia("periodo"):
        return "ya sembrado"
    conn = get_conn(); cur = conn.cursor()
    ahora = datetime.now().isoformat(timespec="seconds")

    # Referencia
    cur.execute("INSERT INTO tipo_vinculacion (id_vinculacion,codigo,nombre,dedicacion) VALUES (1,'PLANTA','Planta','Tiempo completo')")
    cur.execute("INSERT INTO periodo (id_periodo,codigo,anio,semestre,estado) VALUES (1,'2024-2',2024,2,'activo')")

    # Jerarquía: 1 universidad, 1 facultad, 2 PROGRAMAS
    cur.execute("INSERT INTO universidad (id_universidad,nombre) VALUES (1,'Universidad Santo Tomás')")
    cur.execute("INSERT INTO facultad (id_facultad,id_universidad,nombre) VALUES (1,1,'Facultad de Ingeniería')")
    cur.execute("INSERT INTO programa (id_programa,id_facultad,nombre,snies) VALUES (1,1,'Ingeniería Electrónica','12345')")
    cur.execute("INSERT INTO programa (id_programa,id_facultad,nombre,snies) VALUES (2,1,'Ingeniería de Sistemas','67890')")

    # Competencias (por programa)
    comps = [(1,1,'RA-CN','Explicación de fenómenos',1),(2,1,'RA-MAT','Razonamiento cuantitativo',1),
             (3,2,'RA-SIS','Pensamiento sistémico',1),(4,2,'RA-ALG','Razonamiento algorítmico',1)]
    cur.executemany("INSERT INTO competencia (id_competencia,id_programa,codigo,nombre,tercio) VALUES (?,?,?,?,?)", comps)

    # Espacios: 3 de Electrónica + 3 de Sistemas, con perfil de desempeño
    #   (id, prog, nombre, sem, tercio, cred, comp_icfes, dimension, PERFIL)
    espacios = [
        (1,1,'Fundamentos de Electrónica',1,1,3,'Ciencias Naturales','Explicación de Fenómenos','alto'),
        (2,1,'Lógica Computacional',1,1,3,'Matemáticas','Razonamiento y Argumentación','medio'),
        (3,1,'Arquitectura de Computadores',3,1,3,'Lectura Crítica','Dimensión Sistémica','bajo'),
        (4,2,'Programación I',1,1,3,'Matemáticas','Razonamiento Algorítmico','alto'),
        (5,2,'Estructuras de Datos',2,1,3,'Matemáticas','Razonamiento Algorítmico','bajo'),
        (6,2,'Bases de Datos',3,1,3,'Lectura Crítica','Pensamiento Sistémico','medio'),
    ]
    perfil_esp = {}
    for (idx,prog,nom,sem,ter,cr,ci,dim,perf) in espacios:
        cur.execute("INSERT INTO espacio_academico (id_espacio,id_programa,nombre,semestre,tercio,creditos,comp_icfes,dimension) VALUES (?,?,?,?,?,?,?,?)",
                    (idx,prog,nom,sem,ter,cr,ci,dim))
        perfil_esp[idx] = perf

    # RAs: 2 por espacio
    ra_id = 1; ras = []
    comp_de_prog = {1:1, 2:3}  # competencia base por programa (simplificado)
    for (idx,prog,*_ ) in espacios:
        for k in (1,2):
            ras.append((ra_id, idx, comp_de_prog[prog], f'RA{k}', f'Resultado de aprendizaje {k} — {[e for e in espacios if e[0]==idx][0][2]}'))
            ra_id += 1
    cur.executemany("INSERT INTO resultado_aprendizaje (id_ra,id_espacio,id_competencia,codigo,descripcion) VALUES (?,?,?,?,?)", ras)

    # Hito config (3 por RA)
    hid = 1; hitos = []
    for (rid,*_ ) in ras:
        for numero,peso in ((1,0.20),(2,0.35),(3,0.45)):
            hitos.append((hid,rid,numero,peso)); hid += 1
    cur.executemany("INSERT INTO hito_config (id_hito,id_ra,numero,peso) VALUES (?,?,?,?)", hitos)

    # Docentes: 5 (1-3 Electrónica, 4-5 Sistemas)
    for d in range(1,6):
        cur.execute("INSERT INTO docente (id_docente,id_facultad,id_vinculacion) VALUES (?,?,1)", (d,1))

    # Estudiantes + PII + ICFES: 80 (40 por programa). ICFES con dispersión realista.
    for i in range(1,81):
        prog = 1 if i <= 40 else 2
        cur.execute("INSERT INTO estudiante (id_estudiante,id_programa,cohorte,estado) VALUES (?,?,?,?)",(i,prog,'2024','activo'))
        cur.execute("INSERT INTO estudiante_pii (id_estudiante,nombre,documento,contacto) VALUES (?,?,?,?)",
                    (i,_nombre(),f"10{random.randint(10000000,99999999)}",f"est{i}@usta.edu.co"))
        base = random.gauss(62,11)
        def p(): return max(35,min(95,round(base+random.gauss(0,7))))
        cur.execute("INSERT INTO icfes (id_icfes,id_estudiante,puntaje_mat,puntaje_lect,puntaje_cien) VALUES (?,?,?,?,?)",
                    (i,i,p(),p(),p()))

    # Asignaciones: cada espacio con un docente
    #  Electrónica: D01→esp1, D01→esp3, D02→esp2 | Sistemas: D04→esp4, D04→esp5, D05→esp6
    asigs = [(1,1,1),(2,1,3),(3,2,2),(4,4,4),(5,4,5),(6,5,6)]
    esp_de_asig = {}
    for (ida,idd,ide) in asigs:
        cur.execute("INSERT INTO asignacion_docente (id_asignacion,id_docente,id_espacio,id_periodo,grupo,creado_por,creado_en) VALUES (?,?,?,?,?,?,?)",
                    (ida,idd,ide,1,'G1','seed',ahora))
        esp_de_asig[ida] = ide

    # Matrículas: repartir estudiantes por programa entre sus espacios
    mid = 1; matric_de_asig = {a:[] for a in esp_de_asig}
    est_prog1 = list(range(1,41)); est_prog2 = list(range(41,81))
    reparto = {1:est_prog1[:20], 2:est_prog1[20:30], 3:est_prog1[30:40],
               4:est_prog2[:20], 5:est_prog2[20:30], 6:est_prog2[30:40]}
    for ida,ests in reparto.items():
        for e in ests:
            cur.execute("INSERT INTO matricula (id_matricula,id_estudiante,id_espacio,id_periodo,id_asignacion,creado_por,creado_en) VALUES (?,?,?,?,?,?,?)",
                        (mid,e,esp_de_asig[ida],1,ida,'seed',ahora))
            matric_de_asig[ida].append(mid); mid += 1

    # Evaluaciones: TODOS los espacios evaluados, sesgados por el perfil del espacio.
    for ida, mats in matric_de_asig.items():
        perf = perfil_esp[esp_de_asig[ida]]
        ras_esp = [r[0] for r in ras if r[1] == esp_de_asig[ida]]
        for id_mat in mats:
            # ~85% de los estudiantes evaluados (deja algunos sin evaluar → realismo)
            if random.random() < 0.15:
                continue
            for id_ra in ras_esp:
                cur.execute("INSERT INTO evaluacion_hito (id_matricula,id_ra,h1,h2,h3,creado_por,creado_en) VALUES (?,?,?,?,?,?,?)",
                            (id_mat,id_ra,_hito(perf),_hito(perf),_hito(perf),'seed',ahora))

    # Seguridad: roles
    roles = [(1,'docente','asignacion',1),(2,'coordinador','programa',1),
             (3,'decano','facultad',1),(4,'admin','universidad',1),(5,'analista','universidad',0)]
    cur.executemany("INSERT INTO rol_acceso (id_rol_acceso,nombre,alcance,ve_pii) VALUES (?,?,?,?)", roles)

    # Usuarios de prueba (clave123). 2 coordinadores (uno por programa) para ver diferenciación.
    usuarios = [
        (1,'docente1@usta.edu.co','Docente Electrónica',1,1,None,None),
        (2,'docente4@usta.edu.co','Docente Sistemas',1,4,None,None),
        (3,'coordinador@usta.edu.co','Coordinador Electrónica',2,None,1,1),
        (4,'coordinador2@usta.edu.co','Coordinador Sistemas',2,None,2,1),
        (5,'decano@usta.edu.co','Decano Ingeniería',3,None,None,1),
        (6,'admin@usta.edu.co','Administrador',4,None,None,None),
        (7,'analista@usta.edu.co','Analista',5,None,None,None),
    ]
    for (idu,correo,nombre,rol,iddoc,idprog,idfac) in usuarios:
        cur.execute("INSERT INTO usuario (id_usuario,correo,nombre,hash_clave,id_rol_acceso,id_docente,id_programa,id_facultad,estado) VALUES (?,?,?,?,?,?,?,?,'activo')",
                    (idu,correo,nombre,_clave(),rol,iddoc,idprog,idfac))

    # Calidad / metadatos (ejemplo)
    cur.execute("INSERT INTO regla_calidad (id_regla,entidad,dimension,expresion,severidad) VALUES (1,'evaluacion_hito','validez','h1,h2,h3 IN (1.5,3.5,5.0)','bloqueante')")
    cur.execute("INSERT INTO fuente_datos (id_fuente,nombre,tipo,responsable,frecuencia_sync) VALUES (1,'ICFES','externa','Admisiones','al ingreso')")

    conn.commit(); conn.close()
    return "sembrado"
