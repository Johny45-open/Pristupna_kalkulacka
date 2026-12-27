from PyQt6.QtWidgets import QLineEdit, QListWidget, QWidget, QVBoxLayout, QApplication
from PyQt6.QtCore import Qt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from formatting import format_czech_number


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
            parent.update_last_number()
            parent.display.setFocus()
            parent.voice.speak("Displej vymazán")
        elif key == Qt.Key.Key_M and event.modifiers() == Qt.KeyboardModifier.Control:
            parent.update_last_number()
            parent.memory_add()
        elif key == Qt.Key.Key_R and event.modifiers() == Qt.KeyboardModifier.Control:
            if not parent.memory:
                parent.voice.speak("Paměť je prázdná")
            else:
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


class GraphDialog(QWidget):
    def __init__(self, history):
        super().__init__()
        self.setWindowTitle("Mini graf historie")
        layout = QVBoxLayout()
        fig = Figure(figsize=(5, 3))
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
