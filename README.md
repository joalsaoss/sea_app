# SEA — App Streamlit (modelo v3.1, con RBAC)

Reconstrucción del Sistema de Evaluación del Aprendizaje con arquitectura limpia,
el modelo de datos completo (28 tablas en 7 dominios) y control de acceso por roles.

## Ejecutar

```bash
pip install -r requirements.txt
streamlit run app.py
```

La primera ejecución crea el esquema (28 tablas) y siembra datos de muestra.

## Usuarios de prueba (contraseña: `clave123`)

| Correo | Rol | Alcance |
|---|---|---|
| docente1@usta.edu.co | docente | Solo sus espacios |
| coordinador@usta.edu.co | coordinador | Su programa |
| decano@usta.edu.co | decano | Su facultad |
| admin@usta.edu.co | admin | Toda la universidad |
| analista@usta.edu.co | analista | Todo, sin datos personales (PII enmascarada) |

## Arquitectura (capas)

```
config/        settings.py         → configuración central
domain/        calculations.py     → lógica de negocio PURA (VAA, semáforos, brecha)
               models.py           → (opcional) dataclasses de dominio
repository/    db.py               → conexión + esquema (28 tablas). ÚNICO que conoce SQLite
               repositories.py     → acceso a datos + filtrado por rol
               seed.py             → datos de muestra
security/      rbac.py             → roles, guards de página, filtro_por_rol (capa 3)
               auth.py             → autenticación, hashing, guard de sesión
pages/         1_Mis_espacios.py   → el docente elige espacio
               2_Calificar.py      → captura de hitos (corazón de la app)
               3_Dashboard.py      → indicadores por alcance
app.py                             → login y arranque
```

## Las 3 capas del RBAC

1. **Autenticación** (`auth.autenticar`): valida correo + contraseña (hash con salt).
2. **Guard de página** (`auth.requiere_permiso`): primera línea de cada página; `st.stop()`
   si el rol no tiene acceso.
3. **Filtrado por rol** (`rbac.filtro_por_rol`): la protección real. Se aplica en el
   repositorio; el usuario nunca recibe filas fuera de su alcance. Un docente que intenta
   abrir una asignación ajena recibe 0 filas, no un "ocultar" en la UI.

## Modelo de datos — 28 tablas en 7 dominios

Referencia (5) · Maestros (8) · Transaccionales (3) · Métricas (4) ·
Bóveda/PII (2) · Seguridad (2) · Calidad/metadatos (4).

La identidad personal vive en `estudiante_pii` (separada de `estudiante`), e `icfes`
en la bóveda. Los reportes enmascaran PII para roles sin `ve_pii`.

## Lógica de negocio (fuente única: domain/calculations.py)

- VAA = h1·0.20 + h2·0.35 + h3·0.45 (hitos ∈ {1.5, 3.5, 5.0})
- Niveles: Logrado ≥4.5, Comprensión ≥3.0, Recuperación <3.0
- ICFES normalizado: 1.5 + (puntaje/100)·3.5
- Brecha = VAA − ICFES_pond; semáforo Verde/Amarillo/Naranja/Rojo

## Nota

Datos de siembra = DEMO. El piloto es la aplicación: reemplazar por datos reales.
Autenticación local por hash: para producción, usar passlib/bcrypt o Entra ID.
