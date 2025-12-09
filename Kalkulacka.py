import sys, threading, math, statistics, io
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLineEdit, QPushButton,
    QGridLayout, QComboBox, QDialog, QLabel, QCheckBox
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
            tts = gTTS(text=text, lang='cs')
            fp = io.BytesIO()
            tts.write_to_fp(fp)
            fp.seek(0)
            pygame.mixer.music.load(fp, 'mp3')
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)

# ================== LINEEDIT ==================
class NumLineEdit(QLineEdit):
    def keyPressEvent(self, event):
        if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.parent().on_button_click('=')
        else:
            super().keyPressEvent(event)
            try:
                self.parent().last_number = float(self.text())
            except:
                pass

# ================== HELP ==================
class HelpDialog(QDialog):
    def __init__(self, voice):
        super().__init__()
        self.voice = voice
        self.setWindowTitle("Nápověda kalkulačky")

        text = (
            "Klávesové zkratky:\n"
            "Enter = výsledek\n"
            "Ctrl+M = uložit do paměti\n"
            "Ctrl+R = vyvolat paměť\n"
            "Ctrl+Shift+M = vymazat paměť\n"
            "Alt+1 až Alt+4 = režimy\n"
            "F1 = tato nápověda\n\n"
            "Statistika:\n"
            "Rozptyl je počítán vzorcem Sx² = 1/n * suma (xi − průměr)²"
        )

        lay = QVBoxLayout()
        lab = QLabel(text)
        lab.setWordWrap(True)
        lay.addWidget(lab)

        ok = QPushButton("OK")
        ok.clicked.connect(self.accept)
        lay.addWidget(ok)

        self.setLayout(lay)
        self.voice.speak("Otevřena nápověda kalkulačky")

# ================== MEMORY DIALOG ==================
class MemoryDialog(QDialog):
    def __init__(self, data, voice):
        super().__init__()
        self.voice = voice
        self.setWindowTitle("DATA SET")

        lay = QVBoxLayout()

        if not data:
            txt = "Paměť je prázdná"
        else:
            txt = "\n".join(f"{v} × {c}" for v, c in data.items())

        lab = QLabel(txt)
        lay.addWidget(lab)

        ok = QPushButton("OK")
        ok.clicked.connect(self.accept)
        lay.addWidget(ok)

        self.setLayout(lay)
        self.voice.speak("Zobrazeny hodnoty v paměti")

# ================== CALCULATOR ==================
class Calculator(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Víceúčelová přístupná kalkulačka")

        self.voice = VoiceManager()
        self.memory = {}
        self.stat_memory = {}
        self.last_number = None
        self.announce_formula = True

        self.create_ui()
        self.create_shortcuts()

    def create_ui(self):
        lay = QVBoxLayout()

        self.display = NumLineEdit(self)
        self.display.setPlaceholderText("Zadej výraz nebo číslo…")
        lay.addWidget(self.display)

        self.mode = QComboBox()
        self.mode.addItems(["Základní", "Vědecký", "Statistika", "Převody"])
        self.mode.currentTextChanged.connect(self.change_mode)
        lay.addWidget(self.mode)

        self.formula_check = QCheckBox("Hlášit vzorce")
        self.formula_check.setChecked(True)
        self.formula_check.stateChanged.connect(
            lambda s: setattr(self, "announce_formula", bool(s))
        )
        lay.addWidget(self.formula_check)

        self.grid = QGridLayout()
        lay.addLayout(self.grid)

        self.setLayout(lay)
        self.create_buttons("Základní")

    # ---------- SHORTCUTS ----------
    def create_shortcuts(self):
        QShortcut(QKeySequence("Enter"), self, activated=lambda: self.on_button_click('='))
        QShortcut(QKeySequence("Escape"), self, activated=self.display.clear)
        QShortcut(QKeySequence("Ctrl+M"), self, activated=self.memory_add)
        QShortcut(QKeySequence("Ctrl+R"), self, activated=self.memory_recall)
        QShortcut(QKeySequence("Ctrl+Shift+M"), self, activated=self.memory_clear)
        QShortcut(QKeySequence("F1"), self, activated=self.show_help)

        for i, m in enumerate(["Základní", "Vědecký", "Statistika", "Převody"], 1):
            QShortcut(QKeySequence(f"Alt+{i}"), self,
                      activated=lambda x=m: self.mode.setCurrentText(x))

    # ---------- UI ----------
    def change_mode(self, mode):
        for i in reversed(range(self.grid.count())):
            self.grid.itemAt(i).widget().deleteLater()
        self.create_buttons(mode)

    def create_buttons(self, mode):
        if mode in ["Základní", "Vědecký"]:
            btns = [('7',0,0),('8',0,1),('9',0,2),('/',0,3),
                    ('4',1,0),('5',1,1),('6',1,2),('*',1,3),
                    ('1',2,0),('2',2,1),('3',2,2),('-',2,3),
                    ('0',3,0),('.',3,1),('=',3,2),('+',3,3),
                    ('C',4,0),('%',4,1),('√',4,2),
                    ('M+',5,0),('MR',5,1),('MC',5,2)]
        elif mode == "Statistika":
            btns = [('Průměr',0,0),('Medián',0,1),('Rozptyl',0,2),
                    ('Směrodatná odchylka',0,3),
                    ('Minimum',1,0),('Maximum',1,1),('Rozsah',1,2),
                    ('M+',2,0),('MR',2,1),('MC',2,2),('DATA SET',2,3)]
        else:
            btns = [('m↔km',0,0),('g↔kg',0,1),('l↔ml',0,2),('°C↔°F',0,3)]

        for t,r,c in btns:
            b = QPushButton(t)
            b.clicked.connect(lambda _, x=t: self.on_button_click(x))
            self.grid.addWidget(b, r, c)

    # ---------- MEMORY ----------
    def memory_add(self):
        if self.last_number is None:
            self.voice.speak("Není žádné číslo k uložení")
            return
        self.memory[self.last_number] = self.memory.get(self.last_number, 0) + 1
        self.stat_memory[self.last_number] = self.stat_memory.get(self.last_number, 0) + 1
        self.voice.speak("Hodnota byla uložena do paměti")

    def memory_recall(self):
        if not self.memory:
            self.voice.speak("Paměť je prázdná")
            return
        v = list(self.memory.keys())[-1]
        self.display.setText(str(v))
        self.last_number = v
        self.voice.speak(f"Paměť: {v}")

    def memory_clear(self):
        self.memory.clear()
        self.stat_memory.clear()
        self.last_number = None
        self.voice.speak("Paměť vymazána")

    # ---------- LOGIC ----------
    def on_button_click(self, key):
        try:
            txt = self.display.text()
            mode = self.mode.currentText()

            if key == 'C':
                self.display.clear()
                return

            if key == '=' and mode in ["Základní", "Vědecký"]:
                res = eval(txt, {"__builtins__": {}}, {"math": math})
                self.display.setText(str(res))
                self.last_number = res
                self.voice.speak(f"Výsledek je {res}")
                return

            if key in ['M+','MR','MC']:
                {'M+':self.memory_add,'MR':self.memory_recall,'MC':self.memory_clear}[key]()
                return

            if mode == "Statistika":
                if not self.stat_memory:
                    self.voice.speak("Nebyly zadány žádné hodnoty")
                    return

                nums = []
                for v,c in self.stat_memory.items():
                    nums.extend([v]*c)
                n = len(nums)

                if key == 'Rozptyl':
                    mean = sum(nums)/n
                    res = sum((x-mean)**2 for x in nums)/n
                    msg = f"Rozptyl je {res}" if not self.announce_formula \
                        else f"Sx na druhou = jedna lomeno {n} krát součet rozdílů od průměru na druhou. Výsledek {res}"
                elif key == 'Průměr':
                    res = statistics.mean(nums)
                    msg = f"Průměr je {res}"
                elif key == 'Medián':
                    res = statistics.median(nums)
                    msg = f"Medián je {res}"
                elif key == 'Směrodatná odchylka':
                    res = statistics.stdev(nums) if n > 1 else 0
                    msg = f"Směrodatná odchylka je {res}"
                elif key == 'Minimum':
                    res = min(nums)
                    msg = f"Minimum je {res}"
                elif key == 'Maximum':
                    res = max(nums)
                    msg = f"Maximum je {res}"
                elif key == 'Rozsah':
                    res = max(nums) - min(nums)
                    msg = f"Rozsah je {res}"
                elif key == 'DATA SET':
                    MemoryDialog(self.stat_memory, self.voice).exec()
                    return
                else:
                    return

                self.display.setText(msg)
                self.voice.speak(msg)
                return

            self.display.setText(txt + key)

        except ZeroDivisionError:
            self.voice.speak("Chyba: dělení nulou")
        except:
            self.voice.speak("Neplatný výraz")

    def show_help(self):
        HelpDialog(self.voice).exec()

# ================== RUN ==================
if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = Calculator()
    w.show()
    sys.exit(app.exec())
