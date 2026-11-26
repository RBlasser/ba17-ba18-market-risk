"""
Aplicación Principal Streamlit: Sistema de Requerimientos de Capital por Riesgo de Mercado.
Cumplimiento Regulatorio: Superintendencia de Bancos de Panamá (Acuerdo No. 003-2018).
"""

from pathlib import Path
import sys
import streamlit as st

# Resolución dinámica de rutas del proyecto (agnóstica al sistema operativo y usuario)
ROOT_DIR = Path(__file__).resolve().parent.parent
LOCAL_DEV = ROOT_DIR / "local-dev"
LOCAL_UI = ROOT_DIR / "local-ui"

for p in [str(LOCAL_DEV), str(LOCAL_UI)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from modules.session_state import init_session_state

st.set_page_config(
    page_title="SBP Market Risk Engine",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Inicializar estado en memoria
init_session_state()

# Sidebar de Configuración General
with st.sidebar:
    st.image("https://img.icons8.com/color/96/000000/bank.png", width=64)
    st.title("Configuración SBP")
    def _sync_analysis_date():
        st.session_state.analysis_date = st.session_state._ui_analysis_date

    st.date_input(
        "Fecha de Corte del Reporte",
        value=st.session_state.analysis_date,
        key="_ui_analysis_date",
        on_change=_sync_analysis_date,
    )
    st.number_input(
        "Coeficiente de Capital (SBP)",
        min_value=0.01,
        max_value=0.20,
        value=0.08,
        step=0.01,
        format="%.2f",
        key="coef_capital",
    )

    st.divider()
    st.info(
        "**Modo Local:** Todo el cómputo permanece en memoria compartida local sin persistencia remota."
    )

# Área Principal de Bienvenida
st.title("Sistema de Requerimientos de Capital por Riesgo de Mercado")
st.subheader("Superintendencia de Bancos de Panamá — Acuerdo No. 003-2018")

st.markdown(
    """
Esta plataforma local emula y valida de forma autónoma los cálculos cuantitativos regulatorios 
realizados en los archivos de trabajo oficiales (`1. Cartera de Trading`, `2.2 Req de Capital - Bonos` y `2.1 Renta Variable`),
conectando directamente con el motor de cómputo en Python localizado en `local-dev/market_risk`.
"""
)

st.divider()

col1, col2, col3 = st.columns(3)

with col1:
    st.subheader("1. Ingesta de Insumos")
    st.write(
        "Cargue los 5 archivos CSV crudos de mercado o cargue automáticamente los archivos de prueba en `insumos/`."
    )
    st.page_link(
        "pages/1_Carga_y_Validacion.py",
        label="Ir a Carga de Insumos",
    )

with col2:
    st.subheader("2. Pricing y DV01")
    st.write(
        "Inspeccione la descomposición cuantitativa de flujos y las sensibilidades DV01 dinámicas generadas celda por celda."
    )
    st.page_link(
        "pages/2_Pricing_y_Sensibilidades.py",
        label="Ir a Pricing DV01",
    )

with col3:
    st.subheader("3. Motor de Cómputo")
    st.write(
        "Calcule el requerimiento total de capital consolidado y los Activos Ponderados por Riesgo (RWA)."
    )
    st.page_link(
        "pages/3_Calculo_Riesgo_Mercado.py",
        label="Ir a Cómputo de Riesgo",
    )

st.divider()

if st.session_state.calc_result is not None:
    st.subheader("Resumen Ejecutivo del Último Cómputo")
    res = st.session_state.calc_result
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Capital Libre de Riesgo", f"${res.risk_free_capital:,.2f}")
    m2.metric("Capital Credit Spread", f"${res.credit_spread_capital:,.2f}")
    m3.metric("Capital Total Regulado", f"${res.total_capital_requirement:,.2f}")
    m4.metric("Activos RWA", f"${res.risk_weighted_assets:,.2f}")
else:
    st.info(
        "Diríjase a la página **'1. Carga y Validación'** para iniciar el procesamiento de los insumos."
    )
