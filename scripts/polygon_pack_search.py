#!/usr/bin/env python3
import itertools, json, math, pathlib, random

root = pathlib.Path(__file__).resolve().parents[1]
fixture = json.loads((root / "fixtures" / "problem.json").read_text())
rng = random.Random(20260701)

def regular_polygon(cx, cy, radius, sides, angle):
    return [(cx + radius * math.cos(angle + 2 * math.pi * i / sides), cy + radius * math.sin(angle + 2 * math.pi * i / sides)) for i in range(sides)]

def project(poly, axis):
    vals = [x * axis[0] + y * axis[1] for x, y in poly]
    return min(vals), max(vals)

def overlap(a, b):
    eps = 1e-10
    for poly in (a, b):
        for p, q in zip(poly, poly[1:] + poly[:1]):
            axis = (-(q[1] - p[1]), q[0] - p[0])
            lo1, hi1 = project(a, axis)
            lo2, hi2 = project(b, axis)
            if hi1 <= lo2 + eps or hi2 <= lo1 + eps:
                return False
    return True

def valid(polys, scale, sides):
    placed = []
    for x, y, angle in polys:
        poly = regular_polygon(x, y, scale, sides, angle)
        if any(px < 0 or px > 1 or py < 0 or py > 1 for px, py in poly):
            return False
        placed.append(poly)
    return not any(overlap(a, b) for a, b in itertools.combinations(placed, 2))

def seed_layout(n):
    side = math.ceil(math.sqrt(n))
    pts = []
    for i in range(n):
        r, c = divmod(i, side)
        pts.append(((c + 0.5) / side, (r + 0.5) / side, rng.random() * math.tau))
    return pts

if fixture.get("type") != "regular-polygon-packing":
    raise SystemExit("this helper is only for regular-polygon-packing fixtures")

n = int(fixture["n"])
sides = int(fixture["innerSides"])
current = json.loads((root / "solution.json").read_text())
best_scale = float(current.get("scale", 0.0))
best = []
for item in current.get("polygons", []):
    if isinstance(item, dict):
        center = item.get("center", [item.get("x"), item.get("y")])
        best.append((float(center[0]), float(center[1]), float(item.get("angle", 0.0))))
    else:
        best.append((float(item[0]), float(item[1]), float(item[2]) if len(item) > 2 else 0.0))
if len(best) != n or not valid(best, best_scale, sides):
    best_scale = 0.0
    best = seed_layout(n)
for attempt in range(3500):
    scale = 0.03 + 0.22 * rng.random()
    candidate = []
    margin = scale + 1e-4
    for _ in range(n):
        candidate.append((rng.uniform(margin, 1 - margin), rng.uniform(margin, 1 - margin), rng.random() * math.tau))
    if scale > best_scale and valid(candidate, scale, sides):
        best_scale = scale
        best = candidate

if best_scale == 0.0:
    best_scale = 0.05

out = {"scale": best_scale, "polygons": [{"center": [x, y], "angle": a} for x, y, a in best]}
(root / "solution.json").write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps(out, sort_keys=True))
