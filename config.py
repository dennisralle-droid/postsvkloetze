"""
Konfiguration für Post SV Klötze Instagram-Post-Generator
"""

# Verein
CLUB_NAME = "Post SV Klötze"
CLUB_SHORT = "PSV Klötze"

# Suchbegriffe zum Erkennen von Vereinsnamen in Spielplänen
CLUB_KEYWORDS = [
    "Post Klötze",
    "Post SV Klötze",
    "Post SV Kloetze",
    "Post Kloetze",
    "PSV Klötze",
]

# mytischtennis.de URL
CLICKTT_BASE_URL = "https://www.mytischtennis.de/click-tt/TTVSA/25--26/ligen/Altmark-Salzwedel_25--26"
CLICKTT_API_BASE = "https://www.mytischtennis.de"

# Mannschaften (werden automatisch aus der Webseite befüllt, hier als Fallback)
TEAMS = [
    "Post SV Klötze 1",
    "Post SV Klötze 2",
    "Post SV Klötze 3",
    "Post SV Klötze 4",
]

# API Keys (werden aus Umgebungsvariablen oder .env geladen)
GOOGLE_API_KEY = ""   # Wird aus .env geladen
ANTHROPIC_API_KEY = ""  # Wird aus .env geladen

# Bevorzugtes KI-Modell
AI_PROVIDER = "google"  # "google" oder "anthropic"
GOOGLE_MODEL = "gemini-2.0-flash"
ANTHROPIC_MODEL = "claude-sonnet-4-6"

# Bild-Einstellungen
POST_WIDTH = 1080
POST_HEIGHT = 1080
BACKGROUND_COLOR = (255, 255, 255)  # Weiß
PRIMARY_COLOR = (0, 80, 160)        # Blau (Post SV Klötze)
ACCENT_COLOR = (255, 200, 0)        # Gelb

# Pfade
LOGO_PATH = "assets/logo.png"
TEAMS_PHOTOS_DIR = "assets/teams/"
OUTPUT_DIR = "output/"
DB_PATH = "posts.db"

# Lustige Beispielsprüche als Fallback
EXAMPLE_PHRASES_WIN = [
    "Tischtennisspieler spielen Fußball nur zum Aufwärmen.",
    "Der Gegner kam, sah und verlor. So läuft's.",
    "Wir haben heute nicht verloren. Das Gegenteil davon.",
    "Mit Herz, Schläger und ein bisschen Glück — aber hauptsächlich Können!",
]

EXAMPLE_PHRASES_LOSS = [
    "Der Sieg war zum Greifen nah, leider hatte der Gegner längere Arme.",
    "Der Plan war perfekt, bis der Ball ins Spiel kam.",
    "Manche Niederlagen sind lehrreich. Diese hier auch — irgendwie.",
    "Wir haben tapfer gekämpft. Der Tisch hat gewonnen.",
]

EXAMPLE_PHRASES_DRAW = [
    "Unentschieden: Beide Seiten haben verloren zu gewinnen.",
    "Punkteteilung — wir sind großzügig heute.",
    "Manchmal ist ein Punkt wie kein Punkt. Aber immerhin.",
]

EXAMPLE_PHRASES_UPCOMING = [
    "Tischtennisspieler spielen Fußball nur zum Aufwärmen.",
    "Manche sammeln Briefmarken, wir Netzroller.",
    "Bald ist es wieder so weit — Schläger raus, Gegner zittern.",
    "Die Vorbereitung läuft. Der Tisch ist gewacht.",
]
