"""OCR neuronal para fichas de conteos agregados; no modifica el predictor."""

from __future__ import annotations

import io
import re
from functools import lru_cache

import numpy as np
from PIL import Image, UnidentifiedImageError

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 12_000_000
FIELDS = {"anio": ("ANIO", "AÑO"), "total": ("TOTAL", "ESTUDIANTES"), "retirados": ("RETIRADOS", "RETIROS")}


@lru_cache(maxsize=1)
def _engine():
    from rapidocr import RapidOCR
    return RapidOCR()


def leer_ficha(contenido: bytes) -> dict:
    if not contenido or len(contenido) > MAX_BYTES:
        raise ValueError("La imagen debe pesar entre 1 byte y 5 MB.")
    try:
        image = Image.open(io.BytesIO(contenido))
        if image.width * image.height > MAX_PIXELS:
            raise ValueError("La imagen supera el límite de 12 millones de píxeles.")
        image = image.convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("Sube una imagen PNG o JPEG válida.") from exc

    result = _engine()(np.asarray(image))
    boxes = result.boxes if result.boxes is not None else []
    lines = list(zip(result.txts or (), result.scores or (), boxes))
    found = {}
    labels_without_value = []
    numbers_without_label = []
    for raw, score, box in lines:
        normalized = raw.upper().replace("Ñ", "N").replace("O", "0")
        # Match labels with OCR-tolerant O→0 normalization, but extract numbers
        # from the original text so a lone label like AÑO is not read as zero.
        digits = re.findall(r"\d+", raw)
        if re.fullmatch(r"\s*\d+\s*", normalized):
            numbers_without_label.append((int(normalized), float(score), box))
        for field, labels in FIELDS.items():
            if field in found:
                continue
            if any(label.replace("Ñ", "N").replace("O", "0") in normalized for label in labels):
                if digits:
                    found[field] = (int(digits[-1]), float(score))
                else:
                    labels_without_value.append((field, float(score), box))
                break
    # Some forms put labels and values in separate table columns. Match only a
    # numeric block to the right of a label and on the same visual row.
    for field, label_score, label_box in labels_without_value:
        if field in found:
            continue
        label_points = np.asarray(label_box, dtype=float)
        label_right = float(label_points[:, 0].max())
        label_top = float(label_points[:, 1].min())
        label_bottom = float(label_points[:, 1].max())
        label_mid = (label_top + label_bottom) / 2
        tolerance = max(12.0, (label_bottom - label_top) * 0.75)
        candidates = []
        for value, value_score, value_box in numbers_without_label:
            value_points = np.asarray(value_box, dtype=float)
            value_left = float(value_points[:, 0].min())
            value_mid = float((value_points[:, 1].min() + value_points[:, 1].max()) / 2)
            distance_y = abs(value_mid - label_mid)
            if value_left > label_right and distance_y <= tolerance:
                candidates.append((distance_y, value_left - label_right, value, value_score))
        if candidates:
            _, _, value, value_score = min(candidates)
            found[field] = (value, min(label_score, value_score))
    if len(found) != 3:
        raise ValueError("No se pudieron leer los tres campos. Usa una ficha con AÑO, TOTAL y RETIRADOS bien visibles.")
    values = {key: value for key, (value, _) in found.items()}
    if not (2023 <= values["anio"] <= 2100) or values["total"] <= 0 or not (0 <= values["retirados"] <= values["total"]):
        raise ValueError("Las cifras leídas no son coherentes. Revísalas manualmente.")
    confidence = min(score for _, score in found.values())
    if confidence < 0.60:
        raise ValueError("La lectura tiene baja confianza. Revisa la imagen y vuelve a intentarlo.")
    return {**values, "tasa": values["retirados"] / values["total"] * 100, "confianza": confidence}
