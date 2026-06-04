import tkinter as tk
from tkinter import ttk, messagebox, font
import sqlite3
import calendar
from datetime import datetime, date
import os

# ─────────────────────────────────────────────
#  DATABASE SETUP
# ─────────────────────────────────────────────
DB_FILE = "reminders.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            date     TEXT NOT NULL,
            title    TEXT NOT NULL,
            note     TEXT,
            time     TEXT
        )
    """)
    conn.commit()
    conn.close()

def get_reminders(date_str):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("SELECT id, title, note, time FROM reminders WHERE date=? ORDER BY time", (date_str,))
    rows = c.fetchall()
    conn.close()
    return rows

def add_reminder(date_str, title, note, time_str):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("INSERT INTO reminders (date, title, note, time) VALUES (?,?,?,?)",
              (date_str, title, note, time_str))
    conn.commit()
    conn.close()

def delete_reminder(rid):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("DELETE FROM reminders WHERE id=?", (rid,))
    conn.commit()
    conn.close()

def get_dates_with_reminders(year, month):
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    prefix = f"{year}-{month:02d}"
    c.execute("SELECT DISTINCT date FROM reminders WHERE date LIKE ?", (f"{prefix}%",))
    rows = {int(r[0].split("-")[2]) for r in c.fetchall()}
    conn.close()
    return rows

# ─────────────────────────────────────────────
#  COLOUR PALETTE
# ─────────────────────────────────────────────
BG        = "#0f1117"
PANEL     = "#1a1d27"
CARD      = "#22263a"
ACCENT    = "#6c63ff"
ACCENT2   = "#ff6584"
TEXT      = "#e8eaf6"
TEXT_DIM  = "#7c7f9e"
TODAY_BG  = "#6c63ff"
TODAY_FG  = "#ffffff"
HAS_REM   = "#ff6584"
HOVER     = "#2e3250"
BORDER    = "#2e3250"

DAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# ─────────────────────────────────────────────
#  MAIN APP
# ─────────────────────────────────────────────
class CalendarApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("📅 Calendar & Reminder App")
        self.geometry("1000x680")
        self.minsize(900, 620)
        self.configure(bg=BG)
        self.resizable(True, True)

        init_db()

        self.today      = date.today()
        self.cur_year   = self.today.year
        self.cur_month  = self.today.month
        self.selected   = None  # selected date string YYYY-MM-DD

        self._build_fonts()
        self._build_ui()
        self._draw_calendar()

    # ── fonts ──────────────────────────────────
    def _build_fonts(self):
        self.f_title   = font.Font(family="Segoe UI", size=20, weight="bold")
        self.f_header  = font.Font(family="Segoe UI", size=12, weight="bold")
        self.f_day_lbl = font.Font(family="Segoe UI", size=9,  weight="bold")
        self.f_num     = font.Font(family="Segoe UI", size=13, weight="bold")
        self.f_body    = font.Font(family="Segoe UI", size=11)
        self.f_small   = font.Font(family="Segoe UI", size=9)
        self.f_btn     = font.Font(family="Segoe UI", size=10, weight="bold")

    # ── layout ─────────────────────────────────
    def _build_ui(self):
        # ── top bar ──
        top = tk.Frame(self, bg=BG, pady=10)
        top.pack(fill="x", padx=20)

        tk.Label(top, text="📅  Calendar & Reminders",
                 font=self.f_title, bg=BG, fg=ACCENT).pack(side="left")

        date_str = self.today.strftime("%A, %d %B %Y")
        tk.Label(top, text=f"Today: {date_str}",
                 font=self.f_body, bg=BG, fg=TEXT_DIM).pack(side="right", padx=10)

        # ── main area ──
        main = tk.Frame(self, bg=BG)
        main.pack(fill="both", expand=True, padx=20, pady=(0,20))
        main.columnconfigure(0, weight=3)
        main.columnconfigure(1, weight=2)
        main.rowconfigure(0, weight=1)

        # ── left: calendar ──
        self.cal_frame = tk.Frame(main, bg=PANEL, bd=0, highlightthickness=1,
                                  highlightbackground=BORDER)
        self.cal_frame.grid(row=0, column=0, sticky="nsew", padx=(0,10))

        # ── right: reminders ──
        right = tk.Frame(main, bg=PANEL, bd=0, highlightthickness=1,
                         highlightbackground=BORDER)
        right.grid(row=0, column=1, sticky="nsew")
        self._build_reminder_panel(right)

    # ── reminder panel (right side) ──
    def _build_reminder_panel(self, parent):
        pad = dict(padx=16, pady=8)

        # heading
        hdr = tk.Frame(parent, bg=CARD)
        hdr.pack(fill="x")
        self.rem_title = tk.Label(hdr, text="Select a date",
                                  font=self.f_header, bg=CARD, fg=ACCENT, **pad)
        self.rem_title.pack(side="left")

        # add button
        add_btn = tk.Button(hdr, text="＋ Add", font=self.f_btn,
                            bg=ACCENT, fg="white", relief="flat",
                            padx=10, pady=4, cursor="hand2",
                            command=self._open_add_dialog)
        add_btn.pack(side="right", padx=12, pady=8)

        # list frame
        list_wrap = tk.Frame(parent, bg=PANEL)
        list_wrap.pack(fill="both", expand=True, padx=10, pady=8)

        scrollbar = ttk.Scrollbar(list_wrap)
        scrollbar.pack(side="right", fill="y")

        self.rem_listbox = tk.Listbox(list_wrap, bg=PANEL, fg=TEXT,
                                      font=self.f_body,
                                      selectbackground=ACCENT,
                                      selectforeground="white",
                                      relief="flat", bd=0,
                                      highlightthickness=0,
                                      yscrollcommand=scrollbar.set,
                                      activestyle="none")
        self.rem_listbox.pack(fill="both", expand=True)
        scrollbar.config(command=self.rem_listbox.yview)
        self.rem_listbox.bind("<Double-Button-1>", self._on_rem_double_click)

        # bottom buttons
        btn_row = tk.Frame(parent, bg=PANEL)
        btn_row.pack(fill="x", padx=10, pady=(0,10))

        tk.Button(btn_row, text="🗑 Delete Selected", font=self.f_btn,
                  bg=ACCENT2, fg="white", relief="flat",
                  padx=8, pady=4, cursor="hand2",
                  command=self._delete_selected).pack(side="left")

        tk.Button(btn_row, text="👁 View All", font=self.f_btn,
                  bg=CARD, fg=TEXT, relief="flat",
                  padx=8, pady=4, cursor="hand2",
                  command=self._view_all_reminders).pack(side="right")

        self.rem_ids = []  # parallel list of reminder IDs

    # ─────────────────────────────────────────
    #  CALENDAR DRAWING
    # ─────────────────────────────────────────
    def _draw_calendar(self):
        # clear
        for w in self.cal_frame.winfo_children():
            w.destroy()

        # nav header
        nav = tk.Frame(self.cal_frame, bg=CARD)
        nav.pack(fill="x")

        tk.Button(nav, text="◀", font=self.f_btn,
                  bg=CARD, fg=TEXT, relief="flat",
                  padx=12, pady=8, cursor="hand2",
                  command=self._prev_month).pack(side="left")

        month_name = calendar.month_name[self.cur_month]
        tk.Label(nav, text=f"{month_name}  {self.cur_year}",
                 font=self.f_header, bg=CARD, fg=TEXT,
                 width=20).pack(side="left", expand=True)

        tk.Button(nav, text="▶", font=self.f_btn,
                  bg=CARD, fg=TEXT, relief="flat",
                  padx=12, pady=8, cursor="hand2",
                  command=self._next_month).pack(side="right")

        # today jump
        tk.Button(nav, text="Today", font=self.f_small,
                  bg=ACCENT, fg="white", relief="flat",
                  padx=8, pady=4, cursor="hand2",
                  command=self._go_today).pack(side="right", padx=6)

        # day-name row
        day_row = tk.Frame(self.cal_frame, bg=PANEL)
        day_row.pack(fill="x", padx=4, pady=(4,0))
        for i, d in enumerate(DAY_NAMES):
            color = ACCENT2 if i >= 5 else TEXT_DIM
            tk.Label(day_row, text=d, font=self.f_day_lbl,
                     bg=PANEL, fg=color, width=5).grid(row=0, column=i, padx=2)

        # grid of days
        grid = tk.Frame(self.cal_frame, bg=PANEL)
        grid.pack(fill="both", expand=True, padx=4, pady=4)
        for c in range(7):
            grid.columnconfigure(c, weight=1)

        has_rem = get_dates_with_reminders(self.cur_year, self.cur_month)
        cal_weeks = calendar.monthcalendar(self.cur_year, self.cur_month)

        for r, week in enumerate(cal_weeks):
            grid.rowconfigure(r, weight=1)
            for c, day in enumerate(week):
                self._make_day_cell(grid, r, c, day, has_rem)

    def _make_day_cell(self, parent, row, col, day, has_rem):
        is_today     = (day == self.today.day and
                        self.cur_month == self.today.month and
                        self.cur_year  == self.today.year)
        date_str     = f"{self.cur_year}-{self.cur_month:02d}-{day:02d}" if day else ""
        is_selected  = (date_str == self.selected) if date_str else False
        is_weekend   = col >= 5
        has_reminder = day in has_rem

        if is_today:
            bg, fg = TODAY_BG, TODAY_FG
        elif is_selected:
            bg, fg = ACCENT, "white"
        else:
            bg = CARD if day else PANEL
            fg = ACCENT2 if is_weekend else TEXT

        cell = tk.Frame(parent, bg=bg, bd=0, cursor="hand2" if day else "")
        cell.grid(row=row, column=col, padx=2, pady=2, sticky="nsew")

        if day:
            lbl = tk.Label(cell, text=str(day), font=self.f_num,
                           bg=bg, fg=fg, pady=6)
            lbl.pack()

            if has_reminder:
                dot = tk.Label(cell, text="●", font=self.f_small,
                               bg=bg, fg=HAS_REM if not is_today else "white")
                dot.pack()

            # bind clicks
            for w in (cell, lbl):
                w.bind("<Button-1>", lambda e, d=date_str: self._select_date(d))
                w.bind("<Enter>",    lambda e, f=cell, ob=bg: f.configure(bg=HOVER if ob not in (TODAY_BG, ACCENT) else ob))
                w.bind("<Leave>",    lambda e, f=cell, ob=bg: f.configure(bg=ob))

    # ─────────────────────────────────────────
    #  NAVIGATION
    # ─────────────────────────────────────────
    def _prev_month(self):
        if self.cur_month == 1:
            self.cur_month, self.cur_year = 12, self.cur_year - 1
        else:
            self.cur_month -= 1
        self._draw_calendar()

    def _next_month(self):
        if self.cur_month == 12:
            self.cur_month, self.cur_year = 1, self.cur_year + 1
        else:
            self.cur_month += 1
        self._draw_calendar()

    def _go_today(self):
        self.cur_year  = self.today.year
        self.cur_month = self.today.month
        self.selected  = self.today.strftime("%Y-%m-%d")
        self._draw_calendar()
        self._load_reminders()

    # ─────────────────────────────────────────
    #  DATE SELECTION
    # ─────────────────────────────────────────
    def _select_date(self, date_str):
        self.selected = date_str
        self._draw_calendar()
        self._load_reminders()

    def _load_reminders(self):
        self.rem_listbox.delete(0, tk.END)
        self.rem_ids = []
        if not self.selected:
            return

        d = datetime.strptime(self.selected, "%Y-%m-%d")
        self.rem_title.config(text=d.strftime("%d %B %Y"))

        rows = get_reminders(self.selected)
        if not rows:
            self.rem_listbox.insert(tk.END, "  No reminders for this day.")
        for rid, title, note, time_str in rows:
            display = f"  🕐 {time_str or '-- '}   {title}"
            if note:
                display += f"  —  {note}"
            self.rem_listbox.insert(tk.END, display)
            self.rem_ids.append(rid)

    # ─────────────────────────────────────────
    #  ADD REMINDER DIALOG
    # ─────────────────────────────────────────
    def _open_add_dialog(self):
        if not self.selected:
            messagebox.showwarning("No date", "Please select a date first.")
            return

        dlg = tk.Toplevel(self)
        dlg.title("Add Reminder")
        dlg.geometry("420x320")
        dlg.configure(bg=PANEL)
        dlg.resizable(False, False)
        dlg.grab_set()

        d = datetime.strptime(self.selected, "%Y-%m-%d")
        tk.Label(dlg, text=f"New Reminder — {d.strftime('%d %B %Y')}",
                 font=self.f_header, bg=PANEL, fg=ACCENT,
                 pady=12).pack()

        form = tk.Frame(dlg, bg=PANEL)
        form.pack(fill="x", padx=20)

        def lbl(text): tk.Label(form, text=text, font=self.f_body,
                                bg=PANEL, fg=TEXT_DIM).pack(anchor="w", pady=(8,0))
        def entry():
            e = tk.Entry(form, font=self.f_body, bg=CARD, fg=TEXT,
                         insertbackground=TEXT, relief="flat",
                         highlightthickness=1, highlightbackground=BORDER)
            e.pack(fill="x", ipady=5)
            return e

        lbl("Title *")
        title_e = entry()

        lbl("Time  (e.g. 09:30 AM)")
        time_e = entry()

        lbl("Note  (optional)")
        note_e = entry()

        def save():
            t = title_e.get().strip()
            if not t:
                messagebox.showerror("Error", "Title is required.", parent=dlg)
                return
            add_reminder(self.selected, t, note_e.get().strip(), time_e.get().strip())
            dlg.destroy()
            self._load_reminders()
            self._draw_calendar()

        tk.Button(dlg, text="Save Reminder", font=self.f_btn,
                  bg=ACCENT, fg="white", relief="flat",
                  padx=14, pady=6, cursor="hand2",
                  command=save).pack(pady=16)

    # ─────────────────────────────────────────
    #  DELETE
    # ─────────────────────────────────────────
    def _delete_selected(self):
        idx = self.rem_listbox.curselection()
        if not idx:
            messagebox.showinfo("No selection", "Select a reminder to delete.")
            return
        i = idx[0]
        if i >= len(self.rem_ids):
            return
        if messagebox.askyesno("Delete?", "Delete this reminder?"):
            delete_reminder(self.rem_ids[i])
            self._load_reminders()
            self._draw_calendar()

    def _on_rem_double_click(self, event):
        self._delete_selected()

    # ─────────────────────────────────────────
    #  VIEW ALL REMINDERS
    # ─────────────────────────────────────────
    def _view_all_reminders(self):
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("SELECT date, title, time FROM reminders ORDER BY date, time")
        rows = c.fetchall()
        conn.close()

        dlg = tk.Toplevel(self)
        dlg.title("All Reminders")
        dlg.geometry("500x400")
        dlg.configure(bg=PANEL)
        dlg.grab_set()

        tk.Label(dlg, text="All Reminders", font=self.f_header,
                 bg=PANEL, fg=ACCENT, pady=12).pack()

        sb = ttk.Scrollbar(dlg)
        sb.pack(side="right", fill="y")
        lb = tk.Listbox(dlg, bg=CARD, fg=TEXT, font=self.f_body,
                        relief="flat", bd=0, highlightthickness=0,
                        yscrollcommand=sb.set)
        lb.pack(fill="both", expand=True, padx=12, pady=(0,12))
        sb.config(command=lb.yview)

        if not rows:
            lb.insert(tk.END, "  No reminders found.")
        for date_str, title, time_str in rows:
            lb.insert(tk.END, f"  📅 {date_str}   🕐 {time_str or '--'}   {title}")

        tk.Button(dlg, text="Close", font=self.f_btn,
                  bg=ACCENT2, fg="white", relief="flat",
                  padx=12, pady=4, cursor="hand2",
                  command=dlg.destroy).pack(pady=8)


# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
if __name__ == "__main__":
    app = CalendarApp()
    app.mainloop()
