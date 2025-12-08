import sys, threading, math, statistics, io
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLineEdit, QPushButton, QGridLayout, QComboBox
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

# ------------------ NUMERIC BLOCK LINEEDIT ------------------
class NumLineEdit(QLineEdit):
    def keyPressEvent(self, event):
        key = event.key()
        parent = self.parent()
        # čísla z numerického bloku
        if key in [Qt.Key.Key_0, Qt.Key.Key_Numpad0]:
            self.insert('0')
        elif key in [Qt.Key.Key_1, Qt.Key.Key_Numpad1]:
            self.insert('1')
        elif key in [Qt.Key.Key_2, Qt.Key.Key_Numpad2]:
            self.insert('2')
        elif key in [Qt.Key.Key_3, Qt.Key.Key_Numpad3]:
            self.insert('3')
        elif key in [Qt.Key.Key_4, Qt.Key.Key_Numpad4]:
            self.insert('4')
        elif key in [Qt.Key.Key_5, Qt.Key.Key_Numpad5]:
            self.insert('5')
        elif key in [Qt.Key.Key_6, Qt.Key.Key_Numpad6]:
            self.insert('6')
        elif key in [Qt.Key.Key_7, Qt.Key.Key_Numpad7]:
            self.insert('7')
        elif key in [Qt.Key.Key_8, Qt.Key.Key_Numpad8]:
            self.insert('8')
        elif key in [Qt.Key.Key_9, Qt.Key.Key_Numpad9]:
            self.insert('9')
        elif key in [Qt.Key.Key_Plus, Qt.Key.Key_NumpadPlus]:
            self.insert('+')
        elif key in [Qt.Key.Key_Minus, Qt.Key.Key_NumpadMinus]:
            self.insert('-')
        elif key in [Qt.Key.Key_Asterisk, Qt.Key.Key_NumpadMultiply]:
            self.insert('*')
        elif key in [Qt.Key.Key_Slash, Qt.Key.Key_NumpadDivide]:
            self.insert('/')
        elif key in [Qt.Key.Key_Enter, Qt.Key.Key_Return, Qt.Key.Key_NumpadEnter]:
            if parent:
                parent.on_button_click('=')
        elif key in [Qt.Key.Key_Period, Qt.Key.Key_NumpadDecimal]:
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
        self.create_ui()

    def create_ui(self):
        layout = QVBoxLayout()
        self.display = NumLineEdit()
        self.display.setPlaceholderText("Zadej výraz nebo seznam čísel pro statistiku (oddělené čárkou)...")
        layout.addWidget(self.display)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Základní","Vědecký","Statistika","Převody"])
        layout.addWidget(self.mode_combo)

        grid = QGridLayout()
        buttons = [
            ('7',0,0),('8',0,1),('9',0,2),('/',0,3),
            ('4',1,0),('5',1,1),('6',1,2),('*',1,3),
            ('1',2,0),('2',2,1),('3',2,2),('-',2,3),
            ('0',3,0),('.',3,1),('=',3,2),('+',3,3),
            ('C',4,0),('%',4,1),('√',4,2),
            # vědecké
            ('sin',5,0),('cos',5,1),('tan',5,2),('cot',5,3),
            ('asin',6,0),('acos',6,1),('atan',6,2),('log',6,3),
            ('ln',7,0),('rad',7,1),('deg',7,2),
            # statistika
            ('avg',8,0),('med',8,1),('var',8,2),('std',8,3),
            # převody
            ('m↔km',9,0),('g↔kg',9,1),('l↔ml',9,2),('°C↔°F',9,3)
        ]

        for text, row, col in buttons:
            btn = QPushButton(text)
            btn.clicked.connect(lambda _, t=text: self.on_button_click(t))
            grid.addWidget(btn, row, col)

        layout.addLayout(grid)
        self.setLayout(layout)

    # ------------------ LOGIKA ------------------
    def on_button_click(self, sender):
        expr = self.display.text()
        mode = self.mode_combo.currentText()
        try:
            if sender == 'C':
                self.display.clear()
                return

            if mode in ["Základní","Vědecký"]:
                if sender == '=':
                    result = self.eval_expression(expr, mode)
                    self.display.setText(str(result))
                    self.voice.speak(f"Výsledek je {result}")
                else:
                    self.display.setText(expr + sender)

            elif mode == "Statistika":
                numbers = [float(x.strip()) for x in expr.split(',')]
                if sender == 'avg':
                    result = statistics.mean(numbers)
                elif sender == 'med':
                    result = statistics.median(numbers)
                elif sender == 'var':
                    result = statistics.variance(numbers)
                elif sender == 'std':
                    result = statistics.stdev(numbers)
                else:
                    return
                self.display.setText(str(result))
                self.voice.speak(f"Výsledek je {result}")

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

        except Exception as e:
            self.display.setText("Chyba")
            self.voice.speak("Chyba ve výpočtu")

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
