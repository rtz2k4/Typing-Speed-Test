"""Ecranul de la finalul rundei: statistici, grafic și record personal."""
import json
import statistics
import tkinter as tk
from bisect import bisect_right
from pathlib import Path

from theme import ACCENT, BG, FIXED, GRID, MUTED, WRONG

RECORDS_FILE = Path(__file__).resolve().with_name("records.json")
WINDOW = 3  # secunde peste care se calculează viteza din fiecare punct al graficului


def load_records():
    try:
        records = json.loads(RECORDS_FILE.read_text(encoding="utf-8"))
        return {mode: float(wpm) for mode, wpm in records.items()}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}  # fișier lipsă sau stricat


def update_record(mode, wpm):
    """Salvează recordul dacă a fost depășit; întoarce recordul de dinainte."""
    records = load_records()
    previous = records.get(mode, 0.0)
    if wpm > previous:
        records[mode] = round(wpm, 2)
        try:
            RECORDS_FILE.write_text(json.dumps(records, indent=2), encoding="utf-8")
        except OSError:
            pass  # nu se poate scrie; rezultatul se vede oricum
    return previous


def speed_curve(history, duration):
    """Puncte (secundă, WPM) din istoricul (secundă, caractere corecte)."""
    times = [t for t, _ in history]

    def correct_at(t):
        index = bisect_right(times, t) - 1
        return history[index][1] if index >= 0 else 0

    first = min(1, duration / 2)
    count = max(2, min(60, round(duration * 2)))
    points = []
    for i in range(count):
        t = first + (duration - first) * i / (count - 1)
        since = max(0, t - WINDOW)
        chars = max(0, correct_at(t) - (correct_at(since) if since else 0))
        points.append((t, chars / 5 / (t - since) * 60))
    return points


def consistency(points):
    """100% = același ritm tot timpul; scade cu cât viteza variază mai mult."""
    speeds = [wpm for _, wpm in points]
    mean = statistics.fmean(speeds)
    return max(0, 100 * (1 - statistics.pstdev(speeds) / mean)) if mean else 0


def tick_step(maximum, most):
    """Cel mai mic pas rotund care dă cel mult `most` gradații."""
    steps = (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000)
    return next((s for s in steps if maximum / s <= most), maximum / most)


def add_stat(parent, title, size, mono, side="top"):
    """Un titlu gri cu o valoare mare dedesubt; întoarce eticheta valorii."""
    box = tk.Frame(parent, bg=BG)
    box.pack(side=side, anchor="nw", padx=0 if side == "top" else 30)
    tk.Label(box, text=title, font=(mono, 13), bg=BG, fg=MUTED).pack(anchor="w")
    value = tk.Label(box, font=(mono, size), bg=BG, fg=ACCENT)
    value.pack(anchor="w")
    return value


class ResultsView(tk.Frame):
    WIDTH, HEIGHT = 700, 290
    LEFT, RIGHT, TOP, BOTTOM = 50, 15, 15, 30  # marginile graficului

    def __init__(self, parent, mono):
        super().__init__(parent, bg=BG)
        self.mono = mono
        top = tk.Frame(self, bg=BG)
        top.pack(pady=(20, 0))
        big = tk.Frame(top, bg=BG)
        big.pack(side="left", padx=(0, 25))
        self.wpm = add_stat(big, "wpm", 44, mono)
        self.accuracy = add_stat(big, "precizie", 44, mono)
        self.record = tk.Label(big, font=(mono, 12), bg=BG, justify="left")
        self.record.pack(anchor="w", pady=(6, 0))

        chart = tk.Frame(top, bg=BG)
        chart.pack(side="left")
        self.canvas = tk.Canvas(
            chart, width=self.WIDTH, height=self.HEIGHT, bg=BG, highlightthickness=0
        )
        self.canvas.pack()
        legend = tk.Frame(chart, bg=BG)
        legend.pack()
        self.wrong = tk.Label(legend, font=(mono, 12), bg=BG, fg=WRONG)
        self.wrong.pack(side="left", padx=12)
        self.fixed = tk.Label(legend, font=(mono, 12), bg=BG, fg=FIXED)
        self.fixed.pack(side="left", padx=12)

        bottom = tk.Frame(self, bg=BG)
        bottom.pack(pady=25)
        self.characters = add_stat(bottom, "caractere", 18, mono, side="left")
        self.consistency = add_stat(bottom, "consistență", 18, mono, side="left")
        self.time = add_stat(bottom, "timp", 18, mono, side="left")

    def show(self, mode, wpm, accuracy, correct, errors, duration, history, marks):
        points = speed_curve(history, duration)
        previous = update_record(mode, wpm)
        self.wpm.config(text=f"{wpm:.0f}")
        self.accuracy.config(text=f"{accuracy:.0f}%")
        if wpm > previous:
            before = f"\nînainte: {previous:.0f} wpm" if previous else ""
            self.record.config(text=f"Record nou!{before}", fg=ACCENT)
        else:
            self.record.config(text=f"record: {previous:.0f} wpm", fg=MUTED)
        self.characters.config(text=f"{correct} corecte · {errors} greșite")
        self.consistency.config(text=f"{consistency(points):.0f}%")
        self.time.config(text=f"{duration:.0f}s")
        kinds = [kind for _, kind in marks]
        self.wrong.config(text=f"× cuvinte greșite: {kinds.count('wrong')}")
        self.fixed.config(text=f"● cuvinte corectate: {kinds.count('fixed')}")
        self.draw_chart(points, duration, marks)

    def draw_chart(self, points, duration, marks):
        canvas, small = self.canvas, (self.mono, 10)
        canvas.delete("all")
        right, bottom = self.WIDTH - self.RIGHT, self.HEIGHT - self.BOTTOM
        y_step = tick_step(max(wpm for _, wpm in points) or 1, 4)
        top_wpm = y_step * (int(max(wpm for _, wpm in points) / y_step) + 1)

        def x(t):
            return self.LEFT + (right - self.LEFT) * t / duration

        def y(wpm):
            return bottom - (bottom - self.TOP) * wpm / top_wpm

        for i in range(round(top_wpm / y_step) + 1):
            level = i * y_step
            canvas.create_line(self.LEFT, y(level), right, y(level), fill=GRID)
            canvas.create_text(
                self.LEFT - 8, y(level), text=f"{level:.0f}", anchor="e", fill=MUTED,
                font=small,
            )
        x_step = tick_step(duration, 12)
        for i in range(int(duration / x_step) + 1):
            second = i * x_step
            canvas.create_text(
                x(second), bottom + 15, text=f"{second:.0f}s", fill=MUTED, font=small
            )
        canvas.create_line(
            *[c for t, wpm in points for c in (x(t), y(wpm))], fill=ACCENT, width=3,
            smooth=True,
        )
        for t, kind in marks:
            # Semnul stă pe linie, la punctul cel mai apropiat în timp.
            wpm = min(points, key=lambda point: abs(point[0] - t))[1]
            cx, cy, r = x(t), y(wpm), 5
            if kind == "wrong":
                canvas.create_oval(cx - 9, cy - 9, cx + 9, cy + 9, fill=BG, outline="")
                for d in (r, -r):
                    canvas.create_line(cx - r, cy - d, cx + r, cy + d, fill=WRONG, width=3)
            else:
                canvas.create_oval(
                    cx - r, cy - r, cx + r, cy + r, fill=FIXED, outline=BG, width=2
                )
