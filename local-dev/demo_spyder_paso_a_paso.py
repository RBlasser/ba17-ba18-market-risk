# %%
"""
Script secuencial para Spyder IDE (sin `if __name__ == "__main__":`).
Permite ejecutar paso a paso (celda por celda con `# %%` o completo)
la carga de los 5 insumos y cada etapa del motor de Riesgo de Mercado (SBP Acuerdo 003-2018).
"""

from datetime import date
from pathlib import Path
import sys
import pandas as pd

# %% 1. Configuración de rutas e importación de módulos
# Si ejecutas línea por línea en Spyder y __file__ no está definido, usa Path.cwd()
try:
    ROOT_DIR = Path(__file__).resolve().parent.parent
except NameError:
    ROOT_DIR = Path.cwd()
    if ROOT_DIR.name == "local-dev":
        ROOT_DIR = ROOT_DIR.parent

LOCAL_DEV = ROOT_DIR / "local-dev"
LOCAL_UI = ROOT_DIR / "local-ui"
INSUMOS_DIR = LOCAL_UI / "insumos"

for p in [str(LOCAL_DEV), str(LOCAL_UI)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from modules.loaders import (
    compute_portfolio_sensitivities,
    load_bonds_csv,
    load_equities_csv,
    load_flows_csv,
    load_fx_csv,
    load_yields_csv,
)
from market_risk import (
    BondCashFlowPricer,
    CreditSpreadRiskEngine,
    EquityRiskEngine,
    FXRiskEngine,
    MarketRiskCalculator,
    RiskFreeInterestRateEngine,
)

# Parámetros globales equivalentes al sidebar de la UI
analysis_date = date(2026, 3, 31)
coef_capital = 0.08  # Coeficiente mínimo regulatorio SBP (Art. 15)

print(f"ROOT_DIR: {ROOT_DIR}")
print(f"INSUMOS_DIR: {INSUMOS_DIR}")

# %% 2. Importar Insumo 1: Cartera de Trading (Bonos)
path_bonds = INSUMOS_DIR / "01_cartera_trading_posiciones.csv"
df_bonds, bonds = load_bonds_csv(str(path_bonds))
print(f"\n[1] Bonos cargados: {len(bonds)}")
print(df_bonds[["ISIN", "DESCRIPCION_TITULO", "CATEGORIA_RIESGO_SBP", "VALOR_MERCADO", "Z_SPREAD"]])

# %% 3. Importar Insumo 2: Curva de Rendimiento Cupón Cero
path_yields = INSUMOS_DIR / "02_curva_rendimiento_yields.csv"
df_yields, yield_curve = load_yields_csv(str(path_yields), analysis_date=analysis_date)
print(f"\n[2] Vértices de la curva cargados: {len(yield_curve.vertex_rates)}")
print(df_yields)

# %% 4. Importar Insumo 3: Flujos de Amortización de Bonos
path_flows = INSUMOS_DIR / "03_flujos_amortizacion_bonos.csv"
df_flows = load_flows_csv(str(path_flows))
print(f"\n[3] Filas de flujos cargadas: {len(df_flows)}")
print(df_flows.head(10))

# %% 5. Importar Insumo 4: Posiciones de Renta Variable
path_equities = INSUMOS_DIR / "04_posiciones_renta_variable.csv"
df_equities, equities = load_equities_csv(str(path_equities))
print(f"\n[4] Posiciones de Renta Variable cargadas: {len(equities)}")
print(df_equities)

# %% 6. Importar Insumo 5: Posiciones de Tipo de Cambio (FX)
path_fx = INSUMOS_DIR / "05_posiciones_tipo_cambio_fx.csv"
df_fx, fx_positions = load_fx_csv(str(path_fx))
print(f"\n[5] Posiciones FX cargadas: {len(fx_positions)}")
print(df_fx)

# %% 7. Prueba paso a paso de Pricing y DV01 para un bono individual
bono_ejemplo = bonds[0]
isin_ejemplo = bono_ejemplo.isin.strip()
flujos_ejemplo_df = df_flows[df_flows["ISIN"].astype(str).str.strip() == isin_ejemplo]
cash_flows_ejemplo = list(zip(flujos_ejemplo_df["PLAZO_ANOS_T"], flujos_ejemplo_df["MONTO_FLUJO"]))
z_spread_ejemplo = float(
    df_bonds.loc[df_bonds["ISIN"].astype(str).str.strip() == isin_ejemplo, "Z_SPREAD"].iloc[0]
)

sens_ejemplo = BondCashFlowPricer.compute_bond_sensitivities_from_schedule(
    cash_flows=cash_flows_ejemplo,
    yield_curve=yield_curve,
    z_spread=z_spread_ejemplo,
)

print(f"\n[6] Sensibilidades DV01 por vértice para {isin_ejemplo} (z_spread={z_spread_ejemplo}):")
for v, s in sens_ejemplo.items():
    print(f"  Vértice {v:>5}Y -> RF: {s.dv01_risk_free:,.4f} | CS: {s.dv01_credit_spread:,.4f}")

# %% 8. Calcular sensibilidades DV01 para toda la cartera de bonos
bonds = compute_portfolio_sensitivities(
    bonds=bonds,
    df_bonds=df_bonds,
    df_flows=df_flows,
    yield_curve=yield_curve,
)

df_sensibilidades_rf = pd.DataFrame(
    [
        {
            "ISIN": b.isin,
            **{f"{v}Y": b.sensitivities[v].dv01_risk_free for v in sorted(b.sensitivities)},
        }
        for b in bonds
    ]
)
df_sensibilidades_cs = pd.DataFrame(
    [
        {
            "ISIN": b.isin,
            **{f"{v}Y": b.sensitivities[v].dv01_credit_spread for v in sorted(b.sensitivities)},
        }
        for b in bonds
    ]
)
print("\n[7] Matriz de Sensibilidades DV01 (Risk-Free) de toda la cartera:")
print(df_sensibilidades_rf)

# %% 9. Ejecutar cada motor de riesgo de forma individual
rf_engine = RiskFreeInterestRateEngine()
k_rf, rf_scen = rf_engine.compute(bonds)

cs_engine = CreditSpreadRiskEngine()
k_cs, cs_scen = cs_engine.compute(bonds)

eq_engine = EquityRiskEngine()
k_eq, eq_scen = eq_engine.compute(equities)

fx_engine = FXRiskEngine()
k_fx, fx_scen = fx_engine.compute(fx_positions)

print("\n[8] Resultados por motor individual:")
print(f"  1. Tasa Libre de Riesgo (RF): ${k_rf:,.2f}  | Escenario: {rf_scen}")
print(f"  2. Credit Spread (CS):        ${k_cs:,.2f}  | Escenario: {cs_scen}")
print(f"  3. Renta Variable (EQ):       ${k_eq:,.2f}  | Escenario: {eq_scen}")
print(f"  4. Tipo de Cambio (FX):       ${k_fx:,.2f}  | Escenario: {fx_scen}")

# %% 10. Ejecutar la Calculadora Maestra consolidada (MarketRiskCalculator)
calc = MarketRiskCalculator()
resultado = calc.calculate(
    bonds=bonds,
    equities=equities,
    fx_exposures=fx_positions,
    coef_capital=coef_capital,
)

df_resumen = pd.DataFrame(
    [
        {"Concepto": "Capital Tasa Libre de Riesgo", "Capital_USD": resultado.risk_free_capital, "RWA_USD": round(resultado.risk_free_capital / coef_capital, 2)},
        {"Concepto": "Capital Credit Spread", "Capital_USD": resultado.credit_spread_capital, "RWA_USD": round(resultado.credit_spread_capital / coef_capital, 2)},
        {"Concepto": "Capital Renta Variable", "Capital_USD": resultado.equity_capital, "RWA_USD": round(resultado.equity_capital / coef_capital, 2)},
        {"Concepto": "Capital Tipo de Cambio (FX)", "Capital_USD": resultado.fx_capital, "RWA_USD": round(resultado.fx_capital / coef_capital, 2)},
        {"Concepto": "TOTAL CONSOLIDADO", "Capital_USD": resultado.total_capital_requirement, "RWA_USD": resultado.risk_weighted_assets},
    ]
)

print("\n[9] Resultado Consolidado MarketRiskCalculator:")
print(f"  Escenario Ganador: {resultado.winning_scenario}")
print(df_resumen)
