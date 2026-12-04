// One fixed-site record for the whole Region.
//
// Before this module the painted view and the planning grid each carried their
// own copy of the stronghold coordinates, footprints and labels. They drifted:
// Rivergate was at (353, 485) in the painted view and (385, 600) in the grid,
// and the "Rivergate" button jumped to a bridge midpoint in one mode and the
// grid site in the other. Both modes now read this file.
//
// Coordinates are site CENTRES in Region tiles. A site occupies the square
// [x - footprint/2, x + footprint/2) in both axes.
//
// `status` describes what the PAINTED view can draw:
//   'artwork' -> a registered sprite exists and is drawn at local zoom
//   'planned' -> no artwork yet; the painted view draws a tactical symbol so
//                the site stays discoverable at every zoom

export const regionSize = 1200;

// The only place a footprint is defined. `region-grid.js` sizes placement from
// this table and the painted view registers sprites against it, so a change
// here cannot desynchronise the two views.
export const siteTypes = Object.freeze({
 castle: { footprint: 12 },
 stronghold: { footprint: 8 },
 fortress: { footprint: 6 },
 facility: { footprint: 3 },
 city: { footprint: 2 },
 hq: { footprint: 3 },
 pillar: { footprint: 1 },
 rally: { footprint: 3 },
 stone: { footprint: 2 },
 iron: { footprint: 2 },
 timber: { footprint: 2 },
 food: { footprint: 2 },
});

export function footprintOf(kind) {
 return siteTypes[kind]?.footprint ?? 1;
}

// Fixed landmarks. Order is the placement order used by the grid builder and
// therefore part of the approved layout: do not reorder without re-approving.
export const fixedSites = Object.freeze([
 { id: 'castle', kind: 'castle', x: 600, y: 600, name: 'Central Castle Site', status: 'planned' },

 // The four strongholds. Rivergate is the western one.
 { id: 'rivergate', kind: 'stronghold', x: 385, y: 600, name: 'Rivergate Stronghold', status: 'artwork', art: 'rivergate' },
 { id: 'northwatch', kind: 'stronghold', x: 600, y: 385, name: 'Northwatch Stronghold', status: 'planned' },
 { id: 'eastbank', kind: 'stronghold', x: 815, y: 600, name: 'Eastbank Stronghold', status: 'planned' },
 { id: 'southwatch', kind: 'stronghold', x: 600, y: 815, name: 'Southwatch Stronghold', status: 'planned' },

 // Twelve fortresses on the four axes.
 { id: 'fortress-north-1', kind: 'fortress', x: 390, y: 145, name: 'North Fortress 1', status: 'planned' },
 { id: 'fortress-north-2', kind: 'fortress', x: 600, y: 145, name: 'North Fortress 2', status: 'planned' },
 { id: 'fortress-north-3', kind: 'fortress', x: 810, y: 145, name: 'North Fortress 3', status: 'planned' },
 { id: 'fortress-east-1', kind: 'fortress', x: 1055, y: 390, name: 'East Fortress 1', status: 'planned' },
 { id: 'fortress-east-2', kind: 'fortress', x: 1055, y: 600, name: 'East Fortress 2', status: 'planned' },
 { id: 'fortress-east-3', kind: 'fortress', x: 1055, y: 810, name: 'East Fortress 3', status: 'planned' },
 { id: 'fortress-south-1', kind: 'fortress', x: 390, y: 1055, name: 'South Fortress 1', status: 'planned' },
 { id: 'fortress-south-2', kind: 'fortress', x: 600, y: 1055, name: 'South Fortress 2', status: 'planned' },
 { id: 'fortress-south-3', kind: 'fortress', x: 810, y: 1055, name: 'South Fortress 3', status: 'planned' },
 { id: 'fortress-west-1', kind: 'fortress', x: 145, y: 390, name: 'West Fortress 1', status: 'planned' },
 { id: 'fortress-west-2', kind: 'fortress', x: 145, y: 600, name: 'West Fortress 2', status: 'planned' },
 { id: 'fortress-west-3', kind: 'fortress', x: 145, y: 810, name: 'West Fortress 3', status: 'planned' },

 { id: 'rally', kind: 'rally', x: 482.5, y: 374.5, name: 'Lahmi Rally Site', status: 'planned' },
]);

// Sites that already had hardcoded coordinates in the painted view and are
// placed near the same point by the grid. Kept here so the two cannot drift.
// ORDER IS LOAD-BEARING: the grid places the resource kinds in this array's
// order, so reordering it re-lays-out the whole map.
export const anchoredSites = Object.freeze([
 { id: 'city', kind: 'city', x: 262, y: 416, name: 'My City', status: 'artwork', art: 'town' },
 { id: 'hq-middle', kind: 'hq', x: 473.5, y: 364.5, name: 'Alliance Hall of Communion', status: 'artwork', art: 'hall' },
 { id: 'quarry', kind: 'stone', x: 303, y: 449, name: 'Quarry of Resolve', status: 'artwork', art: 'quarry' },
 { id: 'crucible', kind: 'iron', x: 435, y: 421, name: 'Crucible Vein', status: 'artwork', art: 'iron' },
 { id: 'mill', kind: 'timber', x: 165, y: 440, name: 'Woodwarden’s Mill', status: 'artwork', art: 'wood' },
 { id: 'grove', kind: 'food', x: 465, y: 471, name: 'Harvest Grove', status: 'artwork', art: 'food' },
]);

const allSites = Object.freeze([...fixedSites, ...anchoredSites]);
const byId = new Map(allSites.map(site => [site.id, site]));

export { allSites };

export function siteById(id) {
 return byId.get(id) ?? null;
}

export function sitesOfKind(kind) {
 return allSites.filter(site => site.kind === kind);
}

// Sites whose painted artwork does not exist yet.
export const plannedSites = Object.freeze(allSites.filter(site => site.status === 'planned'));

export function siteCenter(site) {
 return { x: site.x, y: site.y };
}

// Square occupancy test, shared by both views.
export function siteBounds(site) {
 const footprint = footprintOf(site.kind);
 const half = footprint / 2;
 return { kind: site.kind, x: site.x - half, y: site.y - half, size: footprint };
}

// The fixed or anchored site occupying a tile, if any. Used for selection and
// for resolving the inspection reading, so a tap means the same thing in both
// views.
export function siteAt(x, y) {
 for (const site of allSites) {
  const bounds = siteBounds(site);
  if (x >= bounds.x && x < bounds.x + bounds.size &&
      y >= bounds.y && y < bounds.y + bounds.size) return site;
 }
 return null;
}

// "Rivergate Stronghold · 8 × 8"
export function siteLabel(site) {
 if (!site) return '';
 const footprint = footprintOf(site.kind);
 return site.name + ' · ' + footprint + ' × ' + footprint;
}

// The western stronghold, named once so the button, the painted view and the
// grid cannot disagree about which site "Rivergate" means.
export const primaryStronghold = siteById('rivergate');
