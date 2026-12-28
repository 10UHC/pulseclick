"""Dark themed Tkinter interface."""

from __future__ import annotations

import ctypes
import os
import tkinter as tk
from pathlib import Path
from typing import Callable

from pulseclick import win32
from pulseclick.core import ClickEngine, Settings

BG = "#0f1115"
CARD = "#181b22"
FIELD = "#232732"
HOVER = "#2d3240"
TEXT = "#eceef2"
MUTED = "#8b91a0"
ACCENT = "#7c6cff"
ACCENT_HOVER = "#9083ff"
STOP = "#ff5d6c"
STOP_HOVER = "#ff7883"
GOOD = "#3ddc97"
FONT = "Segoe UI"

ICON_PATH = Path(__file__).resolve().parent.parent / "assets" / "icon.ico"
CONFIG_PATH = Path(os.environ.get("APPDATA", Path.home())) / "PulseClick" / "settings.json"


class Button(tk.Canvas):
    """A flat rounded button."""

    def __init__(self, master, text: str, command: Callable[[], None], scale: float,
                 width: int = 90, height: int = 32, fill: str = FIELD,
                 hover: str = HOVER, size: int = 10) -> None:
        super().__init__(master, width=int(width * scale), height=int(height * scale),
                         bg=master["bg"], highlightthickness=0, cursor="hand2", takefocus=1)
        self._w_px, self._h_px = int(width * scale), int(height * scale)
        self._radius = int(9 * scale)
        self._text, self._fill, self._hover = text, fill, hover
        self._font = (FONT, size, "bold")
        self._over = False
        self.command = command
        self.bind("<Enter>", lambda _e: self._set_over(True))
        self.bind("<Leave>", lambda _e: self._set_over(False))
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<Return>", lambda _e: self.command())
        self.bind("<space>", lambda _e: self.command())
        self.bind("<FocusIn>", lambda _e: self._draw())
        self.bind("<FocusOut>", lambda _e: self._draw())
        self._draw()

    def set(self, text: str | None = None, fill: str | None = None,
            hover: str | None = None) -> None:
        self._text = self._text if text is None else text
        self._fill = self._fill if fill is None else fill
        self._hover = self._hover if hover is None else hover
        self._draw()

    def _set_over(self, over: bool) -> None:
        self._over = over
        self._draw()

    def _release(self, event: tk.Event) -> None:
        if 0 <= event.x < self._w_px and 0 <= event.y < self._h_px:
            self.command()

    def _draw(self) -> None:
        self.delete("all")
        w, h, r = self._w_px - 1, self._h_px - 1, self._radius
        points = (r, 0, w - r, 0, w, 0, w, r, w, h - r, w, h, w - r, h,
                  r, h, 0, h, 0, h - r, 0, r, 0, 0)
        focused = self.focus_get() is self
        self.create_polygon(points, smooth=True, fill=self._hover if self._over else self._fill,
                            outline=TEXT if focused else "")
        self.create_text(self._w_px / 2, self._h_px / 2, text=self._text,
                         fill=TEXT, font=self._font)


class Segmented(tk.Frame):
    """Pick one of a few options."""

    def __init__(self, master, options: list[tuple[str, object]], value: object,
                 scale: float, width: int = 92,
                 on_change: Callable[[], None] | None = None) -> None:
        super().__init__(master, bg=master["bg"])
        self.value = value
        self._on_change = None
        self._buttons = {}
        for label, option in options:
            button = Button(self, label, lambda o=option: self.select(o), scale, width=width)
            button.pack(side="left", padx=(0, int(4 * scale)))
            self._buttons[option] = button
        self.select(value)
        self._on_change = on_change

    def select(self, value: object) -> None:
        self.value = value
        for option, button in self._buttons.items():
            active = option == value
            button.set(fill=ACCENT if active else FIELD, hover=ACCENT_HOVER if active else HOVER)
        if self._on_change:
            self._on_change()


class App:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.scale = root.winfo_fpixels("1i") / 96
        self.settings = Settings.load(CONFIG_PATH)
        if self.settings.hotkey not in win32.KEY_NAMES:
            self.settings.hotkey = Settings.hotkey
        self.engine = ClickEngine(win32.click)
        self.fields: dict[str, tk.StringVar] = {}
        self.capturing = False
        self.picking = False
        self._hotkey_was_down = False
        self._held: set[int] = set()
        self._was_running = False

        root.title("PulseClick")
        if ICON_PATH.exists():
            root.iconbitmap(default=str(ICON_PATH))
        root.configure(bg=BG)
        root.resizable(False, False)
        self._build()
        self._apply_topmost()
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.bind_all("<Button-1>", self._unfocus_entries, add="+")
        self._poll()

    # ---- layout ---------------------------------------------------------

    def px(self, value: float) -> int:
        return int(value * self.scale)

    def _card(self, title: str) -> tk.Frame:
        card = tk.Frame(self.body, bg=CARD, padx=self.px(16), pady=self.px(12))
        card.pack(fill="x", pady=(0, self.px(10)))
        tk.Label(card, text=title.upper(), bg=CARD, fg=MUTED,
                 font=(FONT, 8, "bold")).pack(anchor="w", pady=(0, self.px(8)))
        return card

    def _row(self, card: tk.Frame) -> tk.Frame:
        row = tk.Frame(card, bg=CARD)
        row.pack(fill="x", pady=self.px(3))
        return row

    def _label(self, master, text: str, **kwargs) -> tk.Label:
        options = {"bg": master["bg"], "fg": MUTED, "font": (FONT, 9), **kwargs}
        return tk.Label(master, text=text, **options)

    def _entry(self, master, name: str, width: int = 6) -> tk.Entry:
        var = tk.StringVar(value=str(getattr(self.settings, name)))
        self.fields[name] = var
        digits = self.root.register(
            lambda text: text.lstrip("-").isdigit() or text in ("", "-")
            if name in ("x", "y") else text == "" or (text.isdigit() and len(text) <= 7)
        )
        entry = tk.Entry(master, textvariable=var, width=width, justify="center",
                         bg=FIELD, fg=TEXT, insertbackground=TEXT, relief="flat",
                         font=(FONT, 11), highlightthickness=1,
                         highlightbackground=FIELD, highlightcolor=ACCENT,
                         validate="key", validatecommand=(digits, "%P"))
        var.trace_add("write", lambda *_: self._update_rate())
        return entry

    def _build(self) -> None:
        s = self.settings
        self.body = tk.Frame(self.root, bg=BG, padx=self.px(16), pady=self.px(14))
        self.body.pack()

        header = tk.Frame(self.body, bg=BG)
        header.pack(fill="x", pady=(0, self.px(12)))
        self._label(header, "PulseClick", fg=TEXT, font=(FONT, 18, "bold")).pack(side="left")
        self.status = self._label(header, "● Idle", font=(FONT, 10, "bold"))
        self.status.pack(side="right")

        card = self._card("Click interval")
        row = self._row(card)
        for column, (name, caption) in enumerate(
            (("hours", "hours"), ("minutes", "minutes"),
             ("seconds", "seconds"), ("milliseconds", "ms"))
        ):
            row.columnconfigure(column, weight=1, uniform="time")
            self._entry(row, name).grid(row=0, column=column, sticky="ew",
                                        padx=self.px(3), ipady=self.px(5))
            self._label(row, caption).grid(row=1, column=column)
        row = self._row(card)
        self._label(row, "Random offset ±").pack(side="left")
        self._entry(row, "jitter_ms").pack(side="left", padx=self.px(6), ipady=self.px(2))
        self._label(row, "ms").pack(side="left")
        self.rate = self._label(row, "", fg=ACCENT_HOVER, font=(FONT, 9, "bold"))
        self.rate.pack(side="right")

        card = self._card("Mouse")
        self.button_choice = Segmented(
            self._row(card), [("Left", "left"), ("Right", "right"), ("Middle", "middle")],
            s.button, self.scale, width=104)
        self.button_choice.pack()
        self.type_choice = Segmented(
            self._row(card), [("Single click", False), ("Double click", True)],
            s.double, self.scale, width=158)
        self.type_choice.pack()

        card = self._card("Repeat")
        row = self._row(card)
        self._label(row, "Stop after").pack(side="left")
        self._entry(row, "repeat", 8).pack(side="left", padx=self.px(6), ipady=self.px(2))
        self._label(row, "clicks   (0 = never)").pack(side="left")

        card = self._card("Position")
        row = self._row(card)
        self.position_choice = Segmented(
            row, [("At cursor", False), ("Fixed point", True)],
            s.fixed_position, self.scale, width=158)
        self.position_choice.pack()
        row = self._row(card)
        for name in ("x", "y"):
            self._label(row, name.upper()).pack(side="left")
            self._entry(row, name).pack(side="left", padx=self.px(6), ipady=self.px(3))
        self.pick_button = Button(row, "Pick point", self.pick_position, self.scale, width=110)
        self.pick_button.pack(side="right")

        card = self._card("Controls")
        row = self._row(card)
        self._label(row, "Start / stop hotkey").pack(side="left")
        self.hotkey_button = Button(row, win32.KEY_NAMES[s.hotkey], self.capture_hotkey,
                                    self.scale, width=110)
        self.hotkey_button.pack(side="right")
        row = self._row(card)
        self._label(row, "Keep window on top").pack(side="left")
        self.top_choice = Segmented(row, [("Off", False), ("On", True)],
                                    s.always_on_top, self.scale, width=52,
                                    on_change=self._apply_topmost)
        self.top_choice.pack(side="right")

        self.start_button = Button(self.body, "", self.toggle, self.scale, width=360,
                                   height=48, fill=ACCENT, hover=ACCENT_HOVER, size=12)
        self.start_button.pack(pady=(self.px(2), 0))
        self._refresh_run_state()
        self._update_rate()

    # ---- behaviour ------------------------------------------------------

    def _unfocus_entries(self, event: tk.Event) -> None:
        if not isinstance(event.widget, tk.Entry):
            self.root.focus_set()

    def _number(self, name: str) -> int:
        try:
            return int(self.fields[name].get())
        except ValueError:
            return 0

    def read_settings(self) -> Settings:
        s = self.settings
        for name in self.fields:
            setattr(s, name, self._number(name))
        s.button = self.button_choice.value
        s.double = self.type_choice.value
        s.fixed_position = self.position_choice.value
        s.always_on_top = self.top_choice.value
        return s

    def _update_rate(self) -> None:
        if not hasattr(self, "rate"):
            return
        time_fields = ("hours", "minutes", "seconds", "milliseconds")
        interval = Settings(**{n: self._number(n) for n in time_fields}).interval_ms
        per_second = 1000 / interval
        if per_second >= 1:
            self.rate.config(text=f"≈ {per_second:,.1f} per second")
        else:
            self.rate.config(text=f"≈ {per_second * 60:,.2f} per minute")

    def _apply_topmost(self) -> None:
        if hasattr(self, "top_choice"):
            self.root.attributes("-topmost", self.top_choice.value)

    def toggle(self) -> None:
        if self.picking or self.capturing:
            return
        if self.engine.running:
            self.engine.stop()
            self.engine.join(0.05)
        else:
            self.root.focus_set()
            self.engine.start(self.read_settings())
        self._refresh_run_state()

    def _refresh_run_state(self) -> None:
        running = self.engine.running
        key = win32.KEY_NAMES[self.settings.hotkey]
        self.start_button.set(
            text=f"{'Stop' if running else 'Start'}   ({key})",
            fill=STOP if running else ACCENT,
            hover=STOP_HOVER if running else ACCENT_HOVER)
        if running:
            self.status.config(text=f"● Running · {self.engine.count:,}", fg=GOOD)
        elif self.engine.error:
            self.status.config(text="● Click blocked by Windows", fg=STOP)
        else:
            done = f" · {self.engine.count:,} clicks" if self.engine.count else ""
            self.status.config(text=f"● Idle{done}", fg=MUTED)
        self._was_running = running

    def pick_position(self, remaining: int = 3) -> None:
        if remaining == 3 and (self.picking or self.engine.running):
            return
        self.picking = remaining > 0
        if remaining:
            self.pick_button.set(text=f"Hover… {remaining}")
            self.root.after(1000, self.pick_position, remaining - 1)
            return
        x, y = win32.cursor_position()
        self.fields["x"].set(str(x))
        self.fields["y"].set(str(y))
        self.position_choice.select(True)
        self.pick_button.set(text="Pick point")

    def capture_hotkey(self) -> None:
        if self.engine.running or self.picking:
            return
        self.capturing = True
        # Ignore keys already held, such as the Enter/Space that opened capture.
        self._held = {vk for vk in win32.KEY_NAMES if win32.key_down(vk)}
        self.hotkey_button.set(text="Press a key…")

    def _finish_capture(self, vk: int | None) -> None:
        if vk is not None:
            self.settings.hotkey = vk
        self.capturing = False
        self._hotkey_was_down = True  # wait for release before reacting
        self.hotkey_button.set(text=win32.KEY_NAMES[self.settings.hotkey])
        self._refresh_run_state()

    def _poll(self) -> None:
        """Watch the global hotkey and mirror the engine state."""
        if self.capturing:
            if win32.key_down(win32.VK_ESCAPE):
                self._finish_capture(None)
            else:
                down = {vk for vk in win32.KEY_NAMES if win32.key_down(vk)}
                new = down - self._held
                self._held &= down
                if new:
                    self._finish_capture(min(new))
        else:
            down = win32.key_down(self.settings.hotkey)
            if down and not self._hotkey_was_down:
                self.toggle()
            self._hotkey_was_down = down
            if self.engine.running or self._was_running:
                self._refresh_run_state()
        self.root.after(20, self._poll)

    def close(self) -> None:
        self.engine.stop()
        try:
            self.read_settings().save(CONFIG_PATH)
        except OSError:
            pass  # not being able to remember settings should not block exit
        self.root.destroy()


def _dark_title_bar(root: tk.Tk) -> None:
    root.update_idletasks()
    try:
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        value = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, 20, ctypes.byref(value), ctypes.sizeof(value))
    except OSError:
        pass  # older Windows keeps the light title bar


def run() -> None:
    win32.enable_dpi_awareness()
    win32.high_resolution_timer(True)
    try:
        root = tk.Tk()
        App(root)
        _dark_title_bar(root)
        root.mainloop()
    finally:
        win32.high_resolution_timer(False)
