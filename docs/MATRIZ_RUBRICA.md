# AlertaRetiro Perú: cobertura de la guía

Esta matriz separa lo que ya existe de lo que todavía se debe preparar para la entrega. El tema y los datos permanecen: retiro estudiantil en los registros agregados del MINEDU 2023–2024.

## Requisitos técnicos

| Requisito de la guía | Cobertura actual | Evidencia o trabajo pendiente |
|---|---|---|
| Caso organizacional y proceso | Parcial | Caso: priorizar grupos educativos para revisar el riesgo de retiro. Falta escribir formalmente el problema general y los específicos. |
| Dataset público | Cubierto | MTE del MINEDU 2023–2024; limpieza en `notebooks/01_Limpieza_MTE_2023_2024.ipynb`. |
| Machine learning | Cubierto como prototipo | Random Forest y XGBoost se comparan; XGBoost quedó seleccionado en la evaluación temporal disponible. Verificar que los modelos cumplan “diferentes a los revisados en clase”. |
| Aplicación y visualización | Dashboard y relación con Power BI documentados; falta adaptarlos al informe final | La app FastHTML muestra tasas observadas y gráficas comparables de Random Forest y XGBoost. Se verificaron las dos páginas y 23 visuales del archivo `MINEDU_informe_completo.pbix`; `docs/VISUALIZACIONES_DASHBOARD.md` relaciona las gráficas reales de Power BI con las de la web y distingue filtros descriptivos de métricas fijas. |
| Implementación en Python | Cubierta | La aplicación FastHTML, el entrenamiento, la inferencia y la priorización de alertas se implementan en Python. |
| Funciones, TDA, POO y recursividad | Cubierto en código; falta incorporarlo al informe final | `prioridad_alertas.py` implementa `ColaPrioridadAlertas`: interfaz pública `__len__`, `insertar` y `extraer_mayor`; montículo encapsulado y métodos recursivos `_subir` y `_hundir`. `exportar_alertas.py` usa la cola para seleccionar los grupos de mayor riesgo. La explicación está preparada en `docs/ESTRUCTURA_PRIORIDAD.md`. |
| Pruebas y límites del modelo | Documentado para el prototipo; falta adaptarlo al informe final | `models/metricas_modelos.json` conserva métricas y tamaños de muestra. `docs/PRUEBAS_Y_LIMITES_MODELO.md` explica la evaluación temporal, la comparación con tasa cero, las pruebas de funcionamiento y los límites, incluido el sesgo posible por elegir modelos con las métricas de 2024. |

| Deep learning y procesamiento de imágenes | Prototipo implementado; evaluación con imágenes reales pendiente | `/lector-fichas` usa RapidOCR neuronal preentrenado. `generar_fichas.py` y `evaluar_fichas.py` produjeron una prueba funcional de 30/30 fichas sintéticas del mismo diseño; `docs/MODULO_IMAGENES.md` explica los límites. No se mezcla con el predictor tabular. |

## Informe requerido

La guía enumera carátula, tabla de contenidos, introducción, resumen, caso de estudio con problema general/específicos, objetivos, antecedentes, requerimientos, análisis/descomposición, implementación, pruebas, resultados, conclusiones, recomendaciones y referencias. El informe de limpieza existente sirve como insumo, pero **no reemplaza el informe final**.

Falta desarrollar el documento final, especialmente:

- Antecedentes de soluciones relacionadas, consultando bases académicas indexadas.
- Requerimientos funcionales y no funcionales.
- Análisis de hardware y software.
- Diseño de componentes y explicación del flujo Python–modelo–interfaz.
- Evidencia de ejecución y pruebas documentadas.
- Resultados de modelos, límites de la predicción y conclusiones.
- Referencias y citas con el estilo que exige la universidad.

## Entrega y exposición

- La guía indica equipos de cinco integrantes.
- La exposición final es presencial y dura 20 minutos; todos participan y responden preguntas.
- El trabajo final y el código fuente se entregan como máximo al inicio de la primera sesión de la semana 15.
- El informe se entrega individualmente con el patrón `Apellidos_Nombres_CodigoEstudiante.docx` o `.pdf`; la guía dice que no se aceptan enlaces a repositorios.
- La tabla de hitos asigna 3 puntos al primer avance, 6 al segundo y 11 al informe/código/exposición; el anexo también muestra una rúbrica de exposición sobre 20 puntos. Conviene confirmar con el docente cómo se combinan esas dos tablas.

## Interpretación que seguiremos

El docente confirmó que el sistema debe implementarse íntegramente en Python: preparación de datos, entrenamiento e inferencia de modelos, priorización de alertas y aplicación web. La interfaz FastHTML, los gráficos del notebook y Power BI aportan la parte visual.
