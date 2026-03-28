"""
Post SV Klötze — Instagram Post Generator v2
Streamlit Web-App | KI-first | 3 Textvarianten | Event-Posts | Mobile-friendly
"""

import streamlit as st
import os, sys, io, shutil, json
from datetime import datetime, date
from PIL import Image, ImageFile

ImageFile.LOAD_TRUNCATED_IMAGES = True
sys.path.insert(0, os.path.dirname(__file__))

from scraper import get_all_matches, get_recent_and_upcoming
from text_generator import generate_variants
from image_composer import compose_result_image, compose_announcement_image, DESIGN_FUNCS
from post_tracker import save_post, get_all_posts, mark_as_posted, delete_post
from config import CLUB_SHORT, CLUB_KEYWORDS

BASE        = os.path.dirname(__file__)
ASSETS      = os.path.join(BASE, "assets")
LOGOS       = os.path.join(ASSETS, "logos")
TEAMS       = os.path.join(BASE, "assets", "teams")
OPP         = os.path.join(ASSETS, "opponents")
EXTRA       = os.path.join(ASSETS, "extra")
OUTPUT      = os.path.join(BASE, "output")
PREFS       = os.path.join(BASE, "prefs.json")
MATCHES_CACHE = os.path.join(BASE, "matches_cache.json")
for d in [ASSETS, LOGOS, TEAMS, OPP, EXTRA, OUTPUT]:
    os.makedirs(d, exist_ok=True)


def save_matches_cache(matches: dict):
    """Spieldaten als JSON speichern."""
    try:
        serializable = {}
        for team, ms in matches.items():
            serializable[team] = []
            for m in ms:
                mc = dict(m)
                if isinstance(mc.get("date"), date):
                    mc["date"] = mc["date"].isoformat()
                if isinstance(mc.get("date_obj"), date):
                    mc["date_obj"] = mc["date_obj"].isoformat()
                serializable[team].append(mc)
        with open(MATCHES_CACHE, "w", encoding="utf-8") as f:
            json.dump({"saved_at": datetime.now().isoformat(), "data": serializable}, f,
                      ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Cache-Fehler: {e}")


def load_matches_cache() -> dict:
    """Gecachte Spieldaten laden."""
    try:
        if not os.path.exists(MATCHES_CACHE):
            return {}
        with open(MATCHES_CACHE, encoding="utf-8") as f:
            cache = json.load(f)
        result = {}
        for team, ms in cache.get("data", {}).items():
            result[team] = []
            for m in ms:
                if isinstance(m.get("date"), str) and m["date"]:
                    m["date"] = date.fromisoformat(m["date"])
                if isinstance(m.get("date_obj"), str) and m["date_obj"]:
                    m["date_obj"] = date.fromisoformat(m["date_obj"])
                result[team].append(m)
        return result
    except Exception as e:
        print(f"Cache-Ladefehler: {e}")
        return {}

# Altes Logo migrieren
_old = os.path.join(ASSETS, "logo.png")
_new = os.path.join(LOGOS, "logo_1.png")
if os.path.exists(_old) and not os.path.exists(_new):
    shutil.copy(_old, _new)

# ── Einstellungen (Persistenz) ──────────────────────────────
def load_prefs():
    try:
        return json.load(open(PREFS))
    except:
        return {}

def save_prefs(prefs):
    json.dump(prefs, open(PREFS, "w"), indent=2)

# ── Seite ────────────────────────────────────────────────────
st.set_page_config(
    page_title="🏓 Post SV Klötze",
    page_icon="🏓",
    layout="wide",
    initial_sidebar_state="collapsed"
)

st.markdown("""
<style>
  /* Banner nicht abschneiden */
  .main > div:first-child { padding-top: 0 !important; }
  .block-container { padding: 0.5rem 1rem 2rem !important; }
  header[data-testid="stHeader"] { display: none !important; }
  h1,h2,h3 { margin-top: 0.2rem; }
  div[data-testid="stButton"] button { border-radius: 8px; font-size: 15px; }
  div[data-testid="stSelectbox"] { font-size: 15px; }
  .header-bar {
    background: linear-gradient(120deg,#0050A0,#003370);
    color:white; padding:14px 20px; border-radius:10px; margin-bottom:12px;
  }
  /* Varianten-Karten als klickbare Buttons */
  .var-btn button {
    text-align: left !important; white-space: normal !important;
    height: auto !important; padding: 10px 14px !important;
    line-height: 1.4 !important;
  }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="header-bar">
  <b>🏓 Post SV Klötze · Instagram Post Generator</b>
  <span style="float:right;opacity:.7;font-size:13px">v2.0</span>
</div>
""", unsafe_allow_html=True)

# ── Session State ────────────────────────────────────────────
prefs = load_prefs()
defaults = {
    "matches": load_matches_cache(), "sel_match": None, "sel_team": "",
    "variants": [], "sel_variant": 0, "custom_text": "",
    "img_path": "", "coll_text": "", "coll_img": "",
    "active_logo": prefs.get("active_logo"),
    "design": prefs.get("design", list(DESIGN_FUNCS.keys())[0]),
    "show_logo": prefs.get("show_logo", True),
    "show_photo": prefs.get("show_photo", True),
    "opp_logo": prefs.get("opp_logo", ""),
    "keywords": "",
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


# ── Hilfsfunktionen ──────────────────────────────────────────
def get_logos():
    return sorted([os.path.join(LOGOS, f) for f in os.listdir(LOGOS)
                   if f.lower().endswith((".png",".jpg",".jpeg",".webp"))])

def active_logo():
    logos = get_logos()
    if not logos: return None
    if st.session_state.active_logo and os.path.exists(st.session_state.active_logo):
        return st.session_state.active_logo
    return logos[0]

def safe_img(path):
    try:
        i = Image.open(path); i.load(); return i
    except: return None

def set_logo_for_render():
    """Kopiert aktives Logo nach assets/logo.png für den Renderer."""
    lp = active_logo()
    if lp:
        shutil.copy(lp, os.path.join(ASSETS, "logo.png"))

def persist_pref(key, val):
    prefs[key] = val
    save_prefs(prefs)

def dl_button(path, key_suffix):
    """Download-Button für ein Bild."""
    if path and os.path.exists(path):
        img = safe_img(path)
        if img:
            buf = io.BytesIO()
            img.save(buf, "PNG")
            st.download_button("⬇️ Herunterladen", buf.getvalue(),
                               os.path.basename(path), "image/png",
                               use_container_width=True, key=f"dl_{key_suffix}")

def get_opp_logos():
    return sorted([os.path.join(OPP, f) for f in os.listdir(OPP)
                   if f.lower().endswith((".png",".jpg",".jpeg",".webp"))])

def get_extra_imgs():
    return sorted([os.path.join(EXTRA, f) for f in os.listdir(EXTRA)
                   if f.lower().endswith((".png",".jpg",".jpeg",".webp"))])


# ══════════════════════════════════════════════════════════════
# SIDEBAR — Einstellungen
# ══════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### ⚙️ Einstellungen")

    with st.expander("🔑 API Keys", expanded=True):
        env_path = os.path.join(BASE, ".env")
        keys = {}
        if os.path.exists(env_path):
            for line in open(env_path):
                if "=" in line and not line.startswith("#"):
                    k2, v2 = line.strip().split("=", 1)
                    keys[k2.strip()] = v2.strip().strip('"\'')

        st.markdown("**🥇 Kimi 2.5 (Nvidia)** — bevorzugt")
        nv = st.text_input("Nvidia API Key", value=keys.get("NVIDIA_API_KEY",""), type="password",
                            help="https://build.nvidia.com → API Key")
        nv_model = st.text_input("Modellname", value=keys.get("NVIDIA_MODEL","moonshotai/kimi-k2-instruct"),
                                  help="Exakter Modellname von build.nvidia.com")
        st.markdown("**Fallback-Modelle:**")
        g = st.text_input("Google Gemini", value=keys.get("GOOGLE_API_KEY",""), type="password")
        a = st.text_input("Anthropic Claude", value=keys.get("ANTHROPIC_API_KEY",""), type="password")

        if st.button("💾 Speichern", use_container_width=True, key="save_keys"):
            lines = []
            if nv: lines.append(f'NVIDIA_API_KEY="{nv}"')
            if nv_model: lines.append(f'NVIDIA_MODEL="{nv_model}"')
            if g: lines.append(f'GOOGLE_API_KEY="{g}"')
            if a: lines.append(f'ANTHROPIC_API_KEY="{a}"')
            open(env_path,"w").write("\n".join(lines))
            st.success("✅ Gespeichert!")

        # Status anzeigen
        st.markdown("**Status:**")
        st.markdown(f"{'🟢' if keys.get('NVIDIA_API_KEY') else '🔴'} Kimi/Nvidia")
        st.markdown(f"{'🟢' if keys.get('GOOGLE_API_KEY') else '🔴'} Google Gemini")
        st.markdown(f"{'🟢' if keys.get('ANTHROPIC_API_KEY') else '🔴'} Anthropic")

    with st.expander("🎨 Logos verwalten"):
        logos = get_logos()
        if logos:
            st.markdown("**Auswählen (anklicken) · 🗑️ zum Löschen:**")
            cols = st.columns(min(len(logos), 3))
            for i, lp in enumerate(logos):
                with cols[i % 3]:
                    img_l = safe_img(lp)
                    if img_l: st.image(img_l, width=70)
                    active = (active_logo() == lp)
                    if st.button("✅ Aktiv" if active else f"Logo {i+1}",
                                  key=f"sel_logo_{i}", use_container_width=True):
                        st.session_state.active_logo = lp
                        persist_pref("active_logo", lp)
                    if not active:
                        if st.button("🗑️", key=f"del_logo_{i}", use_container_width=True,
                                     help="Dieses Logo löschen"):
                            os.remove(lp)
                            st.success(f"Logo {i+1} gelöscht!")
                            st.rerun()
        logo_up = st.file_uploader("➕ Logo hochladen", type=["png","jpg","jpeg","webp"], key="lup")
        if logo_up and st.button("📥 Speichern", key="save_lup", use_container_width=True):
            idx = len(get_logos()) + 1
            Image.open(logo_up).convert("RGBA").save(os.path.join(LOGOS, f"logo_{idx}.png"))
            st.success(f"Logo {idx} gespeichert!")

    with st.expander("📸 Teamfotos"):
        photos = [f for f in os.listdir(TEAMS) if f.lower().endswith((".jpg",".jpeg",".png",".webp"))]
        for fname in sorted(photos):
            c1, c2 = st.columns([3,1])
            with c1: st.caption(os.path.splitext(fname)[0].replace("_"," ").title())
            with c2:
                if st.button("🗑️", key=f"delt_{fname}"):
                    os.remove(os.path.join(TEAMS, fname))
        tname = st.text_input("Mannschaft", key="tpn", placeholder="Post Klötze II")
        tf = st.file_uploader("Foto", type=["png","jpg","jpeg","webp"], key="tpu")
        if tf and tname and st.button("📥 Speichern", key="save_tp", use_container_width=True):
            safe = tname.lower().replace(" ","_").replace(".","")
            Image.open(tf).save(os.path.join(TEAMS, safe + os.path.splitext(tf.name)[1]))
            st.success(f"✅ Gespeichert!")

    with st.expander("🆚 Gegner-Logos"):
        opp_logos = get_opp_logos()
        for op in opp_logos:
            c1, c2 = st.columns([3,1])
            with c1: st.caption(os.path.basename(op))
            with c2:
                if st.button("🗑️", key=f"delo_{op}"):
                    os.remove(op)
        of = st.file_uploader("Gegner-Logo hochladen", type=["png","jpg","jpeg","webp"], key="opu")
        oname = st.text_input("Vereinsname", key="opn", placeholder="SV Mustergegner")
        if of and oname and st.button("📥 Speichern", key="save_op", use_container_width=True):
            safe = oname.lower().replace(" ","_")
            Image.open(of).convert("RGBA").save(os.path.join(OPP, safe + ".png"))
            st.success("✅ Gespeichert!")

    st.divider()
    st.caption("🏓 Post SV Klötze · v2.0")


# ══════════════════════════════════════════════════════════════
# TABS
# ══════════════════════════════════════════════════════════════
tab_spiele, tab_event, tab_sammlung, tab_verlauf = st.tabs([
    "🏓 Spielpost", "🎉 Event-Post", "📢 Sammelankündigung", "📋 Verlauf"
])


# ══════════════════════════════════════════════════════════════
# TAB 1: SPIELPOST
# ══════════════════════════════════════════════════════════════
with tab_spiele:
    col_l, col_r = st.columns([1, 1.3], gap="medium")

    # ── Linke Spalte: Spiele ──
    with col_l:
        st.markdown("#### 📡 Spieldaten")
        # Cache-Info anzeigen
        if os.path.exists(MATCHES_CACHE):
            try:
                cache_info = json.load(open(MATCHES_CACHE))
                saved = cache_info.get("saved_at", "")[:16].replace("T", " ")
                st.caption(f"📦 Letzte Aktualisierung: {saved}")
            except:
                pass

        if st.button("🔄 Spiele abrufen", use_container_width=True, type="primary", key="fetch_btn"):
            with st.spinner("Lade von mytischtennis.de…"):
                try:
                    all_m = get_all_matches()
                    st.session_state.matches = get_recent_and_upcoming(all_m) or all_m
                    save_matches_cache(st.session_state.matches)
                    st.session_state.sel_match = None
                    st.session_state.variants = []
                    st.session_state.img_path = ""
                    st.success(f"✅ {len(st.session_state.matches)} Mannschaft(en) geladen & gespeichert")
                except Exception as e:
                    st.error(f"Fehler: {e}")

        if st.session_state.matches:
            for team, matches in st.session_state.matches.items():
                sorted_m = sorted(matches, key=lambda x: x.get("date") or date.min)
                with st.expander(f"🏓 {team}", expanded=True):
                    for i, m in enumerate(sorted_m):
                        d = m["date"].strftime("%d.%m.%Y") if m.get("date") else "?"
                        res = m.get("result","")
                        home, away = m.get("home_team","?"), m.get("away_team","?")
                        if res:
                            try:
                                is_h = any(kw.lower() in home.lower() for kw in CLUB_KEYWORDS)
                                sh, sa = [int(x) for x in res.split(":")]
                                our = sh if is_h else sa; their = sa if is_h else sh
                                icon = "✅" if our>their else "❌" if our<their else "🤝"
                            except: icon="✅"
                            lbl = f"{icon} {d} · {res}"
                        else:
                            lbl = f"📅 {d} · vs {away if any(kw.lower() in home.lower() for kw in CLUB_KEYWORDS) else home}"

                        if st.button(lbl, key=f"m_{team}_{i}", use_container_width=True):
                            st.session_state.sel_match = m
                            st.session_state.sel_team = team
                            st.session_state.variants = []
                            st.session_state.sel_variant = 0
                            st.session_state.img_path = ""
                            st.session_state.custom_text = ""
        else:
            st.info("Noch keine Daten geladen.")

    # ── Rechte Spalte: Post erstellen ──
    with col_r:
        st.markdown("#### ✍️ Post erstellen")

        if not st.session_state.sel_match:
            st.info("👈 Links ein Spiel auswählen.")
        else:
            m    = st.session_state.sel_match
            team = st.session_state.sel_team
            res  = m.get("result","")
            home = m.get("home_team","")
            away = m.get("away_team","")
            d    = m["date"].strftime("%d.%m.%Y") if m.get("date") else ""
            is_h = m.get("is_home")

            # Match-Typ
            is_win, match_type = None, "upcoming_single"
            if res:
                try:
                    is_h2 = any(kw.lower() in home.lower() for kw in CLUB_KEYWORDS)
                    sh, sa = [int(x) for x in res.split(":")]
                    our = sh if is_h2 else sa; their = sa if is_h2 else sh
                    if our > their:   match_type, is_win = "result_win", True
                    elif our < their: match_type, is_win = "result_loss", False
                    else:             match_type, is_win = "result_draw", None
                except: match_type, is_win = "result_win", True

            badge = ("🟢 Heimspiel" if is_h else "🟠 Auswärtsspiel") if is_h is not None else ""
            st.markdown(f"**{team}** · {d} · {badge}")
            st.markdown(f"`{home}` **{res if res else 'vs.'}** `{away}`")

            # Keywords
            keywords = st.text_input(
                "💬 Stichworte für die KI (optional)",
                value=st.session_state.keywords,
                placeholder="z.B. Derby, knapp, Pech, stark, coole Atmosphäre",
                key="kw_input"
            )
            st.session_state.keywords = keywords

            # Gegner-Logo auswählen
            opp_logos = get_opp_logos()
            opp_logo_path = None
            if opp_logos:
                opp_names = ["(keins)"] + [os.path.splitext(os.path.basename(p))[0].replace("_"," ").title()
                                            for p in opp_logos]
                sel_opp = st.selectbox("🆚 Gegner-Logo", opp_names, key="opp_sel")
                if sel_opp != "(keins)":
                    idx = opp_names.index(sel_opp) - 1
                    opp_logo_path = opp_logos[idx]

            # ── 3 Textvarianten ──
            if st.button("🤖 3 Textvarianten generieren", use_container_width=True,
                          type="primary", key="gen_vars"):
                with st.spinner("KI denkt nach… (3 Varianten)"):
                    try:
                        st.session_state.variants = generate_variants(
                            match_type, team, home, away, res, d, keywords
                        )
                        st.session_state.sel_variant = 0
                        st.session_state.custom_text = st.session_state.variants[0]
                    except Exception as e:
                        st.error(f"Fehler: {e}")

            if st.session_state.variants:
                st.markdown("**Variante wählen — einfach anklicken:**")
                var_labels = ["😄 Humorvoll", "😅 Selbstkritisch", "💪 Motivierend"]
                for vi, vtext in enumerate(st.session_state.variants):
                    is_active = (st.session_state.sel_variant == vi)
                    border = "2px solid #0050A0" if is_active else "1px solid #ddd"
                    bg = "#eef4ff" if is_active else "#fafafa"
                    label = var_labels[vi] if vi < len(var_labels) else f"Variante {vi+1}"
                    check = "✅ " if is_active else ""
                    preview = vtext[:100] + "…" if len(vtext) > 100 else vtext
                    btn_label = f"{check}**{label}**\n{preview}"
                    if st.button(btn_label, key=f"sel_var_{vi}", use_container_width=True):
                        st.session_state.sel_variant = vi
                        st.session_state.custom_text = vtext
                        # Textfeld-State direkt setzen → kein Leer-Bug
                        st.session_state["ta_post"] = vtext

            # Textfeld — State direkt aus session_state
            if "ta_post" not in st.session_state:
                st.session_state["ta_post"] = st.session_state.get("custom_text", "")

            post_text = st.text_area(
                "📝 Post-Text (bearbeitbar):",
                height=160,
                placeholder="Varianten generieren oder direkt schreiben…",
                key="ta_post"
            )

            st.divider()
            st.markdown("#### 🎨 Design & Bild")

            dc1, dc2 = st.columns(2)
            with dc1:
                design = st.selectbox("Design", list(DESIGN_FUNCS.keys()),
                                       index=list(DESIGN_FUNCS.keys()).index(st.session_state.design)
                                       if st.session_state.design in DESIGN_FUNCS else 0,
                                       key="design_sel")
                if design != st.session_state.design:
                    st.session_state.design = design
                    persist_pref("design", design)

            with dc2:
                show_photo = st.toggle("🖼️ Teamfoto", value=st.session_state.show_photo, key="tog_photo")
                show_logo  = st.toggle("🎨 Logo", value=st.session_state.show_logo, key="tog_logo")
                if show_photo != st.session_state.show_photo:
                    st.session_state.show_photo = show_photo
                    persist_pref("show_photo", show_photo)
                if show_logo != st.session_state.show_logo:
                    st.session_state.show_logo = show_logo
                    persist_pref("show_logo", show_logo)

            post_fmt = st.radio(
                "📐 Format",
                options=["square", "portrait"],
                format_func=lambda x: "◻️ Quadrat (1:1 · 1080×1080)" if x == "square" else "📱 Hochformat (4:5 · 1080×1350)",
                horizontal=True,
                key="post_fmt"
            )

            if st.button("🖼️ Post-Bild erstellen", use_container_width=True, type="primary", key="create_btn"):
                post_text = st.session_state.get("ta_post", "").strip()
                if not post_text:
                    st.warning("Bitte Text eingeben oder generieren!")
                else:
                    with st.spinner("Erstelle Bild…"):
                        try:
                            set_logo_for_render()
                            is_up = not bool(res)
                            fname = f"post_{team.replace(' ','_')}_{d.replace('.','')}.png"
                            path = compose_result_image(
                                team_name=team, home_team=home, away_team=away,
                                result=res or "vs.", post_text=post_text,
                                match_date=d, is_win=is_win,
                                output_filename=fname, design=design,
                                is_upcoming=is_up, is_home=is_h,
                                opponent_logo_path=opp_logo_path,
                                show_team_photo=show_photo,
                                show_logo=show_logo,
                                fmt=post_fmt,
                            )
                            st.session_state.img_path = path
                            save_post(team, home, away, res, d, match_type, post_text, path)
                            st.success("✅ Bild erstellt!")
                        except Exception as e:
                            import traceback
                            st.error(f"Fehler: {e}\n\n{traceback.format_exc()}")

            if st.session_state.img_path and os.path.exists(st.session_state.img_path):
                img_p = safe_img(st.session_state.img_path)
                if img_p:
                    st.image(img_p, use_container_width=True)
                dl_button(st.session_state.img_path, "spielpost")


# ══════════════════════════════════════════════════════════════
# TAB 2: EVENT-POST
# ══════════════════════════════════════════════════════════════
with tab_event:
    st.markdown("#### 🎉 Event-Post erstellen")
    st.caption("Für Vereins-Events, Ankündigungen oder freie Posts ohne Spielbezug.")

    ec1, ec2 = st.columns([1, 1.2], gap="medium")

    with ec1:
        event_title = st.text_input("📌 Titel (optional)", placeholder="z.B. Jahreshauptversammlung")
        event_date  = st.text_input("📅 Datum (optional)", placeholder="z.B. 25.04.2026")
        event_text  = st.text_area("📝 Was soll kommuniziert werden?",
                                    height=120,
                                    placeholder="z.B. Wir suchen Verstärkung für unsere 3. Mannschaft! Training jeden Donnerstag 19:30 Uhr.")
        event_kw    = st.text_input("💬 Stichworte", placeholder="z.B. einladend, lustig, Sport, Familie")

        ev_design = st.selectbox("🎨 Design", list(DESIGN_FUNCS.keys()), key="ev_design")
        ev_photo  = st.toggle("🖼️ Teamfoto", value=True, key="ev_photo")
        ev_logo   = st.toggle("🎨 Logo", value=True, key="ev_logo")
        ev_fmt    = st.radio("📐 Format", ["square","portrait"],
                             format_func=lambda x: "◻️ Quadrat (1:1)" if x=="square" else "📱 Hochformat (4:5)",
                             horizontal=True, key="ev_fmt")

        # Extra-Bild
        extra_imgs = get_extra_imgs()
        ev_extra_path = None
        if extra_imgs:
            ei_names = ["(keins)"] + [os.path.basename(p) for p in extra_imgs]
            sel_ei = st.selectbox("🖼️ Extra-Bild", ei_names, key="ev_extra")
            if sel_ei != "(keins)":
                ev_extra_path = extra_imgs[ei_names.index(sel_ei)-1]
        ev_extra_up = st.file_uploader("Extra-Bild hochladen", type=["png","jpg","jpeg","webp"], key="ev_eu")
        if ev_extra_up and st.button("📥 Speichern & Nutzen", key="ev_eu_save"):
            dest = os.path.join(EXTRA, ev_extra_up.name)
            Image.open(ev_extra_up).save(dest)
            ev_extra_path = dest
            st.success("✅")

        if st.button("🤖 3 Varianten generieren", use_container_width=True,
                      type="primary", key="ev_gen"):
            with st.spinner("KI generiert…"):
                try:
                    st.session_state["ev_variants"] = generate_variants(
                        "event", "Post SV Klötze",
                        match_date=event_date, keywords=event_kw,
                        event_title=event_title, event_text=event_text
                    )
                    st.session_state["ev_sel"] = 0
                    st.session_state["ev_text"] = st.session_state["ev_variants"][0]
                except Exception as e:
                    st.error(f"Fehler: {e}")

    with ec2:
        if st.session_state.get("ev_variants"):
            st.markdown("**Variante wählen — einfach anklicken:**")
            labels = ["😄 Humorvoll", "😅 Locker", "💪 Einladend"]
            for vi, vt in enumerate(st.session_state["ev_variants"]):
                is_a = (st.session_state.get("ev_sel", 0) == vi)
                check = "✅ " if is_a else ""
                label = labels[vi] if vi < len(labels) else f"V{vi+1}"
                preview = vt[:100] + "…" if len(vt) > 100 else vt
                if st.button(f"{check}**{label}**\n{preview}", key=f"ev_sel_{vi}",
                              use_container_width=True):
                    st.session_state["ev_sel"] = vi
                    st.session_state["ev_text"] = vt
                    st.session_state["ta_event"] = vt

        if "ta_event" not in st.session_state:
            st.session_state["ta_event"] = st.session_state.get("ev_text", "")

        ev_post_text = st.text_area(
            "📝 Post-Text:",
            height=160,
            placeholder="Varianten generieren oder direkt schreiben…",
            key="ta_event"
        )

        if st.button("🖼️ Event-Bild erstellen", use_container_width=True,
                      type="primary", key="ev_create"):
            ev_post_text = st.session_state.get("ta_event", "").strip()
            if not ev_post_text:
                st.warning("Bitte Text eingeben!")
            else:
                with st.spinner("Erstelle Bild…"):
                    try:
                        set_logo_for_render()
                        fname = f"event_{datetime.now().strftime('%Y%m%d_%H%M')}.png"
                        # Event nutzt "upcoming"-Modus (blauer Hintergrund)
                        path = compose_result_image(
                            team_name="Post SV Klötze",
                            home_team=event_title or "Post SV Klötze",
                            away_team="",
                            result="",
                            post_text=ev_post_text,
                            match_date=event_date,
                            is_win=None,
                            output_filename=fname,
                            design=ev_design,
                            is_upcoming=True,
                            is_home=None,
                            show_team_photo=ev_photo,
                            show_logo=ev_logo,
                            fmt=ev_fmt,
                        )
                        st.session_state["ev_img"] = path
                        save_post("Post SV Klötze", event_title or "", "", "", event_date,
                                  "event", ev_post_text, path)
                        st.success("✅ Erstellt!")
                    except Exception as e:
                        import traceback
                        st.error(f"Fehler: {e}\n\n{traceback.format_exc()}")

        if st.session_state.get("ev_img") and os.path.exists(st.session_state["ev_img"]):
            img_e = safe_img(st.session_state["ev_img"])
            if img_e: st.image(img_e, use_container_width=True)
            dl_button(st.session_state["ev_img"], "event")


# ══════════════════════════════════════════════════════════════
# TAB 3: SAMMELANKÜNDIGUNG
# ══════════════════════════════════════════════════════════════
with tab_sammlung:
    st.markdown("#### 📢 Sammelankündigung")
    st.caption("Alle bevorstehenden Spiele in einem Post — wähle aus & gestalte.")

    if not st.session_state.matches:
        st.warning("Bitte zuerst im Tab 'Spielpost' Spiele abrufen!")
    else:
        # Bevorstehende sammeln
        upcoming = []
        for team, matches in st.session_state.matches.items():
            for m in matches:
                has_res = bool(m.get("result")) and m.get("is_result", False)
                is_fut  = m.get("date") and m["date"] >= date.today()
                if is_fut and not has_res:
                    is_h = any(kw.lower() in m.get("home_team","").lower() for kw in CLUB_KEYWORDS)
                    opp = m.get("away_team","") if is_h else m.get("home_team","")
                    upcoming.append({
                        "team": team,
                        "date": m["date"].strftime("%d.%m.%Y") if m.get("date") else "?",
                        "date_obj": m.get("date"),
                        "opponent": opp,
                        "home": m.get("home_team",""),
                        "away": m.get("away_team",""),
                        "is_home": is_h,
                    })
        upcoming.sort(key=lambda x: x.get("date_obj") or date.max)

        if not upcoming:
            st.info("Keine bevorstehenden Spiele.")
        else:
            st.markdown(f"**{len(upcoming)} bevorstehende Spiele:**")
            selected = []
            for i, u in enumerate(upcoming):
                badge = "🟢 Heim" if u["is_home"] else "🟠 Auswärts"
                lbl = f"{badge} · {u['date']} · **{u['team']}** vs. {u['opponent']}"
                if st.checkbox(lbl, value=True, key=f"uc_{i}"):
                    selected.append(u)

            sc1, sc2 = st.columns(2)
            with sc1:
                coll_design = st.selectbox("🎨 Design", list(DESIGN_FUNCS.keys()), key="coll_d")
                st.radio("📐 Format", ["square","portrait"],
                         format_func=lambda x: "◻️ Quadrat (1:1)" if x=="square" else "📱 Hochformat (4:5)",
                         horizontal=True, key="coll_fmt")
                coll_kw = st.text_input("💬 Stichworte", key="coll_kw",
                                         placeholder="z.B. Heimspieltag, Derby")
            with sc2:
                logos = get_logos()
                if len(logos) > 1:
                    ln = [f"Logo {i+1}" for i in range(len(logos))]
                    sl = st.selectbox("Logo", ln, key="coll_logo")
                    coll_logo_path = logos[int(sl.split()[-1])-1]
                else:
                    coll_logo_path = active_logo()

            if st.button("🤖 Text generieren", use_container_width=True,
                          type="primary", key="coll_gen"):
                with st.spinner("Generiere…"):
                    try:
                        summary = "\n".join([f"- {u['team']}: {u['date']} vs. {u['opponent']}"
                                             for u in selected]) or "Spieltag"
                        vs = generate_variants("upcoming_collection", CLUB_SHORT,
                                                result=summary, keywords=coll_kw)
                        st.session_state.coll_text = vs[0]
                        st.session_state["ta_coll"] = vs[0]
                    except Exception as e:
                        st.error(f"Fehler: {e}")

            if "ta_coll" not in st.session_state:
                st.session_state["ta_coll"] = st.session_state.get("coll_text", "")

            coll_text = st.text_area("📝 Post-Text:", height=140, key="ta_coll")

            if st.button("🖼️ Bild erstellen", use_container_width=True, key="coll_img_btn"):
                coll_text = st.session_state.get("ta_coll", "").strip()
                if not selected:
                    st.warning("Mindestens ein Spiel auswählen!")
                elif not coll_text:
                    st.warning("Bitte erst Text generieren!")
                else:
                    with st.spinner("Erstelle…"):
                        try:
                            if coll_logo_path:
                                shutil.copy(coll_logo_path, os.path.join(ASSETS, "logo.png"))
                            dmap = {"vibrant":"vibrant","bold":"bold","fire":"fire",
                                    "gold":"gold","sunset":"sunset","ice":"ice",
                                    "retro":"retro","split":"split","minimal":"minimal"}
                            dk = next((v for k,v in dmap.items() if k in coll_design.lower()), "dark")
                            fname = f"ankuend_{datetime.now().strftime('%Y%m%d_%H%M')}.png"
                            path = compose_announcement_image(selected[:5], coll_text, fname, design=dk,
                                                              fmt=st.session_state.get("coll_fmt","square"))
                            st.session_state.coll_img = path
                            save_post(CLUB_SHORT,"","","","","upcoming_collection",coll_text,path)
                            st.success("✅ Erstellt!")
                        except Exception as e:
                            import traceback
                            st.error(f"Fehler: {e}\n\n{traceback.format_exc()}")

            if st.session_state.coll_img and os.path.exists(st.session_state.coll_img):
                img_c = safe_img(st.session_state.coll_img)
                if img_c: st.image(img_c, use_container_width=True)
                dl_button(st.session_state.coll_img, "coll")


# ══════════════════════════════════════════════════════════════
# TAB 4: VERLAUF
# ══════════════════════════════════════════════════════════════
with tab_verlauf:
    st.markdown("#### 📋 Post-Verlauf")
    col_f1, col_f2 = st.columns(2)
    with col_f1:
        only_open = st.checkbox("Nur ausstehende")
    with col_f2:
        if st.button("🔄 Aktualisieren", key="refresh_hist"):
            pass

    posts = get_all_posts(60)
    if not posts:
        st.info("Noch keine Posts erstellt.")
    else:
        for p in posts:
            if only_open and p["posted_to_instagram"]: continue
            badge = "✅" if p["posted_to_instagram"] else "⏳"
            title = f"{badge} {(p['created_at'] or '')[:10]} · {p['team_name']} · {p['result'] or 'Ankündigung/Event'}"
            with st.expander(title, expanded=False):
                c1, c2 = st.columns([1,1])
                with c1:
                    if p["image_path"] and os.path.exists(p["image_path"]):
                        img_v = safe_img(p["image_path"])
                        if img_v: st.image(img_v, use_container_width=True)
                    dl_button(p.get("image_path",""), f"hist_{p['id']}")
                with c2:
                    st.markdown(f"**Team:** {p['team_name']}")
                    st.markdown(f"**Ergebnis:** {p.get('result') or '—'}")
                    st.markdown(f"**Datum:** {p.get('match_date') or '—'}")
                    if p.get("post_text"):
                        st.text_area("Text", p["post_text"][:400], height=100,
                                     disabled=True, key=f"ptxt_{p['id']}")
                    b1, b2 = st.columns(2)
                    with b1:
                        if not p["posted_to_instagram"]:
                            if st.button("✅ Gepostet", key=f"mk_{p['id']}", use_container_width=True):
                                mark_as_posted(p["id"])
                                st.success("✅")
                    with b2:
                        if st.button("🗑️ Löschen", key=f"rm_{p['id']}", use_container_width=True):
                            delete_post(p["id"])
                            st.success("Gelöscht!")
