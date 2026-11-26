"""
Módulo de parser, validación de esquemas CSV y conversión a Dataclasses de market_risk.
"""

from datetime import date, datetime
import io
from pathlib import Path
import re
import sys
import unicodedata
from typing import Dict, List, Optional, Tuple, Union
import pandas as pd

# Resolución dinámica al motor cuantitativo local-dev
LOCAL_DEV = Path(__file__).resolve().parents[2] / "local-dev"
if str(LOCAL_DEV) not in sys.path:
    sys.path.insert(0, str(LOCAL_DEV))

from market_risk import (
    BondCashFlowPricer,
    BondPosition,
    EquityPosition,
    FXPosition,
    VertexSensitivity,
    YieldCurve,
)


def normalize_col_name(c: str) -> str:
    """Normaliza un nombre de columna a formato canónico ASCII en mayúsculas."""
    if not isinstance(c, str):
        c = str(c)
    c = c.strip().upper()
    c = unicodedata.normalize("NFKD", c).encode("ASCII", "ignore").decode("ASCII")
    c = re.sub(r"[^A-Z0-9_]", "_", c)
    c = re.sub(r"_+", "_", c).strip("_")
    return c


def read_csv_flexible(file_obj: Union[io.BytesIO, io.StringIO, str]) -> pd.DataFrame:
    """Lee archivos CSV soportando delimitadores múltiples (; o ,) y diversas codificaciones."""
    if hasattr(file_obj, "seek"):
        file_obj.seek(0)
    
    content = None
    if hasattr(file_obj, "read"):
        raw_data = file_obj.read()
        if hasattr(file_obj, "seek"):
            file_obj.seek(0)
        
        if isinstance(raw_data, bytes):
            for enc in ["utf-8-sig", "utf-8", "latin-1", "cp1252"]:
                try:
                    content = raw_data.decode(enc)
                    break
                except UnicodeDecodeError:
                    continue
        else:
            content = raw_data

    if content is not None:
        buffer = io.StringIO(content)
        try:
            df = pd.read_csv(buffer, sep=None, engine="python")
        except Exception:
            buffer.seek(0)
            df = pd.read_csv(buffer, sep=";")
    else:
        try:
            df = pd.read_csv(file_obj, sep=None, engine="python", encoding="utf-8-sig")
        except Exception:
            if hasattr(file_obj, "seek"):
                file_obj.seek(0)
            df = pd.read_csv(file_obj, sep=";", encoding="latin-1")

    df.columns = [normalize_col_name(c) for c in df.columns]
    return df


def _parse_strict_numeric(series: pd.Series, col_name: str, source_name: str) -> pd.Series:
    """Valida y convierte una serie a float sin aceptar comas de miles, nulos ni texto."""
    raw_vals = series.astype(str).str.strip()
    has_comma = raw_vals.str.contains(",", regex=False)
    is_empty = series.isna() | (raw_vals == "") | (raw_vals.str.lower() == "nan")
    parsed = pd.to_numeric(raw_vals, errors="coerce")
    invalid_mask = is_empty | has_comma | parsed.isna()
    if invalid_mask.any():
        bad_rows = [int(i) + 2 for i in series.index[invalid_mask][:5]]
        bad_samples = raw_vals[invalid_mask].iloc[:3].tolist()
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST ({source_name}): Formato numérico inválido en '{col_name}' "
            f"(filas {bad_rows}, ejemplos={bad_samples}). Suministre números limpios sin comas de miles ni texto."
        )
    return parsed.astype(float)


def extract_and_validate_fecha_cierre(
    df: pd.DataFrame, source_name: str, allow_empty: bool = False
) -> Optional[date]:
    """
    Valida en modo Fail-Fast que el DataFrame contenga la columna FECHA_CIERRE
    en formato YYYYMMDD (8 dígitos), sin nulos y con una única fecha consistente.
    Si allow_empty=True y df está vacío (con esquema válido), retorna None.
    """
    if "FECHA_CIERRE" not in df.columns:
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST ({source_name}): Falta la columna obligatoria 'FECHA_CIERRE' (formato YYYYMMDD). "
            f"Columnas presentes: {list(df.columns)}"
        )

    if df.empty:
        if allow_empty:
            return None
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST ({source_name}): El archivo no contiene filas de datos."
        )

    if df["FECHA_CIERRE"].isna().any():
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST ({source_name}): Existen valores nulos en la columna 'FECHA_CIERRE'."
        )

    raw_vals = (
        df["FECHA_CIERRE"]
        .astype(str)
        .str.strip()
        .str.replace(r"\.0$", "", regex=True)
    )
    unique_vals = raw_vals.unique().tolist()
    if len(unique_vals) != 1:
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST ({source_name}): Se encontraron múltiples fechas en 'FECHA_CIERRE': {unique_vals}. "
            "Cada insumo debe corresponder a un único corte."
        )

    fecha_str = unique_vals[0]
    if not re.fullmatch(r"\d{8}", fecha_str):
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST ({source_name}): 'FECHA_CIERRE' debe tener formato YYYYMMDD (8 dígitos), recibido '{fecha_str}'."
        )

    try:
        parsed_date = datetime.strptime(fecha_str, "%Y%m%d").date()
    except ValueError as exc:
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST ({source_name}): 'FECHA_CIERRE' '{fecha_str}' no es una fecha calendario válida."
        ) from exc

    df["FECHA_CIERRE"] = fecha_str
    return parsed_date


def validate_cross_file_fecha_cierre(dfs_by_name: Dict[str, Optional[pd.DataFrame]]) -> date:
    """
    Valida que todos los insumos cargados compartan exactamente la misma FECHA_CIERRE.
    Lanza ValueError explícito si hay mezcla de cortes.
    """
    fechas: Dict[str, date] = {}
    for name, df in dfs_by_name.items():
        if df is not None:
            allow_empty = name.startswith(("04_", "05_"))
            parsed = extract_and_validate_fecha_cierre(df, name, allow_empty=allow_empty)
            if parsed is not None:
                fechas[name] = parsed

    if not fechas:
        raise ValueError("No hay insumos cargados para validar FECHA_CIERRE.")

    unique_dates = set(fechas.values())
    if len(unique_dates) > 1:
        detalle = ", ".join(f"{k}={v.strftime('%Y%m%d')}" for k, v in fechas.items())
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST: Inconsistencia de FECHA_CIERRE entre insumos ({detalle}). "
            "Todos los archivos deben pertenecer exactamente al mismo corte."
        )

    return next(iter(unique_dates))


def load_bonds_csv(file_obj) -> Tuple[pd.DataFrame, List[BondPosition]]:
    """Carga y valida 01_cartera_trading_posiciones.csv."""
    df = read_csv_flexible(file_obj)
    extract_and_validate_fecha_cierre(df, "01_cartera_trading_posiciones.csv")
    
    req_cols = [
        "ISIN",
        "DESCRIPCION_TITULO",
        "NOMBRE_EMISOR",
        "CATEGORIA_RIESGO_SBP",
        "DIVISA",
        "VALOR_NOMINAL",
        "VALOR_MERCADO",
        "TASA_CUPON",
        "Z_SPREAD",
    ]
    missing = [c for c in req_cols if c not in df.columns]
    if missing:
        raise ValueError(
            f"El archivo CSV de posiciones carece de las columnas obligatorias: {missing}. Columnas presentes: {list(df.columns)}"
        )

    df["CATEGORIA_RIESGO_SBP"] = _parse_strict_numeric(df["CATEGORIA_RIESGO_SBP"], "CATEGORIA_RIESGO_SBP", "01_cartera_trading_posiciones.csv").astype(int)
    df["VALOR_NOMINAL"] = _parse_strict_numeric(df["VALOR_NOMINAL"], "VALOR_NOMINAL", "01_cartera_trading_posiciones.csv")
    df["VALOR_MERCADO"] = _parse_strict_numeric(df["VALOR_MERCADO"], "VALOR_MERCADO", "01_cartera_trading_posiciones.csv")
    df["TASA_CUPON"] = _parse_strict_numeric(df["TASA_CUPON"], "TASA_CUPON", "01_cartera_trading_posiciones.csv")
    df["Z_SPREAD"] = _parse_strict_numeric(df["Z_SPREAD"], "Z_SPREAD", "01_cartera_trading_posiciones.csv")
    df["DIVISA"] = df["DIVISA"].astype(str).str.strip().str.upper()

    non_usd = df.loc[df["DIVISA"] != "USD", "DIVISA"].unique().tolist()
    if non_usd:
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST (01_cartera_trading_posiciones.csv): Se detectaron divisas distintas de USD ({non_usd}). "
            "El alcance operativo actual solo procesa bonos denominados en USD."
        )

    # Identificar columna contable
    costo_amort_col = next(
        (c for c in df.columns if "CONTABLE" in c or "COSTO_AMORT" in c),
        "VALOR_MERCADO"
    )
    if "VALOR_CONTABLE_GL" not in df.columns:
        df["VALOR_CONTABLE_GL"] = _parse_strict_numeric(df[costo_amort_col], costo_amort_col, "01_cartera_trading_posiciones.csv")

    bonds = []
    for _, row in df.iterrows():
        isin = str(row["ISIN"]).strip()
        bonds.append(
            BondPosition(
                isin=isin,
                description=str(row["DESCRIPCION_TITULO"]).strip(),
                issuer_name=str(row["NOMBRE_EMISOR"]).strip(),
                risk_category=int(row["CATEGORIA_RIESGO_SBP"]),
                market_value=float(row["VALOR_MERCADO"]),
                face_value=float(row["VALOR_NOMINAL"]),
                coupon_rate=float(row["TASA_CUPON"]),
                currency=str(row["DIVISA"]),
                sensitivities={},
            )
        )
    return df, bonds


def compute_portfolio_sensitivities(
    bonds: List[BondPosition],
    df_bonds: pd.DataFrame,
    df_flows: pd.DataFrame,
    yield_curve: YieldCurve,
) -> List[BondPosition]:
    """
    Calcula dinámicamente las sensibilidades DV01 de cada bono de la cartera
    usando la curva cupón cero libre de riesgo y los flujos de amortización reales.

    Filosofía Fail-Fast: Si falta la curva, los flujos o algún bono no tiene flujos,
    falla de manera inmediata y explícita (cero tolerancia a fallbacks o mock data).
    """
    if yield_curve is None or not yield_curve.vertex_rates:
        raise ValueError(
            "Falta la curva de rendimiento cupón cero libre de riesgo (02_curva_rendimiento_yields.csv). "
            "No es posible calcular sensibilidades regulatorias sin una curva de mercado real."
        )
    if df_flows is None or df_flows.empty:
        raise ValueError(
            "Falta el archivo de cronogramas de amortización (03_flujos_amortizacion_bonos.csv). "
            "No es posible proyectar sensibilidades sin los flujos reales de efectivo."
        )

    # Mapear z-spread por ISIN desde df_bonds
    z_spread_map = {}
    if df_bonds is not None and not df_bonds.empty and "ISIN" in df_bonds.columns and "Z_SPREAD" in df_bonds.columns:
        for _, r in df_bonds.iterrows():
            z_spread_map[str(r["ISIN"]).strip()] = float(r.get("Z_SPREAD", 0.0) or 0.0)

    available_flow_isins = set(df_flows["ISIN"].astype(str).str.strip().unique())
    missing_flow_isins = []

    for bond in bonds:
        isin = bond.isin.strip()
        if isin not in available_flow_isins:
            missing_flow_isins.append(isin)
            continue

        bond_flows_df = df_flows[df_flows["ISIN"].astype(str).str.strip() == isin]
        cash_flows = list(zip(bond_flows_df["PLAZO_ANOS_T"], bond_flows_df["MONTO_FLUJO"]))
        if not cash_flows:
            missing_flow_isins.append(isin)
            continue

        z_spread = z_spread_map.get(isin, 0.0)
        sens_dict = BondCashFlowPricer.compute_bond_sensitivities_from_schedule(
            cash_flows=cash_flows,
            yield_curve=yield_curve,
            z_spread=z_spread,
        )
        bond.sensitivities = sens_dict

    if missing_flow_isins:
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST: No se encontraron flujos de efectivo para los siguientes ISIN de la cartera: {missing_flow_isins}. "
            "Queda terminantemente prohibido usar supuestos o mock data. Proporcione los flujos reales de amortización para todos los títulos."
        )

    return bonds


def load_yields_csv(file_obj, analysis_date: Optional[date] = None) -> Tuple[pd.DataFrame, YieldCurve]:
    """Carga y valida 02_curva_rendimiento_yields.csv."""
    df = read_csv_flexible(file_obj)
    fecha_cierre = extract_and_validate_fecha_cierre(df, "02_curva_rendimiento_yields.csv")
    effective_date = analysis_date or fecha_cierre
    
    vertice_col = next((c for c in df.columns if "VERTICE" in c), "VERTICE_ANO")
    tasa_col = next((c for c in df.columns if "TASA" in c or "YIELD" in c or "CUPON_CERO" in c), "TASA_CUPON_CERO")

    if vertice_col not in df.columns or tasa_col not in df.columns:
        raise ValueError(
            f"El CSV de yields debe contener las columnas VERTICE_ANO y TASA_CUPON_CERO. Columnas presentes: {list(df.columns)}"
        )

    df["VERTICE_ANO"] = _parse_strict_numeric(df[vertice_col], vertice_col, "02_curva_rendimiento_yields.csv")
    df["TASA_CUPON_CERO"] = _parse_strict_numeric(df[tasa_col], tasa_col, "02_curva_rendimiento_yields.csv")

    rates_dict = dict(zip(df["VERTICE_ANO"], df["TASA_CUPON_CERO"]))
    yield_curve = YieldCurve(
        analysis_date=effective_date, vertex_rates=rates_dict
    )
    return df, yield_curve


def load_flows_csv(file_obj) -> pd.DataFrame:
    """Carga y valida 03_flujos_amortizacion_bonos.csv.

    Descarta automáticamente flujos con FECHA_FLUJO <= FECHA_CIERRE (ya vencidos)
    registrando el conteo en df.attrs['flujos_vencidos_descartados'], y exige formato
    numérico estricto (Fail-Fast, sin comas de miles ni texto) en todos los flujos futuros.
    """
    df = read_csv_flexible(file_obj)
    fecha_cierre = extract_and_validate_fecha_cierre(df, "03_flujos_amortizacion_bonos.csv")

    plazo_col = next((c for c in df.columns if "PLAZO" in c or "TENOR" in c), "PLAZO_ANOS_T")
    # Evitar seleccionar 'FECHA_FLUJO' usando 'MONTO' prioritariamente
    monto_col = next((c for c in df.columns if "MONTO" in c or "AMOUNT" in c or c == "FLUJO"), "MONTO_FLUJO")

    if "ISIN" not in df.columns or "FECHA_FLUJO" not in df.columns or plazo_col not in df.columns or monto_col not in df.columns:
        raise ValueError(
            f"El CSV de flujos debe contener ISIN, FECHA_FLUJO, PLAZO_ANOS_T y MONTO_FLUJO. Columnas presentes: {list(df.columns)}"
        )

    fechas_flujo = pd.to_datetime(df["FECHA_FLUJO"].astype(str).str.strip(), errors="coerce")
    if fechas_flujo.isna().any():
        bad_rows = [int(i) + 2 for i in df.index[fechas_flujo.isna()][:5]]
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST (03_flujos_amortizacion_bonos.csv): FECHA_FLUJO inválida en filas {bad_rows}."
        )

    mask_vencidos = fechas_flujo.dt.date <= fecha_cierre
    n_vencidos = int(mask_vencidos.sum())
    df = df.loc[~mask_vencidos].copy()

    if df.empty:
        raise ValueError(
            f"FILOSOFÍA FAIL-FAST (03_flujos_amortizacion_bonos.csv): Todos los flujos son <= FECHA_CIERRE ({fecha_cierre})."
        )

    for target_col, src_col in [("PLAZO_ANOS_T", plazo_col), ("MONTO_FLUJO", monto_col)]:
        df[target_col] = _parse_strict_numeric(df[src_col], src_col, "03_flujos_amortizacion_bonos.csv")

    df.attrs["flujos_vencidos_descartados"] = n_vencidos
    df.attrs["fecha_cierre_flujos"] = fecha_cierre
    return df


def load_equities_csv(file_obj) -> Tuple[pd.DataFrame, List[EquityPosition]]:
    """Carga y valida 04_posiciones_renta_variable.csv."""
    df = read_csv_flexible(file_obj)
    extract_and_validate_fecha_cierre(df, "04_posiciones_renta_variable.csv", allow_empty=True)
    
    req_cols = [
        "TICKER_ID",
        "DESCRIPCION_ACCION",
        "VALOR_MERCADO",
        "ES_TRADING_BOOK",
        "ES_PRIVATE_EQUITY",
    ]
    missing = [c for c in req_cols if c not in df.columns]
    if missing:
        raise ValueError(
            f"El CSV de Renta Variable carece de columnas obligatorias: {missing}. Columnas presentes: {list(df.columns)}"
        )

    if df.empty:
        return df, []

    df["VALOR_MERCADO"] = _parse_strict_numeric(df["VALOR_MERCADO"], "VALOR_MERCADO", "04_posiciones_renta_variable.csv")
    if "VOLATILIDAD_30D" in df.columns:
        df["VOLATILIDAD_30D"] = _parse_strict_numeric(df["VOLATILIDAD_30D"], "VOLATILIDAD_30D", "04_posiciones_renta_variable.csv")
    if "DIAS_INACTIVOS_30D" in df.columns:
        df["DIAS_INACTIVOS_30D"] = _parse_strict_numeric(df["DIAS_INACTIVOS_30D"], "DIAS_INACTIVOS_30D", "04_posiciones_renta_variable.csv").astype(int)

    equities = []
    for _, row in df.iterrows():
        is_tb = str(row["ES_TRADING_BOOK"]).strip().lower() in ["true", "1", "t", "si", "yes"]
        is_pe = str(row["ES_PRIVATE_EQUITY"]).strip().lower() in ["true", "1", "t", "si", "yes"]
        equities.append(
            EquityPosition(
                ticker_or_id=str(row["TICKER_ID"]),
                description=str(row["DESCRIPCION_ACCION"]),
                market_value=float(row["VALOR_MERCADO"]),
                is_trading_book=is_tb,
                is_private_equity=is_pe,
                volatility_30d=float(row["VOLATILIDAD_30D"]) if "VOLATILIDAD_30D" in df.columns else 0.0,
                inactive_days_30d=int(row["DIAS_INACTIVOS_30D"]) if "DIAS_INACTIVOS_30D" in df.columns else 0,
            )
        )
    return df, equities


def load_fx_csv(file_obj) -> Tuple[pd.DataFrame, List[FXPosition]]:
    """Carga y valida 05_posiciones_tipo_cambio_fx.csv."""
    df = read_csv_flexible(file_obj)
    extract_and_validate_fecha_cierre(df, "05_posiciones_tipo_cambio_fx.csv", allow_empty=True)
    
    divisa_col = next((c for c in df.columns if "DIVISA" in c or "MONEDA" in c or "CURRENCY" in c), "DIVISA")
    exp_col = next((c for c in df.columns if "EXPOSICION" in c or "EXPOSURE" in c or "NETA" in c), "EXPOSICION_NETA_USD")

    if divisa_col not in df.columns or exp_col not in df.columns:
        raise ValueError(
            f"El CSV de FX debe contener las columnas DIVISA y EXPOSICION_NETA_USD. Columnas presentes: {list(df.columns)}"
        )

    if df.empty:
        return df, []

    df["DIVISA"] = df[divisa_col].astype(str).str.strip().str.upper()
    df["EXPOSICION_NETA_USD"] = _parse_strict_numeric(df[exp_col], exp_col, "05_posiciones_tipo_cambio_fx.csv")

    fx_positions = []
    for _, row in df.iterrows():
        fx_positions.append(
            FXPosition(
                currency=str(row["DIVISA"]),
                net_exposure_usd=float(row["EXPOSICION_NETA_USD"]),
            )
        )
    return df, fx_positions
