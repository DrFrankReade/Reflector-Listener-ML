"""Layout view methods for the application controller."""

from __future__ import annotations

import time
from typing import Any
import tkinter as tk
from tkinter import ttk
from reflector_listener.session import ConnectionState
from reflector_listener.rsms1 import CROP_OPTIONS, PICTURE_QUALITY_OPTIONS, PICTURE_SIZE_OPTIONS
from .tooltip import ToolTip
from .timeline import MessageTimeline
from . import nihon_theme as nihon


class LayoutMixin:
    """UI concern shared by ListenerApp; all methods run on the Tk thread."""

    def _build_link_fields(self, connection: ttk.Frame) -> None:
        ttk.Label(connection, text="REFLECTOR").grid(row=0, column=2, sticky="w")
        self.reflector_combo = ttk.Combobox(
            connection, width=12, textvariable=self.reflector_var, values=self._reflector_names,
        )
        self.reflector_combo.grid(row=1, column=2, padx=(0, 12), sticky="ew")
        self.reflector_combo.bind("<<ComboboxSelected>>", self._on_reflector_selected)
        self.reflector_combo.bind("<FocusOut>", self._on_reflector_focus_out)

        ttk.Label(connection, text="MODULE").grid(
            row=0, column=3, sticky="w", padx=(0, 12))
        self.module_combo = ttk.Combobox(
            connection, width=5, state="readonly", textvariable=self.module_var,
            values=tuple("ABCDEFGHIJKLMNOPQRSTUVWXYZ"),
        )
        self.module_combo.grid(row=1, column=3, padx=(0, 12), sticky="ew")
        self.module_combo.bind("<<ComboboxSelected>>", self._refresh_endpoint_label)

        ttk.Label(connection, text="HOST / IPv4").grid(row=0, column=4, sticky="w")
        self.host_entry = ttk.Entry(connection, textvariable=self.host_var, width=16)
        self.host_entry.grid(row=1, column=4, padx=(0, 12), sticky="w")

    def _bind_ptt(self) -> None:
        self.ptt_button.bind("<ButtonPress-1>", self._ptt_press)
        self.ptt_button.bind("<ButtonRelease-1>", self._ptt_release)
        self.root.bind_all("<ButtonRelease-1>", self._ptt_release, add="+")

    def _build_activity_tabs(self, outer: ttk.Frame, *, row: int) -> None:
        notebook = ttk.Notebook(outer, style="Nihon.TNotebook")
        notebook.grid(row=row, column=0, sticky="nsew")
        notebook.enable_traversal()
        messages_tab = tk.Frame(notebook, background=nihon.CANVAS)
        log_frame = ttk.Frame(notebook, padding=8)
        notebook.add(messages_tab, text="MESSAGES")
        notebook.add(log_frame, text="STREAM INFO")
        self._build_messages_tab(messages_tab)

        log_frame.rowconfigure(0, weight=1)
        log_frame.columnconfigure(0, weight=1)
        self.log = tk.Text(
            log_frame, wrap="word", state="disabled", height=18, font=("Consolas", 10),
            background=nihon.CANVAS, foreground=nihon.TEXT, relief="flat",
            borderwidth=0, padx=12, pady=8,
        )
        self.log.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.log.configure(yscrollcommand=scrollbar.set)
        for tag, color in (
            ("stream_start", nihon.RX), ("stream_recovery", nihon.AMBER), ("error", nihon.TX_TEXT),
            ("warning", nihon.AMBER), ("state", nihon.ACCENT), ("decoder", "#c9b8f9"),
            ("network", nihon.SECONDARY),
        ):
            self.log.tag_configure(tag, foreground=color)

    def _add_control_tips(self) -> None:
        ToolTip(self.reflector_combo, "Choose or enter the reflector to connect to.")
        ToolTip(self.module_combo, "Choose the module on the selected reflector.")
        ToolTip(self.host_entry, "Reflector hostname or IPv4 address; filled from the directory when available.")
        ToolTip(self.connect_button, "Connect using the call sign and station module saved in Settings.")
        ToolTip(self.disconnect_button, "Disconnect from the reflector.")
        ToolTip(self.gain_scale, "Adjust live reception and replay volume.")
        ToolTip(self.ptt_button, "Hold to transmit microphone audio. Release to stop.")


    def _build_messages_tab(self, parent: tk.Frame) -> None:
        parent.rowconfigure(0, weight=1)
        parent.columnconfigure(0, weight=1)

        canvas_color = nihon.CANVAS
        composer_color = nihon.SURFACE
        border_color = nihon.DIVIDER
        timeline = tk.Frame(parent, background=canvas_color)
        timeline.grid(row=0, column=0, sticky="nsew")
        timeline.rowconfigure(0, weight=1)
        timeline.columnconfigure(0, weight=1)
        self.chat_canvas = MessageTimeline(
            timeline,
            background=canvas_color,
            highlightthickness=0,
            borderwidth=0,
        )
        chat_scroll = ttk.Scrollbar(
            timeline, orient="vertical", command=self.chat_canvas.yview
        )
        self.chat_canvas.set_scrollbar(chat_scroll.set)
        self.chat_canvas.grid(row=0, column=0, sticky="nsew")
        chat_scroll.grid(row=0, column=1, sticky="ns")
        self.chat_body = self.chat_canvas
        self.chat_canvas.bind("<MouseWheel>", self._on_chat_mousewheel)
        self.chat_canvas.bind(
            "<Enter>",
            lambda _e: self.chat_canvas.bind_all("<MouseWheel>", self._on_chat_mousewheel),
        )
        self.chat_canvas.bind(
            "<Leave>",
            lambda _e: self.chat_canvas.unbind_all("<MouseWheel>"),
        )

        welcome = tk.Frame(self.chat_body, background=canvas_color, padx=24, pady=28)
        self._empty_timeline_row = welcome
        welcome.place(x=0, y=0)
        welcome.bind("<MouseWheel>", self._on_chat_mousewheel)
        w_title = tk.Label(
            welcome,
            text="NO MESSAGES YET",
            background=canvas_color,
            foreground=nihon.TEXT,
            font=nihon.KEY_FONT,
        )
        w_title.pack(anchor="w")
        w_title.bind("<MouseWheel>", self._on_chat_mousewheel)
        w_sub = tk.Label(
            welcome,
            text="Voice, text, and pictures appear here as they arrive.",
            background=canvas_color,
            foreground=nihon.SECONDARY,
            font=("Segoe UI", 10),
        )
        w_sub.pack(pady=(4, 0), anchor="w")
        w_sub.bind("<MouseWheel>", self._on_chat_mousewheel)

        composer = tk.Frame(
            parent,
            background=composer_color,
            highlightbackground=border_color,
            highlightthickness=1,
            padx=12,
            pady=10,
        )
        composer.grid(row=1, column=0, sticky="ew")
        composer.columnconfigure(0, weight=1)

        # Collapsible picture controls section (Req 14)
        self.picture_section_frame = tk.Frame(composer, background=composer_color)
        self.picture_section_frame.grid(row=0, column=0, sticky="ew")
        self.picture_section_frame.columnconfigure(7, weight=1)

        ttk.Label(self.picture_section_frame, text="Size").grid(row=0, column=2, padx=(0, 4))
        self.picture_size_combo = ttk.Combobox(
            self.picture_section_frame,
            width=9,
            state="readonly",
            values=PICTURE_SIZE_OPTIONS,
            textvariable=self.picture_size_var,
        )
        self.picture_size_combo.grid(row=0, column=3, padx=(0, 10))
        ttk.Label(self.picture_section_frame, text="Quality").grid(row=0, column=4, padx=(0, 4))
        self.picture_quality_combo = ttk.Combobox(
            self.picture_section_frame,
            width=5,
            state="readonly",
            values=PICTURE_QUALITY_OPTIONS,
            textvariable=self.picture_quality_var,
        )
        self.picture_quality_combo.grid(row=0, column=5, padx=(0, 10))
        ttk.Label(self.picture_section_frame, text="Crop").grid(row=0, column=6, padx=(0, 4))
        self.picture_crop_combo = ttk.Combobox(
            self.picture_section_frame,
            state="readonly",
            values=CROP_OPTIONS,
            textvariable=self.picture_crop_var,
        )
        self.picture_crop_combo.grid(row=0, column=7, padx=(0, 10), sticky="ew")
        ttk.Label(self.picture_section_frame, text="Picture #").grid(row=0, column=8, padx=(0, 4))
        self.picture_number_spin = ttk.Spinbox(
            self.picture_section_frame,
            from_=0,
            to=255,
            width=5,
            textvariable=self.picture_number_var,
        )
        self.picture_number_spin.grid(row=0, column=9)
        for combo in (
            self.picture_size_combo,
            self.picture_quality_combo,
            self.picture_crop_combo,
        ):
            combo.bind("<<ComboboxSelected>>", self._refresh_picture_preview)

        picture_row = tk.Frame(self.picture_section_frame, background=composer_color)
        picture_row.grid(row=1, column=0, columnspan=10, pady=(9, 7), sticky="ew")
        picture_row.columnconfigure(1, weight=1)
        self.choose_picture_button = ttk.Button(
            picture_row, text="Choose picture", command=self._choose_picture
        )
        self.choose_picture_button.grid(row=0, column=0, padx=(0, 8))
        tk.Label(
            picture_row,
            textvariable=self.picture_path_var,
            background=composer_color,
            foreground=nihon.SECONDARY,
            anchor="w",
        ).grid(row=0, column=1, padx=(0, 10), sticky="w")

        self.picture_preview_frame = tk.Frame(
            self.picture_section_frame,
            background=canvas_color,
            highlightbackground=border_color,
            highlightthickness=1,
            padx=8,
            pady=8,
        )
        self.picture_preview_frame.grid(
            row=2, column=0, columnspan=10, pady=(0, 8), sticky="ew"
        )
        self.picture_preview_frame.columnconfigure(1, weight=1)
        self.picture_preview_label = tk.Label(
            self.picture_preview_frame,
            background=canvas_color,
            borderwidth=0,
        )
        self.picture_preview_label.grid(row=0, column=0, padx=(0, 10))
        self.picture_preview_details = tk.Label(
            self.picture_preview_frame,
            text="",
            background=canvas_color,
            foreground=nihon.SECONDARY,
            justify="left",
            anchor="w",
            font=("Segoe UI", 9),
        )
        self.picture_preview_details.grid(row=0, column=1, sticky="ew")
        self.picture_preview_frame.grid_remove()

        # Hidden by default (Req 14)
        self.picture_section_frame.grid_remove()

        # Modern message row with Add Photo toggle, entry with context menu, counter, and Send/Cancel
        message_row = tk.Frame(composer, background=composer_color)
        message_row.grid(row=1, column=0, pady=(4, 0), sticky="ew")
        message_row.columnconfigure(3, weight=1)
        self._build_message_destination(message_row, 0, composer_color)
        self.add_photo_btn = ttk.Button(message_row, text="PICTURE", command=self._toggle_picture_controls)
        self.add_photo_btn.grid(row=0, column=2, padx=(0, 6))
        ToolTip(self.add_photo_btn, "Attach picture / Photo controls")

        self.message_entry = ttk.Entry(
            message_row,
            textvariable=self.message_var,
            font=("Segoe UI Emoji", 11),
        )
        self.message_entry.grid(row=0, column=3, padx=(0, 6), sticky="ew")
        self.message_entry.bind("<Return>", self._send_from_key)

        entry_menu = tk.Menu(self.root, tearoff=0)
        entry_menu.add_command(
            label="Cut",
            command=lambda: self.message_entry.event_generate("<<Cut>>"),
        )
        entry_menu.add_command(
            label="Copy",
            command=lambda: self.message_entry.event_generate("<<Copy>>"),
        )
        entry_menu.add_command(
            label="Paste",
            command=lambda: self.message_entry.event_generate("<<Paste>>"),
        )
        entry_menu.add_separator()
        entry_menu.add_command(
            label="Select All",
            command=lambda: self.message_entry.select_range(0, "end"),
        )
        self.message_entry.bind("<Button-3>", lambda e: entry_menu.tk_popup(e.x_root, e.y_root))
        self._pending_high_surrogate: str | None = None
        self.message_entry.bind("<KeyPress>", self._on_entry_keypress, add="+")
        self._setup_windows_emoji_input()

        self.char_counter_label = tk.Label(
            message_row,
            text="0/128",
            font=nihon.MONO,
            foreground=nihon.SECONDARY,
            background=composer_color,
            width=6,
            anchor="e",
        )
        self.char_counter_label.grid(row=0, column=4, padx=(0, 8))

        self.send_button = ttk.Button(
            message_row,
            text="SEND", style="Nihon.Send.TButton", width=8,
            command=self._on_send,
            state="disabled",
        )
        self.send_button.grid(row=0, column=5)

        self.cancel_button = ttk.Button(message_row, text="CANCEL", width=8, command=self._cancel_send)
        self.cancel_button.grid(row=0, column=5)
        self.cancel_button.grid_remove()

    def _build_message_destination(self, parent: tk.Frame, column: int, background: str) -> None:
        tk.Label(parent, text="TO", background=background,
                 foreground=nihon.SECONDARY,
                 font=nihon.SMALL_FONT).grid(
                     row=0, column=column, padx=(0, 5), sticky="w")
        self.chat_destination_entry = ttk.Entry(parent, width=10, textvariable=self.chat_destination_var)
        self.chat_destination_entry.grid(row=0, column=column + 1, padx=(0, 12), sticky="w")
        self.chat_destination_entry.configure(font=nihon.MONO)
        ToolTip(self.chat_destination_entry, "Destination call sign for text and pictures.")


    def _update_gain_label(self) -> None:
        if hasattr(self, "gain_label"):
            self.gain_label.configure(text=f"{self.gain_var.get():.1f}×")


    def _scroll_chat_to_end(self) -> None:
        self.chat_canvas.update_idletasks()
        self.chat_canvas.yview_moveto(1.0)


    def _on_chat_mousewheel(self, event: tk.Event[Any]) -> str:
        if hasattr(event, "delta") and event.delta:
            self.chat_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        return "break"


    def _toggle_picture_controls(self) -> None:
        self._picture_controls_visible = not self._picture_controls_visible
        if self._picture_controls_visible:
            self.picture_section_frame.grid()
        else:
            self.picture_section_frame.grid_remove()
        self.add_photo_btn.configure(style="Nihon.Active.TButton" if self._picture_controls_visible else "TButton")

    def _set_rxtx_listening(self, last_call: str | None = None, mode: str | None = None,
                            details: str | None = None, when: str | None = None) -> None:
        if last_call:
            self._last_call_summary = f"Last Call {last_call.strip().upper()} {when or time.strftime('%H:%M:%S')}"
        self._status_activity = "Listening"
        self._render_status()

    def _set_rxtx_receiving(self, callsign: str, mode: str, details: str | int = "") -> None:
        self._status_activity = f"Receiving {(callsign or 'Unknown').strip().upper()}"
        self._render_status()

    def _set_rxtx_transmitting(self, callsign: str, mode: str, details: str | int = "") -> None:
        self._status_activity = f"Transmitting {(callsign or 'MYCALL').strip().upper()}"
        self._render_status()

    def _update_status_banner(self, state: ConnectionState, message: str = "") -> None:
        self._status_connection_state = state
        self._status_message = message
        if state is not ConnectionState.LINKED:
            self._status_activity = "Listening"
        self._render_status()

    def _set_status_error(self, message: str) -> None:
        self._update_status_banner(ConnectionState.ERROR, message)


    def _set_controls_for_state(self, state: ConnectionState) -> None:
        active = state in {
            ConnectionState.CONNECTING,
            ConnectionState.LINKED,
            ConnectionState.STOPPING,
        }
        self.connect_button.configure(state="disabled" if active else "normal")
        self.disconnect_button.configure(state="normal" if active else "disabled")
        entry_state = "disabled" if active else "normal"
        self.reflector_combo.configure(state=entry_state)
        self.host_entry.configure(state=entry_state)
        self.module_combo.configure(state="disabled" if active else "readonly")
        self._update_status_banner(state)
        self._set_app_send_active(self._app_send_active)
        if state is not ConnectionState.LINKED:
            self.microphone.stop()
            self._ptt_held = False
            self._ptt_timed_out = False
            self.ptt_button.configure(text="Hold to Talk (PTT)")

