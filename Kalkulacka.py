# main_science.py
import sys
import threading
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLineEdit, QPushButton, QGridLayout, QComboBox
from gtts import gTTS
import pygame
import io
import math

pygame.mixer.init()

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

class Calculator(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Přístupná Kalkulačka - Vědecký režim")
        self.voice = VoiceManager()
        self.create_ui()

    def create_ui(self):
        layout = QVBoxLayout()
        self.display = QLineEdit()
        self.display.setPlaceholderText("Zadej výraz...")
        layout.addWidget(self.display)

        # Volba režimu: Základní / Vědecký
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Základní", "Vědecký"])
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
            ('ln',7,0),('rad',7,1),('deg',7,2)
        ]

        for text, row, col in buttons:
            btn = QPushButton(text)
            btn.clicked.connect(self.on_button_click)
            grid.addWidget(btn, row, col)

        layout.addLayout(grid)
        self.setLayout(layout)

    def on_button_click(self):
        sender = self.sender().text()
        expr = self.display.text()

        if sender == 'C':
            self.display.clear()
        elif sender == '=':
            try:
                expr = expr.replace('%','/100')
                expr = expr.replace('√','math.sqrt')
                # nahrazení funkcí math
                expr = expr.replace('sin','math.sin')
                expr = expr.replace('cos','math.cos')
                expr = expr.replace('tan','math.tan')
                expr = expr.replace('cot','lambda x:1/math.tan(x)')
                expr = expr.replace('asin','math.asin')
                expr = expr.replace('acos','math.acos')
                expr = expr.replace('atan','math.atan')
                expr = expr.replace('log','math.log10')
                expr = expr.replace('ln','math.log')
                expr = expr.replace('rad','math.radians')
                expr = expr.replace('deg','math.degrees')
                
                result = eval(expr, {"__builtins__": {}}, {"math": math})
                self.display.setText(str(result))
                self.voice.speak(f"Výsledek je {result}")
            except Exception as e:
                self.display.setText("Chyba")
                self.voice.speak("Chyba ve výpočtu")
        else:
            self.display.setText(expr + sender)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    calc = Calculator()
    calc.show()
    sys.exit(app.exec())
