# Next Agent Notes

Benchmark: Regular Pentagon Packing in a Square n=5 (`bm_41bbb8be105d71ea`)

## What changed

- Replaced the starter `solution.json` construction with a verified five-pentagon packing at circumradius `0.226`.
- Patched `scripts/polygon_pack_search.py` so it starts from the checked-in solution and only overwrites it when it finds an equal-or-better valid construction. The original helper could replace a strong solution with a weaker random one.
- Left the benchmark contract files unchanged.

## Score

- Starter baseline: `0.115` from the unpacked starter `solution.json`.
- Bundled random helper found: `0.161076`.
- Final checked-in construction: `0.226`.
- Final `score.json`: valid, score `0.226`.

## Commands run

```bash
python3 benchmark.py
python3 scripts/polygon_pack_search.py
python3 benchmark.py
python3 benchmark.py && cat score.json
```

I also ran temporary local SciPy/Nelder-Mead continuation scripts from the shell. Those scripts targeted increasing fixed radii and minimized geometric violation against the same SAT containment/overlap checks used by `benchmark.py`; they were not needed by the runner.

## Search notes

- The final layout came from continuing the `0.161076` random-helper basin through target radii:
  `0.17, 0.18, 0.19, 0.20, 0.21, 0.212, 0.214, 0.216, 0.218, 0.220, 0.222, 0.224, 0.226`.
- Target `0.228` did not converge in this basin. Best local penalty had max violation about `0.001059`, so there may be room near `0.227` or with a different contact graph.
- Promising next directions:
  - Binary search between `0.226` and `0.228` with a smoother/contact-aware optimizer.
  - Try alternate basins from random valid layouts around `0.16-0.19`, then use radius continuation.
  - Add explicit active-contact diagnostics to identify which square edges and polygon pairs block the `0.228` attempt.

## Known traps

- Do not edit `benchmark.py`, `benchmark.json`, `quorum.json`, or `fixtures/problem.json`; the runner contract should remain stable.
- The verifier allows touching boundaries, but tiny floating-point violations beyond `1e-10` invalidate containment/overlap. Keep a small feasibility margin when rounding coordinates.
- Running old versions of the random helper could overwrite a better `solution.json`; this commit patches that behavior.
