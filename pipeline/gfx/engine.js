/* Deterministic motion-graphics engine (revision 2). window.renderAt(t, layer) draws the state at time t (seconds).
   Layers: back (behind the speaker, world-anchored), front (shot-attached type), ui (captions + section indicator, never
   moved by transitions), slide (full-frame title / chapter / end slides that the compositor pushes in and out). */
(function () {
  const stage = document.getElementById('stage');
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const lerp = (a, b, k) => a + (b - a) * k;
  const E = {
    lin: t => t,
    outCubic: t => 1 - Math.pow(1 - t, 3),
    outQuart: t => 1 - Math.pow(1 - t, 4),
    outQuint: t => 1 - Math.pow(1 - t, 5),
    inCubic: t => t * t * t,
    inOutCubic: t => (t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2),
    inOutSine: t => -(Math.cos(Math.PI * t) - 1) / 2,
    outExpo: t => (t >= 1 ? 1 : 1 - Math.pow(2, -10 * t)),
  };
  const prog = (t, t0, d) => clamp((t - t0) / d);
  // revision 5: soft-edged left→right reveal. A hard clip edge caught mid-sweep reads like text cut off by the frame or
  // by her hair ("UDGET", "Patter"); a feathered edge reads as motion.
  function softWipe(el, p, feather = 24) {
    if (p >= .999) { el.style.webkitMaskImage = 'none'; el.style.maskImage = 'none'; return; }
    const e = p * (100 + feather) - feather;
    const g = `linear-gradient(90deg, #000 ${e.toFixed(2)}%, rgba(0,0,0,0) ${(e + feather).toFixed(2)}%)`;
    el.style.webkitMaskImage = g; el.style.maskImage = g;
  }
  const icon = (n, extra = '') => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" ${extra}>${(window.ICONS || {})[n] || ''}</svg>`;
  const U = (sec, i) => window.TL.U[sec][i];          // [t0, t1] of caption unit i in section
  const CH = (sec, i, ch, nth = 0) => {                // time of a specific character inside a caption unit
    const c = window.TL.captions.filter(x => x.sec === sec)[i];
    let n = 0;
    for (const o of c.chars) { if (o.c === ch) { if (n === nth) return o.t; n++; } }
    return c.t0;
  };
  const SH = id => window.TL.shots.find(s => s.id === id);   // shot window {t0,t1,c0,c1}: c0..c1 = no transition on screen
  const beats = [];
  function beat(o) {
    const el = document.createElement('div');
    el.className = `beat ${o.layer || 'front'} ${o.cls || ''}`;
    if (o.x != null) el.style.left = o.x + 'px';
    if (o.y != null) el.style.top = o.y + 'px';
    if (o.w != null) el.style.width = o.w + 'px';
    if (o.h != null) el.style.height = o.h + 'px';
    if (o.style) el.style.cssText += o.style;
    el.innerHTML = o.html || '';
    stage.appendChild(el);
    o.el = el; o.din = o.din ?? .62; o.dout = o.dout ?? .42; o.enter = o.enter || 'rise';
    // shot-attached graphics must be gone before a transition starts and may only appear once it has finished
    if (o.shot) { const s = SH(o.shot); o.tin = Math.max(o.tin, s.c0 + .04); o.tout = Math.min(o.tout, s.c1 - .02); }
    o.kids = [...el.querySelectorAll('[data-d],[data-at]')].filter(k => !k.hasAttribute('data-ring'));
    o.counts = [...el.querySelectorAll('[data-count]')];
    o.marks = [...el.querySelectorAll('[data-mark],[data-uline],[data-wipe]')];
    beats.push(o);
    return o;
  }
  function envelope(o, t) {
    const pin = E.outQuint(prog(t, o.tin, o.din));
    const pout = E.inCubic(prog(t, o.tout - o.dout, o.dout));
    return { pin, pout, vis: t >= o.tin && t <= o.tout };
  }
  function applyStd(o, t) {
    const { pin, pout, vis } = envelope(o, t);
    const el = o.el;
    if (!vis) { el.classList.add('hidden'); return null; }
    el.classList.remove('hidden');
    let a = pin * (1 - pout);
    let tx = 0, ty = 0, sc = 1, blur = (1 - pin) * 10 + pout * 8;
    if (o.enter === 'rise') { ty = (1 - pin) * 34 - pout * 18; sc = .975 + .025 * pin; }
    else if (o.enter === 'left') { tx = -(1 - pin) * 70 - pout * 60; blur = (1 - pin) * 6 + pout * 6; }
    else if (o.enter === 'right') { tx = (1 - pin) * 70 + pout * 60; blur = (1 - pin) * 6 + pout * 6; }
    else if (o.enter === 'scale') { sc = .9 + .1 * pin + .04 * pout; }
    else if (o.enter === 'drop') { ty = -(1 - pin) * 30 - pout * 12; }
    if (o.enter === 'wipe') {                          // soft reveal left→right; leaves with a fade and a small rise
      const wi = E.outQuart(prog(t, o.tin, o.din + .15));
      if (!o._padded) {                                // room for glow and descenders inside the mask box
        el.style.paddingTop = '30px'; el.style.paddingBottom = '30px'; el.style.paddingRight = '70px';
        el.style.top = (o.y - 30) + 'px'; el.style.width = (o.w + 70) + 'px'; o._padded = true;
      }
      softWipe(el, wi, 22);
      a = 1 - pout; blur = pout * 6; ty = -pout * 10; tx = (1 - wi) * -18;
    }
    el.style.opacity = a.toFixed(4);
    el.style.transform = `translate(${tx.toFixed(2)}px,${ty.toFixed(2)}px) scale(${sc.toFixed(4)})`;
    el.style.filter = blur > .05 ? `blur(${blur.toFixed(2)}px)` : 'none';
    for (const k of o.kids) {
      const at = k.dataset.at != null ? +k.dataset.at : o.tin + (+k.dataset.d);
      const p = E.outQuint(prog(t, at, +(k.dataset.dur || .55)));
      const mode = k.dataset.fx || (o.enter === 'left' ? 'slide' : 'rise');
      k.style.opacity = p.toFixed(4);
      if (mode === 'rise') k.style.transform = `translateY(${((1 - p) * 16).toFixed(2)}px)`;
      else if (mode === 'pop') k.style.transform = `scale(${(.86 + .14 * E.outCubic(prog(t, at, .45))).toFixed(4)})`;
      else if (mode === 'slide') k.style.transform = `translateX(${((1 - p) * -22).toFixed(2)}px)`;
      else if (mode === 'drop') k.style.transform = `translateY(${((1 - p) * -18).toFixed(2)}px)`;
      k.style.filter = p < .999 ? `blur(${((1 - p) * 6).toFixed(2)}px)` : 'none';
    }
    // highlighter sweep / underline draw / mask-wipe reveal
    for (const m of o.marks) {
      if (m.dataset.mark != null) m.style.setProperty('--mk', E.inOutCubic(prog(t, +m.dataset.mark, +(m.dataset.mdur || .5))).toFixed(4));
      if (m.dataset.uline != null) m.style.setProperty('--ul', E.inOutCubic(prog(t, +m.dataset.uline, +(m.dataset.udur || .55))).toFixed(4));
      if (m.dataset.wipe != null) {
        const p = E.outQuart(prog(t, +m.dataset.wipe, +(m.dataset.wdur || .7)));
        softWipe(m, p, 26);
        m.style.opacity = p > 0 ? 1 : 0;
      }
    }
    for (const d of o.draws || (o.draws = [...o.el.querySelectorAll('[data-draw]')])) {
      if (d._len == null) { d._len = d.getTotalLength ? d.getTotalLength() : 100; d.style.strokeDasharray = `${d._len} ${d._len}`; }
      const at = d.dataset.at != null ? +d.dataset.at : o.tin + (+d.dataset.d || 0);
      const p = E.inOutCubic(prog(t, at, +(d.dataset.dur || .8)));
      d.style.strokeDashoffset = (d._len * (1 - p)).toFixed(2);
    }
    for (const r of o.rings || (o.rings = [...o.el.querySelectorAll('[data-ring]')])) {
      const C = 2 * Math.PI * (+r.getAttribute('r'));
      const at = +r.dataset.at; const p = E.outCubic(prog(t, at, +(r.dataset.dur || 1.2)));
      r.style.strokeDasharray = `${C} ${C}`; r.style.strokeDashoffset = (C * (1 - (+r.dataset.ring) * p)).toFixed(2);
    }
    for (const g of o.grows || (o.grows = [...o.el.querySelectorAll('[data-grow]')])) {
      const at = +g.dataset.at; const p = E.inOutCubic(prog(t, at, +(g.dataset.dur || 1.0)));
      g.style.transformOrigin = g.dataset.origin || '0 50%'; g.style.transform = g.dataset.axis === 'y' ? `scaleY(${p.toFixed(4)})` : `scaleX(${p.toFixed(4)})`;
    }
    for (const s of o.acts || (o.acts = [...o.el.querySelectorAll('[data-act]')])) {
      const p = E.outCubic(prog(t, +s.dataset.act, .45));
      s.style.setProperty('--act', p.toFixed(4));
    }
    for (const c of o.counts) {
      const at = c.dataset.at != null ? +c.dataset.at : o.tin + (+c.dataset.d || 0);
      const p = E.outCubic(prog(t, at, +(c.dataset.dur || 1.0)));
      const v = (+c.dataset.count) * p;
      let s = v.toFixed(+(c.dataset.dec || 0));
      if (c.dataset.sep) s = Math.round(v).toLocaleString('en-US');
      c.textContent = (c.dataset.pre || '') + s + (c.dataset.suf || '');
    }
    return { pin, pout, a };
  }

  /* ---------- hero type behind the subject ---------- */
  /* world anchoring: keep back-layer type glued to the wall while the virtual camera moves (zoom accent / stabilised
     drift). Positions are authored in screen px as seen at time `ref`; at time t we apply V(t)·V(ref)^-1 (with roll). */
  function worldXform(t, ref) {
    const V = window.VCAM; if (!V) return '';
    const n = V.s.length - 1, f = Math.min(n, Math.max(0, Math.round(t * 60))), r = Math.min(n, Math.max(0, Math.round(ref * 60)));
    if (V.p[f] !== V.p[r] || !V.p[f]) return '';
    const s = V.s[f], sr = V.s[r], k = s / sr, a = V.r[f] * Math.PI / 180;
    const dcx = V.cx[r] - V.cx[f], dcy = V.cy[r] - V.cy[f];
    const dx = 960 - k * 960 + s * (Math.cos(a) * dcx - Math.sin(a) * dcy), dy = 540 - k * 540 + s * (Math.sin(a) * dcx + Math.cos(a) * dcy);
    return `translate(${dx.toFixed(3)}px,${dy.toFixed(3)}px) scale(${k.toFixed(5)})`;
  }
  function hero(o) {
    // o: {shot, tin, tout, ref, items:[{text|num, x, y, size, align, tin, stagger, outDir, suffix}], kicker:{html,x,y,tin,tout,align}}
    if (o.shot) { const s = SH(o.shot); o.tin = Math.max(o.tin, s.c0 + .04); o.tout = Math.min(o.tout, s.c1 - .02); if (o.kicker) { o.kicker.tin = Math.max(o.kicker.tin ?? o.tin, s.c0 + .04); o.kicker.tout = Math.min(o.kicker.tout ?? o.tout, s.c1 - .02); } }
    const items = o.items || [o];
    const vin = Math.min(o.tin, o.kicker ? (o.kicker.tin ?? o.tin) : o.tin), vout = Math.max(o.tout, o.kicker ? (o.kicker.tout ?? o.tout) : o.tout);
    const b = beat({ layer: o.layer || 'back', tin: vin, tout: vout, x: 0, y: 0, w: 1920, h: 1080, html: '' });
    b.el.style.transformOrigin = '0 0';
    const hs = items.map(it => {
      const h = document.createElement('div');
      h.className = it.num != null ? 'heronum' : 'hero';
      h.style.cssText = `font-size:${it.size || 196}px;${it.color ? 'color:' + it.color + ';' : ''}${it.css || ''}`;
      if (it.num != null) h.innerHTML = `<span class="ch" data-num="${it.num}">0</span>${it.suffix ? `<span class="ch" style="font:900 ${Math.round((it.size || 400) * .42)}px var(--serif);margin-left:18px">${it.suffix}</span>` : ''}`;
      else h.innerHTML = [...it.text].map(c => `<span class="ch">${c === ' ' ? '&nbsp;' : c}</span>`).join('');
      b.el.appendChild(h);
      return { it, h };
    });
    let kick = null;
    if (o.kicker) { kick = document.createElement('div'); kick.className = 'hero-k'; kick.innerHTML = o.kicker.html; b.el.appendChild(kick); }
    b.custom = true;
    b.render = (t) => {
      const vis = t >= vin && t <= vout;
      if (!vis) { b.el.classList.add('hidden'); return; }
      b.el.classList.remove('hidden');
      if (!b.placed) {
        for (const { it, h } of hs) {
          const w = h.getBoundingClientRect().width;
          h.style.left = (it.align === 'center' ? it.x - w / 2 : it.align === 'right' ? it.x - w : it.x) + 'px'; h.style.top = it.y + 'px';
        }
        if (kick) { const w = kick.getBoundingClientRect().width; const k = o.kicker; kick.style.left = (k.align === 'center' ? k.x - w / 2 : k.align === 'right' ? k.x - w : k.x) + 'px'; kick.style.top = k.y + 'px'; }
        b.placed = true;
      }
      b.el.style.transform = o.ref != null ? worldXform(t, o.ref) : '';
      const dout = o.dout || .55;
      const out = E.inCubic(prog(t, o.tout - dout, dout));
      for (const { it, h } of hs) {
        const tin = it.tin ?? o.tin;
        const drift = E.inOutSine(prog(t, tin, o.tout - tin));
        h.style.transformOrigin = '50% 60%';
        h.style.transform = `scale(${(1 + (o.drift ?? .02) * drift).toFixed(4)})`;
        [...h.children].forEach((c, i) => {
          const p = E.outQuint(prog(t, tin + i * (it.stagger ?? o.stagger ?? .065), it.cdur || o.cdur || .85));
          const dx = it.outDir ? it.outDir * out * 90 : 0;
          c.style.opacity = (t < tin ? 0 : p * (1 - out)).toFixed(4);
          c.style.transform = `translate(${dx.toFixed(2)}px,${((1 - p) * 46 - out * 10).toFixed(2)}px)`;
          const bl = (1 - p) * 16 + out * 12;
          c.style.filter = bl > .05 ? `blur(${bl.toFixed(2)}px)` : 'none';
          if (c.dataset.num != null) c.textContent = Math.round(+c.dataset.num * E.outCubic(prog(t, tin, it.countDur || 1.1)));
        });
      }
      if (kick) {
        const k = o.kicker, p = E.outQuint(prog(t, k.tin ?? o.tin, .6)), q = E.inCubic(prog(t, (k.tout ?? o.tout) - .45, .45));
        kick.style.opacity = (p * (1 - q)).toFixed(4);
        kick.style.transform = `translateY(${((1 - p) * 18 - q * 8).toFixed(2)}px)`;
        kick.style.filter = (1 - p) + q > .01 ? `blur(${((1 - p) * 8 + q * 6).toFixed(2)}px)` : 'none';
      }
    };
    return b;
  }

  /* ---------- captions (UI layer: static across transitions) ---------- */
  const capBox = document.createElement('div'); capBox.id = 'cap'; capBox.className = 'ui'; stage.appendChild(capBox);
  const caps = window.TL.captions.map(c => {
    const txt = c.text.replace(/，/g, '　');
    const chars = [...txt].map((ch, i) => ({ c: ch, t: (c.chars[i] || c.chars[c.chars.length - 1]).t }));
    const el = document.createElement('div'); el.className = 'cap2';
    const kw = new Set();
    for (const k of (window.KEYTERMS || [])) { const i = txt.indexOf(k); if (i >= 0) { for (let j = i; j < i + k.length; j++) kw.add(j); break; } }
    el.innerHTML = chars.map((o, i) => `<span class="c${kw.has(i) ? ' kw' : ''}">${o.c === ' ' ? '&thinsp;' : o.c}</span>`).join('');
    capBox.appendChild(el);
    return { ...c, el, spans: [...el.children], fchars: chars };
  });
  function renderCaptions(t) {
    for (const c of caps) {
      const vis = t >= c.show && t < c.hide;
      if (!vis) { c.el.classList.add('hidden'); continue; }
      c.el.classList.remove('hidden');
      const pin = E.outCubic(prog(t, c.show, .2)), pout = E.inCubic(prog(t, c.hide - .16, .16));
      c.el.style.opacity = (pin * (1 - pout)).toFixed(4);
      c.el.style.transform = `translateY(${((1 - pin) * 10).toFixed(2)}px)`;
      c.fchars.forEach((o, i) => { const k = E.outCubic(prog(t, o.t - .07, .16)); c.spans[i].style.opacity = (.46 + .54 * k).toFixed(4); });
    }
  }

  /* ---------- section indicator (UI layer) ---------- */
  const SECTIONS = [
    { sec: 'S01', no: '01', lab: '破題定位' }, { sec: 'S02', no: '01', lab: '實績根基' },
    { sec: 'S03', no: '02', lab: '美西 · UCSB' }, { sec: 'S04', no: '02', lab: '美東 · Rutgers' },
    { sec: 'S05', no: '03', lab: '行前與研究方法' }, { sec: 'S06', no: '03', lab: '雙向交流' },
    { sec: 'S07', no: '04', lab: '公共轉譯' }, { sec: 'S08', no: '04', lab: '經費與願景' },
  ];
  const SLIDES = window.TL.chapters;                        // title, chapter and end slides: {id, t0, t1}
  const onSlide = t => { // 0 = footage on screen, 1 = a slide fills the frame (eased at the push edges)
    let k = 0;
    for (const s of SLIDES) { const a = E.inOutCubic(prog(t, s.t0 + .1, .5)) * (1 - E.inOutCubic(prog(t, s.t1 - .6, .5))); k = Math.max(k, a); }
    return k;
  };
  const secStart = s => window.TL.U[s][0][0] - .25;
  const pill = document.createElement('div'); pill.id = 'pill2'; pill.className = 'ui';
  pill.innerHTML = `<div class="no">PART <span id="pno">01</span></div><div class="bar"></div><div class="lab"></div>`;
  stage.appendChild(pill);
  const pillLab = pill.querySelector('.lab'); const pno = pill.querySelector('#pno');
  const labEls = SECTIONS.map(s => { const sp = document.createElement('span'); sp.textContent = s.lab; pillLab.appendChild(sp); return sp; });
  function renderPill(t) {
    const tin = 3.0, tout = window.TL.end_card_t;
    const a = E.outQuint(prog(t, tin, .7)) * (1 - E.inCubic(prog(t, tout - .4, .4))) * (1 - onSlide(t));
    if (a < .002) { pill.classList.add('hidden'); return; }
    pill.classList.remove('hidden');
    pill.style.opacity = a.toFixed(4);
    pill.style.transform = `translateY(${((1 - E.outQuint(prog(t, tin, .7))) * -16).toFixed(2)}px)`;
    let cur = 0;
    SECTIONS.forEach((s, i) => { if (t >= secStart(s.sec)) cur = i; });
    pno.textContent = SECTIONS[cur].no;
    labEls.forEach((sp, i) => {
      if (i === cur) { const p = i === 0 ? 1 : E.outQuint(prog(t, secStart(SECTIONS[i].sec), .55)); sp.style.opacity = p; sp.style.transform = `translateY(${((1 - p) * 26).toFixed(2)}px)`; }
      else if (i === cur - 1) { const p = E.outQuint(prog(t, secStart(SECTIONS[cur].sec), .45)); sp.style.opacity = 1 - p; sp.style.transform = `translateY(${(-p * 26).toFixed(2)}px)`; }
      else sp.style.opacity = 0;
    });
  }

  /* ---------- grain texture (deterministic) ---------- */
  const grainURL = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
    const im = g.createImageData(256, 256); let s = 1234567;
    for (let i = 0; i < im.data.length; i += 4) { s = (s * 1103515245 + 12345) & 0x7fffffff; const v = (s >> 8) & 255; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; }
    g.putImageData(im, 0, 0); return c.toDataURL();
  })();

  /* ---------- slides (slide layer; pushed in/out by the compositor) ---------- */
  const slideEls = [];
  function slide(id, html, animate, render) {
    const s = SLIDES.find(x => x.id === id); if (!s) return;
    const el = document.createElement('div'); el.className = 'beat slide'; el.style.cssText = 'left:0;top:0;width:1920px;height:1080px';
    el.innerHTML = `<div class="panel"><div class="grain" style="background-image:url(${grainURL})"></div></div>${html}`;
    stage.appendChild(el);
    slideEls.push({ s, el, animate, render, parts: [...el.querySelectorAll('[data-k]')] });
    return el;
  }
  const PROGRESS = (cur) => `<div class="prog abs" style="left:168px;bottom:196px">${['01 破題與實績', '02 海外連結', '03 企劃內容', '04 企劃成果']
    .map((l, i) => `<div class="pi ${i + 1 === cur ? 'on' : i + 1 < cur ? 'done' : ''}" data-pi="${i}"><div class="pb"><i></i></div><span>${l}</span></div>`).join('')}</div>`;
  // title slide
  slide('slide:title', `
    <div class="abs" style="left:168px;top:206px">
      <div class="ch-en" data-k="0" style="letter-spacing:.34em">116 年青年百億海外圓夢基金　·　築夢工場組</div>
      <div class="tt" style="margin-top:46px"><span class="ln" data-k="1">讓腦科學</span></div>
      <div class="tt"><span class="ln" data-k="2">走進<span style="color:var(--gold2)">法庭</span></span></div>
      <div class="rule" data-k="3" style="margin-top:34px"></div>
      <div class="ch-sub" data-k="4" style="margin-top:30px;letter-spacing:.2em">跨國見學神經法學的理論與實務</div>
      <div data-k="5" style="margin-top:56px;font:600 26px/1.4 var(--sans);letter-spacing:.16em;color:rgba(245,240,230,.74)">孔令妍　｜　國立陽明交通大學　百川學士學位學程</div>
    </div>
    <svg class="abs" style="right:150px;top:250px;overflow:visible" width="520" height="520" viewBox="0 0 24 24" fill="none" stroke="#E6CC9C" stroke-width=".42" stroke-linecap="round" stroke-linejoin="round" opacity=".9">
      <g data-k="6">${(window.ICONS || {})['brain'] || ''}</g></svg>
    <svg class="abs" style="right:118px;top:610px;overflow:visible" width="190" height="190" viewBox="0 0 24 24" fill="none" stroke="#B04A42" stroke-width=".9" stroke-linecap="round" stroke-linejoin="round">
      <g data-k="7">${(window.ICONS || {})['scale'] || ''}</g></svg>`, 'title');
  // chapter slides
  const CHAP = { 'slide:02': [2, '海外連結', 'OVERSEAS PARTNERS', '美西 UCSB　→　美東 Rutgers', 'globe'],
                 'slide:03': [3, '企劃內容', 'PLAN & METHODS', '行前準備　·　在美執行　·　雙向交流', 'notebook-pen'],
                 'slide:04': [4, '企劃成果', 'OUTCOMES & IMPACT', '公共轉譯　·　經費必要性', 'book-open'] };
  for (const [id, [n, title, en, sub, ic]] of Object.entries(CHAP)) {
    slide(id, `
      <div class="abs" style="left:168px;top:230px">
        <div class="ch-en" data-k="0">PART 0${n}　·　${en}</div>
        <div class="row" style="align-items:flex-end;gap:48px;margin-top:40px">
          <div class="ch-num" data-k="1">0${n}</div>
          <div style="padding-bottom:22px">
            <div class="ch-title"><span class="ln" data-k="2">${title}</span></div>
            <div class="rule" data-k="3" style="margin-top:26px;width:420px"></div>
            <div class="ch-sub" data-k="4" style="margin-top:24px">${sub}</div>
          </div>
        </div>
      </div>
      <svg class="abs" style="right:170px;top:300px;overflow:visible" width="300" height="300" viewBox="0 0 24 24" fill="none" stroke="#E6CC9C" stroke-width=".55" stroke-linecap="round" stroke-linejoin="round" opacity=".75">
        <g data-k="5">${(window.ICONS || {})[ic] || ''}</g></svg>
      ${PROGRESS(n)}`, 'chapter');
  }
  // end card
  slide('slide:end', `
    <div class="abs" style="left:0;right:0;top:262px;text-align:center">
      <div class="ch-en" data-k="0" style="letter-spacing:.34em">116 年青年百億海外圓夢基金　·　築夢工場組</div>
      <div class="tt" style="margin-top:44px;font-size:120px"><span class="ln" data-k="1">讓腦科學走進法庭</span></div>
      <div class="rule" data-k="2" style="margin:34px auto 0;width:520px"></div>
      <div class="ch-sub" data-k="3" style="margin-top:28px;letter-spacing:.22em;color:var(--gold2)">跨國見學神經法學的理論與實務</div>
      <div data-k="4" style="margin-top:70px;font:500 28px/1.4 var(--sans);color:rgba(245,240,230,.80);letter-spacing:.14em">孔令妍 <span style="font:italic 600 28px var(--num);letter-spacing:.02em;color:var(--gold2)">Ling-Yen Kung</span>　｜　國立陽明交通大學　百川學士學位學程</div>
      <div data-k="5" style="margin-top:22px;font:600 22px/1.4 var(--label);color:rgba(230,204,156,.75);letter-spacing:.3em">UCSB　·　RUTGERS LAW　·　2027 – 2028</div>
    </div>
    <div id="fade-black" class="abs" style="inset:0;background:#000;opacity:0"></div>`, 'end');
  function renderSlides(t) {
    for (const o of slideEls) {
      const { s, el, parts } = o;
      if (t < s.t0 || t > s.t1 + .02) { el.classList.add('hidden'); continue; }
      el.classList.remove('hidden');
      // content builds while the slide arrives; the end card is entered by a hard cut on 「員」, so its build is already
      // under way at the cut (title mostly risen), and the rest of the lines land after it
      const hardCut = o.animate === 'end' && (window.TL.transitions || []).some(x => x.type === 'endcut');
      // short chapter cards (revision 5: about 1.2 s on screen) build faster, so the title is complete before the push back
      const quick = o.animate === 'chapter' && (s.t1 - s.t0) < 1.6;
      const a0 = s.t0 + (o.animate === 'title' ? .12 : hardCut ? -.30 : quick ? .08 : .22);
      const stg = o.animate === 'title' ? .11 : quick ? .06 : .09, pdur = quick ? .55 : .75;
      parts.forEach(p => {
        const i = +p.dataset.k, at = a0 + i * stg;
        const k = E.outQuint(prog(t, at, pdur));
        if (p.classList.contains('ln')) {                              // mask reveal: glyphs rise into the line
          p.style.transform = `translateY(${((1 - k) * 105).toFixed(2)}%)`; p.style.opacity = 1;
        } else if (p.classList.contains('rule')) {
          p.style.transform = `scaleX(${E.inOutCubic(prog(t, at, .7)).toFixed(4)})`; p.style.opacity = 1;
        } else if (p.tagName === 'g') {                                 // line-art icon draws itself (done well before the slide leaves)
          const ai = s.t0 + .15 + (o.animate === 'title' ? (i - 6) * .2 : 0);
          for (const pth of p.querySelectorAll('path,circle,line,polyline,rect,ellipse')) {
            if (pth._len == null) { pth._len = pth.getTotalLength ? pth.getTotalLength() : 60; pth.style.strokeDasharray = `${pth._len} ${pth._len}`; }
            pth.style.strokeDashoffset = (pth._len * (1 - E.inOutCubic(prog(t, ai, o.animate === 'title' ? 1.15 : quick ? .7 : .9)))).toFixed(2);
          }
        } else {
          p.style.opacity = k.toFixed(4); p.style.transform = `translateX(${((1 - k) * 46).toFixed(2)}px)`;
          p.style.filter = k < .999 ? `blur(${((1 - k) * 7).toFixed(2)}px)` : 'none';
        }
      });
      for (const pi of el.querySelectorAll('[data-pi]')) {             // section progress bar fills for the current part
        const bar = pi.querySelector('i');
        const p = pi.classList.contains('done') ? 1 : pi.classList.contains('on') ? E.inOutCubic(prog(t, a0 + (quick ? .2 : .35), quick ? .6 : .9)) : 0;
        bar.style.transform = `scaleX(${p.toFixed(4)})`;
      }
      if (o.animate === 'end') el.querySelector('#fade-black').style.opacity = E.inOutSine(prog(t, window.TL.total - .8, .8)).toFixed(4);
      if (o.render) o.render(el, t, s);
    }
  }

  /* ---------- main ---------- */
  window.renderAt = function (t, layer) {
    document.body.className = 'L-' + (layer || 'front') + (location.search.includes('debug') ? ' debug' : '');
    for (const b of beats) {
      if (b.custom) { b.render(t); continue; }
      const st = applyStd(b, t);
      if (st && b.render) b.render(b.el, t, st);
      if (st && b.center && !b._c) { const r = b.el.getBoundingClientRect(); b.el.style.left = (parseFloat(b.el.style.left) - r.width / 2) + 'px'; b._c = 1; }
    }
    renderCaptions(t);
    renderPill(t);
    renderSlides(t);
  };
  window.G = { beat, hero, icon, U, CH, SH, E, prog, clamp, lerp, grain: grainURL, slide, SLIDES };
  /* sound-design hooks: every animated event with its time, so SFX can be placed frame-accurately */
  window.cueList = function () {
    const ev = [];
    for (const b of beats) {
      if (b.custom) { ev.push({ t: b.tin, type: 'hero' }); continue; }
      if (!b.el.classList.contains('front')) continue;
      ev.push({ t: b.tin, type: b.el.classList.contains('ph') ? 'photo' : 'block' });
      for (const k of b.el.querySelectorAll('[data-at]')) {
        const t = +k.dataset.at; if (!(t > b.tin + .15 && t < b.tout - .2)) continue;
        if (k.hasAttribute('data-count')) ev.push({ t, type: 'count' });
        else if (k.classList.contains('ok')) ev.push({ t, type: 'check' });
        else if (k.classList.contains('it')) ev.push({ t, type: 'item' });
        else if (k.hasAttribute('data-draw')) ev.push({ t, type: 'draw' });
        else if (k.dataset.fx === 'pop') ev.push({ t, type: 'pop' });
        else ev.push({ t, type: 'rise' });
      }
      for (const k of b.el.querySelectorAll('[data-mark]')) ev.push({ t: +k.dataset.mark, type: 'mark' });
      for (const k of b.el.querySelectorAll('[data-uline]')) ev.push({ t: +k.dataset.uline, type: 'mark' });
      for (const k of b.el.querySelectorAll('[data-wipe]')) ev.push({ t: +k.dataset.wipe, type: 'wipe' });
    }
    return ev.sort((a, b) => a.t - b.t);
  };
  /* is anything drawn on this layer at time t? (lets the renderer skip empty frames) */
  window.layerBusy = function (layer) {
    for (const el of document.querySelectorAll('.' + layer)) {
      if (el.closest('.hidden') || el.classList.contains('hidden')) continue;
      const op = parseFloat(getComputedStyle(el).opacity);
      if (op > 0.002 && el.getClientRects().length) return true;
    }
    return false;
  };
})();
