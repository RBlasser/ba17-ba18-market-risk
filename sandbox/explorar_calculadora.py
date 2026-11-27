"""
Sandbox interactivo por bloques para explorar las funcionalidades de la calculadora SBP.
Usa los insumos reales de local-ui/insumos/ (cero mock data y cero fallbacks).
"""

# %% Bloque 1: Configuracion de rutas e imports
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "local-dev"))
sys.path.insert(0, str(ROOT / "local-ui"))

from market_risk import (
    CreditSpreadRiskEngine,
    EquityRiskEngine,
    FXRiskEngine,
    MarketRiskCalculator,
    RiskFreeInterestRateEngine,
    build_audit_traces,
)
from modules.exporters import generate_ba17_excel, generate_ba18_excel
from modules.loaders import (
    compute_portfolio_sensitivities,
    load_bonds_csv,
    load_equities_csv,
    load_flows_csv,
    load_fx_csv,
    load_yields_csv,
)

# %% Bloque 2: Carga de insumos reales y calculo de sensibilidades DV01
insumos_dir = ROOT / "local-ui" / "insumos"

with open(insumos_dir / "02_curva_rendimiento_yields.csv", "rb") as f:
    df_yields, yield_curve = load_yields_csv(f)

with open(insumos_dir / "03_flujos_amortizacion_bonos.csv", "rb") as f:
    df_flows = load_flows_csv(f)

with open(insumos_dir / "01_cartera_trading_posiciones.csv", "rb") as f:
    df_bonds, bonds = load_bonds_csv(f)

with open(insumos_dir / "04_posiciones_renta_variable.csv", "rb") as f:
    df_equities, equities = load_equities_csv(f)

with open(insumos_dir / "05_posiciones_tipo_cambio_fx.csv", "rb") as f:
    df_fx, fx_exposures = load_fx_csv(f)

bonds = compute_portfolio_sensitivities(bonds, df_bonds, df_flows, yield_curve)
print(f"Corte: {yield_curve.analysis_date} | Bonos: {len(bonds)} | Flujos: {len(df_flows)}")

# %% Bloque 3: Motores individuales por factor de riesgo
rf_cap, rf_scen = RiskFreeInterestRateEngine().compute(bonds)
cs_cap, cs_scen = CreditSpreadRiskEngine().compute(bonds)
eq_cap, eq_scen = EquityRiskEngine().compute(equities)
fx_cap, fx_scen = FXRiskEngine().compute(fx_exposures)

print(f"RF: ${rf_cap:,.2f} ({rf_scen}) | CS: ${cs_cap:,.2f} ({cs_scen}) | EQ: ${eq_cap:,.2f} | FX: ${fx_cap:,.2f}")

# %% Bloque 4: Calculo consolidado de Capital y RWA
coef_capital = 0.08
resultado = MarketRiskCalculator().calculate(
    bonds=bonds,
    equities=equities,
    fx_exposures=fx_exposures,
    coef_capital=coef_capital,
)
print(f"Total Capital: ${resultado.total_capital_requirement:,.2f} | RWA: ${resultado.risk_weighted_assets:,.2f}")

# %% Bloque 5: Trazabilidad (7 pestanas) y reportes oficiales BA17 / BA18
trazas = build_audit_traces(
    bonds=bonds,
    df_bonds=df_bonds,
    df_flows=df_flows,
    yield_curve=yield_curve,
    equities=equities,
    fx_positions=fx_exposures,
    calc_result=resultado,
    coef_capital=coef_capital,
    analysis_date=yield_curve.analysis_date,
)

ba17_bytes = generate_ba17_excel(
    calc_result=resultado,
    coef_capital=coef_capital,
    analysis_date=yield_curve.analysis_date,
    cod_banco="231",
    tipos_empresa=["01", "02", "03"],
    fx_rubro="130400",
)

ba18_bytes = generate_ba18_excel(
    bonds=bonds,
    analysis_date=yield_curve.analysis_date,
    cod_banco="231",
    tipo_empresa="01",
    df_bonds=df_bonds,
)

print(f"Trazas: {list(trazas.keys())} | BA17: {len(ba17_bytes)} bytes | BA18: {len(ba18_bytes)} bytes")
