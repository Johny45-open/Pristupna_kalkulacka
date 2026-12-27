import sys
import datetime
import json
import math
import statistics

from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QCheckBox,
    QFileDialog, QGridLayout, QPushButton, QSpinBox, QLabel,
)
from PyQt6.QtCore import Qt

from formatting import format_czech_number
from voice import VoiceManager
from widgets import NumLineEdit, MemoryPanel, GraphDialog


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
        except Exception:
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

        self.multiplicity_label = QLabel("Počet vložení do paměti:")
        self.multiplicity_spin = QSpinBox()
        self.multiplicity_spin.setMinimum(1)
        self.multiplicity_spin.setValue(1)
        self.multiplicity_spin.setToolTip("Kolikrát se aktuální hodnota vloží do statistické paměti najednou")
        display_layout.addWidget(self.multiplicity_label)
        display_layout.addWidget(self.multiplicity_spin)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Základní", "Vědecký", "Statistika", "Převody"])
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
        if mode in ["Základní", "Vědecký"]:
            buttons = [
                ('7', 0, 0), ('8', 0, 1), ('9', 0, 2), ('/', 0, 3),
                ('4', 1, 0), ('5', 1, 1), ('6', 1, 2), ('*', 1, 3),
                ('1', 2, 0), ('2', 2, 1), ('3', 2, 2), ('-', 2, 3),
                ('0', 3, 0), ('.', 3, 1), ('=', 3, 2), ('+', 3, 3),
                ('C', 4, 0), ('%', 4, 1), ('√', 4, 2),
                ('M+', 5, 0), ('MR', 5, 1), ('MC', 5, 2), ('Export', 5, 3), ('Import', 5, 4), ('Graf', 5, 5)
            ]
            if mode == "Vědecký":
                buttons += [
                    ('sin', 6, 0), ('cos', 6, 1), ('tan', 6, 2), ('cot', 6, 3),
                    ('asin', 7, 0), ('acos', 7, 1), ('atan', 7, 2), ('log', 7, 3),
                    ('ln', 8, 0), ('rad', 8, 1), ('deg', 8, 2), ('exp', 8, 3)
                ]
        elif mode == "Statistika":
            buttons = [
                ('Průměr', 0, 0), ('Medián', 0, 1), ('Rozptyl', 0, 2), ('Směrodatná odchylka', 0, 3),
                ('Minimum', 1, 0), ('Maximum', 1, 1), ('Rozsah', 1, 2), ('Vx', 1, 3),
                ('M+', 2, 0), ('MR', 2, 1), ('MC', 2, 2), ('Graf', 2, 4),
                ('DATA SET', 3, 0)
            ]
        elif mode == "Převody":
            buttons = [
                ('m↔km', 0, 0), ('g↔kg', 0, 1), ('l↔ml', 0, 2), ('°C↔°F', 0, 3)
            ]

        for text, row, col in buttons:
            btn = QPushButton(text)
            btn.setToolTip(f"Tlačítko {text}")
            btn.clicked.connect(lambda _, t=text: self.on_button_click(t))
            self.grid.addWidget(btn, row, col)
            self.buttons.append(btn)

    def memory_add(self):
        self.update_last_number()
        if self.last_number is None:
            self.voice.speak("Chyba: není žádné číslo k přidání")
            return

        val = self.last_number
        count = self.multiplicity_spin.value()
        self.memory[val] = self.memory.get(val, 0) + count
        self.stat_memory[val] = self.stat_memory.get(val, 0) + count
        self.memory_panel.update_memory(self.memory)

        formatted_value = format_czech_number(val)
        total_count = sum(self.memory.values())
        self.voice.speak(f"Hodnota {formatted_value} byla přidána do paměti {count}krát. Celkem je nyní {total_count} hodnot.")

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
                self.memory = {float(k): v for k, v in data.get("memory", {}).items()}
                self.stat_memory = {float(k): v for k, v in data.get("stat_memory", {}).items()}
                self.history = [(datetime.datetime.fromisoformat(dt), val) for dt, val in data.get("history", [])]
                mode = data.get("mode", "Základní")
                self.mode_combo.setCurrentText(mode)
            self.memory_panel.update_memory(self.memory)

    def show_graph(self):
        dlg = GraphDialog(self.history)
        dlg.show()

    def on_button_click(self, sender):
        expr = self.display.text()
        mode = self.mode_combo.currentText()
        try:
            if sender in ['M+', 'MR', 'MC']:
                if sender == 'M+':
                    self.memory_add()
                elif sender == 'MR':
                    self.memory_recall()
                elif sender == 'MC':
                    self.memory_clear()
                return

            if mode == "Statistika":
                if sender == "M+":
                    self.memory_add()
                    return
                if sender != "DATA SET" and len(self.stat_memory) == 0:
                    self.voice.speak("Paměť je prázdná")
                    return
                data = []
                for val, count in self.stat_memory.items():
                    data.extend([val] * count)
                if not data:
                    self.voice.speak("Paměť je prázdná")
                    return
                if sender == "Průměr":
                    result = statistics.mean(data)
                elif sender == "Medián":
                    result = statistics.median(data)
                elif sender == "Rozptyl":
                    result = statistics.variance(data) if len(data) > 1 else 0
                elif sender == "Směrodatná odchylka":
                    result = statistics.stdev(data) if len(data) > 1 else 0
                elif sender == "Minimum":
                    result = min(data)
                elif sender == "Maximum":
                    result = max(data)
                elif sender == "Rozsah":
                    result = max(data) - min(data)
                elif sender == "Vx":
                    result = statistics.variance(data) if len(data) > 1 else 0
                elif sender == "DATA SET":
                    text = ', '.join([f"{format_czech_number(k)} × {v}" for k, v in self.stat_memory.items()])
                    self.voice.speak(f"Čísla v paměti: {text}" if text else "Paměť je prázdná")
                    return
                elif sender == "Graf":
                    self.show_graph()
                    return
                else:
                    return
                self.display.setText(format_czech_number(result))
                self.update_last_number()
                self.history.append((datetime.datetime.now(), result))
                self.voice.speak(f"{sender} = {format_czech_number(result)}")
                return

            if sender in ['C', '='] and mode in ["Základní", "Vědecký"]:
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

            if sender == "Graf":
                self.show_graph()
                return

            if mode in ["Základní", "Vědecký"]:
                self.display.setText(expr + sender)
                self.update_last_number()
                return

        except Exception as e:
            self.voice.speak(f"Chyba: {e}")

    def eval_expression(self, expr, mode):
        try:
            allowed_names = {
                "sin": math.sin, "cos": math.cos, "tan": math.tan,
                "cot": lambda x: 1 / math.tan(x),
                "asin": math.asin, "acos": math.acos, "atan": math.atan,
                "log": math.log10, "ln": math.log, "exp": math.exp,
                "sqrt": math.sqrt, "pow": pow, "pi": math.pi, "e": math.e,
            }
            expr = expr.replace(',', '.')
            return eval(expr, {"__builtins__": None}, allowed_names)
        except Exception:
            return 0
