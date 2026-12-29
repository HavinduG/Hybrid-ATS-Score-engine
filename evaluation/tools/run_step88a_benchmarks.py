"""Step 8.8A: the interpretation and manipulation evaluations, scoring 2.7.0 against 3.0.0.

The tools, datasets and labels are those of the earlier steps. Extraction and matching are equal on both
sides, so decisions must not differ; only the numbers of the scores may.

    python -m evaluation.tools.run_step88a_benchmarks interpretation dev --out LABEL
    python -m evaluation.tools.run_step88a_benchmarks manipulation dev LABEL
"""

from __future__ import annotations

import sys

from evaluation.tools import run_step86_benchmarks as step86
from evaluation.tools.run_step87a_benchmarks import NEW as OLD

if __name__ == "__main__":
    step86.OLD, step86.NEW = OLD, {**OLD, "scoring_config_version": "3.0.0"}
    sys.exit(step86.main())
