"""
Modelos de datos fuertemente tipados para el cálculo de Riesgo de Mercado.
"""

from dataclasses import dataclass, field
from datetime import date
from typing import Dict, List, Optional


@dataclass
class CashFlow:
    """Representa un flujo de efectivo cuponar o de principal."""
    payment_date: Optional[date]
    time_to_maturity_years: float
    amount: float


@dataclass
class VertexSensitivity:
    """Representa la sensibilidad DV01 mapeada a un vértice temporal específico."""
    vertex_year: float
    dv01_risk_free: float = 0.0
    dv01_credit_spread: float = 0.0
    mapped_flow_amount: float = 0.0
    signed_dv01_rf: float = 0.0
    signed_dv01_cs: float = 0.0


@dataclass
class BondPosition:
    """Representa una posición en bono / instrumento de renta fija."""
    isin: str
    description: str
    issuer_name: str
    risk_category: int          # Categoría SBP 1 a 16
    currency: str = "USD"
    market_value: float = 0.0
    face_value: float = 0.0
    coupon_rate: float = 0.0
    maturity_date: Optional[date] = None
    cash_flows: List[CashFlow] = field(default_factory=list)
    sensitivities: Dict[float, VertexSensitivity] = field(default_factory=dict)


@dataclass
class EquityPosition:
    """Representa una posición en renta variable / acciones / fondos."""
    ticker_or_id: str
    description: str
    market_value: float
    is_trading_book: bool = True
    is_private_equity: bool = False
    volatility_30d: float = 0.0
    inactive_days_30d: int = 0


@dataclass
class FXPosition:
    """Representa una posición neta en divisa extranjera."""
    currency: str
    net_exposure_usd: float


@dataclass
class CapitalRequirementResult:
    """Resultado consolidado del cálculo de requerimiento de capital y RWA."""
    risk_free_capital: float
    credit_spread_capital: float
    equity_capital: float
    fx_capital: float
    total_capital_requirement: float
    risk_weighted_assets: float  # RWA = Total Capital / 0.08
    winning_scenario: str
