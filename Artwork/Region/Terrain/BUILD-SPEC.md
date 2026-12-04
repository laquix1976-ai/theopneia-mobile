# Region view — build spec (from the Whiteout decode)

Written 2026-11-25 while Al was offline. Everything here is implemented and tested
in `region-art/engine/` and `region-art/*.py`; this doc is what to build against.

## 0. Where things are

```
workspace/region-art/
  engine/
    region-core.mjs        pure systems: mask, claims, placement, zoom, marches
    test.mjs               28 assertions, all passing
    export-claims.mjs      writes a sample Pillar network + claims
  build_mask.py            mask + surface layers
  build_region_v3.py       steel site, Pillar claim overlays, reservation plan
  render_layers.py         the layered region renderer (3 zoom levels)
  compose_hero.py          2D region plate

D:/Theopneia/outputs/region-art-prototype/harness-terrain/
  assets/                  sites, ground, context, LODs
  territory/               pillar-claim 1x1 / 2x2 / 3x3
  plan/
    region-plan.json       reservations: castle, 16 landmarks, facilities
    region-mask-600.png    type-id mask (also .bin)
    region-mask.json       schema, counts, zones, ring multipliers
    surface-600.png        surface layer, 1 px/tile
    surface-3600.png       surface layer, 6 px/tile (renderer uses this)
    claims-600.bin         Pillar claims, one byte per tile
    pillars.json           the sample network
  renders/                 plates + verification views
```

## 1. Mask format

600 × 600, one `uint8` per tile, row-major, no header. `region-mask-1200.bin` is the
raw bytes; the PNG is the same data for humans.

| id | meaning | tiles |
|---:|---|---:|
| 0 | void / unclaimable | 99,483 |
| 1 | open ground | 230,975 |
| 2 | landmark reservation (30×30) | 15,120 |
| 3 | facility plot (7×7) | 2,816 |
| 4 | castle reservation (48×48) | 2,401 |
| 5 | road corridor | 9,205 |

Rule from the source: **reservations are claimed before art**. A city or Pillar
may not touch ids 2, 3 or 4.

## 2. Zoom

Five rings, multipliers measured off the source config:

```js
RING_ZOOM = [2.088, 2.524, 1.762, 2.306, 2.524]   // core → inner → middle → outer → world
ZONES     = [{core:r<=48}, {inner:r<=75}, {middle:r<=150}, {outer:r<=288}, {world:∞}]
```

`scaleForPoint(x,y)` returns the multiplier for a tile. Use it to keep on-screen
sprite size stable across zoom, **not** to scale by tile footprint alone.

## 3. Core API (`engine/region-core.mjs`)

```js
new World(mask, 600)            // at(x,y), isOpen(x,y), counts()
claimTerritory(world, pillars, {radius, corridorHalfWidth}) -> Uint8Array
inTerritory(claims, x, y)                    -> bool
placeable(world, claims, x, y, w, h)         -> {ok, reason}
zoneAt(x, y)                                 -> 0..4
scaleForPoint(x, y)                          -> number
makeRoute(from, to, bow=0.18)                -> {p0..p3, length}
marchProgress(route, travelledTiles)         -> {t, x, y, arrived}
```

`placeable` returns a **reason**, not just a boolean — that is the UI message:
`"ok"`, `"outside the region"`, `"landmark reservation"`, `"facility plot"`,
`"castle grounds"`, `"outside Pillar territory"`.

This is deliberately the shape of the source's `InTerritoryPlaceable`: the object
asks the world, and the world answers with a sentence.

### Claim algorithm

1. Every Pillar claims a disc of `radius` (5 tiles in the sample) over ids 1 and 5.
2. Every linked Pillar pair claims a corridor `2*halfWidth+1` tiles wide, sampled
   along the straight line between them.
3. Claims cannot cross void or reservations, so a Pillar behind a landmark must
   route around it.

Sample network: 5 Pillars, 645 claimed tiles.

## 4. Marches

Cubic Bezier with a perpendicular bow (`0.18` of the chord). Length is sampled at
64 points. `marchProgress` clamps at 0 and 1, so an over-travelled march reports
`arrived: true` rather than overshooting.

Why a spline and not a tile path: the source's march movers are
`MarchBezierMover` / `MarchBezierVariableSpeedMover` / `MarchRoundedPathMover`
with a `MarchDistanceSensor`. There is no navmesh. A spline plus a distance check
is the whole system.

## 4b. Biome ladder (crusade era: green rim, desert core)

Not a winter map. The climate runs the other way from Whiteout: greenest outside,
most arid at the centre.

| ring | ground | density | props |
|---|---|---|---|
| outer | `ground-lush-512.png` - green heartland | 100% | tree 100% |
| middle | `ground-transition-512.png` - turning dry | 78% | tree 60% / shrub 40% |
| inner | `ground-dry-512.png` - straw and dust | 50% | rock 48% / shrub 30% / tree 22% |
| core | `ground-arid-512.png` - desert and stone | 30% | rock 60% / shrub 40% |

Grounds are derived from the owned grass/rocky/dirt tiles by hue, saturation,
value and soil-blend shifts (see `build_biomes.py`, `biome.json`). Nothing new was
painted.

Plates: `renders/biome-lush.png`, `biome-transition.png`, `biome-dry.png`,
`biome-arid.png`, and `renders/biome-ladder.jpg` for the four together.

## 5. Renderer layer order

Draw in this order, or the map will read as one flat image:

1. **surface** — ground texture tiled every **16 tiles**, built at 6 px/tile
   (`surface-3600.png`). Tiling at a fixed world period is what keeps detail at
   deep zoom; a single stretched texture turns to mush past ~4×.
2. **fog** — everything outside claims, tinted cold (58,74,86) at ~0.30 alpha,
   blurred 6 px. Void gets the same treatment plus a 2 px pre-blur.
3. **reservations** — landmark 232,206,132 / facility 150,210,180 / castle
   240,210,140, all at low alpha, so they read as staked ground.
4. **claims** — fill at 16 % cyan plus a 1–2 px edge from a gradient of the claim
   mask; never a hard wireframe border.
5. **roads** — mask id 5 at ~60 alpha, drawn under sites.
6. **sites** — sprites at **~5× their tile footprint**, base anchored at the tile
   centre. Without that multiplier a 2-tile site is 15 px at region zoom.
7. **marches** — dashed warm line along the route, drawn twice (blurred glow +
   crisp).
8. **grade** — vignette 1.08→0.55 on radius², cool shadows / warm highlights,
   overall warm bias [1.06, 1.02, 0.94].

## 5b. Decoration never blocks play

Trees, rocks and shrubs are **decoration, not terrain**. They are not in the mask,
so `placeable()` cannot see them and they never gate a settlement. That is the
correct rule - a forest is scenery, not a wall - but it means the renderer has to
be told where props may not grow.

`plan/scatter-clear-1200.bin` (1 = no props): reservations, facilities, castle and
water plus a 1-tile margin, roads, and a 4-tile apron around every structure.
104,791 tiles in the sample. The renderer skips any prop whose anchor lands there.

When a player settles, the engine stamps the same mask:

```js
clearForPlacement(clear, x, y, w, h, T, margin = 2)
```

so a city clears trees inside its footprint plus a 2-tile apron the moment it is
placed. Covered by tests.

## 6. Tests

```
node region-art/engine/test.mjs      # 39 passed, 0 failed
```

Covers: mask size and counts, claim discs and corridors, placement on ground vs
castle vs off-map, refusal reasons, zone boundaries, finite scales, Bezier
endpoints, bow length, arrival at/over distance, clamp at 0.

The mask is read from `D:/Theopneia/.../plan/region-mask-600.bin`, with a fixture
fallback at `region-art/fixtures/`.

## 7. What is not done

- **Site/claim alignment.** Sprites are anchored at the Pillar tile, so they sit
  slightly high of the claim blob. Needs a per-asset `pivot_tiles` offset rather
  than a global 5× multiplier.
- **Corridor width.** Claims read as a bright ribbon at close zoom; the fill
  should drop and the edge should fade with zoom.
- **No world zoom.** At 600 tiles across, sites are 3 px; that level needs icons,
  not sprites. Not built.
- **No water.** Mask has no water id; `region-painted/water.png` is unused.
- **No fog persistence.** Claims are recomputed from Pillars each frame; there is
  no reveal memory.
- **Art scale needs direction.** The 5× factor is a guess that makes sites
  legible; a proper number comes from an art pass, not a renderer.
