"""Load the exported JSON models and prepare one group for inference."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb


ROOT = Path(__file__).resolve().parent
MODEL_DIR = ROOT / "models"
SCHEMA_PATH = MODEL_DIR / "esquema_modelo.json"
RISK_PATH = MODEL_DIR / "modelo_riesgo_ganador.json"
RATE_PATH = MODEL_DIR / "modelo_tasa_ganador.json"

NIVELES = [
    "Inicial no escolarizado",
    "Inicial - Cuna",
    "Inicial - Cuna-Jardín",
    "Inicial - Jardín",
    "Primaria",
    "Secundaria",
]
GESTIONES = ["Pública", "Privada"]
PORCENTAJES = [
    "tasa_mujer",
    "tasa_venezolanos",
    "tasa_extranjeros",
    "tasa_sin_dni",
    "tasa_discapacidad",
    "tasa_atraso",
]
NUMERIC_FEATURES = [
    "Edad",
    "log_total",
    "tasa_mujer",
    "tasa_venezolanos",
    "tasa_extranjeros",
    "tasa_sin_dni",
    "tasa_discapacidad",
    "tasa_atraso",
]
CATEGORICAL_FEATURES = ["dsc_nivel", "tipo_gestion"]


class DatosFormularioInvalidos(ValueError):
    """Raised when a group profile is incomplete or outside its valid range."""


class ModeloNoDisponible(RuntimeError):
    """Raised when training has not produced the JSON model artifacts yet."""


def modelo_disponible() -> bool:
    return all(path.exists() for path in (SCHEMA_PATH, RISK_PATH, RATE_PATH))


@lru_cache(maxsize=1)
def _cargar_esquema() -> dict:
    if not modelo_disponible():
        raise ModeloNoDisponible(
            "Aún no hay modelos JSON. Ejecuta el notebook de entrenamiento en Colab "
            "y coloca sus tres archivos JSON dentro de la carpeta models."
        )
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


@lru_cache(maxsize=2)
def _cargar_modelo(ruta: str, formato: str):
    path = Path(ruta)
    if formato == "xgboost_native_json":
        model = xgb.Booster()
        model.load_model(path)
        return model
    if formato == "sklearn_random_forest_tree_json_v1":
        return json.loads(path.read_text(encoding="utf-8"))
    raise ModeloNoDisponible(f"Formato de modelo no reconocido: {formato}")


def _numero(datos: dict, campo: str, minimo: float, maximo: float) -> float:
    try:
        valor = float(datos.get(campo, ""))
    except (TypeError, ValueError):
        raise DatosFormularioInvalidos(f"Ingresa un valor numérico válido para {campo}.")
    if not np.isfinite(valor) or valor < minimo or valor > maximo:
        raise DatosFormularioInvalidos(
            f"{campo} debe estar entre {minimo:g} y {maximo:g}."
        )
    return valor


def _codificar(fila: dict, esquema: dict) -> pd.DataFrame:
    salida = {}
    for nombre in NUMERIC_FEATURES:
        valor = fila.get(nombre)
        if valor is None or not np.isfinite(float(valor)):
            valor = esquema["numeric_medians"][nombre]
        salida[f"num_{nombre}"] = [float(valor)]
    for nombre in CATEGORICAL_FEATURES:
        valor = str(fila[nombre])
        categorias = esquema["categories"][nombre]
        for indice, categoria in enumerate(categorias):
            salida[f"cat_{nombre}_{indice:02d}"] = [int(valor == categoria)]
    return pd.DataFrame(salida, columns=esquema["encoded_features"])


def _predecir_forest_json(modelo: dict, fila: np.ndarray) -> float:
    valores = []
    for arbol in modelo["trees"]:
        nodo = 0
        while arbol["children_left"][nodo] != -1:
            indice = arbol["feature"][nodo]
            if fila[indice] <= arbol["threshold"][nodo]:
                nodo = arbol["children_left"][nodo]
            else:
                nodo = arbol["children_right"][nodo]
        valores.append(arbol["leaf_value"][nodo])
    return float(np.mean(valores))


def _predecir(modelo: dict, artefacto: dict, features: pd.DataFrame) -> float:
    loaded = _cargar_modelo(str(MODEL_DIR / artefacto["file"]), artefacto["format"])
    if artefacto["format"] == "xgboost_native_json":
        matrix = xgb.DMatrix(features, feature_names=features.columns.tolist())
        return float(loaded.predict(matrix)[0])
    return _predecir_forest_json(loaded, features.to_numpy(dtype=float)[0])


def _calibrar(probabilidad: float, calibracion: dict) -> float:
    p = float(np.clip(probabilidad, 1e-6, 1 - 1e-6))
    logit = np.log(p / (1 - p))
    valor = calibracion["slope"] * logit + calibracion["intercept"]
    return float(1 / (1 + np.exp(-np.clip(valor, -35, 35))))


def predecir_tasa_retiro(datos: dict) -> dict:
    nivel = str(datos.get("dsc_nivel", "")).strip()
    gestion = str(datos.get("tipo_gestion", "")).strip()
    if nivel not in NIVELES:
        raise DatosFormularioInvalidos("Selecciona un nivel educativo válido.")
    if gestion not in GESTIONES:
        raise DatosFormularioInvalidos("Selecciona un tipo de gestión válido.")

    edad = _numero(datos, "Edad", 3, 100)
    total = _numero(datos, "TotalEstudiantes", 5, 1_000_000)
    porcentajes = {campo: _numero(datos, campo, 0, 100) / 100 for campo in PORCENTAJES}
    fila = {
        "Edad": edad,
        "log_total": float(np.log1p(total)),
        **porcentajes,
        "dsc_nivel": nivel,
        "tipo_gestion": gestion,
    }
    esquema = _cargar_esquema()
    features = _codificar(fila, esquema)
    risk_raw = _predecir(esquema, esquema["risk_artifact"], features)
    risk = _calibrar(risk_raw, esquema["calibration"])
    conditional_rate = float(np.clip(
        _predecir(esquema, esquema["conditional_rate_artifact"], features), 0, 1
    ))
    expected_rate = float(np.clip(risk * conditional_rate, 0, 1))
    return {
        "tasa_retiro": expected_rate,
        "porcentaje": expected_rate * 100,
        "riesgo_porcentaje": risk * 100,
        "tasa_condicional_porcentaje": conditional_rate * 100,
        "total_estudiantes": int(total),
    }
