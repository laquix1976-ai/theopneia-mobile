# Painted building depth preview

Run the existing prototype server with PROTOTYPE_PORT=4245 and open
http://127.0.0.1:4245/depth.html?painted-depth.

Use existing transparent WebP art as the color map. The initial orthographic
camera matches the projection basis. The image is sampled directly on a
subdivided shallow mesh. No new color art is needed. The mesh rides in the same
scene as the ground, with alpha-tested shadow casting. Preserve the artist's
lighting by keeping the color map unlit.

To prepare another view, choose a ground anchor, width, height, and relief
strength, then call paintedRelief with the original asset name. Test the framing
at the reference angle and at each limited turn. A single painted view provides
no hidden surfaces. The present depth is an approximation, so this is suitable
for a fixed city camera with small turns. If a building shows distortion, author
its depth per surface before increasing the turn range. Blender 4.5.17 is
available on D: and Unity 6000.6.7f1 is installed on C: for that next stage.
