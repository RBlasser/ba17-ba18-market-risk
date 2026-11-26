"""
Motor de Cálculo para el Riesgo General de Tasa de Interés Libre de Riesgo.
"""

import math
from typing import Dict, List, Tuple, Union
from ..constants import CORRELATION_SCENARIO_FACTORS, RISK_FREE_WEIGHTS, STANDARD_VERTICES
from ..models import BondPosition


class RiskFreeInterestRateEngine:
    """
    Calcula el Requerimiento de Capital por Riesgo General de Tasa Libre de Riesgo
    bajo el método delta-sensibilidad a 11 vértices y 3 escenarios de correlación.
    """

    @staticmethod
    def calculate_vertex_correlation(v1: float, v2: float, scenario_multiplier: float = 1.0) -> float:
        """
        Matriz de correlación entre vértices:
        rho_ij = Max( exp( -0.03 * |T_i - T_j| / Min(T_i, T_j) ), 0.40 ) * scenario_multiplier
        Capado al 100%.
        """
        if v1 == v2:
            return 1.0

        min_v = min(v1, v2)
        abs_diff = abs(v1 - v2)
        base_rho = max(math.exp(-0.03 * (abs_diff / min_v)), 0.40)
        return min(base_rho * scenario_multiplier, 1.0)

    def calculate_capital_for_scenario(
        self,
        positions_or_sensitivities: Union[List[BondPosition], Dict[float, float]],
        scenario_multiplier: float,
    ) -> float:
        """Calcula el capital consolidado por divisa para un escenario específico de correlación.
        Acepta una lista de BondPosition o un diccionario de sensibilidades netas por vértice."""
        if isinstance(positions_or_sensitivities, list):
            vertex_net_sensitivities: Dict[float, float] = {v: 0.0 for v in STANDARD_VERTICES}
            for pos in positions_or_sensitivities:
                for v_year, sens in pos.sensitivities.items():
                    vertex_net_sensitivities[v_year] = (
                        vertex_net_sensitivities.get(v_year, 0.0) + sens.dv01_risk_free
                    )
        else:
            vertex_net_sensitivities = positions_or_sensitivities

        vertices = sorted(STANDARD_VERTICES)
        
        # 1. Calcular Capital por Vértice: KLR_i = SLRN_i * p_i
        klr = {}
        for v in vertices:
            if v not in RISK_FREE_WEIGHTS:
                raise ValueError(
                    f"FILOSOFÍA FAIL-FAST: Vértice '{v}' no existe en la tabla regulatoria RISK_FREE_WEIGHTS."
                )
            net_slr = vertex_net_sensitivities.get(v, 0.0)
            weight = RISK_FREE_WEIGHTS[v]
            klr[v] = net_slr * weight

        # 2. Agregación Cuadrática: Kb = sqrt( sum(KLR_i^2) + 2 * sum_{i<j} rho_ij * KLR_i * KLR_j )
        sum_squares = sum(val ** 2 for val in klr.values())
        cross_terms = 0.0

        for i in range(len(vertices)):
            v_i = vertices[i]
            klr_i = klr[v_i]
            if klr_i == 0.0:
                continue

            for j in range(i + 1, len(vertices)):
                v_j = vertices[j]
                klr_j = klr[v_j]
                if klr_j == 0.0:
                    continue

                rho_ij = self.calculate_vertex_correlation(v_i, v_j, scenario_multiplier)
                cross_terms += rho_ij * klr_i * klr_j

        total_variance = sum_squares + (2.0 * cross_terms)
        return math.sqrt(max(total_variance, 0.0))

    def compute(self, positions: List[BondPosition]) -> Tuple[float, str]:
        """
        Calcula el requerimiento final de capital por Riesgo Libre de Riesgo
        retornando el monto final y el escenario ganador.
        """
        # 1. Netear sensibilidades por vértice entre todas las posiciones
        vertex_net_sensitivities: Dict[float, float] = {v: 0.0 for v in STANDARD_VERTICES}
        for pos in positions:
            for v_year, sens in pos.sensitivities.items():
                vertex_net_sensitivities[v_year] += sens.dv01_risk_free

        # 2. Resolver los 3 Escenarios regulatorios (1.25x, 1.00x, 0.75x)
        scenario_results: Dict[str, float] = {}
        for mult in CORRELATION_SCENARIO_FACTORS:
            scen_name = f"ESCENARIO_{mult:.2f}X"
            scen_capital = self.calculate_capital_for_scenario(vertex_net_sensitivities, mult)
            scenario_results[scen_name] = scen_capital

        # 3. Seleccionar el escenario del máximo monto
        winning_scenario = max(scenario_results, key=scenario_results.get)
        max_capital = scenario_results[winning_scenario]

        return max_capital, winning_scenario
