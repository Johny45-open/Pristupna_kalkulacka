import threading
import logging

from accessible_output2.outputs.auto import Auto


class VoiceManager:
    def __init__(self):
        self.lock = threading.Lock()
        self.output = Auto()

    def speak(self, text):
        threading.Thread(target=self._speak_thread, args=(text,)).start()

    def _speak_thread(self, text):
        with self.lock:
            try:
                self.output.speak(text)
            except Exception as e:
                logging.error(f"Chyba při hlasovém výstupu: {e}")
