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
