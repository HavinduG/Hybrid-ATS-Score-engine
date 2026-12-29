"""Step 8.7A: the interpretation, manipulation and experience evaluations, versions of step 8.7 against 8.7A.

The tools, datasets and labels are those of the earlier steps; only the compared versions change.

    python -m evaluation.tools.run_step87a_benchmarks interpretation dev --out LABEL
    python -m evaluation.tools.run_step87a_benchmarks manipulation dev LABEL
    python -m evaluation.tools.run_step87a_benchmarks experience dev LABEL --extraction 1.3.0 --matching 1.5.0
"""

from __future__ import annotations

import sys

from evaluation.tools import run_step86_benchmarks as step86

DOCUMENT = {"parsing_config_version": "1.2.0", "compatibility_config_version": "1.2.0"}
OLD = {**DOCUMENT, "extraction_config_version": "1.2.0", "matching_config_version": "1.4.0", "scoring_config_version": "2.6.0"}  # fmt: skip
NEW = {**DOCUMENT, "extraction_config_version": "1.3.0", "matching_config_version": "1.5.0", "scoring_config_version": "2.7.0"}  # fmt: skip


if __name__ == "__main__":
    if sys.argv[1:2] == ["experience"]:
        from evaluation.tools import run_experience_evaluation as experience

        experience.SCORING["1.5.0"] = "2.7.0"
        sys.argv.pop(1)
        sys.exit(experience.main())
    step86.OLD, step86.NEW = OLD, NEW
    sys.exit(step86.main())
