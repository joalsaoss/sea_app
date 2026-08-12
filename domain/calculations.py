"""
calculations.py — Lógica de negocio PURA del SEA.
Sin acceso a datos, sin UI. Fácil de testear en aislamiento.
Fuente única de verdad de las reglas de negocio.
"""
from __future__ import annotations

PESOS = {"h1": 0.20, "h2": 0.35, "h3": 0.45}
HITOS_VALIDOS = (1.5, 3.5, 5.0)


def calc_vaa(h1: float | None, h2: float | None, h3: float | None) -> float | None:
    """VAA = h1*0.20 + h2*0.35 + h3*0.45. None si falta algún hito."""
    if h1 is None or h2 is None or h3 is None:
        return None
    return round(h1 * PESOS["h1"] + h2 * PESOS["h2"] + h3 * PESOS["h3"], 2)


def nivel_vaa(vaa: float | None) -> str:
    if vaa is None:
        return "Sin evaluar"
    if vaa >= 4.5:
        return "Logrado"
    if vaa >= 3.0:
        return "Comprensión"
    return "Recuperación"


def icfes_a_escala_sea(puntaje: float | None) -> float | None:
    """Normaliza un puntaje ICFES (0-100) a la escala SEA 1.5-5.0."""
    if puntaje is None:
        return None
    return round(1.5 + (puntaje / 100.0) * 3.5, 2)


def brecha(vaa: float | None, icfes_pond: float | None) -> float | None:
    if vaa is None or icfes_pond is None:
        return None
    return round(vaa - icfes_pond, 2)


def semaforo_brecha(b: float | None) -> str:
    """Semáforo de brecha (fuente única). Umbrales del modelo v3.1."""
    if b is None:
        return "Sin ICFES"
    if b > 1.0:
        return "Verde"
    if b >= -0.5:
        return "Amarillo"
    if b >= -1.5:
        return "Naranja"
    return "Rojo"


def progresion_h2_h1(h1: float | None, h2: float | None) -> str:
    if h1 is None or h2 is None:
        return "—"
    if h2 > h1:
        return "Progreso"
    if h2 == h1:
        return "Estancamiento"
    return "Regresión"


def estado_estudiante(vaa_prom: float | None, regresiones: int) -> str:
    """Clasifica el estado de seguimiento de un estudiante."""
    if regresiones is not None and regresiones >= 3:
        return "Alerta"
    if vaa_prom is not None and vaa_prom >= 3.7:
        return "Monitor"
    return "Regular"


# ── Presentación (colores) — derivados de la lógica, sin tocar datos ─────
COLOR_SEMAFORO = {
    "Verde": "#3B6D11", "Amarillo": "#BA7517", "Naranja": "#993C1D",
    "Rojo": "#A32D2D", "Sin ICFES": "#5F5E5A",
}
BG_SEMAFORO = {
    "Verde": "#EAF3DE", "Amarillo": "#FAEEDA", "Naranja": "#FAECE7",
    "Rojo": "#FCEBEB", "Sin ICFES": "#F1EFE8",
}
COLOR_NIVEL = {
    "Logrado": "#3B6D11", "Comprensión": "#BA7517",
    "Recuperación": "#A32D2D", "Sin evaluar": "#5F5E5A",
}
