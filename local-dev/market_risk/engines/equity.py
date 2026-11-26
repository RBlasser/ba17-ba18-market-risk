"""
Motor de Cálculo para el Riesgo de Mercado de Renta Variable (Acciones).
"""

import math
from typing import List, Tuple
from ..constants import EQUITY_CATEGORY_WEIGHTS
from ..models import EquityPosition


class EquityRiskEngine:
    """
    Calcula el Requerimiento de Capital por Renta Variable
    considerando exclusión de fondos privados, volatilidad a 30 días y penalización por iliquidez.
    """

    @staticmethod
    def get_risk_weight(volatility_30d: float, inactive_days: int) -> float:
        """Determina la ponderación regulatoria según el indicador I y días sin cotización."""
        # 1. Asignar categoría inicial por volatilidad I
        if volatility_30d < 0.0125:
            cat = 1
        elif volatility_30d < 0.0200:
            cat = 2
        elif volatility_30d < 0.0275:
            cat = 3
        elif volatility_30d < 0.0350:
            cat = 4
        else:
            cat = 5

        # 2. Penalización por iliquidez: si días inactivos > 6, subir 1 categoría (tope 5)
        if inactive_days > 6:
            cat = min(cat + 1, 5)

        if cat not in EQUITY_CATEGORY_WEIGHTS:
            raise ValueError(
                f"FILOSOFÍA FAIL-FAST: Categoría de renta variable '{cat}' no existe en EQUITY_CATEGORY_WEIGHTS."
            )
        return EQUITY_CATEGORY_WEIGHTS[cat]

    def compute(self, positions: List[EquityPosition]) -> Tuple[float, str]:
        """
        Calcula el capital total por Renta Variable.
        Filtra y excluye posiciones de Private Equity / Fondos no negociables.
        """
        eligible_positions = []
        for pos in positions:
            # Exclusión explícita por norma (Private Equity o fuera del Trading Book)
            if pos.is_private_equity or not pos.is_trading_book:
                continue
            eligible_positions.append(pos)

        if not eligible_positions:
            return 0.00, "EXCLUIDO_NORMATIVA_SBP (Private Equity / Sin Trading Activo)"

        # Capital individual por posición Ki = E_i * p_i
        position_capitals = []
        for pos in eligible_positions:
            weight = self.get_risk_weight(pos.volatility_30d, pos.inactive_days_30d)
            k_i = pos.market_value * weight
            position_capitals.append(k_i)

        # Agregación con correlación rho = +0.40 para mismo signo
        n = len(position_capitals)
        sum_squares = sum(k ** 2 for k in position_capitals)
        cross_terms = 0.0

        for i in range(n):
            for j in range(i + 1, n):
                # Para posiciones largas del mismo signo, rho = +0.40
                cross_terms += 0.40 * position_capitals[i] * position_capitals[j]

        total_capital = math.sqrt(max(sum_squares + (2.0 * cross_terms), 0.0))
        return total_capital, "COMPUTADO_STANDARD"
