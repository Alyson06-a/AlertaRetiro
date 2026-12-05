"""Compare direct and two-stage rate estimates, and train a group risk model."""

from __future__ import annotations

import json
import math
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from xgboost import XGBClassifier, XGBRegressor


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "processed" / "MTE_limpio.csv"
MODEL_DIR = ROOT / "models"
TARGET = "tasa_retiro"
TRAIN_YEAR = 2023
TEST_YEAR = 2024
RANDOM_STATE = 42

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
RAW_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
REQUIRED_COLUMNS = [
    "anio",
    "TotalEstudiantes",
    "Retirado",
    "Edad",
    "Mujer",
    "Venezolanos",
    "Extranjeros",
    "DNI_SinValidar",
    "No_DNI",
    "Discapacidad",
    "tot_atraso",
    "dsc_nivel",
    "tipo_gestion",
]


def _logit(probability: np.ndarray) -> np.ndarray:
    clipped = np.clip(np.asarray(probability, dtype=float), 1e-6, 1 - 1e-6)
    return np.log(clipped / (1 - clipped))


def calibrate_probability(probability: np.ndarray, slope: float, intercept: float) -> np.ndarray:
    values = slope * _logit(probability) + intercept
    return 1 / (1 + np.exp(-np.clip(values, -35, 35)))


def prepare_data(df: pd.DataFrame) -> pd.DataFrame:
    missing = sorted(set(REQUIRED_COLUMNS) - set(df.columns))
    if missing:
        raise ValueError(f"Faltan columnas en MTE_limpio.csv: {', '.join(missing)}")

    count_columns = [
        "TotalEstudiantes", "Retirado", "Mujer", "Venezolanos", "Extranjeros",
        "DNI_SinValidar", "No_DNI", "Discapacidad", "tot_atraso",
    ]
    for column in ["anio", "Edad", *count_columns]:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    df = df.dropna(subset=["anio", *count_columns]).copy()
    df = df[df["TotalEstudiantes"] > 0].copy()
    denominator = df["TotalEstudiantes"]
    # Rebuild predictor rates from the preserved counts. The cleaning notebook
    # imputes extreme values for descriptive analysis using both years; these
    # model inputs deliberately bypass those adjusted rates.
    df["tasa_mujer"] = df["Mujer"] / denominator
    df["tasa_venezolanos"] = df["Venezolanos"] / denominator
    df["tasa_extranjeros"] = df["Extranjeros"] / denominator
    df["tasa_sin_dni"] = (df["DNI_SinValidar"] + df["No_DNI"]) / denominator
    df["tasa_discapacidad"] = df["Discapacidad"] / denominator
    df["tasa_atraso"] = df["tot_atraso"] / denominator
    for column in [name for name in NUMERIC_FEATURES if name.startswith("tasa_")]:
        df[column] = df[column].clip(0, 1)
    df[TARGET] = df["Retirado"] / denominator
    df = df[df[TARGET].between(0, 1)].copy()
    df["log_total"] = np.log1p(df["TotalEstudiantes"])
    for column in CATEGORICAL_FEATURES:
        df[column] = df[column].astype("string").fillna("Desconocido").str.strip()
        df.loc[df[column] == "", column] = "Desconocido"
    return df


def fit_feature_schema(train: pd.DataFrame) -> dict:
    medians = {
        name: float(pd.to_numeric(train[name], errors="coerce").median())
        for name in NUMERIC_FEATURES
    }
    categories = {}
    for name in CATEGORICAL_FEATURES:
        values = sorted(train[name].astype(str).unique().tolist())
        if "Desconocido" not in values:
            values.append("Desconocido")
        categories[name] = values

    encoded_names = [f"num_{name}" for name in NUMERIC_FEATURES]
    for name in CATEGORICAL_FEATURES:
        encoded_names.extend(f"cat_{name}_{index:02d}" for index in range(len(categories[name])))
    return {
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "numeric_medians": medians,
        "categories": categories,
        "encoded_features": encoded_names,
    }


def encode_features(df: pd.DataFrame, schema: dict) -> pd.DataFrame:
    result = pd.DataFrame(index=df.index)
    for name in NUMERIC_FEATURES:
        values = pd.to_numeric(df[name], errors="coerce")
        result[f"num_{name}"] = values.fillna(schema["numeric_medians"][name]).astype(float)
    for name in CATEGORICAL_FEATURES:
        values = df[name].astype(str)
        for index, category in enumerate(schema["categories"][name]):
            result[f"cat_{name}_{index:02d}"] = (values == category).astype(np.int8)
    return result[schema["encoded_features"]]


def classifier_metrics(y_true: np.ndarray, score: np.ndarray) -> dict:
    y = np.asarray(y_true, dtype=np.int8)
    p = np.asarray(score, dtype=float)
    k = max(1, int(math.ceil(0.10 * len(y))))
    top = np.argsort(p)[-k:]
    return {
        "average_precision": float(average_precision_score(y, p)),
        "roc_auc": float(roc_auc_score(y, p)),
        "brier_score": float(brier_score_loss(y, p)),
        "precision_top_10_percent": float(y[top].mean()),
        "recall_top_10_percent": float(y[top].sum() / max(1, y.sum())),
        "event_prevalence": float(y.mean()),
        "groups_in_top_10_percent": int(k),
    }


def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    y = np.asarray(y_true, dtype=float)
    pred = np.clip(np.asarray(y_pred, dtype=float), 0, 1)
    return {
        "mae": float(mean_absolute_error(y, pred)),
        "mae_percentage_points": float(mean_absolute_error(y, pred) * 100),
        "rmse": float(np.sqrt(mean_squared_error(y, pred))),
        "rmse_percentage_points": float(np.sqrt(mean_squared_error(y, pred)) * 100),
        "r2": float(r2_score(y, pred)),
    }


def _save_estimator_json(estimator, path: Path, task: str) -> dict:
    """Save XGBoost in its native JSON format or a portable RF tree JSON."""
    if hasattr(estimator, "get_booster"):
        estimator.get_booster().save_model(path)
        return {"format": "xgboost_native_json", "task": task, "file": path.name}

    trees = []
    for fitted_tree in estimator.estimators_:
        tree = fitted_tree.tree_
        if task == "classification":
            class_index = int(np.flatnonzero(estimator.classes_ == 1)[0])
            raw = tree.value[:, 0, :]
            denom = raw.sum(axis=1)
            leaf_values = np.divide(
                raw[:, class_index], denom,
                out=np.zeros(len(raw), dtype=float), where=denom != 0,
            )
        else:
            leaf_values = tree.value[:, 0, 0]
        trees.append({
            "children_left": tree.children_left.astype(int).tolist(),
            "children_right": tree.children_right.astype(int).tolist(),
            "feature": tree.feature.astype(int).tolist(),
            "threshold": tree.threshold.astype(float).tolist(),
            "leaf_value": np.asarray(leaf_values, dtype=float).tolist(),
        })
    payload = {
        "format": "sklearn_random_forest_tree_json_v1",
        "task": task,
        "classes": [int(value) for value in estimator.classes_]
        if task == "classification" else None,
        "trees": trees,
    }
    path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    return {"format": payload["format"], "task": task, "file": path.name}


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"No se encontró {DATA_PATH}. Ejecuta primero el notebook de limpieza "
            "y coloca MTE_limpio.csv en data/processed/."
        )

    df = prepare_data(pd.read_csv(DATA_PATH, low_memory=False))
    train = df[df["anio"] == TRAIN_YEAR].copy()
    test = df[df["anio"] == TEST_YEAR].copy()
    if train.empty or test.empty:
        raise ValueError(f"Se necesitan datos de {TRAIN_YEAR} y {TEST_YEAR}.")

    # Calibrate event scores on a held-out portion of 2023. Compare every
    # candidate on 2024, which is a temporal comparison rather than a fully
    # independent test after model selection.
    fit_part, calibration_part = train_test_split(
        train, test_size=0.20, random_state=RANDOM_STATE,
        stratify=(train["Retirado"] > 0),
    )
    schema = fit_feature_schema(fit_part)
    x_fit = encode_features(fit_part, schema)
    x_calibration = encode_features(calibration_part, schema)
    x_train = encode_features(train, schema)
    x_test = encode_features(test, schema)
    y_fit_event = (fit_part["Retirado"].to_numpy() > 0).astype(np.int8)
    y_calibration_event = (calibration_part["Retirado"].to_numpy() > 0).astype(np.int8)
    y_test_event = (test["Retirado"].to_numpy() > 0).astype(np.int8)

    negative_count = int((y_fit_event == 0).sum())
    positive_count = int(y_fit_event.sum())
    classifiers = {
        "random_forest": RandomForestClassifier(
            n_estimators=160, max_features=0.8, max_depth=18,
            min_samples_leaf=5, class_weight="balanced_subsample",
            n_jobs=-1, random_state=RANDOM_STATE,
        ),
        "xgboost": XGBClassifier(
            n_estimators=180, max_depth=5, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8, reg_lambda=2.0,
            scale_pos_weight=negative_count / max(1, positive_count),
            objective="binary:logistic", eval_metric="aucpr", tree_method="hist",
            n_jobs=-1, random_state=RANDOM_STATE,
        ),
    }
    regressors = {
        "random_forest": RandomForestRegressor(
            n_estimators=160, max_features=0.8, max_depth=18,
            min_samples_leaf=5, n_jobs=-1, random_state=RANDOM_STATE,
        ),
        "xgboost": XGBRegressor(
            n_estimators=180, max_depth=5, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8, reg_lambda=2.0,
            objective="reg:squarederror", tree_method="hist",
            n_jobs=-1, random_state=RANDOM_STATE,
        ),
    }

    classifier_results = {}
    classifier_fits = {}
    calibrators = {}
    test_risk_scores = {}
    for name, model in classifiers.items():
        model.fit(x_fit, y_fit_event)
        calibration_raw = model.predict_proba(x_calibration)[:, 1]
        calibration_model = LogisticRegression(max_iter=1000)
        calibration_model.fit(_logit(calibration_raw).reshape(-1, 1), y_calibration_event)
        raw_test = model.predict_proba(x_test)[:, 1]
        score = calibrate_probability(
            raw_test,
            float(calibration_model.coef_[0, 0]),
            float(calibration_model.intercept_[0]),
        )
        classifier_results[name] = classifier_metrics(y_test_event, score)
        classifier_fits[name] = model
        calibrators[name] = {
            "slope": float(calibration_model.coef_[0, 0]),
            "intercept": float(calibration_model.intercept_[0]),
        }
        test_risk_scores[name] = score

    # Choose the risk model by average precision because the positive class is rare.
    risk_winner = max(
        classifier_results,
        key=lambda name: (
            classifier_results[name]["average_precision"],
            classifier_results[name]["recall_top_10_percent"],
        ),
    )

    positive_train = train[train["Retirado"] > 0].copy()
    positive_test = test[test["Retirado"] > 0].copy()
    x_positive_train = encode_features(positive_train, schema)
    y_positive_train = positive_train[TARGET].to_numpy(dtype=float)
    x_positive_test = encode_features(positive_test, schema)
    y_positive_test = positive_test[TARGET].to_numpy(dtype=float)

    regressor_results = {}
    regressor_fits = {}
    expected_rate_results = {}
    for name, model in regressors.items():
        model.fit(x_positive_train, y_positive_train)
        conditional_test = np.clip(model.predict(x_test), 0, 1)
        risk_score = test_risk_scores[name]
        expected_rate = np.clip(risk_score * conditional_test, 0, 1)
        conditional_positive = np.clip(model.predict(x_positive_test), 0, 1)
        regressor_results[name] = regression_metrics(y_positive_test, conditional_positive)
        expected_rate_results[name] = regression_metrics(test[TARGET].to_numpy(), expected_rate)
        regressor_fits[name] = model

    # Retain the two-stage estimate as a comparison, not as the app's rate output.
    conditional_winner = min(
        regressor_results,
        key=lambda name: regressor_results[name]["mae"],
    )
    y_test_rate = test[TARGET].to_numpy(dtype=float)
    baseline_zero = regression_metrics(y_test_rate, np.zeros(len(y_test_rate)))
    selected_risk = test_risk_scores[risk_winner]
    selected_positive_rate = np.clip(regressor_fits[conditional_winner].predict(x_test), 0, 1)
    selected_expected_rate = np.clip(selected_risk * selected_positive_rate, 0, 1)
    expected_rate_results["modelo_hibrido_ganador"] = regression_metrics(
        y_test_rate, selected_expected_rate
    )

    # As in MiingresoPeru, fit the rate directly. Both 2023 and 2024 remain in
    # the cleaned CSV, but only 2023 rows are used for model fitting.
    direct_rate_results = {}
    direct_rate_fits = {}
    for name, model in {
        "random_forest": RandomForestRegressor(
            n_estimators=160, max_features=0.8, max_depth=18,
            min_samples_leaf=5, n_jobs=-1, random_state=RANDOM_STATE,
        ),
        "xgboost": XGBRegressor(
            n_estimators=180, max_depth=5, learning_rate=0.05,
            subsample=0.8, colsample_bytree=0.8, reg_lambda=2.0,
            objective="reg:squarederror", tree_method="hist",
            n_jobs=-1, random_state=RANDOM_STATE,
        ),
    }.items():
        model.fit(x_train, train[TARGET].to_numpy(dtype=float))
        direct_rate_results[name] = regression_metrics(y_test_rate, model.predict(x_test))
        direct_rate_fits[name] = model
    # RMSE gives extra weight to the larger missed rates; differences are small.
    direct_winner = min(direct_rate_results, key=lambda name: direct_rate_results[name]["rmse"])

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    risk_artifact = _save_estimator_json(
        classifier_fits[risk_winner], MODEL_DIR / "modelo_riesgo_ganador.json", "classification"
    )
    rate_artifact = _save_estimator_json(
        direct_rate_fits[direct_winner], MODEL_DIR / "modelo_tasa_ganador.json", "regression"
    )
    schema["calibration"] = calibrators[risk_winner]
    schema["selected_risk_model"] = risk_winner
    schema["selected_rate_model"] = direct_winner
    schema["risk_artifact"] = risk_artifact
    schema["direct_rate_artifact"] = rate_artifact
    schema["target"] = TARGET
    schema["target_description"] = "tasa_retiro = Retirado / TotalEstudiantes"
    schema["risk_description"] = "Puntaje calibrado para Retirado > 0"
    schema["train_year"] = TRAIN_YEAR
    schema["test_year"] = TEST_YEAR
    (MODEL_DIR / "esquema_modelo.json").write_text(
        json.dumps(schema, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    summary = {
        "project": "AlertaRetiro Perú",
        "approach": "clasificador de riesgo y regresor directo de tasa; dos etapas como comparación",
        "target": TARGET,
        "train_year": TRAIN_YEAR,
        "test_year": TEST_YEAR,
        "train_rows": int(len(train)),
        "calibration_rows": int(len(calibration_part)),
        "test_rows": int(len(test)),
        "positive_train_groups": int((train["Retirado"] > 0).sum()),
        "positive_test_groups": int((test["Retirado"] > 0).sum()),
        "features": RAW_FEATURES,
        "risk_selection_metric": "average_precision",
        "rate_selection_metric": "rmse of direct rate on all 2024 groups",
        "selected_risk_model": risk_winner,
        "selected_rate_model": direct_winner,
        "selected_conditional_model_for_comparison": conditional_winner,
        "model_feature_preprocessing": "Las proporciones de entrada se recalculan desde conteos originales conservados en MTE_limpio.csv; no se usan las proporciones con valores atípicos imputados sobre ambos años.",
        "risk_metrics_2024": classifier_results,
        "conditional_rate_metrics_2024": regressor_results,
        "expected_rate_metrics_2024": expected_rate_results,
        "direct_rate_metrics_2024": direct_rate_results,
        "zero_rate_baseline_2024": baseline_zero,
        "model_artifacts": {"risk": risk_artifact, "direct_rate": rate_artifact},
        "limitations": [
            "La evaluación reserva 2024 como periodo de prueba y usa 2023 para ajustar/calibrar.",
            "Las filas representan grupos agregados de estudiantes, no personas individuales.",
            "Una institución puede aparecer en ambos años; la prueba mide proyección temporal y no generalización a instituciones nuevas.",
            "Se eligieron los modelos usando métricas de 2024; la comparación con ese mismo año es exploratoria y no una prueba independiente posterior a la selección.",
            "El puntaje se calibra con una partición aleatoria de 2023; cambios de distribución en años futuros pueden afectar la calibración.",
            "Una asociación predictiva no demuestra causalidad ni identifica por sí sola la causa del retiro.",
        ],
    }
    (MODEL_DIR / "metricas_modelos.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    bundle_path = MODEL_DIR / "alerta_retiro_modelos_json.zip"
    with ZipFile(bundle_path, "w", compression=ZIP_DEFLATED) as bundle:
        for filename in [
            "modelo_riesgo_ganador.json",
            "modelo_tasa_ganador.json",
            "esquema_modelo.json",
            "metricas_modelos.json",
        ]:
            bundle.write(MODEL_DIR / filename, arcname=filename)

    print(f"Entrenamiento: {len(train):,} grupos de {TRAIN_YEAR}")
    print(f"Evaluación temporal: {len(test):,} grupos de {TEST_YEAR}")
    print(f"Modelo de riesgo seleccionado por average precision: {risk_winner}")
    print(f"Modelo de tasa directa seleccionado por RMSE: {direct_winner}")
    print("Riesgo (2024):")
    for name, metrics in classifier_results.items():
        print(
            f"  {name}: AP={metrics['average_precision']:.4f}, "
            f"ROC-AUC={metrics['roc_auc']:.4f}, "
            f"recall@10%={metrics['recall_top_10_percent']:.4f}"
        )
    print("Tasa en todos los grupos de 2024 (MAE / RMSE, puntos porcentuales):")
    for name, result in {**direct_rate_results,
                         "dos_etapas": expected_rate_results["modelo_hibrido_ganador"],
                         "tasa_cero": baseline_zero}.items():
        print(f"  {name}: {result['mae_percentage_points']:.3f} / "
              f"{result['rmse_percentage_points']:.3f}")
    print(f"Artefactos JSON guardados en: {MODEL_DIR}")
    print(f"Paquete listo para descargar: {bundle_path.name}")


if __name__ == "__main__":
    main()
