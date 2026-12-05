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
    lines = list(zip(result.txts or (), result.scores or ()))
    found = {}
    for raw, score in lines:
        normalized = raw.upper().replace("Ñ", "N").replace("O", "0")
        digits = re.findall(r"\d+", normalized)
        if not digits:
            continue
        for field, labels in FIELDS.items():
            if field in found:
                continue
            if any(label.replace("Ñ", "N").replace("O", "0") in normalized for label in labels):
                found[field] = (int(digits[-1]), float(score))
                break
    if len(found) != 3:
        raise ValueError("No se pudieron leer los tres campos. Usa una ficha con AÑO, TOTAL y RETIRADOS bien visibles.")
    values = {key: value for key, (value, _) in found.items()}
    if not (2023 <= values["anio"] <= 2100) or values["total"] <= 0 or not (0 <= values["retirados"] <= values["total"]):
        raise ValueError("Las cifras leídas no son coherentes. Revísalas manualmente.")
    confidence = min(score for _, score in found.values())
    if confidence < 0.60:
        raise ValueError("La lectura tiene baja confianza. Revisa la imagen y vuelve a intentarlo.")
    return {**values, "tasa": values["retirados"] / values["total"] * 100, "confianza": confidence}
