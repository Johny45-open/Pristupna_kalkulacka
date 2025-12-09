import sys, threading, math, statistics, io, csv, datetime
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLineEdit, QPushButton,
    QGridLayout, QComboBox, QDialog, QLabel, QFileDialog
)
from PyQt6.QtCore import Qt
from gtts import gTTS
import pygame
import matplotlib.pyplot as plt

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

# ------------------ DIALOG PRO HISTORII ------------------
class HistoryDialog(QDialog):
    def __init__(self, history, voice):
        super().__init__()
        self.setWindowTitle("Historie výpočtů")
        self.voice = voice
        layout = QVBoxLayout()

        if not history:
            label = QLabel("Historie je prázdná")
            self.voice.speak("Historie je prázdná")
            layout.addWidget(label)
        else:
            lines = [f"{h[0]} | {h[1]} | {h[2]} = {h[3]}" for h in history]
            label = QLabel('\n'.join(lines))
            self.voice.speak(f"V historii je {len(history)} výpočtů")
            layout.addWidget(label)

            export_btn = QPushButton("Export do TXT/CSV")
            export_btn.clicked.connect(lambda: self.export(history))
            layout.addWidget(export_btn)

            graph_btn = QPushButton("Zobraz graf")
            graph_btn.clicked.connect(lambda: self.show_graph(history))
            layout.addWidget(graph_btn)

        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(self.accept)
        layout.addWidget(ok_btn)

        self.setLayout(layout)

    def export(self, history):
        file_path, _ = QFileDialog.getSaveFileName(self, "Uložit historii", "", "CSV Files (*.csv);;Text Files (*.txt)")
        if file_path:
            try:
                if file_path.endswith('.csv'):
                    with open(file_path, 'w', newline='', encoding='utf-8') as f:
                        writer = csv.writer(f)
                        writer.writerow(["Datum", "Režim", "Výraz", "Výsledek"])
                        for h in history:
                            writer.writerow(h)
                else:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        for h in history:
                            f.write(f"{h[0]} | {h[1]} | {h[2]} = {h[3]}\n")
                self.voice.speak("Historie byla úspěšně exportována")
            except Exception as e:
                self.voice.speak(f"Chyba při exportu: {e}")

    def show_graph(self, history):
        times = [datetime.datetime.strptime(h[0], "%Y-%m-%d %H:%M:%S") for h in history]
        results = []
        for h in history:
            try:
                results.append(float(h[3]))
            except:
                results.append(None)
        plt.figure(figsize=(8,4))
        plt.plot(times, results, marker='o')
        plt.title("Graf historie výpočtů")
        plt.xlabel("Čas")
        plt.ylabel("Výsledek")
        plt.grid(True)
        plt.show()

# ------------------ CALCULATOR ------------------
class Calculator(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Víceúčelová Přístupná Kalkulačka")
        self.voice = VoiceManager()
        self.stat_memory = {}       # pro statistiku: hodnota: počet
        self.memory = {}            # globální paměť
        self.last_number = None     # poslední validní číslo
        self.history = []           # historie výpočtů
        self.show_formulas = True   # zda zobrazovat vzorce ve statistice
        self.create_ui()
        self.create_shortcuts()

    def create_ui(self):
        layout = QVBoxLayout()
        self.display = NumLineEdit()
        self.display.setPlaceholderText("Zadej číslo nebo výraz...")
        layout.addWidget(self.display)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Základní","Vědecký","Statistika","Převody"])
        self.mode_combo.currentTextChanged.connect(self.mode_changed)
        layout.addWidget(self.mode_combo)

        self.grid = QGridLayout()
        layout.addLayout(self.grid)
        self.setLayout(layout)

        self.create_buttons("Základní")  # startovní režim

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
                ('M+',5,0),('MR',5,1),('MC',5,2),
                ('Historie',5,3)
            ]
            if mode == "Vědecký":
                buttons += [
                    ('sin',6,0),('cos',6,1),('tan',6,2),('cot',6,3),
                    ('asin',7,0),('acos',7,1),('atan',7,2),('log',7,3),
                    ('ln',8,0),('rad',8,1),('deg',8,2)
                ]
        elif mode == "Statistika":
            buttons = [
                ('Průměr',0,0),('Medián',0,1),('Rozptyl',0,2),('Směrodatná odchylka',0,3),
                ('Minimum',1,0),('Maximum',1,1),('Rozsah',1,2),
                ('M+',2,0),('MR',2,1),('MC',2,2),('DATA SET',2,3),
                ('Vzorce ON/OFF',3,0)
            ]
        elif mode == "Převody":
            buttons = [
                ('m↔km',0,0),('g↔kg',0,1),('l↔ml',0,2),('°C↔°F',0,3)
            ]

        for text, row, col in buttons:
            btn = QPushButton(text)
            btn.clicked.connect(lambda _, t=text: self.on_button_click(t))
            self.grid.addWidget(btn, row, col)
            self.buttons.append(btn)

    # ------------------ PAMĚŤ ------------------
    def memory_add(self):
        if self.last_number is None:
            self.voice.speak("Chyba: není žádné číslo k přidání")
            return
        value = self.last_number
        self.memory[value] = self.memory.get(value,0) + 1
        self.stat_memory[value] = self.stat_memory.get(value,0) + 1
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

    # ------------------ KLÁVESOVÉ ZKRATKY ------------------
    def create_shortcuts(self):
        self.display.setFocus()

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
                    self.display.setText(str(result))
                    self.last_number = result
                    self.voice.speak(f"Výsledek je {result}")
                    self.add_history(expr, result)
                    return
            if sender in ['M+','MR','MC']:
                if sender == 'M+':
                    self.memory_add()
                elif sender == 'MR':
                    self.memory_recall()
                elif sender == 'MC':
                    self.memory_clear()
                return

            if sender == 'Historie':
                dlg = HistoryDialog(self.history, self.voice)
                dlg.exec()
                return

            if mode in ["Základní","Vědecký"]:
                self.display.setText(expr + sender)
                return

            elif mode == "Statistika":
                if sender == 'DATA SET':
                    dlg = MemoryDialog(self.stat_memory, self.voice)
                    dlg.exec()
                    return
                if sender == 'Vzorce ON/OFF':
                    self.show_formulas = not self.show_formulas
                    state = "zobrazování vzorců zapnuto" if self.show_formulas else "vypnuto"
                    self.voice.speak(state)
                    return

                if not self.stat_memory:
                    self.voice.speak("Nebyla vložena žádná čísla")
                    return

                numbers = []
                for val, count in self.stat_memory.items():
                    numbers.extend([val]*count)
                n = len(numbers)

                if sender == 'Průměr':
                    result = statistics.mean(numbers)
                    description = f"Průměr ze {n} hodnot je {result}"
                elif sender == 'Medián':
                    result = statistics.median(numbers)
                    description = f"Medián ze {n} hodnot je {result}"
                elif sender == 'Rozptyl':
                    mean_val = statistics.mean(numbers)
                    variance = sum((x - mean_val)**2 for x in numbers)/n
                    result = variance
                    description = f"Rozptyl Sx² = {variance}" if self.show_formulas else f"Rozptyl ze {n} hodnot je {variance}"
                elif sender == 'Směrodatná odchylka':
                    mean_val = statistics.mean(numbers)
                    variance = sum((x - mean_val)**2 for x in numbers)/n
                    result = math.sqrt(variance)
                    description = f"Směrodatná odchylka Sx = {result}" if self.show_formulas else f"Směrodatná odchylka ze {n} hodnot je {result}"
                elif sender == 'Minimum':
                    result = min(numbers)
                    description = f"Minimum ze {n} hodnot je {result}"
                elif sender == 'Maximum':
                    result = max(numbers)
                    description = f"Maximum ze {n} hodnot je {result}"
                elif sender == 'Rozsah':
                    result = max(numbers) - min(numbers)
                    description = f"Rozsah ze {n} hodnot je {result}"
                else:
                    return

                self.display.setText(description)
                self.voice.speak(description)
                self.add_history(sender, result)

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
                self.display.setText(str(result))
                self.voice.speak(f"Převedeno: {result}")
                self.add_history(expr+" "+sender, result)

        except ZeroDivisionError:
            msg = "Chyba: Dělení nulou není povoleno."
            self.display.setText(msg)
            self.voice.speak(msg)
        except ValueError as ve:
            msg = f"Chyba: Neplatná hodnota. {ve}"
            self.display.setText(msg)
            self.voice.speak(msg)
        except SyntaxError:
            msg = "Chyba: Nesprávný zápis výrazu."
            self.display.setText(msg)
            self.voice.speak(msg)
        except Exception as e:
            msg = f"Neznámá chyba: {e}"
            self.display.setText(msg)
            self.voice.speak(msg)

    def eval_expression(self, expr, mode):
        expr = expr.replace('%','/100').replace('√','math.sqrt')
        if mode == "Vědecký":
            expr = expr.replace('sin','math.sin').replace('cos','math.cos').replace('tan','math.tan')
            expr = expr.replace('cot','lambda x:1/math.tan(x)')
            expr = expr.replace('asin','math.asin').replace('acos','math.acos').replace('atan','math.atan')
            expr = expr.replace('log','math.log10').replace('ln','math.log')
            expr = expr.replace('rad','math.radians').replace('deg','math.degrees')
        return eval(expr, {"__builtins__": {}}, {"math": math})

    def add_history(self, expr, result):
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        mode = self.mode_combo.currentText()
        self.history.append((now, mode, expr, result))

# ------------------ SPUŠTĚNÍ ------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    calc = Calculator()
    calc.show()
    sys.exit(app.exec())
