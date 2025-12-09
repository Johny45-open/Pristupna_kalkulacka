import sys, threading, math, statistics, io, csv
from datetime import datetime
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLineEdit, QPushButton,
    QGridLayout, QComboBox, QDialog, QLabel, QCheckBox, QFileDialog
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QShortcut, QKeySequence
from gtts import gTTS
import pygame

pygame.mixer.init()

# ================== VOICE ==================
class VoiceManager:
    def __init__(self):
        self.lock = threading.Lock()

    def speak(self, text):
        threading.Thread(target=self._thread, args=(text,), daemon=True).start()

    def _thread(self, text):
        with self.lock:
            tts = gTTS(text=text, lang="cs")
            fp = io.BytesIO()
            tts.write_to_fp(fp)
            fp.seek(0)
            pygame.mixer.music.load(fp, "mp3")
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)

# ================== DIALOG HISTORIE ==================
class HistoryDialog(QDialog):
    def __init__(self, history, voice):
        super().__init__()
        self.voice = voice
        self.setWindowTitle("Historie výpočtů")

        layout = QVBoxLayout()
        if not history:
            text = "Historie je prázdná"
        else:
            text = "\n".join(history)

        label = QLabel(text)
        label.setWordWrap(True)
        layout.addWidget(label)

        btn = QPushButton("OK")
        btn.clicked.connect(self.accept)
        layout.addWidget(btn)

        self.setLayout(layout)
        self.voice.speak("Otevřena historie výpočtů")

# ================== LINEEDIT ==================
class NumLineEdit(QLineEdit):
    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.parent().on_button_click("=")
        else:
            super().keyPressEvent(event)
            try:
                self.parent().last_number = float(self.text())
            except:
                pass

# ================== CALCULATOR ==================
class Calculator(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Víceúčelová přístupná kalkulačka")

        self.voice = VoiceManager()
        self.memory = {}
        self.stat_memory = {}
        self.history = []       # ✅ historie
        self.last_number = None
        self.announce_formula = True

        self.build_ui()
        self.shortcuts()

    # ---------- UI ----------
    def build_ui(self):
        layout = QVBoxLayout()

        self.display = NumLineEdit(self)
        self.display.setPlaceholderText("Zadej výraz nebo číslo…")
        layout.addWidget(self.display)

        self.mode = QComboBox()
        self.mode.addItems(["Základní", "Vědecký", "Statistika", "Převody"])
        layout.addWidget(self.mode)

        self.formula = QCheckBox("Hlášit vzorce")
        self.formula.setChecked(True)
        self.formula.stateChanged.connect(
            lambda s: setattr(self, "announce_formula", bool(s))
        )
        layout.addWidget(self.formula)

        self.grid = QGridLayout()
        layout.addLayout(self.grid)
        self.setLayout(layout)

        self.create_buttons("Základní")
        self.mode.currentTextChanged.connect(self.change_mode)

    # ---------- SHORTCUTS ----------
    def shortcuts(self):
        QShortcut(QKeySequence("Enter"), self, activated=lambda: self.on_button_click("="))
        QShortcut(QKeySequence("Ctrl+H"), self, activated=self.show_history)
        QShortcut(QKeySequence("Ctrl+T"), self, activated=self.export_txt)
        QShortcut(QKeySequence("Ctrl+Shift+C"), self, activated=self.export_csv)

    # ---------- BUTTONS ----------
    def change_mode(self, m):
        for i in reversed(range(self.grid.count())):
            self.grid.itemAt(i).widget().deleteLater()
        self.create_buttons(m)

    def create_buttons(self, m):
        if m in ["Základní","Vědecký"]:
            b = [('7',0,0),('8',0,1),('9',0,2),('/',0,3),
                 ('4',1,0),('5',1,1),('6',1,2),('*',1,3),
                 ('1',2,0),('2',2,1),('3',2,2),('-',2,3),
                 ('0',3,0),('.',3,1),('=',3,2),('+',3,3),
                 ('C',4,0)]
        elif m == "Statistika":
            b = [('Průměr',0,0),('Medián',0,1),('Rozptyl',0,2),
                 ('Směrodatná odchylka',0,3)]
        else:
            b = [('m↔km',0,0),('°C↔°F',0,1)]

        for t,r,c in b:
            btn = QPushButton(t)
            btn.clicked.connect(lambda _, x=t: self.on_button_click(x))
            self.grid.addWidget(btn,r,c)

    # ---------- CORE ----------
    def log(self, text):
        time = datetime.now().strftime("%H:%M:%S")
        self.history.append(f"[{time}] {text}")

    def on_button_click(self, key):
        try:
            txt = self.display.text()
            if key == "C":
                self.display.clear()
                return

            if key == "=":
                res = eval(txt, {"__builtins__": {}}, {"math": math})
                self.display.setText(str(res))
                self.last_number = res
                msg = f"{txt} = {res}"
                self.log(msg)
                self.voice.speak(f"Výsledek je {res}")
                return

            if key == "Rozptyl":
                nums = list(self.stat_memory.keys())
                n = len(nums)
                if n == 0:
                    self.voice.speak("Nejsou data")
                    return
                mean = sum(nums)/n
                r = sum((x-mean)**2 for x in nums)/n
                msg = f"Rozptyl Sx² = {r}"
                self.log(msg)
                self.display.setText(msg)
                self.voice.speak(msg)
                return

            self.display.setText(txt + key)

        except:
            self.voice.speak("Neplatný výraz")

    # ---------- HISTORY ----------
    def show_history(self):
        HistoryDialog(self.history, self.voice).exec()

    # ---------- EXPORT ----------
    def export_txt(self):
        if not self.history:
            self.voice.speak("Historie je prázdná")
            return

        file, _ = QFileDialog.getSaveFileName(self, "Uložit jako TXT", "", "Text (*.txt)")
        if not file:
            return

        with open(file, "w", encoding="utf-8") as f:
            f.write("\n".join(self.history))

        self.voice.speak("Historie exportována do TXT")

    def export_csv(self):
        if not self.history:
            self.voice.speak("Historie je prázdná")
            return

        file, _ = QFileDialog.getSaveFileName(self, "Uložit jako CSV", "", "CSV (*.csv)")
        if not file:
            return

        with open(file, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f, delimiter=";")
            for h in self.history:
                writer.writerow([h])

        self.voice.speak("Historie exportována do CSV")

# ================== RUN ==================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    c = Calculator()
    c.show()
    sys.exit(app.exec())
