import sys

import pygame

from PyQt6.QtWidgets import QApplication

pygame.mixer.init()

from calculator import Calculator


def main():
    app = QApplication(sys.argv)
    calc = Calculator()
    calc.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
