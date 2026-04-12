"""Allow `python -m wick_formatter` as an alias for the CLI."""

from wick_formatter.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
