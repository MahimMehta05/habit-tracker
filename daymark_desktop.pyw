"""Daymark's offline Windows desktop habit tracker."""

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
PLACEHOLDER = "Add a habit, e.g. Read for 15 minutes"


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
                        "completions": [d for d in item.get("completions", []) if isinstance(d, str) and len(d) == 10],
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
        self.root.geometry("980x840")
        self.root.minsize(720, 680)
        self.root.configure(bg=PAPER)
        try:
            bundled_dir = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
            self.root.iconbitmap(str(bundled_dir / "daymark.ico"))
        except tk.TclError:
            pass

        self.habits = load_habits()
        self.today = date.today()
        self.period = "week"
        self.period_buttons: dict[str, tk.Button] = {}

        self.root.option_add("*Font", ("Segoe UI", 10))
        self.root.option_add("*Button.Cursor", "hand2")
        self.build_layout()
        self.render()
        self.root.bind_all("<MouseWheel>", self.on_mousewheel)

    def build_layout(self) -> None:
        page = tk.Frame(self.root, bg=PAPER)
        page.pack(fill="both", expand=True, padx=30, pady=(16, 18))
        page.grid_columnconfigure(0, weight=1)
        page.grid_rowconfigure(5, weight=1)

        topbar = tk.Frame(page, bg=PAPER)
        topbar.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        tk.Label(topbar, text="D", bg=GREEN, fg=WHITE, font=("Segoe UI", 17, "bold"), width=2, height=1).pack(side="left", padx=(0, 9))
        tk.Label(topbar, text="daymark", bg=PAPER, fg=INK, font=("Segoe UI", 18, "bold")).pack(side="left")
        tk.Label(topbar, text="Your progress, at your pace", bg=PAPER, fg=MUTED, font=("Segoe UI", 9)).pack(side="right")

        intro = tk.Frame(page, bg=PALE_GREEN, padx=24, pady=17)
        intro.grid(row=1, column=0, sticky="ew")
        intro.grid_columnconfigure(0, weight=1)
        tk.Label(intro, text="MAKE ROOM FOR PROGRESS", bg=PALE_GREEN, fg="#718472", font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(intro, text="Little by little, you get there.", bg=PALE_GREEN, fg="#294337", font=("Segoe UI", 23, "bold")).grid(row=1, column=0, sticky="w", pady=(4, 1))
        tk.Label(intro, text="A few small promises to yourself can add up to something wonderful.", bg=PALE_GREEN, fg="#66776b", font=("Segoe UI", 9)).grid(row=2, column=0, sticky="w")
        self.date_label = tk.Label(intro, text="", bg=PALE_GREEN, fg="#52695a", font=("Segoe UI", 9, "bold"))
        self.date_label.grid(row=3, column=0, sticky="w", pady=(10, 0))

        summary = tk.Frame(page, bg=WHITE, padx=17, pady=12, highlightbackground=LINE, highlightthickness=1)
        summary.grid(row=2, column=0, sticky="ew", pady=(10, 15))
        summary.grid_columnconfigure(0, weight=1)
        tk.Label(summary, text="TODAY'S PROGRESS", bg=WHITE, fg=MUTED, font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w")
        self.progress_label = tk.Label(summary, text="", bg=WHITE, fg=INK, font=("Segoe UI", 14, "bold"))
        self.progress_label.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.progress_canvas = tk.Canvas(summary, width=68, height=68, bg=WHITE, highlightthickness=0)
        self.progress_canvas.grid(row=0, column=1, rowspan=2, sticky="e")

        routine_title = tk.Frame(page, bg=PAPER)
        routine_title.grid(row=3, column=0, sticky="ew", pady=(0, 8))
        routine_title.grid_columnconfigure(0, weight=1)
        tk.Label(routine_title, text="TODAY'S ROUTINE", bg=PAPER, fg=MUTED, font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w")
        tk.Label(routine_title, text="Your habits", bg=PAPER, fg=INK, font=("Segoe UI", 16, "bold")).grid(row=1, column=0, sticky="w")

        add_row = tk.Frame(page, bg=PAPER)
        add_row.grid(row=4, column=0, sticky="ew", pady=(0, 8))
        add_row.grid_columnconfigure(0, weight=1)
        self.name_entry = tk.Entry(add_row, relief="solid", bd=1, bg=WHITE, fg=INK, insertbackground=INK, font=("Segoe UI", 10))
        self.name_entry.grid(row=0, column=0, sticky="ew", ipady=8, padx=(0, 8))
        self.name_entry.insert(0, PLACEHOLDER)
        self.name_entry.bind("<FocusIn>", self.clear_placeholder)
        self.name_entry.bind("<Return>", lambda _event: self.add_habit())
        tk.Button(add_row, text="＋  Add habit", command=self.add_habit, bg=GREEN, fg=WHITE, activebackground=GREEN_DARK, activeforeground=WHITE, relief="flat", padx=14, pady=8, font=("Segoe UI", 9, "bold")).grid(row=0, column=1)

        list_shell = tk.Frame(page, bg=PAPER)
        list_shell.grid(row=5, column=0, sticky="nsew")
        list_shell.grid_rowconfigure(0, weight=1)
        list_shell.grid_columnconfigure(0, weight=1)
        self.habit_canvas = tk.Canvas(list_shell, bg=PAPER, highlightthickness=0, height=210)
        self.habit_canvas.grid(row=0, column=0, sticky="nsew")
        self.habit_scrollbar = tk.Scrollbar(list_shell, orient="vertical", command=self.habit_canvas.yview, relief="flat", width=12)
        self.habit_scrollbar.grid(row=0, column=1, sticky="ns")
        self.habit_canvas.configure(yscrollcommand=self.habit_scrollbar.set)
        self.habit_list = tk.Frame(self.habit_canvas, bg=PAPER)
        self.habit_list.grid_columnconfigure(0, weight=1)
        self.habit_window = self.habit_canvas.create_window((0, 0), window=self.habit_list, anchor="nw")
        self.habit_list.bind("<Configure>", self.update_scroll_region)
        self.habit_canvas.bind("<Configure>", self.resize_scroll_content)

        analytics = tk.Frame(page, bg="#f0eee5", padx=16, pady=12)
        analytics.grid(row=6, column=0, sticky="ew", pady=(12, 0))
        analytics.grid_columnconfigure(0, weight=1)
        analytics_top = tk.Frame(analytics, bg="#f0eee5")
        analytics_top.grid(row=0, column=0, sticky="ew")
        analytics_top.grid_columnconfigure(0, weight=1)
        tk.Label(analytics_top, text="PROGRESS OVERVIEW", bg="#f0eee5", fg=MUTED, font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w")
        tabs = tk.Frame(analytics_top, bg="#f0eee5")
        tabs.grid(row=0, column=1, sticky="e")
        for key, label in (("week", "Week"), ("month", "Month"), ("year", "Year")):
            button = tk.Button(tabs, text=label, command=lambda value=key: self.set_period(value), relief="flat", padx=10, pady=5, font=("Segoe UI", 8, "bold"))
            button.pack(side="left", padx=(4, 0))
            self.period_buttons[key] = button
        self.analytics_title = tk.Label(analytics, text="", bg="#f0eee5", fg=INK, font=("Segoe UI", 13, "bold"))
        self.analytics_title.grid(row=1, column=0, sticky="w", pady=(7, 1))
        self.analytics_stat = tk.Label(analytics, text="", bg="#f0eee5", fg="#54745a", font=("Segoe UI", 9))
        self.analytics_stat.grid(row=2, column=0, sticky="w")
        self.analytics_canvas = tk.Canvas(analytics, bg="#f0eee5", highlightthickness=0, height=95)
        self.analytics_canvas.grid(row=3, column=0, sticky="ew", pady=(5, 0))
        self.analytics_canvas.bind("<Configure>", lambda _event: self.render_analytics())

        tk.Label(page, text="Saved on this PC · Works offline", bg=PAPER, fg="#98a198", font=("Segoe UI", 8)).grid(row=7, column=0, sticky="w", pady=(10, 0))

    def clear_placeholder(self, _event=None) -> None:
        if self.name_entry.get() == PLACEHOLDER:
            self.name_entry.delete(0, "end")

    def on_mousewheel(self, event) -> None:
        if self.habit_canvas.winfo_exists():
            self.habit_canvas.yview_scroll(int(-event.delta / 120), "units")

    def resize_scroll_content(self, event) -> None:
        self.habit_canvas.itemconfigure(self.habit_window, width=event.width)

    def update_scroll_region(self, _event=None) -> None:
        self.habit_canvas.configure(scrollregion=self.habit_canvas.bbox("all"))

    def add_habit(self) -> None:
        name = self.name_entry.get().strip()
        if not name or name == PLACEHOLDER:
            self.name_entry.focus_set()
            return
        self.habits.append({"name": name[:50], "completions": []})
        self.name_entry.delete(0, "end")
        self.persist_and_render()
        self.habit_canvas.yview_moveto(1.0)
        self.name_entry.focus_set()

    def toggle_habit(self, index: int) -> None:
        completions = self.habits[index]["completions"]
        today = day_key(date.today())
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
        if total:
            progress_text = f"{done_count} of {total} habits complete  ·  {total - done_count} to go"
        else:
            progress_text = "Add a habit to begin your day."
        self.progress_label.configure(text=progress_text)
        self.progress_canvas.delete("all")
        self.progress_canvas.create_oval(7, 7, 61, 61, outline="#edf0e9", width=7)
        ratio = done_count / total if total else 0
        if ratio:
            self.progress_canvas.create_arc(7, 7, 61, 61, start=90, extent=-360 * ratio, style="arc", outline="#73a483", width=7)
        self.progress_canvas.create_text(34, 34, text=f"{round(ratio * 100)}%", fill=GREEN_DARK, font=("Segoe UI", 11, "bold"))

        if not self.habits:
            tk.Label(self.habit_list, text="No habits yet — add one above to get started.", bg=WHITE, fg=MUTED, padx=14, pady=18, font=("Segoe UI", 10)).grid(row=0, column=0, sticky="ew")
        else:
            for index, habit in enumerate(self.habits):
                done = today_key in habit["completions"]
                row_bg = "#f1f6ee" if done else WHITE
                row = tk.Frame(self.habit_list, bg=row_bg, padx=12, pady=9, highlightbackground=LINE, highlightthickness=1)
                row.grid(row=index, column=0, sticky="ew", pady=(0, 7))
                row.grid_columnconfigure(1, weight=1)
                tk.Button(row, text="✓" if done else "", command=lambda i=index: self.toggle_habit(i), bg="#5f956f" if done else WHITE, fg=WHITE if done else GREEN, activebackground="#5f956f", activeforeground=WHITE, relief="solid", bd=1, width=2, height=1, font=("Segoe UI", 11, "bold")).grid(row=0, column=0, rowspan=2, padx=(0, 11))
                tk.Label(row, text=habit["name"], bg=row_bg, fg="#34483d", font=("Segoe UI", 10, "bold"), anchor="w").grid(row=0, column=1, sticky="ew")
                status = "Done for today — nicely done!" if done else "A small step still counts."
                tk.Label(row, text=status, bg=row_bg, fg="#89938c", font=("Segoe UI", 8), anchor="w").grid(row=1, column=1, sticky="ew", pady=(2, 0))
                streak = self.streak(habit)
                if streak:
                    tk.Label(row, text=f"☀ {streak} day" + ("s" if streak != 1 else ""), bg=row_bg, fg="#a8734e", font=("Segoe UI", 8, "bold")).grid(row=0, column=2, rowspan=2, padx=(8, 4))
                tk.Button(row, text="×", command=lambda i=index: self.remove_habit(i), bg=row_bg, fg="#9aa39b", activebackground="#f6ece7", activeforeground="#a8654b", relief="flat", font=("Segoe UI", 14)).grid(row=0, column=3, rowspan=2, padx=(5, 0))

        self.update_scroll_region()
        self.render_analytics()

    def set_period(self, period: str) -> None:
        self.period = period
        self.render_analytics()

    def analytics_data(self) -> tuple[str, list[int], list[str], int]:
        today = date.today()
        if self.period == "week":
            days = [today - timedelta(days=offset) for offset in range(6, -1, -1)]
            counts = [sum(day_key(day) in habit["completions"] for habit in self.habits) for day in days]
            labels = [day.strftime("%a")[0] for day in days]
            return "Past 7 days", counts, labels, len(days)
        if self.period == "month":
            days = [today - timedelta(days=offset) for offset in range(29, -1, -1)]
            counts = [sum(day_key(day) in habit["completions"] for habit in self.habits) for day in days]
            labels = [day.strftime("%d") if index in (0, 4, 9, 14, 19, 24, 29) else "" for index, day in enumerate(days)]
            return "Past 30 days", counts, labels, len(days)

        counts = []
        labels = []
        for month in range(1, 13):
            prefix = f"{today.year}-{month:02d}-"
            counts.append(sum(sum(1 for day in habit["completions"] if day.startswith(prefix)) for habit in self.habits))
            labels.append(date(today.year, month, 1).strftime("%b"))
        year_days = (today - date(today.year, 1, 1)).days + 1
        return f"{today.year} so far", counts, labels, year_days

    def render_analytics(self) -> None:
        for key, button in self.period_buttons.items():
            active = key == self.period
            button.configure(bg=GREEN if active else "#f0eee5", fg=WHITE if active else MUTED, activebackground=GREEN_DARK if active else "#e7e4d9", activeforeground=WHITE if active else INK)

        title, counts, labels, days_in_period = self.analytics_data()
        total = sum(counts)
        possible = len(self.habits) * days_in_period
        percent = round((total / possible) * 100) if possible else 0
        self.analytics_title.configure(text=title)
        self.analytics_stat.configure(text=f"{total} check-ins   ·   {percent}% of your planned habit days")

        canvas = self.analytics_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 420)
        height = max(canvas.winfo_height(), 90)
        left, right, top, bottom = 12, 10, 8, 20
        chart_width = width - left - right
        chart_height = height - top - bottom
        baseline = height - bottom
        max_count = max(max(counts, default=0), 1)
        highlighted_index = self.today.month - 1 if self.period == "year" else len(counts) - 1
        slot = chart_width / max(len(counts), 1)
        bar_width = min(26 if self.period != "month" else 12, max(3, slot * 0.58))

        canvas.create_line(left, baseline, width - right, baseline, fill="#d9d8cc", width=1)
        for index, count in enumerate(counts):
            center = left + slot * index + slot / 2
            bar_height = (count / max_count) * max(chart_height - 5, 1)
            if count:
                canvas.create_rectangle(center - bar_width / 2, baseline - bar_height, center + bar_width / 2, baseline, fill=GREEN if index == highlighted_index else "#9db79a", outline="")
            label = labels[index]
            if label:
                canvas.create_text(center, height - 8, text=label, fill="#747e75", font=("Segoe UI", 7))


if __name__ == "__main__":
    root = tk.Tk()
    app = DaymarkApp(root)
    root.mainloop()
