"""Step 8.7: the interpretation and manipulation evaluations, document analysis 1.1.0 against 1.2.0.

The tools, datasets and labels are those of the earlier steps; only the compared versions change.

    python -m evaluation.tools.run_step87_benchmarks interpretation dev --out LABEL
    python -m evaluation.tools.run_step87_benchmarks manipulation dev LABEL
"""

from __future__ import annotations

import sys

from evaluation.tools import run_step86_benchmarks as step86

MATCHING = {"extraction_config_version": "1.2.0", "matching_config_version": "1.4.0"}
OLD = {**MATCHING, "parsing_config_version": "1.1.0", "compatibility_config_version": "1.1.0", "scoring_config_version": "2.5.0"}  # fmt: skip
NEW = {**MATCHING, "parsing_config_version": "1.2.0", "compatibility_config_version": "1.2.0", "scoring_config_version": "2.6.0"}  # fmt: skip


if __name__ == "__main__":
    step86.OLD, step86.NEW = OLD, NEW
    sys.exit(step86.main())
