# AlertaRetiro Perú: cobertura de la guía

Esta matriz separa lo que ya existe de lo que todavía se debe preparar para la entrega. El tema y los datos permanecen: retiro estudiantil en los registros agregados del MINEDU 2023–2024.

## Requisitos técnicos

| Requisito de la guía | Cobertura actual | Evidencia o trabajo pendiente |
|---|---|---|
| Caso organizacional y proceso | Parcial | Caso: priorizar grupos educativos para revisar el riesgo de retiro. Falta escribir formalmente el problema general y los específicos. |
| Dataset público | Cubierto | MTE del MINEDU 2023–2024; limpieza en `notebooks/01_Limpieza_MTE_2023_2024.ipynb`. |
| Machine learning | Cubierto como prototipo | Random Forest y XGBoost se comparan; XGBoost quedó seleccionado en la evaluación temporal disponible. Verificar que los modelos cumplan “diferentes a los revisados en clase”. |
| Aplicación y visualización | Parcial/cubierto | Python + FastHTML muestra el estimado para un grupo; el notebook usa gráficos. Incorporar el tablero Power BI del grupo y documentar qué gráfico responde a cada objetivo. |
| C++ y temas del curso | Incorporado en código; falta compilar y demostrar | `cpp/src/main.cpp` define clases, una lista de prioridad encapsulada, inserción ordenada y recorridos recursivos para contar y mostrar alertas. |
| Integración Python–C++ | Incorporada como flujo de archivos | `exportar_alertas.py` obtiene estimaciones de los JSON de XGBoost; C++ consume `cpp/examples/predicciones_demo.csv` y prioriza grupos. |
| Deep learning | Opcional | No se añadirá salvo que el docente lo solicite; el modelo actual ya aborda el problema con ML supervisado. |

## Informe requerido

La guía enumera carátula, tabla de contenidos, introducción, resumen, caso de estudio con problema general/específicos, objetivos, antecedentes, requerimientos, análisis/descomposición, implementación, pruebas, resultados, conclusiones, recomendaciones y referencias. El informe de limpieza existente sirve como insumo, pero **no reemplaza el informe final**.

Falta desarrollar el documento final, especialmente:

- Antecedentes de soluciones relacionadas, consultando bases académicas indexadas.
- Requerimientos funcionales y no funcionales.
- Análisis de hardware y software.
- Diseño de componentes y explicación del flujo Python–modelo–C++–interfaz.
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

La guía pide explícitamente un sistema en C++ en una sección y menciona Python y modelos de ML en la estructura del informe. Para cubrir ambos apartados, el proyecto mantiene el modelo y la interfaz web en Python, y usa el módulo C++ para organizar las predicciones mediante programación orientada a objetos, una estructura abstracta y recursividad. La interfaz FastHTML, los gráficos del notebook y Power BI aportan la parte visual; si el docente espera una biblioteca gráfica específicamente en C++, habrá que confirmarlo.
