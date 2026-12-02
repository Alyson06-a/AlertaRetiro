# AlertaRetiro
# AlertaRetiro: Análisis y Estimación del Riesgo de Retiro Escolar

**Proyecto Académico — Curso: Inteligencia Artificial**  
**Fuente de Datos:** Ministerio de Educación del Perú (MINEDU) – *Matriculación y Trayectoria Estudiantil (SIAGIE 2023–2024)*

---

## Descripción del Proyecto

**AlertaRetiro Perú** es un proyecto de ciencia de datos enfocado en analizar la trayectoria estudiantil en el Perú para identificar patrones y factores asociados al retiro escolar (deserción) a partir de los datos abiertos oficiales del **MINEDU – SIAGIE**.

Dado que la información oficial se publica en conteos agregados por grupo educativo (servicio educativo, nivel, edad y tipo de discapacidad) y presenta deficiencias técnicas de origen, este proyecto implementa un pipeline completo de ingeniería de datos. El flujo consolida los registros multianuales, corrige errores de codificación, recupera nulos estructurales, aplica imputación estadística condicionada y transforma los valores absolutos en **tasas relativas ponderadas (`tasa_retiro`)** para eliminar el sesgo por tamaño institucional.

A diferencia de evaluar únicamente el número crudo de estudiantes retirados —donde una institución urbana grande siempre aparenta tener mayor deserción simplemente por su escala—, este enfoque permite comparar grupos de manera justa y detectar focos reales de riesgo según el nivel educativo, la extraedad, el tipo de gestión, la validación de identidad (DNI) y la composición demográfica. El resultado es una matriz limpia y normalizada, lista para alimentar modelos predictivos de Machine Learning y tableros interactivos en Power BI.

---
