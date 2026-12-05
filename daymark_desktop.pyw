"""Daymark's small native Windows desktop habit tracker."""

from __future__ import annotations

import json
import os
import sys
import tkinter as tk
from datetime import date, timedelta
from pathlib import Path
from tkinter import messagebox


INK = "#263a33"
MUTED = "#77847d"
PAPER = "#f7f6f1"
WHITE = "#fffefa"
GREEN = "#35775e"
GREEN_DARK = "#285e49"
PALE_GREEN = "#e8eee4"
LINE = "#e7e8df"
PEACH = "#d58b62"
DATA_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Daymark"
DATA_FILE = DATA_DIR / "habits.json"


def day_key(day: date) -> str:
    return day.isoformat()


def load_habits() -> list[dict]:
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        if isinstance(data, list):
            valid = []
            for item in data:
                if isinstance(item, dict) and isinstance(item.get("name"), str):
                    valid.append({
                        "name": item["name"][:50],
                        "completions": [d for d in item.get("completions", []) if isinstance(d, str)],
                    })
            return valid
    except (OSError, json.JSONDecodeError, TypeError):
        pass
    return [
        {"name": "Read for 15 minutes", "completions": []},
        {"name": "Take a short walk", "completions": []},
        {"name": "Stretch for 5 minutes", "completions": []},
    ]


def save_habits(habits: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    DATA_FILE.write_text(json.dumps(habits, ensure_ascii=False, indent=2), encoding="utf-8")


class DaymarkApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Daymark — Habit Tracker")
        self.root.geometry("920x760")
        self.root.minsize(680, 620)
        self.root.configure(bg=PAPER)
        try:
            bundled_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
            self.root.iconbitmap(str(bundled_dir / "daymark.ico"))
        except tk.TclError:
            pass
        self.habits = load_habits()
        self.today = date.today()

        self.root.option_add("*Font", ("Segoe UI", 10))
        self.root.option_add("*Button.Cursor", "hand2")
        self.build_layout()
        self.render()

    def build_layout(self) -> None:
        page = tk.Frame(self.root, bg=PAPER)
        page.pack(fill="both", expand=True, padx=34, pady=(18, 20))
        page.grid_columnconfigure(0, weight=1)

        topbar = tk.Frame(page, bg=PAPER)
        topbar.grid(row=0, column=0, sticky="ew", pady=(0, 16))
        tk.Label(topbar, text="D", bg=GREEN, fg=WHITE, font=("Segoe UI", 18, "bold"), width=2, height=1).pack(side="left", padx=(0, 9))
        tk.Label(topbar, text="daymark", bg=PAPER, fg=INK, font=("Segoe UI", 18, "bold")).pack(side="left")
        tk.Label(topbar, text="Your progress, at your pace", bg=PAPER, fg=MUTED, font=("Segoe UI", 10)).pack(side="right")

        intro = tk.Frame(page, bg=PALE_GREEN, padx=26, pady=20)
        intro.grid(row=1, column=0, sticky="ew")
        intro.grid_columnconfigure(0, weight=1)
        tk.Label(intro, text="MAKE ROOM FOR PROGRESS", bg=PALE_GREEN, fg="#718472", font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(intro, text="Little by little, you get there.", bg=PALE_GREEN, fg="#294337", font=("Segoe UI", 24, "bold")).grid(row=1, column=0, sticky="w", pady=(5, 1))
        tk.Label(intro, text="A few small promises to yourself can add up to something wonderful.", bg=PALE_GREEN, fg="#66776b", font=("Segoe UI", 10)).grid(row=2, column=0, sticky="w")
        self.date_label = tk.Label(intro, text="", bg=PALE_GREEN, fg="#52695a", font=("Segoe UI", 9, "bold"))
        self.date_label.grid(row=3, column=0, sticky="w", pady=(13, 0))

        summary = tk.Frame(page, bg=WHITE, padx=18, pady=14, highlightbackground=LINE, highlightthickness=1)
        summary.grid(row=2, column=0, sticky="ew", pady=(12, 18))
        summary.grid_columnconfigure(0, weight=1)
        tk.Label(summary, text="TODAY'S PROGRESS", bg=WHITE, fg=MUTED, font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w")
        self.progress_label = tk.Label(summary, text="", bg=WHITE, fg=INK, font=("Segoe UI", 15, "bold"))
        self.progress_label.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.progress_canvas = tk.Canvas(summary, width=72, height=72, bg=WHITE, highlightthickness=0)
        self.progress_canvas.grid(row=0, column=1, rowspan=2, sticky="e")

        routine_title = tk.Frame(page, bg=PAPER)
        routine_title.grid(row=3, column=0, sticky="ew", pady=(0, 10))
        routine_title.grid_columnconfigure(0, weight=1)
        tk.Label(routine_title, text="TODAY'S ROUTINE", bg=PAPER, fg=MUTED, font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(routine_title, text="Your habits", bg=PAPER, fg=INK, font=("Segoe UI", 17, "bold")).grid(row=1, column=0, sticky="w")

        add_row = tk.Frame(page, bg=PAPER)
        add_row.grid(row=4, column=0, sticky="ew", pady=(0, 10))
        add_row.grid_columnconfigure(0, weight=1)
        self.name_entry = tk.Entry(add_row, relief="solid", bd=1, bg=WHITE, fg=INK, insertbackground=INK, font=("Segoe UI", 10))
        self.name_entry.grid(row=0, column=0, sticky="ew", ipady=9, padx=(0, 8))
        self.name_entry.insert(0, "Add a habit, e.g. Read for 15 minutes")
        self.name_entry.bind("<FocusIn>", self.clear_placeholder)
        self.name_entry.bind("<Return>", lambda _event: self.add_habit())
        tk.Button(add_row, text="＋  Add habit", command=self.add_habit, bg=GREEN, fg=WHITE, activebackground=GREEN_DARK, activeforeground=WHITE, relief="flat", padx=15, pady=9, font=("Segoe UI", 9, "bold")).grid(row=0, column=1)

        self.habit_list = tk.Frame(page, bg=PAPER)
        self.habit_list.grid(row=5, column=0, sticky="ew")
        self.habit_list.grid_columnconfigure(0, weight=1)

        week = tk.Frame(page, bg="#f0eee5", padx=17, pady=13)
        week.grid(row=6, column=0, sticky="ew", pady=(15, 0))
        week.grid_columnconfigure(0, weight=1)
        tk.Label(week, text="THIS WEEK", bg="#f0eee5", fg=MUTED, font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(week, text="Small steps add up.", bg="#f0eee5", fg=INK, font=("Segoe UI", 13, "bold")).grid(row=1, column=0, sticky="w", pady=(2, 7))
        self.week_label = tk.Label(week, text="", bg="#f0eee5", fg="#54745a", font=("Segoe UI", 10))
        self.week_label.grid(row=2, column=0, sticky="w")

        tk.Label(page, text="Your habits are saved on this PC.", bg=PAPER, fg="#98a198", font=("Segoe UI", 8)).grid(row=7, column=0, sticky="w", pady=(13, 0))

    def clear_placeholder(self, _event=None) -> None:
        if self.name_entry.get() == "Add a habit, e.g. Read for 15 minutes":
            self.name_entry.delete(0, "end")

    def add_habit(self) -> None:
        name = self.name_entry.get().strip()
        if not name or name == "Add a habit, e.g. Read for 15 minutes":
            self.name_entry.focus_set()
            return
        self.habits.append({"name": name[:50], "completions": []})
        self.name_entry.delete(0, "end")
        self.persist_and_render()
        self.name_entry.focus_set()

    def toggle_habit(self, index: int) -> None:
        completions = self.habits[index]["completions"]
        today = day_key(self.today)
        if today in completions:
            self.habits[index]["completions"] = [item for item in completions if item != today]
        else:
            completions.append(today)
        self.persist_and_render()

    def remove_habit(self, index: int) -> None:
        name = self.habits[index]["name"]
        if messagebox.askyesno("Remove habit?", f'Remove “{name}” and its check-in history?', parent=self.root):
            self.habits.pop(index)
            self.persist_and_render()

    def persist_and_render(self) -> None:
        try:
            save_habits(self.habits)
        except OSError as error:
            messagebox.showerror("Could not save", f"Daymark could not save your habits.\n\n{error}", parent=self.root)
        self.render()

    def streak(self, habit: dict) -> int:
        days = set(habit["completions"])
        cursor = self.today if day_key(self.today) in days else self.today - timedelta(days=1)
        count = 0
        while day_key(cursor) in days:
            count += 1
            cursor -= timedelta(days=1)
        return count

    def render(self) -> None:
        self.today = date.today()
        today_key = day_key(self.today)
        self.date_label.configure(text=self.today.strftime("%A, %B %d").replace(" 0", " "))

        for child in self.habit_list.winfo_children():
            child.destroy()

        done_count = sum(today_key in habit["completions"] for habit in self.habits)
        total = len(self.habits)
        self.progress_label.configure(text=f"{done_count} of {total} habits complete  ·  {max(total - done_count, 0)} to go")
        self.progress_canvas.delete("all")
        self.progress_canvas.create_oval(7, 7, 65, 65, outline="#edf0e9", width=7)
        ratio = done_count / total if total else 0
        if ratio:
            self.progress_canvas.create_arc(7, 7, 65, 65, start=90, extent=-360 * ratio, style="arc", outline="#73a483", width=7)
        self.progress_canvas.create_text(36, 36, text=f"{round(ratio * 100)}%", fill=GREEN_DARK, font=("Segoe UI", 12, "bold"))

        if not self.habits:
            tk.Label(self.habit_list, text="No habits yet — add one above to get started.", bg=WHITE, fg=MUTED, padx=14, pady=20, font=("Segoe UI", 10)).grid(row=0, column=0, sticky="ew")
        else:
            for index, habit in enumerate(self.habits):
                done = today_key in habit["completions"]
                row = tk.Frame(self.habit_list, bg="#f1f6ee" if done else WHITE, padx=12, pady=10, highlightbackground=LINE, highlightthickness=1)
                row.grid(row=index, column=0, sticky="ew", pady=(0, 7))
                row.grid_columnconfigure(1, weight=1)
                tk.Button(row, text="✓" if done else "", command=lambda i=index: self.toggle_habit(i), bg="#5f956f" if done else WHITE, fg=WHITE if done else GREEN, activebackground="#5f956f", activeforeground=WHITE, relief="solid", bd=1, width=2, height=1, font=("Segoe UI", 11, "bold")).grid(row=0, column=0, rowspan=2, padx=(0, 11))
                tk.Label(row, text=habit["name"], bg=row["bg"], fg="#34483d", font=("Segoe UI", 10, "bold"), anchor="w").grid(row=0, column=1, sticky="ew")
                status = "Done for today — nicely done!" if done else "A small step still counts."
                tk.Label(row, text=status, bg=row["bg"], fg="#89938c", font=("Segoe UI", 8), anchor="w").grid(row=1, column=1, sticky="ew", pady=(3, 0))
                streak = self.streak(habit)
                if streak:
                    tk.Label(row, text=f"☀ {streak} day" + ("s" if streak != 1 else ""), bg=row["bg"], fg="#a8734e", font=("Segoe UI", 8, "bold")).grid(row=0, column=2, rowspan=2, padx=(8, 4))
                tk.Button(row, text="×", command=lambda i=index: self.remove_habit(i), bg=row["bg"], fg="#9aa39b", activebackground="#f6ece7", activeforeground="#a8654b", relief="flat", font=("Segoe UI", 14)).grid(row=0, column=3, rowspan=2, padx=(5, 0))

        week_start = self.today - timedelta(days=6)
        weekly_total = 0
        week_parts = []
        for offset in range(7):
            day = week_start + timedelta(days=offset)
            count = sum(day_key(day) in habit["completions"] for habit in self.habits)
            weekly_total += count
            week_parts.append(f"{day.strftime('%a')} {count}")
        self.week_label.configure(text=f"{weekly_total} check-ins this week   ·   " + "   ".join(week_parts))


if __name__ == "__main__":
    root = tk.Tk()
    app = DaymarkApp(root)
    root.mainloop()
