"""
Calculador Maestro de Requerimiento de Capital por Riesgo de Mercado.
"""

from typing import List, Optional
from .constants import MIN_CAPITAL_COEFFICIENT
from .engines import CreditSpreadRiskEngine, EquityRiskEngine, FXRiskEngine, RiskFreeInterestRateEngine
from .models import BondPosition, CapitalRequirementResult, EquityPosition, FXPosition


class MarketRiskCalculator:
    """
    Orquestador principal que consolida el cálculo de riesgo de mercado
    conforme al Acuerdo No. 003-2018 de la SBP.
    """

    def __init__(self):
        self.risk_free_engine = RiskFreeInterestRateEngine()
        self.credit_spread_engine = CreditSpreadRiskEngine()
        self.equity_engine = EquityRiskEngine()
        self.fx_engine = FXRiskEngine()

    def calculate(
        self,
        bonds: List[BondPosition],
        equities: Optional[List[EquityPosition]] = None,
        fx_exposures: Optional[List[FXPosition]] = None,
        coef_capital: float = MIN_CAPITAL_COEFFICIENT
    ) -> CapitalRequirementResult:
        """
        Ejecuta el cómputo consolidado de requerimiento de capital y Activos Ponderados por Riesgo (RWA).
        """
        if coef_capital <= 0:
            raise ValueError(
                f"FILOSOFÍA FAIL-FAST: El coeficiente de capital debe ser > 0, recibido {coef_capital}."
            )

        equities = equities or []
        fx_exposures = fx_exposures or []

        # 1. Riesgo General de Tasa Libre de Riesgo
        k_rf, rf_scen = self.risk_free_engine.compute(bonds)

        # 2. Riesgo de Diferencial de Rendimiento (Credit Spread)
        k_cs, cs_scen = self.credit_spread_engine.compute(bonds)

        # 3. Riesgo de Renta Variable
        k_eq, eq_scen = self.equity_engine.compute(equities)

        # 4. Riesgo de Tipo de Cambio
        k_fx, fx_scen = self.fx_engine.compute(fx_exposures)

        # 5. Consolidador Total de Capital y RWA (precisión completa igual que Excel SBP)
        k_total = k_rf + k_cs + k_eq + k_fx
        rwa_total = k_total / coef_capital

        # Determinar el escenario dominante de las pruebas de estrés de correlación
        winning_scenario = f"RF: {rf_scen} | CS: {cs_scen}"

        return CapitalRequirementResult(
            risk_free_capital=round(k_rf, 2),
            credit_spread_capital=round(k_cs, 2),
            equity_capital=round(k_eq, 2),
            fx_capital=round(k_fx, 2),
            total_capital_requirement=round(k_total, 2),
            risk_weighted_assets=round(rwa_total, 2),
            winning_scenario=winning_scenario
        )
