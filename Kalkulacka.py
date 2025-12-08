import sys, threading, math, statistics, io
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLineEdit, QPushButton, QGridLayout, QComboBox, QDialog, QLabel
from PyQt6.QtCore import Qt
from gtts import gTTS
import pygame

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

# ------------------ STATISTICKÝ DIALOG ------------------
class StatDialog(QDialog):
    def __init__(self, voice):
        super().__init__()
        self.voice = voice
        self.numbers = []
        self.setWindowTitle("Vlož čísla pro statistiku")
        layout = QVBoxLayout()
        
        self.label = QLabel("Zadej čísla oddělená čárkou:")
        layout.addWidget(self.label)
        
        self.input_line = QLineEdit()
        layout.addWidget(self.input_line)
        
        self.ok_btn = QPushButton("OK")
        self.ok_btn.clicked.connect(self.on_ok)
        layout.addWidget(self.ok_btn)
        
        self.setLayout(layout)
    
    def on_ok(self):
        try:
            text = self.input_line.text()
            self.numbers = [float(x.strip()) for x in text.split(',') if x.strip()]
            count = len(self.numbers)
            self.voice.speak(f"Bylo vloženo {count} hodnot")
            self.accept()
        except ValueError:
            self.voice.speak("Chyba: Zkontrolujte, zda jsou všechna čísla platná")

# ------------------ NUMERIC BLOCK LINEEDIT ------------------
class NumLineEdit(QLineEdit):
    def keyPressEvent(self, event):
        key = event.key()
        parent = self.parent()
        if key in [Qt.Key.Key_0, Qt.Key.Key_1, Qt.Key.Key_2, Qt.Key.Key_3, Qt.Key.Key_4,
                   Qt.Key.Key_5, Qt.Key.Key_6, Qt.Key.Key_7, Qt.Key.Key_8, Qt.Key.Key_9]:
            self.insert(event.text())
        elif key in [Qt.Key.Key_Plus, Qt.Key.Key_Minus, Qt.Key.Key_Asterisk, Qt.Key.Key_Slash]:
            self.insert(event.text())
        elif key in [Qt.Key.Key_Enter, Qt.Key.Key_Return]:
            if parent:
                parent.on_button_click('=')
        elif key == Qt.Key.Key_Period:
            self.insert('.')
        elif key == Qt.Key.Key_Backspace:
            self.backspace()
        else:
            super().keyPressEvent(event)

# ------------------ CALCULATOR ------------------
class Calculator(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Víceúčelová Přístupná Kalkulačka")
        self.voice = VoiceManager()
        self.stat_numbers = []      # čísla z dialogu
        self.stat_memory = []       # paměť M+
        self.create_ui()

    def create_ui(self):
        layout = QVBoxLayout()
        self.display = NumLineEdit()
        self.display.setPlaceholderText("Zadej výraz...")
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
        if mode == "Statistika":
            self.open_stat_dialog()

    def create_buttons(self, mode):
        self.buttons = []
        if mode in ["Základní","Vědecký"]:
            buttons = [
                ('7',0,0),('8',0,1),('9',0,2),('/',0,3),
                ('4',1,0),('5',1,1),('6',1,2),('*',1,3),
                ('1',2,0),('2',2,1),('3',2,2),('-',2,3),
                ('0',3,0),('.',3,1),('=',3,2),('+',3,3),
                ('C',4,0),('%',4,1),('√',4,2)
            ]
            if mode == "Vědecký":
                buttons += [
                    ('sin',5,0),('cos',5,1),('tan',5,2),('cot',5,3),
                    ('asin',6,0),('acos',6,1),('atan',6,2),('log',6,3),
                    ('ln',7,0),('rad',7,1),('deg',7,2)
                ]
        elif mode == "Statistika":
            buttons = [
                ('Průměr',0,0),('Medián',0,1),('Rozptyl',0,2),('Směrodatná odchylka',0,3),
                ('Minimum',1,0),('Maximum',1,1),('Rozsah',1,2),
                ('M+',2,0),('MR',2,1),('MC',2,2)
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

    # ------------------ STATISTICKÝ DIALOG ------------------
    def open_stat_dialog(self):
        dialog = StatDialog(self.voice)
        if dialog.exec():
            self.stat_numbers = dialog.numbers
            self.voice.speak(f"Statistický režim připraven. Bylo vloženo {len(self.stat_numbers)} hodnot.")
        else:
            self.mode_combo.setCurrentText("Základní")

    # ------------------ PAMĚŤ ------------------
    def memory_add(self, value):
        self.stat_memory.append(value)
        count = len(self.stat_memory)
        self.voice.speak(f"Hodnota {value} byla přidána. Celkem je nyní {count} hodnot.")
        self.display.setText(f"DATA SET = {count} hodnot")

    def memory_recall(self):
        if not self.stat_memory:
            self.voice.speak("Paměť je prázdná")
            self.display.setText("DATA SET = 0 hodnot")
        else:
            count = len(self.stat_memory)
            values = ', '.join(str(v) for v in self.stat_memory)
            self.voice.speak(f"V paměti je {count} hodnot: {values}")
            self.display.setText(f"DATA SET = {count} hodnot")

    def memory_clear(self):
        self.stat_memory.clear()
        self.voice.speak("Paměť byla vymazána")
        self.display.setText("DATA SET = 0 hodnot")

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
                    self.voice.speak(f"Výsledek je {result}")
                    return
            if mode in ["Základní","Vědecký"]:
                self.display.setText(expr + sender)
                return

            elif mode == "Statistika":
                if sender == 'M+':
                    try:
                        value = float(expr)
                        self.memory_add(value)
                    except ValueError:
                        self.voice.speak("Chyba: nelze přidat neplatnou hodnotu")
                    return
                elif sender == 'MR':
                    self.memory_recall()
                    return
                elif sender == 'MC':
                    self.memory_clear()
                    return

                if not self.stat_numbers:
                    self.voice.speak("Nebyla vložena žádná čísla")
                    return
                n = len(self.stat_numbers)
                numbers = self.stat_numbers
                if sender == 'Průměr':
                    result = statistics.mean(numbers)
                    description = f"Průměr ze {n} hodnot je {result}"
                elif sender == 'Medián':
                    result = statistics.median(numbers)
                    description = f"Medián ze {n} hodnot je {result}"
                elif sender == 'Rozptyl':
                    result = statistics.variance(numbers) if n > 1 else 0
                    description = f"Rozptyl ze {n} hodnot je {result}"
                elif sender == 'Směrodatná odchylka':
                    result = statistics.stdev(numbers) if n > 1 else 0
                    description = f"Směrodatná odchylka ze {n} hodnot je {result}"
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

# ------------------ SPUŠTĚNÍ ------------------
if __name__ == "__main__":
    app = QApplication(sys.argv)
    calc = Calculator()
    calc.show()
    sys.exit(app.exec())
