import fs from 'fs';
const names = ['file-text','scale','award','landmark','presentation','graduation-cap','calendar-range','map-pin','book-open','users','mic','library','search','message-square-quote','pen-line','plane','globe','badge-check','brain','gavel','flask-conical','shield-check','arrow-left-right','repeat','sparkles','check','arrow-right','school','building-2','book-marked','receipt','wallet','circle-dollar-sign','hand-coins','handshake','route','flag','trophy','medal','library-big','notebook-pen','microscope','lightbulb','stamp','mail-check','plane-takeoff','compass','layers','send','quote','circle-check','user-round','link','hourglass','map','footprints','star'];
const out = {};
for (const n of names) {
  const p = `node_modules/lucide-static/icons/${n}.svg`;
  if (!fs.existsSync(p)) { console.log('missing', n); continue; }
  const s = fs.readFileSync(p, 'utf8');
  out[n] = s.replace(/<!--[\s\S]*?-->/g, '').replace(/^[\s\S]*?<svg[^>]*>/, '').replace(/<\/svg>\s*$/, '').trim();
}
fs.writeFileSync('icons.js', 'window.ICONS = ' + JSON.stringify(out) + ';');
console.log(Object.keys(out).length, 'icons');
