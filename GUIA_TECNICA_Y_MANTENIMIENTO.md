# Guía Técnica y Mantenimiento: BA17 / BA18 (Acuerdo No. 003-2018 SBP)

| Atributo | Valor |
|---|---|
| **Sistema** | Motor Cuantitativo de Riesgo de Mercado y UI Streamlit (`BA17_BA18`) |
| **Versión** | `v1.0` (`2026-11-27 11:56`) |
| **Marco Normativo** | Acuerdo No. 003-2018 de la SBP (compilado con Acuerdo No. 06-2019 y Guía Técnica) |
| **Ubicación** | `ba17-ba18-market-risk/` (`local-dev/`, `local-ui/`, `sandbox/`) |

---

## 1. Arquitectura e Inventario de Módulos

### Capa 1: Motor Cuantitativo (`local-dev/market_risk/`)

| Archivo | Símbolos Principales | Responsabilidad |
|---|---|---|
| `constants.py` | `STANDARD_VERTICES`, `RISK_FREE_WEIGHTS`, `CREDIT_SPREAD_CATEGORY_WEIGHTS`, `EQUITY_CATEGORY_WEIGHTS`, `MIN_CAPITAL_COEFFICIENT`, `CORRELATION_SCENARIO_FACTORS`, `CREDIT_SPREAD_SB102_MAP`, `SB100_TO_SB101`, `VALID_SB101_CODES`, `VALID_SB69_CODES`, `VALID_SB105_CODES` | Parámetros normativos oficiales y catálogos regulatorios SBP. |
| `models.py` | `CashFlow`, `VertexSensitivity`, `BondPosition`, `EquityPosition`, `FXPosition`, `CapitalRequirementResult` | Dataclasses fuertemente tipados del dominio. |
| `cashflow.py` | `CashFlowMapper` | Distribución lineal inversa de flujos entre vértices adyacentes. |
| `cashflow_engine.py` | `YieldCurve`, `BondCashFlowPricer` | Mapeo de flujos a los 11 vértices, descuento con `(1 + r_v + z_i)^(-V)` y DV01 ante shock `+1 pb` (`0.0001`). |
| `engines/risk_free.py` | `RiskFreeInterestRateEngine` | Matriz de correlación exponencial inter-vértice (piso `0.40`), escenarios `1.25x`, `1.00x`, `0.75x` (tope `1.0`) y selección del máximo. |
| `engines/credit_spread.py` | `CreditSpreadRiskEngine` | Modelo matricial por categoría `1-15` (`0.65`, `0.35`, `0.2275`) y suma simple en categoría `16`; consolidación ortogonal entre categorías. |
| `engines/equity.py` | `EquityRiskEngine` | Exclusión de `Private Equity` / fuera de Trading Book, 5 tramos de volatilidad 30d, penalización `+1` tramo si `inactive_days > 6`, correlación `0.40`. |
| `engines/fx.py` | `FXRiskEngine` | Excluye `USD` y `PAB`, pondera `|Pos_neta| * 0.30` y consolida ortogonalmente (`rho = 0%`). |
| `calculator.py` | `MarketRiskCalculator` | Orquesta los 4 motores, suma `k_total = k_rf + k_cs + k_eq + k_fx` y calcula `RWA = k_total / coef_capital`. |
| `audit_trace.py` | `build_audit_traces`, `export_traces_to_disk`, `_build_definitions_trace` | Genera 7 DataFrames de trazabilidad (comenzando por `00_Definiciones`, 67 columnas documentadas en biyección 1:1). |

### Capa 2: Interfaz Streamlit e Ingesta (`local-ui/`) y Sandbox (`sandbox/`)

| Archivo | Responsabilidad |
|---|---|
| `local-ui/app.py` | Página principal, configuración en sidebar (`Fecha de Corte` y `coef_capital`) y navegación. |
| `local-ui/modules/session_state.py` | Inicialización idempotente de `st.session_state`. |
| `local-ui/modules/loaders.py` | Lectura CSV, normalización de encabezados, validación `FECHA_CIERRE` (`YYYYMMDD`), descarte de flujos vencidos (`FECHA_FLUJO <= FECHA_CIERRE`), validación numérica estricta (*Fail-Fast*) y llamado a `BondCashFlowPricer`. |
| `local-ui/modules/exporters.py` | `generate_ba17_excel` (Resumen `5` columnas `SB100`) y `generate_ba18_excel` (Auxiliar `66` columnas con resolución normativa `SB100 -> SB101`). |
| `local-ui/pages/1_Carga_y_Validacion.py` | Carga manual/automática de `local-ui/insumos/`, alertas de flujos vencidos y conciliación contable G/L vs. Mercado. |
| `local-ui/pages/2_Pricing_y_Sensibilidades.py` | Inspector por ISIN de flujos mapeados a vértices y DV01. |
| `local-ui/pages/3_Calculo_Riesgo_Mercado.py` | Ejecución consolidada, despliegue de las 7 pestañas de auditoría y exportación a `local-ui/traces/`. |
| `local-ui/pages/4_Escenarios_de_Estres.py` | Comparativa de escenarios `1.25x`, `1.00x` y `0.75x`. |
| `local-ui/pages/5_Reportes_Regulatorios.py` | Parametrización institucional y descarga `.xlsx` de `BAN17`, `BAN18` y trazabilidad completa. |
| `sandbox/explorar_calculadora.py` | Script interactivo por bloques (`# %%`) para probar carga, motores, cálculo consolidado, trazas y exportadores sin UI. |

---

## 2. Fundamentos Matemáticos (Acuerdo No. 003-2018 SBP)

1. **Correlaciones estresadas** para $m \in \{1.25,\ 1.00,\ 0.75\}$:
   - **Tasa Libre de Riesgo (`risk_free.py`):**
     $$\rho_{ij}^{\text{RF}}(m) = \min\!\left(1.0,\ \max\!\left(\exp\!\left(-0.03 \cdot \frac{|T_i - T_j|}{\min(T_i, T_j)}\right),\ 0.40\right) \cdot m\right)$$
   - **Diferencial de Rendimiento (`credit_spread.py`):**
     $$\rho_{ij}^{\text{CS}}(m) = \min\!\left(1.0,\ \rho_{ij}^{\text{base}} \cdot m\right), \qquad \rho_{ij}^{\text{base}} = \begin{cases} 0.65 & \text{mismo bono, distinto vértice} \\ 0.35 & \text{distinto bono, mismo vértice} \\ 0.2275 & \text{distinto bono, distinto vértice} \end{cases}$$

2. **Agregación cuadrática y escenario ganador:**
   $$K_{\text{RF}}(m) = \sqrt{\sum_{i=1}^{11} KLR_i^2 + 2 \sum_{i < j} \rho_{ij}^{\text{RF}}(m)\, KLR_i\, KLR_j}, \qquad K_{\text{CS}}(m) = \sqrt{\sum_{h=1}^{16} K_h(m)^2}$$
   $$K_{\text{final}} = \max\!\big(K(1.25\text{x}),\; K(1.00\text{x}),\; K(0.75\text{x})\big)$$

3. **Relación Capital y RWA (Art. 15, `COEF_CAPITAL = 0.08`):**
   $$\text{RWA}_{\text{USD}} = \frac{\text{CAPITAL}_{\text{USD}}}{\text{COEF}_{\text{CAPITAL}}} = \frac{\text{CAPITAL}_{\text{USD}}}{0.08} = 12.50 \times \text{CAPITAL}_{\text{USD}}$$

4. **Regla de no-suma en pestañas de auditoría:** `03_Libre_Riesgo` y `04_Riesgo_Credit_Spread` son tablas planas desnormalizadas; nunca se debe aplicar `SUM()` vertical en Excel sobre `CAPITAL_CATEGORIA_Kh`, `CAPITAL_CONSOLIDADO_ESCENARIO` ni `CAPITAL_FINAL_RF_USD`.

---

## 3. Contratos de Entrada (CSVs) y Salida Regulatoria (`BA17` / `BA18`)

- **Insumos CSV (`local-ui/insumos/`):** Todos exigen columna `FECHA_CIERRE` (`YYYYMMDD`, 8 dígitos, consistente entre los 5 archivos). Los flujos con `FECHA_FLUJO <= FECHA_CIERRE` se descartan antes del pricing. Cualquier dato numérico inválido o curva incompleta lanza `ValueError` (*Fail-Fast*, cero *fallbacks*).
- **`BA17` (5 columnas oficiales):** `Fecha de reporte` (`AAAAMMDD`), `Código de banco` (`Char(3)`), `Tipo de empresa` (`01`, `02`, `03`), `Código de rubro` (`SB100`: `100100`, `100210`, `110000`, `120000`/`130400`, `400000` RWA) y `Monto`.
- **`BA18` (66 columnas oficiales):** Auxiliar por instrumento con catálogos (`SB101`, `SB105`, `SB69`, `SB102`, `SB103`, `SB104`), `11` flujos fijos por vértice (`18-28`), `11` `SLR` con signo (`29-39`), `11` `SDR` con signo (`40-50`), `Nominal del contrato` (`55`) y `Cargo de capital del instrumento` (`66`, `0.0` para bonos `101`).
  - **Regla determinística `SB100 -> SB101`:** Los bonos estándar que tributan a `100100`/`100210`/`100220` resuelven `SB101 = "101"`, `SB103 = "999"` y `SB104 = "NA"`; cualquier `TIPO_INSTRUMENTO_SB101` explícito en CSV se valida contra `VALID_SB101_CODES`.

---

## 4. Backlog de Mejoras (`CR-001` a `CR-006`)

| ID | Alcance | Estado |
|---|---|---|
| `CR-001` | Extensión CSV `01` (`POSICION`, `CODIGO_EMISOR_INTERNO`, `SB69`, `SB25`) y parametrización institucional (`Cod_banco`, `Tipo de empresa`, rubro FX). | Pendiente de definiciones de negocio |
| `CR-002` | Soporte completo de posiciones cortas (`POSICION = 2`) en motores RF, CS y Equity. | Pendiente de `CR-001` |
| `CR-003` | Exposición separada del rubro `100220` (Categoría `16`) en `CapitalRequirementResult` y `BA17`. | Mapeo `SB102` listo; pendiente desglose en `BA17` |
| `CR-004` | Exportadores oficiales `BA17` (`5` cols) y `BA18` (`66` cols) con extensión `.xlsx` y regla `SB100 -> SB101`. | Implementado en estructura base |
| `CR-005` | Criterio único de redondeo de `RWA` entre `calculator.py` y `exporters.py`. | Pendiente |
| `CR-006` | Suite automatizada de paridad `BA17`/`BA18`, cortos y biyección `00_Definiciones`. | Parcialmente implementado |

---

## 5. Operación, Pruebas y Troubleshooting

```powershell
# Ejecutar las 4 suites de prueba (desde local-dev/)
Set-Location local-dev
python test_engine.py
python test_junio_2026.py
python test_regression_marzo_junio.py
python test_fail_fast_and_septiembre.py

# Ejecutar explorador por bloques (desde la raiz)
Set-Location ..
python sandbox\explorar_calculadora.py

# Iniciar UI Streamlit
.\iniciar_ui.bat
```

| Síntoma | Causa | Solución |
|---|---|---|
| `Falta la columna obligatoria 'FECHA_CIERRE'` | CSV sin `FECHA_CIERRE` o con varias fechas mezcladas. | Incluir `FECHA_CIERRE` en formato `YYYYMMDD` único en los 5 CSVs. |
| `Inconsistencia de FECHA_CIERRE entre insumos` | Archivos con fechas de corte distintas. | Alinear todos los CSVs al mismo corte. |
| `Formato numérico inválido` | Comas de miles o guiones en montos/plazos. | Exportar números planos sin separadores de miles (`2203.42`). |
| `No se encontraron flujos de efectivo para los siguientes ISIN` | Bono en `01` sin flujos futuros en `03`. | Completar flujos reales futuros en `03_flujos_amortizacion_bonos.csv`. |
| Error `Missing in 00_Definiciones` | Columna nueva/renombrada en `audit_trace.py`. | Actualizar `_build_definitions_trace()` en la misma intervención. |
