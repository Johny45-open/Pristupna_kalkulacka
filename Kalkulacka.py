import sys, threading, math, statistics, io, json, datetime
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLineEdit, QPushButton,
    QGridLayout, QComboBox, QDialog, QLabel, QFileDialog, QCheckBox
)
from PyQt6.QtCore import Qt
from gtts import gTTS
import pygame
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

pygame.mixer.init()

# ------------------ VOICE ------------------
class VoiceManager:
    def __init__(self):
        self.lock = threading.Lock()

    def speak(self, text):
        threading.Thread(target=self._speak_thread, args=(text,), daemon=True).start()

    def _speak_thread(self, text):
        with self.lock:
            tts = gTTS(text=text, lang='cs')
            fp = io.BytesIO()
            tts.write_to_fp(fp)
            fp.seek(0)
            pygame.mixer.music.load(fp, 'mp3')
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)

# ------------------ NUMERIC LINEEDIT ------------------
class NumLineEdit(QLineEdit):
    def keyPressEvent(self, event):
        key = event.key()
        parent = self.parent()

        if key in [
            Qt.Key.Key_0, Qt.Key.Key_1, Qt.Key.Key_2, Qt.Key.Key_3, Qt.Key.Key_4,
            Qt.Key.Key_5, Qt.Key.Key_6, Qt.Key.Key_7, Qt.Key.Key_8, Qt.Key.Key_9
        ]:
            super().keyPressEvent(event)

        elif key in [Qt.Key.Key_Comma, Qt.Key.Key_Period, Qt.Key.KeypadDecimal]:
            self.insert(parent.decimal_char)

        elif key in [
            Qt.Key.Key_Plus, Qt.Key.Key_Minus,
            Qt.Key.Key_Asterisk, Qt.Key.Key_Slash
        ]:
            super().keyPressEvent(event)

        elif key in [Qt.Key.Key_Enter, Qt.Key.Key_Return]:
            parent.on_button_click('=')
            return

        else:
            super().keyPressEvent(event)

        try:
            parent.last_number = float(parent.to_python(self.text()))
        except:
            pass

# ------------------ GRAF ------------------
class GraphDialog(QDialog):
    def __init__(self, history):
        super().__init__()
        self.setWindowTitle("Mini graf historie")
        layout = QVBoxLayout()
        fig = Figure(figsize=(5,3))
        canvas = FigureCanvas(fig)
        ax = fig.add_subplot(111)

        if history:
            times = [dt for dt, val in history]
            values = [val for dt, val in history]
            ax.plot(times, values, marker='o')

        layout.addWidget(canvas)
        self.setLayout(layout)

# ------------------ CALCULATOR ------------------
class Calculator(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Víceúčelová Přístupná Kalkulačka")

        self.voice = VoiceManager()
        self.memory = {}
        self.stat_memory = {}
        self.history = []
        self.last_number = None

        self.decimal_mode = "CZ"
        self.decimal_char = ","

        self.show_formula = True
        self.create_ui()

    # ---------- PŘEVODY ZÁPISU ----------
    def to_python(self, text: str) -> str:
        return text.replace(",", ".")

    def from_python(self, value) -> str:
        txt = str(value)
        return txt.replace(".", ",") if self.decimal_char == "," else txt

    # ---------- UI ----------
    def create_ui(self):
        layout = QVBoxLayout()

        self.display = NumLineEdit(self)
        layout.addWidget(self.display)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Základní","Vědecký","Statistika","Převody"])
        self.mode_combo.currentTextChanged.connect(self.mode_changed)
        layout.addWidget(self.mode_combo)

        self.locale_combo = QComboBox()
        self.locale_combo.addItems(["Český zápis (,)", "Anglický zápis (.)"])
        self.locale_combo.currentIndexChanged.connect(self.change_locale)
        layout.addWidget(self.locale_combo)

        self.formula_checkbox = QCheckBox("Hlasové vysvětlení vzorců")
        self.formula_checkbox.setChecked(True)
        self.formula_checkbox.stateChanged.connect(
            lambda: setattr(self, "show_formula", self.formula_checkbox.isChecked())
        )
        layout.addWidget(self.formula_checkbox)

        self.grid = QGridLayout()
        layout.addLayout(self.grid)
        self.setLayout(layout)

        self.create_buttons("Základní")

    def change_locale(self, idx):
        if idx == 0:
            self.decimal_mode = "CZ"
            self.decimal_char = ","
        else:
            self.decimal_mode = "EN"
            self.decimal_char = "."

        txt = self.display.text()
        txt = txt.replace(".", ",") if self.decimal_char == "," else txt.replace(",", ".")
        self.display.setText(txt)
        self.voice.speak(f"Přepnut {self.decimal_mode} zápis")

    # ---------- TLAČÍTKA ----------
    def mode_changed(self, mode):
        while self.grid.count():
            self.grid.takeAt(0).widget().deleteLater()
        self.create_buttons(mode)

    def create_buttons(self, mode):
        buttons = []

        if mode in ["Základní","Vědecký"]:
            buttons = [
                ('7',0,0),('8',0,1),('9',0,2),('/',0,3),
                ('4',1,0),('5',1,1),('6',1,2),('*',1,3),
                ('1',2,0),('2',2,1),('3',2,2),('-',2,3),
                ('0',3,0),(self.decimal_char,3,1),('=',3,2),('+',3,3),
            ]

        elif mode == "Statistika":
            buttons = [
                ('Průměr',0,0),('Medián',0,1),('Rozptyl',0,2),
                ('Směrodatná odchylka',0,3),('Vx',1,0)
            ]

        elif mode == "Převody":
            buttons = [
                ('m↔km',0,0),('g↔kg',0,1),('°C↔°F',0,2)
            ]

        for t,r,c in buttons:
            b = QPushButton(t)
            b.clicked.connect(lambda _, x=t: self.on_button_click(x))
            self.grid.addWidget(b, r, c)

    # ---------- LOGIKA ----------
    def on_button_click(self, sender):
        try:
            expr = self.to_python(self.display.text())

            if sender == '=':
                result = eval(expr, {"__builtins__":None}, math.__dict__)
                self.display.setText(self.from_python(result))
                self.voice.speak(f"Výsledek {result}")
                self.history.append((datetime.datetime.now(), result))
                self.last_number = result
                return

            if sender == 'Průměr':
                nums = []
                for v,c in self.stat_memory.items():
                    nums += [v]*c
                res = statistics.mean(nums)
                self.display.setText(self.from_python(res))
                self.voice.speak(f"Průměr je {res}")
                return

            self.display.insert(sender)

        except Exception as e:
            self.display.setText("Chyba")
            self.voice.speak(f"Chyba: {e}")

# ------------------ RUN ------------------
app = QApplication(sys.argv)
calc = Calculator()
calc.show()
sys.exit(app.exec())
