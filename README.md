# Theopneia Mobile

Realm of Living Waters is the playable mobile browser prototype. Use Node.js 24 and Git LFS. After cloning, run `git lfs pull` to fetch the Blender scenes and large art files.

## Run the game

From the repository root, run `node Prototype/server.mjs`. This local server serves the client on port 4240 and creates a local save when gameplay changes.

- [City](http://127.0.0.1:4240/?painted&region-art=next)
- [Region](http://127.0.0.1:4240/?painted&region=grid&art)

## Folders

- `Prototype/` contains the client, local server and game-ready assets.
- `Artwork/` contains editable Blender sources, art build scripts and review exports.
- `Region Art Pipeline/` contains the terrain build, projection checks and reference renders.
- `Review Prototype/` contains the separate experimental review build.

## Rebuild the art

Install Blender 4.5.17 and put its executable on your PATH. Run the following from the repository root.

```powershell
blender --background --python-exit-code 1 --python "Region Art Pipeline/build-region-terrain.py"
node "Region Art Pipeline/check-projection.mjs" "Region Art Pipeline/terrain-v2/tile-projection.json"
```

The region build reads `Region Art Pipeline/region-art.json`. The city building and unit render scripts run in Blender and resolve their shared helper through `Artwork/art-build.json`. Those scripts render missing images from their batch source folders.

The production server, PayPal credentials and local saves are outside this prototype backup.
