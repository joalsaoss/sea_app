"""
settings.py — Configuración central. Único punto para constantes y rutas.
"""
from pathlib import Path

APP_NOMBRE = "Sistema de Evaluación del Aprendizaje (SEA)"
APP_VERSION = "3.1"
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "sea.db"

# Umbral mínimo de agregación para anonimización en reportes
UMBRAL_MIN_AGREGACION = 5

# Roles del sistema (deben coincidir con la tabla rol_acceso)
ROLES = ("docente", "coordinador", "decano", "admin", "analista")
