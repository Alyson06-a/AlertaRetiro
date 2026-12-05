"""Genera fichas sintéticas etiquetadas desde registros agregados del CSV limpio."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import pandas as pd
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data/processed/MTE_limpio.csv"
OUT = ROOT / "data/fichas_demo"


def font(size: int):
    for path in (Path("C:/Windows/Fonts/segoeuib.ttf"), Path("C:/Windows/Fonts/arialbd.ttf")):
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default()


def draw_ficha(anio: int, total: int, retirados: int, path: Path):
    img = Image.new("RGB", (900, 540), "#ffffff")
    d = ImageDraw.Draw(img)
    d.rectangle((25, 25, 875, 515), outline="#dddddd", width=3)
    d.rectangle((25, 25, 875, 105), fill="#e30613")
    d.text((65, 43), "FICHA DE GRUPO EDUCATIVO", font=font(36), fill="white")
    for y, label, value in ((155, "ANIO", anio), (255, "TOTAL ESTUDIANTES", total), (355, "RETIRADOS", retirados)):
        d.text((70, y), f"{label}: {value}", font=font(43), fill="#202020")
    d.text((70, 465), "Ejemplo sintetico de datos agregados", font=font(22), fill="#777777")
    img.save(path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=30)
    args = parser.parse_args()
    if not 1 <= args.count <= 200:
        raise ValueError("Usa entre 1 y 200 fichas.")
    frame = pd.read_csv(DATA, usecols=["anio", "TotalEstudiantes", "Retirado"])
    frame = frame[["anio", "TotalEstudiantes", "Retirado"]]
    frame = frame[(frame.TotalEstudiantes > 0) & (frame.Retirado >= 0) & (frame.Retirado <= frame.TotalEstudiantes)]
    frame = frame.sample(n=min(args.count, len(frame)), random_state=42)
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for i, row in enumerate(frame.itertuples(index=False), 1):
        name = f"ficha_{i:03d}.png"
        year, total, retired = map(int, row)
        draw_ficha(year, total, retired, OUT / name)
        rows.append({"archivo": name, "anio": year, "total": total, "retirados": retired})
    with (OUT / "etiquetas.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["archivo", "anio", "total", "retirados"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Generadas {len(rows)} fichas y etiquetas en {OUT}")


if __name__ == "__main__":
    main()
