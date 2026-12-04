# Region terrain and camera pilot

Open renders/region-terrain-pilot.blend to inspect the terrain and Rivergate with the shared camera. The JSON configuration sets the Blender version, orthographic angles, sun and terrain colors. Tile (x, y) maps to Blender (x, -y). The projected one-tile vectors are written to renders/tile-projection.json.

Rebuild from this directory with Blender 4.5.17.

```powershell
& 'D:/Tools/blender-4.5.17/blender-4.5.17-windows-x64/blender.exe' -b -t 6 --python-exit-code 1 --python build-region-terrain.py
```

The script reads the river centerlines and terrain reservations from the sibling Prototype and loads the existing Rivergate Blender scene from the Theopneia outputs folder. It makes a four-tiles-per-sample state heightfield and a one-tile-per-sample local Rivergate patch, with a procedural fine surface texture. Rivers and lakes have separate water meshes. The Rivergate review renders the stronghold on the terrain using the same sun and projection as the state render. Existing browser assets are untouched.

The pilot keeps the battle-scar layout from the planning map. Road geometry, woodland instancing, chunk streaming and individually baked lighting passes are still separate work. The projected coordinates let that work share one camera with future asset re-renders.

The second terrain pass adds domain-warped elevation, a deeper river corridor, variable channel widths, shallows, soft pad grading and a local Rivergate approach. Use a separate output folder after Blender's -- separator to keep previous bake reviews. Run node check-projection.mjs against terrain-v2/tile-projection.json to compare the exported Blender basis and check forward/inverse map coordinates. This numerical check does not exercise the browser renderer. The browser still uses the existing top-down map.
