```text
111188111111111111111111111111111111111111111111111888888881111888811111
111188811888888888881118888888111888888811188888111888118811188888811111
111188818888188811888111888888118881188818888188881888888811111188811111
111188818881188811888118881888118881188818888188811888118881111188811111
111188811881188811888118888888111888188811188888111188888811111188811111
111111111111111111111111111111118888888811111111111111111111111111111111
```

Turn images into very committed `1` and `8` art.

This is a tiny Python CLI that takes an image and prints a two-character ASCII
version of it. That is it.

## Install

```bash
python3 -m pip install -e .
```

For tests too:

```bash
python3 -m pip install -e ".[dev]"
```

## Use

```bash
image81 horse.png
```

Make it wider:

```bash
image81 horse.png --width 120
```

Write it to a file:

```bash
image81 horse.png --output horse.txt
```

Try the fancy-ish modes:

```bash
image81 horse.png --auto-threshold
image81 horse.png --dither
image81 horse.png --invert
```

You can also run it as a module:

```bash
python3 -m image81 horse.png
```

## More Details

The practical-but-less-fun notes live in [docs/usage-notes.md](docs/usage-notes.md):
all flags, exit codes, thresholding, dithering, transparency behavior, and the
other little decisions hiding under the hood.

## Development

```bash
python3 -m pip install -e ".[dev]"
pytest
```

## License

MIT - see [LICENSE](LICENSE).
