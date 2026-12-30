"""Transparent crowd-motion metrics.

The instability score is an interpretable engineering heuristic, not a
validated probability of panic. Every component is reported separately so a
viewer can see why the score moved.
"""
import numpy as np

from config import CRITICAL_THRESHOLD, ELEVATED_THRESHOLD, HIGH_THRESHOLD


def compute_spread(centers):
    if len(centers) < 2:
        return 0.0
    pts = np.asarray(centers, dtype=float)
    return float(np.mean(np.linalg.norm(pts - pts.mean(axis=0), axis=1)))


def compute_flow_coherence(flow_vectors):
    """Mean resultant length: 1 = same direction, 0 = directions cancel."""
    if not flow_vectors:
        return 0.0
    return float(np.linalg.norm(np.mean(np.asarray(flow_vectors, dtype=float), axis=0)))


def compute_density(centers, width, height, grid=4):
    """Peak share of people in one grid cell, scaled to 0..1."""
    if not centers:
        return 0.0
    cells = {}
    for x, y in centers:
        key = (min(grid - 1, int(x / max(width, 1) * grid)),
               min(grid - 1, int(y / max(height, 1) * grid)))
        cells[key] = cells.get(key, 0) + 1
    return float(max(cells.values()) / len(centers))


def compute_instability(speed_px_s, acceleration_px_s2, coherence, density, people):
    """Bounded 0..100 heuristic with named, inspectable components."""
    if people == 0:
        return 0.0, {"speed": 0.0, "acceleration": 0.0, "disorder": 0.0, "density": 0.0}
    components = {
        "speed": min(max(speed_px_s, 0.0) / 260.0, 1.0),
        "acceleration": min(abs(acceleration_px_s2) / 520.0, 1.0),
        "disorder": min(max(1.0 - coherence, 0.0), 1.0),
        "density": min(max(density, 0.0), 1.0),
    }
    score = 100.0 * (
        0.34 * components["speed"]
        + 0.24 * components["acceleration"]
        + 0.24 * components["disorder"]
        + 0.18 * components["density"]
    )
    return float(min(score, 100.0)), components


def compute_panic(acceleration, disorder, spread, w, h):
    """Backwards-compatible wrapper; `disorder` replaces misnamed entropy."""
    score, _ = compute_instability(0, acceleration, 1 - disorder,
                                   min(spread / max(w, h), 1), 1)
    return score


def classify_threat(score):
    if score < ELEVATED_THRESHOLD:
        return "STABLE"
    if score < HIGH_THRESHOLD:
        return "ELEVATED"
    if score < CRITICAL_THRESHOLD:
        return "HIGH"
    return "CRITICAL"
