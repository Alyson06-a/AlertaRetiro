# Estructura de prioridad de alertas

## Función en el proyecto

El modelo produce un puntaje de riesgo para cada grupo educativo. Al exportar
alertas, `exportar_alertas.py` pasa esos puntajes a `ColaPrioridadAlertas` y
extrae primero los grupos con mayor puntaje. De esta manera, una persona puede
revisar los grupos priorizados sin interpretar que el sistema predice el destino
de un estudiante individual.

## Requisitos de programación aplicados

- **Programación orientada a objetos:** `ColaPrioridadAlertas` reúne los datos
  del montículo y las operaciones que los modifican en una clase de Python.
- **Tipo de dato abstracto:** el código que exporta alertas usa `len(cola)` y
  `cola.extraer_mayor()`. También está disponible `cola.insertar(puntaje)` para
  añadir otro grupo. El exportador no necesita manipular el arreglo interno.
- **Recursividad:** `_hundir()` compara un nodo con sus hijos y se llama a sí
  mismo cuando debe continuar el descenso. `_subir()` hace lo mismo hacia el
  padre tras insertar un grupo. Ambos procesos terminan al llegar a una hoja o
  a la raíz, o cuando el orden ya es correcto.
- **Funciones:** la validación del puntaje y la comparación de prioridades son
  funciones pequeñas de la clase, separadas del cálculo de predicciones.

## Estructura y costo

Se utiliza un montículo máximo. Al cargar los `n` puntajes de una ejecución,
la construcción cuesta O(n). Cada extracción cuesta O(log n), por lo que
obtener las primeras `k` alertas cuesta O(n + k log n). La recursión alcanza
una profundidad O(log n), adecuada para la cantidad de grupos del dataset.
En caso de empate, sale primero el grupo que aparecía antes en el CSV.

## Evidencia para la exposición

Ejecutar `python exportar_alertas.py --year 2024 --limit 5` genera un CSV con
los cinco grupos de mayor puntaje. Mostrar en el código la creación de la cola
y las llamadas a `extraer_mayor()`, y explicar cómo `_hundir()` mantiene el
orden después de cada extracción. Esta demostración acredita POO, TDA y
recursividad dentro del flujo real de la aplicación.
