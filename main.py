import math
import os
import random
import textwrap
import time
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path

TEXTS_DIR = Path(__file__).resolve().parent
TEXT_FILES = ("test.txt", "long_texts.txt")
TIME_LIMIT = 60  # secunde, în modul cu timer
SAMPLE_WIDTH = 52  # caractere pe rând în textul de copiat


def load_texts(filename):
    lines = (TEXTS_DIR / filename).read_text(encoding="utf-8").splitlines()
    texts = [line.strip() for line in lines if line.strip()]
    if not texts:
        raise ValueError(f"{filename} nu conține niciun text pentru testare.")
    return texts


class TypeSpeedGUI:
    def __init__(self):
        self.texts = [text for name in TEXT_FILES for text in load_texts(name)]
        self.long_texts = load_texts("long_texts.txt")

        self.root = tk.Tk()
        self.root.title("Typing Speed Application")
        self.root.geometry("800x600")
        frame = tk.Frame(self.root)
        frame.pack(expand=True)
        self.timed = tk.BooleanVar(value=False)
        modes = tk.Frame(frame)
        for label, value in (("Text", False), (f"{TIME_LIMIT} secunde", True)):
            tk.Radiobutton(
                modes, text=label, value=value, variable=self.timed,
                command=self.reset, font=("Helvetica", 12), takefocus=0,
            ).pack(side="left", padx=5)
        modes.pack()
        self.time_label = tk.Label(frame, font=("Helvetica", 22, "bold"))
        self.time_label.pack()
        # Font cu lățime fixă, ca rândurile să se rupă exact ca în textwrap.
        mono = "Consolas" if "Consolas" in tkfont.families() else "Courier"
        self.sample_text = tk.Text(
            frame, font=(mono, 18), width=SAMPLE_WIDTH, wrap="word", fg="#808080",
            bg=self.root.cget("bg"), relief="flat", highlightthickness=0,
            cursor="arrow", takefocus=0,
        )
        # Fără legăturile clasei Text: nu se poate edita, selecta sau primi focus.
        self.sample_text.bindtags((str(self.sample_text), str(self.root), "all"))
        self.sample_text.tag_config("correct", foreground="#2e7d32")
        self.sample_text.tag_config("wrong", foreground="#c62828", background="#fde0e0")
        self.sample_text.tag_config("current", underline=True, background="#dde8ff")
        self.typed_var = tk.StringVar()
        self.input_entry = tk.Entry(
            frame, width=40, font=("Helvetica", 24), textvariable=self.typed_var
        )
        self.speed_label = tk.Label(frame, font=("Helvetica", 18), justify="left")
        button = tk.Button(frame, text="Rundă nouă (Ctrl+R)", command=self.reset)
        for widget in (self.sample_text, self.input_entry, self.speed_label, button):
            widget.pack(padx=5, pady=10)

        # Reacționează la fiecare modificare a casetei, nu la ridicarea tastei.
        self.typed_var.trace_add("write", self.on_typed)
        for key in ("<space>", "<Return>", "<KP_Enter>"):
            self.input_entry.bind(key, self.submit_word)
        self.root.bind("<Control-r>", self.reset)
        self.root.bind("<Control-R>", self.reset)
        self.reset()
        self.tick()

    def reset(self, _event=None):
        self.start_time = None
        self.finished = False
        self.keystrokes = self.errors = self.correct_done = 0
        self.previous_typed = ""
        texts = self.long_texts if self.timed.get() else self.texts
        self.load_sample(random.choice(texts))
        self.input_entry.config(state="normal")
        self.input_entry.delete(0, tk.END)
        self.input_entry.focus_set()
        self.update_stats()
        return "break"

    def load_sample(self, text):
        self.words = text.split()
        self.target = " ".join(self.words)
        self.word_index = self.word_start = 0
        lines = textwrap.wrap(self.target, SAMPLE_WIDTH, break_on_hyphens=False)
        self.sample_text.config(height=len(lines))
        self.sample_text.delete("1.0", tk.END)
        self.sample_text.insert("1.0", self.target)
        self.color_word("")

    def color_word(self, typed, submitted=False):
        """Colorează cuvântul curent; la trimitere, literele lipsă sunt greșite."""
        word = self.words[self.word_index]
        start, end = self.word_start, self.word_start + len(word)
        for tag in ("correct", "wrong", "current"):
            self.sample_text.tag_remove(tag, f"1.0+{start}c", f"1.0+{end + 1}c")
        for i, expected in enumerate(word):
            if i < len(typed) or submitted:
                tag = "correct" if typed[i : i + 1] == expected else "wrong"
                self.sample_text.tag_add(tag, f"1.0+{start + i}c")
        # Literele în plus se văd ca greșeală pe spațiul de după cuvânt.
        if len(typed) > len(word) and end < len(self.target):
            self.sample_text.tag_add("wrong", f"1.0+{end}c")
        elif not submitted and start + len(typed) < len(self.target):
            self.sample_text.tag_add("current", f"1.0+{start + len(typed)}c")

    def tick(self):
        if self.start_time is not None and not self.finished:
            if self.timed.get() and self.elapsed() >= TIME_LIMIT:
                self.finished = True
                self.input_entry.config(state="disabled")
            self.update_stats()
        self.root.after(100, self.tick)

    def on_typed(self, *_args):
        if self.finished:
            return
        typed = self.input_entry.get()
        self.count_new_chars(typed)
        self.color_word(typed)
        if typed and self.start_time is None:
            self.start_time = time.monotonic()
        correct_so_far = self.words[self.word_index].startswith(typed)
        self.input_entry.config(fg="#2e7d32" if correct_so_far else "#c62828")
        self.update_stats()

    def submit_word(self, _event=None):
        """La Space sau Enter: fixează cuvântul, golește caseta și trece la următorul."""
        typed = self.input_entry.get()
        if self.finished or not typed:
            return "break"
        word = self.words[self.word_index]
        self.color_word(typed, submitted=True)
        missing = max(len(word) - len(typed), 0)
        self.keystrokes += missing
        self.errors += missing
        self.correct_done += self.count_correct(typed)
        last_word = self.word_index == len(self.words) - 1
        if last_word and not self.timed.get():
            self.finished = True
        else:
            self.correct_done += typed == word  # spațiul, doar după un cuvânt corect
        if last_word and self.timed.get():
            # Textul s-a terminat înaintea timpului: continuă cu altul.
            others = [t for t in self.long_texts if t.split() != self.words]
            self.load_sample(random.choice(others or self.long_texts))
        elif not last_word:
            self.word_index += 1
            self.word_start += len(word) + 1
            self.color_word("")
        # Abia acum, ca golirea casetei să nu recoloreze cuvântul trimis.
        self.input_entry.delete(0, tk.END)
        if self.finished:
            self.input_entry.config(state="disabled")
        self.update_stats()
        return "break"  # spațiul nu mai ajunge în casetă

    def count_correct(self, typed):
        return sum(a == b for a, b in zip(typed, self.words[self.word_index]))

    def count_new_chars(self, typed):
        """Numără caracterele nou tastate; contoarele nu scad la Backspace."""
        previous, self.previous_typed = self.previous_typed, typed
        # Ce e comun la început și la sfârșit nu e nou, mijlocul a fost tastat acum
        # (merge și când cursorul e mutat sau o selecție e înlocuită).
        start = len(os.path.commonprefix([previous, typed]))
        end = len(os.path.commonprefix([previous[start:][::-1], typed[start:][::-1]]))
        new_chars = typed[start : len(typed) - end]
        self.keystrokes += len(new_chars)
        # După sfârșitul cuvântului, felia e goală, deci caracterul e greșeală.
        word = self.words[self.word_index]
        self.errors += sum(
            word[i : i + 1] != char for i, char in enumerate(new_chars, start)
        )

    def elapsed(self):
        seconds = time.monotonic() - self.start_time if self.start_time else 0
        return min(seconds, TIME_LIMIT) if self.timed.get() else seconds

    def update_stats(self):
        elapsed = self.elapsed()
        correct = self.correct_done + self.count_correct(self.input_entry.get())
        cps = correct / elapsed if elapsed else 0.0
        accuracy = 100 * (1 - self.errors / self.keystrokes) if self.keystrokes else 0.0
        wpm = cps * 60 / 5  # un cuvânt standard = 5 caractere
        if not self.timed.get():
            time_text = ""
        elif self.finished:
            time_text = f"Timp expirat! Ai scos {wpm:.0f} WPM"
        else:
            time_text = f"Timp rămas: {math.ceil(TIME_LIMIT - elapsed)} s"
        self.time_label.config(text=time_text)
        self.speed_label.config(
            text=f"Viteză: {cps:.2f} CPS | {cps * 60:.2f} CPM | {wpm:.2f} WPM\n"
            f"Precizie: {accuracy:.2f}%\nCaractere greșite: {self.errors}"
        )


if __name__ == "__main__":
    TypeSpeedGUI().root.mainloop()
