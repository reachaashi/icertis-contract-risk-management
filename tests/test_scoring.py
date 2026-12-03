import importlib.util
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location(
    "score", Path(__file__).resolve().parent.parent / "skills" / "risk-scoring" / "scripts" / "score.py"
)
score_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(score_mod)


@pytest.mark.parametrize(
    "likelihood,impact,expected_score,expected_band",
    [(1, 1, 1, "Low"), (1, 5, 5, "Low"), (2, 4, 8, "Medium"), (2, 7 // 2, 6, "Low"),
     (3, 4, 12, "Medium"), (3, 5, 15, "High"), (4, 4, 16, "High"), (5, 5, 25, "High")],
)
def test_score_and_band(likelihood, impact, expected_score, expected_band):
    r = score_mod.score(likelihood, impact)
    assert r["score"] == expected_score
    assert r["band"] == expected_band


def test_band_boundaries():
    assert score_mod.band(7) == "Low"
    assert score_mod.band(8) == "Medium"
    assert score_mod.band(14) == "Medium"
    assert score_mod.band(15) == "High"


@pytest.mark.parametrize("l,i", [(0, 3), (3, 6), (-1, 1)])
def test_out_of_range_rejected(l, i):
    with pytest.raises(ValueError):
        score_mod.score(l, i)
