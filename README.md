# SBP Market Risk Engine (BA17 & BA18)

Motor cuantitativo de Riesgo de Mercado y aplicación web Streamlit conforme al **Acuerdo No. 003-2018** de la Superintendencia de Bancos de Panamá (SBP), compilado con el Acuerdo No. 06-2019 y su Guía Técnica.

---

## 1. Estructura del Repositorio

```text
ba17-ba18-market-risk/
├── README.md                                          # Guía de instalación, arquitectura y ejecución
├── DOCUMENTACION_MANTENIMIENTO_Y_CONTROL_DE_CAMBIOS.md# Fundamentos, definiciones, validaciones y CR-001..CR-006
├── requirements.txt                                   # Dependencias Python
├── pyrightconfig.json                                 # Configuración de tipado estático
├── iniciar_ui.bat                                     # Lanzador rápido en Windows
├── local-dev/                                         # Backend cuantitativo puro (cero dependencias de UI/BD)
│   ├── market_risk/
│   │   ├── constants.py                               # Vértices, ponderadores SBP y catálogos (SB101, SB102, SB69, SB105)
│   │   ├── models.py                                  # Dataclasses tipados de dominio
│   │   ├── cashflow.py                                # Mapeador lineal inverso a vértices
│   │   ├── cashflow_engine.py                         # Pricer de bonos, curva cupón cero y DV01 (+1 pb)
│   │   ├── calculator.py                              # Orquestador consolidado y RWA
│   │   ├── audit_trace.py                             # Generador de trazabilidad multipestaña (7 hojas con 00_Definiciones)
│   │   └── engines/                                   # Motores: risk_free.py, credit_spread.py, equity.py, fx.py
│   ├── fixtures/
│   │   └── historical_benchmarks.json                 # Vectores validados de Marzo, Junio y Septiembre 2026
│   ├── test_engine.py                                 # Auditoría de pricing y sensibilidades
│   ├── test_junio_2026.py                             # Benchmark de auditoría Junio 2026
│   ├── test_regression_marzo_junio.py                 # Regresión multi-corte (Marzo y Junio 2026)
│   └── test_fail_fast_and_septiembre.py               # Batería Fail-Fast, Septiembre 2026 y biyección 00_Definiciones
└── local-ui/                                          # Interfaz Streamlit
    ├── app.py                                         # Página principal y configuración global
    ├── modules/                                       # session_state.py, loaders.py (Fail-Fast), exporters.py (BA17/BA18)
    ├── pages/                                         # Páginas 1 a 5 (Carga, Pricing, Cálculo, Estrés, Reportes)
    ├── insumos/                                       # CSVs de ejemplo (corte 20260930)
    └── traces/                                        # Salidas de auditoría generadas en ejecución (ignoradas en Git)
```

---

## 2. Instalación y Arranque Limpio

Requisitos: **Python 3.10+** (probado en Python 3.12 / 3.14).

```powershell
# 1. Crear y activar entorno virtual
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Ejecutar toda la suite de pruebas (regresión + Fail-Fast + biyección)
Set-Location local-dev
python test_engine.py
python test_junio_2026.py
python test_regression_marzo_junio.py
python test_fail_fast_and_septiembre.py
Set-Location ..

# 4. Iniciar la aplicación Streamlit
.\iniciar_ui.bat
```

O manualmente desde PowerShell:

```powershell
Set-Location local-ui
$env:PYTHONPATH = "$(Resolve-Path ..\local-dev);$(Resolve-Path .);$env:PYTHONPATH"
python -m streamlit run app.py --server.port=8501
```

---

## 3. Fundamentos y Validaciones Históricas

- **Metodología SBP:** Mapeo lineal inverso de flujos a 11 vértices estándar (`0.25Y` a `30Y`), cálculo de `DV01` ante shock `+1 pb`, agregación cuadrática bajo 3 escenarios de correlación (`1.25x`, `1.00x`, `0.75x`) con selección del máximo regulatorio, y cálculo de `RWA = Capital / coef_capital`.
- **Principio Fail-Fast:** Cero valores *hardcoded*, cero datos simulados y cero *fallbacks* silenciosos. Cualquier insumo incompleto o formato inválido detiene la ejecución con `ValueError` diagnóstico.
- **Conciliaciones validadas contra hojas oficiales de Riesgos:**
  - **Marzo 2026 (`4` bonos):** Capital `$132,605.85` / RWA `$1,657,573.10` (`$0.00` diferencia).
  - **Junio 2026 (`3` bonos):** Capital `$388,923.16` / RWA `$4,861,539.44` (`$0.00` diferencia).
  - **Septiembre 2026 (`4` bonos):** Libre de Riesgo `$38,547.19` (`100%` match); Credit Spread `$49,920.79` (corrige omisión de fila `23` en `=SUMSQ(C$20:$M22)` de la hoja de trabajo).

Para el detalle completo de funciones, tablas SBP (`BA17` 5 cols / `BA18` 66 cols) y controles de cambio (`CR-001` a `CR-006`), consultar [DOCUMENTACION_MANTENIMIENTO_Y_CONTROL_DE_CAMBIOS.md](DOCUMENTACION_MANTENIMIENTO_Y_CONTROL_DE_CAMBIOS.md).
