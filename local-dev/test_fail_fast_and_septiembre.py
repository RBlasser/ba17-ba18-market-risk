"""
Suite de Pruebas Fail-Fast (Cero Fallbacks / Inyecciones Silenciosas) y Regresión Septiembre 2026.
"""

import io
import json
from datetime import date
from pathlib import Path
import sys

CURRENT_DIR = Path(__file__).resolve().parent
LOCAL_UI = CURRENT_DIR.parent / "local-ui"
for p in [str(CURRENT_DIR), str(LOCAL_UI)]:
    if p not in sys.path:
        sys.path.insert(0, p)

from market_risk import (
    BondCashFlowPricer,
    BondPosition,
    CreditSpreadRiskEngine,
    EquityPosition,
    EquityRiskEngine,
    MarketRiskCalculator,
    RiskFreeInterestRateEngine,
    VertexSensitivity,
    YieldCurve,
    build_audit_traces,
)
from market_risk.constants import STANDARD_VERTICES
from modules.loaders import (
    compute_portfolio_sensitivities,
    load_bonds_csv,
    load_equities_csv,
    load_flows_csv,
    load_fx_csv,
    load_yields_csv,
    validate_cross_file_fecha_cierre,
)


def assert_raises(exc_type, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except exc_type as exc:
        return exc
    raise AssertionError(f"Se esperaba {exc_type.__name__} al ejecutar {fn.__name__}, pero no falló.")


def test_septiembre_2026_regression():
    fixture_path = CURRENT_DIR / "fixtures" / "historical_benchmarks.json"
    sep_data = json.loads(fixture_path.read_text(encoding="utf-8"))["septiembre_2026"]

    bonds = []
    for item in sep_data["bonds"]:
        sens = {
            float(v): VertexSensitivity(vertex_year=float(v), dv01_risk_free=val, dv01_credit_spread=val)
            for v, val in item["sensitivities"].items()
        }
        bonds.append(
            BondPosition(
                isin=item["isin"],
                description=f"BONO {item['isin']}",
                issuer_name=item["issuer"],
                risk_category=item["category"],
                sensitivities=sens,
            )
        )

    assert len(bonds) == 4, f"Esperados 4 bonos en sep-2026, encontrados {len(bonds)}"
    res = MarketRiskCalculator().calculate(bonds=bonds, coef_capital=0.08)
    assert res.risk_free_capital == 38547.19, res
    assert res.credit_spread_capital == 49920.79, res
    assert res.total_capital_requirement == 88467.98, res
    assert res.risk_weighted_assets == 1105849.75, res
    print(
        f"[OK] Regresion Septiembre 2026: RF=${res.risk_free_capital:,.2f} (100% match Excel) | "
        f"CS=${res.credit_spread_capital:,.2f} (Excel HT reporta $48,750.81) | RWA=${res.risk_weighted_assets:,.2f}"
    )


def test_zero_fallbacks_and_silent_injections():
    # 1. Curva con vértice faltante -> debe fallar explícitamente (cero 0.03943 silencioso)
    incomplete_curve = YieldCurve(analysis_date=date(2026, 10, 31), vertex_rates={0.25: 0.04})
    err = assert_raises(
        ValueError,
        BondCashFlowPricer.compute_bond_sensitivities_from_schedule,
        cash_flows=[(5.0, 1000.0)],
        yield_curve=incomplete_curve,
        z_spread=0.01,
    )
    assert "5.0Y" in str(err)

    # 2. Categoría SBP inválida -> debe fallar explícitamente (cero 0.12 silencioso)
    bad_bond = BondPosition(
        isin="TEST_BAD_CAT",
        description="Test",
        issuer_name="Test",
        risk_category=99,
        sensitivities={5.0: VertexSensitivity(vertex_year=5.0, dv01_risk_free=100.0, dv01_credit_spread=100.0)},
    )
    assert_raises(ValueError, CreditSpreadRiskEngine().calculate_capital_for_scenario, [bad_bond], 1.25)

    # 3. Coeficiente de capital <= 0 -> debe fallar explícitamente
    assert_raises(ValueError, MarketRiskCalculator().calculate, [bad_bond], None, None, 0.0)

    # 4. Loaders Fail-Fast: falta DIVISA o VALOR_NOMINAL en 01
    assert_raises(
        ValueError,
        load_bonds_csv,
        io.BytesIO(b"FECHA_CIERRE,ISIN,DESCRIPCION_TITULO,NOMBRE_EMISOR,CATEGORIA_RIESGO_SBP,VALOR_MERCADO,TASA_CUPON,Z_SPREAD\n20261031,ISIN1,Bono,Emisor,9,1000,0.05,0.01\n"),
    )

    # 5. Loaders Fail-Fast: divisa distinta de USD en 01
    assert_raises(
        ValueError,
        load_bonds_csv,
        io.BytesIO(b"FECHA_CIERRE,ISIN,DESCRIPCION_TITULO,NOMBRE_EMISOR,CATEGORIA_RIESGO_SBP,DIVISA,VALOR_NOMINAL,VALOR_MERCADO,TASA_CUPON,Z_SPREAD\n20261031,ISIN1,Bono,Emisor,9,EUR,1000,1000,0.05,0.01\n"),
    )

    # 6. Loaders Fail-Fast: comas de miles o texto en 02, 03 y 05
    assert_raises(
        ValueError,
        load_yields_csv,
        io.BytesIO(b"FECHA_CIERRE,VERTICE_ANO,TASA_CUPON_CERO\n20261031,5.0,abc\n"),
    )
    assert_raises(
        ValueError,
        load_flows_csv,
        io.BytesIO(b"FECHA_CIERRE,ISIN,FECHA_FLUJO,PLAZO_ANOS_T,MONTO_FLUJO\n20261031,ISIN1,20270328,0.5,\"1,200.50\"\n"),
    )
    assert_raises(
        ValueError,
        load_fx_csv,
        io.BytesIO(b"FECHA_CIERRE,DIVISA,EXPOSICION_NETA_USD\n20261031,USD,\"539,431.50\"\n"),
    )

    # 7. 04 vacío con encabezados válidos -> [] sin error; sin FECHA_CIERRE -> ValueError
    _, eq_empty = load_equities_csv(
        io.BytesIO(b"FECHA_CIERRE,TICKER_ID,DESCRIPCION_ACCION,VALOR_MERCADO,ES_TRADING_BOOK,ES_PRIVATE_EQUITY,VOLATILIDAD_30D,DIAS_INACTIVOS_30D\n")
    )
    assert eq_empty == []
    assert_raises(
        ValueError,
        load_equities_csv,
        io.BytesIO(b"TICKER_ID,DESCRIPCION_ACCION,VALOR_MERCADO,ES_TRADING_BOOK,ES_PRIVATE_EQUITY\n"),
    )
    print("[OK] Bateria Fail-Fast (cero fallbacks ni inyecciones silenciosas): 7/7 casos aprobados.")


def test_corte_20261031_insumos_and_bijection():
    ins = LOCAL_UI / "insumos"
    with open(ins / "01_cartera_trading_posiciones.csv", "rb") as f:
        df_b, bonds = load_bonds_csv(f)
    with open(ins / "02_curva_rendimiento_yields.csv", "rb") as f:
        df_y, yc = load_yields_csv(f)
    with open(ins / "03_flujos_amortizacion_bonos.csv", "rb") as f:
        df_fl = load_flows_csv(f)
    with open(ins / "04_posiciones_renta_variable.csv", "rb") as f:
        df_eq, eq = load_equities_csv(f)
    with open(ins / "05_posiciones_tipo_cambio_fx.csv", "rb") as f:
        df_fx, fx = load_fx_csv(f)

    fecha_corte = validate_cross_file_fecha_cierre({
        "01_cartera_trading_posiciones.csv": df_b,
        "02_curva_rendimiento_yields.csv": df_y,
        "03_flujos_amortizacion_bonos.csv": df_fl,
        "04_posiciones_renta_variable.csv": df_eq,
        "05_posiciones_tipo_cambio_fx.csv": df_fx,
    })
    assert fecha_corte == date(2026, 9, 30)
    bonds = compute_portfolio_sensitivities(bonds, df_b, df_fl, yc)
    res = MarketRiskCalculator().calculate(bonds=bonds, equities=eq, fx_exposures=fx, coef_capital=0.08)
    assert res.risk_free_capital == 38549.89
    assert res.credit_spread_capital == 49925.33
    assert res.total_capital_requirement == 88475.22
    assert res.risk_weighted_assets == 1105940.23

    traces = build_audit_traces(bonds, df_b, df_fl, yc, eq, fx, res, 0.08, fecha_corte)
    df_def = traces["00_Definiciones"]
    def_pairs = set(zip(df_def["PESTANA_EVIDENCIA"], df_def["COLUMNA"]))
    actual_pairs = {(s, c) for s, df in traces.items() if s != "00_Definiciones" for c in df.columns}
    assert def_pairs == actual_pairs and len(df_def) == len(actual_pairs) == 67
    print(f"[OK] Corte 20260930 + Biyeccion 00_Definiciones (67/67): Capital={res.total_capital_requirement:,.2f} | RWA={res.risk_weighted_assets:,.2f}")


if __name__ == "__main__":
    test_septiembre_2026_regression()
    test_zero_fallbacks_and_silent_injections()
    test_corte_20261031_insumos_and_bijection()
    print("\n[EXITO] TODAS LAS PRUEBAS FAIL-FAST Y DE REGRESION APROBARON.")
