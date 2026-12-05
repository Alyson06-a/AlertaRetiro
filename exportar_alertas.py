"""Exporta y prioriza predicciones de retiro escolar usando Python."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

from prioridad_alertas import ColaPrioridadAlertas
from train_models import calibrate_probability, encode_features, prepare_data


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "processed" / "MTE_limpio.csv"
MODEL_DIR = ROOT / "models"
DEFAULT_OUTPUT = ROOT / "data" / "processed" / "alertas_priorizadas.csv"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Exporta predicciones de riesgo ordenadas por prioridad usando Python."
    )
    parser.add_argument("--year", type=int, default=2024)
    parser.add_argument("--limit", type=int, default=1000,
                        help="Máximo de grupos exportados; usa 0 para exportarlos todos.")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    if not DATA_PATH.exists():
        raise FileNotFoundError(f"No se encontró el CSV limpio: {DATA_PATH}")

    schema = json.loads((MODEL_DIR / "esquema_modelo.json").read_text(encoding="utf-8"))
    risk_meta = schema["risk_artifact"]
    rate_meta = schema["conditional_rate_artifact"]
    if risk_meta["format"] != "xgboost_native_json" or rate_meta["format"] != "xgboost_native_json":
        raise ValueError("Este exportador requiere modelos XGBoost en JSON nativo.")

    data = prepare_data(pd.read_csv(DATA_PATH, low_memory=False))
    data = data[data["anio"] == args.year].copy()
    if data.empty:
        raise ValueError(f"No hay registros del año {args.year}.")

    features = encode_features(data, schema)
    matrix = xgb.DMatrix(features, feature_names=features.columns.tolist())
    risk_model = xgb.Booster()
    risk_model.load_model(MODEL_DIR / risk_meta["file"])
    rate_model = xgb.Booster()
    rate_model.load_model(MODEL_DIR / rate_meta["file"])

    risk_raw = risk_model.predict(matrix)
    calibration = schema["calibration"]
    risk = calibrate_probability(
        risk_raw, calibration["slope"], calibration["intercept"]
    )
    conditional_rate = np.clip(rate_model.predict(matrix), 0, 1)
    expected_rate = np.clip(risk * conditional_rate, 0, 1)

    output = pd.DataFrame({
        "cod_mod": data["cod_mod"].astype("Int64").astype(str).to_numpy(),
        "dsc_nivel": data["dsc_nivel"].astype(str).to_numpy(),
        "tipo_gestion": data["tipo_gestion"].astype(str).to_numpy(),
        "riesgo_porcentaje": risk * 100,
        "tasa_esperada_porcentaje": expected_rate * 100,
    })
    cola = ColaPrioridadAlertas(risk)
    cantidad = len(cola) if args.limit <= 0 else min(args.limit, len(cola))
    posiciones = [cola.extraer_mayor() for _ in range(cantidad)]
    output = output.iloc[posiciones].reset_index(drop=True)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(args.output, index=False, encoding="utf-8")
    print(f"Exportadas {len(output):,} predicciones de {args.year} a {args.output}")


if __name__ == "__main__":
    main()
