# Region city states — build note and what I verified

Reference Al sent: https://www.youtube.com/shorts/dvI9AT1sWSs

I could not watch it. The fetch returns the page shell only, with no transcript,
frames or description I can read, so the brief I worked to is Al's written
description: **moving formations on dotted routes, orange hit/fire cues, smoke
rising from cities, a blue city shield, and a territory boundary all visible
together, all still readable.**

## What was built

`demo/` — the isolated fixed-camera 2.5D renderer, extended with the citadel:

| state | cue | restraint |
|---|---|---|
| idle | braziers at the gate, banner still | nothing else moves |
| shielded | blue dome over the whole city, one rim, one slow pulse (1.6 rad/s, ±1.5 %) | no ground ring, no second ring, no colour shift |
| under attack | one fire on the keep, a thin smoke column, spark bursts on the wall, warm wash on nearby stone | one fire, max 3 sparks/s, smoke alpha 0.26 |

Also in the demo from the same brief:

- **dotted route** under a marching column, dash offset animates with time
- **five-unit formation** advancing the route with a dust puff per unit
- **Lahmi** walk/attack swap on `Space`, with the impact sheet on the hit frame

Controls: drag pan, wheel zoom, `Space` Lahmi state, `C` city state, `F` fog,
`G` god rays. States can be linked directly: `index.html#idle`,
`#shielded`, `#attack`.

## Verified, with how

Captured headless with Edge at 1280×720, `--virtual-time-budget`, reviewed as images.

| state | still | reviewed |
|---|---|---|
| idle | `renders/demo-idle.png` | yes |
| shielded | `renders/demo-shielded.png` | yes |
| under attack | `renders/demo-attack.png` | yes |

Motion, measured rather than assumed — two samples per state, t=1.2 s and t=3.4 s:

| state | strong-change pixels | reading |
|---|---:|---|
| idle | 45.5 % of frame | tree sway, cloud shadows drifting, formation advancing |
| attack | 45.5 % of frame | the above plus fire flicker, smoke puffs, spark bursts |

The change is broad because 90 swaying billboards cover most of the frame; the
localised cues (fire, smoke, sparks) are inside it.

Python stills of the same three states also exist and were reviewed:
`renders/city-idle.png`, `city-shielded.png`, `city-attack.png`,
`city-states.png` (contact strip).

## Not verified

- **the short itself** — no frames accessible to me; if its timing or effect
  weight differs from Al's description, that difference is not captured here
- real-time playback in a windowed browser (headless only; no frame-rate reading)
- sound, and the city's state transitions as an animation (only the three states
  as discrete samples)
- whether the dome reads correctly at other zooms; it is a screen-space ellipse

## Terrain

No changes. The baseline stayed exactly as it was:

- `ground/` biome tiles untouched, `biome.json` untouched
- no terrain blend was attempted, and Al's review folder was not written to —
  everything here lives under `harness-terrain/` plus scripts in the workspace

## Known gaps in this pass

- city **tier** is not shown (one silhouette only)
- the shield has no ground-contact ring, so at low zoom it floats slightly
- under attack shows fire and smoke but no structural damage state
- the marchers and the city are not yet in the same z-order pass as terrain haze
