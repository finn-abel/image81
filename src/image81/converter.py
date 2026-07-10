"""Image-to-ASCII conversion logic.

This module is deliberately independent from the command-line interface so the
transformation functions can be unit-tested in isolation. The public entry
point is :func:`image_to_ascii`; the smaller helpers around it are exposed to
make the individual steps testable.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, UnidentifiedImageError

from .errors import ConversionError, ImageLoadError

# Only two glyphs are ever emitted. "8" reads as dense/dark, "1" as sparse/light.
DARK_CHAR = "8"
LIGHT_CHAR = "1"

DEFAULT_THRESHOLD = 128
_QUANT_LEVELS = (0, 255)  # Floyd–Steinberg collapses each pixel to one of these.


def load_image(path: Path) -> Image.Image:
    """Open an image from ``path``, reading it fully before the handle closes.

    Returns a detached copy so the caller can use the image after the ``with``
    block has released the underlying file. Any failure to find, open, or
    identify the file is surfaced as :class:`ImageLoadError`.
    """
    try:
        with Image.open(path) as image:
            image.load()
            return image.copy()
    except (FileNotFoundError, IsADirectoryError):
        raise ImageLoadError(f"could not open image '{path}'")
    except (UnidentifiedImageError, OSError, ValueError):
        raise ImageLoadError(f"could not open image '{path}'")


def to_grayscale(image: Image.Image) -> Image.Image:
    """Convert any supported image mode to single-channel grayscale (``L``).

    Images carrying transparency (RGBA, LA, or palette images with a
    ``transparency`` marker) are composited onto a white background first, so
    transparent regions become light rather than defaulting to black.
    """
    has_alpha = image.mode in ("RGBA", "LA") or (
        image.mode == "P" and "transparency" in image.info
    )

    if has_alpha:
        rgba = image.convert("RGBA")
        background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        composited = Image.alpha_composite(background, rgba)
        return composited.convert("L")

    return image.convert("L")


def calculate_output_size(
    original_width: int,
    original_height: int,
    output_width: int,
    aspect_ratio: float,
) -> tuple[int, int]:
    """Compute the resized ``(width, height)`` in characters.

    The height accounts for terminal characters being taller than they are
    wide via ``aspect_ratio`` and is clamped to a minimum of ``1`` so a very
    wide, short image never collapses to zero rows.
    """
    if original_width <= 0 or original_height <= 0:
        raise ConversionError("image has invalid dimensions")
    if output_width < 1:
        raise ConversionError("width must be a positive integer")
    if aspect_ratio <= 0:
        raise ConversionError("aspect-ratio must be greater than zero")

    output_height = round(
        original_height * output_width / original_width * aspect_ratio
    )
    return output_width, max(1, output_height)


def _flatten(image: Image.Image) -> list[int]:
    """Return a flat list of pixel values, across Pillow versions.

    ``Image.getdata`` is deprecated in Pillow 14 in favour of
    ``get_flattened_data``; prefer the newer API when it is available.
    """
    flatten = getattr(image, "get_flattened_data", None)
    if callable(flatten):
        return list(flatten())
    return list(image.getdata())


def _rows_from_image(image: Image.Image) -> list[list[int]]:
    """Return grayscale pixel brightness as a list of rows."""
    width, height = image.width, image.height
    data = _flatten(image)
    return [data[row * width : (row + 1) * width] for row in range(height)]


def floyd_steinberg(
    rows: list[list[int]], threshold: int = DEFAULT_THRESHOLD
) -> list[list[int]]:
    """Floyd–Steinberg dither a grid of 0–255 brightness values.

    Returns a new grid where every value is one of :data:`_QUANT_LEVELS`
    (``0`` or ``255``). Quantization error is diffused to neighbouring pixels
    using the classic 7/16, 3/16, 5/16, 1/16 weights, simulating intermediate
    shades with only two output levels. Implemented directly to avoid adding a
    dependency, and kept free of any ASCII concerns so it can be tested alone.
    """
    height = len(rows)
    width = len(rows[0]) if height else 0

    # Work on a mutable float copy so diffused error can accumulate.
    buffer = [[float(value) for value in row] for row in rows]
    result = [[0] * width for _ in range(height)]

    for y in range(height):
        for x in range(width):
            old_value = buffer[y][x]
            new_value = 255 if old_value >= threshold else 0
            result[y][x] = new_value
            error = old_value - new_value

            if x + 1 < width:
                buffer[y][x + 1] += error * 7 / 16
            if y + 1 < height:
                if x - 1 >= 0:
                    buffer[y + 1][x - 1] += error * 3 / 16
                buffer[y + 1][x] += error * 5 / 16
                if x + 1 < width:
                    buffer[y + 1][x + 1] += error * 1 / 16

    return result


def _average_brightness(rows: list[list[int]]) -> float:
    """Mean pixel brightness across every row, used for auto-thresholding."""
    total = sum(sum(row) for row in rows)
    count = sum(len(row) for row in rows)
    return total / count if count else DEFAULT_THRESHOLD


def _rows_to_ascii(dark_mask: list[list[bool]], invert: bool) -> str:
    """Turn a boolean dark/light mask into the final multiline string."""
    dark_char, light_char = (DARK_CHAR, LIGHT_CHAR)
    if invert:
        dark_char, light_char = light_char, dark_char

    lines = [
        "".join(dark_char if is_dark else light_char for is_dark in row)
        for row in dark_mask
    ]
    return "\n".join(lines)


def image_to_ascii(
    image: Image.Image,
    *,
    width: int = 80,
    threshold: int = DEFAULT_THRESHOLD,
    invert: bool = False,
    aspect_ratio: float = 0.5,
    resize: bool = True,
    auto_threshold: bool = False,
    dither: bool = False,
) -> str:
    """Convert a Pillow image into ``1``/``8`` ASCII art.

    Args:
        image: Source image in any Pillow-supported mode.
        width: Output width in characters (must be positive).
        threshold: Brightness cutoff in ``0..255``; pixels below become ``8``.
        invert: Swap the dark/light mapping.
        aspect_ratio: Terminal character height compensation (must be > 0).
        resize: When ``False``, keep the source dimensions.
        auto_threshold: Derive the threshold from mean brightness of the
            resized image; takes precedence over ``threshold`` when set.
        dither: Apply Floyd–Steinberg dithering before thresholding.

    Returns:
        A newline-joined string containing only ``1``, ``8``, and newlines,
        with no trailing whitespace or trailing newline.
    """
    if width < 1:
        raise ConversionError("width must be a positive integer")
    if not 0 <= threshold <= 255:
        raise ConversionError("threshold must be between 0 and 255")
    if aspect_ratio <= 0:
        raise ConversionError("aspect-ratio must be greater than zero")

    grayscale = to_grayscale(image)

    if resize:
        out_width, out_height = calculate_output_size(
            grayscale.width, grayscale.height, width, aspect_ratio
        )
        grayscale = grayscale.resize((out_width, out_height))

    rows = _rows_from_image(grayscale)
    if not rows or not rows[0]:
        raise ConversionError("image has no pixels to convert")

    effective_threshold: float = (
        _average_brightness(rows) if auto_threshold else threshold
    )

    if dither:
        quantized = floyd_steinberg(rows, round(effective_threshold))
        dark_mask = [[value == 0 for value in row] for row in quantized]
    else:
        dark_mask = [
            [pixel < effective_threshold for pixel in row] for row in rows
        ]

    return _rows_to_ascii(dark_mask, invert)
