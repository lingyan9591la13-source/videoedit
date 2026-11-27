/* All content beats — v2: big editorial typography set directly on the footage (no cards, no glass).
   Times come from the speech alignment (U = caption unit [t0,t1], CH = time of a spoken character). */
(function () {
  const { beat, hero, icon, U, CH } = window.G;
  const P = window.TL.pieces;
  const at = (t) => `data-at="${t.toFixed(3)}"`;
  const K = (en, tc) => `<div class="k"><span>${en}</span><span class="dot"></span><span class="tc">${tc}</span></div>`;
  const OK = (txt, t) => `<div class="ok" data-fx="rise" ${at(t)}>${icon('circle-check')}${txt}</div>`;
  const G = (h = 26) => `<div style="height:${h}px"></div>`;
  // typographic block on the wall (left or right zone)
  const tb = (o) => beat({ tin: o.tin, tout: o.tout, x: o.x, y: o.y, w: o.w, cls: `tb ${o.dark ? 'dark' : 'wall'}`, enter: o.enter || 'rise', din: .7, dout: .45,
    html: o.html, style: o.right ? 'text-align:right' : '' });

  /* ================= INTRO (world-anchored to the push-in) ================= */
  hero({
    tin: .35, tout: 3.15, dout: .62, ref: 0, drift: .015,
    items: [
      { text: '讓腦科學', x: 830, y: 176, size: 150, align: 'right', tin: .42, stagger: .075, outDir: -1 },
      { text: '走進法庭', x: 1090, y: 176, size: 150, align: 'left', tin: .70, stagger: .075, outDir: 1 },
      { text: '跨國見學神經法學的理論與實務', x: 1150, y: 356, size: 32, align: 'left', tin: 1.10, stagger: .018, cdur: .7,
        css: 'font-weight:700;letter-spacing:.22em;color:#24443A;text-shadow:none' },
    ],
    kicker: { html: '<span style="font-size:24px;letter-spacing:.28em">116 年青年百億海外圓夢基金　·　築夢工場組</span>', x: 812, y: 128, align: 'right', tin: .30, tout: 3.15 },
  });

  /* ================= S01 破題定位 (speaker right at x≈1050 → type in left zone) ================= */
  tb({ tin: U('S01', 1)[0] + .1, tout: U('S01', 2)[0] - .08, x: 104, y: 300, w: 760,
    html: `${K('APPLICANT', '申請人')}${G(22)}
      <div class="h1" style="font-size:132px;letter-spacing:.1em">孔令妍</div>
      <div class="en" data-d=".2" style="margin-top:10px">Ling-Yen Kung</div>${G(26)}
      <div class="bd" data-d=".32">國立陽明交通大學</div><div class="bd" data-d=".4">百川學士學位學程　<span class="wine">大三</span></div>` });
  tb({ tin: U('S01', 2)[0] - .05, tout: 11.35, x: 104, y: 250, w: 780,
    html: `${K('MAJORS', '主修 × 雙主修')}${G(30)}
      <div data-fx="rise" ${at(CH('S01', 2, '法'))}><div class="sm wine" style="font-weight:800">主修</div><div class="h2" style="font-size:78px">法律</div></div>${G(28)}
      <div data-fx="rise" ${at(CH('S01', 2, '雙'))}><div class="sm wine" style="font-weight:800">雙主修　·　校自學學士</div>
        <div class="h2" data-fx="rise" ${at(U('S01', 3)[0])} style="font-size:58px;line-height:1.2">神經精神醫學與<br>應用醫學科學</div></div>` });
  tb({ tin: U('S01', 4)[0] - .15, tout: 14.95, x: 104, y: 300, w: 780,
    html: `${K('CURATION', '高三策展')}${G(26)}
      <div class="h1" style="font-size:80px">《八尺門的辯護人》</div>${G(20)}
      <div class="bd" data-d=".2">社會議題展</div>
      <div class="h3 wine" data-fx="rise" ${at(U('S01', 5)[0])} style="font-size:54px">精神鑑定展區</div>${G(14)}
      <div class="sm" data-fx="rise" ${at(U('S01', 5)[0] + .3)}>2024　·　高雄市立圖書館</div>` });
  tb({ tin: U('S01', 6)[0] - .1, tout: 18.45, x: 104, y: 270, w: 780,
    html: `${K('THE TURNING POINT', '我看見')}${G(26)}
      <div class="h1" style="font-size:112px">一份報告</div>
      <div class="row" style="gap:18px;margin:16px 0 10px 6px">
        <svg width="70" height="80" viewBox="0 0 70 80" style="overflow:visible"><path data-draw ${at(CH('S01', 6, '足'))} data-dur=".5" d="M24 4 V68 M8 52 L24 70 L40 52" stroke="#8E2B2B" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>
        <div class="bd" data-fx="rise" ${at(CH('S01', 6, '足'))}>足以</div></div>
      <div class="h1 wine" data-fx="rise" ${at(CH('S01', 6, '牽'))} style="font-size:112px">牽動刑責</div>` });
  tb({ tin: U('S01', 7)[0] - .1, tout: 20.25, x: 104, y: 380, w: 780, enter: 'left',
    html: `${K('CITIZEN JUDGES', '制度上路後')}${G(24)}<div class="h1" style="font-size:96px">國民法官制度</div>` });
  hero({ tin: CH('S01', 8, '科') - .12, tout: 23.12, items: [{ text: '科學轉譯者', x: 905, y: 214, size: 150, align: 'right', stagger: .08 }],
    kicker: { html: '法庭正缺一位<div class="en" style="margin-top:12px">THE MISSING TRANSLATOR</div>', x: 140, y: 140, tin: U('S01', 8)[0] - .05, tout: 23.12 } });

  /* ================= S02 實績根基 (speaker right x≈1180 → numbered list left) ================= */
  const S2out = 39.95;
  tb({ tin: U('S02', 0)[0] - .05, tout: S2out, x: 96, y: 150, w: 860,
    html: `${K('TRACK RECORD', '實績根基')}${G(34)}
      <div class="it" data-fx="rise" ${at(U('S02', 0)[0])}><div class="ix">01</div><div>
        <div class="h3" style="font-size:50px">國科會計畫</div>
        <div class="bd" data-fx="rise" ${at(U('S02', 1)[0])}>解離性身分障礙刑事被告量刑研究</div>
        <div data-fx="rise" ${at(CH('S02', 2, '通'))} style="margin-top:6px"><div class="ok" style="font-size:32px">${icon('circle-check')}IRB 審查通過</div></div></div></div>${G(30)}
      <div class="it" data-fx="rise" ${at(U('S02', 3)[0])}><div class="ix">02</div><div>
        <div class="h3" style="font-size:50px">司法心理學研討會</div>
        <div class="bd" data-fx="rise" ${at(CH('S02', 3, '優'))}><span class="wine" style="font-weight:900">優等</span><span data-fx="rise" ${at(CH('S02', 3, '佳'))}>　·　<span class="wine" style="font-weight:900">佳作</span></span></div></div></div>${G(30)}
      <div class="it" data-fx="rise" ${at(U('S02', 4)[0])}><div class="ix">03</div><div>
        <div class="h3" style="font-size:46px">高雄市心理健康促進</div><div class="h3" style="font-size:46px">與自殺防治委員</div></div></div>${G(30)}
      <div class="it" data-fx="rise" ${at(U('S02', 5)[0])}><div class="ix">04</div><div class="row" style="align-items:baseline;gap:14px">
        <div class="h3" style="font-size:50px">講課逾</div><div class="big" style="font-size:96px" data-count="20" ${at(U('S02', 5)[0] + .1)} data-dur="1.0">0</div><div class="h3" style="font-size:50px">場</div></div></div>` });
  tb({ tin: U('S02', 6)[0] - .05, tout: 44.35, x: 96, y: 300, w: 860,
    html: `${K('NEXT STEP', '期盼')}${G(26)}
      <div class="h1" style="font-size:128px;letter-spacing:.06em">赴美第一線</div>${G(30)}
      <div class="bd" data-fx="rise" ${at(U('S02', 7)[0])}>補足</div>
      <div class="row" style="gap:30px;margin-top:4px"><div class="h2 wine" data-fx="rise" ${at(CH('S02', 7, '比'))}>比較視野</div>
        <div class="h2 wine" data-fx="rise" ${at(CH('S02', 7, '轉'))}>轉譯力</div></div>` });

  /* ================= S03 美西 UCSB (speaker left x≈720 → type in right zone) ================= */
  hero({ tin: CH('S03', 1, '見') - .2, tout: 55.85, drift: .012,
    items: [{ num: 208, suffix: '天', x: 900, y: 208, size: 360, align: 'left', countDur: 1.3, stagger: .1 }],
    kicker: { html: '訪問研究與見學<div class="en" style="margin-top:12px">VISITING RESEARCH · SINGLE COUNTRY</div>', x: 1010, y: 524, tin: CH('S03', 1, '見') + .2, tout: 55.85 } });
  tb({ tin: 45.78, tout: 55.85, x: 1130, y: 640, w: 760,
    html: `<div class="row" style="gap:26px;align-items:center">
        <div class="lat" style="font-size:60px">2027<span class="wine">.09</span></div>
        <svg width="120" height="30" viewBox="0 0 120 30" style="overflow:visible"><path data-draw ${at(46.2)} data-dur="1.2" d="M4 15 H110 M98 5 L112 15 L98 25" stroke="#8E2B2B" stroke-width="4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>
        <div class="lat" data-fx="rise" ${at(CH('S03', 0, '至'))} style="font-size:60px">2028<span class="wine">.04</span></div></div>${G(26)}
      <div class="row" style="gap:40px">${OK('保留學籍', CH('S03', 2, '保'))}${OK('線上完成專題', CH('S03', 2, '線'))}</div>` });
  tb({ tin: U('S03', 3)[0] - .12, tout: 60.75, x: 1010, y: 190, w: 840,
    html: `${K('WEST COAST', '美西見學站')}${G(22)}
      <div class="row" style="align-items:baseline;gap:14px"><div class="big" data-count="101" ${at(CH('S03', 3, '天') - .7)} data-dur="1.0">0</div><div class="h2">天</div>
        <div class="sm" style="margin-left:14px;font-family:var(--num);font-size:28px">2027/09/11 – 12/20</div></div>${G(18)}
      <div data-fx="rise" ${at(U('S03', 4)[0])}><div class="lat" style="font-size:72px">UC Santa Barbara</div>
        <div class="h3" style="font-size:52px;margin-top:6px">加州大學聖塔芭芭拉分校</div></div>${G(20)}
      ${OK('已確認接待', CH('S03', 3, '確'))}` });
  tb({ tin: U('S03', 5)[0] - .1, tout: 64.0, x: 1010, y: 250, w: 840,
    html: `${K('ADVISOR · UCSB', '跟隨')}${G(24)}
      <div class="lat" style="font-size:68px">Prof. Adina L. Roskies</div>
      <div class="bd" data-d=".2" style="margin-top:10px">哲學暨心理與腦科學系　特聘教授</div>${G(30)}
      <div class="sm wine" data-fx="rise" ${at(CH('S03', 5, '研'))} style="font-weight:800">研究</div>
      <div class="h1 wine" data-fx="rise" ${at(CH('S03', 5, '腦'))} style="font-size:92px">腦影像界線</div>` });
  tb({ tin: U('S03', 6)[0] - .1, tout: 67.72, x: 1010, y: 230, w: 840,
    html: `${K('COMPARE', '對比')}${G(26)}
      <div class="sm" style="font-weight:800">加州</div><div class="lat" style="font-size:96px;font-style:italic">Kelly–Frye</div>
      <div class="row" style="gap:16px;margin:18px 0 14px"><svg width="54" height="54" viewBox="0 0 24 24" fill="none" stroke="#8E2B2B" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" data-fx="pop" ${at(CH('S03', 6, '與'))}>${window.ICONS['arrow-left-right']}</svg></div>
      <div data-fx="rise" ${at(CH('S03', 6, '刑'))}><div class="sm" style="font-weight:800">我國</div><div class="h1 wine" style="font-size:92px">刑法第 <span style="font-family:var(--num)">19</span> 條</div></div>` });

  /* ================= S04 美東 Rutgers: full-screen route map, then type left ================= */
  const M = window.MAP, mx = 380, my = 168, ms = 1.19;
  const sb = [mx + M.pts.sb[0] * ms, my + M.pts.sb[1] * ms], cd = [mx + M.pts.camden[0] * ms, my + M.pts.camden[1] * ms];
  const ctrl = [(sb[0] + cd[0]) / 2, Math.min(sb[1], cd[1]) - 300];
  const mapT0 = P['S04'].tl_in - .2, mapT1 = U('S04', 2)[0] + .05;
  beat({ tin: mapT0, tout: mapT1, x: 0, y: 0, w: 1920, h: 1080, din: .01, dout: .01, enter: 'fade',
    html: `<div class="panel"><div class="grain" style="opacity:.10"></div></div>
      <div class="abs tb dark" style="left:128px;top:118px">${K('ROUTE', '單一國家連續執行')}
        <div class="h1" style="font-size:84px;margin-top:20px">美西 <span style="color:var(--gold2);font-family:var(--num)">→</span> 美東</div>
        <div class="bd" style="margin-top:14px">見學合計 <span style="font:700 40px var(--num);color:var(--gold2)">208</span> 天</div></div>
      <svg class="abs" style="left:0;top:0;overflow:visible" width="1920" height="1080">
        <g transform="translate(${mx},${my}) scale(${ms})"><path d="${M.nation}" fill="rgba(255,255,255,.035)" stroke="rgba(230,204,156,.5)" stroke-width="1.6"/>
          <path d="${M.mesh}" fill="none" stroke="rgba(255,255,255,.09)" stroke-width=".9"/></g>
        <path id="arc" d="M${sb[0]} ${sb[1]} Q${ctrl[0]} ${ctrl[1]} ${cd[0]} ${cd[1]}" fill="none" stroke="#E6CC9C" stroke-width="3.6" stroke-linecap="round" data-draw ${at(CH('S04', 0, '不') - .1)} data-dur="2.2"/>
        <circle id="dotm" r="9" fill="#FBF7EF"/>
        <circle cx="${sb[0]}" cy="${sb[1]}" r="12" fill="#E6CC9C"/><circle class="p1" cx="${sb[0]}" cy="${sb[1]}" r="20" fill="none" stroke="#E6CC9C" stroke-width="3"/>
        <g data-fx="pop" ${at(CH('S04', 1, '轉') - .2)}><circle cx="${cd[0]}" cy="${cd[1]}" r="12" fill="#F0A79B"/><circle class="p2" cx="${cd[0]}" cy="${cd[1]}" r="20" fill="none" stroke="#F0A79B" stroke-width="3"/></g>
      </svg>
      <div class="abs tb dark" style="left:${sb[0] - 30}px;top:${sb[1] + 32}px"><div class="lat" style="font-size:38px">UC Santa Barbara</div><div class="bd" style="font-size:28px;margin-top:6px">美西 · <span style="font-family:var(--num);color:var(--gold2)">101</span> 天</div></div>
      <div class="abs tb dark" data-fx="rise" ${at(CH('S04', 1, '轉') - .1)} style="left:${cd[0] - 300}px;top:${cd[1] + 36}px;width:360px;text-align:right"><div class="lat" style="font-size:38px">Rutgers Law</div><div class="bd" style="font-size:28px;margin-top:6px">美東 · <span style="font-family:var(--num);color:#F3B7AC">107</span> 天</div></div>
      <div class="abs tb dark" style="left:${ctrl[0] - 330}px;top:${ctrl[1] + 104}px;width:840px;display:flex;justify-content:center;gap:56px">
        <div class="h3" data-fx="rise" ${at(CH('S04', 0, '不') - .05)} style="font-size:40px;color:var(--gold2)">12/21 不離境</div>
        <div class="h3" data-fx="rise" ${at(U('S04', 1)[0])} style="font-size:40px">J-1 同類別轉換</div></div>`,
    render: (el, t) => {
      const E = window.G.E, pr_ = window.G.prog;
      const a = E.inOutCubic(pr_(t, mapT0, .46)), b = E.inOutCubic(pr_(t, mapT1 - .5, .5));
      el.style.opacity = 1; el.style.transform = 'none'; el.style.filter = 'none';
      el.style.clipPath = `inset(0 ${((1 - a) * 100).toFixed(3)}% 0 ${(b * 100).toFixed(3)}%)`;
      const gr = el.querySelector('.grain'); if (!gr.style.backgroundImage) gr.style.backgroundImage = `url(${window.G.grain})`;
      const arc = el.querySelector('#arc'); const L = arc.getTotalLength(); const pr = E.inOutCubic(pr_(t, CH('S04', 0, '不') - .1, 2.2));
      const pt = arc.getPointAtLength(L * pr); const dm = el.querySelector('#dotm'); dm.setAttribute('cx', pt.x); dm.setAttribute('cy', pt.y); dm.style.opacity = pr > 0 && pr < 1 ? 1 : 0;
      for (const [cls, t0] of [['.p1', mapT0], ['.p2', CH('S04', 1, '轉')]]) { const c = el.querySelector(cls); const ph = ((t - t0) % 1.4 + 1.4) % 1.4 / 1.4; c.setAttribute('r', 12 + ph * 26); c.style.opacity = t > t0 ? (1 - ph) * .9 : 0; }
    } });
  tb({ tin: U('S04', 2)[0] + .05, tout: U('S04', 4)[0] - .12, x: 104, y: 250, w: 800,
    html: `${K('EAST COAST', '美東見學站')}${G(24)}
      <div class="lat" style="font-size:80px">Rutgers Law School</div>
      <div class="h2" data-fx="rise" ${at(U('S04', 3)[0])} style="margin-top:10px">羅格斯大學法學院</div>${G(28)}
      ${OK('已具致青年署正式邀請函', CH('S04', 2, '邀'))}` });
  tb({ tin: U('S04', 4)[0] - .1, tout: U('S04', 5)[0] - .1, x: 104, y: 240, w: 800,
    html: `${K('ADVISOR · RUTGERS', '指導')}${G(24)}
      <div class="lat" style="font-size:54px">Prof. Dennis M. Patterson</div>
      <div class="bd" data-d=".2" style="margin-top:10px">法學暨法哲學講座教授</div>${G(26)}
      <div class="row" style="align-items:baseline;gap:14px"><div class="big" data-count="107" ${at(CH('S04', 4, '天') - .95)} data-dur="1.0">0</div><div class="h2">天</div></div>
      <div class="sm" style="font-family:var(--num);font-size:28px;margin-top:10px">2027/12/21 – 2028/04/05</div>` });
  tb({ tin: U('S04', 5)[0] - .1, tout: P['S05a'].tl_in - .42, x: 104, y: 230, w: 800,
    html: `${K('FOCUS', '聚焦')}${G(24)}
      <div class="h1" style="font-size:92px">心神喪失判例</div>
      <div class="en" style="margin-top:8px">Legal Insanity</div>${G(34)}
      <div data-fx="rise" ${at(U('S04', 6)[0])}><div class="sm" style="font-weight:800">對照</div>
        <div class="h2 wine" style="font-size:64px">紐澤西最新證據標準</div>
        <div class="sm" style="font:italic 600 28px var(--num);margin-top:8px">State v. Olenowski (2023)</div></div>` });

  /* ================= S05a 行前與在美執行 (speaker left x≈730 → type in right zone) ================= */
  const st = (n, label, sub, t) => `<div class="it" data-act="${t.toFixed(3)}" style="margin-top:30px;opacity:calc(.34 + .66 * var(--act,0))">
      <div class="ix" style="font-size:46px">${n}</div><div><div class="h2" style="font-size:60px">${label}</div><div class="sm" style="margin-top:6px">${sub}</div></div></div>`;
  tb({ tin: 86.32, tout: U('S05', 2)[0] - .1, x: 1010, y: 190, w: 840,
    html: `${K('PRE-DEPARTURE', '行前準備')}
      ${st('01', '結案國科會計畫', '攜帶臺灣實證數據赴美對談', 86.4)}
      ${st('02', '預讀專書', '閱讀前置，釋放海外時間', U('S05', 1)[0])}
      ${st('03', '自費赴西班牙', '奠基歐陸視角', CH('S05', 1, '自'))}` });
  tb({ tin: U('S05', 2)[0] - .05, tout: P['S05b'].tl_in - .40, x: 1010, y: 180, w: 840,
    html: `${K('IN THE U.S.', '抵美執行')}${G(24)}
      <div class="h3" style="font-size:52px"><span data-fx="rise" ${at(CH('S05', 2, '定'))}>定期指導</span>　<span data-fx="rise" ${at(CH('S05', 2, '旁'))}>·　旁聽</span></div>${G(18)}
      <div class="row" data-fx="rise" ${at(U('S05', 3)[0])} style="align-items:baseline;gap:12px">
        <div class="big" style="font-size:120px">≥</div><div class="big" data-count="30" ${at(U('S05', 3)[0] + .15)} data-dur="1.0">0</div><div class="h2">場</div></div>
      <div class="h2" data-fx="rise" ${at(CH('S05', 3, '學'))} style="margin-top:6px">學術活動</div>${G(30)}
      <div class="bd" data-fx="rise" ${at(U('S05', 4)[0])}>＋ 另依規完成 <span class="wine" style="font:900 40px var(--num)">14</span> 次業師輔導</div>
      <div class="sm" data-fx="rise" ${at(CH('S05', 4, '不'))} style="margin-top:4px">（不重複計入學術活動場次）</div>` });

  /* ================= S05b 研究方法 (reframed: speaker right → numbered list left) ================= */
  const s5b = P['S05b'].tl_in, s5bOut = P['S06'].tl_in - .62;
  const mt = (n, big, sub, t) => `<div class="it" data-fx="rise" ${at(t)} style="margin-top:38px"><div class="ix" style="font-size:46px">${n}</div>
      <div><div class="h2" style="font-size:60px">${big}</div><div class="sm" style="margin-top:6px">${sub}</div></div></div>`;
  tb({ tin: s5b + .05, tout: s5bOut, x: 96, y: 190, w: 860,
    html: `${K('METHODS', '研究方法')}
      ${mt('01', '兩校圖書館 ＋ 公開判決', '檢索案例', U('S05', 5)[0])}
      ${mt('02', '訪談 6 位專家', '法學研究者與精神鑑定實務人員', U('S05', 6)[0])}
      ${mt('03', '完成 2 篇初稿', '英文比較研究', CH('S05', 6, '完'))}` });

  /* ================= S06 雙向交流 (zoom accent #2, speaker centre) ================= */
  const s6 = P['S06'].tl_in;
  hero({ tin: CH('S06', 0, '雙') - .15, tout: U('S06', 1)[0] + .9, ref: CH('S06', 0, '雙') - .15,
    items: [{ text: '雙向', x: 812, y: 104, size: 176, align: 'right', stagger: .09, outDir: -1 },
            { text: '交流', x: 1108, y: 104, size: 176, align: 'left', tin: CH('S06', 0, '交') - .15, stagger: .09, outDir: 1 }],
    kicker: { html: '見學重在', x: 760, y: 54, align: 'right', tin: s6 + .1, tout: U('S06', 1)[0] + .9 } });
  const s6cardsOut = U('S06', 2)[0] - .1;
  tb({ tin: CH('S06', 1, '西') - .15, tout: s6cardsOut, x: 96, y: 420, w: 600, enter: 'left',
    html: `${K('WEST', '美西')}${G(14)}<div class="lat" style="font-size:110px">UCSB</div><div class="bd" style="margin-top:8px">全英文簡報 <span class="wine" style="font:900 40px var(--num)">×1</span></div>` });
  tb({ tin: CH('S06', 1, '東') - .15, tout: s6cardsOut, x: 1224, y: 420, w: 600, enter: 'right', right: true,
    html: `<div style="display:flex;justify-content:flex-end">${K('EAST', '美東')}</div>${G(14)}<div class="lat" style="font-size:110px">Rutgers</div><div class="bd" style="margin-top:8px">全英文簡報 <span class="wine" style="font:900 40px var(--num)">×1</span></div>` });
  beat({ layer: 'back', tin: CH('S06', 1, '東') + .1, tout: s6cardsOut, x: 640, y: 520, w: 640, h: 60, enter: 'fade',
    html: `<svg width="640" height="60" viewBox="0 0 640 60"><path data-draw ${at(CH('S06', 1, '東') + .15)} data-dur=".8" d="M20 30 H620 M44 12 L20 30 L44 48 M596 12 L620 30 L596 48" stroke="#8E2B2B" stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round" opacity=".85"/></svg>` });
  const sh = (n, label, t) => `<div class="it" data-fx="rise" ${at(t)} style="margin-top:26px"><div class="ix" style="font-size:40px">${n}</div><div class="h2" style="font-size:56px">${label}</div></div>`;
  tb({ tin: U('S06', 2)[0] - .05, tout: 123.4, x: 96, y: 250, w: 640,
    html: `${K('SHARE', '分享臺灣')}
      ${sh('01', '國民法官新制', CH('S06', 2, '國'))}${sh('02', '精神鑑定課題', CH('S06', 2, '精'))}${sh('03', '個人研究成果', U('S06', 3)[0] + .05)}` });
  tb({ tin: U('S06', 4)[0] - .1, tout: 123.4, x: 1250, y: 240, w: 600,
    html: `${K('INTEGRATE', '整合')}
      <svg viewBox="0 0 520 330" width="560" height="356" style="margin-top:14px;overflow:visible">
        <g data-fx="pop" ${at(CH('S06', 4, '科'))}><circle cx="190" cy="165" r="132" fill="rgba(22,53,44,.07)" stroke="#16352C" stroke-width="4"/>
          <text x="126" y="180" font-family="Noto Serif CJK TC" font-weight="900" font-size="46" fill="#16352C" text-anchor="middle">科學端</text></g>
        <g data-fx="pop" ${at(CH('S06', 4, '法'))}><circle cx="330" cy="165" r="132" fill="rgba(142,43,43,.07)" stroke="#8E2B2B" stroke-width="4"/>
          <text x="396" y="180" font-family="Noto Serif CJK TC" font-weight="900" font-size="46" fill="#8E2B2B" text-anchor="middle">法哲學</text></g>
        <g data-fx="pop" ${at(CH('S06', 4, '視') - .2)}><text x="260" y="152" font-family="Noto Sans CJK TC" font-weight="900" font-size="28" fill="#16352C" text-anchor="middle" letter-spacing="4">整合</text>
          <text x="260" y="192" font-family="Noto Sans CJK TC" font-weight="900" font-size="28" fill="#16352C" text-anchor="middle" letter-spacing="4">視角</text></g>
      </svg>` });

  /* ================= S07 公共轉譯 (speaker right x≈1170 → type left) ================= */
  const s7 = P['S07b'].tl_in;
  tb({ tin: s7 + .42, tout: U('S07', 2)[0] - .1, x: 104, y: 190, w: 820,
    html: `${K('OPEN ACCESS', '返國成果 01')}
      <div class="row" style="gap:40px;margin-top:30px;align-items:center">
        <div data-fx="pop" data-d=".12" style="flex:none;width:200px;height:268px;position:relative;
          background:linear-gradient(135deg,#21503F,#0F271F);box-shadow:-10px 0 0 -2px #0B1F19 inset,16px 24px 40px -14px rgba(0,0,0,.55);transform:perspective(900px) rotateY(-14deg)">
          <div style="position:absolute;left:28px;right:18px;top:30px;font:800 22px/1.4 var(--serif);color:#E6CC9C;letter-spacing:.1em">法庭腦科學<br>與精神鑑定<br>識讀手冊</div>
          <div style="position:absolute;left:28px;bottom:28px;font:600 13px var(--label);letter-spacing:.3em;color:rgba(230,204,156,.7)">NEUROLAW GUIDE</div></div>
        <div><div class="h2" data-fx="rise" ${at(U('S07', 1)[0])} style="font-size:52px;line-height:1.28">《法庭腦科學與<br>精神鑑定識讀手冊》</div>${G(24)}
          ${OK('製作並免費公開', CH('S07', 0, '免'))}</div>
      </div>` });
  tb({ tin: U('S07', 2)[0] - .1, tout: U('S07', 4)[0] - .1, x: 104, y: 200, w: 820,
    html: `${K('OUTREACH', '返國成果 02')}${G(20)}
      <div class="row" style="align-items:baseline;gap:14px"><div class="big" data-count="8" ${at(CH('S07', 2, '八') - .3)} data-dur=".7">0</div><div class="h2">場</div></div>
      <div class="bd">演講 ＋ 模擬國民法官工作坊</div>${G(30)}
      <div data-fx="rise" ${at(U('S07', 3)[0])}><div class="row" style="align-items:baseline;gap:12px"><div class="big" style="font-size:120px">≥</div><div class="big" data-count="480" ${at(U('S07', 3)[0] + .1)} data-dur="1.2">0</div><div class="h2">人</div></div>
        <div class="bd">觸及人次</div></div>` });
  const pub = (big, unit, label, t) => `<div class="it" data-fx="rise" ${at(t)} style="margin-top:22px;align-items:baseline"><div class="big" style="font-size:118px;min-width:250px;text-align:right">${big}</div>
      <div class="h2" style="font-size:52px">${unit}</div><div class="h3" style="font-size:48px;margin-left:10px">${label}</div></div>`;
  tb({ tin: U('S07', 4)[0] - .1, tout: U('S07', 6)[0] - .1, x: 60, y: 200, w: 900,
    html: `<div style="padding-left:44px">${K('PUBLICATIONS', '返國成果 03')}</div>
      ${pub('2', '篇', '深度專文', CH('S07', 4, '兩'))}${pub('中英', '文', '論文', CH('S07', 4, '中'))}${pub('3', '場', '研討會發表', U('S07', 5)[0])}` });
  tb({ tin: U('S07', 6)[0] - .1, tout: P['S08'].tl_in - .45, x: 104, y: 330, w: 820,
    html: `${K('DIALOGUE', '主動交流')}${G(26)}
      <div class="h1" style="font-size:96px"><span data-fx="rise" ${at(CH('S07', 6, '司'))}>司法</span> <span class="wine" style="font-family:var(--num)">⇄</span> <span data-fx="rise" ${at(CH('S07', 6, '醫'))}>醫療</span></div>
      <div class="h2" style="margin-top:8px">機構交流</div>` });

  /* ================= S08 經費 (split, green canvas) then closing (full frame) ================= */
  const s8 = P['S08'].tl_in, s8out1 = U('S08', 2)[0] - .1, s8out2 = U('S08', 4)[0] - .05;
  tb({ tin: s8 + .15, tout: s8out1, x: 96, y: 170, w: 860,
    html: `${K('J-1 VISA', '簽證規定')}${G(22)}
      <div class="h2" style="font-size:64px">訪問學校分別規定</div>${G(34)}
      <div class="row" style="gap:56px;align-items:flex-end">
        <div data-fx="rise" ${at(CH('S08', 1, '五'))}><div class="lat" style="font-size:46px">UCSB</div>
          <div class="big" style="font-size:168px;margin-top:10px"><span data-count="51" ${at(CH('S08', 1, '五'))} data-dur="1.0">0</span><span style="font-size:96px">%</span></div></div>
        <div data-fx="rise" ${at(CH('S08', 1, '七'))}><div class="lat" style="font-size:46px">Rutgers</div>
          <div class="big" style="font-size:168px;margin-top:10px"><span data-count="75" ${at(CH('S08', 1, '七'))} data-dur="1.0">0</span><span style="font-size:96px">%</span></div></div>
      </div>${G(30)}
      <div class="h2" data-fx="rise" ${at(CH('S08', 1, '以'))} style="font-size:64px">以上非個人政府獎助</div>` });
  tb({ tin: s8out1 + .05, tout: s8out2, x: 96, y: 260, w: 860,
    html: `${K('BUDGET', '經費編列')}${G(28)}
      <div class="h2" style="font-size:64px">依日支與實查報價編列</div>${G(40)}
      <div class="bd" data-fx="rise" ${at(U('S08', 3)[0])}>單日海外約</div>
      <div class="row" data-fx="rise" ${at(U('S08', 3)[0])} style="align-items:baseline;gap:16px;margin-top:6px">
        <div class="lat wine" style="font-size:72px">NT$</div><div class="big" style="font-size:190px" data-count="4400" data-sep="1" ${at(U('S08', 3)[0] + .15)} data-dur="1.2">0</div></div>` });
  hero({ tin: CH('S08', 4, '跨') - .15, tout: U('S08', 5)[0] + .05,
    items: [{ text: '跨出', x: 870, y: 170, size: 176, align: 'right', stagger: .08 },
            { text: '這一步', x: 870, y: 356, size: 176, align: 'right', tin: CH('S08', 4, '這') - .12, stagger: .08 }],
    kicker: { html: '圓夢基金　正是關鍵', x: 860, y: 110, align: 'right', tin: U('S08', 4)[0] + .2, tout: U('S08', 5)[0] + .05 } });
  hero({ tin: CH('S08', 5, '法') - .15, tout: U('S08', 6)[0] - .05,
    items: [{ text: '法律 ×', x: 870, y: 170, size: 168, align: 'right', stagger: .07 },
            { text: '腦科學', x: 870, y: 356, size: 168, align: 'right', tin: CH('S08', 5, '腦') - .12, stagger: .07 }],
    kicker: { html: '連結兩個世界的實踐者', x: 860, y: 110, align: 'right', tin: U('S08', 5)[0] + .1, tout: U('S08', 6)[0] - .05 } });
  tb({ tin: U('S08', 6)[0] - .02, tout: U('S08', 7)[0] + .05, x: 96, y: 250, w: 760, enter: 'left',
    html: `${K('BACK HOME', '帶回我國')}${G(24)}<div class="h1" style="font-size:104px">神經法學</div><div class="h1 wine" style="font-size:104px">帶回我國精進</div>` });
  tb({ tin: U('S08', 7)[0] - .05, tout: window.TL.end_card_t + .3, x: 96, y: 330, w: 760, enter: 'left',
    html: `<div class="h1" style="font-size:96px;letter-spacing:.12em">孔令妍</div><div class="en" style="margin-top:8px">Ling-Yen Kung</div>
      <div class="bd" style="margin-top:18px;font-size:30px">國立陽明交通大學</div><div class="bd" style="font-size:30px">百川學士學位學程</div>` });
})();
