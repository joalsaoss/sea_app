# SEA — Sistema de Evaluación Académica

Aplicación web construida con [Streamlit](https://streamlit.io/) para el seguimiento y trazabilidad de competencias de estudiantes de Ingeniería Electrónica, mediante hitos de aprendizaje (H1/H2/H3) y su cruce con los puntajes ICFES Saber 11.

## Descripción general

El SEA permite a un coordinador académico:

- Registrar y consultar evaluaciones de **Resultados de Aprendizaje (RA)** por estudiante, período y espacio académico, usando una escala de tres hitos progresivos.
- Calcular el **VAA (Valor de Aprendizaje Alcanzado)**, un promedio ponderado de los tres hitos.
- Comparar el desempeño de cada estudiante contra su puntaje ICFES normalizado, mediante un semáforo de brecha.
- Gestionar el currículo (espacios académicos, RAs y dimensiones de competencia).
- Administrar estudiantes y sus puntajes ICFES.
- Importar evaluaciones de forma masiva desde planillas Excel diligenciadas por los docentes, y exportar plantillas en blanco para ellos.

### Escala de evaluación por hito

| Valor | Nivel | Descripción |
|-------|-------|-------------|
| 1.5 | Recuperación | Dificultades fundamentales para alcanzar el logro esperado. |
| 3.5 | Comprensión | Comprende los conceptos y los aplica con errores menores. |
| 5.0 | Logrado | Dominio completo del resultado de aprendizaje. |

**VAA = H1 × 20% + H2 × 35% + H3 × 45%**
Logrado ≥ 4.5 · Comprensión ≥ 3.0 · Recuperación < 3.0

### Semáforo de brecha ICFES

El puntaje ICFES (escala 0-100) se normaliza a la escala SEA (1.5-5.0) y se compara contra el VAA promedio del estudiante:

| Brecha (VAA − ICFES normalizado) | Semáforo |
|---|---|
| > 1.0 | Verde |
| 0.0 a 1.0 | Amarillo |
| -1.5 a 0.0 | Naranja |
| < -1.5 | Rojo |

## Estructura del proyecto

```
sea_app/
├── app.py                          # Página de inicio / navegación
├── database.py                     # Esquema SQLite y operaciones CRUD
├── calculations.py                 # Lógica de negocio: VAA, niveles, semáforos
├── seed_data.py                    # Datos de demostración (período 2024-2)
├── requirements.txt
├── .streamlit/config.toml          # Tema de la aplicación
├── sea.db                          # Base de datos SQLite (se genera/usa en runtime)
└── pages/
    ├── 1_📊_Dashboard.py           # KPIs, distribución VAA, brecha ICFES, semáforo
    ├── 2_📝_Evaluaciones.py        # Registro y consulta de hitos por estudiante/RA
    ├── 3_👥_Estudiantes.py         # Gestión de estudiantes y puntajes ICFES
    ├── 4_📚_Espacios.py            # Currículo: espacios académicos, RAs, dimensiones
    └── 5_📥_Importar.py            # Carga masiva desde Excel / exportar plantillas
```

## Modelo de datos

La base de datos SQLite (`sea.db`) contiene las siguientes tablas principales:

- **periodo** — períodos académicos (año, semestre, activo).
- **dimension** — dimensiones de competencia agrupadas por tercio de la carrera.
- **espacio_academico** — asignaturas/espacios curriculares.
- **resultado_aprendizaje** — RAs asociados a cada espacio académico y dimensión.
- **docente** — docentes responsables de cada espacio.
- **estudiante** — estudiantes del programa.
- **icfes_estudiante** — puntajes ICFES (matemáticas, lectura, ciencias) por estudiante.
- **planilla_control** — control de planillas Excel generadas/devueltas por docente.
- **evaluacion_hito** — registro de H1/H2/H3 y VAA por estudiante, RA y período.
- **rol_estudiante** — rol del estudiante en el período (regular, monitor, investigador junior).

## Instalación

Requiere Python 3.10+.

```bash
pip install -r requirements.txt
```

Dependencias principales: `streamlit`, `pandas`, `plotly`, `openpyxl`.

## Ejecución

```bash
streamlit run app.py
```

Al iniciar, la aplicación crea automáticamente el esquema de la base de datos (`sea.db`) si no existe, y la puebla con datos de demostración del período 2024-2 (25 estudiantes, 8 espacios académicos, 16 RAs) si está vacía.

Para poblar la base de datos manualmente sin levantar la app:

```bash
python seed_data.py
```

## Importación de planillas Excel

La página **Importar** espera archivos `.xlsx` con:

- Una hoja `Evaluacion` con columnas `documento`, `nombre` y grupos de columnas `H1`/`H2`/`H3` por cada RA.
- Los valores de hitos deben ser exclusivamente **1.5**, **3.5** o **5.0**.
- Una hoja opcional `_META` con metadatos (`id_espacio`, `periodo`, `n_ras`).

Desde la misma página se puede generar y descargar una plantilla en blanco para que los docentes la diligencien.
