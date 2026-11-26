"""
Módulo de gestión del estado de sesión (st.session_state) en memoria para la aplicación Streamlit.
"""

from datetime import date
import streamlit as st


def init_session_state():
    """Inicializa el estado de sesión de forma segura e idempotente."""
    if "analysis_date" not in st.session_state:
        st.session_state.analysis_date = date(2026, 3, 31)
    if "coef_capital" not in st.session_state:
        st.session_state.coef_capital = 0.08

    # Dataframes de insumos cargados
    if "df_bonds" not in st.session_state:
        st.session_state.df_bonds = None
    if "df_yields" not in st.session_state:
        st.session_state.df_yields = None
    if "df_flows" not in st.session_state:
        st.session_state.df_flows = None
    if "df_equities" not in st.session_state:
        st.session_state.df_equities = None
    if "df_fx" not in st.session_state:
        st.session_state.df_fx = None

    # Objetos tipados de local-dev/market_risk
    if "bonds_dataclasses" not in st.session_state:
        st.session_state.bonds_dataclasses = []
    if "yield_curve_obj" not in st.session_state:
        st.session_state.yield_curve_obj = None
    if "equities_dataclasses" not in st.session_state:
        st.session_state.equities_dataclasses = []
    if "fx_dataclasses" not in st.session_state:
        st.session_state.fx_dataclasses = []

    # Resultados de cómputo
    if "calc_result" not in st.session_state:
        st.session_state.calc_result = None
    if "audit_traces" not in st.session_state:
        st.session_state.audit_traces = None
    if "trace_excel_bytes" not in st.session_state:
        st.session_state.trace_excel_bytes = None
    if "trace_excel_path" not in st.session_state:
        st.session_state.trace_excel_path = None
    if "trace_csv_paths" not in st.session_state:
        st.session_state.trace_csv_paths = []
    if "dq_status" not in st.session_state:
        st.session_state.dq_status = {
            "gl_reconciled": False,
            "private_equity_excluded": False,
            "yield_curve_valid": False,
        }
