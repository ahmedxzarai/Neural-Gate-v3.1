"""Deterministic synthetic benchmark for the instability heuristic.

This checks that the score separates calm, fast-aligned, disordered and dense
surge motion in the expected direction. It is a sanity benchmark for the
metric, not labelled real-world panic validation.
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.metrics import classify_threat, compute_density, compute_flow_coherence, compute_instability

SCENARIOS = {
    # name: (people, speed px/s, accel px/s2, direction spread rad, cluster px)
    "calm_aligned": (14, 45, 15, 0.12, 260),
    "busy_aligned": (22, 150, 45, 0.20, 230),
    "disordered": (22, 150, 90, 1.45, 230),
    "dense_surge": (30, 235, 260, 0.85, 70),
}


def run(seed=7, frames=300):
    rng = np.random.default_rng(seed)
    rows = []
    for name, (people, speed, accel, spread, cluster) in SCENARIOS.items():
        scores = []
        for _ in range(frames):
            angles = rng.normal(0, spread, people)
            vectors = [[np.cos(a), np.sin(a)] for a in angles]
            centers = [(320 + rng.normal(0, cluster), 240 + rng.normal(0, cluster * 0.7))
                       for _ in range(people)]
            coherence = compute_flow_coherence(vectors)
            density = compute_density(centers, 640, 480)
            score, _ = compute_instability(
                max(rng.normal(speed, speed * 0.12), 0),
                rng.normal(accel, accel * 0.35),
                coherence, density, people)
            scores.append(score)
        scores = np.asarray(scores)
        rows.append({
            "scenario": name,
            "people": people,
            "mean_instability": round(float(scores.mean()), 2),
            "p95_instability": round(float(np.percentile(scores, 95)), 2),
            "mean_state": classify_threat(float(scores.mean())),
            "high_or_critical_share": round(float(np.mean(scores >= 55)), 3),
        })
    return rows


if __name__ == "__main__":
    rows = run()
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "results", "benchmark.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(row)
    print("wrote", out)
