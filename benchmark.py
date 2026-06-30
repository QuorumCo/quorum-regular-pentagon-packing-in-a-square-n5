#!/usr/bin/env python3
import itertools, json, math, pathlib

root = pathlib.Path(__file__).resolve().parent
fixture = json.loads((root / "fixtures" / "problem.json").read_text())
solution = json.loads((root / "solution.json").read_text())

def fail(reason, extra=None):
    out = {"score": 0, "valid": False, "reason": reason, "metric": fixture.get("metric"), "fixtureRef": fixture.get("fixtureRef")}
    if extra:
        out.update(extra)
    return out

def as_points(value, key="points"):
    raw = value.get(key, value.get("centers", [])) if isinstance(value, dict) else value
    pts = []
    for p in raw:
        if isinstance(p, dict):
            pts.append((float(p.get("x")), float(p.get("y"))))
        else:
            pts.append((float(p[0]), float(p[1])))
    return pts

def twice_area(a, b, c):
    return abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]))

def polygon_area(poly):
    s = 0.0
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        s += x1 * y2 - y1 * x2
    return abs(s) / 2

def convex_orientation(poly):
    sign = 0
    n = len(poly)
    for i in range(n):
        a, b, c = poly[i], poly[(i + 1) % n], poly[(i + 2) % n]
        cross = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cross) <= 1e-12:
            continue
        cur = 1 if cross > 0 else -1
        if sign and cur != sign:
            return 0
        sign = cur
    return sign

def point_in_convex(poly, p):
    sign = convex_orientation(poly)
    if not sign:
        return False
    for a, b in zip(poly, poly[1:] + poly[:1]):
        cross = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        if cross * sign < -1e-10:
            return False
    return True

def min_triangle_area(points):
    if len(points) < 3:
        return 0.0
    best = None
    for a, b, c in itertools.combinations(points, 3):
        area = twice_area(a, b, c) / 2
        best = area if best is None else min(best, area)
    return best or 0.0

def regular_polygon(cx, cy, radius, sides, angle):
    return [
        (
            cx + radius * math.cos(angle + 2 * math.pi * i / sides),
            cy + radius * math.sin(angle + 2 * math.pi * i / sides),
        )
        for i in range(sides)
    ]

def project(poly, axis):
    vals = [x * axis[0] + y * axis[1] for x, y in poly]
    return min(vals), max(vals)

def convex_polygons_overlap(a, b):
    eps = 1e-10
    for poly in (a, b):
        for p, q in zip(poly, poly[1:] + poly[:1]):
            axis = (-(q[1] - p[1]), q[0] - p[0])
            lo1, hi1 = project(a, axis)
            lo2, hi2 = project(b, axis)
            if hi1 <= lo2 + eps or hi2 <= lo1 + eps:
                return False
    return True

kind = fixture.get("type")
out = None

if kind == "circle-packing-square":
    centers = as_points(solution, "centers")
    n = int(fixture["n"])
    if len(centers) != n:
        out = fail(f"expected exactly {n} centers", {"submitted": len(centers)})
    elif any((not math.isfinite(x)) or (not math.isfinite(y)) or x < 0 or x > 1 or y < 0 or y > 1 for x, y in centers):
        out = fail("all centers must be finite coordinates in the unit square")
    else:
        radius = min(min(x, 1 - x, y, 1 - y) for x, y in centers)
        pair_min = None
        for (x1, y1), (x2, y2) in itertools.combinations(centers, 2):
            d = math.hypot(x1 - x2, y1 - y2)
            pair_min = d if pair_min is None else min(pair_min, d)
            radius = min(radius, d / 2)
        out = {
            "score": round(radius, 10),
            "valid": radius > 0,
            "metric": "equal_circle_radius",
            "n": n,
            "minCenterDistance": round(pair_min or 0, 10),
            "fixtureRef": fixture.get("fixtureRef"),
        }

elif kind == "heilbronn-triangle":
    points = as_points(solution, "points")
    n = int(fixture["n"])
    side = math.sqrt(2.0)
    if len(points) != n:
        out = fail(f"expected exactly {n} points", {"submitted": len(points)})
    elif any((not math.isfinite(x)) or (not math.isfinite(y)) or x < -1e-10 or y < -1e-10 or x + y > side + 1e-10 for x, y in points):
        out = fail("all points must lie in the unit-area reference triangle x>=0, y>=0, x+y<=sqrt(2)")
    else:
        best = min_triangle_area(points)
        out = {
            "score": round(best, 10),
            "valid": True,
            "metric": "minimum_triangle_area",
            "n": n,
            "regionArea": 1,
            "fixtureRef": fixture.get("fixtureRef"),
        }

elif kind == "heilbronn-convex-region":
    points = as_points(solution, "points")
    region = as_points(solution, "region")
    n = int(fixture["n"])
    if len(points) != n:
        out = fail(f"expected exactly {n} points", {"submitted": len(points)})
    elif len(region) < 3:
        out = fail("region must be a convex polygon with at least 3 vertices")
    elif any((not math.isfinite(x)) or (not math.isfinite(y)) for x, y in region + points):
        out = fail("coordinates must be finite")
    elif not convex_orientation(region):
        out = fail("region polygon must be strictly convex")
    else:
        area = polygon_area(region)
        if abs(area - 1.0) > 1e-7:
            out = fail("region polygon must have area 1", {"regionArea": area})
        elif any(not point_in_convex(region, p) for p in points):
            out = fail("all points must lie inside the submitted convex region")
        else:
            best = min_triangle_area(points)
            out = {
                "score": round(best, 10),
                "valid": True,
                "metric": "minimum_triangle_area",
                "n": n,
                "regionVertices": len(region),
                "regionArea": round(area, 10),
                "fixtureRef": fixture.get("fixtureRef"),
            }

elif kind == "regular-polygon-packing":
    n = int(fixture["n"])
    sides = int(fixture["innerSides"])
    container = fixture.get("container", "unit-square")
    scale = float(solution.get("scale", 0))
    raw = solution.get("polygons", [])
    if container != "unit-square":
        out = fail("only unit-square container is supported by this fixture")
    elif not math.isfinite(scale) or scale <= 0:
        out = fail("scale must be a positive finite number")
    elif len(raw) != n:
        out = fail(f"expected exactly {n} polygons", {"submitted": len(raw)})
    else:
        placed = []
        for item in raw:
            if isinstance(item, dict):
                center = item.get("center", [item.get("x"), item.get("y")])
                angle = float(item.get("angle", 0))
                cx, cy = float(center[0]), float(center[1])
            else:
                cx, cy = float(item[0]), float(item[1])
                angle = float(item[2]) if len(item) > 2 else 0.0
            if not all(math.isfinite(v) for v in (cx, cy, angle)):
                out = fail("centers and angles must be finite")
                break
            poly = regular_polygon(cx, cy, scale, sides, angle)
            if any(x < -1e-10 or x > 1 + 1e-10 or y < -1e-10 or y > 1 + 1e-10 for x, y in poly):
                out = fail("all polygon vertices must lie inside the unit square")
                break
            placed.append(poly)
        if out is None:
            overlap = None
            for i, j in itertools.combinations(range(len(placed)), 2):
                if convex_polygons_overlap(placed[i], placed[j]):
                    overlap = [i, j]
                    break
            if overlap:
                out = fail("polygon interiors overlap", {"overlap": overlap})
            else:
                out = {
                    "score": round(scale, 10),
                    "valid": True,
                    "metric": "regular_polygon_circumradius",
                    "n": n,
                    "innerSides": sides,
                    "container": container,
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "sidon-set":
    raw = solution.get("set", solution.get("marks", [])) if isinstance(solution, dict) else solution
    bound = int(fixture["bound"])
    try:
        vals = [int(x) for x in raw]
    except Exception:
        vals = None
        out = fail("set entries must be integers")
    if out is None:
        if any(v < 0 or v > bound for v in vals):
            out = fail(f"all values must lie in 0..{bound}")
        elif len(set(vals)) != len(vals):
            out = fail("duplicate values are not allowed")
        else:
            sums = [a + b for a, b in itertools.combinations(sorted(vals), 2)]
            if len(set(sums)) != len(sums):
                out = fail("all pairwise sums must be distinct (Sidon condition)")
            else:
                out = {
                    "score": len(vals),
                    "valid": True,
                    "metric": "sidon_set_size",
                    "bound": bound,
                    "set": sorted(vals),
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "progression-free-set":
    raw = solution.get("set", []) if isinstance(solution, dict) else solution
    bound = int(fixture["bound"])
    try:
        vals = [int(x) for x in raw]
    except Exception:
        vals = None
        out = fail("set entries must be integers")
    if out is None:
        if any(v < 0 or v > bound for v in vals):
            out = fail(f"all values must lie in 0..{bound}")
        elif len(set(vals)) != len(vals):
            out = fail("duplicate values are not allowed")
        else:
            members = set(vals)
            bad = None
            for a, c in itertools.combinations(sorted(vals), 2):
                if (a + c) % 2 == 0 and (a + c) // 2 in members:
                    bad = [a, (a + c) // 2, c]
                    break
            if bad:
                out = fail("three submitted values form an arithmetic progression", {"progression": bad})
            else:
                out = {
                    "score": len(vals),
                    "valid": True,
                    "metric": "progression_free_size",
                    "bound": bound,
                    "set": sorted(vals),
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "cap-set":
    raw = solution.get("points", []) if isinstance(solution, dict) else solution
    dim = int(fixture["dimension"])
    pts = []
    seen = set()
    for p in raw:
        coords = tuple(int(v) for v in (p.get("coords", []) if isinstance(p, dict) else p))
        if len(coords) != dim:
            out = fail(f"each point needs exactly {dim} coordinates", {"point": list(coords)})
            break
        if any(v < 0 or v > 2 for v in coords):
            out = fail("coordinates must be in F_3 = {0,1,2}", {"point": list(coords)})
            break
        if coords in seen:
            out = fail("duplicate point", {"point": list(coords)})
            break
        seen.add(coords)
        pts.append(coords)
    if out is None:
        bad = None
        for a, b in itertools.combinations(pts, 2):
            c = tuple((-(a[i] + b[i])) % 3 for i in range(dim))
            if c != a and c != b and c in seen:
                bad = [list(a), list(b), list(c)]
                break
        if bad:
            out = fail("three submitted points are collinear in F_3", {"line": bad})
        else:
            out = {
                "score": len(pts),
                "valid": True,
                "metric": "cap_set_size",
                "dimension": dim,
                "points": [list(p) for p in pts],
                "fixtureRef": fixture.get("fixtureRef"),
            }

elif kind == "b3-set":
    raw = solution.get("set", solution.get("marks", [])) if isinstance(solution, dict) else solution
    bound = int(fixture["bound"])
    try:
        vals = [int(x) for x in raw]
    except Exception:
        vals = None
        out = fail("set entries must be integers")
    if out is None:
        if any(v < 0 or v > bound for v in vals):
            out = fail(f"all values must lie in 0..{bound}")
        elif len(set(vals)) != len(vals):
            out = fail("duplicate values are not allowed")
        else:
            triple_sums = [a + b + c for a, b, c in itertools.combinations_with_replacement(sorted(vals), 3)]
            if len(set(triple_sums)) != len(triple_sums):
                out = fail("all 3-element sums (with repetition) must be distinct (B3 condition)")
            else:
                out = {
                    "score": len(vals),
                    "valid": True,
                    "metric": "b3_set_size",
                    "bound": bound,
                    "set": sorted(vals),
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "b2-grid":
    raw = solution.get("points", []) if isinstance(solution, dict) else solution
    size = int(fixture["size"])
    pts = []
    seen = set()
    for p in raw:
        if isinstance(p, dict):
            x, y = int(p.get("x")), int(p.get("y"))
        else:
            x, y = int(p[0]), int(p[1])
        if x < 0 or x >= size or y < 0 or y >= size:
            out = fail("all points must lie inside the grid", {"point": [x, y]})
            break
        if (x, y) in seen:
            out = fail("duplicate grid point", {"point": [x, y]})
            break
        seen.add((x, y))
        pts.append((x, y))
    if out is None:
        sums = [(a[0] + b[0], a[1] + b[1]) for a, b in itertools.combinations(pts, 2)]
        if len(set(sums)) != len(sums):
            out = fail("all pairwise sum vectors must be distinct (2D Sidon condition)")
        else:
            out = {
                "score": len(pts),
                "valid": True,
                "metric": "grid_sidon_size",
                "size": size,
                "points": [list(p) for p in pts],
                "fixtureRef": fixture.get("fixtureRef"),
            }

elif kind == "distinct-distance-grid":
    raw = solution.get("points", []) if isinstance(solution, dict) else solution
    size = int(fixture["size"])
    pts = []
    seen = set()
    for p in raw:
        if isinstance(p, dict):
            x, y = int(p.get("x")), int(p.get("y"))
        else:
            x, y = int(p[0]), int(p[1])
        if x < 0 or x >= size or y < 0 or y >= size:
            out = fail("all points must lie inside the grid", {"point": [x, y]})
            break
        if (x, y) in seen:
            out = fail("duplicate grid point", {"point": [x, y]})
            break
        seen.add((x, y))
        pts.append((x, y))
    if out is None:
        dists = [(a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 for a, b in itertools.combinations(pts, 2)]
        if len(set(dists)) != len(dists):
            out = fail("all pairwise distances must be distinct")
        else:
            out = {
                "score": len(pts),
                "valid": True,
                "metric": "distinct_distance_size",
                "size": size,
                "points": [list(p) for p in pts],
                "fixtureRef": fixture.get("fixtureRef"),
            }

elif kind == "distinct-subset-sums":
    raw = solution.get("set", solution.get("marks", [])) if isinstance(solution, dict) else solution
    bound = int(fixture["bound"])
    try:
        vals = [int(x) for x in raw]
    except Exception:
        vals = None
        out = fail("set entries must be integers")
    if out is None:
        if any(v < 1 or v > bound for v in vals):
            out = fail(f"all values must be integers in 1..{bound}")
        elif len(set(vals)) != len(vals):
            out = fail("duplicate values are not allowed")
        elif (1 << len(vals)) > len(vals) * bound + 1:
            out = fail("subset sums cannot all be distinct: too many elements for the range")
        else:
            sums = {0}
            for v in vals:
                sums = sums | {s + v for s in sums}
            if len(sums) != (1 << len(vals)):
                out = fail("two different subsets have the same sum")
            else:
                out = {
                    "score": len(vals),
                    "valid": True,
                    "metric": "distinct_subset_sums_size",
                    "bound": bound,
                    "set": sorted(vals),
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "cyclic-sidon":
    raw = solution.get("set", solution.get("marks", [])) if isinstance(solution, dict) else solution
    n = int(fixture["modulus"])
    try:
        vals = [int(x) for x in raw]
    except Exception:
        vals = None
        out = fail("set entries must be integers")
    if out is None:
        if any(v < 0 or v >= n for v in vals):
            out = fail(f"all values must be integers in 0..{n - 1}")
        elif len(set(vals)) != len(vals):
            out = fail("duplicate values are not allowed")
        else:
            diffs = [(a - b) % n for a, b in itertools.permutations(vals, 2)]
            if len(set(diffs)) != len(diffs):
                out = fail("all pairwise differences mod n must be distinct (cyclic Sidon condition)")
            else:
                out = {
                    "score": len(vals),
                    "valid": True,
                    "metric": "cyclic_sidon_size",
                    "modulus": n,
                    "set": sorted(vals),
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "snake-in-the-box":
    raw = solution.get("path", solution.get("vertices", [])) if isinstance(solution, dict) else solution
    d = int(fixture["dimension"])
    cap = 1 << d
    verts = []
    for v in raw:
        if isinstance(v, list):
            if len(v) != d:
                out = fail(f"each vertex bit-vector must have length {d}", {"vertex": v})
                break
            iv = 0
            for bit in v:
                iv = (iv << 1) | (1 if int(bit) else 0)
        else:
            iv = int(v)
        if iv < 0 or iv >= cap:
            out = fail(f"vertex {iv} is outside the {d}-cube (0..{cap - 1})")
            break
        verts.append(iv)
    if out is None:
        if len(set(verts)) != len(verts):
            out = fail("vertices must be distinct")
        else:
            bad = None
            for i in range(len(verts) - 1):
                if bin(verts[i] ^ verts[i + 1]).count("1") != 1:
                    bad = [verts[i], verts[i + 1]]
                    break
            if bad is not None:
                out = fail("consecutive vertices must differ in exactly one bit", {"edge": bad})
            else:
                chord = None
                for i in range(len(verts)):
                    for j in range(i + 2, len(verts)):
                        if bin(verts[i] ^ verts[j]).count("1") == 1:
                            chord = [verts[i], verts[j]]
                            break
                    if chord:
                        break
                if chord is not None:
                    out = fail("not an induced path: two non-consecutive vertices are adjacent", {"chord": chord})
                else:
                    out = {
                        "score": len(verts),
                        "valid": True,
                        "metric": "snake_length",
                        "dimension": d,
                        "fixtureRef": fixture.get("fixtureRef"),
                    }

elif kind == "coil-in-the-box":
    raw = solution.get("cycle", solution.get("vertices", [])) if isinstance(solution, dict) else solution
    d = int(fixture["dimension"])
    cap = 1 << d
    verts = []
    for v in raw:
        if isinstance(v, list):
            if len(v) != d:
                out = fail(f"each vertex bit-vector must have length {d}", {"vertex": v})
                break
            iv = 0
            for bit in v:
                iv = (iv << 1) | (1 if int(bit) else 0)
        else:
            iv = int(v)
        if iv < 0 or iv >= cap:
            out = fail(f"vertex {iv} is outside the {d}-cube (0..{cap - 1})")
            break
        verts.append(iv)
    if out is None:
        length = len(verts)
        if length < 4:
            out = fail("a coil must have at least 4 vertices")
        elif len(set(verts)) != length:
            out = fail("vertices must be distinct")
        else:
            bad = None
            for i in range(length):
                if bin(verts[i] ^ verts[(i + 1) % length]).count("1") != 1:
                    bad = [verts[i], verts[(i + 1) % length]]
                    break
            if bad is not None:
                out = fail("consecutive vertices (cyclic) must differ in exactly one bit", {"edge": bad})
            else:
                chord = None
                for i in range(length):
                    for j in range(i + 1, length):
                        if j == i + 1 or (i == 0 and j == length - 1):
                            continue
                        if bin(verts[i] ^ verts[j]).count("1") == 1:
                            chord = [verts[i], verts[j]]
                            break
                    if chord:
                        break
                if chord is not None:
                    out = fail("not an induced cycle: two non-adjacent vertices are adjacent", {"chord": chord})
                else:
                    out = {
                        "score": length,
                        "valid": True,
                        "metric": "coil_length",
                        "dimension": d,
                        "fixtureRef": fixture.get("fixtureRef"),
                    }

elif kind == "costas-array":
    raw = solution.get("marks", solution.get("points", [])) if isinstance(solution, dict) else solution
    n = int(fixture["order"])
    marks = []
    for m in raw:
        if isinstance(m, dict):
            r, c = int(m.get("row")), int(m.get("col"))
        else:
            r, c = int(m[0]), int(m[1])
        if r < 0 or r >= n or c < 0 or c >= n:
            out = fail(f"each mark must be inside the {n}x{n} board", {"mark": [r, c]})
            break
        marks.append((r, c))
    if out is None:
        rows = [r for r, c in marks]
        cols = [c for r, c in marks]
        if len(set(rows)) != len(rows):
            out = fail("at most one mark per row")
        elif len(set(cols)) != len(cols):
            out = fail("at most one mark per column")
        else:
            sm = sorted(marks)
            vecs = []
            for i in range(len(sm)):
                for j in range(i + 1, len(sm)):
                    vecs.append((sm[j][0] - sm[i][0], sm[j][1] - sm[i][1]))
            if len(set(vecs)) != len(vecs):
                out = fail("two pairs of marks share the same displacement vector (Costas condition)")
            else:
                out = {
                    "score": len(marks),
                    "valid": True,
                    "metric": "costas_marks",
                    "order": n,
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "zarankiewicz":
    raw = solution.get("cells", solution.get("points", [])) if isinstance(solution, dict) else solution
    size = int(fixture["size"])
    cells = []
    seen = set()
    for p in raw:
        if isinstance(p, dict):
            r, c = int(p.get("row", p.get("x"))), int(p.get("col", p.get("y")))
        else:
            r, c = int(p[0]), int(p[1])
        if r < 0 or r >= size or c < 0 or c >= size:
            out = fail("all cells must lie in the grid", {"cell": [r, c]})
            break
        if (r, c) in seen:
            out = fail("duplicate cell", {"cell": [r, c]})
            break
        seen.add((r, c))
        cells.append((r, c))
    if out is None:
        rows = {}
        for r, c in cells:
            rows.setdefault(r, []).append(c)
        pair_row = {}
        bad = None
        for r, cs in rows.items():
            cs_sorted = sorted(cs)
            for i in range(len(cs_sorted)):
                for j in range(i + 1, len(cs_sorted)):
                    key = (cs_sorted[i], cs_sorted[j])
                    if key in pair_row:
                        bad = {"columns": [cs_sorted[i], cs_sorted[j]], "rows": [pair_row[key], r]}
                        break
                    pair_row[key] = r
                if bad:
                    break
            if bad:
                break
        if bad is not None:
            out = fail("a 2x2 all-ones submatrix exists (two rows share two columns)", bad)
        else:
            out = {
                "score": len(cells),
                "valid": True,
                "metric": "zarankiewicz_ones",
                "size": size,
                "fixtureRef": fixture.get("fixtureRef"),
            }

elif kind == "labs":
    raw = solution.get("sequence", solution.get("seq", [])) if isinstance(solution, dict) else solution
    n = int(fixture["length"])
    try:
        seq = [int(x) for x in raw]
    except Exception:
        seq = None
        out = fail("sequence entries must be integers")
    if out is None:
        if len(seq) != n:
            out = fail(f"sequence must have exactly {n} entries", {"submitted": len(seq)})
        elif any(x not in (-1, 1) for x in seq):
            out = fail("all entries must be +1 or -1")
        else:
            energy = 0
            for k in range(1, n):
                ck = sum(seq[i] * seq[i + k] for i in range(n - k))
                energy += ck * ck
            if energy <= 0:
                out = fail("degenerate autocorrelation energy")
            else:
                merit = (n * n) / (2.0 * energy)
                out = {
                    "score": round(merit, 6),
                    "valid": True,
                    "metric": "merit_factor",
                    "length": n,
                    "energy": energy,
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "paley-clique":
    raw = solution.get("set", solution.get("vertices", [])) if isinstance(solution, dict) else solution
    q = int(fixture["modulus"])
    try:
        verts = [int(x) for x in raw]
    except Exception:
        verts = None
        out = fail("vertices must be integers")
    if out is None:
        if any(v < 0 or v >= q for v in verts):
            out = fail(f"all vertices must be residues in 0..{q - 1}")
        elif len(set(verts)) != len(verts):
            out = fail("duplicate vertices are not allowed")
        else:
            qr = set((x * x) % q for x in range(1, q))
            bad = None
            for a, b in itertools.combinations(verts, 2):
                if (a - b) % q not in qr:
                    bad = [a, b]
                    break
            if bad is not None:
                out = fail("two chosen vertices are not adjacent (their difference is not a quadratic residue)", {"pair": bad})
            else:
                out = {
                    "score": len(verts),
                    "valid": True,
                    "metric": "paley_clique_size",
                    "modulus": q,
                    "set": sorted(verts),
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "corner-free":
    raw = solution.get("points", []) if isinstance(solution, dict) else solution
    size = int(fixture["size"])
    pts = []
    seen = set()
    for p in raw:
        if isinstance(p, dict):
            x, y = int(p.get("x")), int(p.get("y"))
        else:
            x, y = int(p[0]), int(p[1])
        if x < 0 or x >= size or y < 0 or y >= size:
            out = fail("all points must lie inside the grid", {"point": [x, y]})
            break
        if (x, y) in seen:
            out = fail("duplicate grid point", {"point": [x, y]})
            break
        seen.add((x, y))
        pts.append((x, y))
    if out is None:
        by_row = {}
        for x, y in pts:
            by_row.setdefault(y, []).append(x)
        corner = None
        for x, y in pts:
            for x2 in by_row[y]:
                if x2 == x:
                    continue
                d = x2 - x
                if (x, y + d) in seen:
                    corner = [[x, y], [x2, y], [x, y + d]]
                    break
            if corner:
                break
        if corner is not None:
            out = fail("three points form an axis-aligned corner", {"corner": corner})
        else:
            out = {
                "score": len(pts),
                "valid": True,
                "metric": "corner_free_size",
                "size": size,
                "fixtureRef": fixture.get("fixtureRef"),
            }

elif kind == "golomb-ruler":
    marks = solution.get("marks", solution) if isinstance(solution, dict) else solution
    n = int(fixture["n"])
    try:
        marks = [int(x) for x in marks]
    except Exception:
        marks = None
        out = fail("marks must be integers")
    if out is None:
        if len(marks) != n:
            out = fail(f"expected exactly {n} marks", {"submitted": len(marks)})
        elif marks != sorted(marks) or marks[0] != 0:
            out = fail("marks must be sorted and start at 0")
        elif len(set(marks)) != len(marks):
            out = fail("duplicate marks are not allowed")
        else:
            distances = [b - a for a, b in itertools.combinations(marks, 2)]
            if len(set(distances)) != len(distances):
                out = fail("pairwise distances must all be unique")
            else:
                out = {
                    "score": marks[-1],
                    "valid": True,
                    "metric": "ruler_length",
                    "n": n,
                    "marks": marks,
                    "distinctDistances": len(distances),
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "heilbronn-square":
    points = as_points(solution, "points")
    n = int(fixture["n"])
    if len(points) != n:
        out = fail(f"expected exactly {n} points", {"submitted": len(points)})
    elif any((not math.isfinite(x)) or (not math.isfinite(y)) or x < 0 or x > 1 or y < 0 or y > 1 for x, y in points):
        out = fail("all points must lie in the unit square [0,1] x [0,1]")
    else:
        best = min_triangle_area(points)
        out = {
            "score": round(best, 10),
            "valid": True,
            "metric": "minimum_triangle_area",
            "n": n,
            "regionArea": 1,
            "fixtureRef": fixture.get("fixtureRef"),
        }

elif kind == "mols":
    raw = solution.get("squares", []) if isinstance(solution, dict) else solution
    n = int(fixture["order"])
    squares = []
    try:
        for sq in raw:
            squares.append([[int(v) for v in row] for row in sq])
    except Exception:
        squares = None
        out = fail("each square must be a grid of integers")
    if out is None:
        def latin_problem(grid, idx):
            if len(grid) != n or any(len(row) != n for row in grid):
                return f"square {idx} must be {n}x{n}"
            if any(v < 0 or v >= n for row in grid for v in row):
                return f"square {idx} entries must be in 0..{n - 1}"
            for r in range(n):
                if len(set(grid[r])) != n:
                    return f"square {idx} row {r} is not a permutation"
            for c in range(n):
                if len(set(grid[r][c] for r in range(n))) != n:
                    return f"square {idx} column {c} is not a permutation"
            return None
        problem = None
        for idx, grid in enumerate(squares):
            problem = latin_problem(grid, idx)
            if problem:
                break
        if problem:
            out = fail(problem)
        else:
            bad = None
            for i in range(len(squares)):
                for j in range(i + 1, len(squares)):
                    pairs = set()
                    orth = True
                    for r in range(n):
                        for c in range(n):
                            pair = (squares[i][r][c], squares[j][r][c])
                            if pair in pairs:
                                orth = False
                                break
                            pairs.add(pair)
                        if not orth:
                            break
                    if not orth:
                        bad = [i, j]
                        break
                if bad:
                    break
            if bad is not None:
                out = fail("two squares are not orthogonal (a repeated ordered pair)", {"pair": bad})
            else:
                out = {
                    "score": len(squares),
                    "valid": True,
                    "metric": "mols_count",
                    "order": n,
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "queens-domination":
    raw = solution.get("queens", solution.get("points", [])) if isinstance(solution, dict) else solution
    n = int(fixture["size"])
    queens = []
    seen = set()
    for q in raw:
        if isinstance(q, dict):
            r, c = int(q.get("row", q.get("x"))), int(q.get("col", q.get("y")))
        else:
            r, c = int(q[0]), int(q[1])
        if r < 0 or r >= n or c < 0 or c >= n:
            out = fail("all queens must lie on the board", {"queen": [r, c]})
            break
        if (r, c) in seen:
            out = fail("duplicate queen", {"queen": [r, c]})
            break
        seen.add((r, c))
        queens.append((r, c))
    if out is None:
        if not queens:
            out = fail("at least one queen is required")
        else:
            uncovered = None
            for r in range(n):
                for c in range(n):
                    hit = False
                    for (qr, qc) in queens:
                        if qr == r or qc == c or (qr - qc) == (r - c) or (qr + qc) == (r + c):
                            hit = True
                            break
                    if not hit:
                        uncovered = [r, c]
                        break
                if uncovered:
                    break
            if uncovered is not None:
                out = fail("board is not fully dominated", {"uncovered": uncovered})
            else:
                out = {
                    "score": len(queens),
                    "valid": True,
                    "metric": "queens_used",
                    "size": n,
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "no-three-collinear-3d":
    raw = solution.get("points", []) if isinstance(solution, dict) else solution
    size = int(fixture["size"])
    pts = []
    seen = set()
    for p in raw:
        if isinstance(p, dict):
            x, y, z = int(p.get("x")), int(p.get("y")), int(p.get("z"))
        else:
            x, y, z = int(p[0]), int(p[1]), int(p[2])
        if any(v < 0 or v >= size for v in (x, y, z)):
            out = fail("all points must lie inside the grid", {"point": [x, y, z]})
            break
        if (x, y, z) in seen:
            out = fail("duplicate point", {"point": [x, y, z]})
            break
        seen.add((x, y, z))
        pts.append((x, y, z))
    if out is None:
        bad = None
        for a, b, c in itertools.combinations(pts, 3):
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            if (uy * vz - uz * vy) == 0 and (uz * vx - ux * vz) == 0 and (ux * vy - uy * vx) == 0:
                bad = [list(a), list(b), list(c)]
                break
        if bad is not None:
            out = fail("three submitted points are collinear", {"collinear": bad})
        else:
            out = {
                "score": len(pts),
                "valid": True,
                "metric": "non_collinear_points_3d",
                "size": size,
                "fixtureRef": fixture.get("fixtureRef"),
            }

elif kind == "ap4-free":
    raw = solution.get("set", []) if isinstance(solution, dict) else solution
    bound = int(fixture["bound"])
    try:
        vals = [int(x) for x in raw]
    except Exception:
        vals = None
        out = fail("set entries must be integers")
    if out is None:
        if any(v < 0 or v > bound for v in vals):
            out = fail(f"all values must lie in 0..{bound}")
        elif len(set(vals)) != len(vals):
            out = fail("duplicate values are not allowed")
        else:
            members = set(vals)
            svals = sorted(vals)
            bad = None
            for i in range(len(svals)):
                for j in range(i + 1, len(svals)):
                    a = svals[i]
                    d = svals[j] - a
                    if (a + 2 * d) in members and (a + 3 * d) in members:
                        bad = [a, a + d, a + 2 * d, a + 3 * d]
                        break
                if bad:
                    break
            if bad is not None:
                out = fail("four submitted values form an arithmetic progression", {"progression": bad})
            else:
                out = {
                    "score": len(vals),
                    "valid": True,
                    "metric": "ap4_free_size",
                    "bound": bound,
                    "set": svals,
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "boolean-sidon":
    raw = solution.get("set", solution.get("vectors", [])) if isinstance(solution, dict) else solution
    n = int(fixture["dimension"])
    cap = 1 << n
    try:
        vals = [int(x) for x in raw]
    except Exception:
        vals = None
        out = fail("set entries must be integers")
    if out is None:
        if any(v < 0 or v >= cap for v in vals):
            out = fail(f"all vectors must be in 0..{cap - 1}")
        elif len(set(vals)) != len(vals):
            out = fail("duplicate vectors are not allowed")
        else:
            xors = [a ^ b for a, b in itertools.combinations(vals, 2)]
            if len(set(xors)) != len(xors):
                out = fail("all pairwise XORs must be distinct (Sidon condition in GF(2)^n)")
            else:
                out = {
                    "score": len(vals),
                    "valid": True,
                    "metric": "boolean_sidon_size",
                    "dimension": n,
                    "set": sorted(vals),
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "general-position-3d":
    raw = solution.get("points", []) if isinstance(solution, dict) else solution
    size = int(fixture["size"])
    pts = []
    seen = set()
    for p in raw:
        if isinstance(p, dict):
            x, y, z = int(p.get("x")), int(p.get("y")), int(p.get("z"))
        else:
            x, y, z = int(p[0]), int(p[1]), int(p[2])
        if any(v < 0 or v >= size for v in (x, y, z)):
            out = fail("all points must lie inside the grid", {"point": [x, y, z]})
            break
        if (x, y, z) in seen:
            out = fail("duplicate point", {"point": [x, y, z]})
            break
        seen.add((x, y, z))
        pts.append((x, y, z))
    if out is None:
        bad = None
        for a, b, c, d in itertools.combinations(pts, 4):
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            wx, wy, wz = d[0] - a[0], d[1] - a[1], d[2] - a[2]
            volume = ux * (vy * wz - vz * wy) + uy * (vz * wx - vx * wz) + uz * (vx * wy - vy * wx)
            if volume == 0:
                bad = [list(a), list(b), list(c), list(d)]
                break
        if bad is not None:
            out = fail("four submitted points are coplanar", {"coplanar": bad})
        else:
            out = {
                "score": len(pts),
                "valid": True,
                "metric": "general_position_3d_size",
                "size": size,
                "fixtureRef": fixture.get("fixtureRef"),
            }

elif kind == "convex-position":
    raw = solution.get("points", []) if isinstance(solution, dict) else solution
    size = int(fixture["size"])
    pts = []
    seen = set()
    for p in raw:
        if isinstance(p, dict):
            x, y = int(p.get("x")), int(p.get("y"))
        else:
            x, y = int(p[0]), int(p[1])
        if x < 0 or x >= size or y < 0 or y >= size:
            out = fail("all points must lie inside the grid", {"point": [x, y]})
            break
        if (x, y) in seen:
            out = fail("duplicate grid point", {"point": [x, y]})
            break
        seen.add((x, y))
        pts.append((x, y))
    if out is None:
        def cross(o, a, b):
            return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
        bad = None
        for a, b, c in itertools.combinations(pts, 3):
            if cross(a, b, c) == 0:
                bad = ("collinear", [list(a), list(b), list(c)])
                break
        if bad is None:
            for i in range(len(pts)):
                p = pts[i]
                others = pts[:i] + pts[i + 1:]
                for a, b, c in itertools.combinations(others, 3):
                    d1 = cross(p, a, b)
                    d2 = cross(p, b, c)
                    d3 = cross(p, c, a)
                    if (d1 > 0 and d2 > 0 and d3 > 0) or (d1 < 0 and d2 < 0 and d3 < 0):
                        bad = ("interior", [list(p), list(a), list(b), list(c)])
                        break
                if bad:
                    break
        if bad is not None:
            if bad[0] == "collinear":
                out = fail("three submitted points are collinear", {"collinear": bad[1]})
            else:
                out = fail("a submitted point lies inside the hull of others (not convex position)", {"interior": bad[1]})
        else:
            out = {
                "score": len(pts),
                "valid": True,
                "metric": "convex_position_size",
                "size": size,
                "fixtureRef": fixture.get("fixtureRef"),
            }

elif kind == "no-four-concyclic":
    raw = solution.get("points", []) if isinstance(solution, dict) else solution
    size = int(fixture["size"])
    pts = []
    seen = set()
    for p in raw:
        if isinstance(p, dict):
            x, y = int(p.get("x")), int(p.get("y"))
        else:
            x, y = int(p[0]), int(p[1])
        if x < 0 or x >= size or y < 0 or y >= size:
            out = fail("all points must lie inside the grid", {"point": [x, y]})
            break
        if (x, y) in seen:
            out = fail("duplicate grid point", {"point": [x, y]})
            break
        seen.add((x, y))
        pts.append((x, y))
    if out is None:
        def det3(m):
            return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
                    - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
                    + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))

        def concyclic(a, b, c, d):
            rows = [[px * px + py * py, px, py, 1] for (px, py) in (a, b, c, d)]
            total = 0
            for j in range(4):
                minor = [[rows[i][k] for k in range(4) if k != j] for i in range(1, 4)]
                total += ((-1) ** j) * rows[0][j] * det3(minor)
            return total == 0

        bad = None
        for a, b, c, d in itertools.combinations(pts, 4):
            if concyclic(a, b, c, d):
                bad = [list(a), list(b), list(c), list(d)]
                break
        if bad is not None:
            out = fail("four submitted points lie on a common circle or line", {"concyclic": bad})
        else:
            out = {
                "score": len(pts),
                "valid": True,
                "metric": "no_four_concyclic_size",
                "size": size,
                "fixtureRef": fixture.get("fixtureRef"),
            }

elif kind == "grid-induced-path":
    raw = solution.get("path", solution.get("cells", [])) if isinstance(solution, dict) else solution
    size = int(fixture["size"])
    cells = []
    seen = set()
    for p in raw:
        if isinstance(p, dict):
            x, y = int(p.get("x")), int(p.get("y"))
        else:
            x, y = int(p[0]), int(p[1])
        if x < 0 or x >= size or y < 0 or y >= size:
            out = fail("all cells must lie inside the grid", {"cell": [x, y]})
            break
        if (x, y) in seen:
            out = fail("duplicate cell", {"cell": [x, y]})
            break
        seen.add((x, y))
        cells.append((x, y))
    if out is None:
        def adj(a, b):
            return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1
        bad = None
        for i in range(len(cells) - 1):
            if not adj(cells[i], cells[i + 1]):
                bad = ("step", [list(cells[i]), list(cells[i + 1])])
                break
        if bad is None:
            for i in range(len(cells)):
                for j in range(i + 2, len(cells)):
                    if adj(cells[i], cells[j]):
                        bad = ("chord", [list(cells[i]), list(cells[j])])
                        break
                if bad:
                    break
        if bad is not None:
            if bad[0] == "step":
                out = fail("consecutive cells must be grid-adjacent", {"edge": bad[1]})
            else:
                out = fail("not an induced path: two non-consecutive cells are adjacent", {"chord": bad[1]})
        else:
            out = {
                "score": len(cells),
                "valid": True,
                "metric": "grid_snake_length",
                "size": size,
                "fixtureRef": fixture.get("fixtureRef"),
            }

elif kind == "cyclic-ap3-free":
    raw = solution.get("set", []) if isinstance(solution, dict) else solution
    n = int(fixture["modulus"])
    try:
        vals = [int(x) for x in raw]
    except Exception:
        vals = None
        out = fail("set entries must be integers")
    if out is None:
        if any(v < 0 or v >= n for v in vals):
            out = fail(f"all values must be residues in 0..{n - 1}")
        elif len(set(vals)) != len(vals):
            out = fail("duplicate values are not allowed")
        elif n % 2 == 0:
            out = fail("modulus must be odd for this fixture")
        else:
            inv2 = (n + 1) // 2
            members = set(vals)
            bad = None
            for a, c in itertools.combinations(vals, 2):
                b = ((a + c) * inv2) % n
                if b != a and b != c and b in members:
                    bad = sorted([a, b, c])
                    break
            if bad is not None:
                out = fail("three submitted residues form a 3-term progression mod n", {"progression": bad})
            else:
                out = {
                    "score": len(vals),
                    "valid": True,
                    "metric": "cyclic_ap3_free_size",
                    "modulus": n,
                    "set": sorted(vals),
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "mult-sidon":
    raw = solution.get("set", []) if isinstance(solution, dict) else solution
    bound = int(fixture["bound"])
    try:
        vals = [int(x) for x in raw]
    except Exception:
        vals = None
        out = fail("set entries must be integers")
    if out is None:
        if any(v < 1 or v > bound for v in vals):
            out = fail(f"all values must be integers in 1..{bound}")
        elif len(set(vals)) != len(vals):
            out = fail("duplicate values are not allowed")
        else:
            products = [a * b for a, b in itertools.combinations(sorted(vals), 2)]
            if len(set(products)) != len(products):
                out = fail("all pairwise products must be distinct (multiplicative Sidon condition)")
            else:
                out = {
                    "score": len(vals),
                    "valid": True,
                    "metric": "mult_sidon_size",
                    "bound": bound,
                    "set": sorted(vals),
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "isosceles-free":
    raw = solution.get("points", []) if isinstance(solution, dict) else solution
    size = int(fixture["size"])
    pts = []
    seen = set()
    for p in raw:
        if isinstance(p, dict):
            x, y = int(p.get("x")), int(p.get("y"))
        else:
            x, y = int(p[0]), int(p[1])
        if x < 0 or x >= size or y < 0 or y >= size:
            out = fail("all points must lie inside the grid", {"point": [x, y]})
            break
        if (x, y) in seen:
            out = fail("duplicate grid point", {"point": [x, y]})
            break
        seen.add((x, y))
        pts.append((x, y))
    if out is None:
        bad = None
        for a, b, c in itertools.combinations(pts, 3):
            dab = (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
            dbc = (b[0] - c[0]) ** 2 + (b[1] - c[1]) ** 2
            dca = (c[0] - a[0]) ** 2 + (c[1] - a[1]) ** 2
            if dab == dbc or dbc == dca or dca == dab:
                bad = [list(a), list(b), list(c)]
                break
        if bad is not None:
            out = fail("three submitted points form an isosceles or degenerate triangle", {"triple": bad})
        else:
            out = {
                "score": len(pts),
                "valid": True,
                "metric": "isosceles_free_size",
                "size": size,
                "fixtureRef": fixture.get("fixtureRef"),
            }

elif kind == "distinct-directions":
    raw = solution.get("points", []) if isinstance(solution, dict) else solution
    size = int(fixture["size"])
    pts = []
    seen_pts = set()
    for p in raw:
        if isinstance(p, dict):
            x, y = int(p.get("x")), int(p.get("y"))
        else:
            x, y = int(p[0]), int(p[1])
        if x < 0 or x >= size or y < 0 or y >= size:
            out = fail("all points must lie inside the grid", {"point": [x, y]})
            break
        if (x, y) in seen_pts:
            out = fail("duplicate grid point", {"point": [x, y]})
            break
        seen_pts.add((x, y))
        pts.append((x, y))
    if out is None:
        directions = set()
        bad = None
        for a, b in itertools.combinations(pts, 2):
            dx = b[0] - a[0]
            dy = b[1] - a[1]
            g = math.gcd(abs(dx), abs(dy))
            dx //= g
            dy //= g
            if dy < 0 or (dy == 0 and dx < 0):
                dx, dy = -dx, -dy
            if (dx, dy) in directions:
                bad = [list(a), list(b)]
                break
            directions.add((dx, dy))
        if bad is not None:
            out = fail("two pairs of points share the same direction (parallel)", {"pair": bad})
        else:
            out = {
                "score": len(pts),
                "valid": True,
                "metric": "distinct_directions_size",
                "size": size,
                "fixtureRef": fixture.get("fixtureRef"),
            }

elif kind == "sparse-ruler":
    marks = solution.get("marks", solution) if isinstance(solution, dict) else solution
    length = int(fixture["length"])
    try:
        marks = [int(x) for x in marks]
    except Exception:
        marks = None
        out = fail("marks must be integers")
    if out is None:
        if any(m < 0 or m > length for m in marks):
            out = fail(f"all marks must lie in 0..{length}")
        elif len(set(marks)) != len(marks):
            out = fail("duplicate marks are not allowed")
        elif len(marks) < 2:
            out = fail("at least two marks are required")
        else:
            diffs = set()
            for a, b in itertools.combinations(sorted(marks), 2):
                diffs.add(b - a)
            missing = [d for d in range(1, length + 1) if d not in diffs]
            if missing:
                out = fail("some distances are not measurable", {"missing": missing[:10]})
            else:
                out = {
                    "score": len(marks),
                    "valid": True,
                    "metric": "ruler_marks",
                    "length": length,
                    "marks": sorted(marks),
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "grid-induced-cycle":
    raw = solution.get("cycle", solution.get("cells", [])) if isinstance(solution, dict) else solution
    size = int(fixture["size"])
    cells = []
    seen = set()
    for p in raw:
        if isinstance(p, dict):
            x, y = int(p.get("x")), int(p.get("y"))
        else:
            x, y = int(p[0]), int(p[1])
        if x < 0 or x >= size or y < 0 or y >= size:
            out = fail("all cells must lie inside the grid", {"cell": [x, y]})
            break
        if (x, y) in seen:
            out = fail("duplicate cell", {"cell": [x, y]})
            break
        seen.add((x, y))
        cells.append((x, y))
    if out is None:
        length = len(cells)
        if length < 4:
            out = fail("a coil must have at least 4 cells")
        else:
            def adj(a, b):
                return abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1
            bad = None
            for i in range(length):
                if not adj(cells[i], cells[(i + 1) % length]):
                    bad = ("step", [list(cells[i]), list(cells[(i + 1) % length])])
                    break
            if bad is None:
                for i in range(length):
                    for j in range(i + 1, length):
                        if j == i + 1 or (i == 0 and j == length - 1):
                            continue
                        if adj(cells[i], cells[j]):
                            bad = ("chord", [list(cells[i]), list(cells[j])])
                            break
                    if bad:
                        break
            if bad is not None:
                if bad[0] == "step":
                    out = fail("consecutive cells (cyclic) must be grid-adjacent", {"edge": bad[1]})
                else:
                    out = fail("not an induced cycle: two non-adjacent cells touch", {"chord": bad[1]})
            else:
                out = {
                    "score": length,
                    "valid": True,
                    "metric": "grid_coil_length",
                    "size": size,
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "knights-domination":
    raw = solution.get("knights", solution.get("points", [])) if isinstance(solution, dict) else solution
    n = int(fixture["size"])
    knights = []
    seen = set()
    for q in raw:
        if isinstance(q, dict):
            r, c = int(q.get("row", q.get("x"))), int(q.get("col", q.get("y")))
        else:
            r, c = int(q[0]), int(q[1])
        if r < 0 or r >= n or c < 0 or c >= n:
            out = fail("all knights must lie on the board", {"knight": [r, c]})
            break
        if (r, c) in seen:
            out = fail("duplicate knight", {"knight": [r, c]})
            break
        seen.add((r, c))
        knights.append((r, c))
    if out is None:
        if not knights:
            out = fail("at least one knight is required")
        else:
            moves = [(1, 2), (1, -2), (-1, 2), (-1, -2), (2, 1), (2, -1), (-2, 1), (-2, -1)]
            uncovered = None
            for r in range(n):
                for c in range(n):
                    if (r, c) in seen:
                        continue
                    if not any((r + dr, c + dc) in seen for dr, dc in moves):
                        uncovered = [r, c]
                        break
                if uncovered:
                    break
            if uncovered is not None:
                out = fail("board is not fully dominated by the knights", {"uncovered": uncovered})
            else:
                out = {
                    "score": len(knights),
                    "valid": True,
                    "metric": "knights_used",
                    "size": n,
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "geom-progression-free":
    raw = solution.get("set", []) if isinstance(solution, dict) else solution
    bound = int(fixture["bound"])
    try:
        vals = [int(x) for x in raw]
    except Exception:
        vals = None
        out = fail("set entries must be integers")
    if out is None:
        if any(v < 1 or v > bound for v in vals):
            out = fail(f"all values must be integers in 1..{bound}")
        elif len(set(vals)) != len(vals):
            out = fail("duplicate values are not allowed")
        else:
            members = set(vals)
            bad = None
            for a, c in itertools.combinations(sorted(vals), 2):
                ac = a * c
                s = math.isqrt(ac)
                if s * s == ac and s != a and s != c and s in members:
                    bad = [a, s, c]
                    break
            if bad is not None:
                out = fail("three submitted values form a geometric progression", {"progression": bad})
            else:
                out = {
                    "score": len(vals),
                    "valid": True,
                    "metric": "geom_progression_free_size",
                    "bound": bound,
                    "set": sorted(vals),
                    "fixtureRef": fixture.get("fixtureRef"),
                }

elif kind == "sidon-3d":
    raw = solution.get("points", []) if isinstance(solution, dict) else solution
    size = int(fixture["size"])
    pts = []
    seen = set()
    for p in raw:
        if isinstance(p, dict):
            x, y, z = int(p.get("x")), int(p.get("y")), int(p.get("z"))
        else:
            x, y, z = int(p[0]), int(p[1]), int(p[2])
        if any(v < 0 or v >= size for v in (x, y, z)):
            out = fail("all points must lie inside the grid", {"point": [x, y, z]})
            break
        if (x, y, z) in seen:
            out = fail("duplicate point", {"point": [x, y, z]})
            break
        seen.add((x, y, z))
        pts.append((x, y, z))
    if out is None:
        sums = [(a[0] + b[0], a[1] + b[1], a[2] + b[2]) for a, b in itertools.combinations(pts, 2)]
        if len(set(sums)) != len(sums):
            out = fail("all pairwise sum vectors must be distinct (3D Sidon condition)")
        else:
            out = {
                "score": len(pts),
                "valid": True,
                "metric": "sidon_3d_size",
                "size": size,
                "fixtureRef": fixture.get("fixtureRef"),
            }

elif kind == "heilbronn-disk":
    points = as_points(solution, "points")
    n = int(fixture["n"])
    radius = 1.0 / math.sqrt(math.pi)
    cx = cy = radius
    if len(points) != n:
        out = fail(f"expected exactly {n} points", {"submitted": len(points)})
    elif any((not math.isfinite(x)) or (not math.isfinite(y)) or (x - cx) ** 2 + (y - cy) ** 2 > radius * radius + 1e-9 for x, y in points):
        out = fail("all points must lie in the disk of area 1 (center (R,R), radius R=1/sqrt(pi))")
    else:
        best = min_triangle_area(points)
        out = {
            "score": round(best, 10),
            "valid": True,
            "metric": "minimum_triangle_area",
            "n": n,
            "regionArea": 1,
            "fixtureRef": fixture.get("fixtureRef"),
        }

elif kind == "postage-stamp":
    raw = solution.get("denominations", solution.get("set", [])) if isinstance(solution, dict) else solution
    h = int(fixture["stamps"])
    k = int(fixture["denominations"])
    bound = int(fixture["bound"])
    try:
        vals = [int(x) for x in raw]
    except Exception:
        vals = None
        out = fail("denominations must be integers")
    if out is None:
        if any(v < 1 or v > bound for v in vals):
            out = fail(f"denominations must be integers in 1..{bound}")
        elif len(set(vals)) != len(vals):
            out = fail("duplicate denominations are not allowed")
        elif len(vals) != k:
            out = fail(f"exactly {k} denominations are required", {"submitted": len(vals)})
        elif 1 not in vals:
            out = fail("denomination 1 is required to represent every value")
        else:
            cap = h * max(vals)
            inf = h + 1
            min_stamps = [0] + [inf] * cap
            for v in range(1, cap + 1):
                best = inf
                for d in vals:
                    if d <= v:
                        c = min_stamps[v - d] + 1
                        if c < best:
                            best = c
                min_stamps[v] = best
            reach = 0
            for v in range(1, cap + 1):
                if min_stamps[v] <= h:
                    reach = v
                else:
                    break
            out = {
                "score": reach,
                "valid": True,
                "metric": "postage_range",
                "stamps": h,
                "denominations": sorted(vals),
                "fixtureRef": fixture.get("fixtureRef"),
            }

elif kind == "distinct-distance-3d":
    raw = solution.get("points", []) if isinstance(solution, dict) else solution
    size = int(fixture["size"])
    pts = []
    seen = set()
    for p in raw:
        if isinstance(p, dict):
            x, y, z = int(p.get("x")), int(p.get("y")), int(p.get("z"))
        else:
            x, y, z = int(p[0]), int(p[1]), int(p[2])
        if any(v < 0 or v >= size for v in (x, y, z)):
            out = fail("all points must lie inside the grid", {"point": [x, y, z]})
            break
        if (x, y, z) in seen:
            out = fail("duplicate point", {"point": [x, y, z]})
            break
        seen.add((x, y, z))
        pts.append((x, y, z))
    if out is None:
        dists = [(a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2 for a, b in itertools.combinations(pts, 2)]
        if len(set(dists)) != len(dists):
            out = fail("all pairwise distances must be distinct")
        else:
            out = {
                "score": len(pts),
                "valid": True,
                "metric": "distinct_distance_3d_size",
                "size": size,
                "fixtureRef": fixture.get("fixtureRef"),
            }

else:
    out = fail("unknown fixture type: " + str(kind))

(root / "score.json").write_text(json.dumps(out, indent=2) + "\n")
print(json.dumps(out, sort_keys=True))
