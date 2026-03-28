"""
KI-Texterstellung — Post SV Klötze
3 Varianten pro Anfrage | Hook + Hauptteil + Punchline
Tonalität: locker, humorvoll, authentisch, Vereinssprache
"""

import os, random, json

BASE = os.path.dirname(__file__)


# ── API Keys laden ──────────────────────────────────────────
def _load_keys():
    keys = {}
    env = os.path.join(BASE, ".env")
    if os.path.exists(env):
        for line in open(env):
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                keys[k.strip()] = v.strip().strip('"\'')
    return (
        keys.get("GOOGLE_API_KEY")    or os.environ.get("GOOGLE_API_KEY", ""),
        keys.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_API_KEY", ""),
        keys.get("NVIDIA_API_KEY")    or os.environ.get("NVIDIA_API_KEY", ""),
        keys.get("NVIDIA_MODEL")      or os.environ.get("NVIDIA_MODEL", "moonshotai/kimi-k2-instruct"),
    )


# ── Prompts ─────────────────────────────────────────────────
SYSTEM_PROMPT = """Du schreibst Instagram-Posts für den Tischtennisverein Post SV Klötze.

TONALITÄT: locker, humorvoll, authentisch, echte Vereinssprache, selbstkritisch wenn nötig
VERBOTEN: „In einem spannenden Spiel...", „Mit vollem Einsatz...", generische Sportfloskeln, übertriebenes Lob
ERLAUBT: Ironie, Selbstironie, Tischtennis-Insider, kurze Sätze, direkte Ansprache

STRUKTUR jedes Posts:
1. Hook (erste Zeile — zwingt zum Weiterlesen, max 10 Wörter)
2. Hauptteil (Spielinfo/Event, 1-3 Sätze)
3. Punchline (witziger Abschluss oder Wiedererkennung)
4. 2-4 passende Emojis (integriert, nicht am Ende aufgereiht)
5. Hashtags: #PostSVKlötze #Tischtennis #TTVSA + 2-3 passende

AUSGABE: Genau 3 Varianten, nummeriert mit ---VARIANTE 1---, ---VARIANTE 2---, ---VARIANTE 3---
Jede Variante hat einen anderen Stil: humorvoll | selbstkritisch | motivierend/stolz
"""

INSPIRATION = [
    "1.000.000 Noppen können sich nicht irren",
    "Tischtennis ist wie Schach, nur schneller",
    "Wenn Tischtennis einfach wäre, würde es Fußball heißen",
    "Alle haben gewonnen – wir an Erfahrung, der Gegner an Punkten",
    "Tischtennisspieler spielen Fußball nur zum Aufwärmen",
    "Tischtennis & Bier – darum sind wir hier",
    "Der Sieg war zum Greifen nah, leider hatte der Gegner längere Arme",
    "Der Plan war perfekt, bis der Ball ins Spiel kam",
    "Manche sammeln Briefmarken, wir Netzroller",
    "Aus dem Weg, ich muss zum Tischtennis",
]


def _build_prompt(post_type, team_name, home_team="", away_team="",
                   result="", match_date="", keywords="",
                   score_home=None, score_away=None,
                   event_title="", event_text=""):

    kw_txt = f"\nNutzer-Stichworte: {keywords}" if keywords.strip() else ""
    insp = random.choice(INSPIRATION)

    if post_type in ("result_win", "result_loss", "result_draw"):
        try:
            sh = int(result.split(":")[0])
            sa = int(result.split(":")[1])
            diff = abs(sh - sa)
            margin = "knapp (1-2 Punkte)" if diff <= 2 else "deutlich (3+ Punkte)"
        except:
            margin = ""

        outcome_map = {
            "result_win":  f"SIEG {result} ({margin})",
            "result_loss": f"NIEDERLAGE {result} ({margin})",
            "result_draw": f"UNENTSCHIEDEN {result}",
        }
        outcome = outcome_map[post_type]

        return f"""{SYSTEM_PROMPT}

KONTEXT:
Sport: Tischtennis
Mannschaft: {team_name}
Heimteam: {home_team}
Gastteam: {away_team}
Ergebnis: {outcome}
Datum: {match_date}{kw_txt}

Inspiration (nicht kopieren, nur als Stilgefühl): „{insp}"

Schreibe 3 Varianten für diesen Ergebnis-Post. Beziehe dich konkret auf das Ergebnis {result}."""

    elif post_type in ("upcoming_single", "upcoming_collection"):
        opponents = away_team or home_team
        return f"""{SYSTEM_PROMPT}

KONTEXT:
Sport: Tischtennis
Mannschaft: {team_name}
Spiel: {home_team} vs {away_team}
Datum: {match_date}{kw_txt}

Inspiration: „{insp}"

Schreibe 3 Varianten für eine Spielankündigung. Aufbau Vorfreude, aber mit Humor."""

    elif post_type == "event":
        return f"""{SYSTEM_PROMPT}

KONTEXT:
Vereinspost (kein Spiel)
Titel: {event_title}
Datum: {match_date}
Details: {event_text}{kw_txt}

Inspiration: „{insp}"

Schreibe 3 Varianten für diesen Event-Post. Locker, einladend, mit Charme."""

    else:
        return f"""{SYSTEM_PROMPT}

Schreibe 3 allgemeine Tischtennis-Posts für Post SV Klötze.{kw_txt}"""


def _parse_variants(raw_text):
    """Extrahiert bis zu 3 Textvarianten aus der KI-Antwort."""
    variants = []
    if "---VARIANTE" in raw_text.upper():
        parts = raw_text.upper().split("---VARIANTE")
        for part in parts[1:]:
            # Inhalt nach der Nummer
            lines = raw_text[raw_text.upper().find("---VARIANTE" + part[:20]):].split("\n")
            content_lines = []
            skip = True
            for line in lines:
                if skip and ("VARIANTE" in line.upper() or line.strip() == ""):
                    skip = False
                    continue
                if not skip:
                    if "---VARIANTE" in line.upper() and content_lines:
                        break
                    content_lines.append(line)
            text = "\n".join(content_lines).strip()
            if text:
                variants.append(text)
    else:
        # Fallback: Text in 3 gleiche Teile aufteilen
        variants = [raw_text.strip()]

    # Sauber per Separator aufteilen wenn nötig
    if len(variants) < 2:
        # Versuche andere Trennzeichen
        for sep in ["---", "***", "===", "\n\n\n"]:
            parts = raw_text.split(sep)
            parts = [p.strip() for p in parts if len(p.strip()) > 30]
            if len(parts) >= 2:
                variants = parts[:3]
                break

    return variants[:3] if variants else [raw_text.strip()]


def _call_google(prompt, api_key, model="gemini-2.0-flash"):
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        r = client.models.generate_content(model=model, contents=prompt)
        return r.text.strip()
    except ImportError:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        m = genai.GenerativeModel(model)
        r = m.generate_content(prompt)
        return r.text.strip()


def _call_anthropic(prompt, api_key, model="claude-sonnet-4-6"):
    import anthropic
    client = anthropic.Anthropic(api_key=api_key)
    msg = client.messages.create(
        model=model, max_tokens=1200,
        messages=[{"role": "user", "content": prompt}]
    )
    return msg.content[0].text.strip()


def _call_nvidia_kimi(prompt, api_key, model="moonshotai/kimi-k2-instruct"):
    """Nvidia NIM API — OpenAI-kompatibel."""
    from openai import OpenAI
    client = OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=api_key,
    )
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "Du bist ein kreativer Social-Media-Texter für den Tischtennisverein Post SV Klötze."},
            {"role": "user",   "content": prompt},
        ],
        max_tokens=1200,
        temperature=0.85,
    )
    return response.choices[0].message.content.strip()


def generate_variants(post_type, team_name, home_team="", away_team="",
                       result="", match_date="", keywords="",
                       event_title="", event_text="") -> list[str]:
    """
    Hauptfunktion: Gibt immer 3 Textvarianten zurück.
    KI-first, Fallback auf lokale Bibliothek.
    """
    g_key, a_key, nv_key, nv_model = _load_keys()
    prompt = _build_prompt(
        post_type, team_name, home_team, away_team,
        result, match_date, keywords,
        event_title=event_title, event_text=event_text
    )

    raw = None

    # 1. Nvidia / Kimi (bevorzugt wenn Key vorhanden)
    if nv_key:
        try:
            raw = _call_nvidia_kimi(prompt, nv_key, nv_model)
            print(f"Kimi via Nvidia OK")
        except Exception as e:
            print(f"Nvidia/Kimi Fehler: {e}")

    # 2. Google Gemini
    if not raw and g_key:
        try:
            raw = _call_google(prompt, g_key)
            print("Google OK")
        except Exception as e:
            print(f"Google Fehler: {e}")

    # 3. Anthropic
    if not raw and a_key:
        try:
            raw = _call_anthropic(prompt, a_key)
            print("Anthropic OK")
        except Exception as e:
            print(f"Anthropic Fehler: {e}")

    if raw:
        variants = _parse_variants(raw)
        if variants:
            return variants

    # Lokale Fallback-Bibliothek
    return _local_fallback(post_type, team_name, home_team, away_team,
                            result, match_date, keywords)


def _local_fallback(post_type, team_name, home_team, away_team,
                     result, match_date, keywords) -> list[str]:
    """Lokale Spruch-Bibliothek als Fallback — 3 Varianten."""
    opp = away_team if any(kw in home_team for kw in ["Post", "PSV"]) else home_team
    opp = opp or "dem Gegner"
    tags = "#PostSVKlötze #Tischtennis #TTVSA"
    kw = f" ({keywords})" if keywords.strip() else ""

    if post_type == "result_win":
        try:
            diff = abs(int(result.split(":")[0]) - int(result.split(":")[1]))
        except:
            diff = 3
        if diff <= 2:
            return [
                f"Zittersieg, aber zählt trotzdem! 😅\n{result} gegen {opp} – knappes Ding, aber unseres.{kw}\nWer sagt, Nerven liegen blank, liegt goldrichtig.\n\n{tags} #Sieg",
                f"Erfahrung schlägt Talent. Manchmal. Heute jedenfalls. {result} 🏓\nGegen {opp} war's nicht schön, aber effektiv.\nHaupstsache drei Punkte.\n\n{tags}",
                f"1.000.000 Noppen können sich nicht irren – {result}! 💪\n{opp} hat alles gegeben. Wir halt ein bisschen mehr.\n\n{tags} #Sieg",
            ]
        else:
            return [
                f"Tischtennisspieler spielen Fußball nur zum Aufwärmen. 🏆\nHeute {result} gegen {opp}. Klare Aussage.\n\n{tags} #Sieg",
                f"{result} – wenn der Ball gehorcht, ist das Tischtennis. 😎\n{opp} hatte keine Chance. Respekt trotzdem.\n\n{tags}",
                f"Tischtennis ist wie Schach, nur schneller. {result} ⚡\nHeute hat das Tempo gestimmt. {opp} verabschiedet sich.\n\n{tags} #Sieg",
            ]

    elif post_type == "result_loss":
        try:
            diff = abs(int(result.split(":")[0]) - int(result.split(":")[1]))
        except:
            diff = 3
        if diff <= 2:
            return [
                f"Knapper geht's kaum. {result} gegen {opp}. 😤\nDer Sieg war da – kurz. Dann war er weg.\nNächstes Mal.\n\n{tags}",
                f"Alle haben gewonnen – wir an Erfahrung, der Gegner an Punkten. {result} 📚\n{opp} hatte heute die längeren Arme.\n\n{tags}",
                f"Der Plan war perfekt, bis der Ball ins Spiel kam. {result} 🏓\nManche Niederlagen sind lehrreich. Diese hier auch. Bestimmt.\n\n{tags}",
            ]
        else:
            return [
                f"Wenn Tischtennis einfach wäre, würde es Fußball heißen. {result} 😅\n{opp} heute stärker – klar und deutlich.\nWir kommen wieder.\n\n{tags}",
                f"{result}. Sagen wir mal: Lehrreicher Abend. 📖\n{opp} hat heute alles richtig gemacht. Wir... auch einiges.\n\n{tags}",
                f"Aus dem Weg, ich muss zum Training. {result} gegen {opp}. 💪\nNiederlage abgehakt, Schläger gewetzt, weiter.\n\n{tags}",
            ]

    elif post_type == "result_draw":
        return [
            f"Unentschieden – beide Seiten zu stolz zum Verlieren. {result} 🤝\n{opp} und wir, gleich stark. Heute.\n\n{tags}",
            f"Manche sammeln Briefmarken, wir Netzroller – und heute einen Punkt. {result} 📌\n{opp} darf sich auch freuen.\n\n{tags}",
            f"Tischtennis & Fairness – darum sind wir hier. {result} gegen {opp}. 🏓\nEin Punkt ist besser als keiner.\n\n{tags}",
        ]

    elif post_type in ("upcoming_single", "upcoming_collection"):
        return [
            f"Schläger gewetzt, Tisch gewischt. ⚡\n{team_name} empfängt {opp}{' am ' + match_date if match_date else ''}. Wer kommt?\n\n{tags} #Spieltag",
            f"Tischtennis & Vorfreude – darum sind wir hier. 🏓\nNächster Gegner: {opp}. Wir freuen uns.\n\n{tags}",
            f"1.000.000 Noppen können sich nicht irren. 💪\n{match_date + ': ' if match_date else ''}{team_name} vs {opp}. Kommt vorbei!\n\n{tags} #Spieltag",
        ]

    elif post_type == "event":
        return [
            f"Etwas läuft beim Post SV Klötze. 👀\nMehr Infos: gleich.\n\n{tags}",
            f"Wir haben Post. 📬\nNächste Meldung von Post SV Klötze.\n\n{tags}",
            f"Post SV Klötze hat was zu sagen. 🏓\n\n{tags}",
        ]

    return [
        f"Post SV Klötze ist dabei. 🏓\n\n{tags}",
        f"Tischtennis pur beim Post SV Klötze. 💪\n\n{tags}",
        f"1.000.000 Noppen – Post SV Klötze. ⚡\n\n{tags}",
    ]


# Rückwärtskompatibilität
def generate_post_text(post_type, team_name, home_team="", away_team="",
                        result="", match_date="", keywords="", **kwargs) -> str:
    variants = generate_variants(post_type, team_name, home_team, away_team,
                                  result, match_date, keywords)
    return variants[0] if variants else ""


if __name__ == "__main__":
    vs = generate_variants("result_win", "Post Klötze II",
                            "Post Klötze II", "S-W Bismark VI",
                            "7:2", "18.03.2026", "Derby, spannend")
    for i, v in enumerate(vs, 1):
        print(f"\n── Variante {i} ──")
        print(v)
