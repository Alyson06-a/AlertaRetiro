# Lector de fichas agregadas con OCR neuronal

**Estado: prototipo implementado.** Se presenta en `/lector-fichas` de la aplicación. La página permite descargar una ficha de ejemplo, subir una imagen PNG/JPEG y revisar los campos extraídos.

## Tarea y aporte

La imagen de entrada es una ficha sin datos personales con **año**, **total de estudiantes** y **estudiantes retirados** de un grupo educativo. `lector_fichas.py` usa RapidOCR, un modelo neuronal **preentrenado** ejecutado con ONNX Runtime, para leer esos campos. Calcula la tasa observada como `retirados / total_estudiantes`. El proyecto no entrenó una red propia y la ficha no se envía automáticamente al predictor. La lectura puede ayudar a digitalizar o verificar conteos agregados; no mejora por sí misma la predicción de retiro.

El lector rechaza imágenes vacías, de más de 5 MB o 12 millones de píxeles, y resultados incompletos, incoherentes o con confianza OCR mínima inferior a 0,60. La confianza es una señal técnica, no una garantía de exactitud; los números requieren revisión humana.

## Datos y prueba reproducible

`generar_fichas.py` toma una muestra reproducible del CSV limpio `data/processed/MTE_limpio.csv`, dibuja fichas **sintéticas** de conteos agregados y guarda los valores originales en `data/fichas_demo/etiquetas.csv`. `evaluar_fichas.py` compara las lecturas con esas etiquetas y guarda `data/fichas_demo/evaluacion.json`.

En la primera prueba local se leyeron correctamente **los tres campos de 30/30 fichas**. Todas tienen el mismo diseño: es una comprobación de funcionamiento, **no** una estimación de rendimiento con fotos, escaneos o diseños reales diferentes. La ficha de ejemplo incluida en el repositorio proviene de datos agregados y no contiene nombres ni imágenes de estudiantes.

Para repetir la prueba, instala `requirements.txt`, coloca el CSV limpio en `data/processed/MTE_limpio.csv` y ejecuta:

```powershell
python generar_fichas.py --count 30
python evaluar_fichas.py
python main.py
```

Después abre `/lector-fichas`, descarga la ficha de ejemplo y vuelve a cargarla. La interfaz debe mostrar año, total, retirados, tasa observada y confianza mínima.

## Límites y siguiente evaluación

Falta probar otros tamaños de letra, diseños, rotación, ruido, brillo y compresión, con un conjunto de imágenes reservado para la evaluación. Si se obtienen fichas reales autorizadas y sin datos personales, deben medirse por separado. El módulo procesa **documentos agregados**; no utiliza fotos de estudiantes ni infiere quién se retirará.
