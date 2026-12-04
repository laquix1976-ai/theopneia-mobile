# HARNESS REVIEW — Realm of Living Waters city buildings

Reviewed 2026-11-24 by the harness agent. Read-only against the prototype, the
production tree and Al's batch; the only file written is this one.

Inputs read:

- `D:\Theopneia\Mobile Game\Research\CITY-PLOT-REFERENCE.md` (29 reserved plots)
- `outputs\theopneia-city-preview\src\data.js` — authoritative building catalogue (`TYPES`)
- `outputs\theopneia-city-preview\src\art.js` — how each id resolves to a sprite
- `outputs\theopneia-city-preview\src\fortifications.js` — perimeter defences
- `outputs\theopneia-city-preview\assets\` — every painted / environment / sanctuary file
- `outputs\city-building-blender-batch\{source,png,sprites}` + `render-sprites.py`
- `docs-2026-11-12\workspace\assets\gfx-region\README.md` (Pillar of Mysteries vs Divine Pillar)

## 1. Source of truth: three resolvers, not one

The city does not have a single art table. A building id can resolve through any
of three places, in this order of precedence:

| resolver | file | rule |
|---|---|---|
| special-case | `art.js:6-7` | `guardhall` → `alaunt/kennels.webp`; `tabernacle` → `sanctuaries-painted/tabernacle.png` |
| painted-v2 | `art.js:8` | `stable, mystic, sanctity, hammerhall, hideaway, castle, manse, exchange, college` → `painted-v2/<id>.png` |
| painted-v1 | `art.js:9` | `core, wood, stone, iron, food, house, vault, saw, mason, mill, smelter, guardhall, arms, arena, harbor, shipyard` → `painted-v1/<id>.png`, or `painted-v1/node-<id>.png` on the region map |
| forts | `fortifications.js:59` | `wall` → `painted-v1/fort-wall.png`; `sentinel` → `environment-v2/watchtower.png`; every other fort → `painted-v1/fort-<type>.png` |

Consequence: **`painted-v1/guardhall.png` is dead art.** `art.js` overrides
`guardhall` with the kennels illustration, so that 1254² guard hall with weapon
racks is never drawn. Al's batch rendered it as the Kennels (see §4).

The 26 building types in `data.js` all resolve to a file. Nothing in the shipped
city is art-less.

## 2. Audit of the 29 reserved plots

Verdicts: **DEDICATED** = a purpose-made Theopneia sprite exists and is what the
city already draws for that building. **INSTANCE** = same building, second plot,
no new art needed. **GAP** = no sprite exists; needs original art.

| # | Reserved plot (reference) | Verdict | Asset | Fit note |
|---|---|---|---|---|
| 1 | Quarry of Resolve | DEDICATED | `painted-v1/stone.png` | catalogue id `stone` |
| 2 | Crucible Vein | DEDICATED | `painted-v1/iron.png` | id `iron` |
| 3 | Harvest Grove | DEDICATED | `painted-v1/food.png` | id `food` |
| 4 | House of Bread | DEDICATED | `painted-v1/mill.png` | id `mill` (name live in `data.js:21`) |
| 5 | Hearthstead | DEDICATED | `painted-v1/house.png` | id `house` |
| 6 | Hearthstead II | INSTANCE | `painted-v1/house.png` | Whiteout has two shelter slots; Theopneia has one type. Reuse the sprite on a second plot — do **not** commission new art |
| 7 | House of Mercy | **GAP** | — | no clinic/hospital asset anywhere |
| 8 | Mercy Ward | **GAP** | — | same; no military-hospital asset |
| 9 | Judicator Hall | **GAP** | — | Judicators train at `arena`; there is no hall type or art |
| 10 | Pathkeeper Hall | **GAP** | — | same |
| 11 | Thornsentinel Hall | **GAP** | — | same |
| 12 | Citadel of the Covenant | DEDICATED | `painted-v2/castle.png` | id `castle`, unique |
| 13 | Alliance Hall of Communion | **GAP** | — | `tabernacle` is the alliance *sanctuary*, a different building; do not substitute |
| 14 | War College | DEDICATED | `painted-v2/college.png` | id `college` |
| 15 | Hall of the Faithful | **GAP** | — | no hero-hall type or art |
| 16 | Arena of Valor | DEDICATED | `painted-v1/arena.png` | id `arena` |
| 17 | Watchtower of Vigil | DEDICATED | `environment-v2/watchtower.png` | `FORTS.sentinel`; already wired |
| 18 | Bulwark of Light | DEDICATED | `painted-v1/fort-wall.png` | `FORTS.wall`; already wired |
| 19 | Windwatcher Lodge | **GAP** | — | Windwatchers are cavalry trained at `stable`; no lodge art |
| 20 | Steward's Manse | DEDICATED | `painted-v2/manse.png` | id `manse` |
| 21 | Chamber of Arms | DEDICATED | `painted-v1/arms.png` | id `arms` |
| 22 | Kennels of the Good Shepherd | DEDICATED | `alaunt/kennels.webp` | 320² only — see §5 |
| 23 | Memorial of the Faithful | **GAP** | — | no monument art |
| 24 | Pilgrim's Rest | **GAP** | — | `painted-v2/pilgrim.png` is the **Pilgrim Vessel ship** (`data.js:53`), not a pub |
| 25 | Fisher's Landing | **GAP** | — | no fishing-hut art; `harbor.png`/`shipyard.png` are the two waterfront trade buildings |
| 26 | Hall of Exchange | DEDICATED | `painted-v2/exchange.png` | id `exchange` |
| 27 | Spring of Provision | **GAP** | — | `region-painted/terrain-atlas.png` spring is a 2×2 terrain quadrant, not a sprite |
| 28 | Refiner's Kiln | DEDICATED | `painted-v1/smelter.png` | id `smelter` (name live in `data.js:21`) |
| 29 | Pillar of Mysteries | DEDICATED | `painted-v2/mystic.png` | confirmed by `gfx-region/README.md`; `sanctuaries-painted/pillar.png` is the **Divine Pillar landmark**, not this |

**16 dedicated · 1 instance · 12 gaps.**

### Naming drift to settle before briefing art

The reference document and the live catalogue disagree on two names. Art must
follow the catalogue, or the two will diverge:

| reference | live `data.js` | art |
|---|---|---|
| Treasury of Refuge (not in this table, but in the earlier batched set) | `hideaway` = **Chamber of Secrets** | `painted-v2/hideaway.png` |
| Vault of Provisions | `vault` = **Vault of Provision** | `painted-v1/vault.png` |
| Woodwarden's Lodge | `wood` = Woodwarden's Lodge ✓ | `painted-v1/wood.png` |

## 3. What Al's batch actually covers

24 sources → 24 PNG (720²) → 24 webp, via `render-sprites.py`: each source is
loaded as a card, camera orthographic at 28°, transparent film, `Standard` view
transform, 12 samples, no denoise.

Coverage against the 26 catalogue types:

- **In the batch (22 of 26):** arena, arms, castle, college, exchange, food,
  hammerhall, harbor, house, iron, manse, mason, mill, mystic, sanctity,
  shipyard, smelter, stable, stone, tabernacle, wood, guardhall
- **Missing (4):** `core` Sanctum Core, `vault` Vault of Provision, `saw` Saw of
  Provision, `hideaway` Chamber of Secrets. Those four already exist as renders
  in `D:\Theopneia\outputs\renders-20261124`, so combined coverage is complete —
  but the batch itself is not a full set.
- **Extra, not in the catalogue (2):** `gate.png` (922×963) and `sentinel.png`
  (478×963). Neither is a copy of an existing file in the project (`sha1`
  differs from `fort-wall.png`, `fort-sentinel.png`, `watchtower.png`, and no
  other copy exists anywhere under `D:\Theopneia`). They were added to `source/`
  in the same minute as the rest, so their provenance is outside the repo.
  The two reserved plots they appear to target **already have art**
  (`fort-wall.png`, `watchtower.png`), so these two are duplicates at best and a
  second art direction at worst — see §5.

Also worth knowing: `guardhall.png` in the batch is the **unused** guard-hall
sprite, not the kennels the city draws, so the batch's "guardhall" does not
match the live Kennels of the Good Shepherd.

## 4. Fit for the current painted city

Three art families are in play, and they do not match each other:

| family | files | look |
|---|---|---|
| **A — painted city** | `painted-v1/*`, `painted-v2/*` | warm ivory limestone, **muted teal** roofs, gold **star** pennants, soft painterly edges, ~35° iso, contact shadow baked in |
| **B — environment** | `environment-v2/watchtower.png` (+ `limestone`, `siege-expedition`) | brighter, harder, more photographic, archers and flags, no painted-city palette |
| **C — batch extras** | `source/gate.png`, `source/sentinel.png` | cool **blue-slate** roofs, **blue** banners with gold **cross**, crisp 3D-render look, different camera |

Findings:

1. **A is the target look.** Everything in `painted-v1`/`painted-v2` plus the
   kennels illustration sits in it.
2. **B is already an outlier in production.** `environment-v2/watchtower.png`
   is the Watchtower of Vigil, wired at `fortifications.js:59`. It is the same
   building slot as the painted walls around it and reads brighter/bluer. Worth
   flagging as a pre-existing inconsistency, not something this batch created.
3. **C does not belong to A.** `gate.png` and `sentinel.png` change the roof
   material (teal → blue-slate), the iconography (star → cross) and the camera.
   Dropped into the city next to `fort-wall.png` they will read as a different
   game. Recommendation: do not ship them without a decision from Phillip, and
   if a new gate/tower direction is wanted, restyle `fort-wall.png` and
   `watchtower.png` rather than adding a third language.
4. **Resolution.** Everything painted is 1254²+; `kennels.webp` is 320² and the
   batch's re-renders are 720². The kennels will look soft at city zoom. A
   higher-res kennels is a better spend than any new sprite in this list.
5. **What the batch render does and does not buy.** It is an orthographic
   re-photograph of the flat sprite at a 28° tilt, so it adds a perspective
   nudge but no new information — the back and sides still do not exist. Because
   the sources are painted at ~35°, the 28° re-render also slightly changes the
   apparent angle relative to the sprites that stay 2D. Two settings matter if
   the batch is meant to match the city: `Standard` view transform vs the AgX
   used elsewhere, and 12 samples with denoising off (visible noise at 720²).

## 5. Do-not-repurpose list

These are the substitutions that look plausible and are wrong:

- `painted-v2/pilgrim.png` → **Pilgrim Vessel** (a ship). Not Pilgrim's Rest.
- `sanctuaries-painted/pillar.png` → **Divine Pillar region landmark**. Not
  Pillar of Mysteries (`mystic.png`), not Memorial of the Faithful.
- `sanctuaries-painted/tabernacle.png` → **Tabernacle of the Covenant**. Not
  Alliance Hall of Communion.
- `painted-v1/node-stone.png` / `node-iron.png` → **resource nodes on the map**,
  not the Quarry of Resolve / Crucible Vein buildings (`stone.png` / `iron.png`).
- `painted-v1/harbor.png` / `shipyard.png` → **Harbor of Communion / Haven of
  Keels**. Not Fisher's Landing.
- `painted-v2/sanctity.png` → **School of Sanctity** (sacred troop training).
  Not House of Mercy, not Mercy Ward.
- `painted-v1/fort-*.png` → perimeter defence segments. Not the troop halls.
- `painted-v1/guardhall.png` → unused guard-hall art. It is in family A and is
  the closest thing to a Judicator/Pathkeeper/Thornsentinel hall, but it is one
  building for three named halls — needs a decision, not a silent reuse.

## 6. Recommended next steps

1. **Ship nothing new for the 16 dedicated plots.** They already have art; the
   work is wiring, not painting.
2. **Hearthstead II**: reuse `house.png` on a second plot. No art budget.
3. **Commission the 12 gaps** in this order of gameplay value:
   1. House of Mercy (healing — referenced in the reference doc as a site)
   2. Judicator / Pathkeeper / Thornsentinel halls (three pieces, or one
      shared hall and two variants — decide before briefing)
   3. Fisher's Landing, Spring of Provision (economy sites)
   4. Alliance Hall of Communion, Hall of the Faithful
   5. Windwatcher Lodge, Memorial of the Faithful, Mercy Ward, Pilgrim's Rest
4. **Art brief for new pieces** must lock: family A palette (ivory limestone,
   muted teal, brass, gold star), ~35° iso, transparent background, ≥1254²,
   contact shadow only under the footprint, no text, no characters.
5. **Fix `kennels.webp`** to ≥1024² rather than adding any new sprite.
6. **Decide `gate.png` / `sentinel.png`**: either accept a new direction (then
   restyle the existing wall and watchtower to match) or drop them from the
   batch. They cannot sit beside `fort-wall.png` as-is.
7. **Decide `hideaway` naming** (Chamber of Secrets vs Treasury of Refuge) so
   UI copy and art filenames stop drifting.

## 7. Method and limits

- Counts come from `data.js` `TYPES` (26 entries) and `art.js` resolution rules,
  cross-checked against the files on disk; every claimed asset was opened or
  hashed.
- "Dedicated" means the file the city already draws for that id — not that the
  art was commissioned for the reserved plot name.
- I did not evaluate gameplay, unlock rules or placement; the reference document
  itself flags that APK names do not establish unlock rules.
- No prototype, production or batch render file was modified. `HARNESS-REVIEW.md`
  is the only write.
