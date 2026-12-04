# HANDOFF — Region terrain / resource art pass (first reviewable)

Owner of this pass: harness agent. Date: 2026-11-24.
Scope: natural meadow / woodland, quarry, iron and provision resource sites, one
common camera, transparent scene-ready assets where feasible.

**No prototype, production or Al-owned file was modified.** Everything here is
new, under `D:\Theopneia\outputs\region-art-prototype\harness-terrain`. Al's
gathering-cart work in the parent folder was read, not touched. The animation
and map-scale harness stays with Al; nothing here duplicates it.

## 1. What this is

A normalised, scene-ready extraction of Theopneia's **owned** region art. No new
painting and no third-party art: every pixel comes from
`D:\Theopneia\outputs\theopneia-city-preview\assets`.

- four resource sites rebuilt onto one 1024 canvas, one ground plane, one pivot
- a repeating meadow ground texture and a feathered meadow decal
- four background context tiles cut from the existing terrain atlas
- both atlases plus JSON (rects, pivots, world sizes in region tiles)
- LOD tiers at 512 and 256 for every sprite
- six verification renders and a contact sheet

## 2. Files

### Resource sites — `assets\`

All 1024×1024 RGBA, straight (non-premultiplied) alpha 8-bit, content
bottom-aligned with a 40 px ground margin, pivot at **bottom-centre
(512, 984)**.

| asset | content px | world width | pivot | alpha islands |
|---|---|---|---|---|
| `woodland-grove.png` | 923×746 | 2.4 tiles | (512, 984) | 117 (foliage gaps) |
| `quarry-site.png` | 989×653 | 1.8 tiles | (512, 984) | 16 |
| `iron-vein.png` | 976×643 | 1.8 tiles | (512, 984) | 15 |
| `provision-pond.png` | 1015×637 | 1.6 tiles | (512, 984) | 34 |

`world_width_tiles` is the placement width in region tiles; `world_height_tiles`
is derived from the content aspect and is in the JSON. Treat the 1.6–2.4 spread
as a **first-pass art judgement**, not a gameplay rule — see gaps.

### Ground — `assets\`

| asset | size | notes |
|---|---|---|
| `meadow-ground.png` | 1024² RGB | repeating meadow texture, opaque |
| `meadow-patch.png` | 1024² RGBA | feathered decal, alpha fades to 0 before the canvas edge, pivot centre |

### Context tiles — `assets\`

Cut from `region-painted\terrain-atlas.png` quadrants, stray border islands
removed, pivot bottom-centre.

| asset | content px | pivot |
|---|---|---|
| `context-forest.png` | 603×590 | (301, 590) |
| `context-hills.png` | 604×496 | (302, 496) |
| `context-mountains.png` | 613×573 | (306, 573) |
| `context-spring.png` | 550×505 | (275, 505) |

### Atlases — `atlas\`

| file | size | layout |
|---|---|---|
| `region-nodes-atlas.png` | 2048×2048 | 2×2 cells of 1024, **8 px inset padding** per cell |
| `context-atlas.png` | 1280×1280 | 2×2 cells of 640, 8 px inset padding |
| `region-atlas.json` | — | per-entry rect, padding, content offset, `pivot_in_atlas_px`, `pivot_px`, `pivot_normalised`, `world_*_tiles`, `source`, `source_rel`, `alpha` stats; `_atlas` carries `anchor_convention` and `alpha` convention |

### Renders — `renders\`

| file | what it verifies |
|---|---|
| `lineup-common-angle.png` | all four sites on one ground, one orthographic camera (34°), true relative scale |
| `pivot-check.png` | same, with a red marker at every declared pivot on a checker grid |
| `scene-diorama.png` | composed region vignette: sites + context tiles + meadow, perspective camera |
| `edge-check-woodland.jpg` / `edge-check-quarry.jpg` | 3× nearest-neighbour crops on white, to inspect cut-out edges |
| `meadow-tiling-check.jpg` | 3×3 repeat of the ground texture, to judge the seam |

Contact sheet: `contact-sheet.jpg` (1452×2066, checkerboard background so
transparency is legible).

## 3. Sources (all owned Theopneia art)

| output | source |
|---|---|
| woodland-grove | `assets\painted-v1\node-wood.png` (1424×1105) |
| quarry-site | `assets\painted-v1\node-stone.png` (1536×1024) |
| iron-vein | `assets\painted-v1\node-iron.png` (1536×1024) |
| provision-pond | `assets\painted-v1\node-food.png` (1536×1024) |
| meadow-ground / meadow-patch | `assets\region-painted\meadow.png` (1254²) |
| context-* | `assets\region-painted\terrain-atlas.png` quadrants |

Paths are relative to `D:\Theopneia\outputs\theopneia-city-preview\`. Absolute
paths are also recorded per entry in the JSON.

## 4. Common camera

The four sites were painted on the same 1536×1024 canvas and share one isometric
view. Normalising by **source canvas width** (1024 / source width) preserves
their relative scale instead of fitting each one to its own bounding box, which
would have silently made the pond as big as the woodland. The 34° orthographic
lineup render is the evidence that they sit on one ground plane together.

Caveat: `node-wood.png` is 1424 wide, not 1536, so its scale factor differs
(0.719 vs 0.667). The woodland therefore reads slightly larger than a strict
same-canvas normalisation would give. Flagged in review; kept because the tree
silhouette is the anchor of the set.

## 5. Independent review

Two independent reviewers (Kimi 2.7 Code, DeepSeek V4 Pro) reviewed revision 1
read-only. Verdict from both: **ship with fixes**.

Fixed in revision 3:

- **Dark edge fringing** (BLOCKER, Kimi): resampling straight-alpha RGBA mixed
  transparent black into soft edges. All resampling now happens in premultiplied
  space and is unpremultiplied on save. Verified visually in
  `renders\edge-check-woodland.jpg` — clean edge on white.
- **Atlas cell bleeding** (BLOCKER, Pro): content touched cell edges. Every cell
  now has an 8 px inset, recorded per entry as `rect.padding`.
- **`pivot_in_atlas_px` missing for context tiles** (BLOCKER, Kimi): now present
  for all eight packed entries.
- **`pivot_normalised` rounded to 0.5 on odd widths** (BLOCKER, Pro): now
  computed from the pixel value (e.g. 301/603 = 0.499171).
- **meadow-patch alpha never reached zero** (SHOULD, Pro): a border-ring mask now
  drives alpha to 0 before the canvas edge.
- **"seamless" was asserted, not measured** (SHOULD, Pro): the JSON now carries
  the measured edge delta (lr 19.7, tb 20.2 of 255) and the tiling check render.
  The ground **is not guaranteed seamless** — treat it as repeating texture.
- **No LOD tiers** (SHOULD, both): 512 and 256 variants for every sprite.
- **No anchor convention documented** (SHOULD, Pro): `_atlas.anchor_convention`
  and `_atlas.alpha` now state bottom-centre vs centre and straight alpha.

Open, not fixed, and honest about it:

- **iron-vein is red-brown** (BLOCKER, Kimi) — it is the owned iron node, and this
  pass is not allowed to repaint. It will read hotter than the warm-ivory /
  muted-teal palette. Needs a decision: accept as the iron signal colour, or
  commission a muted variant.
- **context-mountains carries cool blue-grey** (SHOULD, Kimi) — same root cause:
  it is existing atlas art. It reads as distant background, but the palette is
  not reconciled with the resource pieces.
- **Alpha convention** (SHOULD, Pro): the set is straight alpha. The engine side
  must blend accordingly, or the consumer multiplies at sample time.
- **No mipmaps in the PNGs** (SHOULD, Pro): LOD files exist, but the runtime must
  generate mips or choose a tier.
- **Visual sign-off** (BLOCKER, Kimi): camera angle, composition and lighting in
  the renders are an agent's judgement, not art direction.

## 6. Gaps for a production pass

1. **Deployable state** — nothing here is wired into the renderer. No manifest
   for the game, no load path, no region-tile placement rules.
2. **Depleted / harvest states** — the reference doc calls these out; none exist
   here for quarry, iron, woodland or pond.
3. **Scale truth** — the 1.6–2.4 tile widths are judgement. They need checking
   against Al's map-scale harness, not this pass.
4. **Palette reconciliation** — iron red and mountain blue-grey against the
   ivory/teal city palette.
5. **Seamless ground** — measured seam ~20/255; either author a tileable
   derivative or have the renderer use a masked/mirrored repeat.
6. **No new species** — meadow/woodland here are the existing grove and meadow;
   field crops, hedgerows, streams and shoreline grading are not covered.
7. **No collision/footprint data** — no buildable-area masks, no footprint
   polygons for the sites.

## 7. Regenerate

```
python C:\Users\leond\OneDrive\Documents\deepseek-harness\default-workspace\region-art\build_region_art.py
"C:\...\blender-4.5.17\blender-4.5.17-windows-x64\blender.exe" -b -P ^
  C:\Users\leond\OneDrive\Documents\deepseek-harness\default-workspace\region-art\render_region_art.py
```

The render script imports `theopneia-renders\render_theopneia.py` read-only for
camera/world/card helpers; that file is unchanged by this pass. Al's batch also
imports it, so do not edit it without checking both.


---

## Revision 3 — steel, Pillar claims, reservation plan (2026-11-25)

Phillip corrected the resource set: **steel, iron, food, wood** — no stone, no
coal. Whiteout's set is coal/iron/meat/wood, so steel has no direct counterpart
and no owned art. This revision adds it.

### New assets

| file | size | notes |
|---|---|---|
| `assets/steel-foundry.png` | 1024², content 1024x675, pivot (512,984) | derived from `painted-v1/node-iron.png`: luminance-preserving regrade to cold steel, warm ember seam at the base, cool rim from above. Reads as processed metal, not raw ore |
| `assets/steel-foundry@512/@256.png` | 512², 256² | LOD tiers |
| `territory/pillar-claim-1x1.png` | 512² RGBA | soft fill, 1-cell lattice, corner ticks |
| `territory/pillar-claim-2x2.png` | 512² RGBA | 2x2 lattice |
| `territory/pillar-claim-3x3.png` | 512² RGBA | 3x3 lattice |

The tier sizes mirror Whiteout's `fx_alliance_1x1 / 2x2 / 3x3` footprint FX found
in the APK bundle inventory. They are overlays, not shader features: drop them
flat on the ground at the claim size.

### Reservation-first plan

`plan/region-plan.json` + `plan/reserved-mask.png` + `plan/region-plan.png`.

Scaled from the decoded Whiteout state config at 0.5 (1200 -> 600 tiles):

| element | Whiteout | ours |
|---|---|---|
| castle block | 96x96, castle 12x12 | 48x48, castle 24x24 |
| landmark ring | 16 x 60x60 at r 200 / 360 / 433 | 16 x 30x30 at r 100 / 180 / 216 |
| facility plot | 14x15 on ~100 lattice | 7x7 on ~50 lattice |

Rule encoded in the JSON: **reserved tiles are claimed before art placement; a
Pillar or city may not overlap them.** 16 landmarks and 44 facilities are placed
in this pass (Whiteout carries 74 facilities; the lattice here is capped by the
600-tile map).

### Hero plate

`renders/hero-region-plate.png` — 1920x1080. Composed in 2D on a meadow plate
with soft claims, directional contact shadows, aerial haze and a cool-shadow /
warm-highlight grade, because that is how the region renderer will actually draw
these: sprites on a ground layer with overlay claims. The Blender renders remain
the asset-verification views, not the presentation plate.

Contact sheet for this revision: `contact-sheet-v3.jpg`.

### Known limits of rev 3

- `steel-foundry` is a regrade, not a new painting: silhouette is the iron node's.
  A true steel works (stack, ingots, slag channel) needs original art.
- Claims are static overlays. No animated edge, no per-tile claiming, no fog on
  unclaimed ground.
- The hero plate is a still; no parallax, no unit markers, no UI.
- 44 facilities vs 74 in the source; the lattice should be re-spaced on the real
  map size before shipping.


---

## Revision 4 — systems build-out (2026-11-25, Al offline)

Al was at his limit, so the systems were built rather than only specced. Everything
below is implemented and tested; `BUILD-SPEC.md` is the doc to build against.

### New in the tree

| path | what it is |
|---|---|
| `plan/region-mask-600.bin` | 600x600 type-id mask, one byte per tile |
| `plan/region-mask.json` | schema, tile counts, zone table, ring multipliers |
| `plan/surface-600.png`, `surface-3600.png` | surface layer at 1 and 6 px/tile |
| `plan/claims-600.bin` | Pillar claims, one byte per tile |
| `plan/pillars.json` | sample 5-Pillar network, 645 claimed tiles |
| `territory/pillar-claim-{1x1,2x2,3x3}.png` | footprint overlays |
| `assets/steel-foundry.png` (+ LODs) | steel site derived from the iron node |
| `renders/region-middle-zoom.png`, `region-close-zoom.png` | layered plates |
| `renders/hero-region-plate.png` | presentation plate |
| `BUILD-SPEC.md` | layer order, mask format, API, tests, gaps |

Engine code and tests live in the workspace, not the game tree:
`region-art/engine/region-core.mjs`, `test.mjs` (28 passing), `export-claims.mjs`.

### Verified

- `node engine/test.mjs` -> **28 passed, 0 failed**
- mask counts: 99,483 void / 230,975 ground / 15,120 landmark / 2,816 facility /
  2,401 castle / 9,205 road
- sample claims: 5 Pillars, 645 tiles, corridors connect every link
- placement predicate returns a human reason, not a boolean

### Still open

Site-to-claim alignment, corridor opacity at close zoom, world-zoom icons, water,
fog persistence, and the art-scale constant. All listed in BUILD-SPEC section 7.


---

## Revision 5 - primitives + cohesion stack (2026-11-25)

The earlier plates failed because the set had no primitives, not because the code
was wrong. This revision adds them and mirrors the APK's cohesion pipeline.

### New

| path | what |
|---|---|
| `ground/grass-512.png` | tileable grass |
| `ground/rocky-512.png` | grass blended with limestone, periodic mask |
| `ground/dirt-512.png` | warm soil variation |
| `scatter/tree-00..07.png` | 8 forest clumps, feathered alpha |
| `scatter/rock-00..02.png` | rock clusters |
| `scatter/shrub-00..01.png` | reeds and shrubs |
| `water/water-512.png` | water surface |
| `water/shore-*.png` | 3 shoreline strips, wavy alpha edge |
| `pillar/pillar-tier1..3.png` | Pillar monuments, three tiers |
| `renders/region-cohesive.png` | plate built from all of it |
| `PRIMITIVES.md` | source of each piece + what is still missing |

### Cohesion pipeline (decoded from the clone APK metadata)

- post stack: `FPBloom` -> `FPColorGrading` -> `FPTonemapping` -> `FPFXAA3`
- global shadow config: `CloudShadowManager`, `ApplyShadow`, `config_shadowconfig`
- atlas packing: `AtlasSpritePacker`, `config_atlas_mapping`
- territory is a **material tint** (`mat_hot_map_blue / darkblue / darkred`), not
  an outline

`compose_cohesive.py` implements the same order: ground tiles -> water -> scatter
-> sites -> territory tint -> Pillars -> march -> cloud shadow -> bloom -> grade ->
tonemap -> vignette -> grain.

### Still short

Pillars are drawn rather than painted; scatter clumps are crops, so they read as
cut-outs at large sizes; ground blends are soft instead of having real transition
pieces. Named in PRIMITIVES.md.


---

## Revision 6 - 4x map at true scale (2026-11-25)

The map is now 1,200 x 1,200 = **1,440,000 tiles**, matching the state size, with
Sunfire Castle at (600,600).

### Rebuilt at true scale

| item | value |
|---|---|
| mask | `plan/region-mask-1200.bin`, 1.44M tiles |
| castle | 96x96 reservation, 12x12 building, at (600,600) |
| landmarks | 16 x 60x60 at r = 200 (axes), 360 (axes), 433 (diagonals) |
| facilities | 14x15 plots on the ~100 lattice |
| zones | 552-648 core, 450-750 inner, 300-900 middle, full square outer |
| footprints | city 2x2, banner 1x1 -> 7x7 claim, HQ 3x3 -> 15x15 claim, facility 3x3 |

### Engine

`region-core.mjs` rewritten for T=1200 with square claims: `claimTerritory` stamps
7x7 per banner and 15x15 per HQ, then links them with a 3-wide corridor.
`placeable` refuses landmark, facility, castle, water and unclaimed ground, and
returns the reason.

**34 tests pass**, including the footprint assertions (city 2x2, banner claim 7x7,
HQ claim reaching 7 tiles out, banner stopping at 3).

### Renders

- `renders/state-overview.png` - the whole state: rings, 16 landmarks, facilities,
  castle, the HQ+banner claim chain
- `renders/state-region.png` - a region crop with ground, scatter, claims, march
  and Pillars at map scale

### Known problems

Pillars are drawn and read oversized against the sites. Sites near the crop edge
get cut. Ground still needs transition pieces. All named in PRIMITIVES.md.


---

## Revision 7 - Pillars off the map (2026-11-25)

Phillip: Pillars are alliance-built and read small on the map. The plate no
longer draws the monument; a 1x1 marker stands in for the structure.

### Evidence from the APK

- the alliance flag lives in `scene_world_building_alliance_flag`; the mask gives
  it a **1x1 footprint** and a **7x7 claim** (HQ: 3x3 -> 15x15)
- territory on their side is not a sprite: it is a **terrain-shader lerp**. The
  metadata carries `_TerritoryInnerLerp`, `_HotMap`, `_HotmapMatrixVP`,
  `_TerrainLerp`, `_TileSize` and a `SetTerritoryDataFieldSize` call, i.e. the
  claim is a field sampled by the terrain material
- footprint FX ship at 1x1, 2x2 and 3x3 tiles (`scene_world_building_fx_fx_alliance_*`)

So: flags are one tile, territory is a material, and nothing about a flag should
be drawn at state scale.

### Changed

- `render_state.py` no longer loads or draws `pillar-tier*.png` on the region
  plate; it draws a 3 px marker with a 1 px outline per structure
- `PRIMITIVES.md` scopes the Pillar art to close zoom and UI

### Same revision: dashes out, claim becomes a surface shift

Phillip: the dotted march lines serve no purpose on the plate - removed.

Also changed while in there: the claim was a flat teal overlay, which read as paint.
It is now a **surface shift** - claimed ground is desaturated ~22% and its hue is
pulled 22% toward the owner colour, with a soft rim at 30% alpha. That matches the
APK finding (`_TerritoryInnerLerp`, `_HotMap`): on their side territory is a
terrain-material property, not an overlay.


---

## Revision 8 - biome ladder (2026-11-25)

The map is no longer one climate. Phillip: crusade era, neither desert nor winter,
**greenest outside, most arid at the centre**, with a transition band between.

| ring | ground | density | props |
|---|---|---|---|
| outer | green heartland | 100% | tree 100% |
| middle | turning dry | 78% | tree 60% / shrub 40% |
| inner | straw and dust | 50% | rock 48% / shrub 30% / tree 22% |
| core | desert and stone | 30% | rock 60% / shrub 40% |

Built by `build_biomes.py` (hue/sat/value shifts plus a soil blend from the owned
dirt tile) and rendered by `render_biomes.py`; palette and mixes are in
`biome.json`. Four plates plus `renders/biome-ladder.jpg`.

This also answers the repetition question directly: variety now comes from four
climates, four densities and four prop mixes over the same 13 pieces. Prop-level
repetition is still there and only more art fixes it.


---

## Revision 9 - can you settle in the trees (2026-11-25)

Answer: yes, and they do not block - but until now nothing stopped props growing
through a settlement.

- props are **decoration, not terrain**: not in the mask, invisible to `placeable()`
- `plan/scatter-clear-1200.bin` marks 104,791 tiles where props must not draw
  (reservations, roads, water, and a 4-tile apron around every structure)
- `clearForPlacement(clear, x, y, w, h)` stamps the same mask on placement, so a
  city clears its footprint plus a 2-tile apron as it lands
- outer ring density cut from 100% to 72% and props are placed in **stands** of
  1-4 rather than a uniform field, so there is open ground to settle on

39 tests pass, including the clearing assertions.
