"""Istoricul rundelor: salvare în fișier și ecranul care îl arată."""
import json
import statistics
import tkinter as tk
from datetime import datetime
from pathlib import Path

from results import add_stat, load_records, tick_step
from theme import ACCENT, BG, GRID, MUTED

HISTORY_FILE = Path(__file__).resolve().with_name("history.json")
CHART_ROUNDS = 50  # câte runde încap pe grafic
TABLE_ROUNDS = 6  # câte runde apar în tabel


def load_rounds():
    try:
        rounds = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        # Verifică și câmpurile, ca un fișier modificat greșit să nu strice ecranul.
        for item in rounds:
            datetime.fromisoformat(item["date"])
            item["mode"], item["wpm"] + item["accuracy"] + item["duration"]
        return rounds
    except FileNotFoundError:
        return []
    except (OSError, ValueError, TypeError, KeyError):
        return None  # există, dar nu poate fi citit


def add_round(mode, wpm, accuracy, duration):
    rounds = load_rounds()
    try:
        if rounds is None:
            # Păstrează fișierul stricat deoparte, nu scrie peste el.
            HISTORY_FILE.replace(HISTORY_FILE.with_name("history.corupt.json"))
            rounds = []
        rounds.append({
            "date": datetime.now().isoformat(timespec="seconds"),
            "mode": mode,
            "wpm": round(wpm, 2),
            "accuracy": round(accuracy, 2),
            "duration": round(duration, 2),
        })
        # Scrie întâi alături, ca o întrerupere să nu piardă istoricul.
        temporary = HISTORY_FILE.with_name("history.tmp")
        temporary.write_text(json.dumps(rounds, indent=1), encoding="utf-8")
        temporary.replace(HISTORY_FILE)
    except OSError:
        pass  # nu se poate scrie; rezultatul rundei se vede oricum


class HistoryView(tk.Frame):
    WIDTH, HEIGHT = 860, 230
    LEFT, RIGHT, TOP, BOTTOM = 50, 20, 15, 30  # marginile graficului

    def __init__(self, parent, mono):
        super().__init__(parent, bg=BG)
        self.mono = mono
        stats = tk.Frame(self, bg=BG)
        stats.pack(pady=(20, 5))
        self.count = add_stat(stats, "runde", 24, mono, side="left")
        self.average = add_stat(stats, "wpm, ultimele 10", 24, mono, side="left")
        self.accuracy = add_stat(stats, "precizie, ultimele 10", 24, mono, side="left")
        self.record = add_stat(stats, "record", 24, mono, side="left")
        self.canvas = tk.Canvas(
            self, width=self.WIDTH, height=self.HEIGHT, bg=BG, highlightthickness=0
        )
        self.canvas.pack()
        self.table = tk.Label(self, font=(mono, 12), bg=BG, fg=MUTED, justify="left")
        self.table.pack(pady=(5, 15))

    def show(self, mode):
        rounds = [item for item in load_rounds() or [] if item["mode"] == mode]
        record = load_records().get(mode)
        self.count.config(text=len(rounds))
        self.record.config(text=f"{record:.0f}" if record else "-")
        if rounds:
            last = rounds[-10:]
            wpm = statistics.fmean(item["wpm"] for item in last)
            accuracy = statistics.fmean(item["accuracy"] for item in last)
            self.average.config(text=f"{wpm:.0f}")
            self.accuracy.config(text=f"{accuracy:.0f}%")
        else:
            self.average.config(text="-")
            self.accuracy.config(text="-")
        self.draw_chart(rounds[-CHART_ROUNDS:])
        self.fill_table(rounds[-TABLE_ROUNDS:])

    def fill_table(self, rounds):
        lines = [f"{'data':<18}{'wpm':>6}{'precizie':>12}{'timp':>8}"] if rounds else []
        for item in reversed(rounds):
            date = datetime.fromisoformat(item["date"]).strftime("%d.%m.%Y %H:%M")
            lines.append(
                f"{date:<18}{item['wpm']:>6.0f}{item['accuracy']:>11.0f}%"
                f"{item['duration']:>7.0f}s"
            )
        self.table.config(text="\n".join(lines))

    def draw_chart(self, rounds):
        canvas, small = self.canvas, (self.mono, 10)
        canvas.delete("all")
        if not rounds:
            canvas.create_text(
                self.WIDTH / 2, self.HEIGHT / 2, font=(self.mono, 14), fill=MUTED,
                text="Nicio rundă salvată încă în acest mod",
            )
            return
        right, bottom = self.WIDTH - self.RIGHT, self.HEIGHT - self.BOTTOM
        best = max(item["wpm"] for item in rounds)
        step = tick_step(best or 1, 4)
        top_wpm = step * (int(best / step) + 1)
        gap = (right - self.LEFT - 30) / max(len(rounds) - 1, 1)

        def y(wpm):
            return bottom - (bottom - self.TOP) * wpm / top_wpm

        for i in range(round(top_wpm / step) + 1):
            canvas.create_line(self.LEFT, y(i * step), right, y(i * step), fill=GRID)
            canvas.create_text(
                self.LEFT - 8, y(i * step), text=f"{i * step:.0f}", anchor="e",
                fill=MUTED, font=small,
            )
        points = [
            (self.LEFT + 15 + i * gap, y(item["wpm"])) for i, item in enumerate(rounds)
        ]
        if len(points) > 1:
            canvas.create_line(*[c for point in points for c in point], fill=ACCENT, width=2)
        for cx, cy in points:
            canvas.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=ACCENT, outline=BG)
        text = "ultima rundă" if len(rounds) == 1 else f"ultimele {len(rounds)} runde"
        canvas.create_text(
            (self.LEFT + right) / 2, bottom + 17, text=text, fill=MUTED, font=small
        )
