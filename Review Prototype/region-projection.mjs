export const regionCamera = Object.freeze({ pitch:49, yaw:45 });

export function regionProjection(pitch, yaw, pixelsPerWorldUnit) {
 const radians = Math.PI / 180;
 const azimuth = yaw * radians;
 const elevation = pitch * radians;
 const xAxis = [Math.cos(azimuth), Math.sin(azimuth) * Math.sin(elevation)];
 const yAxis = [-Math.sin(azimuth), Math.cos(azimuth) * Math.sin(elevation)];
 const determinant = xAxis[0] * yAxis[1] - yAxis[0] * xAxis[1];
 return {
  xAxis, yAxis,
  project(x, y) {
   return [(x*xAxis[0]+y*yAxis[0])*pixelsPerWorldUnit,
    (x*xAxis[1]+y*yAxis[1])*pixelsPerWorldUnit];
  },
  unproject(screenX, screenY) {
   const factor = determinant * pixelsPerWorldUnit;
   return [(screenX*yAxis[1]-screenY*yAxis[0])/factor,
    (screenY*xAxis[0]-screenX*xAxis[1])/factor];
  },
 };
}
