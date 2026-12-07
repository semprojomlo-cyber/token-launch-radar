# After Hours — Token Launch Radar

A token launch radar for make.fun's `token-radar-01` bounty: every pre-token
protocol in the sealed snapshot, ranked by an implied value the model derives
from the snapshot's own figures.

## The model (`after-hours-1`)

```
implied = TVL x peer multiple x growth x maturity
```

- **Peer multiple**: the median market-cap / TVL of the live-token protocols in
  the same category, shrunk toward the global median when a category has few
  live peers — so a thin category cannot invent its own multiple. Each
  protocol's ratio is capped at 5× first: a token worth more than five times
  its TVL is a thin-TVL outlier, not a pricing anchor.
- **Growth**: the protocol's 7-day TVL change, clamped to -50%…+100%, weight
  0.45 — a hot week lifts value but cannot double it.
- **Maturity**: `0.70 + min(age, 1460)/1460 x 0.30` (0.85 when the listing date
  is unknown) — older protocols earn more of their multiple.

No protocol name is ever special-cased. The board ranks all 342 pre-token
protocols in the snapshot, watchlist included; the 24 largest live-token
protocols are shown apart, at the market's own value, and their market-cap /
TVL ratios are the peers the model prices against.

## Run it

```sh
node main.ts --input <snapshot.json> --output <dir>
```

Reads `/input/snapshot.json` by default, writes `board.json`, `data.js`,
`dashboard/`, `screenshots/` and `dossier.json` to `/output`
(`MAKEFUN_OUTPUT_DIR` stands in for `/output` outside the grader).

## The dashboard

A static page, no framework and no network: `dashboard/index.html`,
`dashboard/app.css`, `dashboard/app.js` read `data.js`. Sortable and
filterable board (search, category, chain, watchlist-only), a detail view per
protocol with the model's working and a six-step farm plan, and a Live view
of the already-trading protocols.

## Files

- `main.ts` — the entry program.
- `lib/model.ts` — the peer-multiple model, farm plans, snapshot parsing.
- `vendor/makefun-board.ts` — make.fun's dossier library, vendored as-is.
- `dashboard/` — the After Hours page.
- `screenshots/` — board, detail and filtered views of the page.
- `tools/make_screenshots.py` — renders the screenshots from `board.json`.
