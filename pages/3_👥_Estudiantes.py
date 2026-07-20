"""
Gestión de estudiantes y puntajes ICFES Saber 11.
"""

import streamlit as st
import pandas as pd
from database import (
    get_estudiantes, insert_estudiante, update_icfes,
    get_periodos, get_periodo_activo, get_resumen_por_estudiante,
)
from calculations import icfes_a_escala_sea, nivel_vaa, bg_nivel, color_nivel

st.set_page_config(
    page_title="Estudiantes — SEA",
    page_icon="👥",
    layout="wide",
)

st.title("👥 Estudiantes")
st.caption("Gestión de estudiantes y puntajes ICFES Saber 11")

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
    vista = st.radio("Vista", ["Listado", "Agregar estudiante", "Actualizar ICFES"])

# ── Cargar datos ────────────────────────────────────────────────────────────
df_est = get_estudiantes()


# ═══════════════════════════════════════════════════════════════════════════
# LISTADO
# ═══════════════════════════════════════════════════════════════════════════
if vista == "Listado":
    st.subheader("Listado de estudiantes")

    # Buscar
    buscar = st.text_input("🔍 Buscar por nombre o documento", placeholder="Escriba para filtrar...")
    df_show = df_est.copy()
    if buscar:
        mask = (
            df_show["nombre"].str.contains(buscar, case=False, na=False) |
            df_show["documento"].str.contains(buscar, case=False, na=False)
        )
        df_show = df_show[mask]

    st.caption(f"{len(df_show)} estudiantes")

    # Obtener resumen del período para semáforos
    df_resumen = get_resumen_por_estudiante(id_periodo)

    if not df_show.empty:
        cols_disp = {
            "nombre": "Nombre",
            "documento": "Documento",
            "cohorte_ingreso": "Cohorte",
            "puntaje_mat": "ICFES Mat",
            "puntaje_lect": "ICFES Lect",
            "puntaje_cien": "ICFES Cien",
        }
        df_tabla = df_show[list(cols_disp.keys())].rename(columns=cols_disp)

        # Añadir VAA del período si existe
        if not df_resumen.empty:
            vaa_map = df_resumen.set_index("id_estudiante")["vaa_prom"].to_dict()
            estado_map = df_resumen.set_index("id_estudiante")["estado"].to_dict()
            df_tabla["VAA Período"] = df_show["id_estudiante"].map(vaa_map)
            df_tabla["Estado"] = df_show["id_estudiante"].map(estado_map).fillna("Sin eval.")

        st.dataframe(
            df_tabla.style.format({
                "ICFES Mat": lambda x: f"{x:.0f}" if pd.notna(x) else "—",
                "ICFES Lect": lambda x: f"{x:.0f}" if pd.notna(x) else "—",
                "ICFES Cien": lambda x: f"{x:.0f}" if pd.notna(x) else "—",
                "VAA Período": lambda x: f"{x:.2f}" if pd.notna(x) else "—",
            }),
            use_container_width=True,
            height=500,
            hide_index=True,
        )

    # Detalle de un estudiante
    st.divider()
    st.subheader("Detalle de estudiante")
    if not df_est.empty:
        sel_nombre = st.selectbox("Seleccionar estudiante", df_est["nombre"].tolist())
        row = df_est[df_est["nombre"] == sel_nombre].iloc[0]
        id_est_sel = int(row["id_estudiante"])

        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**Nombre:** {row['nombre']}")
            st.markdown(f"**Documento:** {row['documento']}")
            st.markdown(f"**Cohorte:** {row['cohorte_ingreso']}")

        with col2:
            mat = row.get("puntaje_mat")
            lect = row.get("puntaje_lect")
            cien = row.get("puntaje_cien")
            st.markdown("**Puntajes ICFES Saber 11:**")
            if pd.notna(mat):
                norm = icfes_a_escala_sea(mat)
                st.markdown(f"- Matemática: **{mat:.0f}** → escala SEA: {norm:.2f}")
            else:
                st.markdown("- Matemática: *No registrado*")
            if pd.notna(lect):
                st.markdown(f"- Lectura crítica: **{lect:.0f}**")
            if pd.notna(cien):
                st.markdown(f"- Ciencias naturales: **{cien:.0f}**")

        # Resumen del período
        if not df_resumen.empty:
            r = df_resumen[df_resumen["id_estudiante"] == id_est_sel]
            if not r.empty:
                r = r.iloc[0]
                st.markdown(f"**Período {sel_periodo}:**")
                mc1, mc2, mc3, mc4 = st.columns(4)
                mc1.metric("VAA promedio", f"{r.vaa_prom:.2f}")
                mc2.metric("% Logrado", f"{r.pct_logrado:.0f}%")
                mc3.metric("% Refuerzo", f"{r.pct_refuerzo:.0f}%")
                mc4.metric("Regresiones H2<H1", int(r.regresiones))

                estado = r.get("estado", "Regular")
                sem = r.get("semaforo_brecha", "Sin ICFES")
                st.markdown(
                    f"**Estado:** `{estado}` &nbsp;|&nbsp; **Semáforo brecha ICFES:** `{sem}`",
                    unsafe_allow_html=True,
                )


# ═══════════════════════════════════════════════════════════════════════════
# AGREGAR ESTUDIANTE
# ═══════════════════════════════════════════════════════════════════════════
elif vista == "Agregar estudiante":
    st.subheader("Registrar nuevo estudiante")

    with st.form("form_nuevo_est"):
        col1, col2 = st.columns(2)
        nombre    = col1.text_input("Nombre completo *", placeholder="Apellidos Nombre")
        documento = col2.text_input("Número de documento *", placeholder="1020xxxxxx")
        cohorte   = col1.text_input("Cohorte de ingreso", placeholder="2024-2")

        st.markdown("**Puntajes ICFES Saber 11** *(opcional)*")
        ic1, ic2, ic3 = st.columns(3)
        mat  = ic1.number_input("Matemática", min_value=0, max_value=100, value=0, step=1)
        lect = ic2.number_input("Lectura crítica", min_value=0, max_value=100, value=0, step=1)
        cien = ic3.number_input("Ciencias naturales", min_value=0, max_value=100, value=0, step=1)

        submitted = st.form_submit_button("Registrar estudiante", type="primary")
        if submitted:
            if not nombre or not documento:
                st.error("Nombre y documento son obligatorios.")
            else:
                mat_v  = float(mat)  if mat  > 0 else None
                lect_v = float(lect) if lect > 0 else None
                cien_v = float(cien) if cien > 0 else None
                id_new = insert_estudiante(nombre, documento, cohorte, mat_v, lect_v, cien_v)
                if id_new:
                    st.success(f"Estudiante **{nombre}** registrado con ID {id_new}.")
                    st.rerun()
                else:
                    st.error(f"El documento {documento} ya está registrado.")

    st.divider()
    st.markdown("**Carga masiva desde CSV**")
    st.caption("El archivo CSV debe tener columnas: nombre, documento, cohorte, mat, lect, cien")
    uploaded_csv = st.file_uploader("Subir CSV", type=["csv"])
    if uploaded_csv:
        try:
            df_csv = pd.read_csv(uploaded_csv)
            st.dataframe(df_csv.head(10))
            if st.button("Importar estudiantes del CSV"):
                inserted = 0
                errors = 0
                for _, row in df_csv.iterrows():
                    res = insert_estudiante(
                        str(row.get("nombre", "")),
                        str(row.get("documento", "")),
                        str(row.get("cohorte", "")),
                        float(row["mat"])  if pd.notna(row.get("mat")) else None,
                        float(row["lect"]) if pd.notna(row.get("lect")) else None,
                        float(row["cien"]) if pd.notna(row.get("cien")) else None,
                    )
                    if res:
                        inserted += 1
                    else:
                        errors += 1
                st.success(f"Importados: {inserted} · Duplicados/errores: {errors}")
                st.rerun()
        except Exception as e:
            st.error(f"Error al leer el CSV: {e}")


# ═══════════════════════════════════════════════════════════════════════════
# ACTUALIZAR ICFES
# ═══════════════════════════════════════════════════════════════════════════
elif vista == "Actualizar ICFES":
    st.subheader("Actualizar puntajes ICFES")

    if df_est.empty:
        st.warning("No hay estudiantes registrados.")
        st.stop()

    sel_nombre = st.selectbox("Estudiante", df_est["nombre"].tolist())
    row = df_est[df_est["nombre"] == sel_nombre].iloc[0]
    id_est_upd = int(row["id_estudiante"])

    current_mat  = row.get("puntaje_mat")
    current_lect = row.get("puntaje_lect")
    current_cien = row.get("puntaje_cien")

    with st.form("form_icfes"):
        col1, col2, col3 = st.columns(3)
        mat_new  = col1.number_input(
            "Matemática", min_value=0, max_value=100,
            value=int(current_mat) if pd.notna(current_mat) else 0
        )
        lect_new = col2.number_input(
            "Lectura crítica", min_value=0, max_value=100,
            value=int(current_lect) if pd.notna(current_lect) else 0
        )
        cien_new = col3.number_input(
            "Ciencias naturales", min_value=0, max_value=100,
            value=int(current_cien) if pd.notna(current_cien) else 0
        )

        if any(v > 0 for v in (mat_new, lect_new, cien_new)):
            mat_sea  = icfes_a_escala_sea(mat_new)  if mat_new  > 0 else None
            lect_sea = icfes_a_escala_sea(lect_new) if lect_new > 0 else None
            cien_sea = icfes_a_escala_sea(cien_new) if cien_new > 0 else None
            if mat_sea:
                st.caption(f"Mat → escala SEA: {mat_sea:.2f}  |  Lect → {lect_sea:.2f}  |  Cien → {cien_sea:.2f}")

        if st.form_submit_button("Guardar puntajes", type="primary"):
            update_icfes(
                id_est_upd,
                float(mat_new)  if mat_new  > 0 else None,
                float(lect_new) if lect_new > 0 else None,
                float(cien_new) if cien_new > 0 else None,
            )
            st.success("Puntajes ICFES actualizados.")
            st.rerun()
