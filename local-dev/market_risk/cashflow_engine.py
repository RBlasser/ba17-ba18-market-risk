"""
Motor Cuantitativo de Proyección de Flujos, Mapeo a Vértices y Cálculo Dinámico de DV01.
Replica la matemática financiera de las hojas 'Flujo PAL...' del Acuerdo 003-2018 (SBP).
"""

import math
from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Tuple
from .constants import STANDARD_VERTICES
from .models import CashFlow, VertexSensitivity


@dataclass
class YieldCurve:
    """Representa la Curva de Tasas Cupón Cero Libre de Riesgo por Vértice."""
    analysis_date: date
    vertex_rates: Dict[float, float]  # Ej: {0.25: 0.03672, 0.50: 0.03689, 5.0: 0.03943, 10.0: 0.04317}


class BondCashFlowPricer:
    """
    Calculador cuantitativo de precios, flujo de caja cuponar,
    interpolación inversa a vértices y sensibilidades DV01 dinámicas.
    """

    @staticmethod
    def map_flow_to_vertex(time_years: float, flow_amount: float) -> Dict[float, float]:
        """
        Aplica la Regla de Distribución Inversa SBP para asignar un flujo F a sus vértices adyacentes.
        """
        vertices = sorted(STANDARD_VERTICES)

        if time_years <= vertices[0]:
            return {vertices[0]: flow_amount}
        if time_years >= vertices[-1]:
            return {vertices[-1]: flow_amount}

        for i in range(len(vertices) - 1):
            v_low, v_high = vertices[i], vertices[i + 1]
            if v_low <= time_years <= v_high:
                w_low = (v_high - time_years) / (v_high - v_low)
                w_high = (time_years - v_low) / (v_high - v_low)
                return {
                    v_low: flow_amount * w_low,
                    v_high: flow_amount * w_high
                }

        return {vertices[-1]: flow_amount}

    @classmethod
    def calculate_dv01_for_mapped_flow(
        cls,
        mapped_flow_amount: float,
        vertex_year: float,
        risk_free_rate: float,
        z_spread: float,
        shock_bp: float = 0.0001
    ) -> float:
        """
        Calcula la sensibilidad DV01 del valor presente ante un shock de +1 pb (+0.0001) en la tasa:
        =( N * (1 + (z + z_spread + 0.0001))^(-V) - N * (1 + (z + z_spread))^(-V) ) / 0.0001
        """
        base_rate = risk_free_rate + z_spread
        shocked_rate = base_rate + shock_bp

        pv_base = mapped_flow_amount * math.pow(1.0 + base_rate, -vertex_year)
        pv_shocked = mapped_flow_amount * math.pow(1.0 + shocked_rate, -vertex_year)

        delta_pv = pv_shocked - pv_base
        dv01 = delta_pv / shock_bp
        return dv01

    @classmethod
    def compute_bond_sensitivities_from_schedule(
        cls,
        cash_flows: List[Tuple[float, float]],  # List of (tenor_years, flow_amount)
        yield_curve: YieldCurve,
        z_spread: float
    ) -> Dict[float, VertexSensitivity]:
        """
        Dada una tabla de flujos (plazo_años, monto_flujo), proyecta la distribución
        por vértice y calcula las sensibilidades DV01 para cada uno de los 11 vértices SBP.
        """
        # 1. Acumular flujos mapeados por vértice N_v
        vertex_mapped_flows: Dict[float, float] = {v: 0.0 for v in STANDARD_VERTICES}

        for tenor, amount in cash_flows:
            mapped_dict = cls.map_flow_to_vertex(tenor, amount)
            for v, mapped_amt in mapped_dict.items():
                vertex_mapped_flows[v] += mapped_amt

        # 2. Calcular DV01 por vértice sumando las sensibilidades individuales
        sensitivities: Dict[float, VertexSensitivity] = {}

        for v_year in STANDARD_VERTICES:
            mapped_flow = vertex_mapped_flows[v_year]
            if mapped_flow == 0.0:
                continue

            if v_year not in yield_curve.vertex_rates:
                raise ValueError(
                    f"FILOSOFÍA FAIL-FAST: Falta la tasa libre de riesgo para el vértice {v_year}Y "
                    "en la curva de rendimientos (02_curva_rendimiento_yields.csv)."
                )
            rf_rate = yield_curve.vertex_rates[v_year]
            dv01_rf = cls.calculate_dv01_for_mapped_flow(
                mapped_flow_amount=mapped_flow,
                vertex_year=v_year,
                risk_free_rate=rf_rate,
                z_spread=z_spread,
                shock_bp=0.0001
            )

            # Para bonos sin inmunización crediticia, DV01_Credit_Spread = DV01_Risk_Free
            sensitivities[v_year] = VertexSensitivity(
                vertex_year=v_year,
                dv01_risk_free=abs(dv01_rf),
                dv01_credit_spread=abs(dv01_rf),
                mapped_flow_amount=mapped_flow,
                signed_dv01_rf=dv01_rf,
                signed_dv01_cs=dv01_rf,
            )

        return sensitivities
