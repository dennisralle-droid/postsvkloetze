# 🏓 Post SV Klötze — Instagram Post Generator

Ein KI-gestütztes Tool für kleine Sportvereine zur automatischen Erstellung von Social-Media-Posts — kostenlos und ohne IT-Kenntnisse bedienbar.

## ✨ Features

- **🔄 Automatischer Spielplan-Abruf** von mytischtennis.de (4 Mannschaften)
- **🤖 KI-Textgenerierung** — 3 Varianten pro Post (humorvoll / selbstkritisch / motivierend)
- **🎨 10 Design-Templates** für 1080×1080 und 1080×1350 Instagram-Posts
- **📱 Mobile-friendly** Weboberfläche (Streamlit)
- **🖼️ Logo & Teamfoto** Integration
- **📅 Sammelankündigungen** für mehrere Spiele auf einen Blick
- **🎭 Event-Posts** für vereinsinterne Ankündigungen
- **📊 Post-Verlauf** mit Gepostet-Markierung
- **🔌 Multi-Provider KI**: Nvidia/Kimi, Google Gemini, Anthropic Claude, lokaler Fallback

## 🖼️ Designs

| Design | Stil |
|--------|------|
| 🌑 Dark/Neon | Dunkler Hintergrund mit Neon-Akzenten |
| 🌈 Vibrant | Leuchtendes Lila/Blau |
| ⚡ Bold | Kräftiges Blau/Gelb |
| 🌅 Sunset | Warme Orange/Rot-Töne |
| 🧊 Ice Blue | Kühles Eisblau |
| 🔥 Fire | Feuer-Gradient |
| 🏆 Trophy Gold | Elegantes Gold |
| 🎯 Retro Pop | Retro Lila/Gelb |
| ⬛ Split Screen | Zweigeteilt |
| ⬜ Minimalist | Schlicht & modern |

## 🚀 Installation

```bash
git clone https://github.com/dennisralle-droid/postsvkloetze.git
cd postsvkloetze

# Abhängigkeiten installieren
pip install -r requirements.txt

# API Keys konfigurieren (optional)
cp .env.example .env
# .env mit deinen Keys befüllen

# App starten
streamlit run app_web.py
```

## ⚙️ Konfiguration

Erstelle eine `.env` Datei (siehe `.env.example`):

```env
NVIDIA_API_KEY=dein_nvidia_key
NVIDIA_MODEL=moonshotai/kimi-k2.5
GOOGLE_API_KEY=dein_google_key
ANTHROPIC_API_KEY=dein_anthropic_key
```

Ohne API-Keys funktioniert die App mit dem eingebauten lokalen Fallback-System.

## 🏃 Als Systemdienst (Linux)

```bash
# Systemd Service einrichten
sudo cp postsvkloetze.service /etc/systemd/system/
sudo systemctl enable postsvkloetze
sudo systemctl start postsvkloetze
```

Die App ist dann unter `http://localhost:8501` erreichbar.

## 📦 Abhängigkeiten

- Python 3.9+
- Streamlit
- Pillow (PIL)
- BeautifulSoup4
- Requests
- OpenAI SDK (für Nvidia/Kimi-Anbindung)
- Google GenerativeAI

## 🎯 Zielgruppe

Kleine ehrenamtlich geführte Sportvereine die:
- Keine dedizierte Social-Media-Person haben
- Professionell wirkende Posts erstellen wollen
- Keine IT-Kenntnisse mitbringen
- Kostenlos oder günstig arbeiten müssen

## 📄 Lizenz

MIT License — kostenlos nutzbar, auch für andere Vereine anpassbar.

## 🤝 Mitmachen

Pull Requests willkommen! Besonders gesucht:
- Weitere Design-Templates
- Unterstützung anderer Tischtennisverbände
- Instagram Graph API Integration
