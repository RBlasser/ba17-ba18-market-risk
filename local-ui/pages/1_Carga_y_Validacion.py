"""
Página 1: Carga de Insumos CSV y Control de Calidad / Reconciliación Contable (DQ).
"""

import os
from pathlib import Path
import sys
import pandas as pd
import streamlit as st

LOCAL_UI = Path(__file__).resolve().parents[1]
if str(LOCAL_UI) not in sys.path:
    sys.path.insert(0, str(LOCAL_UI))

from modules.session_state import init_session_state
from modules.loaders import (
    compute_portfolio_sensitivities,
    load_bonds_csv,
    load_equities_csv,
    load_flows_csv,
    load_fx_csv,
    load_yields_csv,
    validate_cross_file_fecha_cierre,
)

st.set_page_config(page_title="Carga de Insumos", layout="wide")

# Asegurar inicialidad del estado de sesión
init_session_state()

st.title("Carga y Validación de Insumos (CSV Input Zone)")
st.markdown(
    "Cargue los 5 archivos CSV de mercado para alimentar el motor cuantitativo del Acuerdo 003-2018."
)

st.divider()

col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Cartera Trading (Bonos)")
    up_bonds = st.file_uploader(
        "Subir 01_cartera_trading_posiciones.csv", type=["csv"], key="u_bonds"
    )

    st.subheader("2. Curva Libre de Riesgo (Yields)")
    up_yields = st.file_uploader(
        "Subir 02_curva_rendimiento_yields.csv", type=["csv"], key="u_yields"
    )

    st.subheader("3. Flujos de Amortización por Bono")
    up_flows = st.file_uploader(
        "Subir 03_flujos_amortizacion_bonos.csv", type=["csv"], key="u_flows"
    )

with col2:
    st.subheader("4. Posiciones Renta Variable")
    up_equities = st.file_uploader(
        "Subir 04_posiciones_renta_variable.csv", type=["csv"], key="u_equities"
    )

    st.subheader("5. Exposiciones FX")
    up_fx = st.file_uploader(
        "Subir 05_posiciones_tipo_cambio_fx.csv", type=["csv"], key="u_fx"
    )

    st.markdown("---")
    if st.button("Autocargar Insumos por Defecto (Carpeta insumos/)", type="secondary"):
        base_dir = os.path.join(os.path.dirname(__file__), "..", "insumos")
        try:
            with open(os.path.join(base_dir, "01_cartera_trading_posiciones.csv"), "rb") as f:
                tmp_df_bonds, tmp_bonds = load_bonds_csv(f)
            with open(os.path.join(base_dir, "02_curva_rendimiento_yields.csv"), "rb") as f:
                tmp_df_yields, tmp_yc = load_yields_csv(f, st.session_state.analysis_date)
            with open(os.path.join(base_dir, "03_flujos_amortizacion_bonos.csv"), "rb") as f:
                tmp_df_flows = load_flows_csv(f)
            with open(os.path.join(base_dir, "04_posiciones_renta_variable.csv"), "rb") as f:
                tmp_df_eq, tmp_eq = load_equities_csv(f)
            with open(os.path.join(base_dir, "05_posiciones_tipo_cambio_fx.csv"), "rb") as f:
                tmp_df_fx, tmp_fx = load_fx_csv(f)

            fecha_cierre_detectada = validate_cross_file_fecha_cierre({
                "01_cartera_trading_posiciones.csv": tmp_df_bonds,
                "02_curva_rendimiento_yields.csv": tmp_df_yields,
                "03_flujos_amortizacion_bonos.csv": tmp_df_flows,
                "04_posiciones_renta_variable.csv": tmp_df_eq,
                "05_posiciones_tipo_cambio_fx.csv": tmp_df_fx,
            })
            tmp_yc.analysis_date = fecha_cierre_detectada
            tmp_bonds = compute_portfolio_sensitivities(
                bonds=tmp_bonds,
                df_bonds=tmp_df_bonds,
                df_flows=tmp_df_flows,
                yield_curve=tmp_yc,
            )

            # Compromiso atómico en session_state solo cuando todos los insumos y sensibilidades son válidos
            st.session_state.df_bonds = tmp_df_bonds
            st.session_state.df_yields = tmp_df_yields
            st.session_state.yield_curve_obj = tmp_yc
            st.session_state.df_flows = tmp_df_flows
            st.session_state.df_equities = tmp_df_eq
            st.session_state.equities_dataclasses = tmp_eq
            st.session_state.df_fx = tmp_df_fx
            st.session_state.fx_dataclasses = tmp_fx
            st.session_state.bonds_dataclasses = tmp_bonds
            st.session_state.analysis_date = fecha_cierre_detectada

            st.success(
                f"[OK] Insumos cargados para FECHA_CIERRE={fecha_cierre_detectada.strftime('%Y%m%d')} "
                f"({fecha_cierre_detectada}) y sensibilidades DV01 calculadas dinámicamente con éxito."
            )
        except Exception as e:
            st.error(f"[ERROR] Error cargando insumos automáticos o calculando sensibilidades: {str(e)}")

# Procesar archivos subidos manualmente de forma atómica
try:
    if any([up_bonds, up_yields, up_flows, up_equities, up_fx]):
        tmp_df_bonds, tmp_bonds = (
            load_bonds_csv(up_bonds) if up_bonds
            else (st.session_state.df_bonds, list(st.session_state.bonds_dataclasses))
        )
        tmp_df_yields, tmp_yc = (
            load_yields_csv(up_yields, st.session_state.analysis_date) if up_yields
            else (st.session_state.df_yields, st.session_state.yield_curve_obj)
        )
        tmp_df_flows = load_flows_csv(up_flows) if up_flows else st.session_state.df_flows
        tmp_df_eq, tmp_eq = (
            load_equities_csv(up_equities) if up_equities
            else (st.session_state.df_equities, list(st.session_state.equities_dataclasses))
        )
        tmp_df_fx, tmp_fx = (
            load_fx_csv(up_fx) if up_fx
            else (st.session_state.df_fx, list(st.session_state.fx_dataclasses))
        )

        fecha_cierre_detectada = validate_cross_file_fecha_cierre({
            "01_cartera_trading_posiciones.csv": tmp_df_bonds,
            "02_curva_rendimiento_yields.csv": tmp_df_yields,
            "03_flujos_amortizacion_bonos.csv": tmp_df_flows,
            "04_posiciones_renta_variable.csv": tmp_df_eq,
            "05_posiciones_tipo_cambio_fx.csv": tmp_df_fx,
        })
        if tmp_yc is not None:
            tmp_yc.analysis_date = fecha_cierre_detectada

        if tmp_bonds and tmp_df_bonds is not None and tmp_df_flows is not None and tmp_yc is not None:
            tmp_bonds = compute_portfolio_sensitivities(
                bonds=tmp_bonds,
                df_bonds=tmp_df_bonds,
                df_flows=tmp_df_flows,
                yield_curve=tmp_yc,
            )

        st.session_state.df_bonds = tmp_df_bonds
        st.session_state.bonds_dataclasses = tmp_bonds
        st.session_state.df_yields = tmp_df_yields
        st.session_state.yield_curve_obj = tmp_yc
        st.session_state.df_flows = tmp_df_flows
        st.session_state.df_equities = tmp_df_eq
        st.session_state.equities_dataclasses = tmp_eq
        st.session_state.df_fx = tmp_df_fx
        st.session_state.fx_dataclasses = tmp_fx
        st.session_state.analysis_date = fecha_cierre_detectada
except Exception as e:
    st.error(f"[ERROR] Error procesando insumos CSV: {str(e)}")

st.divider()
if st.session_state.df_flows is not None:
    n_vencidos = st.session_state.df_flows.attrs.get("flujos_vencidos_descartados", 0)
    if n_vencidos > 0:
        fc_flujos = st.session_state.df_flows.attrs.get("fecha_cierre_flujos", st.session_state.analysis_date)
        st.warning(
            f"[AVISO] Se detectaron **{n_vencidos} flujo(s) con fecha pasada o igual al cierre** "
            f"(`FECHA_FLUJO <= {fc_flujos}`) en `03_flujos_amortizacion_bonos.csv`, los cuales fueron "
            f"**descartados automáticamente** del cálculo. Recuerde suministrar los valores numéricos "
            f"en formato limpio (sin separadores de miles como comas ni caracteres como `-`)."
        )
st.subheader("Estado de Calidad de Datos (Data Quality y Reconciliación)")

if st.session_state.df_bonds is not None:
    gl_tot = st.session_state.df_bonds["VALOR_CONTABLE_GL"].sum()
    mv_tot = st.session_state.df_bonds["VALOR_MERCADO"].sum()
    diff = abs(gl_tot - mv_tot)

    col_a, col_b, col_c = st.columns(3)
    col_a.metric("Valor Contable G/L", f"${gl_tot:,.2f}")
    col_b.metric("Valor Mercado Trading", f"${mv_tot:,.2f}")
    col_c.metric("Descalce G/L vs Mercado", f"${diff:,.2f}", delta="-Tolerado" if diff < 50000 else "-Revisar")

    if diff > 100000:
        st.warning("[ALERTA] El descalce G/L supera los $100,000 USD. Verificar saldos contables.")
    else:
        st.success("Conciliación Contable Exitosa (G/L vs. Mercado negociable)")

    st.dataframe(st.session_state.df_bonds, use_container_width=True)
else:
    st.info("Cargue los archivos CSV para habilitar la validación y previsualización de datos.")
