import sys, threading, math, statistics, io, json, datetime
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton, QGridLayout, QComboBox, QCheckBox, QListWidget, QFileDialog
from PyQt6.QtCore import Qt
from gtts import gTTS
import pygame
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

pygame.mixer.init()

# ------------------ HELPER ------------------
def format_czech_number(number):
    if isinstance(number, float):
        return str(number).replace('.', ',')
    return str(number)

# ------------------ VOICE ------------------
class VoiceManager:
    def __init__(self):
        self.lock = threading.Lock()

    def speak(self, text):
        threading.Thread(target=self._speak_thread, args=(text,)).start()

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

# ------------------ NUMERIC BLOCK LINEEDIT ------------------
class NumLineEdit(QLineEdit):
    def __init__(self, calculator):
        super().__init__()
        self.calculator = calculator

    def keyPressEvent(self, event):
        key = event.key()
        parent = self.calculator
        if key in [Qt.Key.Key_0, Qt.Key.Key_1, Qt.Key.Key_2, Qt.Key.Key_3, Qt.Key.Key_4,
                   Qt.Key.Key_5, Qt.Key.Key_6, Qt.Key.Key_7, Qt.Key.Key_8, Qt.Key.Key_9,
                   Qt.Key.Key_Period, Qt.Key.Key_Minus, Qt.Key.Key_Comma]:
            super().keyPressEvent(event)
            if parent:
                parent.update_last_number()
        elif key in [Qt.Key.Key_Enter, Qt.Key.Key_Return]:
            if parent:
                parent.on_button_click('=')
        elif key == Qt.Key.Key_C and event.modifiers() == Qt.KeyboardModifier.Control:
            parent.display.clear()
            parent.voice.speak("Displej vymazán")
            parent.update_last_number()
        elif key == Qt.Key.Key_M and event.modifiers() == Qt.KeyboardModifier.Control:
            parent.memory_add()
        elif key == Qt.Key.Key_R and event.modifiers() == Qt.KeyboardModifier.Control:
            parent.memory_recall()
        elif key == Qt.Key.Key_R and event.modifiers() == (Qt.KeyboardModifier.Control | Qt.KeyboardModifier.Shift):
            parent.memory_clear()
        elif key == Qt.Key.Key_C and event.modifiers() == (Qt.KeyboardModifier.Control | Qt.KeyboardModifier.Shift):
            if parent.last_number is not None:
                clipboard = QApplication.clipboard()
                clipboard.setText(str(parent.last_number))
                parent.voice.speak("Výsledek zkopírován do schránky")
        else:
            super().keyPressEvent(event)

# ------------------ MEMORY PANEL ------------------
class MemoryPanel(QListWidget):
    def __init__(self, voice):
        super().__init__()
        self.voice = voice
        self.setToolTip("Paměť kalkulačky")
        self.setAccessibleName("Panel paměti")
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def update_memory(self, memory_dict):
        self.clear()
        if not memory_dict:
            self.addItem("Paměť je prázdná")
        else:
            for val, count in memory_dict.items():
                text = f"{format_czech_number(val)} × {count}"
                self.addItem(text)

    def keyPressEvent(self, event):
        key = event.key()
        if key in [Qt.Key.Key_Enter, Qt.Key.Key_Return]:
            item = self.currentItem()
            if item and self.parent():
                text = item.text().split(' × ')[0]
                self.parent().display.setText(text)
                self.parent().update_last_number()
                self.voice.speak(f"Vybraná hodnota {text} vložena")
        else:
            super().keyPressEvent(event)

# ------------------ DIALOG PRO MINI GRAF ------------------
class GraphDialog(QWidget):
    def __init__(self, history):
        super().__init__()
        self.setWindowTitle("Mini graf historie")
        layout = QVBoxLayout()
        fig = Figure(figsize=(5,3))
        self.canvas = FigureCanvas(fig)
        ax = fig.add_subplot(111)
        if history:
            times = [dt for dt, val in history]
            values = [val for dt, val in history]
            ax.plot(times, values, marker='o', linestyle='-')
            ax.set_title("Historie výsledků")
            ax.set_xlabel("Čas")
            ax.set_ylabel("Výsledek")
            fig.autofmt_xdate()
        layout.addWidget(self.canvas)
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
        self.show_formula = True
        self.create_ui()

    def update_last_number(self):
        text = self.display.text()
        try:
            self.last_number = float(text.replace(',', '.'))
        except:
            self.last_number = None

    def create_ui(self):
        main_layout = QHBoxLayout()
        display_layout = QVBoxLayout()

        self.display = NumLineEdit(self)
        self.display.setPlaceholderText("Zadej číslo nebo výraz...")
        display_layout.addWidget(self.display)

        self.formula_checkbox = QCheckBox("Hlasové vysvětlení vzorců")
        self.formula_checkbox.setChecked(True)
        self.formula_checkbox.stateChanged.connect(self.toggle_formula)
        display_layout.addWidget(self.formula_checkbox)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Základní","Vědecký","Statistika","Převody"])
        self.mode_combo.currentTextChanged.connect(self.mode_changed)
        display_layout.addWidget(self.mode_combo)

        self.grid = QGridLayout()
        display_layout.addLayout(self.grid)
        self.create_buttons("Základní")

        self.memory_panel = MemoryPanel(self.voice)

        main_layout.addLayout(display_layout, 3)
        main_layout.addWidget(self.memory_panel, 1)
        self.setLayout(main_layout)

    def toggle_formula(self):
        self.show_formula = self.formula_checkbox.isChecked()
        self.voice.speak(f"Hlasové vysvětlení vzorců {'zapnuto' if self.show_formula else 'vypnuto'}")

    def mode_changed(self, mode):
        for i in reversed(range(self.grid.count())):
            self.grid.itemAt(i).widget().setParent(None)
        self.create_buttons(mode)

    def create_buttons(self, mode):
        self.buttons = []
        if mode in ["Základní","Vědecký"]:
            buttons = [
                ('7',0,0),('8',0,1),('9',0,2),('/',0,3),
                ('4',1,0),('5',1,1),('6',1,2),('*',1,3),
                ('1',2,0),('2',2,1),('3',2,2),('-',2,3),
                ('0',3,0),('.',3,1),('=',3,2),('+',3,3),
                ('C',4,0),('%',4,1),('√',4,2),
                ('M+',5,0),('MR',5,1),('MC',5,2),('Export',5,3),('Import',5,4),('Graf',5,5)
            ]
            if mode == "Vědecký":
                buttons += [
                    ('sin',6,0),('cos',6,1),('tan',6,2),('cot',6,3),
                    ('asin',7,0),('acos',7,1),('atan',7,2),('log',7,3),
                    ('ln',8,0),('rad',8,1),('deg',8,2),('exp',8,3)
                ]
        elif mode == "Statistika":
            buttons = [
                ('Průměr',0,0),('Medián',0,1),('Rozptyl',0,2),('Směrodatná odchylka',0,3),
                ('Minimum',1,0),('Maximum',1,1),('Rozsah',1,2),('Vx',1,3),
                ('M+',2,0),('MR',2,1),('MC',2,2),('Graf',2,4),
                ('DATA SET',3,0)
            ]
        elif mode == "Převody":
            buttons = [
                ('m↔km',0,0),('g↔kg',0,1),('l↔ml',0,2),('°C↔°F',0,3)
            ]

        for text, row, col in buttons:
            btn = QPushButton(text)
            btn.setToolTip(f"Tlačítko {text}")
            btn.clicked.connect(lambda _, t=text: self.on_button_click(t))
            self.grid.addWidget(btn, row, col)
            self.buttons.append(btn)

    # ------------------ PAMĚŤ ------------------
    def memory_add_stat(self):
        if self.last_number is None:
            self.voice.speak("Chyba: není žádné číslo k přidání")
            return

        val = self.last_number
        self.stat_memory[val] = self.stat_memory.get(val, 0) + 1
        self.memory[val] = self.memory.get(val, 0) + 1
        self.memory_panel.update_memory(self.memory)

        total_count = sum(self.memory.values())
        self.voice.speak(f"Hodnota {format_czech_number(val)} byla přidána do paměti. Celkem je nyní {total_count} hodnot.")

    def memory_add(self):
        if self.mode_combo.currentText() == "Statistika":
            self.memory_add_stat()
            return
        # standardní režim
        text = self.display.text().replace(',', '.')
        try:
            value = float(text)
        except:
            self.voice.speak("Chyba: není žádné číslo k přidání")
            return
        self.memory[value] = self.memory.get(value, 0) + 1
        self.memory_panel.update_memory(self.memory)
        total_count = sum(self.memory.values())
        self.voice.speak(f"Hodnota {format_czech_number(value)} byla přidána do paměti. Celkem je nyní {total_count} hodnot.")

    def memory_recall(self):
        if not self.memory:
            self.voice.speak("Paměť je prázdná")
            return
        last_val = list(self.memory.keys())[-1]
        self.display.setText(format_czech_number(last_val))
        self.update_last_number()
        self.voice.speak(f"Vybraná hodnota {format_czech_number(last_val)} vložena")

    def memory_clear(self):
        self.memory.clear()
        self.stat_memory.clear()
        self.memory_panel.update_memory(self.memory)
        self.voice.speak("Paměť byla vymazána")

    # ------------------ EXPORT / IMPORT ------------------
    def export_memory(self):
        filename, _ = QFileDialog.getSaveFileName(self, "Uložit paměť", "", "JSON soubory (*.json)")
        if filename:
            data = {
                "memory": self.memory,
                "stat_memory": self.stat_memory,
                "history": [(dt.isoformat(), val) for dt, val in self.history],
                "mode": self.mode_combo.currentText()
            }
            with open(filename, "w") as f:
                json.dump(data, f)

    def import_memory(self):
        filename, _ = QFileDialog.getOpenFileName(self, "Načíst paměť", "", "JSON soubory (*.json)")
        if filename:
            with open(filename, "r") as f:
                data = json.load(f)
                self.memory = {float(k):v for k,v in data.get("memory", {}).items()}
                self.stat_memory = {float(k):v for k,v in data.get("stat_memory", {}).items()}
                self.history = [(datetime.datetime.fromisoformat(dt), val) for dt,val in data.get("history",[])]
                mode = data.get("mode","Základní")
                self.mode_combo.setCurrentText(mode)
            self.memory_panel.update_memory(self.memory)

    # ------------------ GRAF ------------------
    def show_graph(self):
        dlg = GraphDialog(self.history)
        dlg.show()

    # ------------------ LOGIKA ------------------
    def on_button_click(self, sender):
        expr = self.display.text()
        mode = self.mode_combo.currentText()
        try:
            if mode == "Statistika":
                if sender != "DATA SET" and len(self.stat_memory) == 0:
                    self.voice.speak("Paměť je prázdná")
                    return

                data = []
                for val, count in self.stat_memory.items():
                    data.extend([val]*count)

                if not data:
                    self.voice.speak("Paměť je prázdná")
                    return

                if sender == "Průměr": result = statistics.mean(data)
                elif sender == "Medián": result = statistics.median(data)
                elif sender == "Rozptyl": result = statistics.variance(data) if len(data) > 1 else 0
                elif sender == "Směrodatná odchylka": result = statistics.stdev(data) if len(data) > 1 else 0
                elif sender == "Minimum": result = min(data)
                elif sender == "Maximum": result = max(data)
                elif sender == "Rozsah": result = max(data) - min(data)
                elif sender == "Vx": result = statistics.variance(data) if len(data) > 1 else 0
                elif sender == "DATA SET":
                    text = ', '.join([f"{format_czech_number(k)} × {v}" for k,v in self.stat_memory.items()])
                    self.voice.speak(f"Čísla v paměti: {text}" if text else "Paměť je prázdná")
                    return
                elif sender == "Graf":
                    self.show_graph()
                    return
                elif sender == "M+":
                    self.memory_add_stat()
                    return
                else: return

                self.display.setText(format_czech_number(result))
                self.update_last_number()
                self.history.append((datetime.datetime.now(), result))
                self.voice.speak(f"{sender} = {format_czech_number(result)}")
                return

            if sender in ['C','='] and mode in ["Základní","Vědecký"]:
                if sender == 'C':
                    self.display.clear()
                    self.update_last_number()
                    return
                elif sender == '=':
                    result = self.eval_expression(expr, mode)
                    self.display.setText(format_czech_number(result))
                    self.update_last_number()
                    self.history.append((datetime.datetime.now(), result))
                    return

            if sender in ['M+','MR','MC']:
                if sender == 'M+': self.memory_add()
                elif sender == 'MR': self.memory_recall()
                elif sender == 'MC': self.memory_clear()
                return

            if sender == "Graf": self.show_graph(); return

            if mode in ["Základní","Vědecký"]:
                self.display.setText(expr + sender)
                self.update_last_number()
                return

        except Exception as e:
            self.voice.speak(f"Chyba: {e}")

    def eval_expression(self, expr, mode):
        try:
            allowed_names = {"sin": math.sin, "cos": math.cos, "tan": math.tan, "cot": lambda x: 1/math.tan(x),
                             "asin": math.asin, "acos": math.acos, "atan": math.atan,
                             "log": math.log10, "ln": math.log, "exp": math.exp,
                             "sqrt": math.sqrt, "pow": pow, "pi": math.pi, "e": math.e}
            return eval(expr, {"__builtins__":None}, allowed_names)
        except Exception as e:
            return 0

# ------------------ RUN ------------------
app = QApplication(sys.argv)
calc = Calculator()
calc.show()
sys.exit(app.exec())
