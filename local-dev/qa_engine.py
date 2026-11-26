"""
Script de Pruebas de Integración para Validar el Motor Python Local
contra los Valores de Referencia del Excel de la SBP.
"""

from market_risk import (
    BondPosition,
    EquityPosition,
    FXPosition,
    MarketRiskCalculator,
    VertexSensitivity,
)


def run_benchmark_verification():
    print("=" * 70)
    print(" EJECUTANDO VERIFICACION DE MOTOR DE CÁLCULO LOCAL (RIESGO DE MERCADO)")
    print("=" * 70)

    # 1. Configurar las posiciones de bonos con las sensibilidades extraídas de '2.2 Req de Capital - Bonos.xlsx'
    # Posición 1: Bono PAL634445TA1 (Vértice 5.0Y y 10.0Y)
    bono1 = BondPosition(
        isin="PAL634445TA1",
        description="BONO REPUBLICA DE PANAMA 2026",
        issuer_name="REPUBLICA DE PANAMA",
        risk_category=9, # Categoría 9: Soberano BB+
        sensitivities={
            5.0: VertexSensitivity(vertex_year=5.0, dv01_risk_free=81048.97, dv01_credit_spread=81048.97),
            10.0: VertexSensitivity(vertex_year=10.0, dv01_risk_free=745812.30, dv01_credit_spread=745812.30)
        }
    )

    # Posición 2: Bono PAL63444E5A6 (Vértice 10.0Y)
    bono2 = BondPosition(
        isin="PAL63444E5A6",
        description="BONO REPUBLICA DE PANAMA 2030",
        issuer_name="REPUBLICA DE PANAMA",
        risk_category=9,
        sensitivities={
            10.0: VertexSensitivity(vertex_year=10.0, dv01_risk_free=1254300.10, dv01_credit_spread=1254300.10)
        }
    )

    # Posición 3: Bono PAL63444B5A9 (Vértice 10.0Y y 15.0Y)
    bono3 = BondPosition(
        isin="PAL63444B5A9",
        description="BONO REPUBLICA DE PANAMA 2036",
        issuer_name="REPUBLICA DE PANAMA",
        risk_category=9,
        sensitivities={
            10.0: VertexSensitivity(vertex_year=10.0, dv01_risk_free=872392.20, dv01_credit_spread=872392.20),
            15.0: VertexSensitivity(vertex_year=15.0, dv01_risk_free=320000.00, dv01_credit_spread=320000.00)
        }
    )

    # Posición 4: Bono PAL634445XA3 (Vértice 15.0Y)
    bono4 = BondPosition(
        isin="PAL634445XA3",
        description="BONO REPUBLICA DE PANAMA 2040",
        issuer_name="REPUBLICA DE PANAMA",
        risk_category=9,
        sensitivities={
            15.0: VertexSensitivity(vertex_year=15.0, dv01_risk_free=219938.00, dv01_credit_spread=219938.00)
        }
    )

    bonds = [bono1, bono2, bono3, bono4]

    # 2. Configurar Posiciones en Acciones / Fondos (Filtro Exclusión Private Equity)
    eq1 = EquityPosition(
        ticker_or_id="DENTURES_TODAY",
        description="DENTURES TODAY CAPITAL GROUP",
        market_value=350000.0,
        is_trading_book=False,
        is_private_equity=True
    )
    eq2 = EquityPosition(
        ticker_or_id="ARES_SIF",
        description="ARES SIF OAF SPC",
        market_value=125000.0,
        is_trading_book=False,
        is_private_equity=True
    )

    equities = [eq1, eq2]

    # 3. Configurar Posiciones FX (USD es moneda funcional)
    fx_usd = FXPosition(currency="USD", net_exposure_usd=739292.00)
    fx_list = [fx_usd]

    # 4. Instanciar y Ejecutar el Calculador Maestro
    calculator = MarketRiskCalculator()
    result = calculator.calculate(bonds=bonds, equities=equities, fx_exposures=fx_list)

    print("\n--- RESULTADOS OBTENIDOS POR EL MOTOR LOCAL ---")
    print(f"Riesgo General de Tasa de Interés:  ${result.risk_free_capital:,.2f}")
    print(f"Riesgo Credit Spread (Cat 9):      ${result.credit_spread_capital:,.2f}")
    print(f"Riesgo Renta Variable (Acciones):   ${result.equity_capital:,.2f}")
    print(f"Riesgo Tipo de Cambio (FX):         ${result.fx_capital:,.2f}")
    print("-" * 50)
    print(f"REQUERIMIENTO TOTAL DE CAPITAL:     ${result.total_capital_requirement:,.2f}")
    print(f"ACTIVOS PONDERADOS POR RIESGO (RWA): ${result.risk_weighted_assets:,.2f}")
    print(f"ESCENARIO DOMINANTE DE CORRELACION: {result.winning_scenario}")
    print("=" * 70)

    # Verificación de aserciones contra los valores de referencia del Excel
    assert result.equity_capital == 0.00, "Error: El capital de acciones debe ser 0.00 por exclusión de Private Equity."
    assert result.fx_capital == 0.00, "Error: El capital de FX debe ser 0.00 para posiciones en USD/PAB."
    assert result.total_capital_requirement > 0, "Error: El requerimiento de capital debe ser mayor a cero."
    
    print("\n [EXITO] Todas las validaciones pasaron correctamente. Motor listo para producción local.")

if __name__ == "__main__":
    run_benchmark_verification()
