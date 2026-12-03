# AlertaRetiro Perú

Proyecto académico para estimar el riesgo de retiro y la tasa esperada de retiro en **grupos educativos**, usando los datos abiertos de Matriculación y Trayectoria Estudiantil del MINEDU de 2023 y 2024. Cada fila representa un grupo agregado; el modelo no predice resultados de estudiantes individuales.

La estructura de presentación sigue la referencia de [MiingresoPeru](https://github.com/TailerRC/MiingresoPeru): limpieza en Colab, entrenamiento y exportación del modelo, y una aplicación web en Python con FastHTML.

## Archivos principales

- `notebooks/01_Limpieza_MTE_2023_2024.ipynb`: primera parte; une, limpia y analiza los CSV por año, calcula tasas y exporta `MTE_limpio.csv`.
- `notebooks/02_Modelos_AlertaRetiro.ipynb`: segunda parte; compara Random Forest y XGBoost, evalúa el riesgo y la tasa, y descarga los artefactos JSON.
- `train_models.py`: mismo flujo de entrenamiento para ejecutarlo localmente.
- `dashboard.py`: agrega los datos limpios para los indicadores y gráficos del dashboard.
- `exportar_alertas.py`: calcula puntajes por grupo y exporta un CSV de alertas para el módulo C++.
- `predictor.py`: prepara los datos del formulario y carga los modelos JSON.
- `main.py`: aplicación web construida con FastHTML.
- `cpp/src/main.cpp`: componente C++17 con clases, una lista de prioridad y recorridos recursivos para ordenar y presentar grupos.
- `docs/MATRIZ_RUBRICA.md`: relaciona cada requisito de la guía con lo que ya existe y lo que falta para el informe final.
- `static/css/style.css`: estilos de la aplicación.
- `models/`: modelos XGBoost JSON, esquema de características y métricas de la evaluación actual. Se pueden regenerar al entrenar.

## Flujo en Google Colab

1. Abre `notebooks/01_Limpieza_MTE_2023_2024.ipynb` en Colab. Sube a `Mi unidad/02._DATOS` un CSV de 2023 y otro de 2024; sus nombres deben incluir el año. Ejecuta todas las celdas y descarga `MTE_limpio.csv`.
2. Sube ese CSV a `Mi unidad/AlertaRetiro/MTE_limpio.csv`.
3. Abre `notebooks/02_Modelos_AlertaRetiro.ipynb` y ejecuta todas las celdas. El notebook evalúa con el año 2024, selecciona los modelos y descarga `alerta_retiro_modelos_json.zip`.
4. Descomprime el ZIP y coloca estos cuatro archivos en `models/` de este proyecto:
   - `modelo_riesgo_ganador.json`
   - `modelo_tasa_ganador.json`
   - `esquema_modelo.json`
   - `metricas_modelos.json`

## Ejecución local

Desde la carpeta del proyecto, en PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Coloca el CSV limpio en `data/processed/MTE_limpio.csv` y entrena:

```powershell
python train_models.py
```

El entrenamiento genera los cuatro artefactos JSON indicados arriba y un ZIP en `models/`. Luego inicia la aplicación:

```powershell
python main.py
```

El CSV limpio no se incluye en GitHub porque supera el límite de tamaño por archivo. Genéralo con el notebook de limpieza y guárdalo localmente en `data/processed/MTE_limpio.csv` para que el dashboard pueda cargar los registros.

Para generar un lote de alertas y procesarlo en C++:

```powershell
python exportar_alertas.py --year 2024 --limit 1000
cd cpp
g++ -std=c++17 -O2 src/main.cpp -o alertas.exe
.\alertas.exe examples\predicciones_demo.csv 50
```

El módulo C++ recibe predicciones calculadas por Python, las ordena por riesgo y muestra los diez grupos con mayor puntaje. La lista está encapsulada como tipo de dato abstracto; las clases demuestran POO y los recorridos recursivos cuentan alertas sobre el umbral y presentan los resultados.

## Qué estima y por qué

La variable objetivo original es `tasa_retiro = Retirado / TotalEstudiantes`. Como más del 90% de los grupos tienen cero retiros, el proyecto usa dos etapas:

1. Un clasificador estima el riesgo calibrado de que el grupo tenga al menos un retiro (`Retirado > 0`). Random Forest y XGBoost se comparan por average precision, una métrica informativa cuando la clase positiva es poco frecuente.
2. Un regresor estima la tasa de retiro entre los grupos que sí tuvieron retiros. Se comparan los modelos por MAE en esos grupos.

La app muestra el riesgo, la tasa condicional y una tasa esperada conjunta calculada como riesgo × tasa condicional. Esta salida es un estimado para el grupo, no una garantía. Las variables de resultado del mismo año —como `Retirado`, `Aprobado` y `Desaprobado`— no se usan como predictores.

### Resultado de la evaluación actual

Con el CSV limpio disponible, XGBoost fue seleccionado en ambas etapas. En 2024, average precision para detectar grupos con retiros fue **0.255** con XGBoost y **0.216** con Random Forest; la proporción real de grupos con retiros fue **0.073**. Dentro del 10% de grupos con mayor puntaje XGBoost recuperó **38.0%** de los grupos que tuvieron retiros.

La tasa esperada conjunta tuvo MAE **1.32 puntos porcentuales**; predecir cero para todos tuvo MAE **0.72 puntos**. Por ello, la app presenta el puntaje de riesgo como salida principal y la tasa conjunta solo como referencia exploratoria. La evaluación también muestra RMSE **4.21 puntos** para el modelo frente a **4.53 puntos** para el baseline de cero.

La evaluación entrena/calibra con 2023 y reserva 2024 para medir la proyección temporal. Aunque el notebook de limpieza ajusta valores atípicos para el análisis descriptivo usando ambos años, el entrenamiento **recalcula las proporciones de entrada desde los conteos originales conservados en el CSV**, y ajusta las medianas/categorías usando solo su bloque de entrenamiento. La misma institución puede aparecer en ambos periodos, así que la evaluación representa una proyección temporal de grupos, no una prueba sobre instituciones completamente nuevas. El modelo identifica asociaciones predictivas; no establece causas del retiro.

## Tecnologías

- Python, pandas y NumPy para preparación de datos.
- scikit-learn para Random Forest, calibración y métricas.
- XGBoost para boosting y exportación nativa JSON cuando resulte seleccionado.
- FastHTML para formulario y aplicación web.
- C++17 para la estructura de datos y la priorización recursiva de alertas.
- Matplotlib/Seaborn y Power BI para visualización y análisis.
- JSON para guardar modelos, esquema y métricas de comparación.
