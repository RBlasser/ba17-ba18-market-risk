"""
Página 5: Exportación de Reportes Regulatorios (BA17 / BA18).
"""

from pathlib import Path
import sys
import streamlit as st

LOCAL_UI = Path(__file__).resolve().parents[1]
if str(LOCAL_UI) not in sys.path:
    sys.path.insert(0, str(LOCAL_UI))

from modules.session_state import init_session_state
from modules.exporters import (
    VALID_FX_RUBROS,
    VALID_TIPOS_EMPRESA,
    generate_ba17_excel,
    generate_ba18_excel,
)

st.set_page_config(page_title="Reportes BA17/BA18", layout="wide")

init_session_state()

st.title("Exportación de Reportes Regulatorios SBP (BA17 / BA18)")
st.markdown(
    "Generación automática de los archivos oficiales para la Superintendencia de Bancos de Panamá "
    "(`BA17` Resumen 5 columnas / `BA18` Auxiliar Detallado 66 columnas)."
)

st.divider()

if st.session_state.calc_result is None:
    st.warning(
        "[ALERTA] Ejecute primero el cálculo regulatorio en la página '3. Cómputo Riesgo Mercado'."
    )
    st.stop()

st.subheader("Parametrización Institucional (Pendiente de Confirmación Final en CR-001)")
pcol1, pcol2, pcol3, pcol4 = st.columns(4)
with pcol1:
    cod_banco = st.text_input("Código de Banco SBP (3 chars)", value="231", max_chars=3)
with pcol2:
    tipos_empresa_ba17 = st.multiselect(
        "Tipos de Empresa (BA17)",
        options=list(VALID_TIPOS_EMPRESA),
        default=list(VALID_TIPOS_EMPRESA),
    )
with pcol3:
    tipo_empresa_ba18 = st.selectbox(
        "Tipo de Empresa (BA18)",
        options=list(VALID_TIPOS_EMPRESA),
        index=0,
    )
with pcol4:
    fx_rubro = st.selectbox(
        "Rubro FX en BA17 (SB100)",
        options=list(VALID_FX_RUBROS),
        index=1,  # 130400 observado en BAN17 - HT históricos; confirmar en CR-001
    )

st.info(
    "Nota CR-001: En BA18, `SB101` (`101`), `SB103` (`999`) y `SB104` (`NA`) se resuelven por regla normativa `SB100 -> SB101`. "
    "Los campos aún pendientes (`SB105`, `CODIGO_EMISOR_INTERNO`, `SB69`, `POSICION` y `SB25`) "
    "permanecen en blanco cuando no vienen en el CSV de entrada (cero hardcoding)."
)

st.divider()

col1, col2 = st.columns(2)
fecha_tag = st.session_state.analysis_date.strftime("%Y%m%d")

try:
    ba17_bytes = generate_ba17_excel(
        calc_result=st.session_state.calc_result,
        coef_capital=st.session_state.coef_capital,
        analysis_date=st.session_state.analysis_date,
        cod_banco=cod_banco,
        tipos_empresa=tipos_empresa_ba17,
        fx_rubro=fx_rubro,
    )
    ba18_bytes = generate_ba18_excel(
        bonds=st.session_state.bonds_dataclasses,
        analysis_date=st.session_state.analysis_date,
        cod_banco=cod_banco,
        tipo_empresa=tipo_empresa_ba18,
        df_bonds=st.session_state.df_bonds,
    )
except ValueError as err:
    st.error(str(err))
    st.stop()

with col1:
    st.subheader("Reporte BA17 (Resumen por Rubros — 5 Columnas)")
    st.write(
        "Resumen por rubros `SB100` (`100100`, `100210`, `110000`, FX y `400000` RWA) "
        "por cada tipo de empresa seleccionado."
    )
    st.download_button(
        label=f"Descargar BAN17 - HT - {fecha_tag}.xlsx",
        data=ba17_bytes,
        file_name=f"BAN17 - HT - {fecha_tag}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

with col2:
    st.subheader("Reporte BA18 (Auxiliar Detallado — 66 Columnas)")
    st.write(
        "Detalle por instrumento con flujos por vértice (`18–28`), `SLR` con signo (`29–39`), "
        "`SDR` con signo (`40–50`) y nominal (`55`)."
    )
    st.download_button(
        label=f"Descargar BAN18 - HT - {fecha_tag}.xlsx",
        data=ba18_bytes,
        file_name=f"BAN18 - HT - {fecha_tag}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

st.success(f"Reportes BA17 y BA18 generados para la fecha de corte {fecha_tag}.")

if st.session_state.get("trace_excel_bytes") is not None:
    st.divider()
    st.subheader("Trazabilidad y Auditoría de Cálculo (.xlsx multipestaña)")
    st.write(
        "Libro Excel consolidado con todas las pestañas de cálculo paso a paso (insumos, pricing, DV01, escenarios y resumen)."
    )
    trace_name = (
        Path(st.session_state.trace_excel_path).name
        if st.session_state.get("trace_excel_path")
        else f"traza_sbp_{fecha_tag}.xlsx"
    )
    st.download_button(
        label=f"Descargar Trazabilidad Completa ({trace_name})",
        data=st.session_state.trace_excel_bytes,
        file_name=trace_name,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )
