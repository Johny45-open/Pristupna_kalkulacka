import sys, threading, math, statistics, io, json, datetime
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLineEdit, QPushButton, QGridLayout, QComboBox, QDialog, QLabel, QFileDialog, QCheckBox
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
    def keyPressEvent(self, event):
        key = event.key()
        parent = self.parent()
        if key in [Qt.Key.Key_0, Qt.Key.Key_1, Qt.Key.Key_2, Qt.Key.Key_3, Qt.Key.Key_4,
                   Qt.Key.Key_5, Qt.Key.Key_6, Qt.Key.Key_7, Qt.Key.Key_8, Qt.Key.Key_9,
                   Qt.Key.Key_Period, Qt.Key.Key_Minus]:
            super().keyPressEvent(event)
            text = self.text()
            try:
                parent.last_number = float(text)
            except:
                pass
        elif key in [Qt.Key.Key_Enter, Qt.Key.Key_Return]:
            if parent:
                parent.on_button_click('=')
        elif key == Qt.Key.Key_C and event.modifiers() == Qt.KeyboardModifier.Control:
            parent.display.clear()
            parent.voice.speak("Displej vymazán")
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

# ------------------ DIALOG PRO ZOBRAZENÍ PAMĚTI ------------------
class MemoryDialog(QDialog):
    def __init__(self, values_dict, voice):
        super().__init__()
        self.voice = voice
        self.setWindowTitle("DATA SET – hodnoty v paměti")
        layout = QVBoxLayout()

        if not values_dict:
            label = QLabel("Paměť je prázdná")
            self.voice.speak("Paměť je prázdná")
        else:
            lines = [f"{v} × {count}" for v, count in values_dict.items()]
            label = QLabel('\n'.join(lines))
            total = sum(values_dict.values())
            self.voice.speak(f"V paměti je {total} hodnot: " + ', '.join([f"{v} krát {c}" for v,c in values_dict.items()]))
        layout.addWidget(label)

        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(self.accept)
        layout.addWidget(ok_btn)
        self.setLayout(layout)

# ------------------ DIALOG PRO MINI GRAF ------------------
class GraphDialog(QDialog):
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
        self.stat_memory = {}       # pro statistiku: hodnota: počet
        self.memory = {}            # globální paměť
        self.history = []           # historie výpočtů [(datetime, value)]
        self.last_number = None     # poslední validní číslo
        self.show_formula = True    # zda hlásit vzorce
        self.create_ui()

    def create_ui(self):
        layout = QVBoxLayout()
        self.display = NumLineEdit()
        self.display.setPlaceholderText("Zadej číslo nebo výraz...")
        layout.addWidget(self.display)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Základní","Vědecký","Statistika","Převody"])
        self.mode_combo.currentTextChanged.connect(self.mode_changed)
        layout.addWidget(self.mode_combo)

        # Checkbox pro hlasové vysvětlení vzorců
        self.formula_checkbox = QCheckBox("Hlasové vysvětlení vzorců")
        self.formula_checkbox.setChecked(True)
        self.formula_checkbox.stateChanged.connect(self.toggle_formula)
        layout.addWidget(self.formula_checkbox)

        self.grid = QGridLayout()
        layout.addLayout(self.grid)
        self.setLayout(layout)

        self.create_buttons("Základní")  # startovní režim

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
                ('M+',2,0),('MR',2,1),('MC',2,2),('DATA SET',2,3),('Graf',2,4)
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

    # ------------------ FUNKCE PRO EXTRÉMNÍ HODNOTY ------------------
    def check_extreme(self, value):
        abs_value = abs(value)
        if abs_value >= 100000 or (abs_value <= 0.0001 and value != 0):
            exp_format = f"{value:.3e}"
            self.voice.speak(f"Pozor! Hodnota {exp_format} je extrémní")
            return exp_format
        return None

    # ------------------ PAMĚŤ ------------------
    def memory_add(self):
        if self.last_number is None:
            self.voice.speak("Chyba: není žádné číslo k přidání")
            return
        value = self.last_number
        if value in self.memory:
            self.memory[value] += 1
        else:
            self.memory[value] = 1
        if value in self.stat_memory:
            self.stat_memory[value] += 1
        else:
            self.stat_memory[value] = 1
        total_count = sum(self.memory.values())
        self.voice.speak(f"Hodnota {value} byla přidána do paměti. Celkem je nyní {total_count} hodnot.")
        self.display.setText(f"Paměť = {total_count} hodnot")

    def memory_recall(self):
        if not self.memory:
            self.voice.speak("Paměť je prázdná")
            self.display.setText("Paměť je prázdná")
            return
        last_val = list(self.memory.keys())[-1]
        self.display.setText(str(last_val))
        self.last_number = last_val
        self.voice.speak(f"Paměť: {last_val}")

    def memory_clear(self):
        self.memory.clear()
        self.stat_memory.clear()
        self.voice.speak("Paměť byla vymazána")
        self.display.setText("Paměť = 0 hodnot")
        self.last_number = None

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
            self.voice.speak("Paměť a historie byla uložena")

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
            self.voice.speak("Paměť a historie byla načtena")

    # ------------------ GRAF ------------------
    def show_graph(self):
        dlg = GraphDialog(self.history)
        dlg.exec()

    # ------------------ LOGIKA ------------------
    def on_button_click(self, sender):
        expr = self.display.text()
        mode = self.mode_combo.currentText()
        try:
            if sender in ['C','='] and mode in ["Základní","Vědecký"]:
                if sender == 'C':
                    self.display.clear()
                    return
                elif sender == '=':
                    result = self.eval_expression(expr, mode)
                    exp_value = self.check_extreme(result)
                    self.display.setText(exp_value if exp_value else str(result))
                    self.last_number = result
                    self.voice.speak(f"Výsledek je {exp_value if exp_value else result}")
                    self.history.append((datetime.datetime.now(), result))
                    return

            if sender in ['M+','MR','MC']:
                if sender == 'M+':
                    self.memory_add()
                elif sender == 'MR':
                    self.memory_recall()
                elif sender == 'MC':
                    self.memory_clear()
                return

            if sender == "Export":
                self.export_memory()
                return
            elif sender == "Import":
                self.import_memory()
                return
            elif sender == "Graf":
                self.show_graph()
                return

            if mode in ["Základní","Vědecký"]:
                if sender == 'exp':  # exponenciální zápis
                    self.display.setText(expr + "*10**")
                else:
                    self.display.setText(expr + sender)
                return

            elif mode == "Statistika":
                if sender == 'DATA SET':
                    dlg = MemoryDialog(self.stat_memory, self.voice)
                    dlg.exec()
                    return

                if not self.stat_memory:
                    self.voice.speak("Nebyla vložena žádná čísla")
                    return

                numbers = []
                for val, count in self.stat_memory.items():
                    numbers.extend([val]*count)
                n = len(numbers)

                description = ""
                result = None
                if sender == 'Průměr':
                    result = statistics.mean(numbers)
                    if self.show_formula:
                        description = f"Průměr ze {n} hodnot = (Σxᵢ)/n = {result}"
                    else:
                        description = f"{result}"
                elif sender == 'Medián':
                    result = statistics.median(numbers)
                    if self.show_formula:
                        description = f"Medián ze {n} hodnot = prostřední hodnota = {result}"
                    else:
                        description = f"{result}"
                elif sender == 'Rozptyl':
                    mean_val = statistics.mean(numbers)
                    result = sum((x - mean_val)**2 for x in numbers)/n  # <- 1/n
                    if self.show_formula:
                        description = f"Rozptyl ze {n} hodnot = 1/n * Σ(xᵢ - průměr)² = {result}"
                    else:
                        description = f"{result}"
                elif sender == 'Směrodatná odchylka':
                    mean_val = statistics.mean(numbers)
                    var = sum((x - mean_val)**2 for x in numbers)/n
                    result = math.sqrt(var)
                    if self.show_formula:
                        description = f"Směrodatná odchylka = √rozptyl = √{var} = {result}"
                    else:
                        description = f"{result}"
                elif sender == 'Minimum':
                    result = min(numbers)
                    if self.show_formula:
                        description = f"Minimum ze {n} hodnot = {result}"
                    else:
                        description = f"{result}"
                elif sender == 'Maximum':
                    result = max(numbers)
                    if self.show_formula:
                        description = f"Maximum ze {n} hodnot = {result}"
                    else:
                        description = f"{result}"
                elif sender == 'Rozsah':
                    result = max(numbers) - min(numbers)
                    if self.show_formula:
                        description = f"Rozsah ze {n} hodnot = maximum - minimum = {result}"
                    else:
                        description = f"{result}"
                elif sender == 'Vx':  # variabilní koeficient
                    mean_val = statistics.mean(numbers)
                    std_dev = math.sqrt(sum((x - mean_val)**2 for x in numbers)/n)
                    result = (std_dev / mean_val) * 100
                    if self.show_formula:
                        description = f"Variabilní koeficient Vx = (směrodatná odchylka / průměr) * 100 = {result:.2f}%"
                    else:
                        description = f"{result:.2f}%"
                else:
                    return

                exp_value = self.check_extreme(result)
                speak_text = f"{description}"
                if exp_value:
                    speak_text += f". Exponenciálně: {exp_value}"
                self.display.setText(exp_value if exp_value else description)
                self.voice.speak(speak_text)
                self.history.append((datetime.datetime.now(), result))

            elif mode == "Převody":
                val = float(expr)
                if sender == 'm↔km':
                    result = val/1000 if val >= 1000 else val*1000
                elif sender == 'g↔kg':
                    result = val/1000 if val >= 1000 else val*1000
                elif sender == 'l↔ml':
                    result = val/1000 if val >= 1000 else val*1000
                elif sender == '°C↔°F':
                    result = (val-32)*5/9 if val > 100 else val*9/5 +32
                else:
                    return
                exp_value = self.check_extreme(result)
                self.display.setText(exp_value if exp_value else str(result))
                self.voice.speak(f"Převedeno: {result}")
                self.history.append((datetime.datetime.now(), result))

        except ZeroDivisionError:
            msg = "Chyba: Dělení nulou není povoleno."
            self.display.setText(msg)
            self.voice.speak(msg)
        except ValueError as ve:
            msg = f"Chyba: Neplatná hodnota. {ve}"
            self.display.setText(msg)
            self.voice.speak(msg)
        except Exception as e:
            msg = f"Chyba: {e}"
            self.display.setText(msg)
            self.voice.speak(msg)

    # ------------------ VĚDECKÉ FUNKCE ------------------
    def eval_expression(self, expr, mode):
        try:
            # základní a vědecké výpočty
            allowed_names = {"sin": math.sin, "cos": math.cos, "tan": math.tan, "cot": lambda x: 1/math.tan(x),
                             "asin": math.asin, "acos": math.acos, "atan": math.atan,
                             "log": math.log10, "ln": math.log, "exp": math.exp,
                             "sqrt": math.sqrt, "pow": pow, "pi": math.pi, "e": math.e}
            return eval(expr, {"__builtins__":None}, allowed_names)
        except Exception as e:
            self.voice.speak(f"Chyba výpočtu: {e}")
            return 0

# ------------------ RUN ------------------
app = QApplication(sys.argv)
calc = Calculator()
calc.show()
sys.exit(app.exec())
