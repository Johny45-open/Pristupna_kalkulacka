# main.py
import sys
import threading
from PyQt6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLineEdit, QPushButton, QGridLayout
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
        self.setWindowTitle("Přístupná Kalkulačka")
        self.voice = VoiceManager()
        self.create_ui()

    def create_ui(self):
        layout = QVBoxLayout()
        self.display = QLineEdit()
        self.display.setPlaceholderText("Zadej výraz...")
        layout.addWidget(self.display)

        grid = QGridLayout()
        buttons = [
            ('7', 0, 0), ('8', 0, 1), ('9', 0, 2), ('/', 0, 3),
            ('4', 1, 0), ('5', 1, 1), ('6', 1, 2), ('*', 1, 3),
            ('1', 2, 0), ('2', 2, 1), ('3', 2, 2), ('-', 2, 3),
            ('0', 3, 0), ('.', 3, 1), ('+', 3, 2), ('=', 3, 3),
            ('C', 4, 0), ('%', 4, 1), ('√', 4, 2)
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
                # podpora procenta
                expr = expr.replace('%', '/100')
                # podpora druhé odmocniny
                expr = expr.replace('√', 'math.sqrt')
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
