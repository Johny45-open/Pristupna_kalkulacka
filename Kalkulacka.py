import sys
import os
import json
import subprocess
import io
import threading
from functools import partial

from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLineEdit,
    QPushButton, QLabel, QScrollArea, QHBoxLayout
)
from PyQt6.QtCore import QTimer

from gtts import gTTS
import pygame

pygame.mixer.init()

ROOT = r"C:\Honza\Projekty"
FAVORITES_FILE = "favorites.json"

# ------------------ VOICE ------------------
class VoiceManager:
    def __init__(self):
        self.lock = threading.Lock()

    def speak(self, text):
        def _speak():
            with self.lock:
                tts = gTTS(text=text, lang="cs")
                fp = io.BytesIO()
                tts.write_to_fp(fp)
                fp.seek(0)
                pygame.mixer.music.load(fp)
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    pygame.time.Clock().tick(10)

        threading.Thread(target=_speak, daemon=True).start()

voice = VoiceManager()

# ------------------ FUNKCE ------------------
def spust_appku(cesta, nazev):
    subprocess.Popen([sys.executable, cesta])
    voice.speak(f"Spouštím {nazev}")

# ------------------ HLAVNÍ APP ------------------
class MultifunkceApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Multifunkční spouštěč app")
        self.resize(400, 600)

        self.favorites = self.nacti_favorites()
        self.all_appky = self.najdi_appky()

        self.posledni_pocet = -1
        self.nalezene_appky = 0

        self.search_timer = QTimer()
        self.search_timer.setSingleShot(True)
        self.search_timer.timeout.connect(self.oznam_pocet)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Vyhledej appku podle názvu:"))

        self.search_field = QLineEdit()
        self.search_field.setPlaceholderText("Zadej název appky…")
        self.search_field.textChanged.connect(self.on_text_change)
        layout.addWidget(self.search_field)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)

        self.container = QWidget()
        self.layout_buttons = QVBoxLayout(self.container)
        self.scroll.setWidget(self.container)
        layout.addWidget(self.scroll)

        self.update_appky()

    # ---------- VYHLEDÁVÁNÍ ----------
    def on_text_change(self):
        self.update_appky()
        self.search_timer.start(600)

    def oznam_pocet(self):
        if self.nalezene_appky != self.posledni_pocet:
            voice.speak(f"Nalezeno {self.nalezene_appky} aplikací")
            self.posledni_pocet = self.nalezene_appky

    # ---------- DATA ----------
    def najdi_appky(self):
        result = []
        for slozka in sorted(os.listdir(ROOT)):
            path = os.path.join(ROOT, slozka)
            if os.path.isdir(path):
                for f in os.listdir(path):
                    if f.endswith(".py"):
                        result.append((slozka, os.path.join(path, f)))
                        break
        return result

    def nacti_favorites(self):
        if os.path.exists(FAVORITES_FILE):
            with open(FAVORITES_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        return []

    def uloz_favorites(self):
        with open(FAVORITES_FILE, "w", encoding="utf-8") as f:
            json.dump(self.favorites, f, ensure_ascii=False, indent=2)

    # ---------- UI ----------
    def update_appky(self):
        while self.layout_buttons.count():
            item = self.layout_buttons.takeAt(0)
            if item.layout():
                while item.layout().count():
                    w = item.layout().takeAt(0).widget()
                    if w:
                        w.deleteLater()

        text = self.search_field.text().lower()

        sorted_appky = sorted(
            self.all_appky,
            key=lambda x: (0 if x[0] in self.favorites else 1, x[0].lower())
        )

        self.nalezene_appky = 0

        for nazev, cesta in sorted_appky:
            if text in nazev.lower():
                hl = QHBoxLayout()

                btn = QPushButton(nazev)
                btn.clicked.connect(partial(spust_appku, cesta, nazev))
                hl.addWidget(btn)

                fav = QPushButton("★" if nazev in self.favorites else "☆")
                fav.setFixedWidth(30)
                fav.clicked.connect(partial(self.toggle_favorite, nazev, fav))
                hl.addWidget(fav)

                self.layout_buttons.addLayout(hl)
                self.nalezene_appky += 1

    def toggle_favorite(self, nazev, btn):
        if nazev in self.favorites:
            self.favorites.remove(nazev)
            btn.setText("☆")
            voice.speak(f"Aplikace {nazev} odebrána z často používaných")
        else:
            self.favorites.append(nazev)
            btn.setText("★")
            voice.speak(f"Aplikace {nazev} přidána do často používaných")

        self.uloz_favorites()
        self.update_appky()
        self.search_timer.start(400)

# ------------------ START ------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    okno = MultifunkceApp()
    okno.show()
    sys.exit(app.exec())
