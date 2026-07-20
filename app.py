"""
app.py — Página de inicio del SEA (Sistema de Evaluación Académica).
"""

import streamlit as st
from database import init_db, db_is_seeded
from seed_data import seed

st.set_page_config(
    page_title="SEA — Sistema de Evaluación Académica",
    page_icon="📐",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inicializar DB al arrancar
init_db()
if not db_is_seeded():
    with st.spinner("Inicializando datos de demostración..."):
        seed()

# ── Estilos ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
.hero { padding: 2rem 0 1rem 0; }
.hero h1 { font-size: 2rem; font-weight: 600; color: #2C2C2A; margin-bottom: .25rem; }
.hero p  { color: #5F5E5A; font-size: 1rem; margin-top: 0; }
.nav-card {
    background: #F1EFE8;
    border-radius: 10px;
    padding: 1.25rem 1.5rem;
    height: 100%;
    border: 0.5px solid #D3D1C7;
    transition: border-color .2s;
}
.nav-card:hover { border-color: #1D9E75; }
.nav-card h3 { margin: .4rem 0 .2rem; font-size: 1rem; color: #2C2C2A; }
.nav-card p  { font-size: .85rem; color: #5F5E5A; margin: 0; }
.nav-icon    { font-size: 1.8rem; }
.badge {
    display: inline-block; padding: 2px 10px; border-radius: 10px;
    font-size: .75rem; font-weight: 500;
}
.badge-green  { background:#EAF3DE; color:#27500A; }
.badge-amber  { background:#FAEEDA; color:#633806; }
.badge-red    { background:#FCEBEB; color:#791F1F; }
</style>
""", unsafe_allow_html=True)

# ── Encabezado ─────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <h1>📐 Sistema de Evaluación Académica — SEA</h1>
  <p>Ingeniería Electrónica · Trazabilidad de competencias por hitos de aprendizaje</p>
</div>
""", unsafe_allow_html=True)

st.divider()

# ── Tarjetas de navegación ─────────────────────────────────────────────────
col1, col2, col3, col4, col5 = st.columns(5)

pages = [
    ("📊", "Dashboard", "KPIs, gráficas de distribución VAA, brecha ICFES y semáforo general.", "pages/1_📊_Dashboard.py"),
    ("📝", "Evaluaciones", "Ingreso y consulta de hitos H1/H2/H3 por estudiante, RA y período.", "pages/2_📝_Evaluaciones.py"),
    ("👥", "Estudiantes", "Gestión de estudiantes y puntajes ICFES Saber 11.", "pages/3_👥_Estudiantes.py"),
    ("📚", "Espacios Académicos", "Currículo: espacios, resultados de aprendizaje y dimensiones.", "pages/4_📚_Espacios.py"),
    ("📥", "Importar", "Carga masiva desde planillas Excel de docentes.", "pages/5_📥_Importar.py"),
]

for col, (icon, title, desc, _) in zip([col1, col2, col3, col4, col5], pages):
    with col:
        st.markdown(f"""
        <div class="nav-card">
          <div class="nav-icon">{icon}</div>
          <h3>{title}</h3>
          <p>{desc}</p>
        </div>
        """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Resumen rápido del período activo ─────────────────────────────────────
from database import get_periodo_activo, get_kpis

periodo = get_periodo_activo()
if periodo:
    kpis = get_kpis(periodo["id_periodo"])
    st.subheader(f"Resumen período activo: {periodo['codigo']}")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("VAA Promedio", f"{kpis['vaa_prom']:.2f}", help="Escala 1.5 – 5.0")
    c2.metric("Estudiantes", kpis["n_estudiantes"])
    c3.metric("Evaluaciones", kpis["total_eval"])
    c4.metric("% Logrado", f"{kpis['pct_logrado']}%", help="VAA ≥ 4.5")
    c5.metric("% Requieren refuerzo", f"{kpis['pct_refuerzo']}%",
              delta=f"-{kpis['pct_refuerzo']}%" if kpis['pct_refuerzo'] > 0 else None,
              delta_color="inverse", help="VAA < 3.0")

# ── Escala de evaluación ───────────────────────────────────────────────────
st.divider()
st.subheader("Escala de evaluación por hito")

col_a, col_b, col_c = st.columns(3)
with col_a:
    st.markdown("""
    <div style="background:#FCEBEB;border-radius:8px;padding:1rem">
      <b style="color:#791F1F">Recuperación — 1.5</b><br>
      <span style="font-size:.88rem;color:#5F5E5A">
        El estudiante muestra dificultades fundamentales para alcanzar el logro esperado.
        Requiere apoyo adicional.
      </span>
    </div>
    """, unsafe_allow_html=True)

with col_b:
    st.markdown("""
    <div style="background:#FAEEDA;border-radius:8px;padding:1rem">
      <b style="color:#633806">Comprensión — 3.5</b><br>
      <span style="font-size:.88rem;color:#5F5E5A">
        El estudiante comprende los conceptos y los aplica con errores menores.
        En proceso de afianzamiento.
      </span>
    </div>
    """, unsafe_allow_html=True)

with col_c:
    st.markdown("""
    <div style="background:#EAF3DE;border-radius:8px;padding:1rem">
      <b style="color:#27500A">Logrado — 5.0</b><br>
      <span style="font-size:.88rem;color:#5F5E5A">
        El estudiante demuestra dominio completo del resultado de aprendizaje
        con solidez y autonomía.
      </span>
    </div>
    """, unsafe_allow_html=True)

st.caption("VAA = H1 × 20 % + H2 × 35 % + H3 × 45 %  ·  Logrado ≥ 4.5  ·  Comprensión ≥ 3.0  ·  Recuperación < 3.0")
