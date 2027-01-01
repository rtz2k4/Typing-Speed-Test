import math
import os
import random
import textwrap
import time
import tkinter as tk
import tkinter.font as tkfont
from pathlib import Path

from history import HistoryView, add_round
from results import ResultsView
from sounds import TypingSounds
from theme import ACCENT, BG, CORRECT, MUTED, PANEL, WRONG, WRONG_BG

TEXTS_DIR = Path(__file__).resolve().parent
TEXT_FILES = ("test.txt", "long_texts.txt")
TIME_LIMITS = (15, 30, 60)  # duratele modurilor cu timer, în secunde
SAMPLE_WIDTH = 56  # caractere pe rând în textul de copiat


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

        self.sounds = TypingSounds()

        self.root = tk.Tk()
        self.root.title("Typing Speed Application")
        self.root.geometry("1000x650")
        self.root.config(bg=BG)
        # Font cu lățime fixă, ca rândurile să se rupă exact ca în textwrap.
        mono = "Consolas" if "Consolas" in tkfont.families() else "Courier"
        frame = tk.Frame(self.root, bg=BG)
        frame.pack(expand=True)

        self.limit = tk.IntVar(value=0)  # secunde; 0 = modul Text, fără timer
        modes = tk.Frame(frame, bg=PANEL, padx=12, pady=4)
        modes.pack()
        self.mode_buttons = {}
        for value in (0, *TIME_LIMITS):
            self.mode_buttons[value] = tk.Radiobutton(
                modes, text=f"{value}s" if value else "Text", value=value,
                variable=self.limit,
                command=self.change_mode, font=(mono, 12), takefocus=0, indicatoron=False,
                bd=0, padx=10, pady=4, bg=PANEL, selectcolor=PANEL,
                activebackground=PANEL, activeforeground=ACCENT, cursor="hand2",
            )
            self.mode_buttons[value].pack(side="left")

        # Zona de tastare; la final, îi ia locul ecranul de rezultate.
        self.typing_view = tk.Frame(frame, bg=BG)
        self.typing_view.pack()
        self.results_view = ResultsView(frame, mono)
        self.history_view = HistoryView(frame, mono)
        self.history_open = False
        self.time_label = tk.Label(self.typing_view, font=(mono, 20), bg=BG, fg=ACCENT)
        self.time_label.pack(pady=(14, 0))
        # spacing2 desparte rândurile; spacing3 e egal, ca Tk să calculeze înălțimea.
        self.sample_text = tk.Text(
            self.typing_view, font=(mono, 22), width=SAMPLE_WIDTH, wrap="word",
            fg=MUTED, bg=BG, relief="flat", highlightthickness=0, cursor="arrow",
            takefocus=0, spacing2=8, spacing3=8,
        )
        # Fără legăturile clasei Text: nu se poate edita, selecta sau primi focus.
        self.sample_text.bindtags((str(self.sample_text), str(self.root), "all"))
        self.sample_text.tag_config("correct", foreground=CORRECT)
        self.sample_text.tag_config("wrong", foreground=WRONG, background=WRONG_BG)
        self.sample_text.tag_config("current", foreground=ACCENT, underline=True)
        self.sample_text.pack(pady=10)

        self.typed_var = tk.StringVar()
        self.input_entry = tk.Entry(
            self.typing_view, width=20, font=(mono, 22), justify="center",
            relief="flat", textvariable=self.typed_var, bg=PANEL,
            insertbackground=ACCENT, disabledbackground=PANEL, disabledforeground=MUTED,
        )
        self.input_entry.pack(pady=10, ipady=6)
        self.speed_label = tk.Label(self.typing_view, font=(mono, 13), bg=BG, fg=MUTED)
        self.speed_label.pack(pady=10)

        self.restart = restart = tk.Frame(frame, bg=BG)
        restart.pack()
        button = tk.Button(
            restart, text="↻", command=self.reset, font=(mono, 20), bd=0, bg=BG,
            fg=MUTED, activebackground=BG, activeforeground=ACCENT, cursor="hand2",
        )
        button.bind("<Enter>", lambda _event: button.config(fg=ACCENT))
        button.bind("<Leave>", lambda _event: button.config(fg=MUTED))
        button.pack(side="left")
        tk.Label(restart, text="Ctrl+R", font=(mono, 11), bg=BG, fg=MUTED).pack(side="left")
        self.sound_button = tk.Button(
            restart, text="♪ sunet", command=self.toggle_sound, font=(mono, 11), bd=0,
            bg=BG, fg=ACCENT, activebackground=BG, activeforeground=ACCENT,
            cursor="hand2", takefocus=0,
        )
        if self.sounds.available:
            self.sound_button.pack(side="left", padx=(20, 0))
        self.history_button = tk.Button(
            restart, text="istoric", command=self.toggle_history, font=(mono, 11),
            bd=0, bg=BG, fg=MUTED, activebackground=BG, activeforeground=ACCENT,
            cursor="hand2", takefocus=0,
        )
        self.history_button.pack(side="left", padx=(20, 0))

        # Reacționează la fiecare modificare a casetei, nu la ridicarea tastei.
        self.typed_var.trace_add("write", self.on_typed)
        for key in ("<space>", "<Return>", "<KP_Enter>"):
            self.input_entry.bind(key, self.submit_word)
        self.root.bind("<Control-r>", self.reset)
        self.root.bind("<Control-R>", self.reset)
        self.reset()
        self.tick()

    def toggle_sound(self):
        self.sounds.enabled = not self.sounds.enabled
        self.sound_button.config(fg=ACCENT if self.sounds.enabled else MUTED)
        if not self.finished:
            self.input_entry.focus_set()

    def change_mode(self):
        if self.history_open:
            self.show_history()
        else:
            self.reset()

    def toggle_history(self):
        if self.history_open:
            self.reset()
        else:
            self.show_history()

    def show_history(self):
        """Arată istoricul modului ales; o rundă neterminată se abandonează."""
        self.finished = True
        self.input_entry.config(state="disabled")
        self.show_view(self.history_view)
        self.history_view.show(self.mode_name())
        self.root.focus_set()

    def show_view(self, view):
        """Arată un singur ecran: tastare, rezultate sau istoric."""
        for other in (self.typing_view, self.results_view, self.history_view):
            other.pack_forget()
        view.pack(before=self.restart)
        self.history_open = view is self.history_view
        self.history_button.config(fg=ACCENT if self.history_open else MUTED)
        for value, mode_button in self.mode_buttons.items():
            mode_button.config(fg=ACCENT if value == self.limit.get() else MUTED)

    def mode_name(self):
        return f"{self.limit.get()}s" if self.limit.get() else "text"

    def reset(self, _event=None):
        self.start_time = None
        self.finished = False
        self.keystrokes = self.errors = self.correct_done = 0
        self.previous_typed = ""
        self.history = []  # (secundă, caractere corecte), pentru grafic
        self.marks = []  # (secundă, "wrong" sau "fixed"), câte unul pe cuvânt
        self.word_edited = False  # s-a șters ceva din cuvântul curent
        self.show_view(self.typing_view)
        texts = self.long_texts if self.limit.get() else self.texts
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
            if self.limit.get() and self.elapsed() >= self.limit.get():
                self.finish()
            else:
                self.update_stats()
        self.root.after(100, self.tick)

    def finish(self):
        """Oprește runda și arată rezultatele în locul zonei de tastare."""
        self.finished = True
        self.input_entry.config(state="disabled")
        duration = max(self.elapsed(), 0.01)
        correct = self.correct_chars()
        self.history.append((duration, correct))
        wpm = correct / 5 / duration * 60
        accuracy = 100 * (1 - self.errors / self.keystrokes)
        if correct:
            add_round(self.mode_name(), wpm, accuracy, duration)
        self.results_view.show(
            mode=self.mode_name(),
            wpm=wpm,
            accuracy=accuracy,
            correct=correct,
            errors=self.errors,
            duration=duration,
            history=self.history,
            marks=self.marks,
        )
        self.show_view(self.results_view)
        self.root.focus_set()  # caseta e ascunsă, dar Ctrl+R trebuie să meargă

    def on_typed(self, *_args):
        if self.finished:
            return
        typed = self.input_entry.get()
        if len(typed) < len(self.previous_typed):
            self.word_edited = True
        keystrokes, errors = self.keystrokes, self.errors
        self.count_new_chars(typed)
        if self.errors > errors:
            self.sounds.play("wrong")
        elif self.keystrokes > keystrokes:
            self.sounds.play("key")
        self.color_word(typed)
        if typed and self.start_time is None:
            self.start_time = time.monotonic()
        correct_so_far = self.words[self.word_index].startswith(typed)
        self.input_entry.config(fg=CORRECT if correct_so_far else WRONG)
        self.update_stats()

    def submit_word(self, _event=None):
        """La Space sau Enter: fixează cuvântul, golește caseta și trece la următorul."""
        typed = self.input_entry.get()
        if self.finished or not typed:
            return "break"
        self.sounds.play("space")
        word = self.words[self.word_index]
        self.color_word(typed, submitted=True)
        missing = max(len(word) - len(typed), 0)
        self.keystrokes += missing
        self.errors += missing
        self.correct_done += self.count_correct(typed)
        if typed != word:
            self.marks.append((self.elapsed(), "wrong"))
        elif self.word_edited:
            self.marks.append((self.elapsed(), "fixed"))
        last_word = self.word_index == len(self.words) - 1
        if last_word and not self.limit.get():
            self.finished = True
        else:
            self.correct_done += typed == word  # spațiul, doar după un cuvânt corect
        if last_word and self.limit.get():
            # Textul s-a terminat înaintea timpului: continuă cu altul.
            others = [t for t in self.long_texts if t.split() != self.words]
            self.load_sample(random.choice(others or self.long_texts))
        elif not last_word:
            self.word_index += 1
            self.word_start += len(word) + 1
            self.color_word("")
        # Abia acum, ca golirea casetei să nu recoloreze cuvântul trimis.
        self.input_entry.delete(0, tk.END)
        self.word_edited = False
        if self.finished:
            self.finish()
        else:
            self.update_stats()
        return "break"  # spațiul nu mai ajunge în casetă

    def count_correct(self, typed):
        return sum(a == b for a, b in zip(typed, self.words[self.word_index]))

    def correct_chars(self):
        return self.correct_done + self.count_correct(self.input_entry.get())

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
        return min(seconds, self.limit.get()) if self.limit.get() else seconds

    def update_stats(self):
        elapsed = self.elapsed()
        correct = self.correct_chars()
        if self.start_time is not None:
            self.history.append((elapsed, correct))
        cps = correct / elapsed if elapsed else 0.0
        accuracy = 100 * (1 - self.errors / self.keystrokes) if self.keystrokes else 0.0
        wpm = cps * 60 / 5  # un cuvânt standard = 5 caractere
        if not self.limit.get():
            time_text = ""
        else:
            time_text = f"Timp rămas: {math.ceil(self.limit.get() - elapsed)} s"
        self.time_label.config(text=time_text)
        self.speed_label.config(
            text=f"Viteză: {cps:.2f} CPS | {cps * 60:.2f} CPM | {wpm:.2f} WPM\n"
            f"Precizie: {accuracy:.2f}%\nCaractere greșite: {self.errors}"
        )


if __name__ == "__main__":
    TypeSpeedGUI().root.mainloop()
