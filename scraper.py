"""
Scraper für mytischtennis.de / click-tt
Holt Spielpläne und Ergebnisse für Post SV Klötze / Post Klötze
"""

import requests
from bs4 import BeautifulSoup
from datetime import datetime, date
import re
import time

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "de-DE,de;q=0.9",
}

BASE_URL = "https://www.mytischtennis.de"
OVERVIEW_URL = "https://www.mytischtennis.de/click-tt/TTVSA/25--26/ligen/Altmark-Salzwedel_25--26"

# Alle möglichen Schreibweisen des Vereins auf der Webseite
CLUB_KEYWORDS = [
    "Post Klötze",
    "Post SV Klötze",
    "Post SV Kloetze",
    "Post Kloetze",
    "PSV Klötze",
]


def is_club_team(name):
    """Prüft ob ein Teamname zu Post SV Klötze gehört."""
    name_lower = name.lower()
    for kw in CLUB_KEYWORDS:
        if kw.lower() in name_lower:
            return True
    return False


def fetch(url, retries=3):
    """Lädt eine URL und gibt BeautifulSoup zurück."""
    for attempt in range(retries):
        try:
            r = requests.get(url, headers=HEADERS, timeout=15)
            r.raise_for_status()
            r.encoding = "utf-8"
            return BeautifulSoup(r.text, "html.parser")
        except Exception as e:
            print(f"  Versuch {attempt+1} fehlgeschlagen für {url}: {e}")
            if attempt < retries - 1:
                time.sleep(2)
    return None


def find_league_links(soup):
    """
    Sucht alle Liga-Links auf der Übersichtsseite.
    Gibt Liste von URLs zurück (Spielplan-Seiten).
    """
    links = []
    if not soup:
        return links

    for a in soup.find_all("a", href=True):
        href = a["href"]
        # Liga-Links enthalten /gruppe/ oder /ligen/ mit einer Gruppen-ID
        if "/gruppe/" in href or ("/ligen/" in href and "25--26" in href):
            full = href if href.startswith("http") else BASE_URL + href
            # Spielplan-URL bauen
            if "/tabelle/" in full:
                spielplan = full.replace("/tabelle/gesamt", "/spielplan/gesamt")
                spielplan = spielplan.replace("/tabelle/gruppe", "/spielplan/gesamt")
            elif "/spielplan/" not in full:
                if full.endswith("/"):
                    spielplan = full + "spielplan/gesamt"
                else:
                    spielplan = full + "/spielplan/gesamt"
            else:
                spielplan = full

            if spielplan not in links:
                links.append(spielplan)

    return links


def parse_spielplan_table(soup, spielplan_url=""):
    """
    Parst die Spielplan-Tabelle einer Liga-Seite.
    Format: Datum | Zeit | Halle | Heimmannschaft | Gastmannschaft | PDF | Ergebnis
    """
    matches = []
    if not soup:
        return matches

    # Alle Tabellen durchsuchen
    tables = soup.find_all("table")

    for table in tables:
        headers = [th.get_text(strip=True).lower() for th in table.find_all("th")]

        # Prüfe ob es eine Spielplan-Tabelle ist
        is_spielplan = any(h in ["datum", "heimmannschaft", "gastmannschaft", "heim", "gast"]
                           for h in headers)
        if not is_spielplan and not any("mannschaft" in h for h in headers):
            # Auch ohne Header versuchen (manche Tabellen haben keine th)
            first_row = table.find("tr")
            if first_row:
                cells = first_row.find_all(["td", "th"])
                cell_texts = [c.get_text(strip=True).lower() for c in cells]
                is_spielplan = any(t in ["datum", "heimmannschaft", "gastmannschaft"]
                                   for t in cell_texts)

        rows = table.find_all("tr")
        current_date = None

        for row in rows:
            cells = row.find_all(["td", "th"])
            if len(cells) < 4:
                continue

            texts = [c.get_text(strip=True) for c in cells]

            # Datum extrahieren (kann in erster Zelle oder per rowspan geerbt sein)
            date_match = re.search(r'(\d{2})\.(\d{2})\.(\d{2,4})', texts[0])
            if date_match:
                ds = date_match.group()
                try:
                    if len(ds) == 8:  # 13.03.26 → 2026
                        current_date = datetime.strptime(ds, "%d.%m.%y").date()
                    else:
                        current_date = datetime.strptime(ds, "%d.%m.%Y").date()
                except:
                    pass

            # Heimmannschaft und Gastmannschaft finden
            home = ""
            away = ""
            result = ""

            # Versuche bekannte Spaltenreihenfolge:
            # Datum | Zeit | Halle | Heimmannschaft | Gastmannschaft | PDF | Ergebnis
            if len(texts) >= 5:
                # Teste verschiedene Positionen
                for i in range(len(texts) - 1):
                    t = texts[i]
                    # Team-Namen sind meistens keine Zahlen und keine kurzen Strings
                    if (len(t) > 3 and not re.match(r'^\d{1,2}:\d{2}', t)
                            and not re.match(r'^\d+$', t)
                            and "." not in t[:3]):
                        # Prüfe ob nächste Zelle auch ein Teamname sein könnte
                        if i + 1 < len(texts):
                            t2 = texts[i + 1]
                            if (len(t2) > 3 and not re.match(r'^\d{1,2}:\d{2}', t2)
                                    and not re.match(r'^\d+$', t2)):
                                # Beide könnten Teamnamen sein
                                # Prüfe ob einer unser Verein ist
                                if is_club_team(t) or is_club_team(t2):
                                    home = t
                                    away = t2
                                    break

            # Ergebnis suchen (Format: X:Y, aber KEINE Uhrzeiten wie 19:30 oder 20:00)
            # Tischtennis Kreisliga: max 9 Punkte pro Seite, Format 9:0 bis 5:4
            # Uhrzeiten haben immer a >= 6 (früheste Uhrzeit 6:00)
            # UND b ist 0, 15, 30, 45 oder ähnlich (bei Uhrzeiten ≥ 0)
            # Sicherste Lösung: beide Zahlen müssen ≤ 9+2 = max 11 sein
            for t in texts:
                t_clean = t.replace(" ", "")
                m2 = re.match(r'^(\d{1,2}):(\d{1,2})$', t_clean)
                if m2:
                    a, b = int(m2.group(1)), int(m2.group(2))
                    # Tischtennis: max 9 Punkte pro Seite (Kreisliga = 9 Einzel)
                    # Niemals eine Uhrzeit wenn beide Zahlen ≤ 9
                    if a <= 9 and b <= 9:
                        result = t.strip()
                        break

            if home and away and (is_club_team(home) or is_club_team(away)):
                match_date = current_date
                is_home = is_club_team(home)
                team_name = home if is_home else away

                # Sieg/Niederlage/Unentschieden
                is_win = None
                if result:
                    try:
                        sh, sa = [int(x) for x in result.split(":")]
                        our = sh if is_home else sa
                        their = sa if is_home else sh
                        if our > their:
                            is_win = True
                        elif our < their:
                            is_win = False
                        else:
                            is_win = None  # Unentschieden
                    except:
                        pass

                matches.append({
                    "date": match_date,
                    "date_str": match_date.strftime("%d.%m.%Y") if match_date else "",
                    "home_team": home,
                    "away_team": away,
                    "result": result,
                    "is_home": is_home,
                    "is_result": bool(result),
                    "is_upcoming": bool(match_date and match_date >= date.today() and not result),
                    "is_win": is_win,
                    "team_name": team_name,
                    "source_url": spielplan_url,
                })

    return matches


def get_all_matches():
    """
    Hauptfunktion: Durchsucht alle Ligen nach Post Klötze Spielen.
    Gibt dict zurück: { team_name: [matches] }
    """
    print(f"Lade Übersichtsseite: {OVERVIEW_URL}")
    soup = fetch(OVERVIEW_URL)

    if not soup:
        print("Übersichtsseite nicht erreichbar!")
        return {}

    # Liga-Links finden
    league_links = find_league_links(soup)
    print(f"Gefundene Liga-Links: {len(league_links)}")

    # Alle gefundenen Matches
    all_results = {}

    # Jede Liga-Seite durchsuchen
    for url in league_links:
        print(f"  Prüfe: {url}")
        liga_soup = fetch(url)
        if not liga_soup:
            continue

        matches = parse_spielplan_table(liga_soup, url)
        if matches:
            print(f"    → {len(matches)} Klötze-Spiele gefunden!")
            for m in matches:
                team = m["team_name"]
                if team not in all_results:
                    all_results[team] = []
                # Duplikate vermeiden
                key = f"{m['home_team']}|{m['away_team']}|{m['date_str']}"
                existing_keys = [f"{x['home_team']}|{x['away_team']}|{x['date_str']}"
                                  for x in all_results[team]]
                if key not in existing_keys:
                    all_results[team].append(m)

        time.sleep(0.5)  # Höfliche Pause zwischen Requests

    print(f"\nGesamt: {len(all_results)} Mannschaft(en), "
          f"{sum(len(v) for v in all_results.values())} Spiele")

    return all_results


def get_recent_and_upcoming(all_matches, days_ahead=30, days_back=14):
    """Filtert auf aktuelle Ergebnisse und bevorstehende Spiele."""
    today = date.today()
    filtered = {}

    for team, matches in all_matches.items():
        relevant = []
        for m in matches:
            if m.get("date"):
                delta = (m["date"] - today).days
                if -days_back <= delta <= days_ahead:
                    relevant.append(m)
            elif m.get("is_result"):
                relevant.append(m)
        if relevant:
            filtered[team] = sorted(relevant, key=lambda x: x.get("date") or date.min)

    return filtered


if __name__ == "__main__":
    results = get_all_matches()
    for team, matches in results.items():
        print(f"\n{team}:")
        for m in matches:
            status = "✅" if m["is_result"] else "📅"
            print(f"  {status} {m['date_str']}: {m['home_team']} vs {m['away_team']} {m['result']}")
