"""Tests for the command-line interface in :mod:`image81.cli`."""

import subprocess
import sys

import pytest
from PIL import Image

from image81.cli import main
from image81.version import __version__


@pytest.fixture
def sample_image(tmp_path):
    """Write a small PNG to a temp dir and return its path."""
    path = tmp_path / "sample.png"
    image = Image.new("RGB", (8, 8), (0, 0, 0))
    image.save(path)
    return path


def test_help_exits_zero(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--help"])

    assert exc.value.code == 0
    assert "usage" in capsys.readouterr().out.lower()


def test_version_prints_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])

    assert exc.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_valid_image_prints_ascii(sample_image, capsys):
    exit_code = main([str(sample_image), "--width", "8"])

    output = capsys.readouterr().out
    assert exit_code == 0
    assert set(output.strip()) <= {"1", "8", "\n"}
    assert "8" in output


def test_output_flag_creates_file(sample_image, tmp_path):
    out_path = tmp_path / "result.txt"

    exit_code = main([str(sample_image), "--width", "8", "--output", str(out_path)])

    assert exit_code == 0
    assert out_path.exists()
    content = out_path.read_text(encoding="utf-8")
    assert content.endswith("\n")
    assert not content.endswith("\n\n")


def test_invalid_width_is_rejected(sample_image):
    with pytest.raises(SystemExit) as exc:
        main([str(sample_image), "--width", "0"])

    assert exc.value.code == 2


def test_invalid_threshold_is_rejected(sample_image):
    with pytest.raises(SystemExit) as exc:
        main([str(sample_image), "--threshold", "300"])

    assert exc.value.code == 2


def test_missing_image_returns_error(tmp_path, capsys):
    missing = tmp_path / "does-not-exist.png"

    exit_code = main([str(missing)])

    assert exit_code == 1
    assert "error" in capsys.readouterr().err.lower()


def test_non_image_file_returns_error(tmp_path, capsys):
    text_file = tmp_path / "notanimage.txt"
    text_file.write_text("just some text", encoding="utf-8")

    exit_code = main([str(text_file)])

    assert exit_code == 1
    assert "error" in capsys.readouterr().err.lower()


def test_runtime_error_has_no_traceback(tmp_path, capsys):
    missing = tmp_path / "missing.png"

    exit_code = main([str(missing)])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "Traceback" not in captured.err


def test_invert_flag_swaps_output(sample_image, capsys):
    main([str(sample_image), "--width", "8", "--invert"])

    # Black image inverted -> all light characters.
    output = capsys.readouterr().out.strip()
    assert set(output) <= {"1", "\n"}


def test_module_entry_point_runs(sample_image):
    result = subprocess.run(
        [sys.executable, "-m", "image81", str(sample_image), "--width", "8"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert set(result.stdout.strip()) <= {"1", "8", "\n"}
