/* All content beats — revision 2: big editorial typography set directly on the footage (no cards, no glass).
   Every block is bound to a shot (`shot:`), so it enters only after that shot's slide-in and leaves before its slide-out.
   Times come from the speech alignment (U = caption unit [t0,t1], CH = time of a spoken character). */
(function () {
  const { beat, hero, icon, U, CH, SH, E, prog } = window.G;
  const at = (t) => `data-at="${t.toFixed(3)}"`;
  const mk = (t, d = .5) => `data-mark="${t.toFixed(3)}" data-mdur="${d}"`;      // highlighter sweep
  const ul = (t, d = .55) => `data-uline="${t.toFixed(3)}" data-udur="${d}"`;     // underline draw
  const wp = (t, d = .7) => `data-wipe="${t.toFixed(3)}" data-wdur="${d}"`;       // mask-wipe reveal
  const K = (en, tc) => `<div class="k"><span>${en}</span><span class="dot"></span><span class="tc">${tc}</span></div>`;
  const OK = (txt, t) => `<div class="ok" data-fx="rise" ${at(t)}>${icon('circle-check')}${txt}</div>`;
  const G = (h = 26) => `<div style="height:${h}px"></div>`;
  const tb = (o) => beat({ shot: o.shot, tin: o.tin, tout: o.tout, x: o.x, y: o.y, w: o.w, cls: `tb ${o.dark ? 'dark' : 'wall'}`, enter: o.enter || 'rise',
    din: .7, dout: o.dout ?? .45, html: o.html, style: o.right ? 'text-align:right' : '' });
  const END = id => SH(id).c1;           // last clean moment of a shot
  // evidence photo cropped from the applicant's deck: wipe reveal (incl. shadow), slow Ken Burns drift, caption
  const photo = (o) => beat({ shot: o.shot, tin: o.tin, tout: o.tout, x: o.x, y: o.y, w: o.w, h: o.h,
    cls: 'ph' + (o.frame ? ' framed' : '') + (o.capRight ? ' capr' : ''), enter: 'fade', din: .35, dout: .4,
    html: `<div class="im"><div class="kb"><img src="photos/${o.src}.jpg">${(o.marks || []).map((m, i) =>
        `<div class="hl" data-i="${i}" style="left:${m.x}%;top:${m.y}%;width:${m.w}%;height:${m.h}%"></div>` +
        (m.label ? `<div class="tag" data-i="${i}" style="left:${m.lx}%;top:${m.ly}%">${m.label}</div>` : '')).join('')}</div></div>` +
      (o.cap ? `<div class="pcap"><b>${o.tag || 'FIG.'}</b>${o.cap}</div>` : ''),
    render: (el, t) => {
      const p = E.outQuart(prog(t, o.tin, .75)), w = o.w;
      el.style.clipPath = `inset(-50px ${((1 - p) * (w + 60) - 60).toFixed(1)}px -90px -50px)`;
      const k = prog(t, o.tin, o.tout - o.tin);
      const kb = el.querySelector('.kb');
      let sc = 1.05 - .04 * E.inOutSine(k);
      if (o.focus) sc *= 1 + (o.focus.s - 1) * E.inOutCubic(prog(t, o.focus.at, o.focus.dur || .9));
      if (o.focus) kb.style.transformOrigin = `${o.focus.x}% ${o.focus.y}%`;      // zoom toward the marked area
      kb.style.transform = `scale(${sc.toFixed(4)}) translateX(${((o.drift || 0) * (k - .5) * 2).toFixed(3)}%)`;
      (o.marks || []).forEach((m, i) => {
        const hl = el.querySelector(`.hl[data-i="${i}"]`);
        hl.style.opacity = E.outCubic(prog(t, m.at, .35)).toFixed(3); hl.style.transform = `scaleX(${E.inOutCubic(prog(t, m.at, .5)).toFixed(4)})`;
        const tg = el.querySelector(`.tag[data-i="${i}"]`);
        if (tg) { const b = E.outQuint(prog(t, m.at + .3, .5)); tg.style.opacity = b.toFixed(3); tg.style.transform = `translateY(${((1 - b) * 8).toFixed(2)}px)`; }
      });
      const c = el.querySelector('.pcap'); if (c) c.style.opacity = E.outCubic(prog(t, o.tin + .35, .5)).toFixed(3);
    } });

  /* ================= S01a 「各位委員好，我是…孔令妍」 (close-up, speaker right) ================= */
  tb({ shot: 'S01a', tin: U('S01', 1)[0] - .05, tout: END('S01a'), x: 110, y: 286, w: 760, enter: 'wipe',
    html: `${K('APPLICANT', '申請人')}${G(22)}
      <div class="h1" ${wp(U('S01', 1)[0] + .12, .65)} style="font-size:136px;letter-spacing:.1em">孔令妍</div>
      <div class="en" data-fx="rise" ${at(U('S01', 1)[0] + .4)} style="margin-top:10px">Ling-Yen Kung</div>${G(26)}
      <div class="bd" data-fx="rise" ${at(CH('S01', 1, '陽'))}>國立陽明交通大學</div>
      <div class="bd" data-fx="rise" ${at(CH('S01', 1, '百'))}>百川學士學位學程　<span class="wine" ${mk(CH('S01', 1, '大', 1))}>大三</span></div>` });

  /* ================= S01b 主修 → 策展 → 報告 → 國民法官 → 科學轉譯者 (speaker right) ================= */
  tb({ shot: 'S01b', tin: U('S01', 2)[0] - .05, tout: U('S01', 4)[0] - .15, x: 104, y: 236, w: 780, enter: 'left',
    html: `${K('MAJORS', '主修 × 雙主修')}${G(30)}
      <div data-fx="rise" ${at(CH('S01', 2, '法'))}><div class="sm wine" style="font-weight:800">主修</div><div class="h2" style="font-size:80px">法律</div></div>${G(26)}
      <div data-fx="rise" ${at(CH('S01', 2, '雙'))}><div class="sm wine" style="font-weight:800">雙主修　·　校自學學士</div>
        <div class="h2" ${wp(U('S01', 3)[0], .8)} style="font-size:48px;line-height:1.22"><span ${mk(CH('S01', 3, '神') + .1, .6)}>神經精神醫學</span>與<span ${mk(CH('S01', 3, '應') + .1, .6)}>應用醫學科學</span></div>
        <div class="sm" data-fx="rise" ${at(CH('S01', 3, '應') + .3)} style="margin-top:10px">跨領域之理學士</div>
        <div class="en" data-fx="rise" ${at(CH('S01', 3, '應') + .45)} style="font-size:27px;margin-top:4px">Neuroscience &amp; Applied Medical Sciences</div></div>` });
  tb({ shot: 'S01b', tin: U('S01', 4)[0] - .15, tout: U('S01', 6)[0] - .1, x: 104, y: 290, w: 780, enter: 'rise',
    html: `${K('CURATION', '高三策展')}${G(26)}
      <div class="h1" ${wp(CH('S01', 4, '八') - .15, .75)} style="font-size:82px">《八尺門的辯護人》</div>${G(18)}
      <div class="bd" data-d=".25">社會議題展</div>
      <div class="h3 wine" data-fx="rise" ${at(U('S01', 5)[0])} style="font-size:56px"><span ${ul(CH('S01', 5, '鑑'), .6)}>精神鑑定展區</span></div>${G(14)}
` });
  photo({ shot: 'S01b', src: 'exhibit', tin: CH('S01', 4, '策') - .05, tout: U('S01', 6)[0] - .1, x: 1426, y: 178, w: 450, h: 419, drift: 1.2, capRight: true,
    tag: 'FIG.', cap: '2024 《八尺門的辯護人》社會議題展' });
  tb({ shot: 'S01b', tin: U('S01', 6)[0] - .1, tout: U('S01', 7)[0] - .1, x: 104, y: 262, w: 780, enter: 'wipe',
    html: `${K('THE TURNING POINT', '我看見')}${G(26)}
      <div class="h1" ${wp(CH('S01', 6, '一') - .1, .6)} style="font-size:114px">一份報告</div>
      <div class="row" style="gap:18px;margin:16px 0 10px 6px">
        <svg width="70" height="80" viewBox="0 0 70 80" style="overflow:visible"><path data-draw ${at(CH('S01', 6, '足'))} data-dur=".5" d="M24 4 V68 M8 52 L24 70 L40 52" stroke="#8E2B2B" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>
        <div class="bd" data-fx="rise" ${at(CH('S01', 6, '足'))}>足以</div></div>
      <div class="h1 wine" data-fx="rise" ${at(CH('S01', 6, '牽'))} style="font-size:114px"><span ${mk(CH('S01', 6, '刑'), .45)}>牽動刑責</span></div>` });
  tb({ shot: 'S01b', tin: U('S01', 7)[0] - .1, tout: U('S01', 8)[0] + .45, x: 104, y: 372, w: 780, enter: 'left',
    html: `${K('CITIZEN JUDGES', '制度上路後')}${G(24)}<div class="h1" ${wp(U('S01', 7)[0], .7)} style="font-size:98px">國民法官制度</div>` });
  hero({ shot: 'S01b', tin: CH('S01', 8, '科') - .12, tout: END('S01b'), items: [{ text: '科學轉譯者', x: 880, y: 210, size: 150, align: 'right', stagger: .08 }],
    kicker: { html: '法庭正缺一位<div class="en" style="margin-top:12px">THE MISSING TRANSLATOR</div>', x: 140, y: 140, tin: U('S01', 8)[0] - .05 } });

  /* ================= S02 實績根基 (speaker right → numbered list left) ================= */
  tb({ shot: 'S02', tin: U('S02', 0)[0] - .05, tout: U('S02', 6)[0] - .1, x: 96, y: 150, w: 860, enter: 'left',
    html: `${K('TRACK RECORD', '實績根基')}${G(34)}
      <div class="it" data-fx="rise" ${at(U('S02', 0)[0])}><div class="ix">01</div><div>
        <div class="h3" style="font-size:50px"><span ${mk(CH('S02', 0, '國'), .5)}>國科會計畫</span><span class="rbadge" data-fx="pop" ${at(CH('S02', 0, '畫') + .35)}>審查 A 前 20%</span></div>
        <div class="bd" data-fx="rise" ${at(U('S02', 1)[0])}>解離性身分障礙刑事被告量刑研究</div>
        <div data-fx="rise" ${at(CH('S02', 2, '通'))} style="margin-top:6px"><div class="ok" style="font-size:32px">${icon('circle-check')}IRB 審查通過</div></div></div></div>${G(30)}
      <div class="it" data-fx="rise" ${at(U('S02', 3)[0])}><div class="ix">02</div><div>
        <div class="h3" style="font-size:50px">司法心理學研討會</div>
        <div class="bd" data-fx="rise" ${at(CH('S02', 3, '優'))}><span class="wine" style="font-weight:900" ${mk(CH('S02', 3, '優'), .4)}>優等</span><span data-fx="rise" ${at(CH('S02', 3, '佳'))}>　·　<span class="wine" style="font-weight:900" ${mk(CH('S02', 3, '佳'), .4)}>佳作</span></span></div></div></div>${G(30)}
      <div class="it" data-fx="rise" ${at(U('S02', 4)[0])}><div class="ix">03</div><div>
        <div class="h3" style="font-size:46px">高雄市心理健康促進</div><div class="h3" style="font-size:46px">與自殺防治委員</div></div></div>${G(30)}
      <div class="it" data-fx="rise" ${at(U('S02', 5)[0])}><div class="ix">04</div><div class="row" style="align-items:baseline;gap:14px">
        <div class="h3" style="font-size:50px">講課逾</div><div class="big" style="font-size:96px" data-count="20" ${at(U('S02', 5)[0] + .1)} data-dur="1.0">0</div><div class="h3" style="font-size:50px">場</div></div></div>` });
  photo({ shot: 'S02', src: 'irb', tin: U('S02', 1)[0] + .1, tout: U('S02', 3)[0] - .05, x: 1478, y: 150, w: 300, h: 418, capRight: true, tag: 'EXHIBIT A', cap: 'IRB 審查通過證明' });
  photo({ shot: 'S02', src: 'awards', tin: U('S02', 3)[0], tout: U('S02', 4)[0] - .05, x: 1440, y: 170, w: 420, h: 351, drift: -1, capRight: true, tag: 'EXHIBIT B', cap: '研討會優等・佳作' });
  photo({ shot: 'S02', src: 'committee', tin: U('S02', 4)[0], tout: U('S02', 5)[0] - .05, x: 1510, y: 150, w: 262, h: 423, capRight: true, tag: 'EXHIBIT C', cap: '高雄市政府聘書' });
  photo({ shot: 'S02', src: 'lecture', tin: U('S02', 5)[0], tout: U('S02', 6)[0] - .1, x: 1440, y: 200, w: 420, h: 281, drift: 1.5, capRight: true, tag: 'EXHIBIT D', cap: '校園講座現場' });
  tb({ shot: 'S02', tin: U('S02', 6)[0] - .05, tout: END('S02'), x: 96, y: 300, w: 860, enter: 'wipe',
    html: `${K('NEXT STEP', '期盼')}${G(26)}
      <div class="h1" ${wp(CH('S02', 6, '赴') - .1, .7)} style="font-size:128px;letter-spacing:.06em">赴美第一線</div>${G(30)}
      <div class="bd" data-fx="rise" ${at(U('S02', 7)[0])}>補足</div>
      <div class="row" style="gap:30px;margin-top:4px"><div class="h2 wine" data-fx="rise" ${at(CH('S02', 7, '比'))}><span ${ul(CH('S02', 7, '比') + .1)}>比較視野</span></div>
        <div class="h2 wine" data-fx="rise" ${at(CH('S02', 7, '轉'))}><span ${ul(CH('S02', 7, '轉') + .1)}>轉譯力</span></div></div>` });

  /* ================= S03 美西 UCSB (speaker right → type left) ================= */
  hero({ shot: 'S03', tin: CH('S03', 1, '見') - .2, tout: U('S03', 3)[0] - .14, drift: .012,
    items: [{ num: 208, suffix: '天', x: 104, y: 176, size: 330, align: 'left', countDur: 1.3, stagger: .1 }],
    kicker: { html: '訪問研究與見學<div class="en" style="margin-top:12px">VISITING RESEARCH · SINGLE COUNTRY</div>', x: 116, y: 470, tin: CH('S03', 1, '見') + .2 } });
  tb({ shot: 'S03', tin: U('S03', 0)[0] + .1, tout: U('S03', 3)[0] - .14, x: 110, y: 650, w: 820,
    html: `<div class="row" style="gap:26px;align-items:center">
        <div class="lat" style="font-size:60px">2027<span class="wine">.09</span></div>
        <svg width="120" height="30" viewBox="0 0 120 30" style="overflow:visible"><path data-draw ${at(U('S03', 0)[0] + .5)} data-dur="1.2" d="M4 15 H110 M98 5 L112 15 L98 25" stroke="#8E2B2B" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>
        <div class="lat" data-fx="rise" ${at(CH('S03', 0, '至'))} style="font-size:60px">2028<span class="wine">.04</span></div></div>${G(26)}
      <div class="row" style="gap:40px">${OK('保留學籍', CH('S03', 2, '保'))}${OK('線上完成專題', CH('S03', 2, '線'))}</div>` });
  tb({ shot: 'S03', tin: U('S03', 3)[0] - .12, tout: U('S03', 5)[0] - .1, x: 104, y: 190, w: 860, enter: 'wipe',
    html: `${K('WEST COAST', '美西見學站')}${G(22)}
      <div class="row" data-fx="rise" ${at(CH('S03', 3, '天') - .7)} style="align-items:baseline;gap:14px"><div class="big" data-count="101" ${at(CH('S03', 3, '天') - .7)} data-dur="1.0">0</div><div class="h2">天</div>
        <div class="sm" style="margin-left:14px;font-family:var(--num);font-size:28px">2027/09/11 – 12/20</div></div>${G(18)}
      <div data-fx="rise" ${at(U('S03', 4)[0])}><div class="lat" ${wp(U('S03', 4)[0], .8)} style="font-size:74px">UC Santa Barbara</div>
        <div class="h3" style="font-size:52px;margin-top:6px">加州大學聖塔芭芭拉分校</div></div>${G(20)}
      ${OK('已確認接待', CH('S03', 3, '確'))}` });
  const ucsbIn = CH('S03', 3, '確') - .15;
  photo({ shot: 'S03', src: 'ucsb', tin: ucsbIn, tout: CH('S03', 5, '授') + .4, x: 1468, y: 112, w: 414, h: 392, frame: true, capRight: true,
    tag: 'ATTACHMENT', cap: 'UCSB 接待確認函', focus: { x: 22, y: 82, s: 1.22, at: ucsbIn + 1.1, dur: 1.0 },
    marks: [{ x: 6, y: 74, w: 30, h: 14, at: ucsbIn + 1.0, label: '教授親簽確認', lx: 40, ly: 77 }] });
  tb({ shot: 'S03', tin: U('S03', 5)[0] - .1, tout: U('S03', 6)[0] - .1, x: 104, y: 250, w: 860, enter: 'left',
    html: `${K('ADVISOR · UCSB', '跟隨')}${G(24)}
      <div class="lat" ${wp(U('S03', 5)[0] + .1, .8)} style="font-size:68px">Prof. Adina L. Roskies</div>
      <div class="bd" data-d=".3" style="margin-top:10px">哲學暨心理與腦科學系　特聘教授</div>${G(30)}
      <div class="sm wine" data-fx="rise" ${at(CH('S03', 5, '研'))} style="font-weight:800">研究</div>
      <div class="h1 wine" data-fx="rise" ${at(CH('S03', 5, '腦'))} style="font-size:94px"><span ${mk(CH('S03', 5, '腦') + .15, .55)}>腦影像界線</span></div>` });
  tb({ shot: 'S03', tin: U('S03', 6)[0] - .1, tout: END('S03'), x: 104, y: 230, w: 860,
    html: `${K('COMPARE', '對比')}${G(26)}
      <div class="sm" style="font-weight:800">加州</div><div class="lat" ${wp(CH('S03', 6, '加') + .2, .7)} style="font-size:98px;font-style:italic">Kelly–Frye</div>
      <div class="row" style="gap:16px;margin:18px 0 14px"><svg width="54" height="54" viewBox="0 0 24 24" fill="none" stroke="#8E2B2B" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" data-fx="pop" ${at(CH('S03', 6, '與'))}>${window.ICONS['arrow-left-right']}</svg></div>
      <div data-fx="rise" ${at(CH('S03', 6, '刑'))}><div class="sm" style="font-weight:800">我國</div><div class="h1 wine" style="font-size:94px"><span ${ul(CH('S03', 6, '十') - .1, .5)}>刑法第 <span style="font-family:var(--num)">19</span> 條</span></div></div>` });

  /* ================= S04 route map (its own slide) → Rutgers (speaker right → type left) ================= */
  const M = window.MAP, mx = 380, my = 168, ms = 1.19;
  const sb = [mx + M.pts.sb[0] * ms, my + M.pts.sb[1] * ms], cd = [mx + M.pts.camden[0] * ms, my + M.pts.camden[1] * ms];
  const ctrl = [(sb[0] + cd[0]) / 2, Math.min(sb[1], cd[1]) - 300];
  const MS = window.G.SLIDES.find(s => s.id === 'slide:map');
  const tArc = Math.max(MS.t0 + .55, CH('S04', 0, '不') - .1);
  window.G.slide('slide:map', `
      <div class="abs tb dark" style="left:128px;top:118px">${K('ROUTE', '單一國家連續執行')}
        <div class="h1" style="font-size:84px;margin-top:20px">美西 <span style="color:var(--gold2);font-family:var(--num)">→</span> 美東</div>
        <div class="bd" style="margin-top:14px">見學合計 <span style="font:700 40px var(--num);color:var(--gold2)">208</span> 天</div></div>
      <svg class="abs" style="left:0;top:0;overflow:visible" width="1920" height="1080">
        <g transform="translate(${mx},${my}) scale(${ms})"><path d="${M.nation}" fill="rgba(255,255,255,.035)" stroke="rgba(230,204,156,.5)" stroke-width="1.6"/>
          <path d="${M.mesh}" fill="none" stroke="rgba(255,255,255,.09)" stroke-width=".9"/></g>
        <path id="arc" d="M${sb[0]} ${sb[1]} Q${ctrl[0]} ${ctrl[1]} ${cd[0]} ${cd[1]}" fill="none" stroke="#E6CC9C" stroke-width="3.6" stroke-linecap="round"/>
        <circle id="dotm" r="9" fill="#FBF7EF"/>
        <circle cx="${sb[0]}" cy="${sb[1]}" r="12" fill="#E6CC9C"/><circle class="p1" cx="${sb[0]}" cy="${sb[1]}" r="20" fill="none" stroke="#E6CC9C" stroke-width="3"/>
        <g id="pin2"><circle cx="${cd[0]}" cy="${cd[1]}" r="12" fill="#F0A79B"/><circle class="p2" cx="${cd[0]}" cy="${cd[1]}" r="20" fill="none" stroke="#F0A79B" stroke-width="3"/></g>
      </svg>
      <div class="abs tb dark" style="left:${sb[0] - 30}px;top:${sb[1] + 32}px"><div class="lat" style="font-size:38px">UC Santa Barbara</div><div class="bd" style="font-size:28px;margin-top:6px">美西 · <span style="font-family:var(--num);color:var(--gold2)">101</span> 天</div></div>
      <div class="abs tb dark" id="lab2" style="left:${cd[0] - 300}px;top:${cd[1] + 36}px;width:360px;text-align:right"><div class="lat" style="font-size:38px">Rutgers Law</div><div class="bd" style="font-size:28px;margin-top:6px">美東 · <span style="font-family:var(--num);color:#F3B7AC">107</span> 天</div></div>
      <div class="abs tb dark" style="left:${ctrl[0] - 330}px;top:${ctrl[1] + 46}px;width:840px;display:flex;justify-content:center;gap:56px;text-shadow:0 0 12px rgba(8,28,22,.95),0 0 3px rgba(8,28,22,.9)">
        <div class="h3" id="m1" style="font-size:40px;color:var(--gold2)">12/21 不離境</div>
        <div class="h3" id="m2" style="font-size:40px">J-1 同類別轉換</div></div>
      <div class="abs tb dark" id="m3" style="left:${ctrl[0] - 330}px;top:${ctrl[1] + 104}px;width:840px;text-align:center;font:600 25px/1.3 var(--label);letter-spacing:.08em;color:rgba(245,240,230,.84);text-shadow:0 0 12px rgba(8,28,22,.95),0 0 3px rgba(8,28,22,.9)">22 CFR 62.42　·　美國單一國家連續 <span style="font:700 30px var(--num);color:var(--gold2)">211</span> 天</div>`, 'map', (el, t) => {
      const arc = el.querySelector('#arc'); const Lr = arc.getTotalLength(); const pr = E.inOutCubic(prog(t, tArc, 2.2));
      arc.style.strokeDasharray = `${Lr} ${Lr}`; arc.style.strokeDashoffset = (Lr * (1 - pr)).toFixed(2);
      const pt = arc.getPointAtLength(Lr * pr); const dm = el.querySelector('#dotm'); dm.setAttribute('cx', pt.x); dm.setAttribute('cy', pt.y); dm.style.opacity = pr > 0 && pr < 1 ? 1 : 0;
      const t2 = Math.max(tArc + 1.2, CH('S04', 1, '轉') - .2);
      for (const [cls, t0] of [['.p1', MS.t0], ['.p2', t2]]) { const c = el.querySelector(cls); const ph = ((t - t0) % 1.4 + 1.4) % 1.4 / 1.4; c.setAttribute('r', 12 + ph * 26); c.style.opacity = t > t0 ? (1 - ph) * .9 : 0; }
      const pop = (id, t0) => { const k = E.outQuint(prog(t, t0, .55)); const e = el.querySelector(id); e.style.opacity = k; e.style.transform = `translateY(${((1 - k) * 16).toFixed(2)}px)`; };
      pop('#pin2', t2); pop('#lab2', t2 + .1); pop('#m1', Math.max(MS.t0 + .4, CH('S04', 0, '不') - .05)); pop('#m2', Math.max(MS.t0 + .9, U('S04', 1)[0]));
      pop('#m3', Math.max(MS.t0 + 1.3, U('S04', 1)[0] + .45));
    });
  tb({ shot: 'S04', tin: U('S04', 2)[0] + .05, tout: U('S04', 4)[0] - .12, x: 104, y: 250, w: 800, enter: 'wipe',
    html: `${K('EAST COAST', '美東見學站')}${G(24)}
      <div class="lat" ${wp(U('S04', 3)[0] - .2, .6)} style="font-size:68px">Rutgers Law School</div>
      <div class="h2" data-fx="rise" ${at(U('S04', 3)[0])} style="margin-top:10px">羅格斯大學法學院</div>${G(28)}
      ${OK('已具致青年署正式邀請函', CH('S04', 2, '邀'))}` });
  const rutIn = CH('S04', 2, '邀') - .25;
  photo({ shot: 'S04', src: 'rutgers', tin: rutIn, tout: CH('S04', 4, '後') + .1, x: 1452, y: 100, w: 430, h: 374, frame: true, capRight: true,
    tag: 'ATTACHMENT', cap: 'Rutgers Law 正式邀請函', focus: { x: 22, y: 30, s: 1.22, at: rutIn + 1.0, dur: 1.0 },
    marks: [{ x: 6, y: 23, w: 32, h: 11, at: rutIn + .9, label: '致教育部青年發展署正式函', lx: 6, ly: 36 }] });
  tb({ shot: 'S04', tin: U('S04', 4)[0] - .1, tout: U('S04', 5)[0] - .1, x: 104, y: 240, w: 800, enter: 'left',
    html: `${K('ADVISOR · RUTGERS', '指導')}${G(24)}
      <div class="lat" ${wp(U('S04', 4)[0] + .1, .6)} style="font-size:48px">Prof. Dennis M. Patterson</div>
      <div class="bd" data-d=".3" style="margin-top:10px">法學暨法哲學講座教授</div>${G(26)}
      <div class="row" data-fx="rise" ${at(CH('S04', 4, '天') - .95)} style="align-items:baseline;gap:14px"><div class="big" data-count="107" ${at(CH('S04', 4, '天') - .95)} data-dur="1.0">0</div><div class="h2">天</div></div>
      <div class="sm" style="font-family:var(--num);font-size:28px;margin-top:10px">2027/12/21 – 2028/04/05</div>` });
  tb({ shot: 'S04', tin: U('S04', 5)[0] - .1, tout: END('S04'), x: 104, y: 230, w: 800,
    html: `${K('FOCUS', '聚焦')}${G(24)}
      <div class="h1" ${wp(U('S04', 5)[0] + .05, .7)} style="font-size:92px">心神喪失判例</div>
      <div class="en" style="margin-top:8px">Legal Insanity</div>${G(34)}
      <div data-fx="rise" ${at(U('S04', 6)[0])}><div class="sm" style="font-weight:800">對照</div>
        <div class="h2 wine" style="font-size:64px"><span ${mk(CH('S04', 6, '最'), .55)}>紐澤西最新證據標準</span></div>
        <div class="sm" style="font:italic 600 28px var(--num);margin-top:8px">State v. Olenowski (2023)</div></div>` });

  /* ================= S05a 行前 → 抵美 (speaker LEFT → type right zone) ================= */
  const st = (n, label, sub, t, note) => `<div class="it" data-act="${t.toFixed(3)}" style="margin-top:30px;opacity:calc(.42 + .58 * var(--act,0))">
      <div class="ix" style="font-size:46px">${n}</div><div><div class="h2" style="font-size:60px">${label}</div>${sub ? `<div class="sm" style="margin-top:6px">${sub}</div>` : ''}${note ? `<div class="sm wine" style="margin-top:2px;font-weight:800">${note}</div>` : ''}</div></div>`;
  tb({ shot: 'S05a', tin: U('S05', 0)[0] - .1, tout: U('S05', 2)[0] - .1, x: 1110, y: 190, w: 760, enter: 'right',
    html: `${K('PRE-DEPARTURE', '行前準備')}
      ${st('01', '結案國科會計畫', '', U('S05', 0)[0] + .1)}
      ${st('02', '預讀專書', '', U('S05', 1)[0])}
      ${st('03', '自費赴西班牙', '奠基歐陸視角', CH('S05', 1, '自'), '（全額自費・不請領本案經費）')}` });
  tb({ shot: 'S05a', tin: U('S05', 2)[0] - .05, tout: END('S05a'), x: 1134, y: 180, w: 740, enter: 'wipe',
    html: `${K('IN THE U.S.', '抵美執行')}${G(24)}
      <div class="h3" style="font-size:52px"><span data-fx="rise" ${at(CH('S05', 2, '定'))}>定期指導</span>　<span data-fx="rise" ${at(CH('S05', 2, '旁'))}>·　旁聽</span></div>${G(18)}
      <div class="row" data-fx="rise" ${at(U('S05', 3)[0])} style="align-items:baseline;gap:12px">
        <div class="big" style="font-size:120px">≥</div><div class="big" data-count="30" ${at(U('S05', 3)[0] + .15)} data-dur="1.0">0</div><div class="h2">場</div></div>
      <div class="h2" data-fx="rise" ${at(CH('S05', 3, '學'))} style="margin-top:6px"><span ${ul(CH('S05', 3, '學') + .1)}>學術活動</span></div>${G(30)}
      <div class="bd" data-fx="rise" ${at(U('S05', 4)[0])}>＋ 另依規完成 <span class="wine" style="font:900 40px var(--num)">14</span> 次業師輔導</div>
      <div class="sm" data-fx="rise" ${at(CH('S05', 4, '不'))} style="margin-top:4px">（不重複計入學術活動場次）</div>` });

  /* ================= S05b 研究方法 (speaker right → numbered list left) ================= */
  const mt = (n, big, sub, t) => `<div class="it" data-fx="rise" ${at(t)} style="margin-top:38px"><div class="ix" style="font-size:46px">${n}</div>
      <div><div class="h2" style="font-size:60px">${big}</div>${sub ? `<div class="sm" style="margin-top:6px">${sub}</div>` : ''}</div></div>`;
  tb({ shot: 'S05b', tin: U('S05', 5)[0] - .1, tout: END('S05b'), x: 96, y: 190, w: 860, enter: 'left',
    html: `${K('METHODS', '研究方法')}
      ${mt('01', '兩校圖書館 ＋ 公開判決', '檢索案例', U('S05', 5)[0])}
      ${mt('02', '訪談 <span class="wine" style="font-family:var(--num)">6</span> 位專家', '', U('S05', 6)[0])}
      ${mt('03', '完成 <span class="wine" style="font-family:var(--num)">2</span> 篇初稿', '', CH('S05', 6, '完'))}` });

  /* ================= S06a 見學重在雙向交流 (zoom accent #2, speaker centre, type split around her) ================= */
  const s6 = SH('S06a');
  hero({ shot: 'S06a', tin: CH('S06', 0, '雙') - .15, tout: U('S06', 1)[0] + .9, ref: CH('S06', 0, '雙') - .15,
    // revision 5: still behind her, but with a wider gap either side of her head (her hair used to graze 「向」 and 「交」)
    items: [{ text: '雙向', x: 700, y: 96, size: 176, align: 'right', stagger: .09, outDir: -1 },
            { text: '交流', x: 1210, y: 96, size: 176, align: 'left', tin: CH('S06', 0, '交') - .15, stagger: .09, outDir: 1 }],
    kicker: { html: '見學重在', x: 690, y: 50, align: 'right', tin: s6.c0 + .1, tout: U('S06', 1)[0] + .9 } });
  tb({ shot: 'S06a', tin: CH('S06', 1, '西') - .15, tout: END('S06a'), x: 96, y: 430, w: 600, enter: 'left',
    html: `${K('WEST', '美西')}${G(14)}<div class="lat" style="font-size:110px">UCSB</div><div class="bd" style="margin-top:8px">全英文簡報 <span class="wine" style="font:900 40px var(--num)">×1</span></div>` });
  tb({ shot: 'S06a', tin: CH('S06', 1, '東') - .15, tout: END('S06a'), x: 1224, y: 430, w: 600, enter: 'right', right: true,
    html: `<div style="display:flex;justify-content:flex-end">${K('EAST', '美東')}</div>${G(14)}<div class="lat" style="font-size:110px">Rutgers</div><div class="bd" style="margin-top:8px">全英文簡報 <span class="wine" style="font:900 40px var(--num)">×1</span></div>` });

  /* ================= S06b 分享臺灣 → 整合 (speaker right → type left) ================= */
  const sh = (n, label, t) => `<div class="it" data-fx="rise" ${at(t)} style="margin-top:26px"><div class="ix" style="font-size:40px">${n}</div><div class="h2" style="font-size:56px">${label}</div></div>`;
  tb({ shot: 'S06b', tin: U('S06', 2)[0] - .05, tout: U('S06', 4)[0] - .12, x: 96, y: 250, w: 700, enter: 'left',
    html: `${K('SHARE', '分享臺灣')}
      ${sh('01', '國民法官新制', CH('S06', 2, '國'))}${sh('02', '精神鑑定課題', CH('S06', 2, '精'))}${sh('03', '個人研究成果', U('S06', 3)[0] + .05)}` });
  photo({ shot: 'S06b', src: 'podium', tin: U('S06', 2)[0] + .25, tout: U('S06', 4)[0] - .12, x: 1474, y: 150, w: 360, h: 436, capRight: true, tag: 'PLATE', cap: '專題演講' });
  const vIn = U('S06', 4)[0] - .1, v1 = Math.max(CH('S06', 4, '科') - .8, vIn + .15), v2 = Math.max(CH('S06', 4, '法') - .8, v1 + .3), v3 = Math.max(CH('S06', 4, '視') - .8, v2 + .3);
  tb({ shot: 'S06b', tin: vIn, tout: END('S06b'), x: 96, y: 230, w: 700, enter: 'scale', dout: .25,
    html: `${K('INTEGRATE', '整合')}
      <svg viewBox="0 0 520 330" width="620" height="394" style="margin-top:14px;overflow:visible">
        <g data-fx="pop" ${at(v1)}><circle cx="190" cy="165" r="132" fill="rgba(22,53,44,.07)" stroke="#16352C" stroke-width="4"/>
          <text x="126" y="180" font-family="Noto Serif CJK TC" font-weight="900" font-size="46" fill="#16352C" text-anchor="middle">科學端</text></g>
        <g data-fx="pop" ${at(v2)}><circle cx="330" cy="165" r="132" fill="rgba(142,43,43,.07)" stroke="#8E2B2B" stroke-width="4"/>
          <text x="396" y="180" font-family="Noto Serif CJK TC" font-weight="900" font-size="46" fill="#8E2B2B" text-anchor="middle">法哲學</text></g>
        <g data-fx="pop" ${at(v3)}><text x="260" y="152" font-family="Noto Sans CJK TC" font-weight="900" font-size="28" fill="#16352C" text-anchor="middle" letter-spacing="4">整合</text>
          <text x="260" y="192" font-family="Noto Sans CJK TC" font-weight="900" font-size="28" fill="#16352C" text-anchor="middle" letter-spacing="4">視角</text></g>
      </svg>
      <div class="bd" data-fx="rise" ${at(v2 + .25)} style="margin-top:6px;margin-left:24px">建構<span class="wine">五層次</span>神經法學架構</div>` });

  /* ================= S07b 手冊 (speaker right → type left) ================= */
  tb({ shot: 'S07b', tin: SH('S07b').c0 + .05, tout: END('S07b'), x: 104, y: 190, w: 820,
    html: `${K('OPEN ACCESS', '返國成果 01')}
      <div class="row" style="gap:40px;margin-top:30px;align-items:center">
        <div data-fx="pop" data-d=".12" style="flex:none;width:200px;height:268px;position:relative;
          background:linear-gradient(135deg,#21503F,#0F271F);box-shadow:-10px 0 0 -2px #0B1F19 inset,16px 24px 40px -14px rgba(0,0,0,.55);transform:perspective(900px) rotateY(-14deg)">
          <div style="position:absolute;left:28px;right:18px;top:30px;font:800 22px/1.4 var(--serif);color:#E6CC9C;letter-spacing:.1em">法庭腦科學<br>與精神鑑定<br>識讀手冊</div>
          <div style="position:absolute;left:28px;bottom:28px;font:600 13px var(--label);letter-spacing:.3em;color:rgba(230,204,156,.7)">NEUROLAW GUIDE</div></div>
        <div><div class="h2" data-fx="rise" ${at(Math.max(SH('S07b').c0 + .2, U('S07', 1)[0]))} style="font-size:52px;line-height:1.28">《法庭腦科學與<br>精神鑑定識讀手冊》</div>${G(24)}
          <div data-fx="rise" ${at(SH('S07b').c0 + .45)}><div class="ok">${icon('circle-check')}<span ${mk(SH('S07b').c0 + .6, .5)}>製作並免費公開</span></div></div></div>
      </div>` });

  /* ================= S07c 八場 · 480 人 (close-up, speaker centre → numbers either side) ================= */
  tb({ shot: 'S07c', tin: U('S07', 2)[0] - .1, tout: END('S07c'), x: 90, y: 300, w: 560,
    html: `${K('OUTREACH', '返國成果 02')}${G(20)}
      <div class="row" data-fx="rise" ${at(CH('S07', 2, '八') - .3)} style="align-items:baseline;gap:14px"><div class="big" style="font-size:200px" data-count="8" ${at(CH('S07', 2, '八') - .3)} data-dur=".7">0</div><div class="h2">場</div></div>
      <div class="bd" data-fx="rise" ${at(CH('S07', 2, '演'))}>演講</div>
      <div class="bd" data-fx="rise" ${at(CH('S07', 2, '模'))}><span ${mk(CH('S07', 2, '模') + .1, .6)}>模擬國民法官工作坊</span></div>` });
  tb({ shot: 'S07c', tin: U('S07', 3)[0] - .1, tout: END('S07c'), x: 1300, y: 300, w: 560, right: true, enter: 'right',
    html: `<div style="display:flex;justify-content:flex-end">${K('REACH', '觸及')}</div>${G(20)}
      <div class="row" data-fx="rise" ${at(U('S07', 3)[0])} style="align-items:baseline;gap:10px;justify-content:flex-end"><div class="big" style="font-size:110px">≥</div><div class="big" style="font-size:200px" data-count="480" ${at(U('S07', 3)[0] - .05)} data-dur=".6">0</div></div>
      <div class="h2" style="font-size:56px">人</div>` });

  /* ================= S07d 論文發表 → 主動交流 (speaker right → type left) ================= */
  const pub = (big, unit, label, t) => `<div class="it" data-fx="rise" ${at(t)} style="margin-top:22px;align-items:baseline"><div class="big" style="font-size:118px;min-width:250px;text-align:right">${big}</div>
      <div class="h2" style="font-size:52px">${unit}</div><div class="h3" style="font-size:48px;margin-left:10px">${label}</div></div>`;
  tb({ shot: 'S07d', tin: U('S07', 4)[0] - .1, tout: U('S07', 6)[0] - .1, x: 60, y: 200, w: 900, enter: 'wipe',
    html: `<div style="padding-left:44px">${K('PUBLICATIONS', '返國成果 03')}</div>
      ${pub('2', '篇', '深度專文', CH('S07', 4, '兩'))}${pub('中英', '文', '論文', CH('S07', 4, '中'))}${pub('3', '場', '研討會發表', U('S07', 5)[0])}` });
  photo({ shot: 'S07d', src: 'badge', tin: U('S07', 4)[0] + .3, tout: U('S07', 6)[0] - .1, x: 1478, y: 190, w: 390, h: 386, capRight: true, tag: 'PLATE', cap: '司法心理學研討會發表' });
  tb({ shot: 'S07d', tin: U('S07', 6)[0] - .1, tout: END('S07d'), x: 104, y: 330, w: 820,
    html: `${K('DIALOGUE', '主動交流')}${G(26)}
      <div class="h1" style="font-size:98px"><span data-fx="rise" ${at(CH('S07', 6, '司'))}>司法</span> <span class="wine" style="font-family:var(--num)" data-fx="pop" ${at(CH('S07', 6, '醫') - .1)}>⇄</span> <span data-fx="rise" ${at(CH('S07', 6, '醫'))}>醫療</span></div>
      <div class="h2" data-fx="rise" ${at(CH('S07', 6, '機'))} style="margin-top:8px"><span ${ul(CH('S07', 6, '機') + .1)}>機構交流</span></div>` });

  /* ================= S08a J-1 → 經費 (speaker right → type left) ================= */
  tb({ shot: 'S08a', tin: U('S08', 0)[0] - .05, tout: U('S08', 2)[0] - .1, x: 96, y: 170, w: 860,
    html: `${K('J-1 VISA', '簽證規定')}${G(22)}
      <div class="h2" ${wp(CH('S08', 0, '訪'), .7)} style="font-size:64px">訪問學校分別規定</div>${G(34)}
      <div class="row" style="gap:56px;align-items:flex-end">
        <div data-fx="rise" ${at(CH('S08', 1, '五'))}><div class="lat" style="font-size:46px">UCSB</div>
          <div class="big" style="font-size:168px;margin-top:10px"><span data-count="51" ${at(CH('S08', 1, '五'))} data-dur="1.0">0</span><span style="font-size:96px">%</span></div></div>
        <div data-fx="rise" ${at(CH('S08', 1, '七'))}><div class="lat" style="font-size:46px">Rutgers</div>
          <div class="big" style="font-size:168px;margin-top:10px"><span data-count="75" ${at(CH('S08', 1, '七'))} data-dur="1.0">0</span><span style="font-size:96px">%</span></div></div>
      </div>${G(30)}
      <div class="h2" data-fx="rise" ${at(CH('S08', 1, '以'))} style="font-size:64px"><span ${mk(CH('S08', 1, '非'), .6)}>以上非個人政府獎助</span></div>` });
  tb({ shot: 'S08a', tin: U('S08', 2)[0] - .05, tout: END('S08a'), x: 96, y: 214, w: 860, enter: 'wipe', dout: .12,
    html: `${K('BUDGET', '經費編列')}${G(24)}
      <div class="h2" ${wp(U('S08', 2)[0] + .05, .6)} style="font-size:60px">依日支與實查報價編列</div>${G(28)}
      <div class="bd" data-fx="rise" ${at(U('S08', 3)[0] - .15)}>單日海外約</div>
      <div class="row" data-fx="rise" ${at(U('S08', 3)[0] - .15)} style="align-items:baseline;gap:14px;margin-top:2px">
        <div class="lat wine" style="font-size:62px">NT$</div><div class="big" style="font-size:158px" data-count="4400" data-sep="1" ${at(U('S08', 3)[0])} data-dur="1.0">0</div></div>${G(16)}
      <div class="bd" data-fx="rise" ${at(U('S08', 3)[0] + .25)} style="font-size:28px">全案申請 <span class="wine" style="font:800 32px var(--num)">NT$961,576</span>（佔上限 48.1%）</div>
      <div class="bd" data-fx="rise" ${at(U('S08', 3)[0] + .5)} style="font-size:28px;margin-top:4px">國內推播僅佔海外 <span class="wine" style="font:800 32px var(--num)">3.86%</span>（遠低於 10% 上限）</div>` });

  /* ================= S08b 圓夢基金 → 法律 × 腦科學 (close-up, speaker centre) =================
     revision 5: hero type stays BEHIND her (back layer, re-occluded by the person matte) but now sits in the clean area
     to her left, stacked and left-aligned, so no character ever falls under her hair or shoulders. */
  hero({ shot: 'S08b', tin: CH('S08', 4, '跨') - .15, tout: U('S08', 5)[0] + .05,
    items: [{ text: '跨出', x: 100, y: 250, size: 148, align: 'left', stagger: .08 },
            { text: '這一步', x: 100, y: 410, size: 148, align: 'left', tin: CH('S08', 4, '這') - .12, stagger: .08 }],
    kicker: { html: '圓夢基金　正是關鍵', x: 104, y: 196, align: 'left', tin: U('S08', 4)[0] + .2 } });
  hero({ shot: 'S08b', tin: CH('S08', 5, '法') - .15, tout: END('S08b'),
    items: [{ text: '法律 ×', x: 100, y: 250, size: 148, align: 'left', stagger: .07 },
            { text: '腦科學', x: 100, y: 410, size: 148, align: 'left', tin: CH('S08', 5, '腦') - .12, stagger: .07 }],
    kicker: { html: '連結兩個世界的實踐者', x: 104, y: 196, align: 'left', tin: U('S08', 5)[0] + .1 } });

  /* ================= S08c 帶回我國 → 謝謝委員 (speaker right → type left) ================= */
  tb({ shot: 'S08c', tin: U('S08', 6)[0] - .02, tout: END('S08c'), x: 96, y: 236, w: 760, enter: 'left', dout: .1,
    html: `${K('BACK HOME', '帶回我國')}${G(24)}<div class="h1" ${wp(CH('S08', 6, '神') - .05, .7)} style="font-size:104px">神經法學</div>
      <div class="h1 wine" data-fx="rise" ${at(CH('S08', 6, '帶') - .3)} style="font-size:104px"><span ${mk(CH('S08', 6, '精'), .45)}>帶回我國精進</span></div>${G(26)}
      <div class="path">${['雙學位', '科法碩士＋律師', '海外神經科學博士', '臺灣實務深耕'].map((x, i) =>
        (i ? `<i data-fx="rise" ${at(CH('S08', 6, '帶') - .12 + i * .16 - .06)}>→</i>` : '') + `<span data-fx="rise" ${at(CH('S08', 6, '帶') - .12 + i * .16)}>${x}</span>`).join('')}</div>` });
  /* sign-off name now lives on the end card: the picture cuts to it as she says 「員」 */
})();
