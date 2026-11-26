# Motor Cuantitativo de Riesgo de Mercado (SBP Acuerdo No. 003-2018)
## Capa de Cálculo Local y Motor Analítico (`local-dev / market_risk`)

> **Destinatarios:** Desarrolladores de software cuantitativo, ingenieros de datos y analistas de riesgo financiero que requieran mantener, calibrar o ampliar el motor de cálculo de los reportes regulatorios **BA17** y **BA18**.

---

## 1. Resumen Ejecutivo y Propósito

El subproyecto `local-dev` contiene la **implementación de referencia en Python puro** de los modelos de valuación, sensibilidad y cálculo de requerimiento de capital por riesgo de mercado establecidos por la **Superintendencia de Bancos de Panamá (SBP)** en el **Acuerdo No. 003-2018** (compilado con el Acuerdo No. 06-2019 y su Guía Técnica).

### Objetivos Clave de esta Capa:
1. **Autonomía y Reproducibilidad Local:** Ejecución 100% desconectada sin dependencias obligatorias de bases de datos externas o Snowflake.
2. **Fidelidad Cuantitativa Exacta (100% Match):** Replica al centavo los cálculos de los papeles de trabajo de auditoría de la SBP (`working_paper/marzo-2026`, `working_paper/junio-2026`, etc.).
3. **Generalización Paramétrica:** Libre de contratos hardcodeados; el motor opera dinámicamente con cualquier cronograma de flujos, curva cupón cero, categoría crediticia o escenario de correlación.
4. **Núcleo de Cálculo para Átomos Regulatorios:**
   - **BA17 (Átomo SB100):** Reporte analítico posición a posición (67 campos), cálculo de sensibilidades delta DV01 en 11 vértices y cargos por emisor.
   - **BA18 (Átomo SB200):** Formulario sintético de requerimientos de capital y Activos Ponderados por Riesgo (RWA) por rubros normativos.

---

## 2. Marco Normativo y Fórmulas Cuantitativas

El motor cubre los cuatro factores de riesgo de mercado reglamentados:

```mermaid
flowchart TD
    subgraph Inputs["Insumos Ortogonales"]
        I1["Posiciones Renta Fija (ISIN, Categoría 1-16, Valor Mercado)"]
        I2["Curva Cupón Cero Benchmark (0.25Y a 30Y)"]
        I3["Cronograma de Flujos (Cupones y Principal por ISIN)"]
        I4["Renta Variable (Acciones y Fondos - Clasificación PE)"]
        I5["Exposición Divisas FX (Saldos Netos en Moneda Extranjera)"]
    end

    subgraph Motores["Motores Cuantitativos (market_risk.engines)"]
        M1["CashFlow Mapper & Pricer<br/>(Sensibilidades Delta DV01)"]
        M2["Motor Tasa Libre de Riesgo<br/>(Rubro 100100)"]
        M3["Motor Credit Spread<br/>(Rubro 100210)"]
        M4["Motor Renta Variable<br/>(Rubro 110000)"]
        M5["Motor Divisas FX<br/>(Rubro 120000)"]
    end

    subgraph Salidas["Consolidación y Reportes SBP"]
        K["MarketRiskCalculator<br/>(Total Capital K & RWA)"]
        BA17["Átomo BA17 / SB100<br/>(Detalle Posición x Vértice)"]
        BA18["Átomo BA18 / SB200<br/>(Resumen Requerimientos SBP)"]
    end

    I3 --> M1
    I2 --> M1
    I1 --> M1
    M1 --> M2 & M3
    I4 --> M4
    I5 --> M5
    M2 & M3 & M4 & M5 --> K
    M1 --> BA17
    K --> BA18
```

### 2.1. Vértices Temporales Estándar y Regla de Distribución Inversa
La norma define 11 vértices temporales ($T_i$ en años):
$$\mathcal{V} = \{0.25, 0.50, 1.00, 2.00, 3.00, 4.00, 5.00, 10.00, 15.00, 20.00, 30.00\}$$

Todo flujo de efectivo proyectado a un plazo $t$ ($T_i \le t \le T_{i+1}$) se distribuye linealmente entre sus dos vértices adyacentes:
$$F_i = F_t \cdot \frac{T_{i+1} - t}{T_{i+1} - T_i}, \quad F_{i+1} = F_t \cdot \frac{t - T_i}{T_{i+1} - T_i}$$

### 2.2. Sensibilidad DV01 Dinámica (BondCashFlowPricer)
Para un flujo mapeado $F$ en el vértice $V$, con tasa cupón cero $z$ y diferencial $z_{\text{spread}}$, la sensibilidad ante un shock de $+1\text{ pb}$ ($+0.0001$) es:
$$\Delta PV = F \cdot \left(1 + z + z_{\text{spread}} + 0.0001\right)^{-V} - F \cdot \left(1 + z + z_{\text{spread}}\right)^{-V}$$
$$DV01 = \frac{\Delta PV}{0.0001}$$

### 2.3. Riesgo General de Tasa Libre de Riesgo (Rubro 100100)
1. **Capital por Vértice:** $KLR_i = SLRN_i \times p_i$, donde $SLRN_i$ es la sensibilidad neta en el vértice $i$, y $p_i$ es el ponderador regulatorio (`RISK_FREE_WEIGHTS`).
2. **Correlación entre Vértices ($i \ne j$):**
   $$\rho_{ij} = \max\left( \exp\left( -0.03 \cdot \frac{|T_i - T_j|}{\min(T_i, T_j)} \right), 0.40 \right) \cdot \mu_{\text{scen}}$$
   *(donde $\mu_{\text{scen}} \in \{1.25, 1.00, 0.75\}$, con tope regulatorio en $1.00$)*.
3. **Agregación Cuadrática:**
   $$K_{\text{RF}} = \max_{\mu}\sqrt{\sum_i KLR_i^2 + 2 \sum_{i < j} \rho_{ij} KLR_i KLR_j}$$

### 2.4. Riesgo de Spread Crediticio (Rubro 100210)
1. **Ponderación por Categoría:** Cada título se clasifica en una de las 16 categorías SBP (`CREDIT_SPREAD_CATEGORY_WEIGHTS`). Para la posición $k$ en el vértice $v$, el cargo individual es $KDR_{k,v} = |SDR_{k,v}| \times p_{\text{cat}}$.
2. **Matriz de Correlación Intra-Categoría:**
   - Mismo bono, diferente vértice: $\rho = 0.65 \times \mu_{\text{scen}}$
   - Diferente bono, mismo vértice: $\rho = 0.35 \times \mu_{\text{scen}}$
   - Diferente bono, diferente vértice: $\rho = (0.65 \times 0.35) \times \mu_{\text{scen}} = 0.2275 \times \mu_{\text{scen}}$
3. **Categoría 16 (Otros Sectores HY/NR):** No admite diversificación cuadrática; se calcula como la suma simple de valores absolutos: $K_{16} = \sum |KDR|$.
4. **Agregación Final:** Se computan los 3 escenarios ($\mu \in \{1.25, 1.00, 0.75\}$) y se adopta el escenario más restrictivo ($\max$).

### 2.5. Riesgo de Renta Variable (Rubro 110000)
- **Filtro de Exclusión Regulatoria:** Las participaciones en fondos de inversión cerrados, entidades no negociables o *Private Equity* (artículos 4 y 7) quedan **excluidas del Trading Book** y computan capital de mercado igual a **\$0.00**.
- **Acciones Negociables:** Ponderadas por volatilidad observada de 30 días (`EQUITY_CATEGORY_WEIGHTS`: 22% a 80%), con penalización de +1 nivel si presentan más de 6 días de inactividad bursátil en el mes. Agregación cuadrática con $\rho = +0.40$.

### 2.6. Riesgo de Tipo de Cambio (Rubro 120000)
- Posiciones netas en divisas distintas de USD o PAB al 30% fijo. Agregación con correlación nula ($\rho = 0\%$):
  $$K_{\text{FX}} = \sqrt{\sum_d K_d^2}$$

### 2.7. Requerimiento Consolidado y Activos Ponderados por Riesgo (RWA)
$$K_{\text{total}} = K_{\text{RF}} + K_{\text{CS}} + K_{\text{EQ}} + K_{\text{FX}}$$
$$\text{RWA} = \frac{K_{\text{total}}}{\text{MIN\_CAPITAL\_COEFFICIENT}} = \frac{K_{\text{total}}}{0.08}$$

---

## 3. Estructura del Código y Responsabilidad de Módulos

```
local-dev/
│
├── market_risk/                   # Paquete principal independiente
│   ├── __init__.py                # Exportaciones públicas de clases y modelos
│   ├── constants.py               # Ponderadores normativos, vértices y constantes SBP
│   ├── models.py                  # Dataclasses fuertemente tipados
│   ├── cashflow.py                # Mapeador geométrico a vértices adyacentes
│   ├── cashflow_engine.py         # Pricer dinámico de flujos, YieldCurve y DV01
│   ├── calculator.py              # MarketRiskCalculator (Consolidador Maestro)
│   └── engines/                   # Motores de riesgo por factor normativo
│       ├── __init__.py
│       ├── risk_free.py           # Motor de Tasa Libre de Riesgo (11 vértices, 3 escenarios)
│       ├── credit_spread.py       # Motor de Credit Spread (16 categorías, correlación dual)
│       ├── equity.py              # Motor de Renta Variable y filtro Private Equity
│       └── fx.py                  # Motor Cambiario (FX)
│
├── test_engine.py                 # Auditoría integral benchmark vs. Excels oficiales SBP
├── test_junio_2026.py             # Verificación del corte Junio 2026
├── test_regression_marzo_junio.py # Regresión multitemporal automatizada (Marzo y Junio 2026)
├── qa_engine.py                   # Script de prueba rápida para desarrolladores
└── README.md                      # Esta documentación técnica
```

### Detalle de Componentes:

| Archivo / Clase | Responsabilidad Principal | Métodos Clave |
|---|---|---|
| [`constants.py`](file:///C:/Users/rblasser/OneDrive%20-%20Latinex/Escritorio/PROJECTS/PRIVAL_ATOMOS/BA17_BA18/local-dev/market_risk/constants.py) | Almacena parámetros estáticos normativos del Acuerdo 003-2018 | `STANDARD_VERTICES`, `RISK_FREE_WEIGHTS`, `CREDIT_SPREAD_CATEGORY_WEIGHTS`, `EQUITY_CATEGORY_WEIGHTS`, `MIN_CAPITAL_COEFFICIENT` |
| [`models.py`](file:///C:/Users/rblasser/OneDrive%20-%20Latinex/Escritorio/PROJECTS/PRIVAL_ATOMOS/BA17_BA18/local-dev/market_risk/models.py) | Definición tipada de entidades financieras (`dataclasses`) | `BondPosition`, `VertexSensitivity`, `CashFlow`, `EquityPosition`, `FXPosition`, `CapitalRequirementResult` |
| [`cashflow.py`](file:///C:/Users/rblasser/OneDrive%20-%20Latinex/Escritorio/PROJECTS/PRIVAL_ATOMOS/BA17_BA18/local-dev/market_risk/cashflow.py) | Asignación matemática de flujos a vértices vecinos | `find_vertex_bounds()`, `map_amount_to_vertices()` |
| [`cashflow_engine.py`](file:///C:/Users/rblasser/OneDrive%20-%20Latinex/Escritorio/PROJECTS/PRIVAL_ATOMOS/BA17_BA18/local-dev/market_risk/cashflow_engine.py) | Pricing financiero, interpolación de curvas y cálculo DV01 ante shock +1 pb | `BondCashFlowPricer.calculate_dv01_for_mapped_flow()`, `compute_bond_sensitivities_from_schedule()` |
| [`engines/risk_free.py`](file:///C:/Users/rblasser/OneDrive%20-%20Latinex/Escritorio/PROJECTS/PRIVAL_ATOMOS/BA17_BA18/local-dev/market_risk/engines/risk_free.py) | Cálculo matricial del riesgo de tasa de interés | `calculate_vertex_correlation()`, `calculate_capital_for_scenario()`, `compute()` |
| [`engines/credit_spread.py`](file:///C:/Users/rblasser/OneDrive%20-%20Latinex/Escritorio/PROJECTS/PRIVAL_ATOMOS/BA17_BA18/local-dev/market_risk/engines/credit_spread.py) | Cálculo matricial del riesgo de crédito por emisor y vértice | `calculate_capital_for_scenario()`, `compute()` |
| [`engines/equity.py`](file:///C:/Users/rblasser/OneDrive%20-%20Latinex/Escritorio/PROJECTS/PRIVAL_ATOMOS/BA17_BA18/local-dev/market_risk/engines/equity.py) | Evaluación de volatilidad y exclusión de fondos privados | `get_risk_weight()`, `compute()` |
| [`engines/fx.py`](file:///C:/Users/rblasser/OneDrive%20-%20Latinex/Escritorio/PROJECTS/PRIVAL_ATOMOS/BA17_BA18/local-dev/market_risk/engines/fx.py) | Requerimiento de capital por divisas distintas al USD/PAB | `compute()` |
| [`calculator.py`](file:///C:/Users/rblasser/OneDrive%20-%20Latinex/Escritorio/PROJECTS/PRIVAL_ATOMOS/BA17_BA18/local-dev/market_risk/calculator.py) | Orquestador maestro que ejecuta todos los motores y computa RWA | `MarketRiskCalculator.calculate()` |

---

## 4. Suite de Pruebas y Benchmarking de Auditoría

El repositorio incluye pruebas automatizadas que contrastan el motor Python con los libros Excel de auditoría de la SBP (`working_paper/`).

### 4.1. Ejecutar las Pruebas

Abre una terminal en el directorio `local-dev/`:

```powershell
# 1. Regresión Global (Valida simultáneamente Marzo 2026 y Junio 2026)
python test_regression_marzo_junio.py

# 2. Auditoría Completa de Pricing y Sensibilidades DV01
python test_engine.py

# 3. Verificación de Corte Específico (Junio 2026)
python test_junio_2026.py
```

### 4.2. Resultados Oficiales de Benchmark

#### Corte Marzo 2026 (Cartera de 4 Bonos Soberanos)
| Rubro Regulatorio SBP | Código | Motor Local Python | Papel de Trabajo SBP | Diferencia | Estado |
|---|---|---|---|---|---|
| Riesgo Libre de Riesgo | 100100 | **\$52,102.37** | \$52,102.37 | \$0.00 | Exact Match (100%) |
| Riesgo Credit Spread (Cat 9) | 100210 | **\$80,503.47** | \$80,503.47 | \$0.00 | Exact Match (100%) |
| Riesgo Renta Variable | 110000 | **\$0.00** | \$0.00 | \$0.00 | Excluido PE (100%) |
| Riesgo Tipo de Cambio | 120000 | **\$0.00** | \$0.00 | \$0.00 | Solo USD (100%) |
| **Requerimiento Total Capital** | **TOTAL** | **\$132,605.85** | **\$132,605.85** | **\$0.00** | Exact Match (100%) |
| **Activos Ponderados (RWA)** | **RWA** | **\$1,657,573.10** | **\$1,657,573.10** | **\$0.00** | Exact Match (100%) |

#### Corte Junio 2026 (Cartera de 3 Bonos Soberanos - Vencimiento de PAL634445TA1)
| Rubro Regulatorio SBP | Código | Motor Local Python | Papel de Trabajo SBP | Diferencia | Estado |
|---|---|---|---|---|---|
| Riesgo Libre de Riesgo | 100100 | **\$142,200.66** | \$142,200.66 | \$0.00 | Exact Match (100%) |
| Riesgo Credit Spread (Cat 9) | 100210 | **\$246,722.50** | \$246,722.50 | \$0.00 | Exact Match (100%) |
| **Requerimiento Total Capital** | **TOTAL** | **\$388,923.16** | **\$388,923.16** | **\$0.00** | Exact Match (100%) |
| **Activos Ponderados (RWA)** | **RWA** | **\$4,861,539.44** | **\$4,861,539.44** | **\$0.00** | Exact Match (100%) |

---

## 5. Guía de Mantenimiento para Desarrolladores

Si necesitas modificar la lógica o ajustar el motor por cambios regulatorios, sigue estos pasos:

### 5.1. Actualizar Ponderadores o Categorías Normativas
Edita [`market_risk/constants.py`](file:///C:/Users/rblasser/OneDrive%20-%20Latinex/Escritorio/PROJECTS/PRIVAL_ATOMOS/BA17_BA18/local-dev/market_risk/constants.py):
- **Cambio en ponderadores de tasa libre de riesgo:** Modifica el diccionario `RISK_FREE_WEIGHTS`.
- **Nuevas ponderaciones por calificación crediticia:** Ajusta `CREDIT_SPREAD_CATEGORY_WEIGHTS` (categorías 1 a 16).
- **Ajuste en bandas de volatilidad accionaria:** Edita `EQUITY_CATEGORY_WEIGHTS`.
- **Coeficiente mínimo de capital:** Si la SBP modifica el coeficiente del 8%, actualiza `MIN_CAPITAL_COEFFICIENT = 0.08`.

### 5.2. Incorporar un Nuevo Instrumento o Emisor
1. Para instanciar un bono con sensibilidades conocidas:
   ```python
   from market_risk import BondPosition, VertexSensitivity

   nuevo_bono = BondPosition(
       isin="US912828Z948",
       description="US TREASURY N/B 2030",
       issuer_name="UNITED STATES TREASURY",
       risk_category=1,  # Categoría 1: Soberano IG (AAA a AA-) -> Peso 0.5%
       currency="USD",
       sensitivities={
           5.0: VertexSensitivity(vertex_year=5.0, dv01_risk_free=12500.0, dv01_credit_spread=12500.0),
           10.0: VertexSensitivity(vertex_year=10.0, dv01_risk_free=34200.0, dv01_credit_spread=34200.0)
       }
   )
   ```
2. Para calcular las sensibilidades DV01 de forma dinámica a partir de un cronograma de flujos:
   ```python
   from datetime import date
   from market_risk import BondCashFlowPricer, YieldCurve

   # Curva cupón cero al cierre
   curva = YieldCurve(
       analysis_date=date(2026, 9, 30),
       vertex_rates={0.25: 0.045, 0.50: 0.046, 1.0: 0.047, 5.0: 0.042, 10.0: 0.044}
   )

   # Lista de flujos: [(plazo_en_años, monto)]
   flujos = [(0.5, 2500.0), (1.0, 2500.0), (5.0, 102500.0)]

   sensitivities = BondCashFlowPricer.compute_bond_sensitivities_from_schedule(
       cash_flows=flujos,
       yield_curve=curva,
       z_spread=0.0125  # 125 pb de Z-Spread
   )
   ```

### 5.3. Agregar un Nuevo Corte Trimestral (Ejemplo: Septiembre 2026)
1. Coloca los archivos de trabajo en `working_paper/septiembre-2026/`.
2. Duplica `test_junio_2026.py` como `test_septiembre_2026.py`.
3. Apunta la ruta del libro de Excel a:
   ```python
   excel_path = CURRENT_DIR.parent / "working_paper" / "septiembre-2026" / "2.2 Req de Capital - Bonos.xlsx"
   ```
4. Agrega el nuevo corte a la función `run_global_regression()` en [`test_regression_marzo_junio.py`](file:///C:/Users/rblasser/OneDrive%20-%20Latinex/Escritorio/PROJECTS/PRIVAL_ATOMOS/BA17_BA18/local-dev/test_regression_marzo_junio.py) para asegurar que futuras modificaciones no rompan los cortes históricos.

### 5.4. Reglas Críticas de Negocio y Errores Comunes
> [!IMPORTANT]
> 1. **Prohibición de Contratos Hardcodeados:** Nunca dejes ISINs o cuentas quemadas en sentencias `if isin == "..."`. Cualquier lógica de negocio debe basarse en propiedades dinámicas (`risk_category`, `is_private_equity`, `currency`, etc.).
> 2. **Signo de Sensibilidades:** Para el cálculo de *Credit Spread*, las sensibilidades se computan en valor absoluto ($|SDR_{k,v}| \times p_{\text{cat}}$). Para *Tasa Libre de Riesgo*, las sensibilidades netas conservan su signo algebraico ($SLRN_v = \sum \text{DV01}$) antes de la agregación cuadrática.
> 3. **Tope de Correlación:** En la matriz de correlación entre vértices, la fórmula puede arrojar valores superiores a 1.0 al multiplicarse por el escenario de estrés $1.25\times$. Es obligatorio aplicar `min(rho, 1.0)`.
> 4. **Tratamiento de Private Equity:** Las posiciones en acciones o participaciones que correspondan a *Private Equity* o no coticen en mercados públicos activos no deben incluirse en el cálculo del Rubro 110000; su requerimiento de capital de mercado es **\$0.00**.

---

## 6. Integración con Otras Capas del Ecosistema

- **Interfaz Gráfica Local (`local-ui/`):** La aplicación Streamlit ubicada en `../local-ui` importa directamente este paquete `market_risk` para graficar curvas de rendimiento, proyectar amortizaciones y simular escenarios de estrés en tiempo real.
- **Pipeline de Snowflake (Producción):** Cuando los cálculos se promuevan a Stored Procedures en Snowflake (`PROCESO.ATOMOS.AT_BA17` y `AT_BA18`), esta implementación en Python sirve como **oráculo y benchmark de validación cruzada** para certificar que el código SQL replique exactamente la misma lógica matricial.

---

## 7. Soporte y Dudas Técnicas
Si encuentras discrepancias entre un cálculo del motor y un nuevo papel de trabajo:
1. Revisa los vértices mapeados del cronograma de flujos (diferencia de días / convención 30/360 vs. Actual/Actual).
2. Valida la tasa interpolada de la curva cupón cero en el vértice evaluado.
3. Verifica el escenario de correlación dominante reportado en `result.winning_scenario`.
