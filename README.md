# YARS Textile Colour Studio

Professional textile colour shade chart generator for digital fabric printing workflows.

Designed specifically for:
- Reactive printing
- Pigment printing
- RIP workflow testing
- Fabric colour calibration
- Production colour matching
- Textile sampling

Optimized for minimum fabric waste with ultra-compact TIFF generation.

---

# Features

## Colour Shade Generation
- RGB channel shifting
- Hue shifting
- Saturation shifting
- Brightness/value shifting
- Warm/Cool tone shifting
- Complementary colour shifting

## Export Features
- TIFF export
- LZW compression
- 72 / 150 / 300 / 600 DPI
- RIP-compatible output
- Ultra compact layout
- Fabric-saving chart generation

## Swatch Information
- HEX values
- RGB values
- CMYK values
- Step labels
- Base colour highlighting

## Smart Features
- Zoomable preview
- Auto-generated filenames
- Auto-open TIFF after save
- Settings save/load
- Clipboard export
- Mousewheel zoom
- Embedded copyright footer

---

# Optimized For

- Cotton fabric
- Rayon fabric
- Reactive printing
- Ricoh Gen 6 workflows
- Digital textile printing
- Bulk colour testing

---

# Installation

## Requirements

Python 3.10+

Install dependencies:

```bash
pip install pillow numpy
```

---

# Run

```bash
python index.py
```

---

# Output

Generated files:
- TIFF format
- LZW compressed
- Print-ready
- RIP compatible

Example filename:

```text
Colour_Chart_HEX-072e1a_STEP-4_DPI-300.tiff
```

---

# Controls

## Preview
- CTRL + Mouse Wheel → Zoom
- Zoom In / Zoom Out buttons
- Reset Zoom button

## Export
- Save TIFF
- Auto-open after save

## Settings
- Save settings as JSON
- Load saved presets

---

# Compact Fabric Print Mode

The software is optimized to reduce:
- Fabric waste
- Ink usage
- White margins
- Unused spacing

Features:
- Zero outer padding
- 1px separators
- Compact swatches
- Minimal footer
- Maximum printable area usage

---

# Copyright Protection

Every exported TIFF automatically embeds:

© 2026 m.j allied enterprises and YARS.  
All rights reserved.  
Software not to be used without permission of author.

---

# Recommended Workflow

1. Select base colour
2. Choose channels
3. Set step size
4. Preview shades
5. Zoom and inspect
6. Save TIFF
7. Print on fabric
8. Use physical swatch for colour matching

---

# Recommended RIP Settings

For textile workflows:

- TIFF LZW enabled
- Preserve embedded DPI
- No auto-resize
- No colour correction
- Use printer ICC profile
- Use fabric-specific calibration

---

# Suggested Use Cases

- Colour libraries
- Production sampling
- Buyer approvals
- Shade testing
- Printhead calibration
- Fabric colour archives
- Batch consistency checks

---

# Technologies Used

- Python
- Tkinter
- Pillow (PIL)
- NumPy

---

# Author

Developed by:

M.J Allied Enterprises  
and  
YARS

© 2026 All rights reserved.

---

# License

Private proprietary software.

Unauthorized usage, redistribution, resale,
modification, or commercial deployment
without written permission of the author
is strictly prohibited.
