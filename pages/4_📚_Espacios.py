"""
Espacios académicos, resultados de aprendizaje y dimensiones.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from database import (
    get_espacios, get_ras, get_conn,
    get_periodos, get_periodo_activo,
    get_resumen_por_espacio,
)
from calculations import CLR

st.set_page_config(
    page_title="Espacios Académicos — SEA",
    page_icon="📚",
    layout="wide",
)

st.title("📚 Espacios Académicos y Currículo")
st.caption("Estructura curricular: espacios, resultados de aprendizaje y dimensiones")

# ── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### Período")
    periodos_df = get_periodos()
    periodo_activo = get_periodo_activo()
    opciones = periodos_df["codigo"].tolist() if not periodos_df.empty else []
    default_idx = 0
    if periodo_activo and periodo_activo["codigo"] in opciones:
        default_idx = opciones.index(periodo_activo["codigo"])
    sel_periodo = st.selectbox("Período", opciones, index=default_idx)
    id_periodo = int(periodos_df.loc[periodos_df["codigo"] == sel_periodo, "id_periodo"].iloc[0])

    st.divider()
    vista = st.radio("Vista", ["Mapa curricular", "Detalle por espacio", "Dimensiones"])

# ── Datos ───────────────────────────────────────────────────────────────────
df_esp = get_espacios()
df_resumen = get_resumen_por_espacio(id_periodo)


# ═══════════════════════════════════════════════════════════════════════════
# MAPA CURRICULAR
# ═══════════════════════════════════════════════════════════════════════════
if vista == "Mapa curricular":
    st.subheader("Mapa curricular — Ingeniería Electrónica")

    # Organizar por tercio y semestre
    tercios = df_esp["tercio"].unique()

    for tercio in sorted(tercios):
        label = f"{'1°' if tercio==1 else '2°' if tercio==2 else '3°'} Tercio"
        st.markdown(f"### {label}")

        df_t = df_esp[df_esp["tercio"] == tercio].sort_values("semestre")

        # VAA del período por espacio
        vaa_map = {}
        if not df_resumen.empty:
            vaa_map = df_resumen.set_index("espacio")["vaa_prom"].to_dict()

        cols = st.columns(min(len(df_t), 4))
        for i, (_, row) in enumerate(df_t.iterrows()):
            vaa_esp = vaa_map.get(row["nombre"])
            vaa_str = f"{vaa_esp:.2f}" if vaa_esp else "—"
            if vaa_esp:
                if vaa_esp >= 3.7:
                    bg, fg = "#EAF3DE", "#27500A"
                elif vaa_esp >= 3.0:
                    bg, fg = "#FAEEDA", "#633806"
                else:
                    bg, fg = "#FCEBEB", "#791F1F"
            else:
                bg, fg = "#F1EFE8", "#444441"

            with cols[i % 4]:
                st.markdown(f"""
                <div style="background:{bg};border-radius:8px;padding:.9rem 1rem;
                             margin-bottom:.6rem;border:0.5px solid #D3D1C7">
                  <div style="font-size:.72rem;color:#888780;margin-bottom:.2rem">
                    Sem {row.semestre} · {row.creditos} créditos
                  </div>
                  <div style="font-weight:600;font-size:.9rem;color:{fg};margin-bottom:.3rem">
                    {row.nombre}
                  </div>
                  <div style="font-size:.78rem;color:#5F5E5A">
                    {row.n_ras} RA{'s' if row.n_ras != 1 else ''} &nbsp;|&nbsp;
                    VAA: <b style="color:{fg}">{vaa_str}</b>
                  </div>
                </div>
                """, unsafe_allow_html=True)
        st.markdown("")

    # Tabla resumen
    st.divider()
    st.subheader("Resumen por espacio — período " + sel_periodo)
    if not df_resumen.empty:
        st.dataframe(
            df_resumen.style.format({
                "vaa_prom": "{:.2f}",
                "pct_logrado": "{:.1f}%",
                "pct_refuerzo": "{:.1f}%",
            }).background_gradient(subset=["vaa_prom"], cmap="RdYlGn", vmin=1.5, vmax=5.0),
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("No hay evaluaciones para este período.")


# ═══════════════════════════════════════════════════════════════════════════
# DETALLE POR ESPACIO
# ═══════════════════════════════════════════════════════════════════════════
elif vista == "Detalle por espacio":
    st.subheader("Detalle por espacio académico")

    if df_esp.empty:
        st.warning("No hay espacios registrados.")
        st.stop()

    sel_esp = st.selectbox("Espacio académico", df_esp["nombre"].tolist())
    row_esp = df_esp[df_esp["nombre"] == sel_esp].iloc[0]
    id_esp = int(row_esp["id_espacio"])

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Semestre", row_esp["semestre"])
    col2.metric("Tercio", row_esp["tercio"])
    col3.metric("Créditos", row_esp["creditos"])
    col4.metric("Resultados de Aprendizaje", row_esp["n_ras"])

    # VAA del período
    if not df_resumen.empty:
        r = df_resumen[df_resumen["espacio"] == sel_esp]
        if not r.empty:
            r = r.iloc[0]
            st.markdown(f"""
            **Período {sel_periodo}:**
            VAA promedio = **{r.vaa_prom:.2f}** &nbsp;|&nbsp;
            % Logrado = **{r.pct_logrado:.1f}%** &nbsp;|&nbsp;
            % Refuerzo = **{r.pct_refuerzo:.1f}%**
            """)

    # RAs
    st.markdown("**Resultados de Aprendizaje**")
    ras_df = get_ras(id_esp)
    if not ras_df.empty:
        for _, ra in ras_df.iterrows():
            st.markdown(f"""
            <div style="background:#F1EFE8;border-radius:6px;padding:.7rem 1rem;
                         margin-bottom:.4rem;border-left:3px solid #1D9E75">
              <span style="font-size:.72rem;color:#888780">RA {ra.id_ra}</span><br>
              <span style="font-size:.9rem;color:#2C2C2A">{ra.descripcion_ra}</span><br>
              <span style="font-size:.78rem;color:#5F5E5A">
                Dimensión: <b>{ra.dimension}</b> &nbsp;·&nbsp; ICFES: {ra.comp_icfes_asoc}
              </span>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("No hay RAs registrados para este espacio.")

    # Hitos config
    st.markdown("**Configuración de hitos** (pesos de evaluación)")
    hitos_data = {
        "Hito": ["H1", "H2", "H3"],
        "Peso": ["20%", "35%", "45%"],
        "Niveles válidos": ["1.5 / 3.5 / 5.0", "1.5 / 3.5 / 5.0", "1.5 / 3.5 / 5.0"],
        "Significado": [
            "Diagnóstico inicial (Recuperación / Comprensión / Logrado)",
            "Evaluación intermedia (mayor peso formativo)",
            "Evaluación final (mayor peso sumativo)",
        ],
    }
    st.dataframe(pd.DataFrame(hitos_data), use_container_width=True, hide_index=True)


# ═══════════════════════════════════════════════════════════════════════════
# DIMENSIONES
# ═══════════════════════════════════════════════════════════════════════════
elif vista == "Dimensiones":
    st.subheader("Dimensiones de competencias")
    st.caption("Marco de progresión desde ICFES Saber 11 hasta competencias profesionales")

    conn = get_conn()
    dims = conn.execute(
        "SELECT * FROM dimension ORDER BY tercio"
    ).fetchall()
    conn.close()

    comp_icfes_base = ["Matemática, Ciencias Naturales, Lectura Crítica"]
    icfes_labels = ["Razonamiento y Arg.", "Explicación de Fenómenos", "Dimensión Sistémica"]

    # Diagrama de progresión
    st.markdown("""
    <div style="display:flex;gap:8px;align-items:stretch;margin-bottom:1.5rem">
      <div style="flex:1;background:#E3F2FD;border-radius:8px;padding:1rem;border:0.5px solid #90CAF9">
        <div style="font-size:.72rem;font-weight:600;color:#1565C0;margin-bottom:.4rem">
          DIAGNÓSTICO INICIAL — ICFES Saber 11
        </div>
        <div style="font-size:.85rem;color:#1A237E;line-height:1.5">
          📐 Matemática<br>🔬 Ciencias Naturales<br>📖 Lectura Crítica
        </div>
      </div>
      <div style="display:flex;align-items:center;font-size:1.4rem;color:#888780">→</div>
    """, unsafe_allow_html=True)

    dim_colors = ["#EAF3DE", "#FAEEDA", "#E3F2FD"]
    dim_border = ["#27500A", "#633806", "#1565C0"]

    for i, dim in enumerate(dims):
        color = dim_colors[i % len(dim_colors)]
        border = dim_border[i % len(dim_border)]
        tercio_label = f"{'1°' if dim['tercio']==1 else '2°' if dim['tercio']==2 else '3°'} Tercio"
        sems = "Sem 1–3" if dim["tercio"] == 1 else "Sem 4–6" if dim["tercio"] == 2 else "Sem 7–10"

        st.markdown(f"""
        <div style="background:{color};border-radius:8px;padding:1.2rem;
                     border:0.5px solid #D3D1C7;border-left:4px solid {border};
                     margin-bottom:.8rem">
          <div style="font-size:.72rem;font-weight:600;color:{border};margin-bottom:.3rem">
            {tercio_label} · {sems}
          </div>
          <div style="font-weight:600;font-size:.95rem;color:#2C2C2A;margin-bottom:.3rem">
            {dim['nombre_dim']}
          </div>
          <div style="font-size:.82rem;color:#5F5E5A">
            {dim['descripcion']}
          </div>
          <div style="font-size:.75rem;color:#888780;margin-top:.4rem">
            Competencia ICFES base: {dim['comp_icfes']}
          </div>
        </div>
        """, unsafe_allow_html=True)

    # Tabla de fórmula VAA
    st.divider()
    st.markdown("**Fórmula VAA y niveles de logro**")
    formula_data = {
        "Hito": ["H1 — Diagnóstico", "H2 — Proceso", "H3 — Resultado"],
        "Peso": [0.20, 0.35, 0.45],
        "Recuperación (1.5)": [0.30, 0.525, 0.675],
        "Comprensión (3.5)": [0.70, 1.225, 1.575],
        "Logrado (5.0)": [1.00, 1.750, 2.250],
    }
    df_formula = pd.DataFrame(formula_data)
    st.dataframe(
        df_formula.style.format({
            "Peso": "{:.0%}",
            "Recuperación (1.5)": "{:.3f}",
            "Comprensión (3.5)": "{:.3f}",
            "Logrado (5.0)": "{:.3f}",
        }),
        use_container_width=True,
        hide_index=True,
    )
    st.markdown("""
    **VAA = H1×0.20 + H2×0.35 + H3×0.45**

    | Nivel | Rango VAA |
    |-------|-----------|
    | 🟢 Logrado | VAA ≥ 4.5 |
    | 🟡 Comprensión | 3.0 ≤ VAA < 4.5 |
    | 🔴 Recuperación | VAA < 3.0 |
    """)
