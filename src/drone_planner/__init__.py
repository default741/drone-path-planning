"""Grid-based drone path planning among moving obstacles (a 2-D simulation).

The package keeps two sets of rules side by side:

* ``ORIGINAL_RULES`` reproduces the course submission path for path.
* ``CORRECTED_RULES`` fixes the bugs found when the project was audited.
"""

from drone_planner.config import (
    CORRECTED_RULES,
    ORIGINAL_RULES,
    Rules,
    SimulationConfig,
)
from drone_planner.simulation import SimulationResult, run_simulation

__version__ = "1.0.0"

__all__ = [
    "CORRECTED_RULES",
    "ORIGINAL_RULES",
    "Rules",
    "SimulationConfig",
    "SimulationResult",
    "run_simulation",
]
