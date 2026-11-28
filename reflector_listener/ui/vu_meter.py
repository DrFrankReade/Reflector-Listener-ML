"""Small segmented audio meter; all updates are made on the Tk thread."""
import math
import tkinter as tk

from . import nihon_theme as nihon


class NihonAudioMeter(tk.Canvas):
    """Segmented −60 to 0 dBFS readout for the existing normalized audio level."""

    def __init__(self, parent):
        super().__init__(parent, height=36, width=200, background=nihon.CANVAS,
                         highlightthickness=1, highlightbackground=nihon.DIVIDER)
        self.level = 0.0
        self._last_draw = None
        self.bind("<Configure>", lambda _event: self._draw())

    def set_level(self, level: float) -> None:
        try:
            value = float(level)
        except (ValueError, TypeError):
            value = 0.0
        self.level = max(0.0, min(1.0, value)) if math.isfinite(value) else 0.0
        self._draw()

    @staticmethod
    def fraction(level: float) -> float:
        return max(0.0, min(1.0, (20 * math.log10(max(level, 1e-9)) + 60) / 60))

    def _draw(self):
        width, height = self.winfo_width(), self.winfo_height()
        left, right = 18, width - 15
        if right <= left or height < 25:
            return
        count = max(1, min(112, (right - left) // 5))
        lit = round(self.fraction(self.level) * count)
        if (width, height, lit) == self._last_draw:
            return
        self._last_draw = (width, height, lit)
        self.delete("bar")

        step = (right - left) / count
        for index in range(count):
            x = left + index * step
            db = -60 + 60 * (index + 1) / count
            color = nihon.TX if db >= -3 else nihon.AMBER if db >= -12 else nihon.ACCENT
            self.create_rectangle(x, 6, x + max(1, step - 2), height - 18,
                                  fill=color if index < lit else nihon.PANEL, outline="", tags="bar")

        for db in range(-60, 1, 12):
            x = left + (right - left) * (db + 60) / 60
            self.create_line(x, height - 17, x, height - 14, fill=nihon.BORDER, tags="bar")
            self.create_text(x, height - 8, text=str(db), font=("Consolas", 8),
                             fill=nihon.SECONDARY, tags="bar")
