# Documentación Técnica, Guía de Mantenimiento y Control de Cambios — BA17 / BA18 (SBP Acuerdo No. 003-2018)

## 1. Ficha Documental y Control de Cambios

| Atributo | Valor |
|---|---|
| **Sistema** | Motor Cuantitativo de Riesgo de Mercado y UI Regulatoria (`BA17_BA18`) |
| **Versión del Documento** | `v2.4` |
| **Fecha y Hora de Actualización** | `2026-11-27 09:07` |
| **Marco Normativo** | Acuerdo No. 003-2018 de la SBP (compilado con Acuerdo No. 06-2019 y Guía Técnica) |
| **Ubicación del Repositorio** | `ba17-ba18-market-risk/` (`local-dev/` + `local-ui/`) |
| **Estado General** | **Motor Matemático:** Validado (100% paridad vs. Excel oficiales SBP, cero fallbacks) \| **Exportadores BA17/BA18:** Pendientes de remediación estructural (`CR-001` a `CR-004`) |

### 1.1. Historial de Control de Cambios Ejecutados (`v1.0` – `v1.7`)

| Versión | Fecha y Hora (`YYYY-MM-DD HH:MM`) | Alcance / Archivos Modificados | Descripción Técnica del Cambio | Validación / Evidencia |
|---|---|---|---|---|
| **v1.0** | Base inicial (previa a `2026-11-18`) | `local-dev/market_risk/*`, `local-ui/app.py`, `local-ui/modules/*`, `local-ui/pages/*` | Implementación inicial del motor cuantitativo desacoplado (`BondCashFlowPricer`, `RiskFreeInterestRateEngine`, `CreditSpreadRiskEngine`, `EquityRiskEngine`, `FXRiskEngine`, `MarketRiskCalculator`) y de la interfaz visual Streamlit. | Conciliación exacta al centavo frente a hojas oficiales de Riesgos: **Marzo 2026** (`$132,605.85` Capital / `$1,657,573.10` RWA) y **Junio 2026** (`$388,923.16` Capital / `$4,861,539.44` RWA). |
| **v1.1** | `2026-11-18 18:19` | `local-ui/modules/loaders.py`, `local-ui/app.py`, `local-ui/pages/1_Carga_y_Validacion.py`, `local-ui/pages/2_Pricing_y_Sensibilidades.py` | **Endurecimiento Fail-Fast en ingesta CSV:** (1) Exigencia obligatoria de columna `FECHA_CIERRE` (`YYYYMMDD`, 8 dígitos, sin nulos, única por archivo) y validación cruzada `validate_cross_file_fecha_cierre` entre los 5 CSVs; (2) Descarte automático en `load_flows_csv` de flujos vencidos (`FECHA_FLUJO <= FECHA_CIERRE`), registrando conteo en `df.attrs["flujos_vencidos_descartados"]` con alerta visual `st.warning` en página 1; (3) Rechazo Fail-Fast en `PLAZO_ANOS_T` y `MONTO_FLUJO` ante comas de miles, texto o caracteres inválidos como `-`; (4) Desacoplamiento de estado `analysis_date` vía `_ui_analysis_date` en `app.py`; (5) Corrección de ruta/archivo de página 2 a `2_Pricing_y_Sensibilidades.py` coincidiendo con `app.py`. | Verificado E2E en navegador Chrome sobre Streamlit local (`http://localhost:8501`) con detección explícita de flujos pasados y formato numérico estricto. |
| **v1.2** | `2026-11-19 14:03` | `local-ui/insumos/*`, `local-ui/modules/exporters.py`, `local-ui/pages/5_Reportes_Regulatorios.py`, `local-dev/market_risk/audit_trace.py` | **Insumos por defecto y trazabilidad descargable:** (1) Actualización de los 5 archivos por defecto en `local-ui/insumos/` al corte `20261031`; (2) Adición del botón de descarga para el libro Excel multipestaña de trazabilidad en `5_Reportes_Regulatorios.py`; (3) Estandarización a formato `YYYYMMDD` en nombres de archivo (`BAN17 - HT - YYYYMMDD.xlsx`, `BAN18 - HT - YYYYMMDD.xls`, `traza_sbp_YYYYMMDD_*.xlsx`), carpetas/archivos de `traces/` y campo `FECHA_REPORTE` con la fecha de ejecución (`date.today().strftime("%Y%m%d")`). | Corrida E2E validada para corte `20261031`: Libre Riesgo `$38,549.89`, Credit Spread `$49,925.33`, Equity `$0.00`, FX `$0.00`, Total Capital `$88,475.22`, RWA `$1,105,940.23` (`RF: ESCENARIO_1.25X \| CS: ESCENARIO_1.25X`). |
| **v1.3** | `2026-11-19 14:19` | `local-dev/market_risk/audit_trace.py` | **Trazabilidad auto-documentada y formato de fechas:** (1) Renombre de pestaña `"03_Riesgo_Libre_Riesgo"` a `"03_Libre_Riesgo"`; (2) Creación de `_build_definitions_trace()` generando la primera pestaña `"00_Definiciones"` (`67` filas × `4` columnas) con descripción y fórmula matemática conceptual de todas las columnas de las 6 pestañas de evidencia; (3) Normalización a `YYYYMMDD` de `FECHA_FLUJO` en `01_Flujos_y_Pricing` y `FECHA_CORTE` en `06_Consolidado_SBP`. | Validado con regresión multi-corte (`test_engine.py`, `test_junio_2026.py`, `test_regression_marzo_junio.py`) y prueba en memoria sobre `local-ui/insumos/`: biyección `67/67` columnas (`0` faltantes, `0` sobrantes) y cero referencias residuales a `"03_Riesgo_Libre_Riesgo"`. |
| **v1.4** | `2026-11-19 14:41` | `DOCUMENTACION_MANTENIMIENTO_Y_CONTROL_DE_CAMBIOS.md` | **Auditoría integral y control de cambios planificados:** Documentación exhaustiva de arquitectura, fundamentos matemáticos (Escenario Ganador, largos/cortos, `CAPITAL/RWA`, tablas planas desnormalizadas), auditoría estructural completa contra los formatos oficiales SBP `BA17` (5 cols) / `BA18` (66 cols) y hoja de ruta formal `CR-001` a `CR-006`. | Verificado contra plantillas oficiales en `working_paper/marzo-2026/`, `junio-2026/` y `septiembre-2026/`. |
| **v1.5** | `2026-11-19 14:56` | `DOCUMENTACION_MANTENIMIENTO_Y_CONTROL_DE_CAMBIOS.md`, `README.md`, `antigravity_knows/BAN17_y_BAN18_Reportes_Regulatorios.md` | **Alineación documental y reglas globales:** (1) Corrección de la inversión histórica `BA17`/`BA18` en `README.md` y `BAN17_y_BAN18_Reportes_Regulatorios.md` (y corrección `67 -> 66` campos de `BA18`); (2) Inclusión obligatoria de marcas exactas `YYYY-MM-DD HH:MM` en la bitácora de cambios y adopción explícita del Protocolo Global de Desarrollo y Reglas de Oro en el SOP. | Verificado en los 3 archivos Markdown (`0` emojis, `0` caracteres de control en LaTeX, sin modificaciones a código fuente). |
| **v1.6** | `2026-11-19 15:17` | `local-ui/modules/loaders.py`, `local-dev/market_risk/audit_trace.py`, `DOCUMENTACION_MANTENIMIENTO_Y_CONTROL_DE_CAMBIOS.md` | **Soporte de archivos opcionales vacíos (`04`/`05`) y validación E2E `20261031`:** (1) Actualización de `extract_and_validate_fecha_cierre` (`allow_empty=True` solo en `04_`/`05_` con encabezados obligatorios válidos, manteniendo Fail-Fast en `01–03` y columnas faltantes) para permitir carteras sin renta variable (`insumos/04_posiciones_renta_variable.csv` con `0` filas); (2) Fijación explícita de las `11` columnas de `05_Renta_Variable_y_FX` en `_build_equity_and_fx_trace()`; (3) Reinicio limpio de Streamlit eliminando proceso huérfano en puerto `8501`. | Pruebas en memoria + casos borde + regresión (`test_engine.py`, `test_junio_2026.py`, `test_regression_marzo_junio.py`) + **E2E `/browser` aprobado 100%** para `20261031` (`traza_sbp_20261031_20261119_151512.xlsx`, 7 pestañas con `00_Definiciones` y `03_Libre_Riesgo`, `FECHA_CORTE=20261031`, `FECHA_FLUJO` `YYYYMMDD`, descargas HTTP `200`). |
| **v1.7** | `2026-11-19 18:03` | `cashflow_engine.py`, `engines/*.py`, `calculator.py`, `audit_trace.py`, `loaders.py`, `exporters.py`, `pages/1,3,4,5`, `test_fail_fast_and_septiembre.py` | **Eliminación total de fallbacks silenciosos, carga atómica y regresión `septiembre-2026`:** (1) Eliminación de `0.03943` y `.get(..., default)` en motor y trazabilidad reemplazándolos por `ValueError` Fail-Fast; (2) Validación numérica estricta (`_parse_strict_numeric`) en `01`, `02`, `03`, `04` y `05`, exigencia explícita de `DIVISA == USD` y `VALOR_NOMINAL` en `01`, y carga atómica en Página 1; (3) Etiquetas dinámicas en Páginas 3 y 4 y `coef_capital` dinámico en `exporters.py`; (4) Conservación de precisión completa en `calculator.py` para cero regresiones frente a Marzo/Junio (`$132,605.85` / `$388,923.16`); (5) Nueva suite `test_fail_fast_and_septiembre.py` (7 casos Fail-Fast + `septiembre-2026` + biyección `67/67`). | Aprobadas 4/4 suites: `test_engine.py`, `test_junio_2026.py`, `test_regression_marzo_junio.py` y `test_fail_fast_and_septiembre.py` (`0` regresiones). |
| **v1.8** | `2026-11-19 19:22` | `DOCUMENTACION_MANTENIMIENTO_Y_CONTROL_DE_CAMBIOS.md` | **Documentación de definiciones pendientes de Riesgos (`CR-001`) y verificación de catálogos `SB101`/`SB69`:** (1) Estructuración explícita en `CR-001` de los 7 insumos/reglas pendientes de definición por Riesgos (`POSICION`, `CODIGO_EMISOR_INTERNO`, `SB101`/`SB69`, calificación numérica, `Cod_banco`, `Tipo de empresa` y rubro FX); (2) Incorporación de los catálogos oficiales `SB101` (`16` códigos) y `SB69` (`9` códigos) verificados en `Estructura_Requerimiento...xlsx` y `BAN18 - HT - Sep26.xls` (pestaña `tablas`, imágenes + texto). | Verificado contra `Estructura_Requerimiento de capital Riesgo de Mercado (BA17 Y BA18).xlsx` y `BAN18 - HT - Sep26.xls` (`tablas` y `BA18`); sin cambios a código fuente. |
| **v1.9** | `2026-11-19 19:57` | `DOCUMENTACION_MANTENIMIENTO_Y_CONTROL_DE_CAMBIOS.md` | **Inclusión de cuestionario concreto para Riesgos en `CR-001`:** Se añaden las 7 preguntas puntuales para la analista de Riesgos destinadas a cerrar las brechas de origen de datos, tabla `SB25` y parametrización institucional (`BA17`/`BA18`). | Sin cambios a código fuente. |
| **v2.0** | `2026-11-20 11:40` | `constants.py`, `models.py`, `cashflow_engine.py`, `exporters.py`, `5_Reportes_Regulatorios.py`, `local-ui/insumos/*.csv` | **Remediación estructural `CR-004` (inversión `BA17`/`BA18`, `5` y `66` columnas) y corte `20260930`:** (1) Corrección de `FECHA_CIERRE` a `20260930` en insumos; (2) Incorporación de `CREDIT_SPREAD_SB102_MAP` y catálogos `SB101`/`SB69`/`SB105` en `constants.py`; (3) Persistencia de `mapped_flow_amount`, `signed_dv01_rf` y `signed_dv01_cs` en `VertexSensitivity`; (4) Reconstrucción de `exporters.py` (`generate_ba17_excel` 5 cols y `generate_ba18_excel` 66 cols exactas contra `BAN18 - HT - Sep26.xls`, fecha de corte `analysis_date`, Fail-Fast en parámetros institucionales) y corrección de inversión + extensión `.xlsx` en `5_Reportes_Regulatorios.py`. | Paridad exacta `66/66` columnas `BA18` y `5/5` columnas `BA17`, 4 pruebas Fail-Fast aprobadas y regresión multi-corte (`0` regresiones). |
| **v2.1** | `2026-11-20 15:27` | `constants.py`, `exporters.py`, `5_Reportes_Regulatorios.py`, `DOCUMENTACION_MANTENIMIENTO_Y_CONTROL_DE_CAMBIOS.md` | **Regla determinística `SB100 -> SB101` (`101`) y titularizaciones (`999`/`NA`):** Incorporación del catálogo `SB100_TO_SB101` en `constants.py` y resolución determinística en `_resolve_bond_sb101()` (`exporters.py`) con validación Fail-Fast contra `VALID_SB101_CODES` (cerrando cols. `04`, `14` y `15` de `BA18` para bonos estándar). | Validado en memoria (`BA18` cols. `04='101'`, `14='999'`, `15='NA'`) + pruebas Fail-Fast + regresión `test_fail_fast_and_septiembre.py` (`0` regresiones). |
| **v2.2** | `2026-11-26 12:40` | `ba17-ba18-market-risk/*` (`.gitignore`, `README.md`, `local-dev/fixtures/historical_benchmarks.json`, `test_*.py`) | **Empaquetado autocontenido para repositorio de desarrollo:** Aislamiento exclusivo de backend (`local-dev`) y frontend (`local-ui`) en `BA17_BA18/ba17-ba18-market-risk/`, extracción de vectores reales validados a `fixtures/historical_benchmarks.json` (eliminando dependencia de `working_paper/`) y limpieza de duplicados en raíz. | Aprobadas 4/4 suites autocontenidas + validación `BA17`/`BA18` y arranque de Streamlit sin dependencias externas. |
| **v2.3** | `2026-11-26 13:17` | `pyrightconfig.json`, `local-ui/pyrightconfig.json`, `DOCUMENTACION_MANTENIMIENTO_Y_CONTROL_DE_CAMBIOS.md`, `local-dev/README.md` | **Portabilidad y saneamiento KaTeX:** Eliminación de rutas absolutas personales en `pyrightconfig.json` y enlaces Markdown, reemplazándolas por rutas relativas del repositorio; corrección de subíndices en bloques KaTeX (`\text{RWA}_{\text{USD}}`). | Verificado con búsqueda global (`0` rutas personales y `0` guiones bajos dentro de `\text{...}`). |
| **v2.4** | `2026-11-27 09:07` | `sandbox/explorar_calculadora.py`, `DOCUMENTACION_MANTENIMIENTO_Y_CONTROL_DE_CAMBIOS.md` | **Script sandbox por bloques:** Creación de `sandbox/explorar_calculadora.py` en la raíz del proyecto para demostrar carga real de insumos, motores individuales, cálculo consolidado, trazabilidad y exportación `BA17`/`BA18` por bloques (`# %%`) sin `if __name__ == "__main__"`, sin mock data ni fallbacks. | Ejecutado `python sandbox/explorar_calculadora.py` con salida limpia (`$88,475.22` Capital / `$1,105,940.23` RWA). |

### 1.2. Procedimiento Estándar de Control de Cambios (SOP para Mantenimiento)

Todo desarrollador o agente que modifique el motor o la UI debe cumplir secuencialmente el **Protocolo Global de Desarrollo y Reglas de Oro** (residente globalmente en `~/.gemini/config/GEMINI.md`) y los mandatos propios de `BA17_BA18`:

1. **Pruebas en Sandbox Antes de Implementar o Desplegar:**
   - Jamás desplegar ni implementar cambios productivos sin validar primero en entorno sandbox/local o en memoria (`local-dev/`, pruebas aisladas) que garanticen un resultado óptimo.
2. **Cero Hardcoding, Cero Fallbacks y Simplicidad (Graceful Failure):**
   - Cero *hardcoding* de ISINs, cuentas contables específicas, ponderadores fuera de `constants.py` o flujos sintéticos.
   - Cero *mock data* o *fallback functions*: ante falta de un insumo obligatorio, permitir fallos explícitos y diagnósticos (`ValueError` / Filosofía Fail-Fast) en lugar de sustituir silenciosamente el dato faltante.
   - Cero sobreingeniería: mantener código limpio, modular y fácil de mantener, con rutas portables `pathlib.Path(__file__).resolve()` y cero emojis en código o nombres de archivo.
3. **Sincronización de Trazabilidad (`00_Definiciones`):**
   - Si se agrega, renombra o elimina cualquier columna en los builders de `local-dev/market_risk/audit_trace.py`, es obligatorio actualizar `_build_definitions_trace()` en la misma intervención para mantener biyección `1:1`.
   - Todo nombre de pestaña Excel debe respetar el límite de `<= 31` caracteres exigido por `openpyxl`.
4. **Pruebas Exhaustivas y Cero Regresiones:**
   - Ejecutar la suite de regresión histórica en `local-dev/` (`test_engine.py`, `test_junio_2026.py`, `test_regression_marzo_junio.py`), pruebas de casos borde y validación en memoria de `build_audit_traces()` verificando coincidencia exacta entre `(PESTANA_EVIDENCIA, COLUMNA)` en `00_Definiciones` y las columnas reales de las pestañas de evidencia sin desmejorar resultados previos.
5. **Bitácora con Fecha y Hora Exactas (`YYYY-MM-DD HH:MM`):**
   - Registrar siempre cada cambio relevante en la Tabla 1.1 indicando **fecha y hora exactas (`YYYY-MM-DD HH:MM`)**, archivos modificados y propósito/resultado de la intervención.
6. **Autorización Explícita Antes de Productizar o Hacer `git commit`:**
   - Solicitar siempre permiso explícito del usuario **antes** de promover/productizar cambios y **antes** de ejecutar `git commit` (o `git push`).

---

## 2. Arquitectura del Sistema e Inventario de Módulos

### 2.1. Diagrama de Flujo End-to-End

```mermaid
flowchart TD
    subgraph S1["1. Insumos CSV (5 archivos con FECHA_CIERRE YYYYMMDD)"]
        C1["01_cartera_trading_posiciones.csv"]
        C2["02_curva_rendimiento_yields.csv"]
        C3["03_flujos_amortizacion_bonos.csv"]
        C4["04_posiciones_renta_variable.csv"]
        C5["05_posiciones_tipo_cambio_fx.csv"]
    end

    subgraph S2["2. Ingesta, Validacion Fail-Fast y Pricing"]
        LD["local-ui/modules/loaders.py (Carga, cruce FECHA_CIERRE, descarte flujos pasados)"]
        PR["BondCashFlowPricer (Mapeo inverso a 11 vertices y DV01 +1 pb)"]
    end

    subgraph S3["3. Motor Cuantitativo Regulatorio (local-dev/market_risk)"]
        RF["RiskFreeInterestRateEngine (3 escenarios 1.25x, 1.00x, 0.75x)"]
        CS["CreditSpreadRiskEngine (Cat 1-15 cuadratico, Cat 16 suma simple)"]
        EQ["EquityRiskEngine (Filtro PE/Trading, volatilidad 30d, rho +0.40)"]
        FX["FXRiskEngine (Excluye USD/PAB, 30%, rho 0%)"]
        MC["MarketRiskCalculator (Total Capital y RWA = K / coef_capital)"]
    end

    subgraph S4["4. Auditoria y Salidas"]
        AT["audit_trace.py (7 pestanas empezando por 00_Definiciones)"]
        EX["exporters.py + 5_Reportes_Regulatorios.py (BAN17 / BAN18)"]
        UI["Paginas Streamlit 1 a 5 (DQ, Pricing, Calculo, Estres, Descargas)"]
    end

    C1 & C2 & C3 --> LD --> PR
    C4 --> LD
    C5 --> LD
    PR --> RF & CS
    LD --> EQ & FX
    RF & CS & EQ & FX --> MC
    MC --> AT
    MC --> EX
    MC --> UI
    AT --> UI
    AT --> EX
```

### 2.2. Inventario Detallado de Archivos y Símbolos Clave

#### Capa 1: Motor Cuantitativo Puro (`local-dev/market_risk/`)

| Archivo | Símbolos Principales | Responsabilidad | Puntos Críticos de Mantenimiento |
|---|---|---|---|
| `local-dev/market_risk/__init__.py` | Exporta `__all__` | Fachada pública del paquete `market_risk`. | Mantener sincronizado si se añaden nuevas clases o funciones públicas. |
| `local-dev/market_risk/constants.py` | `STANDARD_VERTICES`, `RISK_FREE_WEIGHTS`, `CREDIT_SPREAD_CATEGORY_WEIGHTS`, `EQUITY_CATEGORY_WEIGHTS`, `MIN_CAPITAL_COEFFICIENT`, `CORRELATION_SCENARIO_FACTORS` | Parámetros normativos oficiales del Acuerdo No. 003-2018. | Único lugar autorizado para editar ponderadores o multiplicadores de escenario (`[1.25, 1.00, 0.75]`). Pendiente añadir tabla `SB102`. |
| `local-dev/market_risk/models.py` | `CashFlow`, `VertexSensitivity`, `BondPosition`, `EquityPosition`, `FXPosition`, `CapitalRequirementResult` | Dataclasses fuertemente tipados del dominio. | **Brecha conocida:** `BondPosition` no tiene campo `position_side` (Largo/Corto) ni diccionario de flujos mapeados por vértice. |
| `local-dev/market_risk/cashflow.py` | `CashFlowMapper` | Regla de distribución lineal inversa de un monto o sensibilidad a vértices adyacentes. | Equivalente ligero de mapeo directo; el mapeo con pricing vive en `cashflow_engine.py`. |
| `local-dev/market_risk/cashflow_engine.py` | `YieldCurve`, `BondCashFlowPricer` | Mapeo de flujos (`map_flow_to_vertex`), valor presente con `(1 + r_v + z_i)^(-V)` y DV01 ante `+1 pb` (`0.0001`). | **Brecha conocida:** líneas `113-114` aplican `abs(dv01_rf)`, eliminando el signo financiero (asume solo largos). Si el flujo cae en `rf_rate = yield_curve.vertex_rates.get(v_year, 0.03943)`, revisar para hacer Fail-Fast si falta un vértice. |
| `local-dev/market_risk/engines/risk_free.py` | `RiskFreeInterestRateEngine` | Matriz de correlación inter-vértice exponencial con piso `0.40`, multiplicadores `{1.25, 1.00, 0.75}`, tope `1.0` y selección del escenario máximo. | Calcula sobre `dv01_risk_free` neteado por vértice (`vertex_net_sensitivities[v] += sens.dv01_risk_free`). Soporta signos opuestos en cuanto `BondCashFlowPricer` entregue DV01 con signo. |
| `local-dev/market_risk/engines/credit_spread.py` | `CreditSpreadRiskEngine` | Modelo matricial por categoría `1–15` (correlaciones `0.65`, `0.35`, `0.2275`) y suma simple para categoría `16`; consolidación ortogonal entre categorías y máximo entre escenarios. | **Brecha conocida:** línea `35` usa `kdr = abs(sdr) * weight` incluso para Categorías `1–15`, impidiendo compensación largo/corto; además consolida Cat `16` junto con `1–15` sin exponer por separado el rubro `100220`. |
| `local-dev/market_risk/engines/equity.py` | `EquityRiskEngine` | Exclusión de `Private Equity` o fuera de *Trading Book*; 5 tramos de volatilidad 30d; penalización `+1` categoría si `inactive_days > 6`; agregación con `rho = +0.40`. | **Brecha conocida:** asume todas las posiciones elegibles con mismo signo (`+0.40`). Si hay largos y cortos debe aplicarse `-0.40` (o el signo de $K_i K_j$). |
| `local-dev/market_risk/engines/fx.py` | `FXRiskEngine` | Excluye `USD` y `PAB`; pondera `|Pos_neta| * 0.30`; consolida ortogonalmente (`rho = 0%`). | Opera correctamente asumiendo exposición neta por divisa. |
| `local-dev/market_risk/calculator.py` | `MarketRiskCalculator` | Orquesta los 4 motores, suma linealmente `k_total = k_rf + k_cs + k_eq + k_fx`, calcula `rwa_total = k_total / coef_capital` y construye `CapitalRequirementResult`. | Nótese: redondea `k_rf`, `k_cs`, `k_eq`, `k_fx` y `rwa_total` a 2 decimales a partir de los valores sin redondear (causa la diferencia de `$0.03` descrita en la Sección 3.3). |
| `local-dev/market_risk/audit_trace.py` | `build_audit_traces`, `export_traces_to_disk`, `_build_definitions_trace` | Genera 7 DataFrames ordenados de trazabilidad paso a paso (incluyendo `00_Definiciones`) y exporta `.xlsx` + `.csv` en `local-ui/traces/`. | Cualquier cambio de columnas requiere actualizar `_build_definitions_trace()`. |

#### Capa 2: Interfaz Streamlit e Ingesta (`local-ui/`)

| Archivo | Responsabilidad | Observaciones Clave |
|---|---|---|
| `local-ui/app.py` | Página principal, configuración en sidebar (`Fecha de Corte` con `_ui_analysis_date` y `coef_capital`), enlaces de navegación y resumen ejecutivo. | Mantiene sincronizado `analysis_date` entre páginas evitando reseteo del widget `st.date_input`. |
| `local-ui/modules/session_state.py` | Inicializa `st.session_state` de manera idempotente. | Valor inicial de `analysis_date` es `date(2026, 3, 31)` hasta que se cargan insumos y `validate_cross_file_fecha_cierre` la actualiza. |
| `local-ui/modules/loaders.py` | Lectura flexible de CSV (`;`/`,`, múltiples encodings), normalización ASCII de columnas, validación `FECHA_CIERRE` `YYYYMMDD`, descarte de flujos pasados (`FECHA_FLUJO <= FECHA_CIERRE`), validación numérica estricta en flujos, construcción de dataclasses y llamada a `BondCashFlowPricer`. | Si faltan flujos de algún ISIN en cartera lanza `ValueError` (Fail-Fast). |
| `local-ui/modules/exporters.py` | `generate_ban17_excel`, `generate_ban18_excel`. | **Requiere reconstrucción (`CR-004`):** actualmente tiene invertidos `BA17` y `BA18`, no respeta columnas ni códigos SBP oficiales, y hardcodea `/ 0.08`. |
| `local-ui/pages/1_Carga_y_Validacion.py` | Carga manual o autocarga de `local-ui/insumos/`, muestra alerta `st.warning` cuando se descartan flujos vencidos y conciliación contable G/L vs. Valor de Mercado. | Autocarga por defecto los CSVs del corte `20261031`. |
| `local-ui/pages/2_Pricing_y_Sensibilidades.py` | Inspector por ISIN de la descomposición de flujos a vértices y DV01 celda por celda. | En el parámetro de llamada debe coincidir exactamente con el link de `app.py`. |
| `local-ui/pages/3_Calculo_Riesgo_Mercado.py` | Ejecuta `MarketRiskCalculator.calculate()`, genera trazas (`build_audit_traces` + `export_traces_to_disk`) y despliega las 7 pestañas de auditoría + descarga `.xlsx`. | Renderiza dinámicamente las pestañas en el orden exacto de `traces.items()` (`00_Definiciones` primero). |
| `local-ui/pages/4_Escenarios_de_Estres.py` | Compara los capitales bajo `1.25x`, `1.00x` y `0.75x` para Libre de Riesgo y Credit Spread. | Utiliza directamente `RiskFreeInterestRateEngine` y `CreditSpreadRiskEngine`. |
| `local-ui/pages/5_Reportes_Regulatorios.py` | Descarga de reportes regulatorios y libro completo de trazabilidad. | **Requiere ajuste (`CR-004`):** botones de descarga invertidos respecto a SBP y descarga `BAN18` con extensión `.xls` usando binario `.xlsx` de `openpyxl`. |

---

## 3. Fundamentos Conceptuales, Matemáticos y Preguntas Frecuentes (FAQ)

Esta sección documenta las aclaraciones críticas de negocio y matemática financiera ya validadas con Riesgos y auditoría.

### 3.1. Origen y Evaluación del *Escenario Ganador*

#### Origen Normativo y en Hojas de Riesgos
El concepto proviene del **Anexo Técnico del Acuerdo No. 003-2018 de la SBP** (metodología de sensibilidades estándar basada en Basilea III / FRTB-SA). La norma obliga a recalcular la agregación cuadrática bajo **tres escenarios de estrés de correlación** (`1.25`, `1.00`, `0.75`) para evitar subestimar el riesgo si las correlaciones históricas aumentan en estrés o si una cobertura se rompe.

En las hojas de trabajo oficiales de Riesgos (`working_paper/marzo-2026/2.2 Req de Capital - Bonos.xlsx`), esta lógica aparece explícitamente implementada:
- **Hoja `Sens. Tot. x Vertice` (filas 46 a 49):** evalúa `Escenario 1` (`1.25`), `Escenario 2` (`1`) y `Escenario 3` (`0.75`), aplicando el factor en las matrices de correlación inter-vértices (tope `1`) y en la correlación inter-divisa `Ybc = 0.5 * multiplicador` (`I49:K49`).
- **Hoja `Req Agreg x Dif Rend` (filas 17 a 19 y 25):** evalúa los tres multiplicadores (`J18 = 1.25`, `K18 = 1`, `L18 = 0.75`), calcula el capital por escenario en `J19:L19`, y selecciona el ganador para el rubro `100210` en la celda **`K25`** mediante `=MAX(J19:L19)`.

#### Evaluación Matemática Paso a Paso
Para cada multiplicador $m \in \{1.25,\ 1.00,\ 0.75\}$ (`CORRELATION_SCENARIO_FACTORS`):

1. **Correlaciones estresadas (con tope regulatorio de 1.0):**
   - **Tasa Libre de Riesgo (`risk_free.py`):**
     $$\rho_{ij}^{\text{RF}}(m) = \min\!\left(1.0,\ \max\!\left(\exp\!\left(-0.03 \cdot \frac{|T_i - T_j|}{\min(T_i, T_j)}\right),\ 0.40\right) \cdot m\right)$$
   - **Diferencial de Rendimiento / Credit Spread (`credit_spread.py`):**
     $$\rho_{ij}^{\text{CS}}(m) = \min\!\left(1.0,\ \rho_{ij}^{\text{base}} \cdot m\right), \qquad \rho_{ij}^{\text{base}} = \begin{cases} 0.65 & \text{mismo bono, distinto vértice} \\ 0.35 & \text{distinto bono, mismo vértice} \\ 0.2275 & \text{distinto bono, distinto vértice} \end{cases}$$

2. **Agregación cuadrática por escenario:**
   - En **Libre de Riesgo**, se pondera la sensibilidad neta de cada vértice ($KLR_v = SLRN_v \cdot p_v$) y se agrega:
     $$K_{\text{RF}}(m) = \sqrt{\sum_{i=1}^{11} KLR_i^2 + 2 \sum_{i < j} \rho_{ij}^{\text{RF}}(m)\, KLR_i\, KLR_j}$$
   - En **Credit Spread**, para cada categoría $h \in \{1..15\}$ se calcula:
     $$K_h(m) = \sqrt{\sum_i KDR_i^2 + 2 \sum_{i < j} \rho_{ij}^{\text{CS}}(m)\, KDR_i\, KDR_j}$$
     (y para categoría `16`, suma simple $K_{16} = \sum_i |SDR_i| \cdot p_{16}$), consolidando todas las categorías con correlación inter-categoría cero:
     $$K_{\text{CS}}(m) = \sqrt{\sum_h K_h(m)^2}$$

3. **Regla del Escenario Ganador:**
   $$K_{\text{final}} = \max\!\big(K(1.25\text{x}),\; K(1.00\text{x}),\; K(0.75\text{x})\big)$$
   En portafolios **solo largos** (*long-only*), todos los productos cruzados $K_i K_j$ tienen el mismo signo (son positivos), por lo que multiplicar $\rho_{ij}$ por `1.25` maximiza el radicando y gana siempre `ESCENARIO_1.25X`. En carteras con posiciones largas y cortas ($K_i K_j < 0$), el escenario `0.75X` puede ganar al reducir la compensación.

---

### 3.2. Posiciones Largas vs. Cortas y Comportamiento Actual del Sistema

- **Posición Larga (*Long*, código SBP `1`):** El banco es comprador/tenedor del instrumento. Pierde valor cuando suben las tasas de interés o el *credit spread*; su sensibilidad `DV01` ante un shock de `+1 pb` es **negativa**.
- **Posición Corta (*Short*, código SBP `2`):** El banco es vendedor en corto o asume la pata vendedora/pagadora de un derivado. Gana valor cuando suben las tasas o spreads; su sensibilidad `DV01` ante `+1 pb` es **positiva**.
- **Estado actual del código:** Actualmente el sistema **no detecta** posiciones cortas ni existe columna `POSICION` en los CSVs ni en `models.py`. Además:
  - `BondCashFlowPricer.compute_bond_sensitivities_from_schedule` guarda `abs(dv01_rf)` (`cashflow_engine.py:113-114`).
  - `CreditSpreadRiskEngine` toma `abs(sdr)` (`credit_spread.py:35`).
  - `EquityRiskEngine` aplica correlación `+0.40` asumiendo signo homogéneo (`equity.py:67-68`).
- **Evidencia histórica en papeles de trabajo:** En los tres cortes oficiales disponibles (`marzo-2026`, `junio-2026` y `septiembre-2026`), el `100%` de los registros en `BAN18 - HT - *.xls` presentan `Posición = 1` (Largo), `SB101 = 101` (Bono) y sensibilidades `SLR` exclusivamente negativas. No han existido posiciones cortas ni derivados de dos patas en los cortes reales hasta ahora, pero soportarlas forma parte del plan `CR-002`.

---

### 3.3. Relación entre `CAPITAL_USD` y `RWA_USD` (y Origen de la Diferencia de `$0.03`)

De acuerdo con el Art. 15 del Acuerdo No. 003-2018 (coeficiente mínimo de capital `COEF_CAPITAL = 0.08`):

$$\text{RWA}_{\text{USD}} = \frac{\text{CAPITAL}_{\text{USD}}}{\text{COEF}_{\text{CAPITAL}}} = \frac{\text{CAPITAL}_{\text{USD}}}{0.08} = 12.50 \times \text{CAPITAL}_{\text{USD}}$$

Por lo tanto:
- `CAPITAL_USD / RWA_USD` = **`0.08`** (`8%`).
- `RWA_USD / CAPITAL_USD` = **`12.50`** (multiplicador de apalancamiento regulatorio `1 / 0.08`).

**Nota sobre discrepancia de `$0.03` en totales (`20261031`):**
En `MarketRiskCalculator.calculate()` (`calculator.py:50-61`), `rwa_total` se calcula dividiendo el total **sin redondear** (`k_total = k_rf + k_cs + k_eq + k_fx`) entre `0.08` y luego redondeando (`$1,105,940.23`), mientras que en `exporters.py` (`generate_ban18_excel`) se divide cada componente ya redondeado (`$38,549.89 / 0.08 = $481,873.625 -> $481,873.63` y `$49,925.33 / 0.08 = $624,066.625 -> $624,066.63`), cuya suma da `$1,105,940.26` (`$0.03` de diferencia por redondeo intermedio). Este punto se resuelve en `CR-005`.

---

### 3.4. Por qué se Repiten Valores en Pestañas de Evidencia y Regla de No-Suma

En `03_Libre_Riesgo` y `04_Riesgo_Credit_Spread`, los valores de columnas consolidadas aparecen repetidos en varias filas porque las pestañas utilizan un **diseño de tabla plana desnormalizada** (*flat table*) pensado para filtrar en Excel por escenario, categoría o ISIN sin cruzar hojas:

- En `04_Riesgo_Credit_Spread`, cada fila está al nivel `(ESCENARIO, CATEGORIA_SBP, ISIN, VERTICE_ANO)`. Mientras `DV01_CS` y `KDR_INDIVIDUAL` varían por fila, `CAPITAL_CATEGORIA_Kh` es un **agregado cuadrático no aditivo** a nivel `(ESCENARIO, CATEGORIA_SBP)` y `CAPITAL_CONSOLIDADO_ESCENARIO` es un agregado a nivel `ESCENARIO`. Al proyectar el total de grupo sobre todas sus filas hijas, el monto se repite. Adicionalmente, cuando toda la cartera pertenece a una sola categoría (ej. Cat. `9`), $K_{\text{CS}}(m) = \sqrt{K_9(m)^2} = K_9(m)$, haciendo idénticas ambas columnas en todo el escenario.
- En `03_Libre_Riesgo` ocurre lo mismo: `CAPITAL_CONSOLIDADO_ESCENARIO` y `CAPITAL_FINAL_RF_USD` se repiten a través de los `11` vértices de cada escenario.

**Regla crítica de auditoría:** **Nunca se debe aplicar `SUM()` vertical en Excel** sobre `CAPITAL_CATEGORIA_Kh`, `CAPITAL_CONSOLIDADO_ESCENARIO` ni `CAPITAL_FINAL_RF_USD`.

---

### 3.5. Mapa de las 7 Pestañas de Trazabilidad (`audit_trace.py`)

| # | Pestaña | Filas (Corte `20261031`) | Columnas | Granularidad de Fila | Descripción |
|---|---|---|---|---|---|
| 1 | `00_Definiciones` | `67` | `4` | `(PESTANA_EVIDENCIA, COLUMNA)` | Diccionario completo con descripción funcional y fórmula matemática conceptual de cada columna de las 6 pestañas siguientes. |
| 2 | `01_Flujos_y_Pricing` | `169` | `10` | `(ISIN, FECHA_FLUJO, VERTICE_ASIGNADO_Y)` | Flujos futuros (`FECHA_FLUJO` en `YYYYMMDD`), peso de interpolación inversa, monto mapeado, tasa RF, Z-spread y DV01 por flujo. |
| 3 | `02_Sensibilidades_ISIN` | `4` | `19` | `ISIN` | Matriz de sensibilidades `DV01_RF_{v}Y` por cada uno de los `11` vértices SBP (`0.25Y` a `30.0Y`) más totales `RF` y `CS`. |
| 4 | `03_Libre_Riesgo` | `33` (`3 × 11`) | `9` | `(ESCENARIO, VERTICE_ANO)` | `SLRN` neta por vértice, ponderador SBP, `KLR`, capital consolidado por escenario y capital final ganador (Rubro `100100`). |
| 5 | `04_Riesgo_Credit_Spread` | `93` | `11` | `(ESCENARIO, CATEGORIA_SBP, ISIN, VERTICE_ANO)` | `DV01_CS` activo, ponderador por categoría, `KDR_INDIVIDUAL`, agregado cuadrático `K_h` y consolidado por escenario. |
| 6 | `05_Renta_Variable_y_FX` | `4` | `11` | `(MODULO, IDENTIFICADOR)` | Evaluación de elegibilidad normativa (exclusión de Private Equity / fuera de Trading Book en RV; exclusión `USD`/`PAB` en FX). |
| 7 | `06_Consolidado_SBP` | `5` | `7` | `RUBRO_SBP` | Consolidación final por rubro (`100100`, `100210`, `110000`, `120000`, `TOTAL`), coeficiente, RWA, escenario ganador y `FECHA_CORTE` (`YYYYMMDD`). |

---

## 4. Auditoría Estructural: Código Actual vs. Estándar Oficial SBP (`BA17` y `BA18`)

### 4.1. Dictamen de Validación

1. **Motor matemático (`local-dev/market_risk`):** **CONFORME.** Replica exactamente las fórmulas del Acuerdo No. 003-2018 y concilia al centavo con los papeles de trabajo de Riesgos en `marzo-2026` (`$132,605.85`) y `junio-2026` (`$388,923.16`).
2. **Exportadores actuales (`local-ui/modules/exporters.py` y `pages/5_Reportes_Regulatorios.py`):** **NO CONFORMES** para envío regulatorio directo a la SBP. Presentan **5 brechas estructurales críticas** respecto a los formatos oficiales de referencia (`Estructura_Requerimiento de capital Riesgo de Mercado (BA17 Y BA18).xlsx`, `BAN17 - HT - Mar26.xlsx` y `BAN18 - HT - Mar26.xls`).

### 4.2. Matriz de Brechas Detectadas

| ID Brecha | Aspecto Evaluado | Especificación Oficial SBP (`Estructura` + `BAN17/BAN18 - HT`) | Implementación Actual (`exporters.py` + `5_Reportes_Regulatorios.py`) | Impacto / Severidad |
|---|---|---|---|---|
| **BR-01** | **Inversión de reportes `BA17` vs `BA18`** | `BA17` = Resumen *Activos ponderados por riesgo de mercado* (**5 columnas**); `BA18` = *Auxiliar detallado* (**66 columnas**). | `generate_ban17_excel` exporta detalle de bonos y `generate_ban18_excel` exporta el resumen por rubros (la inversión documental ya fue corregida en `v1.5`; la remediación de código queda pendiente bajo `CR-004`). | **Crítica** (rechazo inmediato en portal SBP). |
| **BR-02** | **Estructura de Resumen (`BA17` oficial)** | Exige **5 columnas**: `Fecha de reporte`, `Código de banco` (`231`), `Tipo de empresa` (`01`, `02`, `03`), `Código de rubro` (`SB100` con atributo `S`, incluyendo **`400000`** para RWA) y `Monto`. | `generate_ban18_excel` exporta **4 columnas no oficiales** (`RUBRO_SBP`, `DESCRIPCION`, `CAPITAL_USD`, `RWA_USD`), omite `400000` agregando fila `TOTAL`, divide fijo entre `0.08` y hardcodea textos (`"Categoría 9"`, `"Acciones Excluidas"`). | **Crítica**. |
| **BR-03** | **Estructura de Auxiliar (`BA18` oficial)** | Exige **66 columnas** (`1` a `66`), con catálogos (`SB101`, `SB105`, `SB69`, `SB102`, calificación), **11 flujos por vértice** (`18–28`), **11 SLR** (`29–39`), **11 SDR** (`40–50`), derivados/opciones (`51–65`), y `Cargo de capital del instrumento` = `0.00` en col. `66` para bonos `101`. | `generate_ban17_excel` exporta solo las ~14 columnas de `df_bonds` + `CAMPO_14`, `CAMPO_15` y `FECHA_REPORTE`; omite ~50 columnas SBP y **repite el capital total consolidado de toda la cartera** en cada fila de bono. | **Crítica**. |
| **BR-04** | **Convención de `Fecha de reporte` / `Fecha de corte`** | Campo 1 de `BA17` y `BA18` debe ser la **fecha de corte del período (`AAAAMMDD`)**. | `generate_ban17_excel` inserta `date.today().strftime("%Y%m%d")` (fecha de ejecución) y `generate_ban18_excel` omite fecha. | **Alta**. |
| **BR-05** | **Formato binario / extensión `.xls` vs `.xlsx`** | Hojas `BAN18 - HT` están en `.xls` y `BAN17 - HT` en `.xlsx` (definir si envío final a SBP es `.xlsx` o texto plano). | `5_Reportes_Regulatorios.py` genera bytes con `openpyxl` (`.xlsx`) pero nombra el archivo como `BAN18 - HT - YYYYMMDD.xls`, causando alerta de formato corrupto/distinto al abrir en Excel. | **Media**. |

### 4.3. Especificación Oficial SBP de Referencia (Tablas para Remediación)

#### Tabla 4.1. Estructura Oficial de `BA17` (5 Columnas) y Plan de Cuentas `SB100`

| Col | Nombre Oficial (`BA17`) | Formato SBP | Observación / Regla de Poblamiento |
|---|---|---|---|
| `1` | `Fecha de reporte` | `AAAAMMDD` | Fecha de corte trimestral sin espacios ni nulos. |
| `2` | `Código de banco` | `Char(3)` | Código asignado por SBP (ej. `231` para Prival Bank, configurable en UI/insumo). |
| `3` | `Tipo de empresa` | `Char(2)` | `'01'` banco individual, `'02'` banco y subsidiarias financieras consolidado, `'03'` grupo bancario consolidado. En `BAN17 - HT - Mar/Jun/Sep26.xlsx` se reportan los 3 bloques. |
| `4` | `Código de rubro` | `Char(6)` | Solo rubros con atributo `'S'` de la tabla `SB100` (no reportar subtotales `'N'`). |
| `5` | `Monto` | `Numérico (2 dec)` | Valor monetario del requerimiento o RWA. |

**Principales rubros reportables (`Atributo = S`) de `SB100` aplicables al alcance actual:**
- `100100`: Renta fija — Por tasa de interés libre de riesgo
- `100210`: Renta fija — Por diferencial de rendimiento — No titularizaciones (Categorías `01` a `15`)
- `100220`: Renta fija — Por diferencial de rendimiento — No titularizaciones otro sector (Categoría `16`)
- `110000`: Renta variable
- `120000`: Tipo de cambio (spot/posiciones netas) *(Nota: las hojas `BAN17 - HT` históricas usan `130400` Forwards sobre divisas; confirmar con Riesgos cuál aplica según operaciones reales)*
- `400000`: **ACTIVOS PONDERADOS POR RIESGO DE MERCADO** (`Suma de capitales / coef_capital`)

#### Tabla 4.2. Estructura Oficial Completa de `BA18` (66 Columnas Exactas)

Fuente: `Estructura_Requerimiento de capital Riesgo de Mercado (BA17 Y BA18).xlsx` (hoja `BA18`) y `BAN18 - HT - Mar26/Jun26/Sep26.xls`.

| N° | Nombre Oficial de Campo (`BA18`) | Formato SBP | Origen / Valor para Bonos (`SB101 = 101`) |
|---|---|---|---|
| `01` | `Fecha de corte` | `AAAAMMDD` | Fecha de corte del período (`analysis_date` en `YYYYMMDD`). |
| `02` | `Cod_banco` | `Char(3)` | Código SBP del banco (ej. `231`, en `Mar26` también `232`/`233` según entidad; en `Jun/Sep26` `231`). Parametrizable. |
| `03` | `Tipo de empresa` | `Char(2)` | `'01'` / `'02'` / `'03'` (en `Jun/Sep26` solo `'01'`; en `Mar26` replicado `'01'`, `'02'`, `'03'`). |
| `04` | `Instrumento financiero` | `Char(3)` | Tabla `SB101` (`'101'` = Bono, `'201'`/`'202'` = Acciones/Fondos, etc.). Falta en CSV 01 actual. |
| `05` | `Tipo de riesgo` | `Char(2)` | Tabla `SB105`: `'01'` para bonos con tasa libre + spread (en `BAN18 - HT` se usa `'01'`). |
| `06` | `Identificador` | `Char(16)` | `ISIN` (orden de prelación: ISIN -> CUSIP -> Ticker). Ya existe en CSV 01. |
| `07` | `Emisor` | `Varchar(60)` | `NOMBRE_EMISOR` homologado por emisor. Ya existe en CSV 01. |
| `08` | `Código de emisor interno` | `Char(6)` | Código de emisor en `AT15` (ej. `024679`, `111357`, `109538`). Falta en CSV 01 actual. |
| `09` | `Tipo Cupón` | `Char(2)` | Catálogo `SB69` (ej. `'01'` = Tasa fija). Falta en CSV 01 actual. |
| `10` | `Posición` | `Char(1)` | `'1'` = Largo/comprador, `'2'` = Corto/vendedor. Falta en CSV 01 actual. |
| `11` | `Calificación en escala internacional` | `Char(2)` | Código numérico SBP de calificación (ej. `'11'` para `BB+`). CSV 01 actual trae texto `BB+`. |
| `12` | `Divisa` | `Char(3)` | Código ISO moneda (ej. `USD`). Ya existe en CSV 01. |
| `13` | `Categorías de diferencial de rendimiento` | `Char(3)` | Catálogo `SB102` (`101–108`, `201–207`, `301`, `'999'`). Hoy CSV 01 trae `1..16` (ver mapeo en Tabla 4.3). |
| `14` | `Categoría otras titularizaciones` | `Char(3)` | Tabla `SB103`; para bonos estándar va `'999'` (No aplica). |
| `15` | `Tramo otras titularizaciones` | `Char(2)` | Tabla `SB104`; para bonos estándar va `'NA'`. |
| `16` | `Valor de mercado` | `Num(2 dec)` | `VALOR_MERCADO` en moneda de origen/USD. Ya existe en CSV 01. |
| `17` | `Tipo de cambio` | `Num(6 dec)` | `'1.00000'` para USD; tasa de conversión oficial para otras divisas. |
| `18` | `Flujo fijo vértice 0.25 años` | `Num(2 dec)` | Suma de flujos mapeados al vértice `0.25Y` del instrumento. Calculable en `BondCashFlowPricer` (falta persistirlo). |
| `19` | `Flujo fijo vértice 0.50 años` | `Num(2 dec)` | Suma de flujos mapeados al vértice `0.50Y`. |
| `20` | `Flujo fijo vértice 1 años` | `Num(2 dec)` | Suma de flujos mapeados al vértice `1.00Y`. |
| `21` | `Flujo fijo vértice 2 años` | `Num(2 dec)` | Suma de flujos mapeados al vértice `2.00Y`. |
| `22` | `Flujo fijo vértice 3 años` | `Num(2 dec)` | Suma de flujos mapeados al vértice `3.00Y`. |
| `23` | `Flujo fijo vértice 4 años` | `Num(2 dec)` | Suma de flujos mapeados al vértice `4.00Y`. |
| `24` | `Flujo fijo vértice 5 años` | `Num(2 dec)` | Suma de flujos mapeados al vértice `5.00Y`. |
| `25` | `Flujo fijo vértice 10 años` | `Num(2 dec)` | Suma de flujos mapeados al vértice `10.00Y`. |
| `26` | `Flujo fijo vértice 15 años` | `Num(2 dec)` | Suma de flujos mapeados al vértice `15.00Y`. |
| `27` | `Flujo fijo vértice 20 años` | `Num(2 dec)` | Suma de flujos mapeados al vértice `20.00Y`. |
| `28` | `Flujo fijo vértice 30 años` | `Num(2 dec)` | Suma de flujos mapeados al vértice `30.00Y`. |
| `29` | `SLR vértice 0.25 años` | `Num(2 dec)` | Sensibilidad DV01 Libre de Riesgo en `0.25Y` **con signo** (negativa en bono largo). |
| `30` | `SLR vértice 0.50 años` | `Num(2 dec)` | Sensibilidad `SLR` en `0.50Y` con signo. |
| `31` | `SLR vértice 1 años` | `Num(2 dec)` | Sensibilidad `SLR` en `1.00Y` con signo. |
| `32` | `SLR vértice 2 años` | `Num(2 dec)` | Sensibilidad `SLR` en `2.00Y` con signo. |
| `33` | `SLR vértice 3 años` | `Num(2 dec)` | Sensibilidad `SLR` en `3.00Y` con signo. |
| `34` | `SLR vértice 4 años` | `Num(2 dec)` | Sensibilidad `SLR` en `4.00Y` con signo. |
| `35` | `SLR vértice 5 años` | `Num(2 dec)` | Sensibilidad `SLR` en `5.00Y` con signo. |
| `36` | `SLR vértice 10 años` | `Num(2 dec)` | Sensibilidad `SLR` en `10.00Y` con signo. |
| `37` | `SLR vértice 15 años` | `Num(2 dec)` | Sensibilidad `SLR` en `15.00Y` con signo. |
| `38` | `SLR vértice 20 años` | `Num(2 dec)` | Sensibilidad `SLR` en `20.00Y` con signo. |
| `39` | `SLR vértice 30 años` | `Num(2 dec)` | Sensibilidad `SLR` en `30.00Y` con signo. |
| `40` | `SDR vértice 0.25 años` | `Num(2 dec)` | Sensibilidad Credit Spread en `0.25Y` con signo. |
| `41` | `SDR vértice 0.50 años` | `Num(2 dec)` | Sensibilidad `SDR` en `0.50Y` con signo. |
| `42` | `SDR vértice 1 años` | `Num(2 dec)` | Sensibilidad `SDR` en `1.00Y` con signo. |
| `43` | `SDR vértice 2 años` | `Num(2 dec)` | Sensibilidad `SDR` en `2.00Y` con signo. |
| `44` | `SDR vértice 3 años` | `Num(2 dec)` | Sensibilidad `SDR` en `3.00Y` con signo. |
| `45` | `SDR vértice 4 años` | `Num(2 dec)` | Sensibilidad `SDR` en `4.00Y` con signo. |
| `46` | `SDR vértice 5 años` | `Num(2 dec)` | Sensibilidad `SDR` en `5.00Y` con signo. |
| `47` | `SDR vértice 10 años` | `Num(2 dec)` | Sensibilidad `SDR` en `10.00Y` con signo. |
| `48` | `SDR vértice 15 años` | `Num(2 dec)` | Sensibilidad `SDR` en `15.00Y` con signo. |
| `49` | `SDR vértice 20 años` | `Num(2 dec)` | Sensibilidad `SDR` en `20.00Y` con signo. |
| `50` | `SDR vértice 30 años` | `Num(2 dec)` | Sensibilidad `SDR` en `30.00Y` con signo. |
| `51` | `Indicador de riesgo` | `Num(4 dec)` | Para bonos `'0.00'`; en renta variable (`201`/`202`), volatilidad 30d. |
| `52` | `Corrección por liquidez` | `Char(2)` | Para bonos `'NA'`; en renta variable, `'01'`/`'02'` según días inactivos > 6. |
| `53` | `Subyacente` | `Varchar(60)` | `'NA'` para instrumentos no derivados. |
| `54` | `Identificador subyacente` | `Char(16)` | `'NA'` para instrumentos no derivados. |
| `55` | `Nominal del contrato` | `Num(2 dec)` | `VALOR_NOMINAL` del bono. Ya existe en CSV 01. |
| `56` | `Duración modificada` | `Num(2 dec)` | `'0.00'` para bonos `101` (aplica a forwards sobre bonos `301`). |
| `57` | `Precio forward subyacente` | `Num(6 dec)` | `'0.00'` si no aplica (`SB101` distinto de `301`). |
| `58` | `Plazo de tasa subyacente` | `Num(2 dec)` | `'0.00'` si no aplica (`SB101` distinto de `302`). |
| `59` | `Factor de descuento` | `Num(6 dec)` | `'0.000000'` si no aplica (solo `301–304`). |
| `60` | `Sensibilidad Delta` | `Num(4 dec)` | `'0.0000'` para bonos `101` (aplica a `301–304` y `501–504`). |
| `61` | `Dirección del riesgo` | `Char(2)` | `'NA'` para bonos `101` (aplica a `304`, `402`). |
| `62` | `Valor de mercado del subyacente` | `Num(2 dec)` | `'0'` si no aplica (solo `501–503`). |
| `63` | `Valor crítico del subyacente` | `Num(2 dec)` | `'0.00'` si no aplica (solo `501–503`). |
| `64` | `Valor de la opción` | `Num(2 dec)` | `'0.00'` si no aplica (solo `501–504`). |
| `65` | `Valor de la opción prima` | `Num(2 dec)` | `'0.00'` si no aplica (solo `501–504`). |
| `66` | `Cargo de capital del instrumento` | `Num(2 dec)` | **`0.0`** para bonos `101`; obligatorio únicamente para `201`, `202`, `301–304`, `402` (FX) y `501–504`. |

#### Tabla 4.3. Mapeo de Categorías `1–16` (`constants.py`) a Catálogo `SB102` y Catálogos `SB101` / `SB105`

| Categoría Interna (`constants.py`) | Código `SB102` Oficial (`BA18` Col 13) | Ponderador `p_h` | Descripción Oficial `SB102` | Rubro `SB100` en `BA17` |
|---|---|---|---|---|
| `1` | `101` | `0.005` | IG — Emisores soberanos, bancos centrales y multilaterales | `100210` |
| `2` | `102` | `0.010` | IG — Administración pública y empresas no financieras sector público | `100210` |
| `3` | `103` | `0.050` | IG — Financiero | `100210` |
| `4` | `104` | `0.030` | IG — Materiales básicos, energía, industriales | `100210` |
| `5` | `105` | `0.030` | IG — Bienes de consumo, servicios, transporte | `100210` |
| `6` | `106` | `0.020` | IG — Tecnología, comunicaciones | `100210` |
| `7` | `107` | `0.015` | IG — Salud, servicios públicos | `100210` |
| `8` | `108` | `0.040` | IG — Bonos garantizados (*Covered Bonds*) | `100210` |
| `9` | `201` | `0.030` | HY / NR — Emisores soberanos, bancos centrales y multilaterales (Panamá BB+) | `100210` |
| `10` | `202` | `0.040` | HY / NR — Administración pública y empresas sector público | `100210` |
| `11` | `203` | `0.120` | HY / NR — Financiero | `100210` |
| `12` | `204` | `0.070` | HY / NR — Materiales básicos, energía, industriales | `100210` |
| `13` | `205` | `0.085` | HY / NR — Bienes de consumo, servicios, transporte | `100210` |
| `14` | `206` | `0.055` | HY / NR — Tecnología, comunicaciones | `100210` |
| `15` | `207` | `0.050` | HY / NR — Salud, servicios públicos | `100210` |
| `16` | `301` | `0.120` | Otros sectores (agregación por suma simple sin diversificación) | **`100220`** |

- **`SB101` (Tipos de instrumentos sujetos al cálculo de capital por riesgo de mercado — fuente: `Estructura_Requerimiento...xlsx!SB101` y `BAN18 - HT - Sep26.xls!tablas` Imagen 1):**
  `101` Renta fija - bono, `102` Renta fija - titulizaciones con correlación, `103` Renta fija - otras titulizaciones, `201` Renta variable - acciones, `202` Renta variable - fondo de inversión, `301` Forward sobre bonos, `302` Forward sobre tasas de interés (FRA), `303` Forward sobre acciones, `304` Forward sobre divisas, `401` Swaps de tipos de interés, `402` Swaps de divisas, `501` Opción sobre acciones (o índices de acciones), `502` Opción sobre divisas, `503` Opción sobre bonos, `504` Opciones sobre tasas de interés (caps, floors y similares), `999` Otros títulos.
- **`SB69` (Tipos de cupón — fuente: `BAN18 - HT - Sep26.xls!tablas` filas `58–68` y formato `Char(2)` observado en `BA18`; ausente como pestaña propia en `Estructura_Requerimiento...xlsx`):**
  `01` (`1`) Fixed (Fijo), `02` (`2`) Floating (Flotante), `03` (`3`) Zero Coupon (cero cupón), `04` (`4`) Step (escalonado), `05` (`5`) Index Linked (referenciado a un índice), `10` (`10`) Basked Priced (referenciado a una canasta de activos), `11` (`11`) Currency Linked (referenciado a una moneda), `99` (`99`) Otro, `NA` No Aplica.
- **`SB105` (Tipos de riesgo — fuente: `Estructura_Requerimiento...xlsx!SB105` y `BAN18 - HT - Sep26.xls!tablas` Imagen 5):** `01` Riesgo de tasa de interés libre de riesgo y diferencial de rendimiento, `02` Riesgo de tasa de interés libre de riesgo, `03` Riesgo de renta variable, `04` Riesgo de tipo de cambio.

---

## 5. Plan de Mejoras — Controles de Cambio Planificados (`CR-001` a `CR-006`)

Cada control de cambio abajo define exactamente qué se requiere para implementar las mejoras manteniendo cero *hardcoding* y filosofía Fail-Fast.

### `CR-001` — Extensión del Contrato CSV y Parametrización Institucional

- **Prioridad:** Alta (bloqueante para `CR-002` y `CR-004`).
- **Estado:** **Pendiente de definición funcional por Riesgos** *(los 7 puntos detallados abajo están documentados como mejoras planificadas a la espera de insumos/reglas oficiales de Riesgos; no implementar con valores hardcoded ni fallbacks).*
- **Definiciones Pendientes de Riesgos (Planificadas antes de codificar):**

| # | Campo / Parámetro | Formato / Catálogo SBP | Brecha Actual | Definición Pendiente por Riesgos |
|---|---|---|---|---|
| `1` | `POSICION` | `Char(1)` (`1` Largo/comprador, `2` Corto/vendedor) | No existe en `01_cartera_trading_posiciones.csv`. | Definir regla de extracción desde fuente (incluyendo criterio para instrumentos de dos patas si aplican). |
| `2` | `CODIGO_EMISOR_INTERNO` | `Char(6)` (según `AT15`) | No existe en `01_cartera_trading_posiciones.csv`. | Definir fuente oficial (`AT15` / maestro de emisores) y regla de consistencia temporal por emisor. |
| `3` | `SB101` / `SB69` (`Instrumento financiero` y `Tipo Cupón`) | `SB101` (`Char(3)`, ej. `101`) / `SB69` (`Char(2)`, ej. `01`, `NA`) | No existen en `01_cartera_trading_posiciones.csv`. | Confirmar mapeo desde productos/tasas internas hacia `SB101` (`101`–`999`) y `SB69` (`01`–`11`, `99`, `NA`) y nombres de columna en CSV. |
| `4` | **Calificación numérica** (`Calificación en escala internacional`) | `Char(2)` (ej. `'11'` para `BB+`, `'NC'` si no calificado) | CSV `01` actual trae texto (`BB+`). | Suministrar tabla oficial completa SBP (`SB25`) de equivalencias texto -> código numérico (o entregar ya el código numérico en CSV, aplicando la calificación más conservadora). |
| `5` | `Cod_banco` | `Char(3)` (ej. `231`) | No parametrizado en UI ni CSV. | Definir código por defecto institucional (`231`) y si puede variar por posición/entidad consolidada (ej. `232`/`233` vistos en `Mar26` vs. solo `231` en `Jun/Sep26`). |
| `6` | `Tipo de empresa` | `Char(2)` (`01` Individual, `02` Financiero cons., `03` Grupo bancario) | No parametrizado en UI ni CSV. | Confirmar regla de emisión: si `BA17` siempre replica `01`, `02` y `03`, y si `BA18` emite solo `01` (como en `Jun/Sep26`) o los 3 bloques (como en `Mar26`). |
| `7` | **Rubro FX** (`SB100` en `BA17`) | `Char(6)` (`120000` vs. `130400`) | Ambigüedad entre spot/neto (`120000`) y `BAN17 - HT` (`130400`). | Confirmar si FX sin derivados debe mapearse a `120000` (*Tipo de cambio*), a `130400` (*Forwards sobre divisas* como en `BAN17 - HT`), o si ambos coexisten según origen. |

- **Dependencia operativa adicional confirmada contra manual SBP:** Uso obligatorio de **fecha de corte (`analysis_date` en `AAAAMMDD`)** en el campo 1 de `BA17` y `BA18`.
- **Preguntas Concretas para Analista de Riesgos (para cerrar `CR-001`):**
  1. **`POSICION` (`1` Largo / `2` Corto):** ¿De qué campo o regla del sistema fuente debemos obtener si una posición es larga (`1`) o corta (`2`), y vendrá como columna en el CSV `01_cartera_trading_posiciones`?
  2. **`CODIGO_EMISOR_INTERNO` (`Char(6)`):** ¿Cuál es la fuente oficial (ej. catálogo `AT15`) para obtener el código interno único de cada emisor y si vendrá incluido en el CSV `01`?
  3. **`SB101` y `SB69` (Tipo de instrumento y Tipo de cupón):** ¿Vendrán ya mapeados en el CSV `01` con los códigos SBP (`101`, `01`, etc.), o qué regla/campo interno debemos usar para mapearlos?
  4. **Calificación numérica (`SB25`):** ¿Nos pueden compartir la tabla oficial SBP de equivalencias (texto `AAA`, `BB+`, etc. → código numérico `Char(2)` / `'NC'`), o el CSV `01` traerá directamente el código numérico?
  5. **`Cod_banco`:** ¿El reporte debe generarse siempre con código `231`, o puede variar por entidad/posición (como `232`/`233` en Marzo 2026)?
  6. **`Tipo de empresa` (`01`, `02`, `03`):** ¿`BA17` debe replicar siempre los 3 tipos (`01`, `02`, `03`), y `BA18` debe emitirse solo como `01` (como en Jun/Sep 2026) o también con los 3 (como en Mar 2026)?
  7. **Rubro FX (`SB100` en `BA17`):** Cuando haya posiciones en divisas sin derivados, ¿deben reportarse en el rubro `120000` (*Tipo de cambio*), en `130400` (*Forwards sobre divisas* como en los `BAN17 - HT`), o en cuál según el caso?
- **Archivos impactados:** `local-ui/modules/loaders.py`, `local-ui/modules/session_state.py`, `local-ui/app.py`, `local-ui/pages/1_Carga_y_Validacion.py`, `local-ui/insumos/*.csv`.
- **Especificación Técnica:** Validar en `load_bonds_csv()` con `ValueError` explícito (Fail-Fast, sin fallbacks) que `POSICION` sea `'1'` o `'2'`, `CODIGO_EMISOR_INTERNO` no sea nulo, los códigos pertenezcan a los catálogos oficiales `SB101`/`SB69` y la calificación esté en el catálogo SBP. Exponer en sidebar de `app.py` controles para `Código de Banco` y `Tipos de Empresa` a exportar.
- **Criterios de Aceptación:** Cualquier CSV sin `POSICION`, `CODIGO_EMISOR_INTERNO`, `SB101`, `SB69` o calificación válida debe fallar inmediatamente en la carga con mensaje diagnóstico claro.

---

### `CR-002` — Soporte Completo de Posiciones Largas (`1`) y Cortas (`2`) y Persistencia de Flujos Mapeados

- **Prioridad:** Alta.
- **Archivos impactados:** `local-dev/market_risk/models.py`, `local-dev/market_risk/cashflow_engine.py`, `local-dev/market_risk/engines/credit_spread.py`, `local-dev/market_risk/engines/equity.py`, `local-dev/market_risk/audit_trace.py`, `local-ui/modules/loaders.py`.
- **Especificación Técnica:**
  1. En `models.py`: añadir `position_side: int = 1` (`1` = Largo -> multiplicador `+1`, `2` = Corto -> multiplicador `-1`) y ampliar `VertexSensitivity` con `mapped_flow_amount: float = 0.0` (requerido para poblar las columnas `18–28` de `BA18`).
  2. En `cashflow_engine.py`: eliminar `abs(dv01_rf)` en líneas `113–114`. Para flujos futuros de un bono largo (`sign_factor = +1`), el flujo neto descontado ante `+1 pb` ya arroja `dv01_rf < 0`; para un bono corto (`position_side == 2`, `sign_factor = -1`), aplicar el signo invertido de modo que `dv01_rf > 0`. Guardar también `mapped_flow_amount` con su signo en cada vértice.
  3. En `credit_spread.py`: en Categorías `1–15`, mantener el **signo** de `kdr = sdr * weight` (no `abs(sdr)`) al evaluar la suma cuadrada y los productos cruzados $2 \rho_{ij} k_i k_j$; en Categoría `16`, mantener `sum(abs(kdr))`.
  4. En `equity.py`: considerar el signo de cada posición `k_i` (`+1` largo, `-1` corto) y aplicar la regla SBP para posiciones opuestas en agregación cuadrática.
  5. En `audit_trace.py`: incluir `POSICION` y conservar signos reales en `02_Sensibilidades_ISIN`, `03_Libre_Riesgo` y `04_Riesgo_Credit_Spread`, actualizando `00_Definiciones`.
- **Criterios de Aceptación:** Con `POSICION = 1` en todos los bonos, los totales de Capital y RWA para `marzo-2026`, `junio-2026` y `20261031` deben permanecer **idénticos al centavo** respecto a la versión `v1.3`. Con un portafolio largo+corto balanceado, `DV01` neto debe compensarse y el escenario `0.75X` debe poder ganar según corresponda.

---

### `CR-003` — Mapeo Oficial `SB102` y Separación de Rubro `100220` (Categoría 16)

- **Prioridad:** Media.
- **Archivos impactados:** `local-dev/market_risk/constants.py`, `local-dev/market_risk/models.py`, `local-dev/market_risk/engines/credit_spread.py`, `local-dev/market_risk/calculator.py`, `local-dev/market_risk/audit_trace.py`.
- **Especificación Técnica:**
  1. Añadir en `constants.py` el diccionario `CREDIT_SPREAD_SB102_MAP: Dict[int, str]` según la Tabla 4.3 (`1 -> "101"`, ..., `9 -> "201"`, ..., `16 -> "301"`).
  2. En `CapitalRequirementResult` y `CreditSpreadRiskEngine`, exponer el desglose entre **No titularizaciones Cat `1–15` (`100210`)** y **Categoría `16` (`100220`)** sin perder el agregado `credit_spread_capital` cuando apliquen ambas.
- **Criterios de Aceptación:** Si ingresa un bono con `CATEGORIA_RIESGO_SBP = 16`, `BA18` debe reportar `301` en col. `13` y `BA17` debe asignar su requerimiento en el rubro `100220` (no dentro de `100210`).

---

### `CR-004` — Reconstrucción de Exportadores Oficiales `BA17` (5 Cols) y `BA18` (66 Cols) y Corrección de Inversión

- **Prioridad:** Crítica.
- **Archivos impactados:** `local-ui/modules/exporters.py`, `local-ui/pages/5_Reportes_Regulatorios.py`, `antigravity_knows/BAN17_y_BAN18_Reportes_Regulatorios.md`, `BA17_BA18/README.md`.
- **Especificación Técnica:**
  1. **Corregir inversión de funciones y nombres:**
     - `generate_ba17_excel(...)` -> Genera el **Resumen por rubros `SB100`** exactamente con las **5 columnas** de `Estructura!BA17`: `Fecha de reporte` (fecha de corte `YYYYMMDD`), `Código de banco`, `Tipo de empresa`, `Código de rubro`, `Monto` (incluyendo `100100`, `100210`, `100220` si `> 0`, `110000`, `120000`/`130400`, y `400000` para RWA; repetido por cada `Tipo de empresa` configurado).
     - `generate_ba18_excel(...)` -> Genera el **Auxiliar detallado** exactamente con las **66 columnas** de `Estructura!BA18` (`01` a `66` en Tabla 4.2), poblando para cada instrumento los flujos mapeados en cols. `18–28`, `SLR` con signo en cols. `29–39`, `SDR` con signo en cols. `40–50`, `Nominal del contrato` en col. `55` y `Cargo de capital del instrumento = 0.00` en col. `66` para bonos `101` (nunca duplicando el capital total de cartera por bono).
  2. **Alineación de formato/extensión y MIME:** Generar `.xlsx` real para ambos archivos en `5_Reportes_Regulatorios.py` (`mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"`), salvo que Riesgos solicite expresamente `.xls` binario clásico o archivo plano delimitado para carga al portal SBP.
  3. **Saneamiento documental:** Corregir las referencias invertidas en `BAN17_y_BAN18_Reportes_Regulatorios.md` y `README.md`.
- **Criterios de Aceptación:** Los encabezados y estructura de columnas de `BA17` (`5` cols) y `BA18` (`66` cols) deben coincidir en nombre, orden y tipos de formato contra `BAN17 - HT - Sep26.xlsx` y `BAN18 - HT - Sep26.xls`.

---

### `CR-005` — Consistencia de Redondeo de `RWA` y Uso Dinámico de `coef_capital`

- **Prioridad:** Media.
- **Archivos impactados:** `local-dev/market_risk/calculator.py`, `local-dev/market_risk/audit_trace.py`, `local-ui/modules/exporters.py`.
- **Especificación Técnica:**
  1. Eliminar cualquier división estática por `0.08` en `exporters.py`; usar siempre `coef_capital` de sesión.
  2. Definir un criterio único de redondeo en `BA17` (`400000`) y `06_Consolidado_SBP` de manera que la suma de capitales reportados dividida entre `coef_capital` cuadre exactamente sin brechas de `$0.03` (calculando el total a partir de los rubros consolidados exactos y documentando el redondeo final a 2 decimales, o usando la fórmula equivalente al Excel `=SUM(E3:E6)/coef_capital`).
- **Criterios de Aceptación:** Validar que `(Sum Capital_i) / coef_capital` y `RWA Total` coincidan sin discrepancias inesperadas al variar `coef_capital` (ej. `0.08`, `0.10`).

---

### `CR-006` — Ampliación de la Suite de Pruebas (Regresión, Estructura BA17/BA18, Cortos y Biyección `00_Definiciones`)

- **Prioridad:** Alta.
- **Archivos impactados:** `local-dev/test_regression_marzo_junio.py` (o nuevo `test_ba17_ba18_compliance.py`).
- **Especificación Técnica:**
  1. Incorporar el corte `working_paper/septiembre-2026/` a la regresión multi-corte (`marzo` + `junio` + `septiembre`).
  2. Añadir prueba automatizada de paridad de esquema: validar `5` columnas exactas para `BA17`, `66` columnas exactas para `BA18`, y verificar celda a celda los vértices `18–28`, `29–39` (`SLR`) y `40–50` (`SDR`) contra `BAN18 - HT - *.xls`.
  3. Añadir prueba unitaria de portafolio mixto (**1 bono largo + 1 bono corto**) verificando compensación parcial de DV01 y el cambio de escenario ganador a `0.75X` cuando corresponda.
  4. Añadir prueba automatizada de biyección `1:1` entre `traces["00_Definiciones"]` y todas las columnas reales de `01`..`06`.

---

## 6. Manual Operativo de Mantenimiento, Pruebas y Troubleshooting

### 6.1. Comandos Estándar de Ejecución y Verificación

Ejecutar desde la raíz `BA17_BA18/`:

```powershell
# 1. Ejecutar pruebas de regresión matemática histórica (Marzo y Junio 2026)
Set-Location local-dev
python test_engine.py
python test_junio_2026.py
python test_regression_marzo_junio.py

# 2. Verificar biyección 00_Definiciones + traza completa en memoria sobre insumos/ (sin ensuciar traces/)
Set-Location ..
python -c "
import sys, re
from pathlib import Path
sys.path.insert(0, str(Path('local-dev').resolve()))
sys.path.insert(0, str(Path('local-ui').resolve()))
from modules.loaders import load_bonds_csv, load_yields_csv, load_flows_csv, load_equities_csv, load_fx_csv, compute_portfolio_sensitivities
from market_risk import MarketRiskCalculator, build_audit_traces

ins = Path('local-ui/insumos')
_, yc = load_yields_csv(open(ins / '02_curva_rendimiento_yields.csv', 'rb'))
df_flows = load_flows_csv(open(ins / '03_flujos_amortizacion_bonos.csv', 'rb'))
df_bonds, bonds = load_bonds_csv(open(ins / '01_cartera_trading_posiciones.csv', 'rb'))
bonds = compute_portfolio_sensitivities(bonds, df_bonds, df_flows, yc)
_, eq = load_equities_csv(open(ins / '04_posiciones_renta_variable.csv', 'rb'))
_, fx = load_fx_csv(open(ins / '05_posiciones_tipo_cambio_fx.csv', 'rb'))
res = MarketRiskCalculator().calculate(bonds=bonds, equities=eq, fx_exposures=fx, coef_capital=0.08)
traces = build_audit_traces(bonds, df_bonds, df_flows, yc, eq, fx, res, 0.08, yc.analysis_date)
df_def = traces['00_Definiciones']
def_pairs = set(zip(df_def['PESTANA_EVIDENCIA'], df_def['COLUMNA']))
actual_pairs = {(s, c) for s, df in traces.items() if s != '00_Definiciones' for c in df.columns}
assert def_pairs == actual_pairs and len(df_def) == len(actual_pairs)
print('VERIFICACION OK:', len(actual_pairs), 'columnas cubiertas | Total Capital =', res.total_capital_requirement)
"

# 3. Levantar UI Streamlit localmente
Set-Location local-ui
$env:PYTHONPATH = "$(Resolve-Path ..\local-dev);$(Resolve-Path .);$env:PYTHONPATH"
python -m streamlit run app.py --server.port=8501 --server.headless=true
```

### 6.2. Guía Rápida de Troubleshooting

| Síntoma / Error Observado | Causa Raíz | Solución |
|---|---|---|
| `FILOSOFÍA FAIL-FAST: Falta la columna obligatoria 'FECHA_CIERRE'` | El CSV exportado por Riesgos omitió la columna `FECHA_CIERRE` o tiene múltiples fechas mezcladas. | Agregar columna `FECHA_CIERRE` en formato `YYYYMMDD` (8 dígitos) consistente en los 5 CSVs. |
| `Inconsistencia de FECHA_CIERRE entre insumos` | Uno de los 5 archivos tiene un corte distinto (ej. `20260930` vs `20261031`). | Alinear todos los archivos al mismo cierre antes de calcular. |
| Aviso amarillo en Página 1: `Se detectaron N flujo(s) con fecha pasada o igual al cierre` | El archivo `03_flujos_amortizacion_bonos.csv` incluye cupones vencidos (`FECHA_FLUJO <= FECHA_CIERRE`). | Informativo: el loader ya los descarta antes de valorarlos, pero se recomienda limpiar el cronograma fuente en Riesgos. |
| `Formato numérico inválido en 'MONTO_FLUJO' (comas de miles o '-')` | El CSV trae números formateados como `"2,203.42"` o guiones `"-"` en lugar de numérico limpio. | Exportar números en formato estándar sin separadores de miles (`2203.42`) ni caracteres especiales. |
| `No se encontraron flujos de efectivo para los siguientes ISIN` | Existe un bono en `01` sin sus cupones futuros en `03` (o todos sus flujos estaban vencidos). | Completar los flujos reales futuros del ISIN en `03_flujos_amortizacion_bonos.csv`. No crear fallbacks. |
| Error `Missing in 00_Definiciones` al verificar trazas | Se agregó o renombró una columna en `audit_trace.py` sin reflejarla en `_build_definitions_trace()`. | Registrar la nueva columna en `_build_definitions_trace()` con su descripción y fórmula matemática. |
| Los valores totales de `03_Libre_Riesgo` o `04_Riesgo_Credit_Spread` se multiplican al sumar la columna en Excel | Las columnas agregadas (`CAPITAL_CATEGORIA_Kh`, `CAPITAL_CONSOLIDADO_ESCENARIO`, `CAPITAL_FINAL_RF_USD`) están repetidas por desnormalización. | No usar `SUM()` vertical en Excel; leer el valor único por grupo `(ESCENARIO, CATEGORIA_SBP)` o tomar la pestaña `06_Consolidado_SBP`. |
| Excel muestra advertencia de extensión al abrir `BAN18 - HT - YYYYMMDD.xls` | `exporters.py` genera binario `.xlsx` (`openpyxl`) pero la página 5 lo nombra `.xls`. | Cambiar extensión a `.xlsx` (ver `CR-004`). |
