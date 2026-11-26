"""
Página 4: Análisis Comparativo de Escenarios de Estrés (1.25x, 1.00x, 0.75x).
"""

from pathlib import Path
import sys
import pandas as pd
import streamlit as st

# Agregar directorio local-ui (módulos) y local-dev (motor de cálculo) al sys.path
ROOT_DIR = Path(__file__).resolve().parents[2]
LOCAL_DEV = ROOT_DIR / "local-dev"
LOCAL_UI = ROOT_DIR / "local-ui"

for p in [str(LOCAL_DEV), str(LOCAL_UI)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from modules.session_state import init_session_state
from market_risk import CreditSpreadRiskEngine, RiskFreeInterestRateEngine

st.set_page_config(page_title="Escenarios de Estrés", layout="wide")

# Asegurar inicialidad del estado de sesión
init_session_state()

st.title("Comparativa de Escenarios de Estrés de Correlación SBP")
st.markdown(
    "El Acuerdo No. 003-2018 exige evaluar 3 escenarios de multiplicador de correlación (1.25x, 1.00x, 0.75x), seleccionando el escenario de **máximo requerimiento de capital**."
)

st.divider()

if st.session_state.df_bonds is None or not st.session_state.bonds_dataclasses:
    st.warning("[ALERTA] Primero cargue las posiciones en la página '1. Carga y Validación'.")
    st.stop()

# Validación Fail-Fast: asegurar que las sensibilidades no estén vacías
missing_sens_bonds = [b.isin for b in st.session_state.bonds_dataclasses if not b.sensitivities]
if missing_sens_bonds:
    st.error(
        f"[ERROR] FILOSOFÍA FAIL-FAST: Los siguientes bonos carecen de sensibilidades calculadas: {missing_sens_bonds}. "
        "No es posible evaluar escenarios de estrés sin datos reales de flujos y curvas de mercado."
    )
    st.stop()

rf_engine = RiskFreeInterestRateEngine()
cs_engine = CreditSpreadRiskEngine()

rf_results = {}
for mult in [1.25, 1.00, 0.75]:
    rf_results[f"{mult:.2f}x"] = rf_engine.calculate_capital_for_scenario(
        st.session_state.bonds_dataclasses, mult
    )

cs_results = {}
for mult in [1.25, 1.00, 0.75]:
    cs_results[f"{mult:.2f}x"] = cs_engine.calculate_capital_for_scenario(
        st.session_state.bonds_dataclasses, mult
    )

rf_winner = max(rf_results, key=rf_results.get)
cs_winner = max(cs_results, key=cs_results.get)

df_scenarios = pd.DataFrame(
    {
        "Escenario Multiplicador": ["Escenario 1.25x (Alto)", "Escenario 1.00x (Base)", "Escenario 0.75x (Bajo)"],
        "Riesgo Libre Riesgo (USD)": [rf_results["1.25x"], rf_results["1.00x"], rf_results["0.75x"]],
        "Credit Spread (USD)": [cs_results["1.25x"], cs_results["1.00x"], cs_results["0.75x"]],
    }
)

st.subheader("Matriz Comparativa de Estrés")
st.table(df_scenarios)

st.bar_chart(df_scenarios.set_index("Escenario Multiplicador"))

st.info(
    f"**Regla SBP:** El requerimiento final se determina seleccionando el mayor valor de los 3 escenarios "
    f"(Ganador Libre Riesgo: **{rf_winner}** | Ganador Credit Spread: **{cs_winner}**)."
)
