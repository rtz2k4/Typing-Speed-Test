import os
import random
import time
import tkinter as tk
from pathlib import Path

TEXTS_DIR = Path(__file__).resolve().parent
TEXT_FILES = ("test.txt", "long_texts.txt")


def load_texts(filename):
    lines = (TEXTS_DIR / filename).read_text(encoding="utf-8").splitlines()
    texts = [line.strip() for line in lines if line.strip()]
    if not texts:
        raise ValueError(f"{filename} nu conține niciun text pentru testare.")
    return texts


class TypeSpeedGUI:
    def __init__(self):
        self.texts = [text for name in TEXT_FILES for text in load_texts(name)]

        self.root = tk.Tk()
        self.root.title("Typing Speed Application")
        self.root.geometry("800x600")
        frame = tk.Frame(self.root)
        frame.pack(expand=True)
        self.sample_label = tk.Label(
            frame, font=("Helvetica", 18), wraplength=700, justify="left"
        )
        self.input_entry = tk.Entry(frame, width=40, font=("Helvetica", 24))
        self.speed_label = tk.Label(frame, font=("Helvetica", 18), justify="left")
        button = tk.Button(frame, text="Rundă nouă (Ctrl+R)", command=self.reset)
        for widget in (self.sample_label, self.input_entry, self.speed_label, button):
            widget.pack(padx=5, pady=10)

        self.input_entry.bind("<KeyRelease>", self.on_key_release)
        self.root.bind("<Control-r>", self.reset)
        self.root.bind("<Control-R>", self.reset)
        self.reset()
        self.tick()

    def reset(self, _event=None):
        self.target = random.choice(self.texts)
        self.start_time = None
        self.finished = False
        self.keystrokes = self.errors = 0
        self.previous_typed = ""
        self.sample_label.config(text=self.target)
        self.input_entry.config(state="normal", fg="black")
        self.input_entry.delete(0, tk.END)
        self.input_entry.focus_set()
        self.update_stats()
        return "break"

    def tick(self):
        if self.start_time is not None and not self.finished:
            self.update_stats()
        self.root.after(100, self.tick)

    def on_key_release(self, _event=None):
        if self.finished:
            return
        typed = self.input_entry.get()
        self.count_new_chars(typed)
        if typed and self.start_time is None:
            self.start_time = time.monotonic()
        self.finished = typed == self.target
        if self.finished:
            self.input_entry.config(state="disabled", fg="green")
        else:
            correct_so_far = self.target.startswith(typed)
            self.input_entry.config(fg="black" if correct_so_far else "red")
        self.update_stats()

    def count_new_chars(self, typed):
        """Numără caracterele nou tastate; contoarele nu scad la Backspace."""
        previous, self.previous_typed = self.previous_typed, typed
        # Ce e comun la început și la sfârșit nu e nou, mijlocul a fost tastat acum
        # (merge și când cursorul e mutat sau o selecție e înlocuită).
        start = len(os.path.commonprefix([previous, typed]))
        end = len(os.path.commonprefix([previous[start:][::-1], typed[start:][::-1]]))
        new_chars = typed[start : len(typed) - end]
        self.keystrokes += len(new_chars)
        # După sfârșitul textului, felia e goală, deci caracterul e greșeală.
        self.errors += sum(
            self.target[i : i + 1] != char for i, char in enumerate(new_chars, start)
        )

    def update_stats(self):
        elapsed = time.monotonic() - self.start_time if self.start_time else 0
        cps = len(self.input_entry.get()) / elapsed if elapsed else 0.0
        accuracy = 100 * (1 - self.errors / self.keystrokes) if self.keystrokes else 0.0
        wpm = cps * 60 / 5  # un cuvânt standard = 5 caractere
        self.speed_label.config(
            text=f"Viteză: {cps:.2f} CPS | {cps * 60:.2f} CPM | {wpm:.2f} WPM\n"
            f"Precizie: {accuracy:.2f}%\nCaractere greșite: {self.errors}"
        )


if __name__ == "__main__":
    TypeSpeedGUI().root.mainloop()
