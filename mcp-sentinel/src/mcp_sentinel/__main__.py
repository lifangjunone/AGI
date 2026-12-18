"""Allow ``python -m mcp_sentinel`` without installing the console script."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
