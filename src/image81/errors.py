"""Project-specific exception hierarchy for image81.

Keeping the hierarchy small lets the CLI catch a single base class and turn any
expected failure into a clean, user-facing message instead of a traceback.
"""


class Img81Error(Exception):
    """Base class for all expected image81 errors."""


class ImageLoadError(Img81Error):
    """Raised when an image cannot be found, opened, or identified."""


class ConversionError(Img81Error):
    """Raised when conversion parameters or image data are invalid."""
