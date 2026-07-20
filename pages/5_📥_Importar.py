"""
Importación de planillas Excel de docentes.
Lee la hoja 'Evaluacion' con el formato usado por los docentes del SEA.
"""

import streamlit as st
import pandas as pd
from datetime import date
from database import (
    get_periodos, get_periodo_activo, get_espacios, get_ras,
    get_estudiantes, get_docentes, upsert_evaluacion,
    get_planillas, insert_planilla, update_planilla_estado,
    get_conn,
)
from calculations import calc_vaa, nivel_vaa, VALORES_VALIDOS

st.set_page_config(
    page_title="Importar — SEA",
    page_icon="📥",
    layout="wide",
)

st.title("📥 Importar Planillas")
st.caption("Carga masiva de evaluaciones desde planillas Excel de docentes")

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
    vista = st.radio("Vista", ["Importar planilla", "Control de planillas", "Exportar plantilla"])


# ═══════════════════════════════════════════════════════════════════════════
# IMPORTAR PLANILLA
# ═══════════════════════════════════════════════════════════════════════════
if vista == "Importar planilla":
    st.subheader("Cargar planilla de evaluación")

    st.markdown("""
    **Formato esperado de la planilla Excel:**
    - Hoja `Evaluacion` con columnas: `documento`, `nombre`, luego grupos de `H1`, `H2`, `H3` por cada RA.
    - Los valores de hitos deben ser **1.5**, **3.5** o **5.0** exclusivamente.
    - Hoja `_META` con: `id_espacio`, `periodo`, `n_ras` (opcional).
    """)

    uploaded = st.file_uploader("Subir archivo Excel (.xlsx)", type=["xlsx"])

    if uploaded:
        try:
            xls = pd.ExcelFile(uploaded)
            st.success(f"Archivo cargado: **{uploaded.name}**")
            st.caption(f"Hojas disponibles: {', '.join(xls.sheet_names)}")

            # ── Leer META si existe ────────────────────────────────────────
            meta = {}
            if "_META" in xls.sheet_names:
                df_meta = pd.read_excel(xls, sheet_name="_META", header=None)
                for _, mrow in df_meta.iterrows():
                    if pd.notna(mrow.iloc[0]):
                        meta[str(mrow.iloc[0])] = mrow.iloc[1] if len(mrow) > 1 else None
                st.info(f"META leída: {meta}")

            # ── Leer hoja Evaluacion ───────────────────────────────────────
            sheet_name = "Evaluacion" if "Evaluacion" in xls.sheet_names else xls.sheet_names[0]
            df_raw = pd.read_excel(xls, sheet_name=sheet_name)
            st.markdown(f"**Vista previa — hoja `{sheet_name}`**")
            st.dataframe(df_raw.head(10), use_container_width=True)

            # ── Configuración manual de mapeo ──────────────────────────────
            st.divider()
            st.markdown("**Configurar importación**")

            col1, col2 = st.columns(2)
            espacios_df = get_espacios()
            sel_esp_imp = col1.selectbox(
                "Espacio académico",
                espacios_df["nombre"].tolist(),
                index=0,
            )
            id_esp_imp = int(espacios_df.loc[espacios_df["nombre"] == sel_esp_imp, "id_espacio"].iloc[0])

            ras_df = get_ras(id_esp_imp)
            docentes_df = get_docentes()
            sel_doc = col2.selectbox("Docente", docentes_df["nombre"].tolist() if not docentes_df.empty else ["Sin docente"])
            id_doc = int(docentes_df.loc[docentes_df["nombre"] == sel_doc, "id_docente"].iloc[0]) if not docentes_df.empty else None

            # Detectar columna de documento
            cols_available = df_raw.columns.tolist()
            doc_col = st.selectbox(
                "Columna de documento/ID estudiante",
                cols_available,
                index=0 if cols_available else 0,
            )

            # Detectar columnas H1/H2/H3 por RA
            st.markdown("**Mapeo de columnas de hitos por RA:**")
            hito_mapping = {}
            if not ras_df.empty:
                for _, ra in ras_df.iterrows():
                    st.caption(f"RA {ra.id_ra}: {ra.descripcion_ra[:70]}...")
                    mc1, mc2, mc3 = st.columns(3)
                    h1c = mc1.selectbox(f"H1 (RA {ra.id_ra})", ["(ninguna)"] + cols_available, key=f"h1_{ra.id_ra}")
                    h2c = mc2.selectbox(f"H2 (RA {ra.id_ra})", ["(ninguna)"] + cols_available, key=f"h2_{ra.id_ra}")
                    h3c = mc3.selectbox(f"H3 (RA {ra.id_ra})", ["(ninguna)"] + cols_available, key=f"h3_{ra.id_ra}")
                    if h1c != "(ninguna)":
                        hito_mapping[ra.id_ra] = (h1c, h2c, h3c)

            # ── Procesar ───────────────────────────────────────────────────
            if st.button("Procesar e importar", type="primary"):
                if not hito_mapping:
                    st.warning("Debes mapear al menos un RA con sus hitos.")
                else:
                    estudiantes_df = get_estudiantes()
                    doc_to_id = estudiantes_df.set_index("documento")["id_estudiante"].to_dict()

                    # Crear planilla control
                    id_plan = insert_planilla(id_esp_imp, id_periodo, id_doc, uploaded.name)

                    insertados, errores, no_encontrados = 0, 0, 0
                    log_lines = []

                    for _, frow in df_raw.iterrows():
                        doc_val = str(frow.get(doc_col, "")).strip()
                        id_est = doc_to_id.get(doc_val)
                        if not id_est:
                            no_encontrados += 1
                            log_lines.append(f"⚠️ Doc {doc_val}: estudiante no encontrado.")
                            continue

                        for id_ra, (h1c, h2c, h3c) in hito_mapping.items():
                            try:
                                h1 = float(frow[h1c]) if h1c != "(ninguna)" else None
                                h2 = float(frow[h2c]) if h2c != "(ninguna)" else None
                                h3 = float(frow[h3c]) if h3c != "(ninguna)" else None

                                if not all(v in VALORES_VALIDOS for v in (h1, h2, h3) if v is not None):
                                    errores += 1
                                    log_lines.append(f"❌ Doc {doc_val} RA {id_ra}: valores inválidos {h1}/{h2}/{h3}")
                                    continue

                                if all(v is not None for v in (h1, h2, h3)):
                                    upsert_evaluacion(id_est, id_ra, id_periodo, h1, h2, h3, id_plan)
                                    insertados += 1

                            except Exception as exc:
                                errores += 1
                                log_lines.append(f"❌ Doc {doc_val} RA {id_ra}: {exc}")

                    # Actualizar estado planilla
                    estado = "consolidada" if errores == 0 else "error"
                    update_planilla_estado(id_plan, estado, str(date.today()))

                    # Mostrar resultado
                    col_r1, col_r2, col_r3 = st.columns(3)
                    col_r1.metric("Evaluaciones importadas", insertados)
                    col_r2.metric("Estudiantes no encontrados", no_encontrados)
                    col_r3.metric("Errores de validación", errores)

                    if log_lines:
                        with st.expander("Log de importación"):
                            for line in log_lines[:50]:
                                st.text(line)

                    if insertados > 0:
                        st.success(f"Importación completada. {insertados} evaluaciones guardadas.")

        except Exception as e:
            st.error(f"Error al procesar el archivo: {e}")
            import traceback
            st.text(traceback.format_exc())


# ═══════════════════════════════════════════════════════════════════════════
# CONTROL DE PLANILLAS
# ═══════════════════════════════════════════════════════════════════════════
elif vista == "Control de planillas":
    st.subheader("Control de planillas del período")

    df_plan = get_planillas(id_periodo)
    if df_plan.empty:
        st.info("No hay planillas registradas para este período.")
    else:
        estado_colors = {
            "generada":    ("#E3F2FD", "#1565C0"),
            "devuelta":    ("#FAEEDA", "#633806"),
            "consolidada": ("#EAF3DE", "#27500A"),
            "error":       ("#FCEBEB", "#791F1F"),
        }

        for _, row in df_plan.iterrows():
            bg, fg = estado_colors.get(row.get("estado", "generada"), ("#F1EFE8", "#444441"))
            st.markdown(f"""
            <div style="background:{bg};border-radius:8px;padding:.8rem 1rem;
                         margin-bottom:.5rem;border:0.5px solid #D3D1C7;
                         display:flex;justify-content:space-between;align-items:center">
              <div>
                <span style="font-weight:600;color:{fg}">{row.espacio}</span>
                <span style="font-size:.78rem;color:#5F5E5A;margin-left:.8rem">
                  {row.get('docente', '—')}
                </span>
              </div>
              <div style="text-align:right">
                <span style="background:{fg};color:white;padding:2px 9px;border-radius:8px;
                              font-size:.75rem;font-weight:500">{row.estado}</span>
                <span style="font-size:.75rem;color:#888780;margin-left:.6rem">
                  Generada: {row.fecha_generacion or '—'}
                  &nbsp;|&nbsp; Retorno: {row.fecha_retorno or 'Pendiente'}
                </span>
              </div>
            </div>
            """, unsafe_allow_html=True)

    st.divider()
    st.subheader("Registrar nueva planilla")
    espacios_df = get_espacios()
    docentes_df = get_docentes()

    with st.form("form_nueva_planilla"):
        col1, col2 = st.columns(2)
        sel_esp_p = col1.selectbox("Espacio académico", espacios_df["nombre"].tolist())
        sel_doc_p = col2.selectbox(
            "Docente", docentes_df["nombre"].tolist() if not docentes_df.empty else ["—"]
        )
        fname = st.text_input("Nombre del archivo", placeholder="Planilla_SEA_01_Nombre_20242.xlsx")

        if st.form_submit_button("Registrar planilla", type="primary"):
            id_esp_p = int(espacios_df.loc[espacios_df["nombre"] == sel_esp_p, "id_espacio"].iloc[0])
            id_doc_p = int(docentes_df.loc[docentes_df["nombre"] == sel_doc_p, "id_docente"].iloc[0]) if not docentes_df.empty else None
            pid = insert_planilla(id_esp_p, id_periodo, id_doc_p, fname or f"planilla_{sel_esp_p}.xlsx")
            st.success(f"Planilla registrada con ID {pid}.")
            st.rerun()


# ═══════════════════════════════════════════════════════════════════════════
# EXPORTAR PLANTILLA
# ═══════════════════════════════════════════════════════════════════════════
elif vista == "Exportar plantilla":
    st.subheader("Exportar plantilla para docentes")
    st.markdown("""
    Genera una plantilla Excel lista para que el docente ingrese los hitos H1/H2/H3
    de sus estudiantes. La plantilla incluye la lista de estudiantes y los RAs del espacio.
    """)

    espacios_df = get_espacios()
    sel_esp_exp = st.selectbox("Espacio académico", espacios_df["nombre"].tolist())
    id_esp_exp = int(espacios_df.loc[espacios_df["nombre"] == sel_esp_exp, "id_espacio"].iloc[0])

    ras_df = get_ras(id_esp_exp)
    estudiantes_df = get_estudiantes()

    if st.button("Generar plantilla Excel", type="primary"):
        import io
        output = io.BytesIO()

        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            # Hoja META
            meta_data = pd.DataFrame([
                ["id_espacio", id_esp_exp],
                ["periodo", sel_periodo],
                ["nombre", sel_esp_exp],
                ["n_ras", len(ras_df)],
                ["n_estudiantes", len(estudiantes_df)],
                ["fila_inicio_datos", 3],
                ["base_col_datos", 4],
            ], columns=["clave", "valor"])
            meta_data.to_excel(writer, sheet_name="_META", index=False)

            # Hoja Evaluacion
            cols = ["#", "documento", "nombre_estudiante"]
            for _, ra in ras_df.iterrows():
                ra_short = ra.descripcion_ra[:30] + "…" if len(ra.descripcion_ra) > 30 else ra.descripcion_ra
                cols += [f"H1_RA{ra.id_ra}", f"H2_RA{ra.id_ra}", f"H3_RA{ra.id_ra}"]

            rows = []
            for i, (_, est) in enumerate(estudiantes_df.iterrows(), 1):
                row = [i, est.documento, est.nombre] + [""] * (len(ras_df) * 3)
                rows.append(row)

            df_plantilla = pd.DataFrame(rows, columns=cols)
            df_plantilla.to_excel(writer, sheet_name="Evaluacion", index=False)

            # Hoja instrucciones
            instrucciones = pd.DataFrame([
                ["INSTRUCCIONES PARA EL DOCENTE"],
                [""],
                ["1. Ingrese los hitos H1, H2 y H3 para cada estudiante y resultado de aprendizaje (RA)."],
                ["2. Los valores válidos son EXCLUSIVAMENTE: 1.5 (Recuperación), 3.5 (Comprensión), 5.0 (Logrado)."],
                ["3. No modifique las columnas de documento ni nombre del estudiante."],
                ["4. No modifique la hoja _META."],
                ["5. Guarde el archivo y retorne al coordinador del SEA."],
                [""],
                ["ESCALA DE EVALUACIÓN:"],
                ["  1.5 = Recuperación: dificultades fundamentales para alcanzar el logro."],
                ["  3.5 = Comprensión: comprende y aplica con errores menores."],
                ["  5.0 = Logrado: dominio completo del resultado de aprendizaje."],
                [""],
                ["PESOS DE LOS HITOS:"],
                ["  H1 = 20% (diagnóstico)"],
                ["  H2 = 35% (proceso)"],
                ["  H3 = 45% (resultado final)"],
            ], columns=["Instrucciones"])
            instrucciones.to_excel(writer, sheet_name="Instrucciones", index=False)

        output.seek(0)
        fname_exp = f"Planilla_SEA_{sel_esp_exp.replace(' ', '_')}_{sel_periodo.replace('-','')}.xlsx"
        st.download_button(
            label="⬇️ Descargar plantilla",
            data=output,
            file_name=fname_exp,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        st.success(f"Plantilla lista: **{fname_exp}**")
        st.caption(f"Incluye {len(estudiantes_df)} estudiantes y {len(ras_df)} RAs para {sel_esp_exp}")
