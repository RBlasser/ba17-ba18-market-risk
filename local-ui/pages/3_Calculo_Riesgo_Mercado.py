"""
Página 3: Motor de Cómputo de Requerimiento de Capital Regulado y RWA (MarketRiskCalculator).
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
from market_risk import MarketRiskCalculator, build_audit_traces, export_traces_to_disk

st.set_page_config(page_title="Cómputo Riesgo Mercado", layout="wide")

# Asegurar inicialidad del estado de sesión
init_session_state()

st.title("Motor de Cómputo de Requerimiento de Capital y RWA")
st.markdown(
    "Ejecución consolidada del motor regulatorio conforme al **Acuerdo No. 003-2018** de la SBP."
)

st.divider()

if st.session_state.df_bonds is None or not st.session_state.bonds_dataclasses:
    st.warning("[ALERTA] Cargue primero los insumos en la página '1. Carga y Validación'.")
    st.stop()

# Validación Fail-Fast: asegurar que las sensibilidades no estén vacías o no calculadas
missing_sens_bonds = [b.isin for b in st.session_state.bonds_dataclasses if not b.sensitivities]
if missing_sens_bonds:
    st.error(
        f"[ERROR] FILOSOFÍA FAIL-FAST: Los siguientes bonos carecen de sensibilidades DV01: {missing_sens_bonds}. "
        "Queda prohibido el uso de supuestos o mock data. Asegúrese de haber cargado tanto la curva de yields (02) "
        "como el cronograma de flujos (03) en '1. Carga y Validación' para calcular las sensibilidades reales."
    )
    st.stop()

calc = MarketRiskCalculator()

if st.button("EJECUTAR CÁLCULO CONSOLIDADO SBP", type="primary", use_container_width=True):
    with st.spinner("Ejecutando matrices de correlación cuadráticas, 3 escenarios de estrés y generando trazas..."):
        res = calc.calculate(
            bonds=st.session_state.bonds_dataclasses,
            equities=st.session_state.equities_dataclasses,
            fx_exposures=st.session_state.fx_dataclasses,
            coef_capital=st.session_state.coef_capital,
        )
        traces = build_audit_traces(
            bonds=st.session_state.bonds_dataclasses,
            df_bonds=st.session_state.df_bonds,
            df_flows=st.session_state.df_flows,
            yield_curve=st.session_state.yield_curve_obj,
            equities=st.session_state.equities_dataclasses,
            fx_positions=st.session_state.fx_dataclasses,
            calc_result=res,
            coef_capital=st.session_state.coef_capital,
            analysis_date=st.session_state.analysis_date,
        )
        excel_path, csv_paths, excel_bytes = export_traces_to_disk(
            traces=traces,
            traces_root_dir=LOCAL_UI / "traces",
            analysis_date=st.session_state.analysis_date,
        )
        st.session_state.calc_result = res
        st.session_state.audit_traces = traces
        st.session_state.trace_excel_path = str(excel_path)
        st.session_state.trace_csv_paths = [str(p) for p in csv_paths]
        st.session_state.trace_excel_bytes = excel_bytes
        st.success("[OK] Cómputo completado exitosamente y trazas interinas exportadas a disco.")

if st.session_state.calc_result is not None:
    res = st.session_state.calc_result
    coef = st.session_state.coef_capital

    cats = sorted({b.risk_category for b in st.session_state.bonds_dataclasses})
    cats_label = ", ".join(str(c) for c in cats)
    eq_status = (
        "Sin posiciones / Excluidas ($0.00)"
        if res.equity_capital == 0.0
        else "Trading Book Activo"
    )
    fx_currencies = sorted({fx.currency for fx in st.session_state.fx_dataclasses})
    fx_status = (
        f"Sin exposición extranjera ({', '.join(fx_currencies)})"
        if res.fx_capital == 0.0 and fx_currencies
        else ("Sin posiciones FX" if res.fx_capital == 0.0 else ", ".join(fx_currencies))
    )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("1. Riesgo Libre Riesgo", f"${res.risk_free_capital:,.2f}")
    col2.metric(f"2. Credit Spread (Cat {cats_label})", f"${res.credit_spread_capital:,.2f}")
    col3.metric("3. Requerimiento Total", f"${res.total_capital_requirement:,.2f}")
    col4.metric(f"4. Activos RWA (Capital/{coef:.0%})", f"${res.risk_weighted_assets:,.2f}")

    st.divider()

    st.subheader("Resumen Tabular de Requerimientos de Capital")
    summary_data = [
        {"Riesgo": "Riesgo General Libre de Riesgo", "Monto Capital (USD)": res.risk_free_capital, "Escenario Ganador": res.winning_scenario, "Ponderación RWA": f"${res.risk_free_capital/coef:,.2f}"},
        {"Riesgo": f"Riesgo Credit Spread (Cat {cats_label})", "Monto Capital (USD)": res.credit_spread_capital, "Escenario Ganador": res.winning_scenario, "Ponderación RWA": f"${res.credit_spread_capital/coef:,.2f}"},
        {"Riesgo": "Riesgo Renta Variable (Acciones)", "Monto Capital (USD)": res.equity_capital, "Escenario Ganador": eq_status, "Ponderación RWA": f"${res.equity_capital/coef:,.2f}"},
        {"Riesgo": "Riesgo Tipo de Cambio (FX)", "Monto Capital (USD)": res.fx_capital, "Escenario Ganador": fx_status, "Ponderación RWA": f"${res.fx_capital/coef:,.2f}"},
        {"Riesgo": "REQUERIMIENTO TOTAL CONSOLIDADO", "Monto Capital (USD)": res.total_capital_requirement, "Escenario Ganador": res.winning_scenario, "Ponderación RWA": f"${res.risk_weighted_assets:,.2f}"},
    ]
    st.table(pd.DataFrame(summary_data))

    if st.session_state.audit_traces is not None:
        st.divider()
        st.subheader("Auditoría y Trazabilidad Interina por Instrumento")
        if st.session_state.trace_excel_path:
            st.info(
                f"**Archivos físicos generados en `local-ui/traces/`:**\n"
                f"- Libro Excel consolidado: `{st.session_state.trace_excel_path}`\n"
                f"- CSVs individuales ({len(st.session_state.trace_csv_paths)} archivos): "
                f"`{Path(st.session_state.trace_csv_paths[0]).parent}`"
            )
        if st.session_state.trace_excel_bytes is not None:
            st.download_button(
                label="Descargar Traza Completa por Instrumento (.xlsx)",
                data=st.session_state.trace_excel_bytes,
                file_name=Path(st.session_state.trace_excel_path).name if st.session_state.trace_excel_path else "traza_sbp.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )

        trace_items = list(st.session_state.audit_traces.items())
        tabs = st.tabs([name for name, _ in trace_items])
        for tab, (name, df_trace) in zip(tabs, trace_items):
            with tab:
                st.dataframe(df_trace, use_container_width=True)
