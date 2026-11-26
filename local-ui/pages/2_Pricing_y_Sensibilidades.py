"""
Página 2: Pricing Cuantitativo Dinámico y Sensabilidades DV01 (BondCashFlowPricer).
"""

from pathlib import Path
import sys
import pandas as pd
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parents[2]
LOCAL_DEV = ROOT_DIR / "local-dev"
LOCAL_UI = ROOT_DIR / "local-ui"

for p in [str(LOCAL_DEV), str(LOCAL_UI)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from modules.session_state import init_session_state
from market_risk import BondCashFlowPricer

st.set_page_config(page_title="Pricing & DV01", layout="wide")

# Asegurar inicialidad del estado de sesión
init_session_state()

st.title("Pricing Cuantitativo y Sensabilidades DV01 Dinámicas")
st.markdown(
    "Inspeccione cómo el motor `BondCashFlowPricer` descompone los flujos de caja y calcula la sensibilidad DV01 celda por celda (Ejemplo Hojas `Flujo PAL...`)."
)

st.divider()

if st.session_state.df_bonds is None or st.session_state.yield_curve_obj is None:
    st.warning("[ALERTA] Primero cargue los insumos CSV en la página '1. Carga y Validación'.")
    st.stop()

# Selector de Bono
bond_options = dict(
    zip(
        st.session_state.df_bonds["ISIN"],
        st.session_state.df_bonds["DESCRIPCION_TITULO"],
    )
)
selected_isin = st.selectbox(
    "Seleccione un Bono de la Cartera de Negociación:",
    options=list(bond_options.keys()),
    format_func=lambda x: f"{x} - {bond_options[x]}",
)

bond_row = st.session_state.df_bonds[
    st.session_state.df_bonds["ISIN"] == selected_isin
].iloc[0]

col1, col2, col3, col4 = st.columns(4)
col1.metric("Valor de Mercado", f"${bond_row['VALOR_MERCADO']:,.2f}")
col2.metric("Tasa Cupón", f"{bond_row['TASA_CUPON']*100:.2f}%")
col3.metric("Z-Spread", f"{bond_row['Z_SPREAD']*100:.4f}%")
col4.metric("Categoría SBP", f"Cat {bond_row['CATEGORIA_RIESGO_SBP']}")

st.divider()
st.subheader("Cálculo Cuantitativo Dinámico de Sensabilidades por Vértice")

# Proyectar o filtrar flujos del bono seleccionado
sens_dict = {}

if st.session_state.df_flows is not None and selected_isin in st.session_state.df_flows["ISIN"].values:
    bond_flows_df = st.session_state.df_flows[st.session_state.df_flows["ISIN"] == selected_isin]
    cash_flows = list(zip(bond_flows_df["PLAZO_ANOS_T"], bond_flows_df["MONTO_FLUJO"]))
    sens_dict = BondCashFlowPricer.compute_bond_sensitivities_from_schedule(
        cash_flows=cash_flows,
        yield_curve=st.session_state.yield_curve_obj,
        z_spread=float(bond_row["Z_SPREAD"]),
    )

if not sens_dict:
    # Buscar en dataclasses previamente calculados
    for b_obj in st.session_state.bonds_dataclasses:
        if b_obj.isin == selected_isin and b_obj.sensitivities:
            sens_dict = b_obj.sensitivities
            break

if not sens_dict:
    st.error(
        f"[ERROR] FILOSOFÍA FAIL-FAST: No se encontraron flujos de efectivo para el bono '{selected_isin}' "
        "en el archivo de amortizaciones. Queda prohibido el uso de fallbacks o mock data. "
        "Por favor cargue los flujos reales de este instrumento en la página de Carga."
    )
    st.stop()

# Convertir sensabilidades a DataFrame para visualización
sens_data = []
for v, sens_obj in sorted(sens_dict.items()):
    sens_data.append(
        {
            "Vértice SBP (Años)": f"{v:4.2f}Y",
            "Sensibilidad DV01 Libre Riesgo (USD)": f"${sens_obj.dv01_risk_free:,.2f}",
            "Sensibilidad DV01 Credit Spread (USD)": f"${sens_obj.dv01_credit_spread:,.2f}",
        }
    )

df_sens_table = pd.DataFrame(sens_data)
st.dataframe(df_sens_table, use_container_width=True)

st.success("Sensabilidades DV01 proyectadas dinámicamente en tiempo real.")
