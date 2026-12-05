"""Cola de prioridad para seleccionar los grupos con mayor riesgo estimado.

La interfaz pública permite cargar puntajes, agregar otro grupo, consultar el
tamaño y extraer el siguiente. El montículo y su orden quedan encapsulados.
"""

from __future__ import annotations

import math
from collections.abc import Iterable


class ColaPrioridadAlertas:
    """Montículo máximo de (puntaje de riesgo, posición original del grupo).

    Si dos grupos tienen igual puntaje, sale primero el que aparecía antes en
    el archivo. Esto hace reproducible la exportación de alertas.
    """

    def __init__(self, puntajes: Iterable[float] = ()) -> None:
        self._monticulo: list[tuple[float, int]] = []
        for posicion, puntaje in enumerate(puntajes):
            self._monticulo.append((self._validar_puntaje(puntaje), posicion))
        self._siguiente_posicion = len(self._monticulo)

        # Construir el montículo cuesta O(n); cada descenso recursivo tiene
        # profundidad O(log n), incluso con cientos de miles de grupos.
        for posicion in range(len(self._monticulo) // 2 - 1, -1, -1):
            self._hundir(posicion)

    def __len__(self) -> int:
        return len(self._monticulo)

    @staticmethod
    def _validar_puntaje(puntaje: float) -> float:
        valor = float(puntaje)
        if not math.isfinite(valor) or not 0 <= valor <= 1:
            raise ValueError("Los puntajes de riesgo deben estar entre 0 y 1.")
        return valor

    @staticmethod
    def _tiene_mayor_prioridad(a: tuple[float, int], b: tuple[float, int]) -> bool:
        return a[0] > b[0] or (a[0] == b[0] and a[1] < b[1])

    def insertar(self, puntaje: float) -> int:
        """Añade un grupo y devuelve su posición asignada, O(log n)."""
        posicion = self._siguiente_posicion
        valor = self._validar_puntaje(puntaje)
        self._siguiente_posicion += 1
        self._monticulo.append((valor, posicion))
        self._subir(len(self._monticulo) - 1)
        return posicion

    def _subir(self, posicion: int) -> None:
        """Restaura recursivamente el orden hacia la raíz tras una inserción."""
        if posicion == 0:
            return
        padre = (posicion - 1) // 2
        if self._tiene_mayor_prioridad(
            self._monticulo[posicion], self._monticulo[padre]
        ):
            self._monticulo[posicion], self._monticulo[padre] = (
                self._monticulo[padre], self._monticulo[posicion]
            )
            self._subir(padre)

    def _hundir(self, posicion: int) -> None:
        """Restaura recursivamente el orden desde un nodo hacia sus hijos."""
        izquierdo = 2 * posicion + 1
        if izquierdo >= len(self._monticulo):
            return

        derecho = izquierdo + 1
        mayor = izquierdo
        if derecho < len(self._monticulo) and self._tiene_mayor_prioridad(
            self._monticulo[derecho], self._monticulo[izquierdo]
        ):
            mayor = derecho

        if self._tiene_mayor_prioridad(
            self._monticulo[mayor], self._monticulo[posicion]
        ):
            self._monticulo[posicion], self._monticulo[mayor] = (
                self._monticulo[mayor], self._monticulo[posicion]
            )
            self._hundir(mayor)

    def extraer_mayor(self) -> int:
        """Devuelve la posición original del grupo con mayor riesgo, O(log n)."""
        if not self._monticulo:
            raise IndexError("No quedan alertas en la cola de prioridad.")

        primero = self._monticulo[0]
        ultimo = self._monticulo.pop()
        if self._monticulo:
            self._monticulo[0] = ultimo
            self._hundir(0)
        return primero[1]
