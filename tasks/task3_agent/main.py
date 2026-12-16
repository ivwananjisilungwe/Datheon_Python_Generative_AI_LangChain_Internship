"""Task 3 CLI entry point — foundation stub.

The autonomous agent (planner, tools, memory, loop bounds) is implemented
in DATHEON-GENAI-03. Safe calculator + bounded file reader already exist
in datheon.tools. See ROADMAP.md.
"""

import argparse
import sys


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Task 3: autonomous agent (stub, Phase 03)")
    parser.add_argument("--task", default=None)
    parser.add_argument("--mock", action="store_true")
    parser.parse_args(argv)
    print("Task 3 foundation stub — agent arrives in DATHEON-GENAI-03.")  # noqa: T201
    return 0


if __name__ == "__main__":
    sys.exit(main())
