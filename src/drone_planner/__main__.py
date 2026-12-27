"""Allow ``python -m drone_planner``."""

import sys

from drone_planner.cli import main

if __name__ == "__main__":
    sys.exit(main())
