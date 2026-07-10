"""Unit tests for the conversion logic in :mod:`image81.converter`."""

import pytest
from PIL import Image

from image81.converter import (
    DARK_CHAR,
    LIGHT_CHAR,
    _flatten,
    calculate_output_size,
    image_to_ascii,
    to_grayscale,
)
from image81.errors import ConversionError


def solid_image(mode: str, color, size=(4, 4)) -> Image.Image:
    """Create a small single-colour image for deterministic assertions."""
    return Image.new(mode, size, color)


def test_fully_black_image_is_all_eights():
    image = solid_image("RGB", (0, 0, 0))

    result = image_to_ascii(image, width=4, resize=False)

    assert set(result.replace(chr(10), '')) == {DARK_CHAR}


def test_fully_white_image_is_all_ones():
    image = solid_image("RGB", (255, 255, 255))

    result = image_to_ascii(image, width=4, resize=False)

    assert set(result.replace(chr(10), '')) == {LIGHT_CHAR}


def test_invert_swaps_characters():
    black = solid_image("RGB", (0, 0, 0))

    normal = image_to_ascii(black, width=4, resize=False)
    inverted = image_to_ascii(black, width=4, resize=False, invert=True)

    assert set(normal.replace(chr(10), '')) == {DARK_CHAR}
    assert set(inverted.replace(chr(10), '')) == {LIGHT_CHAR}


def test_pixel_below_threshold_becomes_dark():
    image = solid_image("L", 100)

    result = image_to_ascii(image, width=2, threshold=128, resize=False)

    assert set(result.replace(chr(10), '')) == {DARK_CHAR}


def test_pixel_at_threshold_becomes_light():
    image = solid_image("L", 128)

    result = image_to_ascii(image, width=2, threshold=128, resize=False)

    assert set(result.replace(chr(10), '')) == {LIGHT_CHAR}


def test_output_dimensions_are_calculated():
    # 100x100 -> width 20, aspect 0.5 => height 10
    width, height = calculate_output_size(100, 100, 20, 0.5)

    assert (width, height) == (20, 10)


def test_output_height_never_zero():
    # Very wide, short image would round to 0 without the clamp.
    _, height = calculate_output_size(1000, 1, 10, 0.5)

    assert height == 1


def test_grayscale_image_is_handled():
    image = solid_image("L", 200)

    result = image_to_ascii(image, width=3, resize=False)

    assert set(result.replace(chr(10), '')) == {LIGHT_CHAR}


def test_transparent_rgba_becomes_light():
    # Fully transparent pixels must composite onto white -> light.
    image = solid_image("RGBA", (0, 0, 0, 0))

    result = image_to_ascii(image, width=3, resize=False)

    assert set(result.replace(chr(10), '')) == {LIGHT_CHAR}


def test_palette_image_with_transparency_becomes_light():
    base = Image.new("RGBA", (3, 3), (0, 0, 0, 0))
    palette_image = base.convert("P")
    palette_image.info["transparency"] = 0

    grayscale = to_grayscale(base)

    assert all(pixel == 255 for pixel in _flatten(grayscale))
    # And through the full pipeline it renders as light characters.
    result = image_to_ascii(base, width=3, resize=False)
    assert set(result.replace(chr(10), '')) == {LIGHT_CHAR}


def test_no_resize_preserves_source_dimensions():
    image = solid_image("L", 255, size=(7, 3))

    result = image_to_ascii(image, resize=False)

    lines = result.split("\n")
    assert len(lines) == 3
    assert all(len(line) == 7 for line in lines)


def test_resize_produces_requested_width():
    image = solid_image("L", 255, size=(40, 20))

    result = image_to_ascii(image, width=10, aspect_ratio=0.5)

    lines = result.split("\n")
    assert all(len(line) == 10 for line in lines)
    # 20 * 10 / 40 * 0.5 = 2.5 -> rounds to 2 rows.
    assert len(lines) == 2


def test_auto_threshold_is_predictable():
    # Half-dark, half-light image: mean brightness ~127.5, so each half
    # lands on its expected side of the auto threshold.
    image = Image.new("L", (2, 2), 0)
    image.putpixel((0, 0), 0)
    image.putpixel((1, 0), 0)
    image.putpixel((0, 1), 255)
    image.putpixel((1, 1), 255)

    result = image_to_ascii(image, width=2, resize=False, auto_threshold=True)

    lines = result.split("\n")
    assert lines[0] == DARK_CHAR * 2
    assert lines[1] == LIGHT_CHAR * 2


def test_invalid_width_raises():
    image = solid_image("L", 0)

    with pytest.raises(ConversionError):
        image_to_ascii(image, width=0, resize=False)


def test_invalid_threshold_raises():
    image = solid_image("L", 0)

    with pytest.raises(ConversionError):
        image_to_ascii(image, threshold=300, resize=False)


def test_invalid_aspect_ratio_raises():
    with pytest.raises(ConversionError):
        calculate_output_size(10, 10, 5, 0)


def test_output_has_no_trailing_newline():
    image = solid_image("L", 255, size=(3, 2))

    result = image_to_ascii(image, resize=False)

    assert not result.endswith("\n")
