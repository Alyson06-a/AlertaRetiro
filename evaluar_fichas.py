"""Evalúa el lector contra las etiquetas de las fichas sintéticas."""

import csv
import json

from generar_fichas import OUT
from lector_fichas import leer_ficha


def main():
    with (OUT / "etiquetas.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    correct = {key: 0 for key in ("anio", "total", "retirados")}
    all_correct = 0
    failures = []
    for row in rows:
        try:
            result = leer_ficha((OUT / row["archivo"]).read_bytes())
            matches = {key: result[key] == int(row[key]) for key in correct}
            for key, match in matches.items():
                correct[key] += match
            all_correct += all(matches.values())
            if not all(matches.values()):
                failures.append({"archivo": row["archivo"], "esperado": row, "leido": result})
        except ValueError as exc:
            failures.append({"archivo": row["archivo"], "error": str(exc)})
    summary = {
        "tipo": "fichas sintéticas del mismo diseño; prueba funcional, no validación con documentos reales",
        "fichas": len(rows),
        "tres_campos_correctos": all_correct,
        "exactitud_por_campo": {key: value / len(rows) for key, value in correct.items()},
        "errores": failures,
    }
    (OUT / "evaluacion.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Tres campos correctos: {all_correct}/{len(rows)}")
    print(f"Errores: {len(failures)}. Detalle: {OUT / 'evaluacion.json'}")


if __name__ == "__main__":
    main()
