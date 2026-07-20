"""
calculations.py — Lógica de negocio SEA.
VAA, ILA, brecha ICFES, semáforos.
"""

VALORES_VALIDOS = (1.5, 3.5, 5.0)
PESOS = (0.20, 0.35, 0.45)  # H1, H2, H3


def calc_vaa(h1: float, h2: float, h3: float) -> float | None:
    if any(v not in VALORES_VALIDOS for v in (h1, h2, h3)):
        return None
    return round(h1 * PESOS[0] + h2 * PESOS[1] + h3 * PESOS[2], 2)


def nivel_vaa(vaa: float | None) -> str:
    if vaa is None:
        return "Sin datos"
    if vaa >= 4.5:
        return "Logrado"
    if vaa >= 3.0:
        return "Comprensión"
    return "Recuperación"


def progresion_h2_h1(h1: float, h2: float) -> str:
    if h2 > h1:
        return "Progreso"
    if h2 == h1:
        return "Estancamiento"
    return "Regresión"


def icfes_a_escala_sea(puntaje: float) -> float:
    """Convierte puntaje ICFES (0-100) a escala SEA (1.5-5.0)."""
    return round(1.5 + (puntaje / 100.0) * 3.5, 2)


def semaforo_brecha(brecha: float | None) -> str:
    if brecha is None:
        return "Sin ICFES"
    if brecha > 1.0:
        return "Verde"
    if brecha >= 0.0:
        return "Amarillo"
    if brecha >= -1.5:
        return "Naranja"
    return "Rojo"


def color_semaforo(semaforo: str) -> str:
    return {
        "Verde":     "#27500A",
        "Amarillo":  "#633806",
        "Naranja":   "#D85A30",
        "Rojo":      "#791F1F",
        "Sin ICFES": "#444441",
    }.get(semaforo, "#444441")


def bg_semaforo(semaforo: str) -> str:
    return {
        "Verde":     "#EAF3DE",
        "Amarillo":  "#FAEEDA",
        "Naranja":   "#FFF3E0",
        "Rojo":      "#FCEBEB",
        "Sin ICFES": "#F1EFE8",
    }.get(semaforo, "#F1EFE8")


def color_nivel(nivel: str) -> str:
    return {
        "Logrado":      "#27500A",
        "Comprensión":  "#633806",
        "Recuperación": "#791F1F",
        "Sin datos":    "#444441",
    }.get(nivel, "#444441")


def bg_nivel(nivel: str) -> str:
    return {
        "Logrado":      "#EAF3DE",
        "Comprensión":  "#FAEEDA",
        "Recuperación": "#FCEBEB",
        "Sin datos":    "#F1EFE8",
    }.get(nivel, "#F1EFE8")


# Colores para gráficas
CLR = {
    "rec": "#E24B4A",
    "com": "#EF9F27",
    "log": "#639922",
    "pro": "#639922",
    "est": "#888780",
    "reg": "#E24B4A",
    "verde":   "#3B6D11",
    "amarillo":"#BA7517",
    "naranja": "#D85A30",
    "rojo":    "#A32D2D",
}

VAA_POSIBLES = [
    # (h1, h2, h3) → vaa
    (h1, h2, h3)
    for h1 in VALORES_VALIDOS
    for h2 in VALORES_VALIDOS
    for h3 in VALORES_VALIDOS
]
