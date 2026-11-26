"""
Motor de Cálculo para el Riesgo de Tipo de Cambio (FX).
"""

import math
from typing import List, Tuple
from ..models import FXPosition


class FXRiskEngine:
    """
    Calcula el Requerimiento de Capital por Riesgo Cambiario
    ponderando al 30% la posición neta por divisa y consolidando con correlación 0%.
    """

    def compute(self, positions: List[FXPosition]) -> Tuple[float, str]:
        """
        Calcula el capital total por FX.
        Excluye posiciones en USD o Balboas (PAB).
        """
        currency_capitals = []
        for pos in positions:
            if pos.currency.upper() in ["USD", "PAB"]:
                continue
            # Requerimiento por divisa = |Posición Neta| * 30%
            k_d = abs(pos.net_exposure_usd) * 0.30
            currency_capitals.append(k_d)

        if not currency_capitals:
            return 0.00, "SIN_EXPOSICION_DIVISA_EXTRANJERA"

        # Agregación global con correlación rho = 0% -> K = sqrt( sum(K_d^2) )
        total_capital = math.sqrt(sum(k ** 2 for k in currency_capitals))
        return total_capital, "COMPUTADO_STANDARD"
