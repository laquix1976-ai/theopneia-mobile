# Theopneia: Realm of Living Waters

Run `node server.mjs` in this folder and open http://127.0.0.1:4240/. The server binds to localhost. This prototype uses the original Theopneia city artwork and a local Pixi build. Drag the map to pan. Scroll or pinch to zoom. Select a building label or open plot to view its construction options.

The city save is `city-save.json`. To replay the first build, stop the server, rename that file to preserve the old save, and start the server again. The browser and command line share the same city save.

The first slice has a timed Sawmill build and upgrade, one construction slot, supply costs, storage and protection displays, and server-side construction progress. Building descriptions include planned behaviors. Resource production, booster effects, actual resource protection during combat, player accounts and multiplayer still need implementation.

## Grab3D art variant

Open http://127.0.0.1:4240/?grab3d for the alternate Sawmill yard. The first tier uses the Sawmill Station render and the second tier uses the Watermill render. The stone wall and timber bundle are additional scenic props. The variant uses the same city save and construction rules as the standard view. Add `&art` to hide plot labels for comparison.

Grab3D lists the source models as CC0. This experiment uses cropped and color-adjusted still renders, so the wheel is static.

- https://grab3d.com/models/tools/sawmill-station/
- https://grab3d.com/models/buildings/watermill/
- https://grab3d.com/models/props/stone-wall/
- https://grab3d.com/models/props/wood-log-bundle/

The default Grab3D watermill sprite now uses a slate roof, warmer stone, and darkened timber. Add `&stock` to compare the earlier pink-roof render. The color edit was applied to the sprite locally. It is separate from the source GLB and the original Theopneia city art.

The Grab3D variant also uses a mirrored, color-adjusted Humpback Stone Bridge render and projects the Dry Stone Wall texture onto the terrace faces. The standard city remains available at the root URL.

- https://grab3d.com/models/buildings/stone-bridge/

## Region fixed-site record

`region-sites.mjs` is the single source of truth for a Region site's identity,
type, footprint and coordinates. The painted view (`region.js`) and the planning
grid (`region-grid.js`) both read it, so the two cannot disagree about where a
site is or how big it is. Footprints are defined once, in `siteTypes`; nothing
else is allowed to carry a local copy.

Rivergate is the western stronghold at **(385, 600)** with an **8 × 8**
footprint, and its sprite is registered to that footprint. A `status` of
`planned` means no artwork exists yet: the painted view draws a restrained
survey mark (a pale ground plate with survey pegs that resolve into a pip as you
zoom out) instead of borrowing another site's sprite. Tapping a planned site
selects it and shows exactly one label; the reading line at the bottom left
names whichever site is under the map centre, in both views, at every zoom.

The painted view keeps tile lines hidden by default; `?tile-grid` turns them on.

### Region acceptance checks

Start the server, then:

```
node tools/acceptance.mjs
```

This drives the real page over the Chrome DevTools Protocol — URL parameters,
buttons and real mouse input — and writes screenshots to `review-shots/`. It
needs Chrome at the default Windows install path and two servers running:
the patched build on port 4250 and a `main` baseline on 4251 (see
`tools/diff-grid.mjs` for why the baseline is compared).

`tools/diff-grid.mjs` dumps the generated state grid from both builds and diffs
the site list, which is how "no approved footprint moved" is proven.

