import fs from 'fs';
import * as topojson from 'topojson-client';
import { geoAlbersUsa, geoPath, geoIdentity } from 'd3-geo';
const nation = JSON.parse(fs.readFileSync('node_modules/us-atlas/nation-albers-10m.json'));
const states = JSON.parse(fs.readFileSync('node_modules/us-atlas/states-albers-10m.json'));
const path = geoPath(geoIdentity());            // already projected (975x610)
const nationGeo = topojson.feature(nation, nation.objects.nation);
const mesh = topojson.mesh(states, states.objects.states, (a, b) => a !== b);
const proj = geoAlbersUsa().scale(1300).translate([487.5, 305]);
const pts = { sb: proj([-119.698, 34.420]), camden: proj([-75.120, 39.926]) };
// simplify output precision
const r = s => s.replace(/(\d+\.\d{1})\d+/g, '$1');
const out = `window.MAP = ${JSON.stringify({ w: 975, h: 610, nation: r(path(nationGeo)), mesh: r(path(mesh)), pts })};`;
fs.writeFileSync('map_data.js', out);
console.log('map_data.js', out.length, 'bytes', pts);
