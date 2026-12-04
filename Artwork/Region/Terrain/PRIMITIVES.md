# Region primitives — what we were missing, now built

Derived from owned Theopneia art only. No new painting; every pixel traces back to
`outputs/theopneia-city-preview/assets` or the `maintenance-20261120` release.

## Why these exist

The first four region plates failed for one reason: the set had **no primitives**.
Everything was a rectangular painted cluster laid on a flat texture, so every
composite either exposed card edges or read flat. Whiteout's map is built from
tiles, single props, and a shared post stack — so it coheres by construction.

## Ground — `ground/`

| file | what it is | source |
|---|---|---|
| `grass-512.png` | tileable grass | `region-painted/meadow.png` |
| `rocky-512.png` | grass blended with limestone, periodic-noise mask | `environment-v2/limestone.png` |
| `dirt-512.png` | warm soil variation over grass | meadow, tinted |

All three are 512 and tile without a seam because the blend mask is periodic
(built on a torus, not a random field).

## Scatter — `scatter/` (13 pieces)

Cut from the v2 terrain atlas (`region-painted/terrain-atlas-v2.png`), which is
much denser than v1:

- `tree-00…07` — 8 clumps from the forest quadrant, 260 px, **feathered with an
  irregular radial mask** so they dissolve at the edge instead of stamping a square
- `rock-00…02` — from the rocky-hills quadrant
- `shrub-00…01` — from the spring quadrant

The feather is the important part. Without it, every clump reads as a translucent
rectangle — that was the single worst artifact in earlier plates.

## Water — `water/`

- `water-512.png` — tiled water surface from `region-painted/water.png`
- `shore-straight.png`, `shore-inner.png`, `shore-outer.png` — 512 strips with a
  wavy alpha edge so a lake can have a soft bank instead of a cut circle

## Pillars — `pillar/` (close zoom only)

`pillar-tier1/2/3.png` — three tiers, drawn: plinth, tapered shaft with a lit
face and a shadow face, capital, cyan finial, grime at the foot.

**They do not belong on the map plate.** A Pillar is an alliance structure with a
**1x1 footprint** (its claim is 7x7). At region zoom that is a few pixels, so the
plate now draws a 1x1 marker instead of the monument. The tier art is kept for
close zoom and for the UI, not for the state view.

## Cohesion recipe (from the APK)

The clone's metadata names the pipeline that makes Whiteout's map look like one
picture. We can now mirror it:

| their system | identifier in metadata | what we do |
|---|---|---|
| post stack | `FPBloom`, `FPColorGrading`, `FPTonemapping`, `FPFXAA3`, `FPDepthOfField` | `post()` in `compose_cohesive.py`: bloom on a bright pass, teal-shadow / warm-highlight grade, filmic shoulder, vignette, grain |
| global shadows | `CloudShadowManager`, `ApplyShadow`, `config_shadowconfig` | one light direction for every sprite shadow, plus two soft cloud-shadow ellipses over the whole plate |
| atlas packing | `AtlasSpritePacker`, `config_atlas_mapping` | primitives are 512/256 so they can be packed without rescaling |
| territory tint | `mat_hot_map_blue`, `mat_hot_map_darkblue`, `mat_hot_map_darkred` | claimed ground is a **material tint**, not an outline: `territory()` draws a soft rounded tint at tier alpha |

That last one is the biggest visual tell. Their territory isn't a border — it's a
flat material swap. Ours was a white ribbon for two revisions; it is now a tint.

## What is still not right

- Pillars are drawn, not painted. They read as clean stone but not as *art*.
- Scatter clumps are crops: at large sizes you can see they were cut from a
  forest, not drawn as a lone tree.
- The ground tiles are blends, so rocky and dirt patches are soft-edged rather
  than having real transitions (grass tufts, stones scattered across the seam).
- No water edge pieces are used yet in the plate; the lake is a soft ellipse.
- No crops, hedgerows, paths, fields, or settlement props.

Those are the next art commissions, in that order.
