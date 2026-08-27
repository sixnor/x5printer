# X5 Thermal Printer Driver

A Python driver for the X5 BLE thermal printer (384px width).
Originally forked from https://github.com/rbaron/catprinter and modified to support X5.

## Installation
```bash
uv sync
```

## Usage

### Printing Images (`print.py`)
```bash
uv run python print.py <image_path> [options]
```
- `-b, --img-binarization-algo`: Choose binarization algorithm (`mean-threshold`, `floyd-steinberg`, `atkinson`, `halftone`, `none`).
- `-s, --show-preview`: Saves image to `preview.png` for confirmation before printing.
- `-d, --device`: Printer MAC address or advertisement name (e.g., `X5`).
- `-e, --energy`: Thermal energy (0x0000 - 0xffff).
- `-q, --quality`: Print quality/density (0-100). Default: 53.
- `-f, --feed`: Paper feed distance at the end (dot lines). Default: 70.
- `-r, --rotate`: Rotate the image by 0, 90, 180, or 270 degrees before printing. Default: 0.

### Printing Text (`print_txt.py`)
```bash
uv run python print_txt.py <text_file> [options]
```
Strict width checking is enforced. Lines wider than 384px will cause an error.
- `-s, --size`: Font size. Default: 24.
- `--font`: Path to TTF font file.
- `-q, --quality`: Print quality/density (0-100).
- `-e, --energy`: Thermal energy.
- `-f, --feed`: Paper feed distance at the end (dot lines). Default: 70.

## Protocol Notes
- **Resolution**: 384 pixels width.
- **Feed Unit**: 1 dot line = 0.125mm.
- **Checksum**: Custom CRC-8.
- **Opcode 0xA1**: Precision distance-based paper feed.
- **Opcode 0xBD**: Motor speed control.
