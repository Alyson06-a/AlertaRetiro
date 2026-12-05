# Preguntas que responde el dashboard

La página `/dashboard` tiene dos partes con propósitos diferentes. **Tasas observadas** resume el CSV limpio de 2023 y 2024; sus cifras cambian con los filtros de nivel y gestión. **Evaluación de los modelos** presenta resultados guardados de la comparación temporal con 2024; sus cifras son fijas y no cambian con esos filtros. La base de limpieza contiene ambos años unidos; el código de entrenamiento los separa para evaluar el periodo posterior.

| Visualización | Pregunta del proyecto | Cálculo o fuente | Interpretación |
| --- | --- | --- | --- |
| Indicadores de grupos, estudiantes, retiros y tasa ponderada | ¿Qué tamaño tiene la selección y cuántos retiros se registraron? | CSV limpio; tasa = suma de `Retirado` ÷ suma de `TotalEstudiantes`. | Describe grupos seleccionados, no el rendimiento del modelo. |
| Barras por año | ¿Cómo cambió la tasa observada entre 2023 y 2024? | CSV limpio, agregación por `anio`. | Comparación descriptiva; por sí sola no demuestra la causa del cambio. |
| Barras por nivel educativo | ¿Qué niveles registraron mayor tasa? | CSV limpio, agregación por `dsc_nivel`. | La tasa es ponderada por estudiantes, no promedio simple de tasas de grupos. |
| Barras por tipo de gestión | ¿Cómo varía la tasa entre tipos de gestión? | CSV limpio, agregación por `tipo_gestion`. | Comparación descriptiva sujeta a la composición de los grupos. |
| Average precision, Random Forest frente a XGBoost | ¿Qué modelo ordena mejor los grupos que registraron retiro? | `models/metricas_modelos.json`, evaluación de 2024. | Mayor es mejor; se muestra una escala común de 0 a 0,30. |
| Cobertura del 10 % con mayor riesgo | Si se revisa primero ese 10 %, ¿qué proporción de grupos con retiro se incluye? | `recall_top_10_percent` del mismo JSON. | Mayor es mejor; no representa la probabilidad individual de retiro. |
| MAE de tasa frente a tasa cero | ¿La tasa esperada mejora una referencia simple? | `expected_rate_metrics_2024` y `zero_rate_baseline_2024`. | Menor es mejor. La referencia cero tiene menor MAE; la tasa del modelo es exploratoria. |

Las barras de cada comparación usan la **misma escala** para ambos modelos, muestran el valor exacto y señalan si conviene un valor mayor o menor. Las métricas de riesgo y las de tasa responden preguntas distintas y no deben mezclarse como si fueran una sola puntuación.

## Relación con Power BI

Se revisaron las dos capturas entregadas y las definiciones de páginas y visuales del archivo `MINEDU_informe_completo.pbix`. El reporte contiene dos páginas: **Matrícula y retiro escolar** y **Edad y trayectoria estudiantil**. Las capturas muestran tasas ponderadas por matrícula y una vista general de 0,71 %. No se inspeccionaron las fórmulas DAX del modelo interno; antes de afirmar igualdad exacta entre medidas, conviene comprobarlas en Power BI Desktop.

| Dashboard web | Power BI verificado | Relación |
| --- | --- | --- |
| Estudiantes, retiros y tasa ponderada general | Tarjetas de matrículas acumuladas, estudiantes retirados y tasa de retiro en la primera página. También aparece el número de servicios educativos distintos. | Ambos dan contexto de escala. La web cuenta además **filas/grupos analizados**, que no equivale a servicios educativos distintos. |
| Tasa de retiro por año | Gráfica **Retiro y desaprobación por año** y barras **Retiro por nivel y año**. | Las vistas generales muestran 0,81 % en 2023 y 0,61 % en 2024; Power BI añade la comparación con desaprobación y el desglose simultáneo por nivel. |
| Tasa de retiro por nivel | **Retiro por nivel y año** y matriz **Tasa de retiro por nivel y año** en la segunda página. | Power BI permite leer nivel y periodo juntos; la web muestra el total del periodo seleccionado por sus filtros. |
| Tasa de retiro por gestión | **Retiro por nivel y gestión**. | Power BI cruza dos dimensiones en el mismo gráfico; la web permite filtrar gestión y comparar tasas agregadas. |
| Comparación de modelos y predictor | No aparecen visuales de Random Forest, XGBoost ni un predictor en las dos páginas del PBIX. | Es el aporte específico de la aplicación Python: medir el ordenamiento de riesgo y consultar un grupo. |

Power BI también incluye **Matrícula por año**, **Estudiantes matriculados por nivel**, **Matrícula de mujeres y hombres**, indicadores de aprobación y desaprobación, una matriz de **Tasa de retiro por edad y nivel educativo**, y un diagrama de **Atraso escolar y retiro**. Este último muestra una asociación descriptiva; sus puntos no demuestran que el atraso cause el retiro. Esas vistas amplían el análisis exploratorio sin duplicar la evaluación del modelo.

Los filtros no son idénticos: en las capturas de Power BI hay selectores de **año** y **tipo de gestión**; la web tiene **nivel educativo** y **tipo de gestión**. Para cotejar cifras generales, dejar todos los años, niveles y tipos de gestión, y comprobar que ambas herramientas utilicen la misma versión del CSV y la misma medida. Las etiquetas redondeadas de las capturas (por ejemplo, “15 mill.” y “109 mil”) no permiten verificar igualdad exacta de los conteos. Las métricas de los modelos en la web son resultados fijos de la evaluación de 2024 y no responden a los filtros descriptivos.

## Límite de la comparación de modelos

Los modelos se eligieron usando las métricas de 2024; por tanto, estas cifras podrían favorecer a los ganadores y no son una estimación final independiente. Véase `docs/PRUEBAS_Y_LIMITES_MODELO.md` para el protocolo, los resultados y los demás límites.
