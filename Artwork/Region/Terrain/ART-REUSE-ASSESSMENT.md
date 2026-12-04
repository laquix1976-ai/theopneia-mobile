# Can we reuse our current art for the region view?

Short answer: **yes, most of it — and you may not need to model it to 3D at all if
the camera is fixed.**

The assumption that everything must be modelled is worth testing, because our art
is already in the exact format a fixed-camera region view wants: painted
orthographic 3/4 sprites with animation sheets.

## What we already own

| set | count | what it gives a region view |
|---|---:|---|
| `painted-v1` + `painted-v2` | 48 | every city building, resource building, fort, harbour |
| `painted-v1/node-*` | 4 | wood, stone, iron, food resource sites |
| `action-cycles-v2` | 10 | Lahmi walk/attack L+R, Nephilim attack L+R, dragon, alaunt |
| `action-cycles-v1` | 1 | attackers sheet |
| `movement-cycles-v2` | 3 | cart, infantry, ship marches |
| `movements-painted` | 4 | march dust, attack impact, ship wake, movement atlas |
| `encounters-painted` | 2 | bosses atlas, hollows atlas |
| `hollows-grounded-v2` | 1 | hollows creature |
| `sanctuaries-painted` | 3 | tabernacle, pillar, great dragon |
| `environment-v2` | 3 | watchtower, limestone, siege expedition |
| `region-painted` | 6 | terrain atlases v1/v2, meadow, water, quiet/variants |

That is a complete 2.5D vocabulary: buildings, resources, creatures **with
animation**, marches, FX, landmarks, terrain.

## What that means for the 3D question

Three ways to build the region view, in increasing cost:

### A. Fixed camera, billboards, sprite-sheet animation

Camera never rotates. Every asset is a quad that faces the camera; animation comes
from the existing sheets; shadows are baked or drawn.

- reuse: **~95 % of the art, zero modelling**
- cost: renderer work only; we already have most of it in `region-core` + the
  compositor
- cost of animation: **free** — the Lahmi/Nephilim/alaunt/cart sheets already exist
- risk: no rotation. If a player expects to spin the map, this fails.
- who does this: classic RTS and colony sims; Don't Starve, RimWorld, Travian

### B. Fixed camera, 8-direction baked sprites

Model each asset once, rig what needs it, render 8 directions, ship the sheets.

- reuse: the art as *reference*; every asset must be modelled
- cost: 48 buildings + 4 nodes + ~8 creatures to model, 8 directions each
- gains: rotation within 45°, consistent light, real ground contact
- risk: the biggest single cost in the project, for a view most players look at
  from one angle 90 % of the time

### C. Full 3D with a free camera

- reuse: reference only
- cost: B, plus terrain mesh, LOD, culling, lighting, and a real art team
- gains: free rotation, zoom, cinematic
- risk: this is a 12-month art programme, not a pass

## The recommendation

**Hybrid, and mostly A.**

1. **Billboards for everything on the map** — buildings, nodes, landmarks,
   creatures, marches. Our art is already painted for a fixed 35° view; a fixed
   camera is the honest use of it.
2. **Model exactly two things**: the player's own city (the object they stare at,
   and the one that must show tier) and one boss. Those two carry the 3D
   credibility; the rest does not need it.
3. **Reuse the animation sheets as-is.** We already have Lahmi and Nephilim walk
   and attack, dragon, cart, infantry, ship. That is the "actions and animations"
   requirement already satisfied for the creatures we own.

What the camera buys us: if we lock the pitch to the art's baked ~35°, the art
never looks wrong. The moment the camera can rotate, every sprite's perspective
is a lie you can see.

## What is genuinely missing (not a 3D problem)

- map-scale player city + protect/burn/move overlays
- alliance-mine variants (4)
- one or two more creature types for variety
- transition tiles between biomes
- FX: rally marker, hit spark, burn, shield, level-up

None of those require a 3D pipeline. They require art in the same 2.5D language we
already have.

## Cost sketch

| path | what to model | art reuse | time to first playable region |
|---|---|---:|---|
| A | nothing | ~95 % | days (renderer work) |
| B | ~60 assets × 8 dirs | art as reference | months |
| C | everything + terrain + lighting | reference only | a year |

If the camera is fixed, A gets you a shipped region view this quarter. B and C are
worth it only if rotation is a design requirement, and nothing in the region spec
we decoded says it is — Whiteout's own world map is a fixed-angle view with
billboards for world actors.
