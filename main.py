"""
Post SV Klötze - Instagram Post Generator
Hauptanwendung mit GUI (CustomTkinter)
"""

import os
import sys
import threading
import subprocess
from datetime import datetime, date

import customtkinter as ctk
from PIL import Image, ImageTk

# Eigene Module
from scraper import get_all_matches, get_recent_and_upcoming
from text_generator import generate_post_text
from image_composer import compose_result_image, compose_announcement_image
from post_tracker import save_post, get_all_posts, mark_as_posted, delete_post, is_already_posted
from config import CLUB_NAME, OUTPUT_DIR

# GUI-Theme
ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

PRIMARY = "#0050A0"
ACCENT = "#FFC800"


class PostGeneratorApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title(f"🏓 {CLUB_NAME} - Instagram Post Generator")
        self.geometry("1200x800")
        self.minsize(900, 600)
        
        self.current_matches = {}
        self.current_post_text = ""
        self.current_image_path = ""
        self.selected_match = None
        self.preview_image = None
        
        self._build_ui()
        self._load_history()
    
    def _build_ui(self):
        """Erstellt die Benutzeroberfläche."""
        
        # Header
        header = ctk.CTkFrame(self, fg_color=PRIMARY, height=70, corner_radius=0)
        header.pack(fill="x", side="top")
        header.pack_propagate(False)
        
        ctk.CTkLabel(
            header, 
            text=f"🏓 {CLUB_NAME} · Instagram Post Generator",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color="white"
        ).pack(side="left", padx=20, pady=15)
        
        ctk.CTkLabel(
            header,
            text="v1.0",
            font=ctk.CTkFont(size=12),
            text_color="#aaccff"
        ).pack(side="right", padx=20)
        
        # Hauptbereich
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.pack(fill="both", expand=True, padx=15, pady=10)
        
        # Linke Spalte: Spiele & Steuerung
        left = ctk.CTkFrame(main, width=380, fg_color="transparent")
        left.pack(side="left", fill="y", padx=(0, 8))
        left.pack_propagate(False)
        
        # Mitte: Post-Bearbeitung
        mid = ctk.CTkFrame(main, fg_color="transparent")
        mid.pack(side="left", fill="both", expand=True, padx=8)
        
        # Rechte Spalte: Vorschau & History
        right = ctk.CTkFrame(main, width=300, fg_color="transparent")
        right.pack(side="right", fill="y", padx=(8, 0))
        right.pack_propagate(False)
        
        self._build_left(left)
        self._build_mid(mid)
        self._build_right(right)
    
    def _build_left(self, parent):
        """Linke Spalte: Spiele laden und auswählen."""
        
        # Daten laden
        frame_load = ctk.CTkFrame(parent, corner_radius=10)
        frame_load.pack(fill="x", pady=(0, 8))
        
        ctk.CTkLabel(frame_load, text="📡 Spieldaten", 
                     font=ctk.CTkFont(size=15, weight="bold")).pack(pady=(10, 5), padx=15, anchor="w")
        
        self.btn_load = ctk.CTkButton(
            frame_load, text="🔄 Spiele von mytischtennis.de laden",
            command=self._load_matches_thread,
            fg_color=PRIMARY, hover_color="#003d7a",
            height=40
        )
        self.btn_load.pack(padx=15, pady=(0, 8), fill="x")
        
        self.status_label = ctk.CTkLabel(
            frame_load, text="Noch keine Daten geladen.",
            font=ctk.CTkFont(size=11), text_color="gray"
        )
        self.status_label.pack(padx=15, pady=(0, 10), anchor="w")
        
        # Spielliste
        frame_matches = ctk.CTkFrame(parent, corner_radius=10)
        frame_matches.pack(fill="both", expand=True)
        
        ctk.CTkLabel(frame_matches, text="🗒️ Aktuelle Spiele",
                     font=ctk.CTkFont(size=15, weight="bold")).pack(pady=(10, 5), padx=15, anchor="w")
        
        self.matches_scroll = ctk.CTkScrollableFrame(frame_matches, height=350)
        self.matches_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        
        # Sammelbeitrag Button
        self.btn_collection = ctk.CTkButton(
            frame_matches,
            text="📢 Sammelankündigung erstellen",
            command=self._create_collection_post,
            fg_color="#2a6e2a", hover_color="#1d4d1d",
            height=36
        )
        self.btn_collection.pack(padx=15, pady=(0, 10), fill="x")
    
    def _build_mid(self, parent):
        """Mittlere Spalte: Text bearbeiten und Post erstellen."""
        
        # Post-Text
        frame_text = ctk.CTkFrame(parent, corner_radius=10)
        frame_text.pack(fill="both", expand=True, pady=(0, 8))
        
        header_row = ctk.CTkFrame(frame_text, fg_color="transparent")
        header_row.pack(fill="x", padx=15, pady=(10, 5))
        
        ctk.CTkLabel(header_row, text="✍️ Post-Text",
                     font=ctk.CTkFont(size=15, weight="bold")).pack(side="left")
        
        self.btn_regenerate = ctk.CTkButton(
            header_row, text="🔁 Neu generieren",
            command=self._regenerate_text,
            width=140, height=30,
            fg_color="gray50", hover_color="gray30"
        )
        self.btn_regenerate.pack(side="right")
        
        self.text_box = ctk.CTkTextbox(frame_text, height=180, font=ctk.CTkFont(size=13))
        self.text_box.pack(fill="both", expand=True, padx=15, pady=(0, 10))
        self.text_box.insert("0.0", "Wähle ein Spiel aus der Liste, um einen Post zu erstellen.")
        
        # Einstellungen
        frame_settings = ctk.CTkFrame(parent, corner_radius=10)
        frame_settings.pack(fill="x", pady=(0, 8))
        
        ctk.CTkLabel(frame_settings, text="⚙️ Einstellungen",
                     font=ctk.CTkFont(size=15, weight="bold")).pack(pady=(10, 5), padx=15, anchor="w")
        
        settings_grid = ctk.CTkFrame(frame_settings, fg_color="transparent")
        settings_grid.pack(fill="x", padx=15, pady=(0, 10))
        
        ctk.CTkLabel(settings_grid, text="KI-Provider:").grid(row=0, column=0, sticky="w", pady=4)
        self.ai_provider = ctk.CTkOptionMenu(
            settings_grid, values=["Google Gemini", "Anthropic Claude"],
            width=150
        )
        self.ai_provider.grid(row=0, column=1, padx=(10, 0), sticky="w")
        
        ctk.CTkLabel(settings_grid, text="Logo:").grid(row=1, column=0, sticky="w", pady=4)
        self.btn_logo = ctk.CTkButton(
            settings_grid, text="📁 Logo auswählen...",
            command=self._select_logo, width=150, height=30,
            fg_color="gray60", hover_color="gray40"
        )
        self.btn_logo.grid(row=1, column=1, padx=(10, 0), sticky="w")
        
        # API Keys
        ctk.CTkLabel(settings_grid, text="Google API:").grid(row=2, column=0, sticky="w", pady=4)
        self.google_key_entry = ctk.CTkEntry(settings_grid, width=150, show="*", 
                                              placeholder_text="API Key...")
        self.google_key_entry.grid(row=2, column=1, padx=(10, 0))
        
        ctk.CTkLabel(settings_grid, text="Anthropic API:").grid(row=3, column=0, sticky="w", pady=4)
        self.anthropic_key_entry = ctk.CTkEntry(settings_grid, width=150, show="*",
                                                 placeholder_text="API Key...")
        self.anthropic_key_entry.grid(row=3, column=1, padx=(10, 0))
        
        self.btn_save_keys = ctk.CTkButton(
            frame_settings, text="💾 API Keys speichern",
            command=self._save_api_keys,
            height=32, fg_color="gray50", hover_color="gray30"
        )
        self.btn_save_keys.pack(padx=15, pady=(0, 10), fill="x")
        
        # Post erstellen
        frame_create = ctk.CTkFrame(parent, corner_radius=10)
        frame_create.pack(fill="x")
        
        self.btn_create = ctk.CTkButton(
            frame_create,
            text="🖼️ Post-Bild erstellen",
            command=self._create_post,
            fg_color=PRIMARY, hover_color="#003d7a",
            height=50, font=ctk.CTkFont(size=16, weight="bold")
        )
        self.btn_create.pack(padx=15, pady=10, fill="x")
        
        self.btn_open_folder = ctk.CTkButton(
            frame_create,
            text="📂 Output-Ordner öffnen",
            command=self._open_output_folder,
            height=36, fg_color="gray50", hover_color="gray30"
        )
        self.btn_open_folder.pack(padx=15, pady=(0, 10), fill="x")
    
    def _build_right(self, parent):
        """Rechte Spalte: Bildvorschau und History."""
        
        # Vorschau
        frame_preview = ctk.CTkFrame(parent, corner_radius=10)
        frame_preview.pack(fill="x", pady=(0, 8))
        
        ctk.CTkLabel(frame_preview, text="🖼️ Vorschau",
                     font=ctk.CTkFont(size=15, weight="bold")).pack(pady=(10, 5), padx=10, anchor="w")
        
        self.preview_label = ctk.CTkLabel(
            frame_preview, text="Noch kein Bild erstellt.",
            width=260, height=260,
            fg_color="gray85", corner_radius=8,
            text_color="gray50"
        )
        self.preview_label.pack(padx=10, pady=(0, 10))
        
        # History
        frame_history = ctk.CTkFrame(parent, corner_radius=10)
        frame_history.pack(fill="both", expand=True)
        
        ctk.CTkLabel(frame_history, text="📋 Verlauf",
                     font=ctk.CTkFont(size=15, weight="bold")).pack(pady=(10, 5), padx=10, anchor="w")
        
        self.history_scroll = ctk.CTkScrollableFrame(frame_history, height=200)
        self.history_scroll.pack(fill="both", expand=True, padx=8, pady=(0, 8))
    
    # ---- Funktionen ----
    
    def _load_matches_thread(self):
        """Lädt Spiele in einem Thread."""
        self.btn_load.configure(state="disabled", text="⏳ Lade...")
        self.status_label.configure(text="Verbinde mit mytischtennis.de...")
        thread = threading.Thread(target=self._load_matches, daemon=True)
        thread.start()
    
    def _load_matches(self):
        """Holt Spiele von der Webseite."""
        try:
            all_matches = get_all_matches()
            recent = get_recent_and_upcoming(all_matches)
            
            self.current_matches = recent if recent else all_matches
            self.after(0, self._update_match_list)
        except Exception as e:
            self.after(0, lambda: self.status_label.configure(
                text=f"Fehler: {e}", text_color="red"
            ))
        finally:
            self.after(0, lambda: self.btn_load.configure(
                state="normal", text="🔄 Spiele von mytischtennis.de laden"
            ))
    
    def _update_match_list(self):
        """Aktualisiert die Spielliste in der GUI."""
        # Alte Einträge löschen
        for widget in self.matches_scroll.winfo_children():
            widget.destroy()
        
        total = sum(len(v) for v in self.current_matches.values())
        self.status_label.configure(
            text=f"✅ {len(self.current_matches)} Teams, {total} Spiele gefunden.",
            text_color="green"
        )
        
        if not self.current_matches:
            ctk.CTkLabel(
                self.matches_scroll,
                text="Keine Spiele gefunden.\nBitte URL in config.py prüfen.",
                text_color="gray"
            ).pack(pady=20)
            return
        
        for team, matches in self.current_matches.items():
            # Team-Header
            ctk.CTkLabel(
                self.matches_scroll,
                text=f"🏓 {team}",
                font=ctk.CTkFont(size=13, weight="bold"),
                text_color=PRIMARY
            ).pack(anchor="w", padx=5, pady=(8, 2))
            
            for m in matches:
                date_str = str(m.get("date", "")) if m.get("date") else ""
                result = m.get("result", "")
                home = m.get("home_team", "?")
                away = m.get("away_team", "?")
                
                if result:
                    label = f"✅ {date_str}: {home} {result} {away}"
                    fg = "#1a6b1a"
                else:
                    label = f"📅 {date_str}: {home} vs {away}"
                    fg = PRIMARY
                
                # Kürzen für Anzeige
                if len(label) > 50:
                    label = label[:47] + "..."
                
                btn = ctk.CTkButton(
                    self.matches_scroll,
                    text=label,
                    command=lambda match=m, t=team: self._select_match(match, t),
                    anchor="w",
                    fg_color="transparent",
                    hover_color="gray90",
                    text_color=fg,
                    height=30,
                    font=ctk.CTkFont(size=11)
                )
                btn.pack(fill="x", padx=5, pady=1)
    
    def _select_match(self, match, team_name):
        """Wählt ein Spiel aus und generiert Text."""
        self.selected_match = match
        self.selected_team = team_name
        
        result = match.get("result", "")
        home = match.get("home_team", "")
        away = match.get("away_team", "")
        date_str = str(match.get("date", "")) if match.get("date") else ""
        
        # Match-Type bestimmen
        if result:
            try:
                parts = result.replace(" ", "").split(":")
                score_h, score_a = int(parts[0]), int(parts[1])
                
                # Heimspiel prüfen
                from config import CLUB_KEYWORDS
                is_home = any(kw.lower() in home.lower() for kw in CLUB_KEYWORDS)
                
                our_score = score_h if is_home else score_a
                their_score = score_a if is_home else score_h
                
                if our_score > their_score:
                    match_type = "result_win"
                elif our_score < their_score:
                    match_type = "result_loss"
                else:
                    match_type = "result_draw"
            except:
                match_type = "result_win"
        else:
            match_type = "upcoming_single"
        
        self.current_match_type = match_type
        
        self.status_label.configure(text=f"Generiere Text für {team_name}...", text_color="gray")
        
        def gen():
            try:
                text = generate_post_text(
                    match_type, team_name,
                    home_team=home, away_team=away,
                    result=result, match_date=date_str
                )
                self.current_post_text = text
                self.after(0, lambda: self._update_text_box(text))
                self.after(0, lambda: self.status_label.configure(
                    text="✅ Text generiert!", text_color="green"
                ))
            except Exception as e:
                self.after(0, lambda: self.status_label.configure(
                    text=f"Fehler: {e}", text_color="red"
                ))
        
        threading.Thread(target=gen, daemon=True).start()
    
    def _update_text_box(self, text):
        """Aktualisiert das Textfeld."""
        self.text_box.delete("0.0", "end")
        self.text_box.insert("0.0", text)
    
    def _regenerate_text(self):
        """Generiert den Text neu."""
        if self.selected_match:
            self._select_match(self.selected_match, self.selected_team)
    
    def _create_post(self):
        """Erstellt das Post-Bild."""
        if not self.selected_match:
            self._show_message("Bitte zuerst ein Spiel auswählen!", error=True)
            return
        
        text = self.text_box.get("0.0", "end").strip()
        if not text:
            self._show_message("Post-Text ist leer!", error=True)
            return
        
        match = self.selected_match
        team = self.selected_team
        result = match.get("result", "")
        home = match.get("home_team", "")
        away = match.get("away_team", "")
        date_str = str(match.get("date", "")) if match.get("date") else ""
        
        self.btn_create.configure(state="disabled", text="⏳ Erstelle Bild...")
        
        def create():
            try:
                # Sieg/Niederlage
                is_win = None
                if result:
                    try:
                        parts = result.replace(" ", "").split(":")
                        score_h, score_a = int(parts[0]), int(parts[1])
                        from config import CLUB_KEYWORDS
                        is_home = any(kw.lower() in home.lower() for kw in CLUB_KEYWORDS)
                        our = score_h if is_home else score_a
                        their = score_a if is_home else score_h
                        is_win = our > their
                    except:
                        pass
                
                filename = f"post_{team.replace(' ', '_')}_{date_str or datetime.now().strftime('%Y%m%d_%H%M')}.png"
                path = compose_result_image(
                    team_name=team,
                    home_team=home,
                    away_team=away,
                    result=result or "vs.",
                    post_text=text,
                    match_date=date_str,
                    is_win=is_win,
                    output_filename=filename
                )
                
                self.current_image_path = path
                save_post(team, home, away, result, date_str,
                          self.current_match_type, text, path)
                
                self.after(0, lambda: self._show_preview(path))
                self.after(0, self._load_history)
                self.after(0, lambda: self.btn_create.configure(
                    state="normal", text="🖼️ Post-Bild erstellen"
                ))
                self.after(0, lambda: self.status_label.configure(
                    text="✅ Bild erstellt!", text_color="green"
                ))
            except Exception as e:
                self.after(0, lambda: self._show_message(f"Fehler: {e}", error=True))
                self.after(0, lambda: self.btn_create.configure(
                    state="normal", text="🖼️ Post-Bild erstellen"
                ))
        
        threading.Thread(target=create, daemon=True).start()
    
    def _create_collection_post(self):
        """Erstellt einen Sammel-Ankündigungspost."""
        if not self.current_matches:
            self._show_message("Bitte zuerst Spiele laden!", error=True)
            return
        
        # Zukünftige Spiele sammeln
        upcoming = []
        for team, matches in self.current_matches.items():
            for m in matches:
                if m.get("is_upcoming") or (m.get("date") and m["date"] >= date.today()):
                    upcoming.append({
                        "team": team,
                        "date": str(m.get("date", "")),
                        "opponent": m.get("away_team", "") if m.get("is_home") else m.get("home_team", ""),
                    })
        
        if not upcoming:
            self._show_message("Keine bevorstehenden Spiele gefunden.", error=True)
            return
        
        def gen():
            summary = "\n".join([f"- {u['team']}: {u['date']} vs. {u['opponent']}" for u in upcoming])
            text = generate_post_text("upcoming_collection", "Post SV Klötze", result=summary)
            self.current_post_text = text
            self.after(0, lambda: self._update_text_box(text))
            
            path = compose_announcement_image(upcoming, text, 
                                               f"ankuendigung_{datetime.now().strftime('%Y%m%d_%H%M')}.png")
            self.current_image_path = path
            self.after(0, lambda: self._show_preview(path))
        
        threading.Thread(target=gen, daemon=True).start()
    
    def _show_preview(self, image_path):
        """Zeigt das Vorschaubild."""
        try:
            img = Image.open(image_path)
            img.thumbnail((260, 260), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            self.preview_image = photo  # Referenz halten!
            self.preview_label.configure(image=photo, text="")
        except Exception as e:
            self.preview_label.configure(text=f"Vorschau-Fehler:\n{e}")
    
    def _load_history(self):
        """Lädt und zeigt die Post-History."""
        for widget in self.history_scroll.winfo_children():
            widget.destroy()
        
        posts = get_all_posts(20)
        if not posts:
            ctk.CTkLabel(self.history_scroll, text="Noch keine Posts erstellt.",
                         text_color="gray").pack(pady=10)
            return
        
        for post in posts:
            row = ctk.CTkFrame(self.history_scroll, corner_radius=6, fg_color="gray92")
            row.pack(fill="x", pady=2, padx=2)
            
            team_short = post["team_name"][:20] + "…" if len(post["team_name"]) > 20 else post["team_name"]
            date_part = post["created_at"][:10] if post["created_at"] else ""
            posted = "✅" if post["posted_to_instagram"] else "⏳"
            
            ctk.CTkLabel(row, text=f"{posted} {date_part} | {team_short}",
                         font=ctk.CTkFont(size=11)).pack(anchor="w", padx=8, pady=4)
            
            btn_row = ctk.CTkFrame(row, fg_color="transparent")
            btn_row.pack(fill="x", padx=8, pady=(0, 4))
            
            ctk.CTkButton(
                btn_row, text="📂 Öffnen",
                command=lambda p=post["image_path"]: self._open_file(p),
                width=70, height=24, font=ctk.CTkFont(size=10),
                fg_color=PRIMARY, hover_color="#003d7a"
            ).pack(side="left", padx=(0, 4))
            
            ctk.CTkButton(
                btn_row, text="✅ Gepostet",
                command=lambda pid=post["id"]: (mark_as_posted(pid), self._load_history()),
                width=80, height=24, font=ctk.CTkFont(size=10),
                fg_color="gray50", hover_color="gray30"
            ).pack(side="left", padx=(0, 4))
            
            ctk.CTkButton(
                btn_row, text="🗑️",
                command=lambda pid=post["id"]: (delete_post(pid), self._load_history()),
                width=32, height=24, font=ctk.CTkFont(size=10),
                fg_color="#8b0000", hover_color="#5a0000"
            ).pack(side="left")
    
    def _open_file(self, path):
        """Öffnet eine Datei mit dem Standardprogramm."""
        if path and os.path.exists(path):
            if sys.platform == "win32":
                os.startfile(path)
            elif sys.platform == "darwin":
                subprocess.run(["open", path])
            else:
                subprocess.run(["xdg-open", path])
    
    def _open_output_folder(self):
        """Öffnet den Output-Ordner."""
        folder = os.path.join(os.path.dirname(__file__), OUTPUT_DIR)
        os.makedirs(folder, exist_ok=True)
        self._open_file(folder)
    
    def _select_logo(self):
        """Öffnet Dialog zur Logo-Auswahl."""
        from tkinter import filedialog
        path = filedialog.askopenfilename(
            title="Logo auswählen",
            filetypes=[("Bilder", "*.png *.jpg *.jpeg *.webp"), ("Alle", "*.*")]
        )
        if path:
            import shutil
            logo_dir = os.path.join(os.path.dirname(__file__), "assets")
            os.makedirs(logo_dir, exist_ok=True)
            dest = os.path.join(logo_dir, "logo" + os.path.splitext(path)[1])
            shutil.copy(path, dest)
            # Config aktualisieren
            from config import LOGO_PATH
            self.btn_logo.configure(text=f"✅ {os.path.basename(path)}")
    
    def _save_api_keys(self):
        """Speichert API Keys in .env Datei."""
        google = self.google_key_entry.get().strip()
        anthropic = self.anthropic_key_entry.get().strip()
        
        env_path = os.path.join(os.path.dirname(__file__), ".env")
        lines = []
        if google:
            lines.append(f'GOOGLE_API_KEY="{google}"')
        if anthropic:
            lines.append(f'ANTHROPIC_API_KEY="{anthropic}"')
        
        with open(env_path, "w") as f:
            f.write("\n".join(lines))
        
        self._show_message("API Keys gespeichert!")
    
    def _show_message(self, msg, error=False):
        """Zeigt eine Statusmeldung."""
        color = "red" if error else "green"
        self.status_label.configure(text=msg, text_color=color)
    

def main():
    app = PostGeneratorApp()
    app.mainloop()


if __name__ == "__main__":
    main()
