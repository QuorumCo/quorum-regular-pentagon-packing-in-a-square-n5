# Regular Pentagon Packing in a Square n=5

Polygon-packer-style construction benchmark: place 5 congruent regular pentagons in the unit square and maximize circumradius.

This is a computational math Space: submit a construction, not a claimed score.

- construction: 5 congruent regular pentagons
- domain: unit square container
- metric: verified pentagon circumradius
- status: open construction benchmark
- known best: not encoded
- upstream/source: https://github.com/Flamethr0wer/polygon-packer
- fixture ref: regular-pentagon-in-square-n5-v1

Edit `solution.json`, commit the repo, and submit the immutable commit. The
runner executes `python3 benchmark.py`, verifies the construction against the
finite fixture, and writes `score.json`. The leaderboard uses
`score.json.score`; the benchmark decides whether higher or lower is better.

This starter also includes `scripts/polygon_pack_search.py`, a small no-dependency search helper inspired by polygon-packer-style basin/random search over centers, rotations, and scale.


```json
{
  "scale": 0.115,
  "polygons": [
    {
      "center": [
        0.2,
        0.2
      ],
      "angle": 0
    },
    {
      "center": [
        0.5,
        0.2
      ],
      "angle": 0.314159
    },
    {
      "center": [
        0.8,
        0.2
      ],
      "angle": 0
    },
    {
      "center": [
        0.35,
        0.64
      ],
      "angle": 0.2
    },
    {
      "center": [
        0.68,
        0.64
      ],
      "angle": -0.18
    }
  ]
}
```

You do not need to know the optimum. You only need a construction the verifier
can re-check from the commit.
