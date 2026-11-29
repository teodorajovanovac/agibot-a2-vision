"""Smoke check: python check.py VIDEO  -> BallNet mora da vidi lopticu bar u nekim kadrovima."""
import sys
import time

from server import DEFAULT_WEIGHTS, track
from table_tennis.vision.ballnet import load_ballnet

net = load_ballnet(DEFAULT_WEIGHTS)
start = time.time()
*_, (kind, points, meta) = track(sys.argv[1], net)
print(f"{meta['frames']} kadrova za {time.time() - start:.1f}s, {meta['width']}x{meta['height']}, "
      f"vidjena {meta['observed']}, predvidjena {meta['predicted']}")
assert kind == "done" and meta["frames"] > 0 and meta["observed"] > 0, "loptica nije nadjena"
print("OK", points[:3])
