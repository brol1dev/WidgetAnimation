#!/usr/bin/env python3
"""
Generate SVG-in-OpenType color fonts from animation frame PNGs.

Clones a CatFont template, replaces SVG table content and name table
entries for each new font. Each frame PNG is resized, quantized, and
converted to SVG using horizontal run-length colored rectangles.

Usage (Abby animation, 24 fonts @ 12 FPS, cartoon style):
    python3 Scripts/generate_fonts.py \
        --frames-dir abby-hi-frames \
        --template Widget/Fonts/CatFont0-Regular.ttf \
        --output-dir Widget/Fonts \
        --prefix AbbyFont \
        --font-count 24 \
        --pixel-w 100 --pixel-h 110 \
        --max-colors 32 \
        --bg-color '#f2f2f7' \
        --resample lanczos

Key constraints:
    - font-count must equal 2 * FPS (blink cycle = 2 seconds)
    - WidgetKit supports ~24-32 fonts max (view complexity limit)
    - Use --bg-color to prevent frame bleed-through in the ZStack
    - --mode png does NOT work on iOS (CoreText ignores <image> in SVG)
"""

from __future__ import annotations

import argparse
import base64
import os
import sys
from io import BytesIO
from pathlib import Path

from fontTools.ttLib import TTFont
from PIL import Image


def load_frames(frames_dir: str) -> list[Image.Image]:
    """Load all PNG frames sorted by filename."""
    frames_dir = Path(frames_dir)
    paths = sorted(frames_dir.glob("*.png"))
    if not paths:
        sys.exit(f"Error: No PNG files found in {frames_dir}")
    frames = [Image.open(p).convert("RGBA") for p in paths]
    print(f"Loaded {len(frames)} frames from {frames_dir}")
    return frames


def resize_and_quantize(img: Image.Image, target_w: int = 36, target_h: int = 40,
                        max_colors: int = 16, resample: str = "lanczos") -> Image.Image:
    """Resize frame and quantize colors. Use resample='nearest' for pixel art, 'lanczos' for smooth."""
    resample_filter = Image.NEAREST if resample == "nearest" else Image.LANCZOS
    resized = img.resize((target_w, target_h), resample_filter)
    # Quantize: convert to palette mode then back to RGBA
    # First, separate alpha channel
    rgb = resized.convert("RGB")
    alpha = resized.split()[3]
    quantized_rgb = rgb.quantize(colors=max_colors, method=Image.Quantize.MEDIANCUT)
    quantized_rgba = quantized_rgb.convert("RGBA")
    # Restore binary alpha (threshold at 128)
    pixels = list(quantized_rgba.getdata())
    alpha_pixels = list(alpha.getdata())
    new_pixels = []
    for (r, g, b, _), a in zip(pixels, alpha_pixels):
        new_pixels.append((r, g, b, 255 if a >= 128 else 0))
    result = Image.new("RGBA", (target_w, target_h))
    result.putdata(new_pixels)
    return result


def image_to_svg(img: Image.Image, glyph_id: str, svg_size: int = 500,
                 bg_color: str | None = None) -> str:
    """Convert a pixel-art RGBA image to an SVG using horizontal run-length colored rectangles.

    If bg_color is provided (e.g. "#ffffff"), a full-coverage background rect is added
    so the glyph is fully opaque — required for the blink-mask stacking technique.
    """
    w, h = img.size
    pixel_w = svg_size / w
    pixel_h = svg_size / h

    # Group pixels by color using horizontal runs
    color_runs: dict[str, list[tuple[int, int, int]]] = {}  # hex_color -> [(x, y, run_length)]

    for y in range(h):
        x = 0
        while x < w:
            r, g, b, a = img.getpixel((x, y))
            if a == 0:
                x += 1
                continue
            hex_color = f"#{r:02x}{g:02x}{b:02x}"
            # Find run length
            run = 1
            while x + run < w:
                nr, ng, nb, na = img.getpixel((x + run, y))
                if na == 0 or f"#{nr:02x}{ng:02x}{nb:02x}" != hex_color:
                    break
                run += 1
            if hex_color not in color_runs:
                color_runs[hex_color] = []
            color_runs[hex_color].append((x, y, run))
            x += run

    # Build SVG with path elements grouped by color
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_size}" height="{svg_size}" id="{glyph_id}">']
    parts.append(f'<g transform=" translate(0 -{svg_size})">')

    # Opaque background rect so the glyph fully covers frames below in the ZStack
    if bg_color:
        parts.append(f'<path fill="{bg_color}" d="M0 0h{svg_size}v{svg_size}H0z"/>')

    for color, runs in color_runs.items():
        # Build a single path with all rectangles of this color
        d_parts = []
        for rx, ry, run_len in runs:
            px = round(rx * pixel_w)
            py = round(ry * pixel_h)
            pw = round((rx + run_len) * pixel_w) - px
            ph = round((ry + 1) * pixel_h) - py
            # SVG rect as path: M x y h w v h H x Z (simplified)
            d_parts.append(f"M{px} {py}h{pw}v{ph}H{px}z")
        parts.append(f'<path fill="{color}" d="{"".join(d_parts)}"/>')

    parts.append("</g></svg>")
    return "".join(parts)


def image_to_svg_png(img: Image.Image, glyph_id: str, svg_size: int = 500,
                     bg_color: str | None = None) -> str:
    """Convert an RGBA image to an SVG with an embedded base64 PNG.

    Much smaller than colored rectangles for smooth/cartoon art.
    """
    buf = BytesIO()
    img.save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"'
             f' width="{svg_size}" height="{svg_size}" id="{glyph_id}">']
    parts.append(f'<g transform="translate(0 -{svg_size})">')

    if bg_color:
        parts.append(f'<rect fill="{bg_color}" width="{svg_size}" height="{svg_size}"/>')

    parts.append(f'<image width="{svg_size}" height="{svg_size}"'
                 f' href="data:image/png;base64,{b64}"/>')

    parts.append("</g></svg>")
    return "".join(parts)


def update_name_table(font: TTFont, prefix: str, index: int):
    """Update font name table entries for the new font identity."""
    family = f"{prefix}{index}"
    ps_name = f"{family}-Regular"
    full_name = f"{family} Regular"
    unique_id = f"1.000;UKWN;{ps_name}"

    name_table = font["name"]
    replacements = {
        1: family,       # Font Family
        2: "Regular",    # Font Subfamily
        3: unique_id,    # Unique ID
        4: full_name,    # Full Name
        5: "Version 1.000",
        6: ps_name,      # PostScript Name
        16: family,      # Typographic Family
        17: "Regular",   # Typographic Subfamily
    }

    for record in name_table.names:
        if record.nameID in replacements:
            record.string = replacements[record.nameID]


def generate_fonts(frames_dir: str, template_path: str, output_dir: str,
                   prefix: str, font_count: int, pixel_w: int = 36,
                   pixel_h: int = 40, max_colors: int = 16,
                   bg_color: str | None = None, resample: str = "lanczos",
                   mode: str = "rects"):
    """Generate font files from animation frames."""
    frames = load_frames(frames_dir)
    total_frames = len(frames)

    print(f"Configuration: {font_count} fonts, {total_frames} total frames, mode: {mode}")
    print(f"Frame size: {pixel_w}x{pixel_h}, max colors: {max_colors}, resample: {resample}")
    print(f"Frames per font (glyph positions): 15")
    print()

    # Load template to determine SVG entry structure
    template = TTFont(template_path)
    svg_table = template["SVG "]
    num_positions = len(svg_table.docList)  # 15 glyph positions
    print(f"Template has {num_positions} SVG entries (GIDs {svg_table.docList[0][1]}-{svg_table.docList[-1][2]})")

    # Pre-process all frames
    print("Processing frames...")
    processed = [resize_and_quantize(frame, pixel_w, pixel_h, max_colors, resample) for frame in frames]

    # Choose SVG converter
    svg_fn = image_to_svg_png if mode == "png" else image_to_svg

    # Generate each font
    total_size = 0
    for f_idx in range(font_count):
        font = TTFont(template_path)

        # Update name table
        update_name_table(font, prefix, f_idx)

        # Build SVG entries for each glyph position
        new_doc_list = []
        for p_idx in range(num_positions):
            # Frame mapping: position P, font F -> source frame (P * font_count + F) % total_frames
            src_frame = (p_idx * font_count + f_idx) % total_frames
            gid = svg_table.docList[p_idx][1]  # Reuse same GID
            glyph_id = f"glyph{gid}"

            svg_str = svg_fn(processed[src_frame], glyph_id, bg_color=bg_color)
            new_doc_list.append((svg_str, gid, gid))

        font["SVG "].docList = new_doc_list

        # Write output
        out_path = os.path.join(output_dir, f"{prefix}{f_idx}-Regular.ttf")
        font.save(out_path)
        file_size = os.path.getsize(out_path)
        total_size += file_size
        print(f"  {prefix}{f_idx}-Regular.ttf: {file_size:,} bytes, {num_positions} SVG entries")

    print(f"\nGenerated {font_count} fonts in {output_dir}")
    print(f"Total size: {total_size:,} bytes ({total_size / 1024 / 1024:.1f} MB)")


def main():
    parser = argparse.ArgumentParser(description="Generate SVG-in-OpenType color fonts from animation frames")
    parser.add_argument("--frames-dir", required=True, help="Directory containing frame PNGs")
    parser.add_argument("--template", required=True, help="Template TTF font path")
    parser.add_argument("--output-dir", required=True, help="Output directory for generated fonts")
    parser.add_argument("--prefix", required=True, help="Font name prefix (e.g. AbbyFont)")
    parser.add_argument("--font-count", type=int, required=True, help="Number of fonts to generate")
    parser.add_argument("--pixel-w", type=int, default=36, help="Pixel art width")
    parser.add_argument("--pixel-h", type=int, default=40, help="Pixel art height")
    parser.add_argument("--max-colors", type=int, default=16, help="Max colors for quantization")
    parser.add_argument("--bg-color", default=None,
                        help="Hex background color (e.g. '#ffffff') to make glyphs fully opaque")
    parser.add_argument("--resample", default="lanczos", choices=["lanczos", "nearest"],
                        help="Resampling method: lanczos (smooth) or nearest (pixel art)")
    parser.add_argument("--mode", default="rects", choices=["rects", "png"],
                        help="SVG mode: rects (colored rectangles) or png (embedded PNG image)")
    args = parser.parse_args()

    generate_fonts(
        frames_dir=args.frames_dir,
        template_path=args.template,
        output_dir=args.output_dir,
        prefix=args.prefix,
        font_count=args.font_count,
        pixel_w=args.pixel_w,
        pixel_h=args.pixel_h,
        max_colors=args.max_colors,
        bg_color=args.bg_color,
        resample=args.resample,
        mode=args.mode,
    )


if __name__ == "__main__":
    main()
