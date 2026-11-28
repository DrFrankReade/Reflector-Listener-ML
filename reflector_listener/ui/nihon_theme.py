"""Tk palette and controls for the Nihon Ham Shack interface."""

import sys
from tkinter import ttk

from PIL import Image, ImageDraw, ImageOps, ImageTk


THEME = "nihon-ham-shack"
CANVAS = "#000000"
SURFACE = "#0f1215"
PANEL = "#171b20"
CONTROL = "#222830"
DIVIDER = "#2c333b"
BORDER = "#3e4650"
ACCENT = "#58a0c8"
ACCENT_DEEP = "#285470"
CYAN = "#00a6b4"
TEXT = "#f4f7f9"
SECONDARY = "#9fb0b8"
MUTED = "#6e7781"
INK = "#06080a"
RX = "#16e04a"
TX = "#ef233c"
TX_TEXT = "#ff98a5"
TX_DARK = "#271218"
AMBER = "#e8a820"

UI_FONT = ("Segoe UI", 10)
KEY_FONT = ("Segoe UI", 10, "bold")
SMALL_FONT = ("Segoe UI", 9, "bold")
MONO = ("Consolas", 10)


def apply(root):
    style = ttk.Style(root)
    new_theme = THEME not in style.theme_names()
    if new_theme:
        style.theme_create(THEME, parent="clam")
    style.theme_use(THEME)
    if new_theme:
        _install_controls(root, style)
    style.configure(".", background=SURFACE, foreground=TEXT, font=UI_FONT,
                    bordercolor=BORDER, lightcolor=PANEL, darkcolor=PANEL,
                    troughcolor=CANVAS, selectbackground=ACCENT, selectforeground=INK,
                    focuscolor=ACCENT, insertcolor=TEXT)
    style.map(".", foreground=[("disabled", MUTED)])
    style.configure("TLabel", foreground=TEXT)
    style.configure("TButton", font=KEY_FONT, padding=(10, 5), anchor="center")
    style.configure("TMenubutton", font=KEY_FONT, padding=(12, 4), anchor="center",
                    arrowcolor=SECONDARY, arrowsize=6)
    style.configure("Nihon.Soft.TMenubutton", padding=(8, 9))
    style.configure("Nihon.Soft.TButton", padding=(8, 9))

    for role, padding in (("Ptt", (8, 9)), ("Send", (12, 5))):
        name = f"Nihon.{role}.TButton"
        style.configure(name, padding=padding, foreground=TX_TEXT)
    style.configure("Nihon.Keyed.TButton", padding=(8, 9), foreground="#ffffff")

    for field in ("TEntry", "TCombobox", "TSpinbox"):
        style.configure(field, fieldbackground=CANVAS, background=PANEL, padding=(6, 4), arrowcolor=SECONDARY)
        style.map(field, foreground=[("disabled", MUTED)], arrowcolor=[("disabled", MUTED), ("focus", ACCENT)])
    style.configure("ComboboxPopdownFrame", background=PANEL, bordercolor=BORDER, borderwidth=1, relief="solid")
    style.configure("TCheckbutton", padding=(0, 2))
    style.configure("TScrollbar", arrowsize=12, background=CONTROL, bordercolor=SURFACE)
    style.map("TScrollbar", background=[("active", ACCENT_DEEP)])

    style.configure("TNotebook", background=SURFACE, bordercolor=DIVIDER, tabmargins=(0, 0, 0, 0))
    style.configure("TNotebook.Tab", padding=(12, 6), font=KEY_FONT, foreground=SECONDARY)
    style.map("TNotebook.Tab", foreground=[("selected", INK), ("active", TEXT)])
    style.configure("Nihon.TNotebook", background=CANVAS)
    style.configure("Nihon.TNotebook.Tab", padding=(18, 7))
    style.configure("Treeview", background=CANVAS, fieldbackground=CANVAS, rowheight=28)
    style.map("Treeview", background=[("selected", ACCENT)], foreground=[("selected", INK)])
    style.configure("Treeview.Heading", background=CONTROL, font=KEY_FONT)

    for pattern, color in {
        "*Toplevel.background": SURFACE, "*Frame.background": SURFACE,
        "*Label.background": SURFACE, "*Label.foreground": TEXT,
        "*Menu.background": PANEL, "*Menu.foreground": TEXT, "*Menu.font": UI_FONT,
        "*Menu.activeBackground": ACCENT, "*Menu.activeForeground": INK,
        "*Menu.activeBorderWidth": 0, "*Menu.borderWidth": 0, "*Menu.relief": "flat",
        "*Listbox.background": CANVAS, "*Listbox.foreground": TEXT,
        "*Listbox.selectBackground": ACCENT, "*Listbox.selectForeground": INK,
        "*TCombobox*Listbox.background": PANEL, "*TCombobox*Listbox.foreground": TEXT,
        "*TCombobox*Listbox.selectBackground": ACCENT, "*TCombobox*Listbox.selectForeground": INK,
        "*Entry.background": CANVAS, "*Entry.foreground": TEXT,
        "*Entry.insertBackground": TEXT, "*Text.selectBackground": ACCENT,
        "*Text.selectForeground": INK, "*Button.background": CONTROL,
        "*Button.foreground": TEXT, "*Button.activeBackground": ACCENT,
        "*Button.activeForeground": INK, "*Button.highlightColor": ACCENT,
    }.items():
        root.option_add(pattern, color)


def _install_controls(root, style):
    scale = root.winfo_fpixels("1i") / 96
    radius = max(2, round(5 * scale))
    edge = max(1, round(scale))
    size = 4 * radius + 4 * edge
    supersampling = 3
    resolution = size * supersampling
    inset = edge * supersampling
    corner = radius * supersampling
    masks = [Image.new("L", (resolution, resolution)) for _ in range(2)]
    ImageDraw.Draw(masks[0]).rounded_rectangle((0, 0, resolution - 1, resolution - 1), corner, fill=255)
    ImageDraw.Draw(masks[1]).rounded_rectangle(
        (inset, inset, resolution - 1 - inset, resolution - 1 - inset), corner - inset, fill=255)
    gradient = Image.linear_gradient("L").resize((resolution, resolution))
    images = {}

    def surface(top, bottom, outline):
        key = (top, bottom, outline)
        if key not in images:
            image = Image.new("RGBA", gradient.size, outline)
            image.paste(ImageOps.colorize(gradient, black=top, white=bottom), mask=masks[1])
            image.putalpha(masks[0])
            image = image.resize((size, size), Image.Resampling.LANCZOS)
            images[key] = ImageTk.PhotoImage(image, master=root)
        return images[key]

    disabled = surface("#161b20", SURFACE, DIVIDER)
    # Tk tiles the center patch. A single scanline keeps the gradient smooth at any height.
    sides = radius + edge
    top = size // 2
    slices = (sides, top, sides, size - top - 1)

    def add_border(name, normal, hovered, pressed, outline):
        element = f"Nihon.{name}.border"
        style.element_create(
            element, "image", surface(*normal, outline), ("disabled", disabled),
            ("pressed", "focus", surface(*pressed, ACCENT)), ("focus", "active", surface(*hovered, ACCENT)),
            ("focus", surface(*normal, ACCENT)), ("pressed", surface(*pressed, outline)),
            ("active", surface(*hovered, outline)), border=slices, padding=edge, sticky="nswe",
        )
        return element

    standard = add_border("Softkey", ("#2e3740", "#171c22"), ("#3a4957", "#222b34"),
                          ("#25465c", "#182933"), BORDER)
    selected = add_border("Selected", ("#244653", "#12282e"), ("#2d5363", "#193740"),
                          ("#1c3642", "#102328"), CYAN)
    transmit = add_border("Transmit", ("#471f2a", TX_DARK), ("#592632", "#31121c"),
                          ("#321520", "#1f0e14"), TX)
    keyed = "Nihon.Keyed.border"
    style.element_create(keyed, "image", surface(TX, TX, "#ffffff"), ("disabled", disabled),
                         border=slices, padding=edge, sticky="nswe")

    button_content = [("Button.label", {"sticky": "nswe"})]
    for name, element in (("TButton", standard), ("Nihon.Active.TButton", selected),
                          ("Nihon.Ptt.TButton", transmit), ("Nihon.Send.TButton", transmit),
                          ("Nihon.Keyed.TButton", keyed)):
        style.layout(name, [(element, {"sticky": "nswe", "children": [
            ("Button.padding", {"sticky": "nswe", "children": button_content}),
        ]})])
    style.layout("TMenubutton", [(standard, {"sticky": "nswe", "children": [
        ("Menubutton.padding", {"sticky": "nswe", "children": [
            ("Menubutton.indicator", {"side": "right", "sticky": "e"}),
            ("Menubutton.label", {"sticky": "nswe"}),
        ]}),
    ]})])
    _install_fields(root, style, surface, slices, edge, scale, images)

    # Tk style elements keep image names, so retain the images for this interpreter.
    root._nihon_control_images = images


def _install_fields(root, style, surface, slices, edge, scale, images):
    def rounded(element, colors, *states, padding=edge):
        style.element_create(element, "image", surface(*colors),
                             *((state, surface(*palette)) for state, palette in states),
                             border=slices, padding=padding, sticky="nswe")

    field = "Nihon.Input.field"
    rounded(field, ("#141a20", "#0a0d10", BORDER),
            ("disabled", (SURFACE, SURFACE, DIVIDER)), ("focus", ("#141a20", "#0a0d10", ACCENT)),
            padding=2 * edge)
    for name in ("TEntry", "TSpinbox"):
        _, layout = style.layout(name)[0]
        style.layout(name, [(field, layout)])
    _, (_, field_layout) = style.layout("TCombobox")

    def chevron(color):
        width, height = round(17 * scale), round(14 * scale)
        image = Image.new("RGBA", (width * 3, height * 3))
        ImageDraw.Draw(image).line((width * .63, height * 1.22, width * 1.38, height * 1.96,
                                    width * 2.13, height * 1.22), fill=color, width=max(1, round(4 * scale)))
        images["arrow", color] = ImageTk.PhotoImage(image.resize((width, height), Image.Resampling.LANCZOS), master=root)
        return images["arrow", color]

    arrow = "Nihon.Combobox.downarrow"
    style.element_create(arrow, "image", chevron(SECONDARY), ("disabled", chevron(MUTED)),
                         ("focus", chevron(ACCENT)), sticky="")
    style.layout("TCombobox", [(field, {**field_layout, "children": [
        (arrow, {"side": "right", "sticky": ""}), *field_layout["children"],
    ]})])

    tab = "Nihon.Notebook.tab"
    rounded(tab, ("#252e36", SURFACE, BORDER),
            (("selected", "focus"), ("#8bc6e3", ACCENT, TEXT)),
            ("selected", ("#7ebbd9", ACCENT, ACCENT)),
            ("active", ("#324452", "#202b34", ACCENT_DEEP)))
    style.layout("TNotebook.Tab", [(tab, {"sticky": "nswe", "children": [
        ("Notebook.padding", {"sticky": "nswe", "children": [("Notebook.label", {"sticky": ""})]}),
    ]})])

    for label, top, bottom, outline, foreground in (
        ("STBY", CONTROL, SURFACE, BORDER, SECONDARY),
        ("WAIT", CONTROL, SURFACE, AMBER, AMBER),
        ("ERR", TX_DARK, SURFACE, TX, TX_TEXT),
        ("LINK", "#1a2936", SURFACE, ACCENT, ACCENT),
        ("RX", "#59ef71", RX, "#7cf18c", INK),
        ("TX", TX, TX, "#ffffff", "#ffffff"),
        ("DV", "#2d5276", "#132e47", "#485a6e", TEXT),
    ):
        element = f"Nihon.{label}.badge"
        rounded(element, (top, bottom, outline))
        name = f"Nihon.{label}.TLabel"
        style.layout(name, [(element, {"sticky": "nswe", "children": [("Label.label", {"sticky": "nswe"})]})])
        style.configure(name, font=KEY_FONT, foreground=foreground, anchor="center")

    # The small checkbox and slider thumb use fixed-size art. Labels and input keep their native Tk bindings.
    def fixed(name, width, height, top, bottom, outline, *, check=False, trailing_space=0):
        factor = 3
        width, height = round(width * scale), round(height * scale)
        w, h = width * factor, height * factor
        image = Image.new("RGBA", (w, h))
        draw = ImageDraw.Draw(image)
        corner = round(min(w, h) * 0.22)
        draw.rounded_rectangle((0, 0, w - 1, h - 1), corner, fill=outline)
        inner = Image.new("L", (w, h))
        ImageDraw.Draw(inner).rounded_rectangle((factor, factor, w - factor - 1, h - factor - 1),
                                               max(0, corner - factor), fill=255)
        gradient = Image.linear_gradient("L").resize((w, h))
        image.paste(ImageOps.colorize(gradient, black=top, white=bottom), mask=inner)
        if check:
            draw.line((w * .22, h * .53, w * .43, h * .73, w * .77, h * .31), fill=INK,
                      width=round(1.8 * scale * factor), joint="curve")
        image = image.resize((width, height), Image.Resampling.LANCZOS)
        if trailing_space:
            padded = Image.new("RGBA", (width + round(trailing_space * scale), height))
            padded.paste(image)
            image = padded
        images[name] = ImageTk.PhotoImage(image, master=root)
        return images[name]

    check = "Nihon.Checkbutton.indicator"
    style.element_create(check, "image", fixed("check", 15, 15, PANEL, SURFACE, BORDER, trailing_space=7),
                         ("selected", fixed("checked", 15, 15, "#80bfdc", ACCENT, ACCENT,
                                            check=True, trailing_space=7)),
                         ("focus", fixed("check-focus", 15, 15, PANEL, SURFACE, ACCENT, trailing_space=7)))
    padding = style.layout("TCheckbutton")[0][1]
    indicator, *label = padding["children"]
    style.layout("TCheckbutton", [("Checkbutton.padding", {**padding, "children": [(check, indicator[1]), *label]})])

    slider = "Nihon.Horizontal.Scale.slider"
    style.element_create(slider, "image", fixed("slider", 13, 16, "#80bfdc", ACCENT_DEEP, ACCENT),
                         ("focus", fixed("slider-focus", 13, 16, "#96cee7", ACCENT_DEEP, TEXT)))
    style.layout("Horizontal.TScale", [("Horizontal.Scale.trough", {"sticky": "nswe", "children": [
        (slider, {"side": "left", "sticky": ""}),
    ]})])


def use_native_caption(window):
    """Set the native Windows caption colors when its outer HWND is mapped."""
    if sys.platform != "win32":
        return

    def apply_caption(event):
        if event.widget is not window:
            return
        from ctypes import WinDLL, byref, c_long, c_void_p, sizeof
        from ctypes.wintypes import DWORD, HWND

        try:
            hwnd = int(window.wm_frame(), 0)
            set_attribute = WinDLL("dwmapi").DwmSetWindowAttribute
        except (ValueError, OSError, AttributeError):
            return
        set_attribute.argtypes = (HWND, DWORD, c_void_p, DWORD)
        set_attribute.restype = c_long

        # COLORREF stores RGB components in low-to-high byte order.
        def set_color(attribute, hex_rgb):
            color = DWORD(int.from_bytes(bytes.fromhex(hex_rgb[1:]), "little"))
            return set_attribute(hwnd, attribute, byref(color), sizeof(color))

        caption_color, text_color = 35, 36
        if set_color(caption_color, PANEL) == 0:
            set_color(text_color, TEXT)
        else:
            # Let Windows supply its dark caption where custom colors are unavailable.
            immersive_dark_mode = 20
            enabled = DWORD(1)
            set_attribute(hwnd, immersive_dark_mode, byref(enabled), sizeof(enabled))

    window.bind("<Map>", apply_caption, add="+")
