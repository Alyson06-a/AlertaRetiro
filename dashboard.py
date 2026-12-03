"""Aggregations and model metrics for the AlertaRetiro dashboard."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "processed" / "MTE_limpio.csv"
METRICS_PATH = ROOT / "models" / "metricas_modelos.json"

DASHBOARD_COLUMNS = [
    "anio",
    "dsc_nivel",
    "tipo_gestion",
    "Edad",
    "TotalEstudiantes",
    "Retirado",
]
AGE_BANDS = ["0–5 años", "6–11 años", "12–17 años", "18 años o más"]


@lru_cache(maxsize=1)
def _load_data() -> pd.DataFrame:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"No se encontró el dataset limpio: {DATA_PATH}")
    frame = pd.read_csv(DATA_PATH, usecols=DASHBOARD_COLUMNS, low_memory=False)
    frame["anio"] = pd.to_numeric(frame["anio"], errors="coerce")
    frame["Edad"] = pd.to_numeric(frame["Edad"], errors="coerce")
    frame["TotalEstudiantes"] = pd.to_numeric(
        frame["TotalEstudiantes"], errors="coerce"
    ).fillna(0)
    frame["Retirado"] = pd.to_numeric(frame["Retirado"], errors="coerce").fillna(0)
    frame = frame.dropna(subset=["anio", "Edad", "dsc_nivel", "tipo_gestion"])
    frame["anio"] = frame["anio"].astype(int)
    frame["Tramo de edad"] = pd.cut(
        frame["Edad"],
        bins=[-float("inf"), 5, 11, 17, float("inf")],
        labels=AGE_BANDS,
    )
    return frame


@lru_cache(maxsize=1)
def _load_model_metrics() -> dict:
    if not METRICS_PATH.exists():
        return {}
    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))


def dashboard_options() -> dict:
    frame = _load_data()
    return {
        "niveles": sorted(frame["dsc_nivel"].dropna().unique().tolist()),
        "gestiones": sorted(frame["tipo_gestion"].dropna().unique().tolist()),
    }


def _weighted_rate_rows(frame: pd.DataFrame, dimension: str) -> list[dict]:
    if frame.empty:
        return []
    grouped = (
        frame.groupby(dimension, observed=False, dropna=False)
        .agg(
            estudiantes=("TotalEstudiantes", "sum"),
            retirados=("Retirado", "sum"),
            grupos=("Retirado", "size"),
        )
        .reset_index()
    )
    rows = []
    for _, row in grouped.iterrows():
        label = row[dimension]
        if pd.isna(label):
            continue
        students = float(row["estudiantes"])
        withdrawn = float(row["retirados"])
        rows.append(
            {
                "label": str(label),
                "rate": (withdrawn / students * 100) if students else 0.0,
                "students": int(students),
                "withdrawn": int(withdrawn),
                "groups": int(row["grupos"]),
            }
        )
    return rows


def dashboard_summary(nivel: str = "", gestion: str = "") -> dict:
    """Return weighted rates and counts for the selected education group filters."""
    frame = _load_data()
    if nivel and nivel in frame["dsc_nivel"].values:
        frame = frame.loc[frame["dsc_nivel"] == nivel]
    if gestion and gestion in frame["tipo_gestion"].values:
        frame = frame.loc[frame["tipo_gestion"] == gestion]

    total_groups = int(len(frame))
    students = int(frame["TotalEstudiantes"].sum())
    withdrawn = int(frame["Retirado"].sum())
    groups_with_withdrawal = int((frame["Retirado"] > 0).sum())
    weighted_rate = (withdrawn / students * 100) if students else 0.0
    event_share = (groups_with_withdrawal / total_groups * 100) if total_groups else 0.0

    # The annual comparison always keeps both years so a selected education level
    # or management type can still be compared over time.
    return {
        "total_groups": total_groups,
        "students": students,
        "withdrawn": withdrawn,
        "groups_with_withdrawal": groups_with_withdrawal,
        "event_share": event_share,
        "weighted_rate": weighted_rate,
        "annual": _weighted_rate_rows(frame, "anio"),
        "by_level": _weighted_rate_rows(frame, "dsc_nivel"),
        "by_management": _weighted_rate_rows(frame, "tipo_gestion"),
        "by_age": _weighted_rate_rows(frame, "Tramo de edad"),
        "model_metrics": _load_model_metrics(),
    }
