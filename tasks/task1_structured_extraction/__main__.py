"""Allow ``python -m tasks.task1_structured_extraction`` (package form)."""

import sys

from .main import main

if __name__ == "__main__":
    sys.exit(main())
