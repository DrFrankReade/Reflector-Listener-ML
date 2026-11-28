"""Alternate operating dashboard for the D-STAR desktop client."""

import time
import tkinter as tk
from tkinter import ttk

from reflector_listener.protocols import parse_target
from reflector_listener.session import ConnectionState
from . import nihon_theme as theme
from .favorites import Favorites
from .tooltip import ToolTip
from .vu_meter import NihonAudioMeter


class NihonLayoutMixin:
    def _configure_window(self) -> None:
        self.root.title("Reflector Listener")
        self.root.geometry("1080x780")
        self.root.minsize(820, 620)
        self.root.configure(background=theme.CANVAS)
        theme.apply(self.root)
        theme.use_native_caption(self.root)

    def _build_ui(self) -> None:
        outer = tk.Frame(self.root, background=theme.CANVAS, padx=16, pady=14)
        outer.grid(row=0, column=0, sticky="nsew")
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(2, weight=1)

        dashboard = tk.Frame(outer, background=theme.SURFACE, highlightthickness=1,
                             highlightbackground=theme.DIVIDER)
        dashboard.grid(row=0, column=0, sticky="ew")
        dashboard.columnconfigure(0, weight=1)
        self._build_status_strip(dashboard)

        fields = self._build_routing_panel(dashboard)
        self._build_audio_strip(outer)
        self._build_activity_tabs(outer, row=2)
        self.favorites = Favorites(self, fields, self._settings.get("favorites"))
        self.favorites.menu.configure(postcommand=self._ptt_release)
        self.favorites.star.grid_configure(padx=0, sticky="ew")
        self._build_softkeys(outer)
        self._add_control_tips()
        self._render_status()

    def _build_status_strip(self, parent) -> None:
        strip = tk.Frame(parent, background=theme.PANEL, padx=12, pady=6)
        strip.grid(row=0, column=0, sticky="ew")
        strip.columnconfigure(2, weight=1)
        self._rf_badge = ttk.Label(strip, text="STBY", style="Nihon.STBY.TLabel", width=6)
        self._rf_badge.grid(row=0, column=0, padx=(0, 6), sticky="ns")
        ttk.Label(strip, text="DV", width=4, style="Nihon.DV.TLabel").grid(
            row=0, column=1, padx=(0, 10), sticky="ns")
        self.status_banner = tk.Label(strip, background=theme.PANEL, foreground=theme.TEXT,
                                      anchor="w", justify="left", width=1, font=theme.UI_FONT)
        self.status_banner.grid(row=0, column=2, sticky="ew")
        self.status_banner.bind("<Configure>", lambda event: self.status_banner.configure(
            wraplength=max(80, event.width - 6)))
        self._last_call_label = tk.Label(strip, background=theme.PANEL, foreground=theme.SECONDARY,
                                         font=theme.MONO, anchor="e")
        self._last_call_label.grid(row=0, column=3, padx=10, sticky="e")
        tk.Label(strip, text="LOCAL", background=theme.PANEL, foreground=theme.SECONDARY,
                 font=theme.SMALL_FONT).grid(row=0, column=4, padx=(8, 5), sticky="e")
        clock = tk.Label(strip, width=8, background=theme.PANEL, foreground=theme.TEXT, font=theme.MONO)
        clock.grid(row=0, column=5, sticky="e")

        def tick():
            nonlocal timer
            clock.configure(text=time.strftime("%H:%M:%S"))
            timer = self.root.after(1000, tick)

        timer = None
        tick()
        clock.bind("<Destroy>", lambda _event: self.root.after_cancel(timer), add="+")

    def _build_routing_panel(self, parent) -> ttk.Frame:
        routing = tk.Frame(parent, background=theme.SURFACE, padx=12, pady=12)
        routing.grid(row=1, column=0, sticky="ew")
        routing.columnconfigure(2, weight=1)

        block = tk.Frame(routing, background=theme.CANVAS, highlightthickness=1,
                         highlightbackground=theme.BORDER)
        block.grid(row=0, column=0, sticky="nsew")
        block.columnconfigure(1, weight=1, minsize=234)
        block.rowconfigure(0, weight=1)
        block.rowconfigure(2, weight=1)

        tk.Label(block, text="TO", width=6, background=theme.PANEL,
                 foreground=theme.TEXT, font=theme.KEY_FONT).grid(row=0, column=0, sticky="nsew")
        tk.Label(block, text="FROM", width=6, background=theme.ACCENT,
                 foreground=theme.INK, font=theme.KEY_FONT).grid(row=2, column=0, sticky="nsew")
        tk.Frame(block, background=theme.DIVIDER, height=1).grid(row=1, column=0, columnspan=2, sticky="ew")
        target = tk.Label(block, background=theme.CANVAS, foreground=theme.TEXT,
                          font=("Consolas", 23, "bold"), padx=12, anchor="w")
        target.grid(row=0, column=1, sticky="ew")
        station = tk.Label(block, background=theme.CANVAS, foreground=theme.TEXT,
                           font=("Consolas", 14), padx=12, anchor="w")
        station.grid(row=2, column=1, sticky="ew")

        def update_route(*_args):
            try:
                route = parse_target(self.reflector_var.get(), self.module_var.get())
                target.configure(text=f"{route.name} {route.module}")
            except ValueError:
                target.configure(text="—")
            call = self.callsign_var.get().strip().upper()
            local_module = self.local_module_var.get().strip().upper()
            station.configure(text=f"{call} {local_module}" if call else "Set call sign in Settings")

        for variable in (self.reflector_var, self.module_var, self.callsign_var, self.local_module_var):
            variable.trace_add("write", update_route)
        update_route()

        fields = ttk.Frame(routing)
        fields.grid(row=0, column=2, padx=(18, 0), sticky="ew")
        fields.columnconfigure(4, weight=1)
        self._build_link_fields(fields)
        self.reflector_combo.configure(font=theme.MONO, width=10)
        self.module_combo.configure(font=theme.MONO, width=4)
        self.host_entry.configure(font=theme.MONO)
        self.host_entry.grid_configure(sticky="ew")
        endpoint = tk.Label(fields, background=theme.SURFACE, foreground=theme.SECONDARY,
                            font=theme.MONO, anchor="w", width=1)
        endpoint.grid(row=2, column=2, columnspan=3, pady=(4, 0), sticky="ew")
        tip = ToolTip(endpoint, "")
        tip.suffix = self.endpoint_var.get
        self.endpoint_var.trace_add("write", lambda *_: endpoint.configure(
            text=self.endpoint_var.get().split(" • ", 1)[0]))
        return fields

    def _build_audio_strip(self, outer) -> None:
        strip = ttk.Frame(outer, padding=(12, 4))
        strip.grid(row=1, column=0, pady=(6, 8), sticky="ew")
        strip.columnconfigure(4, weight=1)
        ttk.Label(strip, text="AUDIO GAIN", font=theme.SMALL_FONT).grid(row=0, column=0, padx=(0, 8))
        self.gain_scale = ttk.Scale(strip, from_=0.0, to=6.0, variable=self.gain_var,
                                    command=self._on_gain, length=138, takefocus=True)
        self.gain_scale.grid(row=0, column=1, sticky="ew")
        self.gain_label = ttk.Label(strip, width=5, anchor="e", font=theme.MONO)
        self.gain_label.grid(row=0, column=2, padx=(4, 14))
        ttk.Label(strip, text="AUDIO LEVEL", font=theme.SMALL_FONT).grid(row=0, column=3, padx=(0, 6))
        self.output_meter = NihonAudioMeter(strip)
        self.output_meter.grid(row=0, column=4, sticky="ew")
        ttk.Label(strip, text="dBFS", font=theme.MONO).grid(row=0, column=5, padx=(4, 0))
        ToolTip(self.output_meter, "Live receive or replay audio level. During PTT, shows your microphone level.")

        def step_gain(step):
            self.gain_scale.set(round(self.gain_var.get() + 0.1 * step, 1))
            return "break"

        self.gain_scale.bind("<Left>", lambda _e: step_gain(-1))
        self.gain_scale.bind("<Right>", lambda _e: step_gain(1))
        self.gain_scale.bind("<MouseWheel>", lambda event: step_gain(1 if event.delta > 0 else -1))
        self._update_gain_label()

    def _build_softkeys(self, outer) -> None:
        row = ttk.Frame(outer, padding=(8, 7))
        row.grid(row=3, column=0, pady=(8, 0), sticky="ew")
        for column in range(4):
            row.columnconfigure(column, weight=1, uniform="softkey")
        row.columnconfigure(4, weight=1)

        self.connect_button = ttk.Button(row, text="CONNECT", command=self._connect, style="Nihon.Soft.TButton")
        self.disconnect_button = ttk.Button(row, text="DISCONNECT", command=self._disconnect,
                                            style="Nihon.Soft.TButton", state="disabled")
        favorites = ttk.Menubutton(row, text="FAVORITES", menu=self.favorites.menu,
                                  direction="above", style="Nihon.Soft.TMenubutton")
        favorites.bind("<Return>", lambda _e: favorites.event_generate("<<Invoke>>"))
        settings = ttk.Button(row, text="SETTINGS", command=self._open_settings, style="Nihon.Soft.TButton")
        self.ptt_button = ttk.Button(row, text="Hold to Talk (PTT)", width=29,
                                     style="Nihon.Ptt.TButton", state="disabled")
        for column, button in enumerate((self.connect_button, self.disconnect_button, favorites, settings, self.ptt_button)):
            button.grid(row=0, column=column, padx=(0, 6) if column < 4 else 0, sticky="ew")
        self.root.bind("<Alt-a>", lambda _e: favorites.event_generate("<<Invoke>>"))
        self.root.bind("<Control-comma>", lambda _e: self._open_settings())
        self._bind_ptt()

    def _render_status(self) -> None:
        if not hasattr(self, "status_banner"):
            return
        state = getattr(self, "_status_connection_state", ConnectionState.DISCONNECTED)
        code, text = "STBY", "Not linked"
        if state is ConnectionState.LINKED:
            activity = getattr(self, "_status_activity", "Listening")
            text = activity
            if activity.startswith("Transmitting "):
                code = "TX"
            elif activity.startswith("Receiving "):
                code = "RX"
            else:
                code = "LINK"
        elif state is ConnectionState.CONNECTING:
            code, text = "WAIT", "Connecting…"
        elif state is ConnectionState.STOPPING:
            code, text = "WAIT", "Disconnecting…"
        elif state is ConnectionState.ERROR:
            code, text = "ERR", getattr(self, "_status_message", "") or "Connection error"

        self._rf_badge.configure(text=code, style=f"Nihon.{code}.TLabel")
        self.status_banner.configure(text=text)
        self._last_call_label.configure(text=(getattr(self, "_last_call_summary", None) or "") if state is ConnectionState.LINKED else "")
        keyed = code == "TX" and getattr(self, "_ptt_held", False)
        self.ptt_button.configure(style="Nihon.Keyed.TButton" if keyed else "Nihon.Ptt.TButton")
