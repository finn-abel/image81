"""Unit tests for Floyd–Steinberg dithering in :mod:`image81.converter`."""

from PIL import Image

from image81.converter import (
    DARK_CHAR,
    LIGHT_CHAR,
    floyd_steinberg,
    image_to_ascii,
)


def test_dither_only_produces_quant_levels():
    rows = [[i * 16 % 256 for i in range(16)] for _ in range(16)]

    result = floyd_steinberg(rows)

    assert {value for row in result for value in row} <= {0, 255}


def test_dither_preserves_dimensions():
    rows = [[100, 150, 200], [50, 75, 125]]

    result = floyd_steinberg(rows)

    assert len(result) == 2
    assert all(len(row) == 3 for row in result)


def test_gradient_produces_mixture_of_characters():
    # Horizontal gradient from dark to light across a wide image.
    width, height = 64, 8
    image = Image.new("L", (width, height))
    for x in range(width):
        value = round(x / (width - 1) * 255)
        for y in range(height):
            image.putpixel((x, y), value)

    result = image_to_ascii(image, resize=False, dither=True)

    assert DARK_CHAR in result
    assert LIGHT_CHAR in result


def test_dither_output_uses_only_valid_characters():
    width, height = 32, 6
    image = Image.new("L", (width, height))
    for x in range(width):
        for y in range(height):
            image.putpixel((x, y), (x * y) % 256)

    result = image_to_ascii(image, resize=False, dither=True)

    assert set(result) <= {DARK_CHAR, LIGHT_CHAR, "\n"}
