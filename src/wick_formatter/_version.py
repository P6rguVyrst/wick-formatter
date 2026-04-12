"""Single-source version from package metadata."""

from importlib.metadata import version, PackageNotFoundError

try:
    __version__ = version("wick-formatter")
except PackageNotFoundError:
    __version__ = "0.0.0+unknown"
