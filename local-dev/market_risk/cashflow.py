"""
Módulo de mapeo e interpolación de flujos de efectivo a vértices temporales.
"""

from typing import Dict, List, Tuple
from .constants import STANDARD_VERTICES
from .models import CashFlow, VertexSensitivity


class CashFlowMapper:
    """
    Implementa la Regla de Distribución Inversa de la SBP (Acuerdo 003-2018)
    para mapear flujos y sensibilidades a los 11 vértices temporales estándar.
    """

    @staticmethod
    def find_vertex_bounds(time_years: float) -> Tuple[float, float]:
        """Encuentra el vértice inferior (T_i) y superior (T_{i+1}) para un plazo en años."""
        vertices = sorted(STANDARD_VERTICES)
        
        if time_years <= vertices[0]:
            return vertices[0], vertices[0]
        if time_years >= vertices[-1]:
            return vertices[-1], vertices[-1]

        for i in range(len(vertices) - 1):
            if vertices[i] <= time_years <= vertices[i + 1]:
                return vertices[i], vertices[i + 1]

        return vertices[-1], vertices[-1]

    @classmethod
    def map_amount_to_vertices(cls, time_years: float, amount: float) -> Dict[float, float]:
        """
        Mapea un monto o sensibilidad a sus vértices adyacentes según la regla:
        F_i = F_t * (T_{i+1} - t) / (T_{i+1} - T_i)
        F_{i+1} = F_t * (t - T_i) / (T_{i+1} - T_i)
        """
        v_lower, v_upper = cls.find_vertex_bounds(time_years)

        if v_lower == v_upper:
            return {v_lower: amount}

        weight_lower = (v_upper - time_years) / (v_upper - v_lower)
        weight_upper = (time_years - v_lower) / (v_upper - v_lower)

        return {
            v_lower: amount * weight_lower,
            v_upper: amount * weight_upper
        }
