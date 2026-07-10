"""Command-line interface for image81.

This module owns argument parsing, validation, output handling, and error
formatting. All image transformation lives in :mod:`image81.converter`; the CLI
only orchestrates it and maps failures to exit codes:

* ``0`` — success
* ``1`` — runtime / file-processing error
* ``2`` — invalid command-line usage (handled by :mod:`argparse`)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .converter import image_to_ascii, load_image
from .errors import Img81Error
from .version import __version__

PROG = "image81"


def _positive_int(value: str) -> int:
    """argparse type: a strictly positive integer."""
    try:
        parsed = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{value}' is not an integer")
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed


def _threshold_int(value: str) -> int:
    """argparse type: an integer in the inclusive range 0..255."""
    try:
        parsed = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{value}' is not an integer")
    if not 0 <= parsed <= 255:
        raise argparse.ArgumentTypeError("must be between 0 and 255")
    return parsed


def _positive_float(value: str) -> float:
    """argparse type: a floating-point value greater than zero."""
    try:
        parsed = float(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{value}' is not a number")
    if parsed <= 0:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return parsed


def build_parser() -> argparse.ArgumentParser:
    """Construct the argument parser for the CLI."""
    parser = argparse.ArgumentParser(
        prog=PROG,
        description="Convert an image to ASCII art using only '1' and '8'.",
    )
    parser.add_argument("input", type=Path, help="path to the input image")
    parser.add_argument(
        "-w",
        "--width",
        type=_positive_int,
        default=80,
        help="output width in characters (default: 80)",
    )
    parser.add_argument(
        "-t",
        "--threshold",
        type=_threshold_int,
        default=128,
        help="grayscale cutoff 0-255 for choosing '1' or '8' (default: 128)",
    )
    parser.add_argument(
        "-i",
        "--invert",
        action="store_true",
        help="invert the mapping (dark -> 1, light -> 8)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="write output to this file instead of standard output",
    )
    parser.add_argument(
        "--aspect-ratio",
        type=_positive_float,
        default=0.5,
        help="terminal character aspect-ratio compensation (default: 0.5)",
    )
    parser.add_argument(
        "--no-resize",
        dest="resize",
        action="store_false",
        help="skip resizing and convert the original dimensions directly",
    )
    parser.add_argument(
        "--auto-threshold",
        action="store_true",
        help="derive the threshold from the image's average brightness",
    )
    parser.add_argument(
        "--dither",
        action="store_true",
        help="apply Floyd-Steinberg dithering before conversion",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"{PROG} {__version__}",
    )
    return parser


def _error(message: str) -> None:
    """Print a user-facing error to standard error."""
    print(f"{PROG}: error: {message}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns a process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        image = load_image(args.input)
        ascii_art = image_to_ascii(
            image,
            width=args.width,
            threshold=args.threshold,
            invert=args.invert,
            aspect_ratio=args.aspect_ratio,
            resize=args.resize,
            auto_threshold=args.auto_threshold,
            dither=args.dither,
        )
    except Img81Error as error:
        _error(str(error))
        return 1

    if args.output is not None:
        try:
            args.output.write_text(ascii_art + "\n", encoding="utf-8")
        except OSError as error:
            reason = error.strerror or str(error)
            _error(f"could not write '{args.output}': {reason}")
            return 1
    else:
        print(ascii_art)

    return 0
