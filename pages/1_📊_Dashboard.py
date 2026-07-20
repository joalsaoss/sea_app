"""
Dashboard principal — KPIs, gráficas de distribución y semáforos.
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from database import (
    get_periodos, get_periodo_activo, set_periodo_activo,
    get_kpis, get_evaluaciones, get_resumen_por_espacio,
    get_resumen_por_estudiante, get_progresion_hitos,
    get_regresion_cognitiva,
)
from calculations import CLR, nivel_vaa, bg_nivel, color_nivel

st.set_page_config(
    page_title="Dashboard — SEA",
    page_icon="📊",
    layout="wide",
)

st.markdown("""
<style>
.kpi-card {
    background: #F1EFE8; border-radius: 10px; padding: 1rem 1.2rem;
    border: 0.5px solid #D3D1C7;
}
.kpi-label { font-size:.78rem; color:#5F5E5A; margin-bottom:.15rem; }
.kpi-value { font-size:1.8rem; font-weight:600; color:#2C2C2A; line-height:1; }
.kpi-sub   { font-size:.72rem; color:#888780; margin-top:.2rem; }
.section-title { font-size:.72rem; font-weight:500; text-transform:uppercase;
                 letter-spacing:.07em; color:#888780; margin-bottom:.6rem; }
</style>
""", unsafe_allow_html=True)

# ── Selector de período ─────────────────────────────────────────────────────
periodos_df = get_periodos()
periodo_activo = get_periodo_activo()

with st.sidebar:
    st.markdown("### Período")
    if periodos_df.empty:
        st.warning("No hay períodos registrados.")
        st.stop()
    opciones = periodos_df["codigo"].tolist()
    default_idx = 0
    if periodo_activo:
        try:
            default_idx = opciones.index(periodo_activo["codigo"])
        except ValueError:
            pass
    sel_periodo = st.selectbox("Período", opciones, index=default_idx)
    id_periodo = int(periodos_df.loc[periodos_df["codigo"] == sel_periodo, "id_periodo"].iloc[0])

    if periodo_activo and periodo_activo["codigo"] != sel_periodo:
        if st.button("Establecer como activo"):
            set_periodo_activo(id_periodo)
            st.rerun()

    st.divider()
    st.markdown("### Filtros")
    sel_tercio = st.selectbox("Tercio", ["Todos", "1° Tercio (sem 1–3)", "2° Tercio (sem 4–6)"])

# ── Carga de datos ──────────────────────────────────────────────────────────
kpis       = get_kpis(id_periodo)
df_est     = get_resumen_por_estudiante(id_periodo)
df_esp     = get_resumen_por_espacio(id_periodo)
df_hitos   = get_progresion_hitos(id_periodo)
df_reg     = get_regresion_cognitiva(id_periodo)

# Aplicar filtro de tercio
if sel_tercio != "Todos" and not df_esp.empty:
    t = 1 if "1°" in sel_tercio else 2
    df_esp = df_esp[df_esp["tercio"] == t]

st.title("📊 Dashboard SEA")
st.caption(f"Período: **{sel_periodo}** · {kpis['total_eval']} evaluaciones registradas")
st.divider()

# ── KPIs ────────────────────────────────────────────────────────────────────
st.markdown('<div class="section-title">Resumen del período</div>', unsafe_allow_html=True)
c1, c2, c3, c4 = st.columns(4)

def kpi_card(col, label, value, sub, color="#2C2C2A"):
    col.markdown(f"""
    <div class="kpi-card">
      <div class="kpi-label">{label}</div>
      <div class="kpi-value" style="color:{color}">{value}</div>
      <div class="kpi-sub">{sub}</div>
    </div>
    """, unsafe_allow_html=True)

kpi_card(c1, "VAA Promedio", f"{kpis['vaa_prom']:.2f}", "escala 1.5 – 5.0")
kpi_card(c2, "Estudiantes", kpis["n_estudiantes"], "con evaluaciones en el período")
kpi_card(c3, "% Logrado", f"{kpis['pct_logrado']}%", "VAA ≥ 4.5", "#27500A")
kpi_card(c4, "Requieren refuerzo", f"{kpis['pct_refuerzo']}%", "VAA < 3.0", "#791F1F")

st.markdown("<br>", unsafe_allow_html=True)

# ── Fila 2: Progresión hitos + Distribución VAA ────────────────────────────
col_l, col_r = st.columns([3, 2])

with col_l:
    st.markdown("**Progresión por hito — distribución de niveles**")
    if not df_hitos.empty:
        row = df_hitos.iloc[0]
        h1t = row.h1_rec + row.h1_com + row.h1_log or 1
        h2t = row.h2_rec + row.h2_com + row.h2_log or 1
        h3t = row.h3_rec + row.h3_com + row.h3_log or 1

        fig = go.Figure()
        for lvl, color, h1v, h2v, h3v in [
            ("Recuperación", CLR["rec"], row.h1_rec, row.h2_rec, row.h3_rec),
            ("Comprensión",  CLR["com"], row.h1_com, row.h2_com, row.h3_com),
            ("Logrado",      CLR["log"], row.h1_log, row.h2_log, row.h3_log),
        ]:
            fig.add_trace(go.Bar(
                name=lvl,
                x=["H1 (20%)", "H2 (35%)", "H3 (45%)"],
                y=[round(h1v/h1t*100), round(h2v/h2t*100), round(h3v/h3t*100)],
                marker_color=color,
                marker_line_width=0,
                text=[f"{round(h1v/h1t*100)}%", f"{round(h2v/h2t*100)}%", f"{round(h3v/h3t*100)}%"],
                textposition="inside",
                textfont=dict(size=11, color="white"),
            ))
        fig.update_layout(
            barmode="stack", height=250,
            margin=dict(l=0, r=0, t=10, b=0),
            legend=dict(orientation="h", y=-0.15, x=0, font=dict(size=11)),
            yaxis=dict(ticksuffix="%", range=[0, 100], gridcolor="#EBEBEB"),
            xaxis=dict(tickfont=dict(size=11)),
            plot_bgcolor="white", paper_bgcolor="white",
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Sin datos de hitos para este período.")

with col_r:
    st.markdown("**Distribución VAA**")
    if not df_hitos.empty:
        row = df_hitos.iloc[0]
        total = row.h3_rec + row.h3_com + row.h3_log  # proxy por H3

        # Calcular desde evaluaciones
        from database import get_evaluaciones
        df_ev = get_evaluaciones(id_periodo)
        if not df_ev.empty:
            vaa_vals = df_ev["vaa"].dropna()
            n_rec = (vaa_vals < 3.0).sum()
            n_com = ((vaa_vals >= 3.0) & (vaa_vals < 4.5)).sum()
            n_log = (vaa_vals >= 4.5).sum()
            fig2 = go.Figure(go.Pie(
                labels=["Recuperación", "Comprensión", "Logrado"],
                values=[n_rec, n_com, n_log],
                marker_colors=[CLR["rec"], CLR["com"], CLR["log"]],
                hole=0.62,
                textinfo="percent",
                textfont=dict(size=11),
            ))
            fig2.update_layout(
                height=250, margin=dict(l=0, r=0, t=10, b=0),
                legend=dict(orientation="h", y=-0.15, font=dict(size=11)),
                plot_bgcolor="white", paper_bgcolor="white",
                showlegend=True,
            )
            st.plotly_chart(fig2, use_container_width=True)

st.divider()

# ── Fila 3: VAA por espacio + Semáforo brecha ──────────────────────────────
col_a, col_b = st.columns([3, 2])

with col_a:
    st.markdown("**VAA promedio por espacio académico**")
    if not df_esp.empty:
        df_esp_s = df_esp.sort_values("vaa_prom")
        colors = [
            CLR["log"] if v >= 3.7 else CLR["com"] if v >= 3.0 else CLR["rec"]
            for v in df_esp_s["vaa_prom"]
        ]
        fig3 = go.Figure(go.Bar(
            x=df_esp_s["vaa_prom"],
            y=df_esp_s["espacio"],
            orientation="h",
            marker_color=colors,
            marker_line_width=0,
            text=[f"{v:.2f}" for v in df_esp_s["vaa_prom"]],
            textposition="outside",
            textfont=dict(size=11),
        ))
        fig3.update_layout(
            height=max(280, len(df_esp_s) * 38),
            margin=dict(l=0, r=60, t=10, b=0),
            xaxis=dict(range=[1.5, 5.5], tickfont=dict(size=10), gridcolor="#EBEBEB"),
            yaxis=dict(tickfont=dict(size=11)),
            plot_bgcolor="white", paper_bgcolor="white",
        )
        st.plotly_chart(fig3, use_container_width=True)
    else:
        st.info("Sin datos de espacios para este período.")

with col_b:
    st.markdown("**Semaforización brecha ICFES**")
    if not df_est.empty and "semaforo_brecha" in df_est.columns:
        counts = df_est["semaforo_brecha"].value_counts()
        labels = [k for k in ["Verde", "Amarillo", "Naranja", "Rojo", "Sin ICFES"] if k in counts.index]
        values = [counts[k] for k in labels]
        colors_sem = [CLR.get(k.lower(), "#888780") for k in labels]
        fig4 = go.Figure(go.Pie(
            labels=labels, values=values,
            marker_colors=colors_sem,
            hole=0.58,
            textinfo="percent+label",
            textfont=dict(size=10),
        ))
        fig4.update_layout(
            height=260, margin=dict(l=0, r=0, t=10, b=0),
            showlegend=False,
            plot_bgcolor="white", paper_bgcolor="white",
        )
        st.plotly_chart(fig4, use_container_width=True)
        with st.expander("Interpretación"):
            verde   = counts.get("Verde",    0)
            amarillo= counts.get("Amarillo", 0)
            naranja = counts.get("Naranja",  0)
            rojo    = counts.get("Rojo",     0)
            total   = verde + amarillo + naranja + rojo
            if total:
                st.markdown(f"""
                - **{round(verde/total*100)}%** supera su base ICFES (potenciación).
                - **{round(amarillo/total*100)}%** rinde acorde a su base.
                - **{round((naranja+rojo)/total*100)}%** está por debajo de su base (alerta).
                """)

st.divider()

# ── Regresión cognitiva ────────────────────────────────────────────────────
st.markdown("**Diagnóstico cognitivo H2 vs H1 — detección de regresión**")
if not df_reg.empty:
    row = df_reg.iloc[0]
    fig5 = go.Figure(go.Bar(
        x=["Progreso", "Estancamiento", "Regresión"],
        y=[row.progreso, row.estancamiento, row.regresion],
        marker_color=[CLR["pro"], CLR["est"], CLR["reg"]],
        marker_line_width=0,
        text=[row.progreso, row.estancamiento, row.regresion],
        textposition="outside",
    ))
    fig5.update_layout(
        height=220, margin=dict(l=0, r=0, t=10, b=0),
        xaxis=dict(tickfont=dict(size=12)),
        yaxis=dict(gridcolor="#EBEBEB"),
        plot_bgcolor="white", paper_bgcolor="white",
    )
    st.plotly_chart(fig5, use_container_width=True)

st.divider()

# ── Tabla semáforo por estudiante ──────────────────────────────────────────
st.markdown("**Semáforo por estudiante — VAA promedio del período**")
if not df_est.empty:
    def pill(text, bg, color):
        return f'<span style="background:{bg};color:{color};padding:2px 9px;border-radius:10px;font-size:.78rem;font-weight:500">{text}</span>'

    estado_colors = {
        "Monitor":  ("#EAF3DE", "#27500A"),
        "Regular":  ("#F1EFE8", "#444441"),
        "Alerta":   ("#FCEBEB", "#791F1F"),
    }
    sem_colors = {
        "Verde":    ("#EAF3DE", "#27500A"),
        "Amarillo": ("#FAEEDA", "#633806"),
        "Naranja":  ("#FFF3E0", "#7B3F00"),
        "Rojo":     ("#FCEBEB", "#791F1F"),
        "Sin ICFES":("#F1EFE8", "#444441"),
    }

    rows_html = ""
    for _, row in df_est.iterrows():
        eb, ec = estado_colors.get(row.get("estado", "Regular"), ("#F1EFE8", "#444441"))
        sb, sc = sem_colors.get(row.get("semaforo_brecha", "Sin ICFES"), ("#F1EFE8", "#444441"))
        mat_str = f"{row.puntaje_mat:.0f}" if pd.notna(row.get("puntaje_mat")) else "—"
        vaa_color = "#27500A" if row.vaa_prom >= 3.7 else "#633806" if row.vaa_prom >= 3.0 else "#791F1F"
        brecha_str = f"{row.brecha:+.2f}" if pd.notna(row.get("brecha")) else "—"
        rows_html += f"""<tr>
          <td style="color:#888780;font-size:.8rem">{row.name+1}</td>
          <td style="font-weight:500">{row.estudiante}</td>
          <td style="font-weight:600;color:{vaa_color}">{row.vaa_prom:.2f}</td>
          <td>{row.pct_logrado:.0f}%</td>
          <td style="color:{'#791F1F' if row.pct_refuerzo >= 20 else 'inherit'}">{row.pct_refuerzo:.0f}%</td>
          <td style="color:{'#791F1F' if row.regresiones >= 3 else 'inherit'};font-weight:{'600' if row.regresiones >= 3 else '400'}">{int(row.regresiones)}</td>
          <td style="font-size:.85rem">{mat_str}</td>
          <td>{brecha_str}</td>
          <td>{pill(row.get('semaforo_brecha','Sin ICFES'), sb, sc)}</td>
          <td>{pill(row.get('estado','Regular'), eb, ec)}</td>
        </tr>"""

    st.markdown(f"""
    <div style="overflow-x:auto">
    <table style="width:100%;border-collapse:collapse;font-size:.85rem">
      <thead>
        <tr style="border-bottom:1.5px solid #D3D1C7">
          <th style="padding:6px 8px;text-align:left;color:#888780;font-weight:500;font-size:.78rem">#</th>
          <th style="padding:6px 8px;text-align:left;color:#888780;font-weight:500;font-size:.78rem">Estudiante</th>
          <th style="padding:6px 8px;text-align:left;color:#888780;font-weight:500;font-size:.78rem">VAA prom</th>
          <th style="padding:6px 8px;text-align:left;color:#888780;font-weight:500;font-size:.78rem">% Logrado</th>
          <th style="padding:6px 8px;text-align:left;color:#888780;font-weight:500;font-size:.78rem">% Refuerzo</th>
          <th style="padding:6px 8px;text-align:left;color:#888780;font-weight:500;font-size:.78rem">Regresiones</th>
          <th style="padding:6px 8px;text-align:left;color:#888780;font-weight:500;font-size:.78rem">ICFES Mat</th>
          <th style="padding:6px 8px;text-align:left;color:#888780;font-weight:500;font-size:.78rem">Brecha</th>
          <th style="padding:6px 8px;text-align:left;color:#888780;font-weight:500;font-size:.78rem">Semáforo</th>
          <th style="padding:6px 8px;text-align:left;color:#888780;font-weight:500;font-size:.78rem">Estado</th>
        </tr>
      </thead>
      <tbody>{rows_html}</tbody>
    </table>
    </div>
    """, unsafe_allow_html=True)
else:
    st.info("No hay evaluaciones registradas para este período.")
