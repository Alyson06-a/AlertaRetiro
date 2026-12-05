# Pruebas y límites del modelo

Este documento registra la evaluación disponible del prototipo AlertaRetiro. Las cifras provienen de `models/metricas_modelos.json`, generado por `train_models.py` con el CSV limpio local. La unidad de análisis es el **grupo educativo**, no cada estudiante.

## Cómo se evaluó

1. Se unieron y limpiaron los registros de 2023 y 2024 en un solo CSV. Para evaluar el modelo, el código separa las filas por año: 2023 para ajuste y calibración; 2024 para comprobar el comportamiento en un periodo posterior.
2. Dentro de 2023, el clasificador se ajusta con el 80 % y se calibra con el 20 % restante. El esquema de variables se ajusta con la parte de entrenamiento.
3. Se comparan Random Forest y XGBoost para dos tareas: detectar grupos con al menos un retiro (`Retirado > 0`) y estimar la tasa de retiro **condicional** entre grupos donde ocurrió algún retiro.
4. La salida de tasa esperada combina el puntaje de riesgo calibrado y la tasa condicional. Se compara con una referencia sencilla: predecir tasa cero en todos los grupos.

La evaluación guardada contiene 286 981 grupos de 2023 y 281 274 de 2024. En 2024, 20 608 grupos tuvieron al menos un retiro (7,33 %). Las métricas siguientes corresponden a esa ejecución; deben actualizarse si se vuelve a entrenar con otro CSV o con otro código.

## Resultados registrados en 2024

| Prueba | Random Forest | XGBoost | Lectura |
| --- | ---: | ---: | --- |
| Riesgo: average precision | 0,216 | **0,255** | XGBoost ordenó mejor los grupos con retiros en esta evaluación. La prevalencia positiva fue 0,073. |
| Riesgo: recuperación dentro del 10 % con mayor puntaje | 33,6 % | **38,0 %** | Con XGBoost, revisar ese 10 % habría incluido el 38,0 % de los grupos que registraron algún retiro. No significa que todos los grupos señalados se retirarían. |
| Tasa condicional: MAE entre grupos con retiros | 4,29 pp | **4,25 pp** | Error medio solo entre grupos que sí registraron retiro. No es el error de la tasa esperada en todos los grupos. |
| Tasa esperada: MAE en todos los grupos | 1,44 pp | **1,32 pp** | El modelo XGBoost seleccionado tuvo este error medio en 2024. |

Para la **tasa esperada**, el modelo seleccionado obtuvo MAE **1,323 pp** y RMSE **4,205 pp**. La referencia que siempre predice cero obtuvo MAE **0,717 pp** y RMSE **4,529 pp**. Por MAE, la referencia simple fue mejor; por RMSE, el modelo fue mejor. Como la mayoría de los grupos no presenta retiros, el MAE de predecir cero puede ser bajo sin que esa referencia permita priorizar grupos. Por eso, la aplicación usa el **puntaje de riesgo para ordenar grupos** y muestra la tasa esperada solo como información exploratoria.

`pp` significa puntos porcentuales. Por ejemplo, un MAE de 1,32 pp es una diferencia absoluta media de 1,32 puntos entre la tasa estimada y la observada; no equivale a una exactitud del 98,68 %.

## Límites de interpretación

- El puntaje expresa una asociación estimada para un grupo; no predice qué estudiante se retirará ni identifica la causa del retiro. Una alerta necesita revisión humana.
- La prueba de 2024 mide un cambio de periodo. Una misma institución puede aparecer en ambos años; no se ha demostrado el rendimiento en instituciones completamente nuevas ni en años posteriores.
- Los modelos ganadores se eligieron usando las métricas de 2024. Por ello, esas mismas cifras pueden favorecer a los ganadores y **no constituyen una estimación final independiente** de su rendimiento. Para una evaluación final más estricta, conviene elegir modelos con una validación dentro de 2023 y reservar 2024 únicamente para la prueba final, o evaluar después en otro año disponible.
- El puntaje se calibró con datos de 2023. Si cambian los patrones de matrícula y retiro, la calibración y el orden de prioridades pueden empeorar; se requiere reevaluación antes de usarlo en otro periodo.
- El resultado de tasa es exploratorio porque su MAE fue mayor que el de la referencia de tasa cero. No debe presentarse como una predicción precisa de cuántos estudiantes se retirarán.

## Evidencia y reproducción

- Código de preparación, separación temporal, comparación y métricas: `train_models.py` y `notebooks/02_Modelos_AlertaRetiro.ipynb`.
- Valores completos, tamaños de muestra y artefactos elegidos: `models/metricas_modelos.json`.
- Para repetir el entrenamiento y la evaluación con el CSV limpio en `data/processed/MTE_limpio.csv`: `python train_models.py`. Esta operación reemplaza los artefactos del modelo, por lo que conviene conservar una copia de los resultados actuales antes de repetirla.
- Para comprobar la priorización de un lote con los modelos guardados: `python exportar_alertas.py --year 2024 --limit 5`. Esta prueba verifica la ejecución y el orden del exportador; no mide por sí sola la calidad predictiva.

En la verificación local del 5 de diciembre de 2026, el exportador generó cinco filas y sus puntajes de riesgo descendieron de 69,13 % a 63,77 %. Esa comprobación es de funcionamiento del código, separada de la evaluación estadística de 2024.
