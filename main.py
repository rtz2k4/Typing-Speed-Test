import os
import random
import time
import tkinter as tk


class TypeSpeedGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Typing Speed Application")
        self.root.geometry("800x600")

        text_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test.txt")
        with open(text_path, "r", encoding="utf-8") as text_file:
            self.texts = [line.strip() for line in text_file if line.strip()]

        if not self.texts:
            raise ValueError("test.txt nu conține niciun text pentru testare.")

        self.frame = tk.Frame(self.root)
        self.sample_label = tk.Label(
            self.frame, text="", font=("Helvetica", 18), wraplength=700
        )
        self.sample_label.grid(row=0, column=0, columnspan=2, padx=5, pady=10)

        self.input_entry = tk.Entry(self.frame, width=40, font=("Helvetica", 24))
        self.input_entry.grid(row=1, column=0, columnspan=2, padx=5, pady=10)
        self.input_entry.bind("<KeyRelease>", self.on_key_release)

        self.speed_label = tk.Label(self.frame, font=("Helvetica", 18), justify="left")
        self.speed_label.grid(row=2, column=0, columnspan=2, padx=5, pady=10)

        self.reset_button = tk.Button(
            self.frame, text="Rundă nouă (Ctrl+R)", command=self.reset
        )
        self.reset_button.grid(row=3, column=0, columnspan=2, padx=5, pady=10)
        self.frame.pack(expand=True)

        self.running = False
        self.finished = False
        self.start_time = None
        self.timer_id = None

        self.root.bind("<Control-r>", self.reset)
        self.root.bind("<Control-R>", self.reset)
        self.reset()
        self.root.mainloop()

    def on_key_release(self, _event=None):
        if self.finished:
            return

        target = self.sample_label.cget("text")
        typed = self.input_entry.get()

        if typed and not self.running:
            self.running = True
            self.start_time = time.monotonic()
            self.update_stats()
            self.timer_id = self.root.after(100, self.timer_tick)
        elif self.running:
            self.update_stats()

        if not target.startswith(typed):
            self.input_entry.config(fg="red")
        else:
            self.input_entry.config(fg="black")

        if typed == target:
            self.finished = True
            self.running = False
            self.input_entry.config(state="disabled", fg="green")
            if self.timer_id is not None:
                self.root.after_cancel(self.timer_id)
                self.timer_id = None
            self.update_stats()

    def update_stats(self):
        target = self.sample_label.cget("text")
        typed = self.input_entry.get()
        compared_length = min(len(typed), len(target))
        correct_chars = sum(
            typed[index] == target[index] for index in range(compared_length)
        )
        wrong_chars = len(typed) - correct_chars
        accuracy = (correct_chars / len(typed) * 100) if typed else 0.0

        elapsed = time.monotonic() - self.start_time if self.start_time else 0.0
        if elapsed > 0:
            cps = len(typed) / elapsed
            cpm = cps * 60
            wpm = (len(typed) / 5) / elapsed * 60
        else:
            cps = cpm = wpm = 0.0

        self.speed_label.config(
            text=(
                f"Viteză: {cps:.2f} CPS | {cpm:.2f} CPM | {wpm:.2f} WPM\n"
                f"Precizie: {accuracy:.2f}%\n"
                f"Caractere greșite: {wrong_chars}"
            )
        )


    def timer_tick(self):
        self.timer_id = None
        if self.running:
            self.update_stats()
            self.timer_id = self.root.after(100, self.timer_tick)

    def reset(self, _event=None):
        self.running = False
        self.finished = False
        self.start_time = None
        if self.timer_id is not None:
            self.root.after_cancel(self.timer_id)
            self.timer_id = None

        self.sample_label.config(text=random.choice(self.texts))
        self.input_entry.config(state="normal", fg="black")
        self.input_entry.delete(0, tk.END)
        self.speed_label.config(
            text="Viteză: 0.00 CPS | 0.00 CPM | 0.00 WPM\n"
            "Precizie: 0.00%\nCaractere greșite: 0"
        )
        self.input_entry.focus_set()
        return "break"


if __name__ == "__main__":
    TypeSpeedGUI()
