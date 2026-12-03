"""FastHTML web app for group-level student withdrawal estimates."""

import math

from fasthtml.common import *
from dashboard import dashboard_options, dashboard_summary

from predictor import (
    GESTIONES,
    NIVELES,
    DatosFormularioInvalidos,
    ModeloNoDisponible,
    modelo_disponible,
    predecir_tasa_retiro,
)


app, rt = fast_app(pico=False)


def site_navigation(active: str):
    return Nav(
        A("Dashboard", href="/dashboard", cls="nav-link active" if active == "dashboard" else "nav-link"),
        A("Estimador", href="/", cls="nav-link active" if active == "estimator" else "nav-link"),
        cls="site-nav",
    )


def select_field(name: str, label: str, options: list[str]):
    return Div(
        Label(label, For=name),
        Select(
            Option("Selecciona...", value="", disabled=True, selected=True),
            *[Option(value, value=value) for value in options],
            id=name,
            name=name,
            required=True,
        ),
        cls="field",
    )


def number_field(name: str, label: str, minimum: int, maximum: int, suffix: str = ""):
    return Div(
        Label(label, For=name),
        Div(
            Input(
                type="number",
                id=name,
                name=name,
                min=minimum,
                max=maximum,
                step="any" if suffix == "%" else 1,
                placeholder=f"Entre {minimum} y {maximum}",
                required=True,
            ),
            Span(suffix, cls="input-suffix") if suffix else None,
            cls="input-wrap",
        ),
        cls="field",
    )


def result_card(result: dict):
    return Section(
        P("RIESGO ESTIMADO: AL MENOS UN RETIRO", cls="result-eyebrow"),
        Strong(f"{result['riesgo_porcentaje']:.1f}%", cls="result-value"),
        P(
            f"Puntaje calibrado para un grupo de {result['total_estudiantes']:,} estudiantes.",
            cls="result-copy",
        ),
        Div(
            Div(
                Span("Tasa esperada referencial", cls="result-stat-label"),
                Strong(f"{result['porcentaje']:.2f}%", cls="result-stat-value"),
                cls="result-stat",
            ),
            Div(
                Span("Tasa estimada si hay retiros", cls="result-stat-label"),
                Strong(f"{result['tasa_condicional_porcentaje']:.2f}%", cls="result-stat-value"),
                cls="result-stat",
            ),
            cls="result-stats",
        ),
        P(
            "La tasa esperada combina el riesgo con la tasa estimada entre grupos que "
            "sí tuvieron retiros. En la prueba temporal de 2024, su MAE fue 1.32 puntos "
            "porcentuales frente a 0.72 del baseline de tasa cero; úsala solo como "
            "referencia. El puntaje ayuda a priorizar grupos para revisión y no predice "
            "a personas ni garantiza resultados.",
            cls="result-note",
        ),
        cls="result-card",
    )


@rt("/")
def get():
    status = (
        P("Modelo listo para realizar estimaciones.", cls="status-ready")
        if modelo_disponible()
        else P(
            "Falta entrenar y guardar el modelo; las estimaciones estarán disponibles después.",
            cls="status-pending",
        )
    )
    form = Form(
        Div(
            select_field("dsc_nivel", "Nivel educativo", NIVELES),
            select_field("tipo_gestion", "Tipo de gestión", GESTIONES),
            number_field("Edad", "Edad del grupo", 3, 100, "años"),
            number_field("TotalEstudiantes", "Estudiantes del grupo", 5, 1_000_000),
            number_field("tasa_mujer", "Proporción de mujeres", 0, 100, "%"),
            number_field("tasa_venezolanos", "Proporción de estudiantes venezolanos", 0, 100, "%"),
            number_field("tasa_extranjeros", "Proporción de estudiantes extranjeros", 0, 100, "%"),
            number_field("tasa_sin_dni", "Proporción sin DNI validado", 0, 100, "%"),
            number_field("tasa_discapacidad", "Proporción con discapacidad", 0, 100, "%"),
            number_field("tasa_atraso", "Proporción con atraso escolar", 0, 100, "%"),
            cls="form-grid",
        ),
        Button("Estimar tasa de retiro", type="submit", cls="submit-button"),
        method="post",
        action="/predecir",
        hx_post="/predecir",
        hx_target="#resultado",
        hx_swap="innerHTML",
        cls="predictor-form",
    )
    return Html(
        Head(
            Meta(charset="utf-8"),
            Meta(name="viewport", content="width=device-width, initial-scale=1"),
            Title("AlertaRetiro Perú — Estimador de retiro escolar"),
            Link(rel="stylesheet", href="/static/css/style.css"),
        ),
        Body(
            Header(
                Div("MINEDU · PROYECTO ACADÉMICO", cls="topline"),
                Div(
                    H1("AlertaRetiro Perú"),
                    P(
                        "Explora la tasa estimada de retiro según las características "
                        "de un grupo educativo.",
                        cls="hero-copy",
                    ),
                    cls="hero-inner",
                ),
                site_navigation("estimator"),
                cls="hero",
            ),
            Main(
                Section(
                    Div(
                        H2("Perfil del grupo educativo"),
                        P(
                            "Completa las características del grupo. Los porcentajes "
                            "se ingresan de 0 a 100.",
                            cls="section-copy",
                        ),
                        status,
                        form,
                        cls="form-card",
                    ),
                    Div(
                        Div(
                            H2("Resultado"),
                            P(
                                "El puntaje de riesgo prioriza grupos para revisión. La "
                                "tasa de retiro se muestra como referencia exploratoria.",
                                cls="section-copy",
                            ),
                            Div(
                                P("Completa el perfil y solicita una estimación.", cls="empty-result"),
                                id="resultado",
                            ),
                            cls="result-panel",
                        ),
                    ),
                    cls="content-grid",
                ),
                Section(
                    H2("Sobre esta estimación"),
                    P(
                        "El modelo usa datos agregados de Matriculación y Trayectoria "
                        "Estudiantil del MINEDU. Cada registro representa un grupo "
                        "educativo, no a un estudiante individual. El puntaje sirve para "
                        "ordenar grupos por riesgo; no identifica causas del retiro. "
                        "Las proporciones de entrada se calculan desde los conteos de "
                        "cada grupo y se evalúa con datos del año 2024.",
                    ),
                    cls="about-section",
                ),
                cls="page-content",
            ),
            Footer("Proyecto de Inteligencia Artificial · Datos MINEDU 2023–2024"),
        ),
    )


def metric_card(label: str, value: str, note: str):
    return Article(
        P(label, cls="metric-label"),
        Strong(value, cls="metric-value"),
        P(note, cls="metric-note"),
        cls="dashboard-metric",
    )


def _axis_limit(value: float) -> float:
    target = max(value * 1.15, 0.1)
    magnitude = 10 ** math.floor(math.log10(target))
    normalized = target / magnitude
    step = next((candidate for candidate in (1, 2, 2.5, 5, 10) if normalized <= candidate), 10)
    return step * magnitude


def _svg_rate_chart(title: str, rows: list[dict]):
    width = 900
    left = 250
    plot_width = 540
    top = 28
    row_height = 58
    axis_bottom = top + len(rows) * row_height
    height = axis_bottom + 42
    maximum = max((row["rate"] for row in rows), default=0.0)
    axis_max = _axis_limit(maximum)
    children = [ft_hx("title", title)]

    for tick_index in range(5):
        tick = axis_max * tick_index / 4
        x = left + plot_width * tick_index / 4
        children.extend(
            [
                ft_hx(
                    "line",
                    x1=x,
                    y1=top - 5,
                    x2=x,
                    y2=axis_bottom,
                    stroke="#dbe5e3",
                    stroke_width="1",
                ),
                ft_hx(
                    "text",
                    f"{tick:.2f}%",
                    x=x,
                    y=axis_bottom + 25,
                    fill="#526a70",
                    font_size="14",
                    text_anchor="middle",
                ),
            ]
        )

    for index, row in enumerate(rows):
        y = top + index * row_height
        bar_width = plot_width * row["rate"] / axis_max if axis_max else 0
        children.extend(
            [
                ft_hx(
                    "text",
                    row["label"],
                    x=8,
                    y=y + 17,
                    fill="#18323b",
                    font_size="17",
                    font_weight="600",
                ),
                ft_hx(
                    "text",
                    f"{row['groups']:,} grupos · {row['students']:,} estudiantes",
                    x=8,
                    y=y + 37,
                    fill="#60777c",
                    font_size="13",
                ),
                ft_hx(
                    "rect",
                    x=left,
                    y=y + 7,
                    width=plot_width,
                    height=22,
                    rx=11,
                    fill="#e8efed",
                ),
                ft_hx(
                    "rect",
                    x=left,
                    y=y + 7,
                    width=max(bar_width, 1) if row["rate"] > 0 else 0,
                    height=22,
                    rx=11,
                    fill="#087e72",
                ),
                ft_hx(
                    "text",
                    f"{row['rate']:.2f}%",
                    x=left + plot_width + 13,
                    y=y + 24,
                    fill="#075d57",
                    font_size="16",
                    font_weight="700",
                ),
            ]
        )

    return ft_hx(
        "svg",
        *children,
        viewBox=f"0 0 {width} {height}",
        role="img",
        aria_label=title,
        cls="rate-chart-svg",
    )


def chart_card(title: str, description: str, rows: list[dict]):
    if not rows:
        chart_body = P("No hay registros para los filtros seleccionados.", cls="empty-chart")
    else:
        chart_body = _svg_rate_chart(title, rows)
    return Article(
        H3(title),
        P(description, cls="chart-description"),
        chart_body,
        cls="chart-card",
    )


def model_evaluation(metrics: dict):
    risk = metrics.get("risk_metrics_2024", {})
    expected = metrics.get("expected_rate_metrics_2024", {})
    baseline = metrics.get("zero_rate_baseline_2024", {})
    if not risk or not expected:
        return Section(
            H2("Evaluación de modelos"),
            P("No se encontró el archivo de métricas del entrenamiento.", cls="empty-chart"),
            cls="model-section",
        )

    def pct(value: float) -> str:
        return f"{value * 100:.1f}%"

    model_cards = []
    for name, key in (("Random Forest", "random_forest"), ("XGBoost", "xgboost")):
        values = risk.get(key, {})
        if values:
            model_cards.append(
                Article(
                    H3(name),
                    Div(
                        Div(P("Average precision"), Strong(pct(values["average_precision"]))),
                        Div(P("ROC-AUC"), Strong(pct(values["roc_auc"]))),
                        Div(P("Precisión top 10%"), Strong(pct(values["precision_top_10_percent"]))),
                        Div(P("Cobertura top 10%"), Strong(pct(values["recall_top_10_percent"]))),
                        cls="model-score-grid",
                    ),
                    cls="model-result-card",
                )
            )
    expected_mae = expected.get("xgboost", {}).get("mae_percentage_points")
    baseline_mae = baseline.get("mae_percentage_points")
    conditional_mae = metrics.get("conditional_rate_metrics_2024", {}).get("xgboost", {}).get(
        "mae_percentage_points"
    )
    regression_cards = Div(
        metric_card(
            "MAE de tasa esperada · XGBoost",
            f"{expected_mae:.2f} pp" if expected_mae is not None else "—",
            "Error absoluto medio en puntos porcentuales, prueba 2024.",
        ),
        metric_card(
            "MAE de tasa cero · referencia",
            f"{baseline_mae:.2f} pp" if baseline_mae is not None else "—",
            "Baseline: predecir cero para todos los grupos.",
        ),
        metric_card(
            "MAE entre grupos con retiros",
            f"{conditional_mae:.2f} pp" if conditional_mae is not None else "—",
            "Estimación condicional de tasa, evaluada donde hubo retiro.",
        ),
        cls="dashboard-metrics regression-metrics",
    )
    return Section(
        H2("Evaluación de los modelos"),
        P(
            "Prueba temporal: entrenamiento y calibración con 2023; evaluación con 2024. "
            "Las métricas de riesgo miden ordenamiento de grupos; las de tasa miden "
            "precisión numérica y no son intercambiables.",
            cls="section-copy",
        ),
        H3("Priorización de grupos con retiro"),
        Div(*model_cards, cls="model-comparison-cards"),
        P(
            "En la prueba 2024, la prevalencia general de retiro fue "
            f"{pct(risk.get('xgboost', {}).get('event_prevalence', 0))}.",
            cls="method-note",
        ),
        H3("Estimación de la tasa de retiro"),
        regression_cards,
        Aside(
            Strong("Lectura importante. "),
            "En la tasa esperada, el baseline de tasa cero tiene menor MAE que XGBoost. "
            "Por eso este estimador debe presentarse como una referencia exploratoria y "
            "la utilidad principal del puntaje es priorizar grupos para revisión, no "
            "afirmar que predice con precisión la tasa de cada grupo.",
            cls="model-caveat",
        ),
        P(
            "La evaluación 2024 puede incluir instituciones que también aparecen en 2023; "
            "mide proyección temporal, no generalización a instituciones nuevas. "
            "Asociación predictiva no demuestra causalidad.",
            cls="method-note",
        ),
        cls="model-section",
    )


@rt("/dashboard")
async def dashboard(request):
    options = dashboard_options()
    nivel = request.query_params.get("nivel", "")
    gestion = request.query_params.get("gestion", "")
    summary = dashboard_summary(nivel, gestion)
    filters = Form(
        Div(
            Div(
                Label("Nivel educativo", For="nivel"),
                Select(
                    Option("Todos los niveles", value="", selected=not nivel),
                    *[
                        Option(value, value=value, selected=value == nivel)
                        for value in options["niveles"]
                    ],
                    name="nivel",
                    id="nivel",
                ),
                cls="filter-field",
            ),
            Div(
                Label("Tipo de gestión", For="gestion"),
                Select(
                    Option("Todas las gestiones", value="", selected=not gestion),
                    *[
                        Option(value, value=value, selected=value == gestion)
                        for value in options["gestiones"]
                    ],
                    name="gestion",
                    id="gestion",
                ),
                cls="filter-field",
            ),
            Button("Aplicar filtros", type="submit", cls="filter-button"),
            A("Limpiar", href="/dashboard", cls="clear-filters"),
            cls="filter-controls",
        ),
        method="get",
        action="/dashboard",
        cls="dashboard-filters",
    )
    model = summary["model_metrics"]
    return Html(
        Head(
            Meta(charset="utf-8"),
            Meta(name="viewport", content="width=device-width, initial-scale=1"),
            Title("Dashboard · AlertaRetiro Perú"),
            Link(rel="stylesheet", href="/static/css/style.css"),
        ),
        Body(
            Header(
                Div("MINEDU · PROYECTO ACADÉMICO", cls="topline"),
                Div(
                    H1("Dashboard de retiro escolar"),
                    P(
                        "Explora los registros agregados de Matriculación y Trayectoria "
                        "Estudiantil de 2023 y 2024.",
                        cls="hero-copy",
                    ),
                    cls="hero-inner",
                ),
                site_navigation("dashboard"),
                cls="hero dashboard-hero",
            ),
            Main(
                Section(
                    H2("Panorama de los grupos educativos"),
                    P(
                        "Las tasas se calculan de forma ponderada: retiros registrados "
                        "divididos entre estudiantes contabilizados.",
                        cls="section-copy",
                    ),
                    filters,
                    Div(
                        metric_card("Grupos analizados", f"{summary['total_groups']:,}", "Registros del dataset limpio."),
                        metric_card("Estudiantes contabilizados", f"{summary['students']:,}", "Suma de estudiantes en los grupos seleccionados."),
                        metric_card("Retiros registrados", f"{summary['withdrawn']:,}", "Conteo agregado de retiro escolar."),
                        metric_card("Tasa ponderada de retiro", f"{summary['weighted_rate']:.2f}%", "Retiros ÷ estudiantes contabilizados."),
                        cls="dashboard-metrics overview-metrics",
                    ),
                    cls="dashboard-section overview-section",
                ),
                Section(
                    H2("Tasas observadas"),
                    P(
                        "Los filtros aplican a todos los gráficos. Las tasas son ponderadas "
                        "por matrícula; el eje muestra la escala y cada fila indica el "
                        "número de grupos y estudiantes.",
                        cls="section-copy",
                    ),
                    Div(
                        chart_card("Por año", "Comparación temporal para los filtros seleccionados.", summary["annual"]),
                        chart_card("Por nivel educativo", "Tasa ponderada dentro de cada nivel.", summary["by_level"]),
                        chart_card("Por tipo de gestión", "Tasa ponderada por gestión pública o privada.", summary["by_management"]),
                        cls="dashboard-charts",
                    ),
                    cls="dashboard-section",
                ),
                model_evaluation(model),
                Section(
                    H2("Alcance de los datos"),
                    P(
                        f"El filtro actual incluye {summary['groups_with_withdrawal']:,} grupos "
                        f"con al menos un retiro ({summary['event_share']:.2f}% de los grupos seleccionados). "
                        "Cada fila representa un grupo educativo agregado, no una persona. "
                        "Los patrones describen asociaciones y no identifican causas del retiro.",
                    ),
                    cls="dashboard-section scope-section",
                ),
                cls="page-content dashboard-content",
            ),
            Footer("Proyecto de Inteligencia Artificial · Datos MINEDU 2023–2024"),
        ),
    )


@rt("/predecir")
async def post(request):
    try:
        datos = dict(await request.form())
        return result_card(predecir_tasa_retiro(datos))
    except DatosFormularioInvalidos as exc:
        return Div(P(str(exc)), cls="result-error")
    except ModeloNoDisponible as exc:
        return Div(P(str(exc)), cls="result-pending")


if __name__ == "__main__":
    serve()
