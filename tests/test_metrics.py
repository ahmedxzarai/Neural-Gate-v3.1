import pytest

from core.metrics import (classify_threat, compute_density,
                          compute_flow_coherence, compute_instability)


def test_aligned_flow_is_coherent():
    assert compute_flow_coherence([[1, 0], [1, 0], [1, 0]]) == pytest.approx(1.0)


def test_opposing_flow_cancels():
    assert compute_flow_coherence([[1, 0], [-1, 0]]) == pytest.approx(0.0)


def test_density_rewards_clustering():
    clustered = [(10, 10), (20, 20), (30, 30), (40, 40)]
    spread = [(10, 10), (500, 10), (10, 400), (500, 400)]
    assert compute_density(clustered, 640, 480) > compute_density(spread, 640, 480)


def test_empty_scene_scores_zero():
    score, components = compute_instability(500, 900, 0, 1, people=0)
    assert score == 0
    assert all(v == 0 for v in components.values())


def test_score_is_bounded_and_components_named():
    score, components = compute_instability(10_000, 10_000, 0, 1, people=20)
    assert 0 <= score <= 100
    assert set(components) == {"speed", "acceleration", "disorder", "density"}
    assert all(0 <= v <= 1 for v in components.values())


def test_faster_crowd_scores_higher():
    slow, _ = compute_instability(40, 0, 0.9, 0.3, people=10)
    fast, _ = compute_instability(240, 0, 0.9, 0.3, people=10)
    assert fast > slow


@pytest.mark.parametrize("score,state", [
    (0, "STABLE"), (29.9, "STABLE"), (30, "ELEVATED"), (54.9, "ELEVATED"),
    (55, "HIGH"), (74.9, "HIGH"), (75, "CRITICAL"), (100, "CRITICAL"),
])
def test_single_threshold_table(score, state):
    assert classify_threat(score) == state
