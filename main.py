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
    links = [
        ("Inicio", "/#inicio", "home"),
        ("Cómo funciona", "/#como-funciona", "how"),
        ("Acerca del proyecto", "/sobre-proyecto", "about"),
        ("Predictor", "/#predictor", "predictor"),
        ("Dashboard", "/dashboard", "dashboard"),
    ]
    def make_links(extra_class: str):
        return [
            A(
                label,
                href=href,
                cls=extra_class + (" active" if active == key else ""),
                aria_current="page" if active == key else None,
            )
            for label, href, key in links
        ]

    return Header(
        Div(
            Div(
                Div(
                    Span("Proyecto académico de Inteligencia Artificial"),
                    Span("Datos abiertos · MINEDU 2023–2024"),
                    cls="gov-header-inner",
                ),
                cls="gov-header-band",
            ),
            Div(
                A(
                    Img(
                        src="/static/images/logo-minedu.png",
                        alt="Ministerio de Educación del Perú",
                        cls="minedu-logo",
                    ),
                    Span(Strong("AlertaRetiro"), Small("Proyecto académico · datos MINEDU"), cls="brand-copy"),
                    href="/#inicio",
                    cls="site-brand",
                    aria_label="AlertaRetiro Perú, inicio",
                ),
                Button(
                    Span("☰", aria_hidden="true"),
                    Span("Menú"),
                    type="button",
                    cls="menu-toggle",
                    aria_label="Abrir menú de navegación",
                    aria_expanded="false",
                    aria_controls="mobile-menu",
                    data_menu_toggle="true",
                ),
                Nav(*make_links("nav-link"), cls="nav-links", aria_label="Navegación principal"),
                Nav(*make_links("mobile-nav-link"), cls="mobile-menu", id="mobile-menu", aria_label="Navegación móvil"),
                cls="site-nav-inner",
            ),
        ),
        cls="site-nav",
        hx_boost="true",
    )


def education_illustration():
    return ft_hx(
        "svg",
        ft_hx("path", d="M25 83c27-10 56-8 83 5v48c-27-13-56-15-83-5z", fill="#fff", stroke="#111", stroke_width="3", stroke_linejoin="round"),
        ft_hx("path", d="M108 88c27-13 56-15 83-5v48c-27-10-56-8-83 5z", fill="#fff", stroke="#111", stroke_width="3", stroke_linejoin="round"),
        ft_hx("path", d="M108 88v48M39 98c16-4 32-3 47 2M39 111c16-4 32-3 47 2M127 100c16-5 32-6 47-3M127 113c16-5 32-6 47-3", fill="none", stroke="#111", stroke_width="2.5", stroke_linecap="round"),
        ft_hx("path", d="m77 49 31-13 31 13-31 13z", fill="#111"),
        ft_hx("path", d="M88 54v13c12 8 28 8 40 0V54M139 50v21", fill="none", stroke="#111", stroke_width="2.5", stroke_linecap="round", stroke_linejoin="round"),
        ft_hx("path", d="M139 70c-5 5-5 10 0 13 5-3 5-8 0-13z", fill="#c84940"),
        width="220",
        height="155",
        viewBox="0 0 220 155",
        role="img",
        aria_label="Ilustración lineal de un libro abierto y un birrete",
        cls="education-illustration",
    )


def home_hero():
    slides = [
        Article(
            P("Una base, dos etapas", cls="hero-slide-kicker"),
            H2("Los datos están unidos; la prueba respeta el tiempo"),
            Div(
                Div(Strong("2023"), Span("Ajuste y calibración"), cls="hero-year-step"),
                Div(Strong("2024"), Span("Evaluación final"), cls="hero-year-step"),
                cls="hero-year-line",
            ),
            P("La limpieza conserva ambos años en un solo archivo. El modelo usa 2023 para ajustarse y calibrarse; 2024 queda reservado para medir cómo funciona en un periodo posterior."),
            cls="hero-slide active",
            data_hero_slide="0",
            aria_hidden="false",
        ),
        Article(
            P("Tasas observadas", cls="hero-slide-kicker"),
            H2("La matrícula da contexto al retiro"),
            Div(
                Div(
                    Div(Span("2023"), Strong("0.81%"), cls="hero-rate-heading"),
                    Div(Div(cls="hero-rate-bar year-2023"), cls="hero-rate-track"),
                    cls="hero-rate-row",
                ),
                Div(
                    Div(Span("2024"), Strong("0.61%"), cls="hero-rate-heading"),
                    Div(Div(cls="hero-rate-bar year-2024"), cls="hero-rate-track"),
                    cls="hero-rate-row",
                ),
                cls="hero-rate-chart",
            ),
            P("Tasa ponderada: retiros registrados divididos entre estudiantes contabilizados."),
            cls="hero-slide",
            data_hero_slide="1",
            aria_hidden="true",
        ),
        Article(
            P("Evaluación de modelos", cls="hero-slide-kicker"),
            H2("Puntajes para priorizar grupos"),
            Div(
                Div(
                    Div(Span("Random Forest"), Strong("21.6%"), cls="model-score-heading"),
                    Div(Div(cls="model-score-bar forest-score"), cls="hero-rate-track"),
                ),
                Div(
                    Div(Span("XGBoost"), Strong("25.5%"), cls="model-score-heading"),
                    Div(Div(cls="model-score-bar xgboost-score"), cls="hero-rate-track"),
                ),
                P("Average precision en la prueba temporal de 2024.", cls="hero-score-footnote"),
                cls="hero-model-chart",
            ),
            P("En el 10% con mayor puntaje, XGBoost recuperó el 38% de los grupos con retiro."),
            cls="hero-slide",
            data_hero_slide="2",
            aria_hidden="true",
        ),
    ]
    return Section(
        Div(
            Div(
                P("Matriculación y trayectoria estudiantil · MINEDU", cls="hero-kicker"),
                H1("Explora señales de retiro escolar por grupo educativo"),
                P(
                    "Consulta el análisis de 2023–2024, compara modelos y prioriza grupos "
                    "para una revisión preventiva con información agregada.",
                    cls="hero-description",
                ),
                Div(
                    A("Probar el predictor", href="#predictor", cls="hero-action primary"),
                    A("Ver cómo funciona", href="#como-funciona", cls="hero-action secondary"),
                    cls="hero-actions",
                ),
                P("Unidad analizada: grupo educativo. No genera predicciones individuales.", cls="hero-disclaimer"),
                cls="hero-copy-panel",
            ),
            Div(
                Div(*slides, cls="hero-slides", aria_live="polite"),
                Button("‹", type="button", cls="hero-control previous", aria_label="Ver dato anterior", data_hero_previous="true"),
                Button("›", type="button", cls="hero-control next", aria_label="Ver dato siguiente", data_hero_next="true"),
                Div(
                    *[
                        Button(
                            str(index + 1),
                            type="button",
                            cls="hero-dot active" if index == 0 else "hero-dot",
                            aria_label=f"Mostrar diapositiva {index + 1}",
                            aria_pressed="true" if index == 0 else "false",
                            data_hero_dot=str(index),
                        )
                        for index in range(len(slides))
                    ],
                    cls="hero-dots",
                    role="group",
                    aria_label="Seleccionar diapositiva",
                ),
                cls="hero-carousel",
                role="region",
                aria_roledescription="carrusel",
                aria_label="Resumen visual de matrícula y retiro",
            ),
            cls="home-hero-inner",
        ),
        id="inicio",
        cls="home-hero",
    )


def page_header(title: str, subtitle: str, period=None, actions=None, section_id=None):
    copy = [H1(title), P(subtitle, cls="hero-copy")]
    if period is not None:
        copy.append(period)
    if actions is not None:
        copy.append(actions)
    return Header(
        Div("Matriculación y trayectoria estudiantil · MINEDU", cls="topline"),
        Section(
            Div(*copy, cls="welcome-copy"),
            education_illustration(),
            cls="welcome-panel",
            id=section_id,
        ),
        cls="page-header",
    )


def app_layout(active: str, header, content, footer):
    return Div(
        site_navigation(active),
        Div(header, content, footer, cls="app-main"),
        cls="app-shell",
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


def number_field(name: str, label: str, minimum: int, maximum: int, suffix: str = "", hint: str = ""):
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
                placeholder=f"{minimum}–{maximum}",
                required=True,
                aria_describedby=f"{name}-hint" if hint else None,
            ),
            Span(suffix, cls="input-suffix") if suffix else None,
            cls="input-wrap",
        ),
        P(hint, id=f"{name}-hint", cls="field-hint") if hint else None,
        cls="field",
    )


def result_card(result: dict):
    return Section(
        P("Riesgo de que exista al menos un retiro en el grupo", cls="result-eyebrow"),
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
            H3("Datos del grupo"),
            P("Empieza con el nivel, el tipo de gestión y el tamaño del grupo.", cls="form-step-copy"),
            Div(
                select_field("dsc_nivel", "Nivel educativo", NIVELES),
                select_field("tipo_gestion", "Tipo de gestión", GESTIONES),
                number_field("Edad", "Edad promedio del grupo", 3, 100, "años", "Usa la edad promedio registrada para el grupo."),
                number_field("TotalEstudiantes", "Total de estudiantes", 5, 1_000_000, hint="Cantidad de estudiantes matriculados que representa el grupo."),
                cls="form-grid",
            ),
            cls="form-step",
        ),
        Div(
            H3("Composición del grupo"),
            P("Ingresa porcentajes entre 0 y 100. Por ejemplo, escribe 25 para indicar 25%.", cls="form-step-copy"),
            Div(
                number_field("tasa_mujer", "Estudiantes mujeres", 0, 100, "%"),
                number_field("tasa_venezolanos", "Estudiantes venezolanos", 0, 100, "%"),
                number_field("tasa_extranjeros", "Estudiantes extranjeros", 0, 100, "%"),
                number_field("tasa_sin_dni", "Sin DNI validado", 0, 100, "%"),
                number_field("tasa_discapacidad", "Con discapacidad", 0, 100, "%"),
                number_field("tasa_atraso", "Con atraso escolar", 0, 100, "%"),
                cls="form-grid",
            ),
            cls="form-step",
        ),
        Button("Calcular estimación del grupo", type="submit", cls="submit-button"),
        method="post",
        action="/predecir",
        hx_post="/predecir",
        hx_target="#resultado",
        hx_swap="innerHTML",
        cls="predictor-form",
    )
    project_overview = Section(
        Article(
            P("Periodo observado", cls="landing-stat-label"),
            Strong("2023–2024", cls="landing-stat-value"),
            P("Registros de Matriculación y Trayectoria Estudiantil del MINEDU.", cls="landing-stat-note"),
            cls="landing-stat",
        ),
        Article(
            P("Modelos evaluados", cls="landing-stat-label"),
            Strong("RF + XGBoost", cls="landing-stat-value"),
            P("Comparados con una evaluación temporal usando 2024 como prueba.", cls="landing-stat-note"),
            cls="landing-stat",
        ),
        Article(
            P("Unidad de análisis", cls="landing-stat-label"),
            Strong("Grupo educativo", cls="landing-stat-value"),
            P("El sistema ordena grupos para revisión; no predice a estudiantes individuales.", cls="landing-stat-note"),
            cls="landing-stat",
        ),
        cls="landing-stats",
        aria_label="Resumen del proyecto",
    )
    workflow = Section(
        Div(
            H2("De los registros a una alerta revisable"),
            P(
                "El flujo combina datos agregados, modelos supervisados y revisión humana "
                "para ayudar a priorizar grupos educativos.",
                cls="section-copy",
            ),
            cls="workflow-heading",
        ),
        Div(
            Article(
                Span("01", cls="workflow-number"),
                H3("Describe un grupo"),
                P("Indica nivel, gestión, matrícula y proporciones agregadas del grupo educativo."),
                cls="workflow-card",
            ),
            Article(
                Span("02", cls="workflow-number"),
                H3("Consulta el modelo"),
                P("El modelo calcula un puntaje relativo de riesgo y una tasa referencial de retiro."),
                cls="workflow-card",
            ),
            Article(
                Span("03", cls="workflow-number"),
                H3("Prioriza la revisión"),
                P("Explora el dashboard y usa el puntaje como apoyo para decidir qué grupos revisar."),
                cls="workflow-card",
            ),
            cls="workflow-grid",
        ),
        id="como-funciona",
        cls="workflow-section",
    )
    about_preview = Section(
        Div(
            H2("Acerca del proyecto"),
            P(
                "AlertaRetiro analiza registros agregados de matrícula y trayectoria "
                "estudiantil para reconocer grupos que conviene revisar con más atención.",
                cls="section-copy",
            ),
            A("Conoce los datos y la metodología", href="/sobre-proyecto", cls="text-link"),
            cls="about-preview-copy",
        ),
        Div(
            P("El sistema estima en grupos educativos", cls="about-preview-label"),
            Strong("Una señal para orientar la revisión"),
            P(
                "La estimación es una referencia académica; la decisión y el acompañamiento "
                "corresponden a las personas responsables.",
            ),
            cls="about-preview-note",
        ),
        cls="about-preview",
        id="acerca",
    )
    faqs = Section(
        Div(
            H2("Preguntas que suelen surgir"),
            P("Respuestas breves para interpretar los resultados con el contexto adecuado.", cls="section-copy"),
            cls="faq-heading",
        ),
        Div(
            Details(
                Summary("¿Qué significa el puntaje de riesgo?"),
                P("Es una estimación de la probabilidad de que un grupo educativo registre al menos un retiro. Sirve para ordenar grupos y decidir cuáles revisar primero."),
                cls="faq-item",
            ),
            Details(
                Summary("¿Predice qué estudiante se retirará?"),
                P("No. La unidad analizada es el grupo educativo y los datos son agregados. El sistema no identifica ni predice resultados de personas."),
                cls="faq-item",
            ),
            Details(
                Summary("¿Cómo se evaluaron los modelos?"),
                P("La limpieza une los registros de ambos años. Después, el modelado usa 2023 para ajustar y calibrar los puntajes, y reserva 2024 para la evaluación final. Así se mide el desempeño en un periodo posterior."),
                cls="faq-item",
            ),
            Details(
                Summary("¿La tasa esperada es una predicción precisa?"),
                P("Debe leerse como referencia exploratoria: en 2024, predecir cero tuvo menor error que el modelo de tasa. La utilidad principal es priorizar grupos usando el puntaje de riesgo."),
                cls="faq-item",
            ),
            cls="faq-grid",
        ),
        cls="faq-section",
        id="preguntas",
    )
    return Html(
        Head(
            Meta(charset="utf-8"),
            Meta(name="viewport", content="width=device-width, initial-scale=1"),
            Title("AlertaRetiro Perú — Estimador de retiro escolar"),
            Link(rel="stylesheet", href="/static/css/style.css"),
            Script(src="/static/js/site.js", defer=True),
        ),
        Body(
            app_layout(
                "home",
                home_hero(),
                Main(
                    project_overview,
                    workflow,
                    about_preview,
                    Section(
                        Div(
                            H2("Describe un grupo educativo"),
                            P(
                                "Usa datos agregados de un grupo, no información de una persona.",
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
                        id="predictor",
                    ),
                    Section(
                        H2("Sobre esta estimación"),
                        P(
                            "El modelo usa datos agregados de Matriculación y Trayectoria "
                            "Estudiantil del MINEDU. Cada registro representa un grupo "
                            "educativo, no a un estudiante individual. El puntaje sirve para "
                            "ordenar grupos por riesgo; no identifica causas del retiro. "
                            "Random Forest y XGBoost se comparan con entrenamiento y "
                            "calibración en 2023 y una prueba temporal en 2024. La tasa "
                            "esperada se presenta como referencia exploratoria, porque su "
                            "baseline de tasa cero obtuvo menor error en la evaluación disponible.",
                        ),
                        cls="about-section",
                        id="metodologia",
                    ),
                    faqs,
                    cls="page-content",
                ),
                Footer(
                    Div(
                        Div(
                            Span("AR", cls="footer-mark"),
                            Div(
                                Strong("AlertaRetiro Perú"),
                                P("Una herramienta académica para explorar señales agregadas de retiro escolar."),
                                cls="footer-brand-copy",
                            ),
                            cls="footer-brand",
                        ),
                        Div(
                            Strong("Explora"),
                            A("Cómo funciona", href="#como-funciona"),
                            A("Acerca del proyecto", href="/sobre-proyecto"),
                            A("Dashboard", href="/dashboard"),
                            cls="footer-links",
                        ),
                        Div(
                            Strong("Datos y alcance"),
                            P("Matriculación y Trayectoria Estudiantil · MINEDU · 2023–2024"),
                            P("Resultados a nivel de grupo educativo; requieren revisión humana."),
                            cls="footer-source",
                        ),
                        cls="site-footer-inner",
                    ),
                    P("Proyecto académico de Inteligencia Artificial", cls="footer-legal"),
                ),
            ),
        ),
    )


@rt("/sobre-proyecto")
def about_project():
    sections = [
        ("objetivo", "Objetivo"),
        ("datos", "Datos"),
        ("modelos", "Modelos"),
        ("evaluacion", "Evaluación"),
        ("limites", "Alcance y límites"),
        ("tecnologias", "Tecnologías"),
    ]
    index = Aside(
        H2("En esta página"),
        Nav(*[A(label, href=f"#{anchor}") for anchor, label in sections], aria_label="Secciones del proyecto"),
        cls="info-index",
    )
    article = Div(
        Section(
            H2("Objetivo"),
            P(
                "El proyecto explora cómo los datos históricos de matrícula y trayectoria "
                "pueden ayudar a ordenar grupos educativos para una revisión preventiva. "
                "La herramienta entrega una señal de apoyo y no reemplaza el análisis de "
                "las instituciones ni el acompañamiento a sus estudiantes."
            ),
            id="objetivo",
            cls="info-section",
        ),
        Section(
            H2("Datos utilizados"),
            P(
                "Se integraron los conjuntos de Matriculación y Trayectoria Estudiantil del "
                "MINEDU de 2023 y 2024. Cada registro representa un grupo educativo con "
                "conteos y características agregadas; no contiene una predicción individual."
            ),
            P(
                "El objetivo de riesgo marca si el grupo registró al menos un retiro. La "
                "tasa de retiro se calcula como estudiantes retirados divididos entre el "
                "total matriculado. Las variables de resultado del mismo año no se usan "
                "como predictores."
            ),
            id="datos",
            cls="info-section",
        ),
        Section(
            H2("Modelos y flujo"),
            P(
                "Se comparan Random Forest y XGBoost. El flujo separa dos tareas: estimar "
                "la probabilidad de que un grupo tenga algún retiro y estimar la tasa entre "
                "los grupos donde hubo retiros. La tasa esperada combina ambas salidas."
            ),
            P(
                "Los modelos se entrenan y calibran con 2023; 2024 queda como prueba "
                "temporal. El entrenamiento vuelve a calcular las proporciones desde los "
                "conteos originales y aprende imputaciones y categorías usando el bloque "
                "de entrenamiento."
            ),
            id="modelos",
            cls="info-section",
        ),
        Section(
            H2("Resultados de la evaluación disponible"),
            P(
                "Para priorizar grupos con retiros, XGBoost obtuvo average precision de "
                "0.255 y Random Forest 0.216 en 2024. Al revisar el 10% de grupos con "
                "mayor puntaje, XGBoost recuperó el 38.0% de los grupos con retiro."
            ),
            P(
                "La tasa esperada conjunta tuvo un error absoluto medio de 1.32 puntos "
                "porcentuales; el baseline que predice cero obtuvo 0.72. Por eso, la tasa "
                "se presenta como referencia exploratoria y la utilidad principal del "
                "sistema es ordenar grupos para revisión."
            ),
            id="evaluacion",
            cls="info-section",
        ),
        Section(
            H2("Alcance y límites"),
            Ul(
                Li("La unidad analizada es el grupo educativo, no la persona."),
                Li("La prueba temporal puede incluir instituciones presentes en ambos años; no mide generalización a instituciones nuevas."),
                Li("Las asociaciones del modelo no demuestran causas del retiro."),
                Li("El puntaje orienta la revisión y no debe usarse como decisión automática sobre estudiantes o instituciones."),
            ),
            id="limites",
            cls="info-section",
        ),
        Section(
            H2("Tecnologías"),
            P(
                "Python, pandas y NumPy preparan los datos; scikit-learn y XGBoost entrenan "
                "y comparan los modelos. FastHTML sirve el estimador y el dashboard. Los "
                "modelos y el esquema de entrada se guardan en JSON. Python genera y ordena "
                "las predicciones de los grupos según su puntaje de riesgo."
            ),
            id="tecnologias",
            cls="info-section",
        ),
        Div(
            A("Ir al predictor", href="/#predictor", cls="landing-action primary"),
            A("Ver el dashboard", href="/dashboard", cls="landing-action secondary"),
            cls="info-actions",
        ),
        cls="info-article",
    )
    return Html(
        Head(
            Meta(charset="utf-8"),
            Meta(name="viewport", content="width=device-width, initial-scale=1"),
            Title("Acerca del proyecto · AlertaRetiro Perú"),
            Meta(
                name="description",
                content="Datos, metodología, evaluación y alcance del proyecto AlertaRetiro Perú basado en registros agregados del MINEDU.",
            ),
            Link(rel="stylesheet", href="/static/css/style.css"),
            Script(src="/static/js/site.js", defer=True),
        ),
        Body(
            app_layout(
                "about",
                page_header(
                    "Acerca del proyecto",
                    "Una guía clara sobre el problema, los datos y lo que la estimación puede —y no puede— decir.",
                    section_id="informacion",
                ),
                Main(index, article, cls="info-layout page-content"),
                Footer("Proyecto académico de Inteligencia Artificial · MINEDU 2023–2024"),
            ),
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


def _rate_chart(rows: list[dict]):
    maximum = max((row["rate"] for row in rows), default=0.0)
    axis_max = _axis_limit(maximum)
    chart_rows = [
        Div(
            Div(
                Strong(row["label"]),
                Span(
                    f"{row['groups']:,} grupos · {row['students']:,} estudiantes",
                    cls="rate-detail",
                ),
                cls="rate-name",
            ),
            Div(
                Div(
                    Div(
                        cls="rate-bar",
                        style=f"width:{row['rate'] / axis_max * 100:.2f}%;",
                    ),
                    cls="rate-track",
                ),
                cls="rate-visual",
            ),
            Strong(f"{row['rate']:.2f}%", cls="rate-value"),
            cls="rate-row",
            role="listitem",
        )
        for row in rows
    ]
    ticks = Div(
        *[Span(f"{axis_max * index / 4:.2f}%") for index in range(5)],
        cls="rate-ticks",
    )
    axis = Div(
        Div(cls="rate-axis-spacer", aria_hidden="true"),
        ticks,
        Span("Escala", cls="rate-axis-label"),
        cls="rate-axis",
    )
    return Div(*chart_rows, axis, cls="rate-chart", role="list")


def chart_card(title: str, description: str, rows: list[dict], chart_class: str = ""):
    if not rows:
        chart_body = P("No hay registros para los filtros seleccionados.", cls="empty-chart")
    else:
        chart_body = _rate_chart(rows)
    return Article(
        H3(title),
        P(description, cls="chart-description"),
        chart_body,
        cls=f"chart-card {chart_class}".strip(),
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
            "La base limpia conserva unidos 2023 y 2024. Para la evaluación temporal, "
            "el ajuste y la calibración se hacen dentro de 2023; 2024 queda reservado "
            "para la evaluación final. "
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
        id="evaluacion-modelos",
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
            Script(src="/static/js/site.js", defer=True),
        ),
        Body(
            app_layout(
                "dashboard",
                page_header(
                    "Matrícula y retiro escolar",
                    "Panorama de los grupos educativos y evaluación temporal del riesgo de retiro.",
                    Div(
                        Div(Strong("2023"), Span("Ajuste y calibración"), cls="period-step"),
                        Div(Strong("2024"), Span("Evaluación final"), cls="period-step"),
                        cls="hero-period",
                    ),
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
                    Div(
                        Section(
                            H2("Tasas observadas"),
                            P(
                                "Los filtros aplican a todos los gráficos. Las tasas son ponderadas "
                                "por matrícula; el eje muestra la escala y cada fila indica el "
                                "número de grupos y estudiantes.",
                                cls="section-copy",
                            ),
                            Div(
                                chart_card("Por año", "Comparación temporal para los filtros seleccionados.", summary["annual"], "annual-chart"),
                                chart_card("Por nivel educativo", "Tasa ponderada dentro de cada nivel.", summary["by_level"]),
                                chart_card("Por tipo de gestión", "Tasa ponderada por gestión pública o privada.", summary["by_management"]),
                                cls="dashboard-charts",
                            ),
                            cls="dashboard-section chart-section",
                            id="observaciones",
                        ),
                        model_evaluation(model),
                        Section(
                            H2("Alcance de los datos"),
                            P(
                                f"El filtro actual incluye {summary['groups_with_withdrawal']:,} grupos "
                                f"con al menos un retiro ({summary['event_share']:.2f}% de los grupos seleccionados). "
                                "Cada fila representa un grupo educativo agregado, no una persona. "
                                "Los patrones describen asociaciones y no identifican causas del retiro."
                            ),
                            cls="dashboard-section scope-section",
                            id="metodologia",
                        ),
                        cls="dashboard-grid",
                    ),
                    cls="page-content dashboard-content",
                ),
                Footer("Proyecto de Inteligencia Artificial · Datos MINEDU 2023–2024"),
            ),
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
