# image81 Usage Notes

`image81` is a small command-line tool that converts an image into ASCII art
using only two characters: `1` and `8`.

It loads PNG, JPEG, and other common image formats with
[Pillow](https://python-pillow.org/), converts the image to grayscale, resizes
it to a terminal-friendly resolution, and prints each pixel as either `1`
(light) or `8` (dark).

## Requirements

- Python 3.11 or newer
- Pillow, installed automatically as a project dependency

## Command-Line Options

| Option | Description | Default |
| --- | --- | --- |
| `INPUT` | Path to the input image (required) | - |
| `-w, --width WIDTH` | Output width in characters (positive integer) | `80` |
| `-t, --threshold VALUE` | Grayscale cutoff `0`-`255` | `128` |
| `-i, --invert` | Invert the dark/light mapping | off |
| `-o, --output PATH` | Write to a text file instead of stdout | stdout |
| `--aspect-ratio VALUE` | Terminal character height compensation (`> 0`) | `0.5` |
| `--no-resize` | Convert the original dimensions directly | off |
| `--auto-threshold` | Derive the threshold from average brightness | off |
| `--dither` | Apply Floyd-Steinberg dithering | off |
| `--version` | Print the version and exit | - |

## Examples

```bash
image81 horse.png
image81 horse.png --width 120
image81 horse.png --threshold 100
image81 horse.png --invert
image81 horse.png --output horse.txt
image81 horse.png --auto-threshold
image81 horse.png --dither
image81 horse.png --width 120 --threshold 110 --output horse.txt
```

## How It Works

### Thresholding

Each grayscale pixel is compared against the threshold:

```text
brightness < threshold  -> 8   (dark)
brightness >= threshold -> 1   (light)
```

A lower threshold produces fewer `8`s, because only the darkest pixels stay
dark. A higher threshold produces more.

### Aspect-Ratio Correction

Terminal characters are usually taller than they are wide, so an image printed
at its raw pixel proportions can look vertically stretched. The output height is
scaled by `--aspect-ratio`, which defaults to `0.5`.

```text
output_height = original_height * output_width / original_width * aspect_ratio
```

The result is rounded and clamped to a minimum of one row.

### Inverted Mode

By default, dark areas become `8` and light areas become `1`. `--invert` swaps
that mapping so dark areas become `1` and light areas become `8`, which can be
useful for light-on-dark terminals.

### Automatic Thresholding

`--auto-threshold` ignores `--threshold` and uses the average brightness of the
resized grayscale image as the cutoff. This adapts the split to each image
instead of relying on a fixed value.

### Dithering

`--dither` applies Floyd-Steinberg dithering before thresholding. Instead of a
plain hard cutoff, quantization error is diffused to neighboring pixels, which
simulates intermediate shades using only `1` and `8`. It tends to preserve more
detail in gradients and photographs.

## Supported Formats

RGB, RGBA, grayscale, and palette images are all handled. Transparent areas are
composited onto white first, so they read as light (`1`).

Two things to note:

- For animated or multi-page files (animated GIF, multi-page TIFF), only the
  first frame is converted.
- Format support depends on your Pillow build; the standard install covers all
  of the above. Anything Pillow can't decode fails cleanly with
  `image81: error: could not open image '...'` rather than a traceback.

## Transparency

Images with an alpha channel, including RGBA, LA, and palette images with
transparency, are composited onto a white background before conversion. That
means transparent regions become light (`1`) rather than unexpectedly dark.

## Exit Codes

| Code | Meaning |
| --- | --- |
| `0` | Success |
| `1` | Runtime or file-processing error, such as an unreadable image |
| `2` | Invalid command-line usage |

Ordinary user errors are reported as a single-line message on stderr rather
than a Python traceback.

## Scope and Limitations

`image81` is a focused, single-purpose tool. It intentionally does not include
color output, custom character ramps beyond `1` and `8`, animation, or a
graphical interface. Very small source images may lose detail when resized; use
`--no-resize` to convert them at their native dimensions.
