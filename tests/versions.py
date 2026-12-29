"""The two configuration sets the suite is run with.

A test that states what one version does selects that version here. Every other test uses
``Settings()``, so it follows the environment: run the suite once without ATS_* variables (the code
defaults, HISTORICAL) and once with ACTIVE exported (docs/EXPERIENCE_EVALUATION.md).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Final

import pytest

from ats_engine.core.config import Environment, Settings
from ats_engine.domain.scoring import ScoreResult
from ats_engine.extraction.service import ExtractionService
from ats_engine.matching.service import MatchingService

ROOT: Final = Path(__file__).resolve().parents[1]
FIELDS: Final = ("parsing", "extraction", "matching", "compatibility", "scoring")
HISTORICAL: Final = {
    "parsing_config_version": "1.1.0",
    "extraction_config_version": "1.0.0",
    "matching_config_version": "1.1.0",
    "compatibility_config_version": "1.1.0",
    "scoring_config_version": "2.2.0",
}
# Fixed sets, for tests that name a step. They do not move when the active versions do.
STEP_8_5: Final = {
    "parsing_config_version": "1.1.0",
    "extraction_config_version": "1.1.0",
    "matching_config_version": "1.3.0",
    "compatibility_config_version": "1.1.0",
    "scoring_config_version": "2.4.0",
}
EXPERIENCE: Final = {
    **STEP_8_5,
    "extraction_config_version": "1.2.0",
    "matching_config_version": "1.4.0",
    "scoring_config_version": "2.5.0",
}
RELIABILITY: Final = {  # step 8.7A
    "parsing_config_version": "1.2.0",
    "extraction_config_version": "1.3.0",
    "matching_config_version": "1.5.0",
    "compatibility_config_version": "1.2.0",
    "scoring_config_version": "2.7.0",
}
MATHEMATICS: Final = {**RELIABILITY, "scoring_config_version": "3.0.0"}  # step 8.8A
# The committed example is the active configuration; .env itself is never read by tests.
ACTIVE: Final = {
    f"{f}_config_version": re.search(
        rf"^ATS_{f.upper()}_CONFIG_VERSION=(\S+)",
        (ROOT / ".env.example").read_text(encoding="utf-8"),
        re.M,
    ).group(1)  # type: ignore[union-attr]
    for f in FIELDS
}


def average(result: ScoreResult) -> float | None:
    """What the evaluated part gives. Up to algorithm 2 that was the headline of every score. From
    algorithm 3 the headline of an incomplete one is its minimum, and it is checked here."""
    if result.value_meaning is None:
        return result.value
    if result.value is not None:
        assert result.bounds and result.value == pytest.approx(result.bounds.lower)
    return result.evaluated_only_value


def matching_service(versions: dict[str, Any]) -> MatchingService:
    settings = Settings(_env_file=None, environment=Environment.TEST, **versions)  # type: ignore[call-arg]
    return MatchingService(settings, ExtractionService(settings))
