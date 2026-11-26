"""
Módulo de exportación de resultados a formatos Excel oficiales SBP: BA17 (5 cols) y BA18 (66 cols).
"""

import io
from datetime import date
from pathlib import Path
import sys
from typing import Dict, List, Optional, Sequence
import pandas as pd

LOCAL_DEV = Path(__file__).resolve().parents[2] / "local-dev"
if str(LOCAL_DEV) not in sys.path:
    sys.path.insert(0, str(LOCAL_DEV))

from market_risk.constants import (
    CREDIT_SPREAD_SB102_MAP,
    SB100_TO_SB101,
    STANDARD_VERTICES,
    VALID_SB101_CODES,
)
from market_risk.models import BondPosition, CapitalRequirementResult

VALID_TIPOS_EMPRESA = ("01", "02", "03")
VALID_FX_RUBROS = ("120000", "130400")

# Etiquetas exactas de vértice usadas en los encabezados oficiales de BA18
_VERTEX_LABELS: Dict[float, str] = {
    0.25: "0.25",
    0.50: "0.50",
    1.00: "1",
    2.00: "2",
    3.00: "3",
    4.00: "4",
    5.00: "5",
    10.00: "10",
    15.00: "15",
    20.00: "20",
    30.00: "30",
}


def _validate_cod_banco(cod_banco: str) -> str:
    code = (cod_banco or "").strip()
    if len(code) != 3 or not code.isalnum():
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST: Código de banco inválido ('{cod_banco}'). Debe tener 3 caracteres alfanuméricos (ej. '231')."
        )
    return code


def _validate_analysis_date(analysis_date: Optional[date]) -> str:
    if analysis_date is None:
        raise ValueError("FILOSOFÍA FAIL-FAST: analysis_date es obligatorio para generar BA17/BA18.")
    return analysis_date.strftime("%Y%m%d")


def generate_ba17_excel(
    calc_result: CapitalRequirementResult,
    coef_capital: float,
    analysis_date: date,
    cod_banco: str,
    tipos_empresa: Sequence[str],
    fx_rubro: str,
) -> bytes:
    """Genera el binario Excel del reporte BA17 (Resumen por Rubros SB100 — 5 columnas oficiales)."""
    if calc_result is None:
        raise ValueError("FILOSOFÍA FAIL-FAST: calc_result es obligatorio para generar BA17.")
    if coef_capital <= 0:
        raise ValueError(f"FILOSOFÍA FAIL-FAST: coef_capital debe ser > 0, recibido {coef_capital}.")

    fecha_str = _validate_analysis_date(analysis_date)
    banco_str = _validate_cod_banco(cod_banco)

    tipos = [t.strip() for t in tipos_empresa if t and t.strip()]
    if not tipos or any(t not in VALID_TIPOS_EMPRESA for t in tipos):
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST: tipos_empresa inválido ({tipos_empresa}). Valores permitidos: {VALID_TIPOS_EMPRESA}."
        )
    if fx_rubro not in VALID_FX_RUBROS:
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST: fx_rubro inválido ('{fx_rubro}'). Valores permitidos: {VALID_FX_RUBROS}."
        )

    rubros = [
        ("100100", round(float(calc_result.risk_free_capital), 2)),
        ("100210", round(float(calc_result.credit_spread_capital), 2)),
        ("110000", round(float(calc_result.equity_capital), 2)),
        (fx_rubro, round(float(calc_result.fx_capital), 2)),
        ("400000", round(float(calc_result.risk_weighted_assets), 2)),
    ]

    rows: List[Dict[str, object]] = []
    for tipo_emp in tipos:
        for codigo_rubro, monto in rubros:
            rows.append(
                {
                    "Fecha de reporte": fecha_str,
                    "Código de banco": banco_str,
                    "Tipo de empresa": tipo_emp,
                    "Código de rubro": codigo_rubro,
                    "Monto": monto,
                }
            )

    df_ba17 = pd.DataFrame(rows)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_ba17.to_excel(writer, sheet_name="BA17", index=False)
    return output.getvalue()


def _resolve_bond_sb101(bond: BondPosition, explicit_sb101: str) -> str:
    """Resuelve SB101 desde el CSV (validado) o por regla normativa SB100 -> SB101 (Fail-Fast)."""
    if explicit_sb101:
        if explicit_sb101 not in VALID_SB101_CODES:
            raise ValueError(
                f"FILOSOFÍA FAIL-FAST: TIPO_INSTRUMENTO_SB101 '{explicit_sb101}' del ISIN '{bond.isin}' "
                f"no pertenece al catálogo oficial SB101 {VALID_SB101_CODES}."
            )
        return explicit_sb101

    if 1 <= bond.risk_category <= 15:
        sb100_rubro = "100210"
    elif bond.risk_category == 16:
        sb100_rubro = "100220"
    else:
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST: No se puede derivar SB101 para ISIN '{bond.isin}' "
            f"con categoría '{bond.risk_category}'."
        )

    if sb100_rubro not in SB100_TO_SB101:
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST: Rubro '{sb100_rubro}' sin mapeo en SB100_TO_SB101."
        )
    return SB100_TO_SB101[sb100_rubro]


def generate_ba18_excel(
    bonds: Sequence[BondPosition],
    analysis_date: date,
    cod_banco: str,
    tipo_empresa: str,
    df_bonds: Optional[pd.DataFrame] = None,
) -> bytes:
    """Genera el binario Excel del reporte BA18 (Auxiliar Detallado por Instrumento — 66 columnas oficiales)."""
    if not bonds:
        raise ValueError("FILOSOFÍA FAIL-FAST: No existen posiciones de bonos calculadas para generar BA18.")

    fecha_str = _validate_analysis_date(analysis_date)
    banco_str = _validate_cod_banco(cod_banco)
    if tipo_empresa not in VALID_TIPOS_EMPRESA:
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST: tipo_empresa inválido ('{tipo_empresa}'). Valores permitidos: {VALID_TIPOS_EMPRESA}."
        )

    # Indexar columnas opcionales de df_bonds por ISIN si ya vienen en CSV (CR-001)
    df_by_isin: Dict[str, pd.Series] = {}
    if df_bonds is not None and "ISIN" in df_bonds.columns:
        for _, r in df_bonds.iterrows():
            df_by_isin[str(r["ISIN"]).strip()] = r

    def _opt_csv(isin: str, col: str) -> str:
        row = df_by_isin.get(isin)
        if row is not None and col in row.index and pd.notna(row[col]):
            return str(row[col]).strip()
        return ""

    rows: List[Dict[str, object]] = []
    for bond in bonds:
        if bond.risk_category not in CREDIT_SPREAD_SB102_MAP:
            raise ValueError(
                f"FILOSOFÍA FAIL-FAST: Categoría SBP '{bond.risk_category}' del ISIN '{bond.isin}' "
                "no existe en CREDIT_SPREAD_SB102_MAP."
            )

        sb101_code = _resolve_bond_sb101(bond, _opt_csv(bond.isin, "TIPO_INSTRUMENTO_SB101"))
        explicit_sb103 = _opt_csv(bond.isin, "CATEGORIA_TITULARIZACION_SB103")
        explicit_sb104 = _opt_csv(bond.isin, "TRAMO_TITULARIZACION_SB104")
        sb103_code = explicit_sb103 if explicit_sb103 else ("999" if sb101_code == "101" else "")
        sb104_code = explicit_sb104 if explicit_sb104 else ("NA" if sb101_code == "101" else "")

        rec: Dict[str, object] = {
            "Fecha de corte": fecha_str,
            "Cod_banco": banco_str,
            "Tipo de empresa": tipo_empresa,
            "Instrumento financiero - SB101": sb101_code,
            "Tipo de riesgo tabla SB105": _opt_csv(bond.isin, "TIPO_RIESGO_SB105"),
            "Identificador": bond.isin,
            "Emisor": bond.issuer_name,
            "Código de emisor interno": _opt_csv(bond.isin, "CODIGO_EMISOR_INTERNO"),
            "Tipo Cupón (SB69)": _opt_csv(bond.isin, "TIPO_CUPON_SB69"),
            "Posición": _opt_csv(bond.isin, "POSICION"),
            "Calificación en escala internacional ": _opt_csv(bond.isin, "CALIFICACION_SB25"),
            "Divisa": bond.currency,
            "Categorías de diferencial de rendimiento": CREDIT_SPREAD_SB102_MAP[bond.risk_category],
            "Categoría otras titularizaciones": sb103_code,
            "Tramo otras titularizaciones": sb104_code,
            "Valor de mercado": round(float(bond.market_value), 2),
            "Tipo de cambio": 1.0 if bond.currency == "USD" else "",
        }

        # Columnas 18-28: Flujo fijo por vértice
        for v in STANDARD_VERTICES:
            sens = bond.sensitivities.get(v)
            val = round(float(sens.mapped_flow_amount), 2) if sens is not None else 0.0
            rec[f"Flujo fijo vértice {_VERTEX_LABELS[v]} años"] = val

        # Columnas 29-39: SLR con signo por vértice
        for v in STANDARD_VERTICES:
            sens = bond.sensitivities.get(v)
            val = round(float(sens.signed_dv01_rf), 2) if sens is not None else 0.0
            rec[f"SLR vértice {_VERTEX_LABELS[v]} años"] = val

        # Columnas 40-50: SDR con signo por vértice
        for v in STANDARD_VERTICES:
            sens = bond.sensitivities.get(v)
            val = round(float(sens.signed_dv01_cs), 2) if sens is not None else 0.0
            rec[f"SDR vértice {_VERTEX_LABELS[v]} años"] = val

        # Columnas 51-66: Renta variable, derivados, nominal y cargo individual
        rec.update(
            {
                "Indicador de riesgo": 0.0,
                "Corrección por liquidez": "NA",
                "Subyacente": "NA",
                "Identificador subyacente": "NA",
                "Nominal del contrato": round(float(bond.face_value), 2),
                "Duración modificada": 0.0,
                "Precio forward subyacente": 0.0,
                "Plazo de tasa subyacente": 0.0,
                "Factor de descuento": 0.0,
                "Sensibilidad Delta": 0.0,
                "Dirección del riesgo": "NA",
                "Valor de mercado del subyacente": 0.0,
                "Valor crítico del subyacente": 0.0,
                "Valor de la opción": 0.0,
                "Valor de la opción prima": 0.0,
                "Cargo de capital del instrumento": 0.0,
            }
        )
        rows.append(rec)

    df_ba18 = pd.DataFrame(rows)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df_ba18.to_excel(writer, sheet_name="BA18", index=False)
    return output.getvalue()
