"""
Módulo de trazabilidad y auditoría interina por instrumento para el motor de Riesgo de Mercado.
Genera tablas intermedias paso a paso desde los flujos de efectivo hasta el RWA consolidado,
y las exporta físicamente a disco (Excel multi-pestaña + CSVs individuales) en la carpeta `traces/`.
"""

from datetime import date, datetime
import io
import math
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import pandas as pd

from .cashflow_engine import BondCashFlowPricer, YieldCurve
from .constants import (
    CORRELATION_SCENARIO_FACTORS,
    CREDIT_SPREAD_CATEGORY_WEIGHTS,
    RISK_FREE_WEIGHTS,
    STANDARD_VERTICES,
)
from .engines import (
    CreditSpreadRiskEngine,
    EquityRiskEngine,
    FXRiskEngine,
    RiskFreeInterestRateEngine,
)
from .models import BondPosition, CapitalRequirementResult, EquityPosition, FXPosition


def _build_flows_pricing_trace(
    bonds: List[BondPosition],
    df_bonds: Optional[pd.DataFrame],
    df_flows: Optional[pd.DataFrame],
    yield_curve: Optional[YieldCurve],
) -> pd.DataFrame:
    """Construye la traza paso 1: mapeo de flujos a vértices y DV01 por flujo e ISIN."""
    if df_flows is None or df_flows.empty or yield_curve is None:
        return pd.DataFrame()

    z_spread_map: Dict[str, float] = {}
    if df_bonds is not None and not df_bonds.empty and "ISIN" in df_bonds.columns:
        for _, row in df_bonds.iterrows():
            z_spread_map[str(row["ISIN"]).strip()] = float(row.get("Z_SPREAD", 0.0) or 0.0)

    bond_isins = {b.isin.strip() for b in bonds}
    rows = []

    for _, f_row in df_flows.iterrows():
        isin = str(f_row["ISIN"]).strip()
        if isin not in bond_isins:
            continue

        tenor = float(f_row["PLAZO_ANOS_T"])
        amount = float(f_row["MONTO_FLUJO"])
        z_spread = z_spread_map.get(isin, 0.0)
        mapped = BondCashFlowPricer.map_flow_to_vertex(tenor, amount)

        for vertex_year, mapped_amount in sorted(mapped.items()):
            if vertex_year not in yield_curve.vertex_rates:
                raise ValueError(
                    f"FILOSOFÍA FAIL-FAST: Falta la tasa libre de riesgo para el vértice {vertex_year}Y "
                    "en la curva de rendimientos (02_curva_rendimiento_yields.csv)."
                )
            rf_rate = yield_curve.vertex_rates[vertex_year]
            dv01 = BondCashFlowPricer.calculate_dv01_for_mapped_flow(
                mapped_flow_amount=mapped_amount,
                vertex_year=vertex_year,
                risk_free_rate=rf_rate,
                z_spread=z_spread,
                shock_bp=0.0001,
            )
            peso_vertice = (mapped_amount / amount) if amount != 0 else 0.0
            raw_fecha = f_row.get("FECHA_FLUJO", "")
            parsed_fecha = pd.to_datetime(str(raw_fecha).strip(), errors="coerce")
            fecha_flujo_str = (
                parsed_fecha.strftime("%Y%m%d")
                if pd.notna(parsed_fecha)
                else str(raw_fecha).strip()
            )
            rows.append(
                {
                    "ISIN": isin,
                    "FECHA_FLUJO": fecha_flujo_str,
                    "PLAZO_ANOS_T": round(tenor, 6),
                    "MONTO_FLUJO": round(amount, 2),
                    "VERTICE_ASIGNADO_Y": vertex_year,
                    "PESO_VERTICE": round(peso_vertice, 6),
                    "MONTO_MAPEADO_VERTICE": round(mapped_amount, 2),
                    "TASA_RF_VERTICE": rf_rate,
                    "Z_SPREAD": z_spread,
                    "DV01_FLUJO_ABS": round(abs(dv01), 4),
                }
            )

    return pd.DataFrame(rows)


def _build_sensitivities_trace(
    bonds: List[BondPosition], df_bonds: Optional[pd.DataFrame]
) -> pd.DataFrame:
    """Construye la traza paso 2: matriz de sensibilidades DV01 por ISIN y vértice."""
    z_spread_map: Dict[str, float] = {}
    if df_bonds is not None and not df_bonds.empty and "ISIN" in df_bonds.columns:
        for _, row in df_bonds.iterrows():
            z_spread_map[str(row["ISIN"]).strip()] = float(row.get("Z_SPREAD", 0.0) or 0.0)

    rows = []
    for bond in bonds:
        isin = bond.isin.strip()
        row_data = {
            "ISIN": isin,
            "DESCRIPCION": bond.description,
            "DIVISA": bond.currency,
            "CATEGORIA_RIESGO_SBP": bond.risk_category,
            "VALOR_MERCADO_USD": round(bond.market_value, 2),
            "Z_SPREAD": z_spread_map.get(isin, 0.0),
        }
        total_rf = 0.0
        total_cs = 0.0
        for v in STANDARD_VERTICES:
            sens = bond.sensitivities.get(v)
            val_rf = round(sens.dv01_risk_free, 4) if sens else 0.0
            total_rf += val_rf
            total_cs += round(sens.dv01_credit_spread, 4) if sens else 0.0
            row_data[f"DV01_RF_{v}Y"] = val_rf
        row_data["TOTAL_DV01_RF"] = round(total_rf, 4)
        row_data["TOTAL_DV01_CS"] = round(total_cs, 4)
        rows.append(row_data)

    return pd.DataFrame(rows)


def _build_risk_free_trace(
    bonds: List[BondPosition], rf_winning_capital: float
) -> pd.DataFrame:
    """Construye la traza paso 3: Riesgo Tasa Libre de Riesgo por escenario y vértice."""
    rf_engine = RiskFreeInterestRateEngine()
    vertex_net: Dict[float, float] = {v: 0.0 for v in STANDARD_VERTICES}
    for pos in bonds:
        for v_year, sens in pos.sensitivities.items():
            vertex_net[v_year] = vertex_net.get(v_year, 0.0) + sens.dv01_risk_free

    scenario_capitals: Dict[float, float] = {
        mult: rf_engine.calculate_capital_for_scenario(vertex_net, mult)
        for mult in CORRELATION_SCENARIO_FACTORS
    }
    winning_mult = max(scenario_capitals, key=scenario_capitals.get)

    rows = []
    for mult in CORRELATION_SCENARIO_FACTORS:
        scen_name = f"ESCENARIO_{mult:.2f}X"
        scen_cap = scenario_capitals[mult]
        is_winner = mult == winning_mult
        for v in STANDARD_VERTICES:
            if v not in RISK_FREE_WEIGHTS:
                raise ValueError(
                    f"FILOSOFÍA FAIL-FAST: Vértice '{v}' no existe en RISK_FREE_WEIGHTS."
                )
            slrn = vertex_net.get(v, 0.0)
            weight = RISK_FREE_WEIGHTS[v]
            klr = slrn * weight
            rows.append(
                {
                    "ESCENARIO": scen_name,
                    "MULTIPLICADOR_CORR": mult,
                    "ES_ESCENARIO_GANADOR": is_winner,
                    "VERTICE_ANO": v,
                    "SLRN_NETA_DV01": round(slrn, 4),
                    "PONDERADOR_SBP": weight,
                    "CAPITAL_VERTICE_KLR": round(klr, 2),
                    "CAPITAL_CONSOLIDADO_ESCENARIO": round(scen_cap, 2),
                    "CAPITAL_FINAL_RF_USD": round(rf_winning_capital, 2) if is_winner else None,
                }
            )

    return pd.DataFrame(rows)


def _build_credit_spread_trace(bonds: List[BondPosition]) -> pd.DataFrame:
    """Construye la traza paso 4: Riesgo Credit Spread por escenario, categoría, ISIN y vértice."""
    cs_engine = CreditSpreadRiskEngine()
    scenario_capitals: Dict[float, float] = {
        mult: cs_engine.calculate_capital_for_scenario(bonds, mult)
        for mult in CORRELATION_SCENARIO_FACTORS
    }
    winning_mult = max(scenario_capitals, key=scenario_capitals.get)

    rows = []
    for mult in CORRELATION_SCENARIO_FACTORS:
        scen_name = f"ESCENARIO_{mult:.2f}X"
        scen_cap = scenario_capitals[mult]
        is_winner = mult == winning_mult

        # Calcular K_h por categoría en este escenario
        cat_items: Dict[int, List[Tuple[str, float, float]]] = {}
        for pos in bonds:
            cat = pos.risk_category
            if cat not in CREDIT_SPREAD_CATEGORY_WEIGHTS:
                raise ValueError(
                    f"FILOSOFÍA FAIL-FAST: Categoría SBP '{cat}' (ISIN {pos.isin}) no existe en CREDIT_SPREAD_CATEGORY_WEIGHTS."
                )
            weight = CREDIT_SPREAD_CATEGORY_WEIGHTS[cat]
            cat_items.setdefault(cat, [])
            for v_year, sens in pos.sensitivities.items():
                if sens.dv01_credit_spread != 0.0:
                    kdr = abs(sens.dv01_credit_spread) * weight
                    cat_items[cat].append((pos.isin, v_year, kdr))

        cat_capitals: Dict[int, float] = {}
        for cat, items in cat_items.items():
            if not items:
                cat_capitals[cat] = 0.0
            elif cat == 16:
                cat_capitals[cat] = sum(item[2] for item in items)
            else:
                sum_sq = sum(item[2] ** 2 for item in items)
                cross = 0.0
                for i in range(len(items)):
                    b1, v1, k1 = items[i]
                    for j in range(i + 1, len(items)):
                        b2, v2, k2 = items[j]
                        if b1 == b2 and v1 != v2:
                            base_rho = 0.65
                        elif b1 != b2 and v1 == v2:
                            base_rho = 0.35
                        elif b1 != b2 and v1 != v2:
                            base_rho = 0.2275
                        else:
                            base_rho = 0.0
                        cross += min(1.0, base_rho * mult) * k1 * k2
                cat_capitals[cat] = math.sqrt(max(sum_sq + 2.0 * cross, 0.0))

        for pos in bonds:
            cat = pos.risk_category
            if cat not in CREDIT_SPREAD_CATEGORY_WEIGHTS:
                raise ValueError(
                    f"FILOSOFÍA FAIL-FAST: Categoría SBP '{cat}' (ISIN {pos.isin}) no existe en CREDIT_SPREAD_CATEGORY_WEIGHTS."
                )
            weight = CREDIT_SPREAD_CATEGORY_WEIGHTS[cat]
            for v_year, sens in sorted(pos.sensitivities.items()):
                if sens.dv01_credit_spread == 0.0:
                    continue
                kdr = abs(sens.dv01_credit_spread) * weight
                rows.append(
                    {
                        "ESCENARIO": scen_name,
                        "MULTIPLICADOR_CORR": mult,
                        "ES_ESCENARIO_GANADOR": is_winner,
                        "CATEGORIA_SBP": cat,
                        "ISIN": pos.isin,
                        "VERTICE_ANO": v_year,
                        "DV01_CS": round(sens.dv01_credit_spread, 4),
                        "PONDERADOR_CAT": weight,
                        "KDR_INDIVIDUAL": round(kdr, 2),
                        "CAPITAL_CATEGORIA_Kh": round(cat_capitals.get(cat, 0.0), 2),
                        "CAPITAL_CONSOLIDADO_ESCENARIO": round(scen_cap, 2),
                    }
                )

    return pd.DataFrame(rows)


def _build_equity_and_fx_trace(
    equities: List[EquityPosition], fx_positions: List[FXPosition]
) -> pd.DataFrame:
    """Construye la traza paso 5: detalle por instrumento de Renta Variable y FX."""
    cols = [
        "MODULO",
        "IDENTIFICADOR",
        "DESCRIPCION",
        "EXPOSICION_O_VALOR_USD",
        "ES_TRADING_BOOK",
        "ES_PRIVATE_EQUITY",
        "VOLATILIDAD_30D",
        "DIAS_INACTIVOS_30D",
        "ESTADO_REGLA_SBP",
        "PONDERADOR",
        "CAPITAL_INDIVIDUAL_USD",
    ]
    eq_engine = EquityRiskEngine()
    rows = []

    for eq in equities:
        excluded = eq.is_private_equity or not eq.is_trading_book
        if excluded:
            motivo = "EXCLUIDO (Private Equity / Fuera de Trading Book)"
            weight = 0.0
            k_ind = 0.0
        else:
            motivo = "INCLUIDO (Trading Book Activo)"
            weight = eq_engine.get_risk_weight(eq.volatility_30d, eq.inactive_days_30d)
            k_ind = eq.market_value * weight

        rows.append(
            {
                "MODULO": "RENTA_VARIABLE",
                "IDENTIFICADOR": eq.ticker_or_id,
                "DESCRIPCION": eq.description,
                "EXPOSICION_O_VALOR_USD": round(eq.market_value, 2),
                "ES_TRADING_BOOK": eq.is_trading_book,
                "ES_PRIVATE_EQUITY": eq.is_private_equity,
                "VOLATILIDAD_30D": eq.volatility_30d,
                "DIAS_INACTIVOS_30D": eq.inactive_days_30d,
                "ESTADO_REGLA_SBP": motivo,
                "PONDERADOR": weight,
                "CAPITAL_INDIVIDUAL_USD": round(k_ind, 2),
            }
        )

    for fx in fx_positions:
        is_functional = fx.currency.upper() in ["USD", "PAB"]
        weight = 0.0 if is_functional else 0.30
        k_fx = 0.0 if is_functional else abs(fx.net_exposure_usd) * 0.30
        rows.append(
            {
                "MODULO": "TIPO_CAMBIO_FX",
                "IDENTIFICADOR": fx.currency,
                "DESCRIPCION": f"Posición neta en {fx.currency}",
                "EXPOSICION_O_VALOR_USD": round(fx.net_exposure_usd, 2),
                "ES_TRADING_BOOK": None,
                "ES_PRIVATE_EQUITY": None,
                "VOLATILIDAD_30D": None,
                "DIAS_INACTIVOS_30D": None,
                "ESTADO_REGLA_SBP": "EXCLUIDO (Moneda Funcional USD/PAB)" if is_functional else "INCLUIDO (30% Posición Neta)",
                "PONDERADOR": weight,
                "CAPITAL_INDIVIDUAL_USD": round(k_fx, 2),
            }
        )

    return pd.DataFrame(rows, columns=cols)


def _build_summary_trace(
    calc_result: CapitalRequirementResult, coef_capital: float, analysis_date: date
) -> pd.DataFrame:
    """Construye la traza paso 6: resumen consolidado final (equivalente BAN18)."""
    fecha_corte_str = analysis_date.strftime("%Y%m%d")
    rows = [
        {
            "RUBRO_SBP": "100100",
            "CONCEPTO": "Riesgo General de Tasa de Interés (Libre de Riesgo)",
            "CAPITAL_USD": calc_result.risk_free_capital,
            "COEF_CAPITAL": coef_capital,
            "RWA_USD": round(calc_result.risk_free_capital / coef_capital, 2),
            "ESCENARIO_GANADOR": calc_result.winning_scenario,
            "FECHA_CORTE": fecha_corte_str,
        },
        {
            "RUBRO_SBP": "100210",
            "CONCEPTO": "Riesgo de Diferencial de Rendimiento (Credit Spread)",
            "CAPITAL_USD": calc_result.credit_spread_capital,
            "COEF_CAPITAL": coef_capital,
            "RWA_USD": round(calc_result.credit_spread_capital / coef_capital, 2),
            "ESCENARIO_GANADOR": calc_result.winning_scenario,
            "FECHA_CORTE": fecha_corte_str,
        },
        {
            "RUBRO_SBP": "110000",
            "CONCEPTO": "Riesgo de Renta Variable (Acciones)",
            "CAPITAL_USD": calc_result.equity_capital,
            "COEF_CAPITAL": coef_capital,
            "RWA_USD": round(calc_result.equity_capital / coef_capital, 2),
            "ESCENARIO_GANADOR": "N/A",
            "FECHA_CORTE": fecha_corte_str,
        },
        {
            "RUBRO_SBP": "120000",
            "CONCEPTO": "Riesgo de Tipo de Cambio (FX)",
            "CAPITAL_USD": calc_result.fx_capital,
            "COEF_CAPITAL": coef_capital,
            "RWA_USD": round(calc_result.fx_capital / coef_capital, 2),
            "ESCENARIO_GANADOR": "N/A",
            "FECHA_CORTE": fecha_corte_str,
        },
        {
            "RUBRO_SBP": "TOTAL",
            "CONCEPTO": "REQUERIMIENTO TOTAL RIESGO DE MERCADO",
            "CAPITAL_USD": calc_result.total_capital_requirement,
            "COEF_CAPITAL": coef_capital,
            "RWA_USD": calc_result.risk_weighted_assets,
            "ESCENARIO_GANADOR": calc_result.winning_scenario,
            "FECHA_CORTE": fecha_corte_str,
        },
    ]
    return pd.DataFrame(rows)


def _build_definitions_trace() -> pd.DataFrame:
    """Construye la pestaña 00_Definiciones con la descripción y fórmula matemática de cada columna."""
    rows: List[Dict[str, str]] = [
        # 01_Flujos_y_Pricing (10 cols)
        {
            "PESTANA_EVIDENCIA": "01_Flujos_y_Pricing",
            "COLUMNA": "ISIN",
            "DESCRIPCION": "Código alfanumérico internacional (ISO 6166) que identifica el título de renta fija al cual pertenece el flujo proyectado.",
            "FORMULA_MATEMATICA_CONCEPTUAL": "Dato maestro de entrada (bono i)",
        },
        {
            "PESTANA_EVIDENCIA": "01_Flujos_y_Pricing",
            "COLUMNA": "FECHA_FLUJO",
            "DESCRIPCION": "Fecha contractual de pago del cupón o amortización de capital en formato YYYYMMDD (excluyendo flujos vencidos con fecha <= FECHA_CIERRE).",
            "FORMULA_MATEMATICA_CONCEPTUAL": "Dato contractual filtrado: FECHA_FLUJO > FECHA_CIERRE",
        },
        {
            "PESTANA_EVIDENCIA": "01_Flujos_y_Pricing",
            "COLUMNA": "PLAZO_ANOS_T",
            "DESCRIPCION": "Plazo remanente en años desde la fecha de cierre hasta la fecha de pago del flujo (T_k), utilizado para la distribución lineal entre vértices estándar SBP.",
            "FORMULA_MATEMATICA_CONCEPTUAL": "T_k = (FECHA_FLUJO_k - FECHA_CIERRE) / Base_Anual (insumo de flujos)",
        },
        {
            "PESTANA_EVIDENCIA": "01_Flujos_y_Pricing",
            "COLUMNA": "MONTO_FLUJO",
            "DESCRIPCION": "Monto nominal total del flujo de efectivo futuro (cupón y/o principal) en USD antes de su mapeo a vértices.",
            "FORMULA_MATEMATICA_CONCEPTUAL": "F_k (flujo contractual futuro en USD)",
        },
        {
            "PESTANA_EVIDENCIA": "01_Flujos_y_Pricing",
            "COLUMNA": "VERTICE_ASIGNADO_Y",
            "DESCRIPCION": "Vértice temporal estándar SBP (en años) al que se asigna total o parcialmente el flujo F_k.",
            "FORMULA_MATEMATICA_CONCEPTUAL": "V ∈ {0.25, 0.5, 1, 2, 3, 4, 5, 10, 15, 20, 30}: V_inf <= T_k <= V_sup (topes 0.25 y 30)",
        },
        {
            "PESTANA_EVIDENCIA": "01_Flujos_y_Pricing",
            "COLUMNA": "PESO_VERTICE",
            "DESCRIPCION": "Proporción del flujo asignada al vértice V bajo la regla de interpolación lineal inversa SBP (los pesos de un flujo suman 1.0).",
            "FORMULA_MATEMATICA_CONCEPTUAL": "w_inf = (V_sup - T_k) / (V_sup - V_inf); w_sup = (T_k - V_inf) / (V_sup - V_inf); w = 1 si T_k <= 0.25 o T_k >= 30",
        },
        {
            "PESTANA_EVIDENCIA": "01_Flujos_y_Pricing",
            "COLUMNA": "MONTO_MAPEADO_VERTICE",
            "DESCRIPCION": "Fracción del flujo de efectivo en USD asignada al vértice V para su posterior valoración y cálculo de sensibilidad DV01.",
            "FORMULA_MATEMATICA_CONCEPTUAL": "N_{k,v} = F_k × w_{k,v}",
        },
        {
            "PESTANA_EVIDENCIA": "01_Flujos_y_Pricing",
            "COLUMNA": "TASA_RF_VERTICE",
            "DESCRIPCION": "Tasa cupón cero libre de riesgo en decimal correspondiente al vértice asignado V, obtenida de la curva de rendimientos de la fecha de cierre.",
            "FORMULA_MATEMATICA_CONCEPTUAL": "r_v = YieldCurve(V)",
        },
        {
            "PESTANA_EVIDENCIA": "01_Flujos_y_Pricing",
            "COLUMNA": "Z_SPREAD",
            "DESCRIPCION": "Diferencial de rendimiento constante (en decimal) propio del bono sobre la curva libre de riesgo, sumado a r_v en la tasa de descuento.",
            "FORMULA_MATEMATICA_CONCEPTUAL": "z_i (insumo de mercado del bono i)",
        },
        {
            "PESTANA_EVIDENCIA": "01_Flujos_y_Pricing",
            "COLUMNA": "DV01_FLUJO_ABS",
            "DESCRIPCION": "Sensibilidad absoluta del valor presente del flujo mapeado N_{k,v} ante un desplazamiento paralelo de +1 pb (+0.0001) en la tasa total (r_v + z_i), escalada por unidad de tasa.",
            "FORMULA_MATEMATICA_CONCEPTUAL": "DV01_{k,v} = | ( N_{k,v}·(1 + r_v + z_i + 0.0001)^(-V) - N_{k,v}·(1 + r_v + z_i)^(-V) ) / 0.0001 |",
        },
        # 02_Sensibilidades_ISIN (19 cols)
        {
            "PESTANA_EVIDENCIA": "02_Sensibilidades_ISIN",
            "COLUMNA": "ISIN",
            "DESCRIPCION": "Código identificador único (ISO 6166) del bono dentro de la cartera de negociación (Trading Book).",
            "FORMULA_MATEMATICA_CONCEPTUAL": "Dato maestro de entrada (bono i)",
        },
        {
            "PESTANA_EVIDENCIA": "02_Sensibilidades_ISIN",
            "COLUMNA": "DESCRIPCION",
            "DESCRIPCION": "Nombre descriptivo del emisor, cupón y vencimiento del bono.",
            "FORMULA_MATEMATICA_CONCEPTUAL": "Atributo descriptivo de entrada",
        },
        {
            "PESTANA_EVIDENCIA": "02_Sensibilidades_ISIN",
            "COLUMNA": "DIVISA",
            "DESCRIPCION": "Moneda de denominación del instrumento (ej. USD).",
            "FORMULA_MATEMATICA_CONCEPTUAL": "Atributo de entrada (divisa d)",
        },
        {
            "PESTANA_EVIDENCIA": "02_Sensibilidades_ISIN",
            "COLUMNA": "CATEGORIA_RIESGO_SBP",
            "DESCRIPCION": "Categoría regulatoria (1 a 16) de la Tabla 2 del Acuerdo No. 003-2018 según calidad crediticia (IG vs HY/NR) y sector del emisor (ej. 9 = Soberano HY/NR).",
            "FORMULA_MATEMATICA_CONCEPTUAL": "h ∈ {1, ..., 16} (clasificación normativa SBP)",
        },
        {
            "PESTANA_EVIDENCIA": "02_Sensibilidades_ISIN",
            "COLUMNA": "VALOR_MERCADO_USD",
            "DESCRIPCION": "Valor razonable o de mercado vigente de la posición del bono expresado en USD.",
            "FORMULA_MATEMATICA_CONCEPTUAL": "VM_i (dato de mercado de entrada en USD)",
        },
        {
            "PESTANA_EVIDENCIA": "02_Sensibilidades_ISIN",
            "COLUMNA": "Z_SPREAD",
            "DESCRIPCION": "Diferencial de rendimiento constante (en decimal) del bono sobre la curva cupón cero libre de riesgo.",
            "FORMULA_MATEMATICA_CONCEPTUAL": "z_i (dato de mercado de entrada por ISIN)",
        },
    ]

    for v in STANDARD_VERTICES:
        rows.append(
            {
                "PESTANA_EVIDENCIA": "02_Sensibilidades_ISIN",
                "COLUMNA": f"DV01_RF_{v}Y",
                "DESCRIPCION": f"Sensibilidad DV01 de tasa libre de riesgo del bono acumulada en el vértice estándar de {v:g} año(s), evaluada sobre el flujo total mapeado del bono en dicho vértice.",
                "FORMULA_MATEMATICA_CONCEPTUAL": f"SLR_{{i,{v:g}}} = | ( N_{{i,{v:g}}}·(1 + r_{{{v:g}}} + z_i + 0.0001)^(-{v:g}) - N_{{i,{v:g}}}·(1 + r_{{{v:g}}} + z_i)^(-{v:g}) ) / 0.0001 |, con N_{{i,{v:g}}} = Σ_k N_{{i,k,{v:g}}}",
            }
        )

    rows.extend(
        [
            {
                "PESTANA_EVIDENCIA": "02_Sensibilidades_ISIN",
                "COLUMNA": "TOTAL_DV01_RF",
                "DESCRIPCION": "Suma agregada de las sensibilidades DV01 de tasa libre de riesgo del bono a través de los 11 vértices estándar SBP.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "TOTAL_DV01_RF_i = Σ_{v ∈ V_SBP} SLR_{i,v}",
            },
            {
                "PESTANA_EVIDENCIA": "02_Sensibilidades_ISIN",
                "COLUMNA": "TOTAL_DV01_CS",
                "DESCRIPCION": "Suma agregada de las sensibilidades DV01 de diferencial de rendimiento (Credit Spread) del bono en los 11 vértices (sin cobertura crediticia coincide con TOTAL_DV01_RF).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "TOTAL_DV01_CS_i = Σ_{v ∈ V_SBP} SDR_{i,v}, con SDR_{i,v} = SLR_{i,v}",
            },
            # 03_Libre_Riesgo (9 cols)
            {
                "PESTANA_EVIDENCIA": "03_Libre_Riesgo",
                "COLUMNA": "ESCENARIO",
                "DESCRIPCION": "Nombre del escenario regulatorio de estrés de correlaciones evaluado conforme al Acuerdo No. 003-2018 (ESCENARIO_1.25X, ESCENARIO_1.00X o ESCENARIO_0.75X).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "Etiqueta del escenario m ∈ {1.25, 1.00, 0.75}",
            },
            {
                "PESTANA_EVIDENCIA": "03_Libre_Riesgo",
                "COLUMNA": "MULTIPLICADOR_CORR",
                "DESCRIPCION": "Factor multiplicador aplicado a las correlaciones base entre vértices para evaluar correlación alta (1.25), base (1.00) y baja (0.75), con tope de 1.00.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "m ∈ {1.25, 1.00, 0.75}; ρ_{ij}(m) = min(1.0, max(exp(-0.03·|T_i - T_j|/min(T_i, T_j)), 0.40) × m)",
            },
            {
                "PESTANA_EVIDENCIA": "03_Libre_Riesgo",
                "COLUMNA": "ES_ESCENARIO_GANADOR",
                "DESCRIPCION": "Indicador booleano (True/False) que señala si el escenario produjo el máximo requerimiento de capital por tasa libre de riesgo (criterio conservador SBP).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "True si K_RF(m) = max(K_RF(1.25), K_RF(1.00), K_RF(0.75)); False en caso contrario",
            },
            {
                "PESTANA_EVIDENCIA": "03_Libre_Riesgo",
                "COLUMNA": "VERTICE_ANO",
                "DESCRIPCION": "Plazo en años correspondiente a cada uno de los 11 vértices estándar de la curva libre de riesgo SBP.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "v ∈ {0.25, 0.5, 1, 2, 3, 4, 5, 10, 15, 20, 30}",
            },
            {
                "PESTANA_EVIDENCIA": "03_Libre_Riesgo",
                "COLUMNA": "SLRN_NETA_DV01",
                "DESCRIPCION": "Sensibilidad neta agregada de toda la cartera de bonos en el vértice v.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "SLRN_v = Σ_i SLR_{i,v}",
            },
            {
                "PESTANA_EVIDENCIA": "03_Libre_Riesgo",
                "COLUMNA": "PONDERADOR_SBP",
                "DESCRIPCION": "Ponderador de riesgo regulatorio (en decimal) asignado por el Acuerdo No. 003-2018 a cada vértice (desde 0.0240 en 0.25Y hasta 0.0150 en 5Y–30Y).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "p_v = Tabla_Ponderadores_RF_SBP(v)",
            },
            {
                "PESTANA_EVIDENCIA": "03_Libre_Riesgo",
                "COLUMNA": "CAPITAL_VERTICE_KLR",
                "DESCRIPCION": "Requerimiento de capital ponderado del vértice v antes de la agregación cuadrática con correlaciones inter-vértices.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "KLR_v = SLRN_v × p_v",
            },
            {
                "PESTANA_EVIDENCIA": "03_Libre_Riesgo",
                "COLUMNA": "CAPITAL_CONSOLIDADO_ESCENARIO",
                "DESCRIPCION": "Requerimiento total de capital por tasa libre de riesgo del escenario m tras agregar cuadráticamente todos los vértices. Valor agregado a nivel escenario repetido en sus 11 filas (NO sumar verticalmente).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "K_RF(m) = √( Σ_i KLR_i² + 2·Σ_{i<j} ρ_{ij}(m)·KLR_i·KLR_j )",
            },
            {
                "PESTANA_EVIDENCIA": "03_Libre_Riesgo",
                "COLUMNA": "CAPITAL_FINAL_RF_USD",
                "DESCRIPCION": "Requerimiento definitivo de capital por Riesgo General de Tasa Libre de Riesgo (Rubro SB100 100100), poblado solo en las filas del escenario ganador (vacío en los demás). Valor agregado de cartera (NO sumar verticalmente).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "K_RF_final = max_{m ∈ {1.25, 1.00, 0.75}} K_RF(m)",
            },
            # 04_Riesgo_Credit_Spread (11 cols)
            {
                "PESTANA_EVIDENCIA": "04_Riesgo_Credit_Spread",
                "COLUMNA": "ESCENARIO",
                "DESCRIPCION": "Nombre del escenario regulatorio de estrés de correlaciones evaluado para Diferencial de Rendimiento (ESCENARIO_1.25X, ESCENARIO_1.00X o ESCENARIO_0.75X).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "Etiqueta del escenario m ∈ {1.25, 1.00, 0.75}",
            },
            {
                "PESTANA_EVIDENCIA": "04_Riesgo_Credit_Spread",
                "COLUMNA": "MULTIPLICADOR_CORR",
                "DESCRIPCION": "Factor multiplicador aplicado a las correlaciones base intra-categoría (0.65, 0.35 y 0.2275), acotado superiormente a 1.00.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "m ∈ {1.25, 1.00, 0.75}; ρ_{ij}(m) = min(1.0, ρ_{ij}^base × m)",
            },
            {
                "PESTANA_EVIDENCIA": "04_Riesgo_Credit_Spread",
                "COLUMNA": "ES_ESCENARIO_GANADOR",
                "DESCRIPCION": "Indicador booleano (True/False) que identifica el escenario que genera el mayor requerimiento de capital por Credit Spread.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "True si K_CS(m) = max(K_CS(1.25), K_CS(1.00), K_CS(0.75)); False en caso contrario",
            },
            {
                "PESTANA_EVIDENCIA": "04_Riesgo_Credit_Spread",
                "COLUMNA": "CATEGORIA_SBP",
                "DESCRIPCION": "Categoría regulatoria de diferencial de rendimiento (1 a 16) de la Tabla 2 SBP que agrupa los bonos para el cálculo del capital por categoría K_h.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "h ∈ {1, ..., 16}",
            },
            {
                "PESTANA_EVIDENCIA": "04_Riesgo_Credit_Spread",
                "COLUMNA": "ISIN",
                "DESCRIPCION": "Código identificador del bono con sensibilidad activa (DV01_CS ≠ 0) en el vértice reportado.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "Identificador del bono b",
            },
            {
                "PESTANA_EVIDENCIA": "04_Riesgo_Credit_Spread",
                "COLUMNA": "VERTICE_ANO",
                "DESCRIPCION": "Vértice temporal estándar SBP en el cual el bono b mantiene sensibilidad activa de Credit Spread.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "v ∈ {0.25, 0.5, 1, 2, 3, 4, 5, 10, 15, 20, 30}",
            },
            {
                "PESTANA_EVIDENCIA": "04_Riesgo_Credit_Spread",
                "COLUMNA": "DV01_CS",
                "DESCRIPCION": "Sensibilidad de diferencial de rendimiento del bono b en el vértice v ante un shock de +1 pb en el spread.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "SDR_{b,v} = DV01_CS(b, v)",
            },
            {
                "PESTANA_EVIDENCIA": "04_Riesgo_Credit_Spread",
                "COLUMNA": "PONDERADOR_CAT",
                "DESCRIPCION": "Ponderador regulatorio de riesgo de Credit Spread (p_h) correspondiente a la categoría h según Tabla 2 del Acuerdo No. 003-2018 (ej. Cat. 9 = 0.030).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "p_h = Tabla_Ponderadores_CS_SBP(h)",
            },
            {
                "PESTANA_EVIDENCIA": "04_Riesgo_Credit_Spread",
                "COLUMNA": "KDR_INDIVIDUAL",
                "DESCRIPCION": "Requerimiento de capital individual ponderado del par (ISIN, vértice) antes de la agregación intra-categoría.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "KDR_{b,v} = |SDR_{b,v}| × p_h",
            },
            {
                "PESTANA_EVIDENCIA": "04_Riesgo_Credit_Spread",
                "COLUMNA": "CAPITAL_CATEGORIA_Kh",
                "DESCRIPCION": "Requerimiento de capital consolidado para toda la categoría h en el escenario m. Agregado no lineal a nivel (ESCENARIO, CATEGORIA_SBP) proyectado en cada fila hija (NO sumar verticalmente).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "h ∈ {1..15}: K_h(m) = √( Σ KDR_i² + 2·Σ_{i<j} min(1, ρ_{ij}^base·m)·KDR_i·KDR_j ), ρ^base = 0.65 (mismo bono, dist. vértice), 0.35 (dist. bono, mismo vértice), 0.2275 (dist. bono, dist. vértice). h = 16: K_16 = Σ KDR_i",
            },
            {
                "PESTANA_EVIDENCIA": "04_Riesgo_Credit_Spread",
                "COLUMNA": "CAPITAL_CONSOLIDADO_ESCENARIO",
                "DESCRIPCION": "Requerimiento total de capital por Credit Spread del escenario m agregando todas las categorías con correlación inter-categoría cero (Rubro SB100 100210/100220). Agregado a nivel escenario repetido en todas sus filas (NO sumar verticalmente).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "K_CS(m) = √( Σ_h K_h(m)² ); K_CS_final = max_{m ∈ {1.25, 1.00, 0.75}} K_CS(m)",
            },
            # 05_Renta_Variable_y_FX (11 cols)
            {
                "PESTANA_EVIDENCIA": "05_Renta_Variable_y_FX",
                "COLUMNA": "MODULO",
                "DESCRIPCION": "Componente de riesgo evaluado en la fila: RENTA_VARIABLE (acciones/fondos) o TIPO_CAMBIO_FX (posiciones netas en divisas).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "Clasificación modular ∈ {RENTA_VARIABLE, TIPO_CAMBIO_FX}",
            },
            {
                "PESTANA_EVIDENCIA": "05_Renta_Variable_y_FX",
                "COLUMNA": "IDENTIFICADOR",
                "DESCRIPCION": "Código TICKER_ID del título de renta variable o código ISO de la divisa (ej. USD, EUR).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "Identificador de instrumento o divisa",
            },
            {
                "PESTANA_EVIDENCIA": "05_Renta_Variable_y_FX",
                "COLUMNA": "DESCRIPCION",
                "DESCRIPCION": "Descripción del instrumento de renta variable o de la posición neta en la divisa evaluada.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "Atributo descriptivo de entrada",
            },
            {
                "PESTANA_EVIDENCIA": "05_Renta_Variable_y_FX",
                "COLUMNA": "EXPOSICION_O_VALOR_USD",
                "DESCRIPCION": "Valor de mercado (E_i) en USD para renta variable o posición neta (Pos_d) en USD para tipo de cambio.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "E_i (Renta Variable) o Pos_d (FX) en USD",
            },
            {
                "PESTANA_EVIDENCIA": "05_Renta_Variable_y_FX",
                "COLUMNA": "ES_TRADING_BOOK",
                "DESCRIPCION": "Indicador booleano de pertenencia al libro de negociación (aplica solo a RENTA_VARIABLE; vacío/None en FX).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "Bandera regulatoria ∈ {True, False} (None en FX)",
            },
            {
                "PESTANA_EVIDENCIA": "05_Renta_Variable_y_FX",
                "COLUMNA": "ES_PRIVATE_EQUITY",
                "DESCRIPCION": "Indicador booleano que señala si es Private Equity o fondo no negociable excluido por norma (aplica solo a RENTA_VARIABLE; vacío/None en FX).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "Bandera regulatoria ∈ {True, False} (None en FX)",
            },
            {
                "PESTANA_EVIDENCIA": "05_Renta_Variable_y_FX",
                "COLUMNA": "VOLATILIDAD_30D",
                "DESCRIPCION": "Indicador de volatilidad a 30 días (I_i, en decimal) usado para clasificar la acción en las 5 categorías SBP de renta variable (None en FX).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "I_i -> Cat 1 (<1.25%), Cat 2 (<2.00%), Cat 3 (<2.75%), Cat 4 (<3.50%), Cat 5 (>=3.50%)",
            },
            {
                "PESTANA_EVIDENCIA": "05_Renta_Variable_y_FX",
                "COLUMNA": "DIAS_INACTIVOS_30D",
                "DESCRIPCION": "Número de días sin cotización en los últimos 30 días; si supera 6 días, aplica penalización de liquidez subiendo 1 categoría hasta tope 5 (None en FX).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "D_inact_i; si D_inact_i > 6 -> cat_final = min(cat_base + 1, 5)",
            },
            {
                "PESTANA_EVIDENCIA": "05_Renta_Variable_y_FX",
                "COLUMNA": "ESTADO_REGLA_SBP",
                "DESCRIPCION": "Resultado de la evaluación de elegibilidad normativa SBP (INCLUIDO o EXCLUIDO con causal explícita).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "Excluido si (ES_PRIVATE_EQUITY = True o ES_TRADING_BOOK = False) en RV, o si divisa ∈ {USD, PAB} en FX",
            },
            {
                "PESTANA_EVIDENCIA": "05_Renta_Variable_y_FX",
                "COLUMNA": "PONDERADOR",
                "DESCRIPCION": "Ponderador regulatorio aplicado al instrumento: 0.00 si excluido; tabla SBP {0.22, 0.36, 0.52, 0.69, 0.80} en RV elegible; 0.30 en divisas extranjeras FX.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "p_i = 0 (excluido); Tabla_RV(cat_final) ∈ {0.22..0.80}; 0.30 (FX no USD/PAB)",
            },
            {
                "PESTANA_EVIDENCIA": "05_Renta_Variable_y_FX",
                "COLUMNA": "CAPITAL_INDIVIDUAL_USD",
                "DESCRIPCION": "Requerimiento de capital individual antes de la agregación modular (en RV se agrega con ρ = +0.40: K_RV = √(Σ K_i² + 2·Σ_{i<j} 0.40·K_i·K_j); en FX con ρ = 0: K_FX = √(Σ K_d²)).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "RV: K_i = E_i × p_i (0 si excluido); FX: K_d = |Pos_d| × 0.30 (0 si USD/PAB)",
            },
            # 06_Consolidado_SBP (7 cols)
            {
                "PESTANA_EVIDENCIA": "06_Consolidado_SBP",
                "COLUMNA": "RUBRO_SBP",
                "DESCRIPCION": "Código del plan de cuentas SB100 de la SBP para cada factor de riesgo (100100, 100210, 110000, 120000) más la fila consolidada TOTAL.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "Catálogo SB100 SBP + fila resumen TOTAL",
            },
            {
                "PESTANA_EVIDENCIA": "06_Consolidado_SBP",
                "COLUMNA": "CONCEPTO",
                "DESCRIPCION": "Descripción normativa del factor de riesgo de mercado reportado en cada fila.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "Etiqueta descriptiva del rubro SBP",
            },
            {
                "PESTANA_EVIDENCIA": "06_Consolidado_SBP",
                "COLUMNA": "CAPITAL_USD",
                "DESCRIPCION": "Requerimiento de capital final en USD de cada módulo ganador; la fila TOTAL agrega linealmente los cuatro módulos sin diversificación entre factores.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "K_total = K_RF_final + K_CS_final + K_RV + K_FX",
            },
            {
                "PESTANA_EVIDENCIA": "06_Consolidado_SBP",
                "COLUMNA": "COEF_CAPITAL",
                "DESCRIPCION": "Coeficiente mínimo regulatorio de adecuación de capital aplicado para transformar capital en RWA (Art. 15 SBP, estándar 0.08 = 8%).",
                "FORMULA_MATEMATICA_CONCEPTUAL": "c = 0.08",
            },
            {
                "PESTANA_EVIDENCIA": "06_Consolidado_SBP",
                "COLUMNA": "RWA_USD",
                "DESCRIPCION": "Activos Ponderados por Riesgo de Mercado (Risk-Weighted Assets) en USD equivalentes al requerimiento de capital.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "RWA = CAPITAL_USD / COEF_CAPITAL (equivale a CAPITAL_USD × 12.5 si c = 0.08)",
            },
            {
                "PESTANA_EVIDENCIA": "06_Consolidado_SBP",
                "COLUMNA": "ESCENARIO_GANADOR",
                "DESCRIPCION": "Escenarios de estrés de correlación ganadores para tasa libre de riesgo y credit spread (RF: ... | CS: ...), o N/A para módulos sin escenarios de correlación.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "argmax_m K_RF(m) | argmax_m K_CS(m)",
            },
            {
                "PESTANA_EVIDENCIA": "06_Consolidado_SBP",
                "COLUMNA": "FECHA_CORTE",
                "DESCRIPCION": "Fecha de cierre/corte del cálculo regulatorio en formato estándar YYYYMMDD.",
                "FORMULA_MATEMATICA_CONCEPTUAL": "Formato YYYYMMDD de analysis_date",
            },
        ]
    )

    return pd.DataFrame(rows)


def build_audit_traces(
    bonds: List[BondPosition],
    df_bonds: Optional[pd.DataFrame],
    df_flows: Optional[pd.DataFrame],
    yield_curve: Optional[YieldCurve],
    equities: List[EquityPosition],
    fx_positions: List[FXPosition],
    calc_result: CapitalRequirementResult,
    coef_capital: float,
    analysis_date: date,
) -> Dict[str, pd.DataFrame]:
    """Genera el diccionario ordenado de DataFrames interinos para auditoría paso a paso."""
    return {
        "00_Definiciones": _build_definitions_trace(),
        "01_Flujos_y_Pricing": _build_flows_pricing_trace(bonds, df_bonds, df_flows, yield_curve),
        "02_Sensibilidades_ISIN": _build_sensitivities_trace(bonds, df_bonds),
        "03_Libre_Riesgo": _build_risk_free_trace(bonds, calc_result.risk_free_capital),
        "04_Riesgo_Credit_Spread": _build_credit_spread_trace(bonds),
        "05_Renta_Variable_y_FX": _build_equity_and_fx_trace(equities, fx_positions),
        "06_Consolidado_SBP": _build_summary_trace(calc_result, coef_capital, analysis_date),
    }


def export_traces_to_disk(
    traces: Dict[str, pd.DataFrame],
    traces_root_dir: Path,
    analysis_date: date,
) -> Tuple[Path, List[Path], bytes]:
    """
    Guarda físicamente en `traces/`:
    - Un libro Excel multi-pestaña (`traza_sbp_<fecha>_<timestamp>.xlsx`)
    - Los archivos CSV individuales por paso dentro de `traces/corte_<fecha>_<timestamp>/`
    Retorna: (ruta_excel, lista_rutas_csv, bytes_excel).
    """
    traces_root_dir.mkdir(parents=True, exist_ok=True)
    run_stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    corte_str = analysis_date.strftime("%Y%m%d")

    run_csv_dir = traces_root_dir / f"corte_{corte_str}_{run_stamp}"
    run_csv_dir.mkdir(parents=True, exist_ok=True)

    csv_paths: List[Path] = []
    excel_buffer = io.BytesIO()

    with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
        for sheet_name, df in traces.items():
            csv_path = run_csv_dir / f"{sheet_name}.csv"
            df.to_csv(csv_path, index=False, encoding="utf-8-sig")
            csv_paths.append(csv_path)
            df.to_excel(writer, sheet_name=sheet_name[:31], index=False)

    excel_bytes = excel_buffer.getvalue()
    excel_path = traces_root_dir / f"traza_sbp_{corte_str}_{run_stamp}.xlsx"
    excel_path.write_bytes(excel_bytes)

    return excel_path, csv_paths, excel_bytes
