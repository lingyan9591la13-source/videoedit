/* Deterministic motion-graphics engine. window.renderAt(t, layer) draws the state at time t (seconds). */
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
  const icon = (n, extra = '') => `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" ${extra}>${(window.ICONS || {})[n] || ''}</svg>`;
  const U = (sec, i) => window.TL.U[sec][i];          // [t0, t1] of caption unit i in section
  const CH = (sec, i, ch, nth = 0) => {                // time of a specific character inside a caption unit
    const c = window.TL.captions.filter(x => x.sec === sec)[i];
    let n = 0;
    for (const o of c.chars) { if (o.c === ch) { if (n === nth) return o.t; n++; } }
    return c.t0;
  };
  const beats = [];
  /* beat: {layer:'front'|'back', glass:bool, tin, tout, din, dout, html, x,y,w,h, cls, style, render(el,t,st), enter:'rise'|'fade'|'left'|'right'|'scale'} */
  function beat(o) {
    const el = document.createElement('div');
    el.className = `beat ${o.layer || 'front'} ${o.cls || ''} ${o.glass ? 'glass' : ''}`;
    if (o.x != null) el.style.left = o.x + 'px';
    if (o.y != null) el.style.top = o.y + 'px';
    if (o.w != null) el.style.width = o.w + 'px';
    if (o.h != null) el.style.height = o.h + 'px';
    if (o.style) el.style.cssText += o.style;
    el.innerHTML = o.html || '';
    stage.appendChild(el);
    o.el = el; o.din = o.din ?? .62; o.dout = o.dout ?? .42; o.enter = o.enter || 'rise';
    o.kids = [...el.querySelectorAll('[data-d],[data-at]')].filter(k => !k.hasAttribute('data-ring'));
    o.counts = [...el.querySelectorAll('[data-count]')];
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
    const a = pin * (1 - pout);
    let tx = 0, ty = 0, sc = 1;
    if (o.enter === 'rise') { ty = (1 - pin) * 34 - pout * 18; sc = .975 + .025 * pin; }
    else if (o.enter === 'left') { tx = -(1 - pin) * 60 - pout * 24; }
    else if (o.enter === 'right') { tx = (1 - pin) * 60 + pout * 24; }
    else if (o.enter === 'scale') { sc = .92 + .08 * pin - .03 * pout; }
    else if (o.enter === 'drop') { ty = -(1 - pin) * 30 - pout * 12; }
    const blur = (1 - pin) * 10 + pout * 8;
    el.style.opacity = a.toFixed(4);
    el.style.transform = `translate(${tx.toFixed(2)}px,${ty.toFixed(2)}px) scale(${sc.toFixed(4)})`;
    el.style.filter = blur > .05 ? `blur(${blur.toFixed(2)}px)` : 'none';
    // staggered children: data-d = absolute delay (s) from tin, or data-at = absolute time
    for (const k of o.kids) {
      const at = k.dataset.at != null ? +k.dataset.at : o.tin + (+k.dataset.d);
      const p = E.outQuint(prog(t, at, +(k.dataset.dur || .55)));
      const mode = k.dataset.fx || 'rise';
      k.style.opacity = p.toFixed(4);
      if (mode === 'rise') k.style.transform = `translateY(${((1 - p) * 16).toFixed(2)}px)`;
      else if (mode === 'pop') k.style.transform = `scale(${(.86 + .14 * E.outCubic(prog(t, at, .45))).toFixed(4)})`;
      else if (mode === 'slide') k.style.transform = `translateX(${((1 - p) * -22).toFixed(2)}px)`;
      k.style.filter = p < .999 ? `blur(${((1 - p) * 6).toFixed(2)}px)` : 'none';
    }
    for (const d of o.draws || (o.draws = [...o.el.querySelectorAll('[data-draw]')])) {
      if (d._len == null) { d._len = d.getTotalLength ? d.getTotalLength() : 100; d.style.strokeDasharray = d.dataset.dash ? d.dataset.dash : `${d._len} ${d._len}`; }
      const at = d.dataset.at != null ? +d.dataset.at : o.tin + (+d.dataset.d || 0);
      const p = E.inOutCubic(prog(t, at, +(d.dataset.dur || .8)));
      if (d.dataset.dash) { d.style.strokeDashoffset = '0'; d.style.clipPath = ''; d._mask && (d._mask.style.strokeDashoffset = d._mlen * (1 - p)); }
      else d.style.strokeDashoffset = (d._len * (1 - p)).toFixed(2);
    }
    for (const r of o.rings || (o.rings = [...o.el.querySelectorAll('[data-ring]')])) {
      const C = 2 * Math.PI * (+r.getAttribute('r'));
      const at = +r.dataset.at; const p = E.outCubic(prog(t, at, +(r.dataset.dur || 1.2)));
      r.style.strokeDasharray = `${C} ${C}`; r.style.strokeDashoffset = (C * (1 - (+r.dataset.ring) * p)).toFixed(2);
    }
    for (const g of o.grows || (o.grows = [...o.el.querySelectorAll('[data-grow]')])) {
      const at = +g.dataset.at; const p = E.inOutCubic(prog(t, at, +(g.dataset.dur || 1.0)));
      g.style.transformOrigin = '0 50%'; g.style.transform = `scaleX(${p.toFixed(4)})`;
    }
    for (const s of o.acts || (o.acts = [...o.el.querySelectorAll('[data-act]')])) {
      const p = E.outCubic(prog(t, +s.dataset.act, .45));
      s.style.setProperty('--act', p.toFixed(4));
    }
    for (const c of o.counts) {
      const at = c.dataset.at != null ? +c.dataset.at : o.tin + (+c.dataset.d || 0);
      const p = E.outCubic(prog(t, at, +(c.dataset.dur || 1.0)));
      const v = (+c.dataset.count) * p;
      const dec = +(c.dataset.dec || 0);
      let s = v.toFixed(dec);
      if (c.dataset.sep) s = Math.round(v).toLocaleString('en-US');
      c.textContent = (c.dataset.pre || '') + s + (c.dataset.suf || '');
    }
    return { pin, pout, a };
  }

  /* ---------- hero text (behind subject): per-character reveal ---------- */
  /* world anchoring: keep back-layer type glued to the wall while the virtual camera moves.
     Positions are authored in screen px as seen at time `ref`; at time t we apply V(t)·V(ref)^-1. */
  function worldXform(t, ref) {
    const V = window.VCAM; if (!V) return '';
    const n = V.s.length - 1, f = Math.min(n, Math.max(0, Math.round(t * 60))), r = Math.min(n, Math.max(0, Math.round(ref * 60)));
    if (V.p[f] !== V.p[r]) return '';
    const s = V.s[f], sr = V.s[r], k = s / sr;
    const dx = 960 - k * 960 + s * (V.cx[r] - V.cx[f]), dy = 540 - k * 540 + s * (V.cy[r] - V.cy[f]);
    return `translate(${dx.toFixed(3)}px,${dy.toFixed(3)}px) scale(${k.toFixed(5)})`;
  }
  function hero(o) {
    // o: {text|num, x, y, size, color, align, tin, tout, stagger, ref, items:[{text,x,y,size,align,tin,stagger,outDir}], kicker:{html,x,y,tin,tout,align}}
    const items = o.items || [o];
    const vin = Math.min(o.tin, o.kicker ? (o.kicker.tin ?? o.tin) : o.tin), vout = Math.max(o.tout, o.kicker ? (o.kicker.tout ?? o.tout) : o.tout);
    const b = beat({ layer: 'back', tin: vin, tout: vout, x: 0, y: 0, w: 1920, h: 1080, html: '' });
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
    if (o.kicker) {
      kick = document.createElement('div'); kick.className = 'hero-k'; kick.innerHTML = o.kicker.html; b.el.appendChild(kick);
    }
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
          c.style.opacity = (t < o.tin ? 0 : p * (1 - out)).toFixed(4);
          c.style.transform = `translate(${dx.toFixed(2)}px,${((1 - p) * 46 - out * 10).toFixed(2)}px)`;
          const bl = (1 - p) * 16 + out * 12;
          c.style.filter = bl > .05 ? `blur(${bl.toFixed(2)}px)` : 'none';
          if (c.dataset.num != null) {
            const q = E.outCubic(prog(t, tin, it.countDur || 1.1));
            c.textContent = Math.round(+c.dataset.num * q);
          }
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

  /* ---------- captions ---------- */
  const capBox = document.createElement('div'); capBox.id = 'cap'; capBox.className = 'front'; stage.appendChild(capBox);
  const caps = window.TL.captions.map(c => {
    let txt = c.text.replace(/，/g, '　');
    const chars = [];
    // rebuild char timing for the formatted text (only punctuation substitutions -> same length)
    [...txt].forEach((ch, i) => chars.push({ c: ch, t: (c.chars[i] || c.chars[c.chars.length - 1]).t }));
    const el = document.createElement('div'); el.className = 'cap2';
    el.innerHTML = chars.map(o => `<span class="c">${o.c === ' ' ? '&thinsp;' : o.c}</span>`).join('');
    capBox.appendChild(el);
    return { ...c, el, spans: [...el.children], fchars: chars };
  });
  function renderCaptions(t, hideAll) {
    for (const c of caps) {
      const vis = !hideAll && t >= c.show && t < c.hide;
      if (!vis) { c.el.classList.add('hidden'); continue; }
      c.el.classList.remove('hidden');
      const pin = E.outCubic(prog(t, c.show, .2));
      const pout = E.inCubic(prog(t, c.hide - .16, .16));
      c.el.style.opacity = (pin * (1 - pout)).toFixed(4);
      c.el.style.transform = `translateY(${((1 - pin) * 10).toFixed(2)}px)`;
      c.fchars.forEach((o, i) => {
        const k = E.outCubic(prog(t, o.t - .07, .16));
        c.spans[i].style.opacity = (.46 + .54 * k).toFixed(4);
      });
    }
  }

  /* ---------- chapter pill ---------- */
  const SECTIONS = [
    { sec: 'S01', no: '01', lab: '破題定位' }, { sec: 'S02', no: '01', lab: '實績根基' },
    { sec: 'S03', no: '02', lab: '美西 · UCSB' }, { sec: 'S04', no: '02', lab: '美東 · Rutgers' },
    { sec: 'S05', no: '03', lab: '行前與研究方法' }, { sec: 'S06', no: '03', lab: '雙向交流' },
    { sec: 'S07', no: '04', lab: '公共轉譯' }, { sec: 'S08', no: '04', lab: '經費與願景' },
  ];
  const secStart = s => window.TL.U[s][0][0] - .25;
  const pill = document.createElement('div'); pill.id = 'pill2'; pill.className = 'front';
  pill.innerHTML = `<div class="no">PART <span id="pno">01</span></div><div class="bar"></div><div class="lab"></div>`;
  stage.appendChild(pill);
  const pillLab = pill.querySelector('.lab'); const pno = pill.querySelector('#pno');
  const labEls = SECTIONS.map(s => { const sp = document.createElement('span'); sp.textContent = s.lab; pillLab.appendChild(sp); return sp; });
  function renderPill(t) {
    const tin = 3.7, tout = window.TL.end_card_t;
    if (t < tin || t > tout) { pill.classList.add('hidden'); return; }
    pill.classList.remove('hidden');
    const a = E.outQuint(prog(t, tin, .7)) * (1 - E.inCubic(prog(t, tout - .4, .4)));
    pill.style.opacity = a.toFixed(4);
    pill.style.transform = `translateY(${((1 - E.outQuint(prog(t, tin, .7))) * -16).toFixed(2)}px)`;
    let cur = 0;
    SECTIONS.forEach((s, i) => { if (t >= secStart(s.sec)) cur = i; });
    pno.textContent = SECTIONS[cur].no;
    labEls.forEach((sp, i) => {
      if (i === cur) {
        const p = i === 0 ? 1 : E.outQuint(prog(t, secStart(SECTIONS[i].sec), .55));
        sp.style.opacity = p; sp.style.transform = `translateY(${((1 - p) * 26).toFixed(2)}px)`;
      } else if (i === cur - 1) {
        const p = E.outQuint(prog(t, secStart(SECTIONS[cur].sec), .45));
        sp.style.opacity = 1 - p; sp.style.transform = `translateY(${(-p * 26).toFixed(2)}px)`;
      } else { sp.style.opacity = 0; }
    });
    pill.classList.toggle('dark', splitK(t) > .5);
  }

  /* ---------- grain texture (deterministic) ---------- */
  const grainURL = (() => {
    const c = document.createElement('canvas'); c.width = c.height = 256; const g = c.getContext('2d');
    const im = g.createImageData(256, 256); let s = 1234567;
    for (let i = 0; i < im.data.length; i += 4) { s = (s * 1103515245 + 12345) & 0x7fffffff; const v = (s >> 8) & 255; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255; }
    g.putImageData(im, 0, 0); return c.toDataURL();
  })();

  /* ---------- chapter cards ---------- */
  const chapterBeats = window.TL.chapters.map(c => {
    const el = document.createElement('div'); el.className = 'beat front'; el.style.cssText = 'left:0;top:0;width:1920px;height:1080px';
    el.innerHTML = `<div class="panel"><div class="grain" style="background-image:url(${grainURL})"></div></div>
      <div class="abs" style="left:168px;top:250px">
        <div class="ch-en" data-k="0">PART ${c.part} &nbsp;·&nbsp; ${c.en}</div>
        <div class="row" style="align-items:flex-end;gap:44px;margin-top:34px">
          <div class="ch-num" data-k="1">${c.part}</div>
          <div style="padding-bottom:18px">
            <div class="ch-title" data-k="2">${c.title}</div>
            <div class="ch-sub" data-k="3" style="margin-top:22px">${c.sub}</div>
          </div>
        </div>
      </div>`;
    stage.appendChild(el);
    return { ...c, el, parts: [...el.querySelectorAll('[data-k]')] };
  });
  function renderChapters(t) {
    for (const c of chapterBeats) {
      const t0 = c.t, tIn = .46, hold = .62, tOut = .48, t1 = t0 + tIn + hold + tOut;
      if (t < t0 || t > t1) { c.el.classList.add('hidden'); continue; }
      c.el.classList.remove('hidden');
      const pin = E.inOutCubic(prog(t, t0, tIn));
      const pout = E.inOutCubic(prog(t, t0 + tIn + hold, tOut));
      // wipe in from right, wipe out to left
      const l = pout * 100, r = (1 - pin) * 100;
      c.el.style.clipPath = `inset(0 ${r.toFixed(3)}% 0 ${l.toFixed(3)}%)`;
      c.parts.forEach((p, i) => {
        const k = E.outQuint(prog(t, t0 + .16 + i * .07, .6));
        p.style.opacity = k.toFixed(4);
        p.style.transform = `translateX(${((1 - k) * 60 - pout * 40).toFixed(2)}px)`;
        p.style.filter = k < .999 ? `blur(${((1 - k) * 8).toFixed(2)}px)` : 'none';
      });
    }
  }

  /* ---------- split canvas (back layer) ---------- */
  const SR = window.TL.split_rect;
  function splitK(t) {
    let k = 0;
    for (const [t0, t1, a, b] of window.TL.split) {
      if (t >= t1) k = b; else if (t >= t0) k = lerp(a, b, (t - t0) / (t1 - t0));
    }
    return E.inOutCubic(clamp(k));
  }
  const canvas = document.createElement('div'); canvas.className = 'beat back'; canvas.style.cssText = 'left:0;top:0;width:1920px;height:1080px';
  canvas.innerHTML = `<div class="panel" id="cv-green"><div class="grain" style="background-image:url(${grainURL})"></div></div>
    <div class="panel paper" id="cv-paper"><div class="grain" style="opacity:.07;background-image:url(${grainURL})"></div></div>
    <div id="win-shadow" class="abs" style="border-radius:0;box-shadow:0 40px 90px -30px rgba(0,0,0,.55),0 12px 30px -12px rgba(0,0,0,.35)"></div>`;
  stage.appendChild(canvas);
  const cvG = canvas.querySelector('#cv-green'), cvP = canvas.querySelector('#cv-paper'), wsh = canvas.querySelector('#win-shadow');
  function renderCanvas(t) {
    const k = splitK(t);
    if (k <= 0) { canvas.classList.add('hidden'); return; }
    canvas.classList.remove('hidden');
    const paper = false;   // both split layouts use the green canvas
    cvP.style.display = paper ? 'block' : 'none'; cvG.style.display = paper ? 'none' : 'block';
    canvas.style.opacity = clamp(k * 5).toFixed(4);
    const x0 = lerp(0, SR[0], k), y0 = lerp(0, SR[1], k), x1 = lerp(1920, SR[2], k), y1 = lerp(1080, SR[3], k);
    Object.assign(wsh.style, { left: x0 + 'px', top: y0 + 'px', width: (x1 - x0) + 'px', height: (y1 - y0) + 'px', borderRadius: '0px' });
  }

  /* ---------- end card ---------- */
  const endEl = document.createElement('div'); endEl.className = 'beat front'; endEl.style.cssText = 'left:0;top:0;width:1920px;height:1080px';
  endEl.innerHTML = `<div class="panel"><div class="grain" style="background-image:url(${grainURL})"></div></div>
    <div class="abs" style="left:0;right:0;top:300px;text-align:center">
      <div class="ch-en" data-k="0">116 年青年百億海外圓夢基金 &nbsp;·&nbsp; 築夢工場組</div>
      <div data-k="1" style="font:900 120px/1.1 var(--serif);color:var(--cream);letter-spacing:.08em;margin-top:40px">讓腦科學走進法庭</div>
      <div data-k="2" style="font:600 40px/1.3 var(--serif);color:var(--gold2);letter-spacing:.22em;margin-top:26px">跨國見學神經法學的理論與實務</div>
      <div data-k="3" style="margin-top:70px;font:500 28px/1.4 var(--sans);color:rgba(245,240,230,.80);letter-spacing:.14em">孔令妍 <span style="font:italic 600 28px var(--num);letter-spacing:.02em;color:var(--gold2)">Ling-Yen Kung</span> &nbsp;｜&nbsp; 國立陽明交通大學　百川學士學位學程</div>
    </div>
    <div id="fade-black" class="abs" style="inset:0;background:#000;opacity:0"></div>`;
  stage.appendChild(endEl);
  const endParts = [...endEl.querySelectorAll('[data-k]')], fadeBlack = endEl.querySelector('#fade-black');
  function renderEnd(t) {
    const t0 = window.TL.end_card_t, T = window.TL.total;
    if (t < t0) { endEl.classList.add('hidden'); return; }
    endEl.classList.remove('hidden');
    const pin = E.inOutCubic(prog(t, t0, .7));
    endEl.style.clipPath = `inset(${((1 - pin) * 100).toFixed(3)}% 0 0 0)`;
    endParts.forEach((p, i) => {
      const k = E.outQuint(prog(t, t0 + .3 + i * .12, .8));
      p.style.opacity = k; p.style.transform = `translateY(${((1 - k) * 26).toFixed(2)}px)`;
      p.style.filter = k < .999 ? `blur(${((1 - k) * 8).toFixed(2)}px)` : 'none';
    });
    fadeBlack.style.opacity = E.inOutSine(prog(t, T - .75, .75)).toFixed(4);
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
    const inEnd = t >= window.TL.end_card_t + .5;
    renderCaptions(t, inEnd);
    renderPill(t);
    renderChapters(t);
    renderCanvas(t);
    renderEnd(t);
  };
  window.G = { beat, hero, icon, U, CH, E, prog, clamp, lerp, splitK, grain: grainURL };
  /* is anything drawn on this layer at time t? (lets the renderer skip empty frames) */
  window.layerBusy = function (layer) {
    const sel = layer === 'back' ? '.back' : layer === 'glass' ? '.glass' : '.front';
    for (const el of document.querySelectorAll(sel)) {
      if (el.closest('.hidden')) continue;
      if (el.classList.contains('hidden')) continue;
      const op = parseFloat(getComputedStyle(el).opacity);
      if (op > 0.002 && el.getClientRects().length) return true;
    }
    return false;
  };
})();
