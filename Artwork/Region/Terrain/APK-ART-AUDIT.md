# APK art audit — region, cities, bosses, mines

What Whiteout and the clone actually ship for the world map, what we already have,
and what to commission. Counts are bundle counts from the two APKs; names are the
bundle names with the hash stripped.

Sources:
- `Whiteout+Survival_1.13.1.apk` — 3,697 `.unity3d`
- `gof_RELEASE_1.33.1_1001_138_Release.apk` — 5,401 `.unity3d`
- our set in `harness-terrain/`: 35 asset files, 7 ground tiles, 13 scatter, 4 water,
  3 Pillar tiers, 3 territory overlays

---

## 1. The headline: their world art is tiny

| category | Whiteout | clone | what it actually is |
|---|---:|---:|---|
| city (3D city view) | 683 | 637 | city-buildings, animations, skins — **not** the world map |
| city (world map) | 11 | 40 | one city transform + burn/protect/move grids + popups |
| mine + resource | 10 | 9 | **8 sprites total**: `mine_{coal,iron,meat,wood}` and `resource_{coal,iron,meat,wood}` |
| monster | 45 | 37 | 6–8 creatures across battle and world |
| boss | 36 | 28 | 2 bosses: `boss_dire_bear`, `boss_gigantopithecus` |
| scenery | 11 | 11 | tree, water, water mesh, forest, terrain, surface |
| march soldiers | 94 | 102 | 3 classes × 2 sides × poses |
| flag / territory | 23 | 96 | flag, base, trap, territory shader, banners |
| FX | **1,083** | **1,528** | impacts, smoke, burn, rally, siege |

Two conclusions that change our plan:

1. **The world map is cheap for them.** Eight mine sprites, one city model,
   six creatures, eleven scenery pieces. Their weight is in *the city view* and
   *FX*, not the map.
2. **Mines have no level variants in the art.** One sprite per resource; the level
   is a UI badge. So our four sites are already the correct count — we need
   variants by *ownership*, not by level.

## 2. Mines and resource nodes

Their naming is explicit about the two roles:

```
scene_world_building_mine_coal / iron / meat / wood      <- alliance mines
scene_world_building_resource_coal / iron / meat / wood  <- personal gathering nodes
```

Separate art for the same resource because they mean different things: a mine is
an alliance asset that pays out hourly, a resource node is what a march collects.

**We have:** `steel-foundry`, `iron-vein`, `provision-pond`, `woodland-grove` — one
per resource, no role split.

**Commission:** a second variant of each, so the pair reads at a glance:

| | personal node | alliance mine |
|---|---|---|
| silhouette | low, temporary | tall headframe / derrick, permanent |
| surround | nothing | stone footing, cart rails, banner post |
| size at 1x | ~1.6 tiles | ~2.2 tiles |

Ours should be steel / iron / food / wood — no coal, no stone.

## 3. Cities on the map

Their whole world-city budget:

```
art_actor_build_3d_world_building_citytransform_material_depend   (the model)
scene_world_griditem_cityprotectgrid                              (shielded)
scene_world_griditem_cityburngrid  / citybigburngrid              (on fire)
scene_world_griditem_movecitygrid                                 (relocating)
ui_panel_world_popup_worldcitypopuppanel                          (tap panel)
ui_panel_worldscene_icon_worldmapcityheadicon                     (level head icon)
ui_panel_worldscene_allianceicon_worldmapselfalliancecityicon      (alliance tag)
```

So: **one city art, three state overlays, two icons.** Level and alliance are UI,
not art.

**We have:** nothing for a player city on the map. Our city art is the painted
sprite set for the city view.

**Commission:** a map-scale city — a walled cluster ~2×2 tiles with a keep
silhouette that reads at 40 px, plus three overlays: protected (dome/shield),
burning (fire + smoke), relocating (dashed footprint). Tier can change the
silhouette later (tents → palisade → stone wall) but start with one.

## 4. Bosses and world monsters

Named creatures across both builds: `mammoth`, `megaloceros`, `north_wolf`,
`snow_leopard`, `whitebear`, `crocuta_spelaea`, `gigantopithecus`, `dire_bear`.

Bosses are a separate, tiny set (`boss_dire_bear_1`, `boss_gigantopithecus`) and
are **battle** actors — the world map uses smaller 2D versions.

**We have:** nothing. Our Lahmi and Nephilim exist as event art in the city
product, not as region creatures.

**Commission (per creature):** idle loop, walk, attack, hit, death — 5 clips. For
the map at ~1.5–2 tiles, the silhouette matters more than the detail: horns,
hump, or mane reads before any texture does.

## 5. Scenery

Their whole list: `scenery_tree`, `scenery_water`, `scenery_water_mesh`,
`scenery_forest`, `world_terrain`, `scenery_surface` (clone only).

**We have:** more than they do here — 7 ground tiles including four biome grounds,
13 scatter pieces, 4 water pieces, horizon context tiles.

**Improvement over them:** we already do four climates where they do one snow
palette plus one terrain texture. Our gap is *transition* pieces, not variety.

## 6. Where their art budget actually goes

FX is **1,083 → 1,528 bundles**, roughly a third of each APK. Burn, impact,
smoke, rally markers, siege, healing, level-up. That is where a live game looks
alive, and where we have nothing at all.

If we want the map to feel like theirs, the order of spend is:

1. **city + states** (3 pieces + 3 overlays)
2. **mine role variants** (4 extra sprites)
3. **one boss + one world monster** with 5 clips each
4. **10–15 FX**: rally marker, march dust, hit spark, burn, shield, level-up,
   resource pop
5. **transition tiles** (grass→dirt, grass→sand) to replace the soft blends

## 7. What we should not copy

- **No per-level mine art.** Their badge approach is better: one sprite, level in UI.
- **No per-level city art either.** Their city on the map is one model; tier is UI.
- **No 3D city-building pipeline.** Their 683 city bundles are the city *view*;
  our painted city already exists and is cheaper.

## 8. Ranked commission list

| # | piece | why | size |
|---|---|---|---|
| 1 | map city + protect/burn/move overlays | you cannot see a settlement without it | 2×2 tiles, 3 overlays |
| 2 | 4 alliance-mine variants | role clarity at a glance | ~2.2 tiles each |
| 3 | 1 boss (Lahmi) + 1 monster (Nephilim) | the map has nothing to fight | 2–3 tiles, 5 clips |
| 4 | 12–15 FX | the difference between a map and a diagram | small, additive |
| 5 | 2 transition tiles | kills the soft blend seam | 512 |
| 6 | city tier silhouettes | long-term progression read | 3 tiers |

Total to close the gap with them on the world map: **about 30 pieces.** Not the
thousand their APK suggests — most of that is the city view and FX, and FX is
item 4 on this list.
