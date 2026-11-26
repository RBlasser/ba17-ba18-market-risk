"""
Constantes regulatorias oficiales del Acuerdo No. 003-2018 (SBP).
"""

from typing import Dict, List, Tuple

# 11 Vértices Temporales Estándar (en años)
STANDARD_VERTICES: List[float] = [0.25, 0.50, 1.00, 2.00, 3.00, 4.00, 5.00, 10.00, 15.00, 20.00, 30.00]

# Ponderadores Regulatorios para Riesgo General de Tasa Libre de Riesgo (Tabla Vértices SBP)
RISK_FREE_WEIGHTS: Dict[float, float] = {
    0.25: 0.0240,
    0.50: 0.0240,
    1.00: 0.0225,
    2.00: 0.0188,
    3.00: 0.0173,
    4.00: 0.0162,
    5.00: 0.0150,
    10.00: 0.0150,
    15.00: 0.0150,
    20.00: 0.0150,
    30.00: 0.0150
}

# Ponderadores Regulatorios para Diferencial de Rendimiento (Tabla 2 SBP - Categorías 1 a 16)
CREDIT_SPREAD_CATEGORY_WEIGHTS: Dict[int, float] = {
    1: 0.005,   # Soberano IG
    2: 0.010,   # Sector Público IG
    3: 0.050,   # Financiero IG
    4: 0.030,   # Materiales/Energía IG
    5: 0.030,   # Bienes de Consumo IG
    6: 0.020,   # Tecnología IG
    7: 0.015,   # Salud IG
    8: 0.040,   # Covered Bonds IG
    9: 0.030,   # Soberano HY/NR (Panamá BB+)
    10: 0.040,  # Sector Público HY/NR
    11: 0.120,  # Financiero HY/NR
    12: 0.070,  # Materiales/Energía HY/NR
    13: 0.085,  # Bienes de Consumo HY/NR
    14: 0.055,  # Tecnología HY/NR
    15: 0.050,  # Salud HY/NR
    16: 0.120   # Otros Sectores HY/NR
}

# Ponderadores Regulatorios para Renta Variable por Intervalo de Volatilidad (Tabla Renta Variable SBP)
EQUITY_CATEGORY_WEIGHTS: Dict[int, float] = {
    1: 0.22,  # I < 1.25%
    2: 0.36,  # 1.25% <= I < 2.00%
    3: 0.52,  # 2.00% <= I < 2.75%
    4: 0.69,  # 2.75% <= I < 3.50%
    5: 0.80   # 3.50% <= I
}

# Coeficiente Mínimo Regulatorio de Adecuación de Capital SBP (Art. 15)
MIN_CAPITAL_COEFFICIENT: float = 0.08

# Factores de Escenario de Estrés de Correlación
CORRELATION_SCENARIO_FACTORS: List[float] = [1.25, 1.00, 0.75]

# Mapeo oficial Categoría interna (1-16) -> Código SBP tabla SB102 (BA18 col. 13)
CREDIT_SPREAD_SB102_MAP: Dict[int, str] = {
    1: "101",
    2: "102",
    3: "103",
    4: "104",
    5: "105",
    6: "106",
    7: "107",
    8: "108",
    9: "201",
    10: "202",
    11: "203",
    12: "204",
    13: "205",
    14: "206",
    15: "207",
    16: "301",
}

# Catálogos oficiales SBP para BA18 (SB101, SB69, SB105)
VALID_SB101_CODES: Tuple[str, ...] = (
    "101", "102", "103",
    "201", "202",
    "301", "302", "303", "304",
    "401", "402",
    "501", "502", "503", "504",
    "999",
)
VALID_SB69_CODES: Tuple[str, ...] = ("01", "02", "03", "04", "05", "10", "11", "99", "NA")
VALID_SB105_CODES: Tuple[str, ...] = ("01", "02", "03", "04")

# Mapeo normativo oficial SB100 (Cuenta) -> SB101 (Tipo de instrumento) para Renta Fija
SB100_TO_SB101: Dict[str, str] = {
    "100100": "101",  # Renta fija - tasa libre de riesgo -> Bono
    "100210": "101",  # Renta fija - no titularizaciones (Cat 1-15) -> Bono
    "100220": "101",  # Renta fija - no titularizaciones otro sector (Cat 16) -> Bono
    "100250": "103",  # Renta fija - otras titularizaciones
    "100260": "103",  # Renta fija - otras titularizaciones (otro sector)
}
