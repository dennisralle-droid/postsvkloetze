# 🏓 Post SV Klötze — Projektstand
*Letzte Aktualisierung: 16.03.2026*

## Was ist das?
Ein Instagram Post Generator für den **Post SV Klötze Tischtennisverein**.
- Läuft als **Web-App auf dem Server** (Streamlit)
- Erreichbar unter: **http://161.97.175.6:8501**
- Startet automatisch beim Server-Neustart (systemd Service)

## Aktueller Status: ✅ Läuft & funktioniert

### Was funktioniert:
- [x] Spiele automatisch abrufen von mytischtennis.de (alle 4 Mannschaften)
- [x] 10 Design-Templates zur Auswahl
- [x] KI-Texterstellung (ohne API Key: smarte Fallback-Texte)
- [x] Heimspiel/Auswärtsspiel-Badge im Bild
- [x] Bis zu 3 Logos hochladbar & per Klick wählbar
- [x] Teamfotos hochladen & dauerhaft speichern
- [x] Sammelankündigung (alle bevorstehenden Spiele, chronologisch, auswählbar)
- [x] Post-Verlauf mit Download & "Gepostet"-Markierung
- [x] Bilder herunterladen (manuell auf Instagram posten)

### Bekannte offene Punkte / Ideen für später:
- [ ] KI-Texte mit Google Gemini API Key (kostenlos: aistudio.google.com) — aktuell Fallback-Texte
- [ ] Direkt-Posting auf Instagram (via Instagram Graph API — braucht Meta Business Account)
- [ ] Android-App (via BeeWare/Briefcase — Folgeschritt)
- [ ] Automatische Benachrichtigung wenn neues Ergebnis online ist

---

## Technische Details

### Server
- **IP:** 161.97.175.6
- **Port:** 8501
- **OS:** Linux (vmd191357)
- **Service:** `systemctl status postsvkloetze`

### Projektordner
```
/root/.openclaw/workspace/postsvkloetze/
├── app_web.py          — Haupt-Web-App (Streamlit)
├── scraper.py          — Datenabruf mytischtennis.de
├── text_generator.py   — KI-Texterstellung (Google/Anthropic + Fallbacks)
├── image_composer.py   — 10 Design-Templates (PIL/Pillow)
├── post_tracker.py     — SQLite Datenbank für Post-Verlauf
├── config.py           — Konfiguration, Vereinsname, Keywords
├── posts.db            — Datenbank (alle erstellten Posts)
├── assets/
│   ├── logos/          — Vereinslogos (logo_1.png, logo_2.png, ...)
│   └── teams/          — Mannschaftsfotos
└── output/             — Erstellte Post-Bilder (PNG)
```

### Service-Befehle
```bash
systemctl status postsvkloetze    # Status prüfen
systemctl restart postsvkloetze   # Neu starten
systemctl stop postsvkloetze      # Stoppen
journalctl -u postsvkloetze -f    # Live-Logs
```

### Scraper — Wichtige Details
- Vereinsname auf mytischtennis.de: **"Post Klötze"** (nicht "Post SV Klötze"!)
- CLUB_KEYWORDS in config.py angepasst
- Ergebnisse: nur Zahlen ≤ 9 pro Seite (Kreisliga = max 9 Einzel)
- Liga-URLs werden automatisch von der Übersichtsseite gefunden
- 4 Mannschaften: Post Klötze, Post Klötze II, Post Klötze III, Post Klötze IV

### 10 Design-Templates
| Key | Name | Stil |
|-----|------|------|
| dark | 🌑 Dark/Neon | Dunkel, leuchtende Akzente |
| vibrant | 🌈 Vibrant | Farbiger Gradient, weißes Panel |
| bold | ⚡ Bold | Grafisch, gelber Keil |
| sunset | 🌅 Sunset | Orange/Pink Glasmorphism |
| ice | 🧊 Ice Blue | Kühl, minimalistisch |
| fire | 🔥 Fire | Schwarz/Orange Glut |
| gold | 🏆 Trophy Gold | Gold auf Schwarz |
| retro | 🎯 Retro Pop | Gepunktet, vintage |
| split | ⬛ Split Screen | Diagonal zweigeteilt |
| minimal | ⬜ Minimalist | Weiß, schmaler Farbstreifen |

---

## Mögliche nächste Schritte (Priorität)

### 1. Google API Key einrichten (einfach, kostenlos)
→ https://aistudio.google.com → API Key erstellen
→ In der App unter ⚙️ → API Keys eintragen
→ Dann werden Texte individuell von KI generiert statt Fallbacks

### 2. Designs verfeinern
- Auf echte Bilder/Logos warten und anpassen
- Farbschema an Vereinsfarben anpassen
- Eventuell eigene Schriftart einbinden

### 3. Instagram direkt-Posting (aufwändiger)
- Braucht: Meta Business Account + Facebook Page + Instagram Professional
- API: Instagram Graph API (kostenlos, aber Einrichtung ~1-2h)
- Ich kann das komplett einrichten wenn gewünscht

### 4. Automatisierung
- Täglicher Cronjob: Neue Ergebnisse prüfen & Post vorbereiten
- Push-Benachrichtigung wenn neues Ergebnis online

---

## Session-Zusammenfassung (16.03.2026)
Dennis hat heute das komplette Tool von Grund auf mit mir entwickelt:
- Angefangen mit der Idee → fertige laufende Web-App in ~3 Stunden
- Alle wichtigen Bugs gefixt (Scraper, Uhrzeiten als Ergebnisse, Design-Loops)
- 10 Designs erstellt, Logo-Verwaltung, Heimspiel-Badge
- Läuft stabil als systemd-Service

**Nächste Session:** Einfach http://161.97.175.6:8501 öffnen und weitermachen!
