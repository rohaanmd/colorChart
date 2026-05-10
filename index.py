"""
COLOUR CHART STUDIO
-------------------
A professional colour shade chart generator for designers.
Generates shade grids based on a base colour with R/G/B/RGB channel shifts.
Exports to TIFF (300 DPI, LZW compressed) matching the COLOURE_01.tiff format.

Requirements:
    pip install pillow numpy

Run:
    python index.py
"""

import tkinter as tk
from tkinter import ttk, colorchooser, filedialog, messagebox
import math
import colorsys
import json
import os
 
try:
    from PIL import Image, ImageDraw, ImageFont, ImageTk
    import numpy as np
except ImportError:
    print("ERROR: Missing dependencies. Run:  pip install pillow numpy")
    raise
 
# ─────────────────────────────────────────────
#  COLOUR UTILITIES
# ─────────────────────────────────────────────
 
def hex_to_rgb(hex_str):
    h = hex_str.lstrip("#")
    if len(h) == 3:
        h = "".join(c*2 for c in h)
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
 
def rgb_to_hex(r, g, b):
    r, g, b = (max(0, min(255, int(x))) for x in (r, g, b))
    return f"#{r:02x}{g:02x}{b:02x}"
 
def rgb_to_cmyk(r, g, b):
    r_, g_, b_ = r/255, g/255, b/255
    k = 1 - max(r_, g_, b_)
    if k == 1:
        return 0, 0, 0, 100
    c = (1-r_-k) / (1-k)
    m = (1-g_-k) / (1-k)
    y = (1-b_-k) / (1-k)
    return round(c*100), round(m*100), round(y*100), round(k*100)
 
def luminance(r, g, b):
    return 0.299*r + 0.587*g + 0.114*b
 
def text_color_for_bg(r, g, b):
    return (20, 20, 20) if luminance(r, g, b) > 128 else (240, 240, 240)
 
def clamp(v):
    return max(0, min(255, int(round(v))))
 
def generate_shades(base_rgb, channel, step_size, num_steps, direction, mode):
    """
    Generate shade list.
    channel: 'r', 'g', 'b', 'rgb', 'h', 's', 'v', 'warm', 'cool'
    mode: 'additive' (original +N) or 'percentage'
    direction: 'lighter', 'darker', 'both'
    """
    r0, g0, b0 = base_rgb
    steps = []
    if direction == "both":
        steps = list(range(-num_steps, num_steps+1))
    elif direction == "lighter":
        steps = list(range(0, num_steps+1))
    else:  # darker
        steps = list(range(-num_steps, 1))
 
    shades = []
    for s in steps:
        delta = s * step_size if mode == "additive" else s * step_size
        r, g, b = r0, g0, b0
 
        if channel == "r":
            r = clamp(r0 + delta)
        elif channel == "g":
            g = clamp(g0 + delta)
        elif channel == "b":
            b = clamp(b0 + delta)
        elif channel == "rgb":
            r = clamp(r0 + delta)
            g = clamp(g0 + delta)
            b = clamp(b0 + delta)
        elif channel in ("h", "s", "v"):
            h, sv, v = colorsys.rgb_to_hsv(r0/255, g0/255, b0/255)
            pct = delta / 255.0
            if channel == "h":
                h = (h + pct) % 1.0
            elif channel == "s":
                sv = max(0, min(1, sv + pct))
            elif channel == "v":
                v = max(0, min(1, v + pct))
            r2, g2, b2 = colorsys.hsv_to_rgb(h, sv, v)
            r, g, b = int(r2*255), int(g2*255), int(b2*255)
        elif channel == "warm":
            r = clamp(r0 + delta)
            b = clamp(b0 - delta)
        elif channel == "cool":
            b = clamp(b0 + delta)
            r = clamp(r0 - delta)
        elif channel == "complement":
            h, sv, v = colorsys.rgb_to_hsv(r0/255, g0/255, b0/255)
            h2 = (h + (delta/255.0) * 0.5) % 1.0
            r2, g2, b2 = colorsys.hsv_to_rgb(h2, sv, v)
            r, g, b = int(r2*255), int(g2*255), int(b2*255)
 
        shades.append({
            "rgb": (r, g, b),
            "hex": rgb_to_hex(r, g, b),
            "step": s,
            "label": "BASE" if s == 0 else (f"+{s*step_size}" if s > 0 else f"{s*step_size}"),
            "is_base": s == 0,
        })
    return shades
 
 
# ─────────────────────────────────────────────
#  TIFF CHART RENDERER
# ─────────────────────────────────────────────
 
CHANNEL_LABELS = {
    "r": "R Channel",
    "g": "G Channel",
    "b": "B Channel",
    "rgb": "RGB (All)",
    "h": "Hue Shift",
    "s": "Saturation",
    "v": "Value/Bright",
    "warm": "Warm Shift",
    "cool": "Cool Shift",
}
 
def render_tiff(settings, path):
    """Ultra compact TIFF renderer for fabric printing."""

    dpi = settings.get("dpi", 300)

    step_size = settings["step_size"]
    num_steps = settings["num_steps"]
    direction = settings["direction"]
    base_rgb = settings["base_rgb"]
    channels = settings["channels"]
    mode = settings.get("mode", "additive")

    show_hex = settings.get("show_hex", True)
    show_rgb = settings.get("show_rgb", True)
    show_cmyk = settings.get("show_cmyk", False)
    show_step = settings.get("show_step", True)

    swatch_style = settings.get("swatch_style", "rect")

    # ─────────────────────────────────────────────
    # ULTRA COMPACT FABRIC PRINT MODE
    # ─────────────────────────────────────────────

    inch = dpi

    margin = 0

    swatch_h = int(0.42 * inch)
    swatch_w = int(0.52 * inch)

    swatch_gap = 1
    row_gap = 1

    row_label_w = 0
    title_h = 0
    header_h = 0

    footer_h = int(0.10 * inch)

    # Generate sample row
    sample_shades = generate_shades(
        base_rgb,
        channels[0],
        step_size,
        num_steps,
        direction,
        mode
    )

    num_cols = len(sample_shades)

    total_w = num_cols * swatch_w + swatch_gap * (num_cols - 1)

    num_rows = len(channels)

    total_h = (
        num_rows * swatch_h
        + (num_rows - 1) * row_gap
        + footer_h
    )

    img = Image.new("RGB", (total_w, total_h), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    # ─────────────────────────────────────────────
    # FONTS
    # ─────────────────────────────────────────────

    def try_font(size, bold=False):

        candidates = []

        if bold:
            candidates = [
                "C:/Windows/Fonts/arialbd.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            ]
        else:
            candidates = [
                "C:/Windows/Fonts/arial.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            ]

        for p in candidates:
            if os.path.exists(p):
                try:
                    return ImageFont.truetype(p, size)
                except:
                    pass

        return ImageFont.load_default()

    font_small = try_font(int(0.055 * inch))
    font_base = try_font(int(0.07 * inch), bold=True)

    # ─────────────────────────────────────────────
    # DRAW SWATCH ROWS
    # ─────────────────────────────────────────────

    y_cursor = 0

    for ch in channels:

        shades = generate_shades(
            base_rgb,
            ch,
            step_size,
            num_steps,
            direction,
            mode
        )

        x_cursor = 0

        for shade in shades:

            r, g, b = shade["rgb"]
            hex_val = shade["hex"]

            tc = text_color_for_bg(r, g, b)

            x1 = x_cursor
            y1 = y_cursor

            x2 = x_cursor + swatch_w
            y2 = y_cursor + swatch_h

            radius = 0

            if swatch_style == "round":
                radius = int(0.04 * inch)

            elif swatch_style == "circle":
                radius = swatch_w // 2

            # Draw swatch
            if radius:

                draw.rounded_rectangle(
                    [(x1, y1), (x2, y2)],
                    radius=radius,
                    fill=(r, g, b),
                    outline=(180, 180, 180),
                    width=1
                )

            else:

                draw.rectangle(
                    [(x1, y1), (x2, y2)],
                    fill=(r, g, b),
                    outline=(180, 180, 180),
                    width=1
                )

            # Strong border for base colour
            if shade["is_base"]:

                if radius:

                    draw.rounded_rectangle(
                        [(x1, y1), (x2, y2)],
                        radius=radius,
                        outline=(20, 20, 20),
                        width=3
                    )

                else:

                    draw.rectangle(
                        [(x1, y1), (x2, y2)],
                        outline=(20, 20, 20),
                        width=3
                    )

            # ─────────────────────────────────────────
            # TEXT INSIDE SWATCH
            # ─────────────────────────────────────────

            text_lines = []

            if show_step:
                text_lines.append(("label", shade["label"]))

            if show_hex:
                text_lines.append(("hex", hex_val))

            if show_rgb:
                text_lines.append(("rgb", f"{r},{g},{b}"))

            if show_cmyk:

                c2, m2, y2c, k2 = rgb_to_cmyk(r, g, b)

                text_lines.append(
                    ("cmyk", f"C{c2} M{m2} Y{y2c} K{k2}")
                )

            total_text_h = len(text_lines) * int(0.07 * inch)

            ty = y_cursor + (swatch_h // 2) - (total_text_h // 2)

            for i, (kind, txt) in enumerate(text_lines):

                font = font_base if kind == "label" else font_small

                draw.text(
                    (
                        x_cursor + swatch_w // 2,
                        ty + i * int(0.07 * inch)
                    ),
                    txt,
                    fill=tc,
                    font=font,
                    anchor="ma"
                )

            x_cursor += swatch_w + swatch_gap

        y_cursor += swatch_h + row_gap

    # ─────────────────────────────────────────────
    # COPYRIGHT FOOTER
    # ─────────────────────────────────────────────

    copyright_text = (
        "© 2026 M.J ALLIED ENTERPRISES and YARS. "
        "All rights reserved. "
        "Software not to be used without permission of author."
    )

    draw.rectangle(
        [(0, total_h - footer_h), (total_w, total_h)],
        fill=(255, 255, 255)
    )

    draw.text(
        (total_w // 2, total_h - footer_h // 2),
        copyright_text,
        fill=(90, 90, 90),
        font=font_small,
        anchor="mm"
    )

    # ─────────────────────────────────────────────
    # SAVE TIFF
    # ─────────────────────────────────────────────

    img.save(
        path,
        format="TIFF",
        dpi=(dpi, dpi),
        compression="tiff_lzw"
    )

    return img, total_w, total_h

    
# ─────────────────────────────────────────────
#  GUI
# ─────────────────────────────────────────────
 
class ColourChartApp(tk.Tk):
    CHANNELS = [
        ("r",           "R – Red channel"),
        ("g",           "G – Green channel"),
        ("b",           "B – Blue channel"),
        ("rgb",         "RGB – All channels"),
        ("h",           "H – Hue shift (HSV)"),
        ("s",           "S – Saturation (HSV)"),
        ("v",           "V – Value / Brightness"),
        ("warm",        "Warm – Warm shift (R↑ B↓)"),
        ("cool",        "Cool – Cool shift (B↑ R↓)"),
    ]
 
    def __init__(self):
        super().__init__()
        self.title("Colour Chart Studio")
        self.geometry("1100x820")
        self.minsize(900, 640)
        self.configure(bg="#f4f3f0")
 
        # State
        self.base_rgb = (7, 46, 26)
        self.preview_img = None
        self.preview_photo = None
        self.last_settings = {}
 
        self._build_ui()
        self._refresh_preview()
 
    # ── UI BUILD ──────────────────────────────────
 
    def _build_ui(self):
        # ── Left panel (controls)
        left = tk.Frame(self, bg="#f4f3f0", width=340)
        left.pack(side="left", fill="y", padx=(12,0), pady=10)
        left.pack_propagate(False)
 
        # Scrollable inner frame
        canvas_l = tk.Canvas(left, bg="#f4f3f0", highlightthickness=0)
        sb = ttk.Scrollbar(left, orient="vertical", command=canvas_l.yview)
        canvas_l.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        canvas_l.pack(side="left", fill="both", expand=True)
        inner = tk.Frame(canvas_l, bg="#f4f3f0")
        win = canvas_l.create_window((0,0), window=inner, anchor="nw")
 
        def _on_resize(e):
            canvas_l.itemconfig(win, width=e.width)
        canvas_l.bind("<Configure>", _on_resize)
 
        def _on_frame(e):
            canvas_l.configure(scrollregion=canvas_l.bbox("all"))
        inner.bind("<Configure>", _on_frame)
 
        def _on_mousewheel(e):
            canvas_l.yview_scroll(int(-1*(e.delta/120)), "units")
        canvas_l.bind_all("<MouseWheel>", _on_mousewheel)
 
        p = inner  # shorthand
 
        self._section(p, "BASE COLOUR")
        self._colour_row(p)
 
        self._section(p, "CHANNELS TO RENDER")
        self._channel_checkboxes(p)
 
        self._section(p, "SHIFT SETTINGS")
        self.step_size   = self._slider(p, "Step size (±N per step)", 1, 64, 4)
        self.num_steps   = self._slider(p, "Number of steps per side", 1, 20, 6)
        self.direction   = self._combo(p, "Direction",
                                       ["both", "lighter", "darker"], "both")
        self.mode        = self._combo(p, "Shift mode",
                                       ["additive", "percentage"], "additive")
 
        self._section(p, "SWATCH DISPLAY")
        self.show_hex    = self._check(p, "Show hex code", True)
        self.show_rgb    = self._check(p, "Show RGB values", True)
        self.show_cmyk   = self._check(p, "Show CMYK values", False)
        self.show_step   = self._check(p, "Show step label", True)
        self.swatch_style = self._combo(p, "Swatch shape",
                                        ["rect", "round", "circle"], "rect")
 
        self._section(p, "OUTPUT SETTINGS")
        self.dpi_var     = self._combo(p, "Export DPI",
                                       ["72", "150", "300", "600"], "300")
        self.title_var   = self._entry(p, "Chart title", "Colour Chart")
 
        self._section(p, "PRESETS")
        self._preset_buttons(p)
 
        self._section(p, "")
        btn_frame = tk.Frame(p, bg="#f4f3f0")
        btn_frame.pack(fill="x", pady=(4, 0))
        tk.Button(btn_frame, text="⟳  Refresh Preview",
                  command=self._refresh_preview,
                  bg="#3a3a38", fg="white", relief="flat",
                  font=("Helvetica", 11, "bold"),
                  padx=10, pady=7, cursor="hand2"
                  ).pack(fill="x", pady=2)
        tk.Button(btn_frame, text="💾  Save TIFF File",
                  command=self._save_tiff,
                  bg="#1a5c34", fg="white", relief="flat",
                  font=("Helvetica", 11, "bold"),
                  padx=10, pady=7, cursor="hand2"
                  ).pack(fill="x", pady=2)
        tk.Button(btn_frame, text="📋  Copy Hex List",
                  command=self._copy_hex_list,
                  bg="#2c4a7c", fg="white", relief="flat",
                  font=("Helvetica", 10),
                  padx=10, pady=6, cursor="hand2"
                  ).pack(fill="x", pady=2)
        tk.Button(btn_frame, text="💾  Save Settings JSON",
                  command=self._save_settings,
                  bg="#555550", fg="white", relief="flat",
                  font=("Helvetica", 10),
                  padx=10, pady=6, cursor="hand2"
                  ).pack(fill="x", pady=2)
        tk.Button(btn_frame, text="📂  Load Settings JSON",
                  command=self._load_settings,
                  bg="#555550", fg="white", relief="flat",
                  font=("Helvetica", 10),
                  padx=10, pady=6, cursor="hand2"
                  ).pack(fill="x", pady=2)
 
        # ── Right panel (preview)
        right = tk.Frame(self, bg="#e8e7e4")
        right.pack(side="right", fill="both", expand=True, padx=10, pady=10)
 
        top_bar = tk.Frame(right, bg="#e8e7e4")
        top_bar.pack(fill="x", padx=6, pady=(4,2))
        self.info_label = tk.Label(top_bar, text="Preview", bg="#e8e7e4",
                                   fg="#666", font=("Helvetica", 10))
        self.info_label.pack(side="left")
 
        # Scrollable preview canvas
        self.prev_canvas = tk.Canvas(right, bg="#d0cfc8", highlightthickness=0)
        hbar = ttk.Scrollbar(right, orient="horizontal", command=self.prev_canvas.xview)
        vbar = ttk.Scrollbar(right, orient="vertical", command=self.prev_canvas.yview)
        self.prev_canvas.configure(xscrollcommand=hbar.set, yscrollcommand=vbar.set)
        hbar.pack(side="bottom", fill="x")
        vbar.pack(side="right", fill="y")
        self.prev_canvas.pack(fill="both", expand=True, padx=6, pady=2)
        # ─────────────────────────────────────────────
        # ZOOM CONTROLS
        # ─────────────────────────────────────────────

        zoom_frame = tk.Frame(right, bg="#e8e7e4")
        zoom_frame.pack(fill="x", padx=6, pady=(0, 4))

        tk.Button(
            zoom_frame,
            text="＋ Zoom In",
            command=lambda: self._zoom_preview(1.25),
            bg="#dcdad4",
            relief="flat",
            padx=8,
            pady=4
        ).pack(side="left", padx=2)

        tk.Button(
            zoom_frame,
            text="－ Zoom Out",
            command=lambda: self._zoom_preview(0.8),
            bg="#dcdad4",
            relief="flat",
            padx=8,
            pady=4
        ).pack(side="left", padx=2)

        tk.Button(
            zoom_frame,
            text="Reset",
            command=lambda: [
                setattr(self, "zoom_level", 1.0),
                self._refresh_preview()
            ],
            bg="#dcdad4",
            relief="flat",
            padx=8,
            pady=4
        ).pack(side="left", padx=2)

        # Mouse wheel zoom
        self.prev_canvas.bind(
            "<Control-MouseWheel>",
            lambda e: self._zoom_preview(1.1 if e.delta > 0 else 0.9)
        )
 
    # ── WIDGETS ───────────────────────────────────
 
    def _section(self, parent, title):
        f = tk.Frame(parent, bg="#f4f3f0")
        f.pack(fill="x", padx=8, pady=(10, 2))
        if title:
            tk.Label(f, text=title, bg="#f4f3f0",
                     fg="#888", font=("Helvetica", 9, "bold")).pack(anchor="w")
            tk.Frame(f, height=1, bg="#ddd").pack(fill="x", pady=(2,0))
 
    def _colour_row(self, parent):
        f = tk.Frame(parent, bg="#f4f3f0")
        f.pack(fill="x", padx=8, pady=4)
 
        self.hex_entry = tk.Entry(f, width=10, font=("Courier", 12))
        self.hex_entry.insert(0, rgb_to_hex(*self.base_rgb))
        self.hex_entry.pack(side="left", padx=(0,6))
        self.hex_entry.bind("<Return>", lambda e: self._apply_hex())
 
        self.colour_btn = tk.Label(f, width=3, bg=rgb_to_hex(*self.base_rgb),
                                   relief="solid", bd=1, cursor="hand2")
        self.colour_btn.pack(side="left", padx=2, ipady=8)
        self.colour_btn.bind("<Button-1>", lambda e: self._pick_colour())
 
        tk.Button(f, text="Pick", command=self._pick_colour,
                  relief="flat", bg="#ddd", padx=6).pack(side="left", padx=4)
        tk.Button(f, text="Apply", command=self._apply_hex,
                  relief="flat", bg="#ddd", padx=6).pack(side="left")
 
        # RGB sliders
        sf = tk.Frame(parent, bg="#f4f3f0")
        sf.pack(fill="x", padx=8, pady=2)
        self.r_var = tk.IntVar(value=self.base_rgb[0])
        self.g_var = tk.IntVar(value=self.base_rgb[1])
        self.b_var = tk.IntVar(value=self.base_rgb[2])
        for label, var, color in [("R", self.r_var,"#c0392b"),
                                   ("G", self.g_var,"#27ae60"),
                                   ("B", self.b_var,"#2980b9")]:
            row = tk.Frame(sf, bg="#f4f3f0")
            row.pack(fill="x", pady=1)
            tk.Label(row, text=label, width=2, bg="#f4f3f0",
                     fg=color, font=("Helvetica",10,"bold")).pack(side="left")
            s = tk.Scale(row, from_=0, to=255, orient="horizontal",
                         variable=var, bg="#f4f3f0", highlightthickness=0,
                         troughcolor=color, length=200,
                         command=lambda v: self._from_sliders())
            s.pack(side="left", fill="x", expand=True)
 
    def _channel_checkboxes(self, parent):
        self.ch_vars = {}
        f = tk.Frame(parent, bg="#f4f3f0")
        f.pack(fill="x", padx=8, pady=2)
        for key, label in self.CHANNELS:
            v = tk.BooleanVar(value=key in ("r","g","b","rgb"))
            self.ch_vars[key] = v
            tk.Checkbutton(f, text=label, variable=v, bg="#f4f3f0",
                           font=("Helvetica", 10),
                           command=self._refresh_preview
                           ).pack(anchor="w")
 
    def _slider(self, parent, label, from_, to, default):
        f = tk.Frame(parent, bg="#f4f3f0")
        f.pack(fill="x", padx=8, pady=2)
        var = tk.IntVar(value=default)
        header = tk.Frame(f, bg="#f4f3f0")
        header.pack(fill="x")
        tk.Label(header, text=label, bg="#f4f3f0",
                 font=("Helvetica",10)).pack(side="left")
        lbl = tk.Label(header, textvariable=var, bg="#f4f3f0",
                       font=("Helvetica",10,"bold"), width=4)
        lbl.pack(side="right")
        tk.Scale(f, from_=from_, to=to, orient="horizontal", variable=var,
                 bg="#f4f3f0", highlightthickness=0, showvalue=False,
                 command=lambda v: self._refresh_preview()
                 ).pack(fill="x")
        return var
 
    def _combo(self, parent, label, choices, default):
        f = tk.Frame(parent, bg="#f4f3f0")
        f.pack(fill="x", padx=8, pady=2)
        tk.Label(f, text=label, bg="#f4f3f0", font=("Helvetica",10)).pack(anchor="w")
        var = tk.StringVar(value=default)
        cb = ttk.Combobox(f, textvariable=var, values=choices,
                          state="readonly", width=22)
        cb.pack(anchor="w")
        cb.bind("<<ComboboxSelected>>", lambda e: self._refresh_preview())
        return var
 
    def _check(self, parent, label, default):
        var = tk.BooleanVar(value=default)
        tk.Checkbutton(parent, text=label, variable=var, bg="#f4f3f0",
                       font=("Helvetica",10),
                       command=self._refresh_preview
                       ).pack(anchor="w", padx=8)
        return var
 
    def _entry(self, parent, label, default):
        f = tk.Frame(parent, bg="#f4f3f0")
        f.pack(fill="x", padx=8, pady=2)
        tk.Label(f, text=label, bg="#f4f3f0", font=("Helvetica",10)).pack(anchor="w")
        var = tk.StringVar(value=default)
        tk.Entry(f, textvariable=var, font=("Helvetica",10)).pack(fill="x")
        var.trace_add("write", lambda *a: None)  # don't auto-refresh on every keypress
        return var
 
    def _preset_buttons(self, parent):
        presets = [
            ("Original (COLOURE_01)", {"base":"#072e1a","step":4,"steps":6,"dir":"both","ch":["r","g","b","rgb"]}),
            ("Skin tones",            {"base":"#c68642","step":6,"steps":8,"dir":"both","ch":["r","g","b","rgb","warm","cool"]}),
            ("Sky blues",             {"base":"#4a90d9","step":5,"steps":6,"dir":"both","ch":["r","g","b","rgb","h","s"]}),
            ("Neutral grays",         {"base":"#808080","step":8,"steps":8,"dir":"both","ch":["rgb","v"]}),
            ("Rich blacks",           {"base":"#1a1a1a","step":3,"steps":6,"dir":"lighter","ch":["r","g","b","rgb"]}),
            ("Pastel range",          {"base":"#f0a0b0","step":4,"steps":8,"dir":"both","ch":["h","s","v","rgb"]}),
        ]
        f = tk.Frame(parent, bg="#f4f3f0")
        f.pack(fill="x", padx=8, pady=2)
        for name, preset in presets:
            tk.Button(f, text=name, relief="flat", bg="#e0dfd8", fg="#333",
                      font=("Helvetica",9), padx=6, pady=3, cursor="hand2",
                      command=lambda p=preset: self._apply_preset(p)
                      ).pack(fill="x", pady=1)
 
    # ── ACTIONS ───────────────────────────────────
 
    def _apply_preset(self, preset):
        rgb = hex_to_rgb(preset["base"])
        self.base_rgb = rgb
        self.r_var.set(rgb[0]); self.g_var.set(rgb[1]); self.b_var.set(rgb[2])
        self.hex_entry.delete(0,"end"); self.hex_entry.insert(0, preset["base"])
        self.colour_btn.configure(bg=preset["base"])
        self.step_size.set(preset["step"])
        self.num_steps.set(preset["steps"])
        self.direction.set(preset["dir"])
        for k, v in self.ch_vars.items():
            v.set(k in preset["ch"])
        self._refresh_preview()
 
    def _pick_colour(self):
        init = rgb_to_hex(*self.base_rgb)
        result = colorchooser.askcolor(color=init, title="Choose base colour")
        if result and result[0]:
            rgb = tuple(int(x) for x in result[0])
            self.base_rgb = rgb
            hex_val = rgb_to_hex(*rgb)
            self.hex_entry.delete(0,"end"); self.hex_entry.insert(0, hex_val)
            self.colour_btn.configure(bg=hex_val)
            self.r_var.set(rgb[0]); self.g_var.set(rgb[1]); self.b_var.set(rgb[2])
            self._refresh_preview()
 
    def _apply_hex(self):
        try:
            rgb = hex_to_rgb(self.hex_entry.get().strip())
            self.base_rgb = rgb
            hex_val = rgb_to_hex(*rgb)
            self.colour_btn.configure(bg=hex_val)
            self.r_var.set(rgb[0]); self.g_var.set(rgb[1]); self.b_var.set(rgb[2])
            self._refresh_preview()
        except Exception:
            messagebox.showerror("Invalid hex", "Please enter a valid hex colour like #072e1a")
 
    def _from_sliders(self):
        rgb = (self.r_var.get(), self.g_var.get(), self.b_var.get())
        self.base_rgb = rgb
        hex_val = rgb_to_hex(*rgb)
        self.hex_entry.delete(0,"end"); self.hex_entry.insert(0, hex_val)
        self.colour_btn.configure(bg=hex_val)
        self._refresh_preview()
 
    def _get_settings(self):
        channels = [k for k, v in self.ch_vars.items() if v.get()]
        if not channels:
            channels = ["rgb"]
        return {
            "base_rgb":     self.base_rgb,
            "step_size":    self.step_size.get(),
            "num_steps":    self.num_steps.get(),
            "direction":    self.direction.get(),
            "mode":         self.mode.get(),
            "channels":     channels,
            "show_hex":     self.show_hex.get(),
            "show_rgb":     self.show_rgb.get(),
            "show_cmyk":    self.show_cmyk.get(),
            "show_step":    self.show_step.get(),
            "swatch_style": self.swatch_style.get(),
            "dpi":          int(self.dpi_var.get()),
            "title":        self.title_var.get() or "Colour Chart",
        }
 
    def _refresh_preview(self, *_):
        """Render zoomable preview."""

        import tempfile
        import os

        settings = self._get_settings()

        prev_settings = dict(settings, dpi=72)

        try:

            _tmp = os.path.join(
                tempfile.gettempdir(),
                "_colour_preview.tiff"
            )

            img, w, h = render_tiff(prev_settings, _tmp)

            # Store original preview image
            self.preview_original = img

            # Default zoom
            if not hasattr(self, "zoom_level"):
                self.zoom_level = 1.0

            # Apply zoom
            disp_w = max(1, int(w * self.zoom_level))
            disp_h = max(1, int(h * self.zoom_level))

            img_disp = img.resize(
                (disp_w, disp_h),
                Image.LANCZOS
            )

            self.preview_photo = ImageTk.PhotoImage(img_disp)

            self.prev_canvas.delete("all")

            self.prev_canvas.create_image(
                0,
                0,
                anchor="nw",
                image=self.preview_photo
            )

            self.prev_canvas.configure(
                scrollregion=(0, 0, disp_w, disp_h)
            )

            self.info_label.configure(
                text=(
                    f"Preview  "
                    f"{w}×{h}px   "
                    f"Zoom: {int(self.zoom_level * 100)}%"
                )
            )

            self.last_settings = settings

        except Exception as e:

            messagebox.showerror(
                "Preview error",
                str(e)
            )

            raise
 
    def _zoom_preview(self, factor):

        self.zoom_level *= factor

        # Limit zoom range
        self.zoom_level = max(0.2, min(8.0, self.zoom_level))

        self._refresh_preview()

    def _save_tiff(self):

        import subprocess
        import platform

        settings = self._get_settings()

        # Base colour hex for filename
        base_hex = rgb_to_hex(*self.base_rgb).replace("#", "")

        # Auto filename
        init = (
            f"{self.title_var.get().replace(' ', '_')}"
            f"_HEX-{base_hex}"
            f"_STEP-{self.step_size.get()}"
            f"_DPI-{self.dpi_var.get()}"
            f".tiff"
        )

        path = filedialog.asksaveasfilename(
            defaultextension=".tiff",
            filetypes=[
                ("TIFF image", "*.tiff *.tif"),
                ("All files", "*.*")
            ],
            initialfile=init,
            title="Save Colour Chart as TIFF"
        )

        if not path:
            return

        try:

            self.configure(cursor="watch")
            self.update()

            img, w, h = render_tiff(settings, path)

            self.configure(cursor="")

            mb = os.path.getsize(path) / 1024 / 1024

            messagebox.showinfo(
                "Saved",
                f"Saved successfully!\n\n"
                f"File: {os.path.basename(path)}\n"
                f"Base HEX: #{base_hex}\n"
                f"Size: {w}×{h} px\n"
                f"DPI: {settings['dpi']}\n"
                f"File size: {mb:.2f} MB"
            )

            # ─────────────────────────────────────────
            # OPEN TIFF AFTER SAVING
            # ─────────────────────────────────────────

            system_name = platform.system()

            if system_name == "Windows":
                os.startfile(path)

            elif system_name == "Darwin":
                subprocess.call(["open", path])

            else:
                subprocess.call(["xdg-open", path])

        except Exception as e:

            self.configure(cursor="")

            messagebox.showerror(
                "Save failed",
                str(e)
            )    

    def _copy_hex_list(self):
        settings = self._get_settings()
        lines = []
        for ch in settings["channels"]:
            shades = generate_shades(settings["base_rgb"], ch,
                                     settings["step_size"], settings["num_steps"],
                                     settings["direction"], settings["mode"])
            lines.append(f"── {CHANNEL_LABELS.get(ch,ch)} ──")
            for s in shades:
                r,g,b = s["rgb"]
                c,m,y,k = rgb_to_cmyk(r,g,b)
                lines.append(f"{s['label']:>6}  {s['hex']}  RGB({r},{g},{b})  CMYK({c},{m},{y},{k})")
            lines.append("")
        text = "\n".join(lines)
        self.clipboard_clear()
        self.clipboard_append(text)
        messagebox.showinfo("Copied", "All hex/RGB/CMYK values copied to clipboard!")
 
    def _save_settings(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON settings","*.json")],
            title="Save Settings"
        )
        if not path: return
        s = self._get_settings()
        s["base_rgb"] = list(s["base_rgb"])
        with open(path,"w") as f:
            json.dump(s, f, indent=2)
        messagebox.showinfo("Saved", f"Settings saved to {os.path.basename(path)}")
 
    def _load_settings(self):
        path = filedialog.askopenfilename(
            filetypes=[("JSON settings","*.json")],
            title="Load Settings"
        )
        if not path: return
        try:
            with open(path) as f:
                s = json.load(f)
            rgb = tuple(s["base_rgb"])
            self.base_rgb = rgb
            hex_val = rgb_to_hex(*rgb)
            self.hex_entry.delete(0,"end"); self.hex_entry.insert(0, hex_val)
            self.colour_btn.configure(bg=hex_val)
            self.r_var.set(rgb[0]); self.g_var.set(rgb[1]); self.b_var.set(rgb[2])
            self.step_size.set(s.get("step_size",4))
            self.num_steps.set(s.get("num_steps",6))
            self.direction.set(s.get("direction","both"))
            self.mode.set(s.get("mode","additive"))
            for k,v in self.ch_vars.items():
                v.set(k in s.get("channels",["r","g","b","rgb"]))
            self.show_hex.set(s.get("show_hex",True))
            self.show_rgb.set(s.get("show_rgb",True))
            self.show_cmyk.set(s.get("show_cmyk",False))
            self.show_step.set(s.get("show_step",True))
            self.swatch_style.set(s.get("swatch_style","rect"))
            self.dpi_var.set(str(s.get("dpi",300)))
            self.title_var.set(s.get("title","Colour Chart"))
            self._refresh_preview()
        except Exception as e:
            messagebox.showerror("Load failed", str(e))
 
 
# ─────────────────────────────────────────────
#  ENTRY POINT
# ─────────────────────────────────────────────
 
if __name__ == "__main__":
    app = ColourChartApp()
    app.mainloop()