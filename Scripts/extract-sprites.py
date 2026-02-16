#!/usr/bin/env python3
"""Extract individual frames from a sprite sheet."""

import argparse
import os
from PIL import Image


def main():
    parser = argparse.ArgumentParser(description="Extract frames from a sprite sheet")
    parser.add_argument("image", help="Path to the sprite sheet image")
    parser.add_argument("--cols", type=int, default=6, help="Number of columns (default: 6)")
    parser.add_argument("--rows", type=int, default=6, help="Number of rows (default: 6)")
    parser.add_argument("--output", "-o", help="Output directory (default: <image-name>-frames)")
    args = parser.parse_args()

    img = Image.open(args.image).convert("RGBA")
    width, height = img.size
    frame_w = width // args.cols
    frame_h = height // args.rows

    base_name = os.path.splitext(os.path.basename(args.image))[0]
    output_dir = args.output or f"{base_name}-frames"
    os.makedirs(output_dir, exist_ok=True)

    print(f"Image size: {width}x{height}")
    print(f"Frame size: {frame_w}x{frame_h}")
    print(f"Extracting {args.cols * args.rows} frames to {output_dir}/")

    frame_num = 0
    for row in range(args.rows):
        for col in range(args.cols):
            left = col * frame_w
            top = row * frame_h
            frame = img.crop((left, top, left + frame_w, top + frame_h))
            frame.save(os.path.join(output_dir, f"{base_name}-{frame_num:02d}.png"))
            frame_num += 1

    print(f"Done. Extracted {frame_num} frames.")


if __name__ == "__main__":
    main()
