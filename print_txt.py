#!/usr/bin/env python3
import argparse
import asyncio
import logging
import sys
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from catprinter import logger
from catprinter.cmds import cmds_print_img
from catprinter.ble import run_ble

# Default font path - use font from assets folder
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FONT = os.path.join(SCRIPT_DIR, "assets", "DejaVuSansMNerdFontMono-Regular.ttf")
PRINT_WIDTH = 384

def parse_args():
    args = argparse.ArgumentParser(
        description='Print a text file to the thermal printer with strict width checking.')
    args.add_argument('filename', type=str, help='Path to the text file')
    args.add_argument('-d', '--device', type=str, default='',
                      help='BLE Address or name of the printer')
    args.add_argument('-s', '--size', type=int, default=24,
                      help='Font size (default: 24)')
    args.add_argument('-q', '--quality', type=int, default=53,
                      help="Print quality/density (0-100). Default 53.")
    args.add_argument('-e', '--energy', type=lambda h: int(h.removeprefix("0x"), 16),
                      default="0xffff", help="Thermal energy (0x0000-0xffff). Default 0xffff.")
    args.add_argument('--font', type=str, default=DEFAULT_FONT,
                      help=f'Path to a TTF font file (default: {DEFAULT_FONT})')
    args.add_argument('-f', '--feed', type=int, default=70,
                      help="Paper feed amount at the end of print (dot lines). Default 0.")
    
    return args.parse_args()

def configure_logger(log_level):
    logger.setLevel(log_level)
    h = logging.StreamHandler(sys.stdout)
    h.setLevel(log_level)
    logger.addHandler(h)

def render_text(text_lines, font_path, font_size):
    try:
        font = ImageFont.truetype(font_path, font_size)
    except IOError:
        logger.error(f"Could not load font: {font_path}")
        sys.exit(1)

    # Temporary image for measuring
    temp_img = Image.new('1', (PRINT_WIDTH, 1))
    draw = ImageDraw.Draw(temp_img)

    valid_lines = []
    total_height = 0
    line_spacing = 4 # Extra pixels between lines

    for i, line in enumerate(text_lines):
        line = line.rstrip('\n')
        
        # Measure line width
        bbox = draw.textbbox((0, 0), line, font=font)
        width = bbox[2] - bbox[0]
        height = bbox[3] - bbox[1]
        
        # Check standard height if bbox height is weird (sometimes happens with empty lines)
        if height == 0:
             # Get height of a standard character
             bbox = draw.textbbox((0, 0), "Aj", font=font)
             height = bbox[3] - bbox[1]

        if width > PRINT_WIDTH:
            logger.error(f"❌ Line {i+1} is too long!")
            logger.error(f"   Line content: '{line}'")
            logger.error(f"   Width: {width}px > {PRINT_WIDTH}px")
            sys.exit(1)
        
        valid_lines.append((line, height))
        total_height += height + line_spacing

    # Create final image (White background)
    # Height must be at least 1
    if total_height == 0:
        total_height = 1
        
    img = Image.new('1', (PRINT_WIDTH, total_height), color=1) # 1 = White
    draw = ImageDraw.Draw(img)

    y = 0
    for line, height in valid_lines:
        draw.text((0, y), line, font=font, fill=0) # 0 = Black
        y += height + line_spacing

    return img

def main():
    args = parse_args()
    configure_logger(logging.INFO)

    if not os.path.exists(args.filename):
        logger.error(f"File not found: {args.filename}")
        sys.exit(1)

    with open(args.filename, 'r') as f:
        lines = f.readlines()

    logger.info(f"Scanning {len(lines)} lines for width violations...")
    
    # Render text to PIL Image
    pil_image = render_text(lines, args.font, args.size)
    
    logger.info("✅ Text fits within width constraints.")
    
    # Convert PIL image (1 bit) to numpy boolean array
    # PIL 1-bit: 0=Black, 1=White (if loaded as convert('1')) or created with color=1
    # We constructed it with color=1 (White) and drew with fill=0 (Black).
    # numpy conversion:
    # We want True for Black (ink), False for White (paper).
    # np.array(pil_image) -> False(0) for black?, True(1) for white?
    # Let's check:
    # In '1' mode, 0 is usually black and 1 is white.
    # We want inverted boolean.
    
    # Let's be explicit and convert to 'L' (8-bit) to be safe then threshold or check usage.
    # Actually, converting '1' to numpy usually gives boolean.
    # If 0 is black, we want True. So `array == 0`.
    
    img_array = np.array(pil_image)
    
    # If img_array[0,0] is True (1, white), we want False.
    # If img_array is False (0, black), we want True.
    # So we want `~img_array` (formatted as bool).
    
    # Check if array is bool or uint8
    if img_array.dtype == bool:
        # Assuming 1=White=Paper=False, 0=Black=Ink=True
        # If Pillow: 1 (White), 0 (Black).
        # We need True for Ink (Black).
        # So we need values where it is 0.
        # ~True = False. ~1 = 0.
        # Wait. 1 is White. We want False. 
        # 0 is Black. We want True.
        # So `not val`.
        bin_image = ~img_array
    else:
        # If it's uint8 (0 or 255)
        # 255 (White) -> False
        # 0 (Black) -> True
        bin_image = img_array < 128

    logger.info(f"Generated image size: {bin_image.shape}")

    data = cmds_print_img(bin_image, energy=args.energy,
                          quality=args.quality, finish_feed=args.feed)

    asyncio.run(run_ble(data, device=args.device))

if __name__ == '__main__':
    main()
