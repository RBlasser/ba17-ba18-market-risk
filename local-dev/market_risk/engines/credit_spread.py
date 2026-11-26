"""
Motor de Cálculo para el Riesgo de Diferencial de Rendimiento (Credit Spread Risk).
Conforme a la plantilla oficial SBP (Acuerdo No. 003-2018).
"""

import math
from typing import Dict, List, Tuple
from ..constants import CORRELATION_SCENARIO_FACTORS, CREDIT_SPREAD_CATEGORY_WEIGHTS
from ..models import BondPosition


class CreditSpreadRiskEngine:
    """
    Calcula el Requerimiento de Capital por Diferencial de Rendimiento
    conforme a la plantilla oficial SBP (Acuerdo No. 003-2018).
    """

    def calculate_capital_for_scenario(
        self, positions: List[BondPosition], scenario_multiplier: float
    ) -> float:
        """Calcula el capital total por credit spread bajo un escenario específico de correlación."""
        category_capital_dict: Dict[int, float] = {}
        cat_items: Dict[int, List[Tuple[str, float, float]]] = {}

        for pos in positions:
            cat = pos.risk_category
            if cat not in CREDIT_SPREAD_CATEGORY_WEIGHTS:
                raise ValueError(
                    f"FILOSOFÍA FAIL-FAST: Categoría de riesgo SBP '{cat}' (ISIN {pos.isin}) "
                    "no existe en CREDIT_SPREAD_CATEGORY_WEIGHTS (1 a 16)."
                )
            weight = CREDIT_SPREAD_CATEGORY_WEIGHTS[cat]

            if cat not in cat_items:
                cat_items[cat] = []

            for v_year, sens in pos.sensitivities.items():
                sdr = sens.dv01_credit_spread
                if sdr != 0.0:
                    kdr = abs(sdr) * weight
                    cat_items[cat].append((pos.isin, v_year, kdr))

        for cat, items in cat_items.items():
            if not items:
                category_capital_dict[cat] = 0.0
                continue

            # Categoría 16: Otros sectores -> Suma simple de valores absolutos
            if cat == 16:
                category_capital_dict[cat] = sum(item[2] for item in items)
                continue

            # Categorías 1 a 15: Modelo Matricial Cuadrático SBP
            sum_squares = sum(item[2] ** 2 for item in items)
            cross_terms = 0.0
            n_items = len(items)

            for i in range(n_items):
                b1, v1, k1 = items[i]
                if k1 == 0.0:
                    continue
                for j in range(i + 1, n_items):
                    b2, v2, k2 = items[j]
                    if k2 == 0.0:
                        continue
                    
                    # Matriz de correlación regulatoria SBP (Acuerdo No. 003-2018):
                    # - Mismo bono, diferente vértice: 0.65
                    # - Diferente bono, mismo vértice: 0.35
                    # - Diferente bono, diferente vértice: 0.2275 (0.65 * 0.35)
                    if b1 == b2 and v1 != v2:
                        base_rho = 0.65
                    elif b1 != b2 and v1 == v2:
                        base_rho = 0.35
                    elif b1 != b2 and v1 != v2:
                        base_rho = 0.2275
                    else:
                        base_rho = 0.0

                    rho = min(1.0, base_rho * scenario_multiplier)
                    cross_terms += rho * k1 * k2

            cat_variance = sum_squares + (2.0 * cross_terms)
            category_capital_dict[cat] = math.sqrt(max(cat_variance, 0.0))

        total_variance = sum(k_cat ** 2 for k_cat in category_capital_dict.values())
        return math.sqrt(max(total_variance, 0.0))

    def compute(self, positions: List[BondPosition]) -> Tuple[float, str]:
        """
        Calcula el requerimiento final de capital por Diferencial de Rendimiento
        retornando el monto final y el escenario ganador.
        """
        scenario_results: Dict[str, float] = {}
        for mult in CORRELATION_SCENARIO_FACTORS:
            scen_name = f"ESCENARIO_{mult:.2f}X"
            scen_capital = self.calculate_capital_for_scenario(positions, mult)
            scenario_results[scen_name] = scen_capital

        winning_scenario = max(scenario_results, key=scenario_results.get)
        max_capital = scenario_results[winning_scenario]

        return max_capital, winning_scenario
