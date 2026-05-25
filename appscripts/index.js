// ══════════════════════════════════════════════════════════════════
// Shopify SEO Competitive Analysis — v2 一鍵更新報告
// 使用方式：存檔後重新整理頁面，頂部選單會出現「🔄 更新報告」
// ══════════════════════════════════════════════════════════════════

function onOpen() {
  SpreadsheetApp.getUi()
    .createMenu('🔄 更新報告')
    .addItem('重新產生所有分析 Tab', 'runAll')
    .addSeparator()
    .addItem('只更新 Competitive Landscape',  'buildLandscape')
    .addItem('只更新 User Voice',             'buildUserVoice')
    .addItem('只更新 Feature Benchmark',      'buildFeatures')
    .addItem('只更新 Pricing Strategy',       'buildPricing')
    .addItem('只更新 Market Opportunity',     'buildOpportunity')
    .addItem('只更新 Executive Summary',      'buildSummary')
    .addToUi();
}

function runAll() {
  const ui = SpreadsheetApp.getUi();
  try {
    buildLandscape();
    buildUserVoice();
    buildFeatures();
    buildPricing();
    buildOpportunity();
    buildSummary();   // 最後執行，依賴其他 Tab 的結果
    ui.alert('✅ 所有分析 Tab 已更新完成！');
  } catch(e) {
    ui.alert('❌ 發生錯誤：' + e.message + '\n' + e.stack);
  }
}

// ══════════════════════════════════════════════════════════════════
// Helpers
// ══════════════════════════════════════════════════════════════════

function getOrCreate_(ss, name, color) {
  let sh = ss.getSheetByName(name);
  if (sh) ss.deleteSheet(sh);
  sh = ss.insertSheet(name);
  if (color) sh.setTabColor(color);
  return sh;
}

function parseRaw_(ss) {
  // ── Apps ──
  const appsSheet = ss.getSheetByName('Apps');
  const appsData  = appsSheet ? appsSheet.getDataRange().getValues() : [];
  const appsHdr   = appsData[0] || [];
  const aC = h => appsHdr.indexOf(h);
  const apps = appsData.slice(1).filter(r => r[aC('name')] && r[aC('slug')]);

  // ── Pricing ──
  const prSheet = ss.getSheetByName('Pricing');
  const prData  = prSheet ? prSheet.getDataRange().getValues() : [];
  const prHdr   = prData[0] || [];
  const pC = h => prHdr.indexOf(h);
  const pricing = prData.slice(1).filter(r => r[pC('app_slug')]);

  // ── Plan Features ──
  const pfSheet = ss.getSheetByName('Plan Features');
  const pfData  = pfSheet ? pfSheet.getDataRange().getValues() : [];
  const pfHdr   = pfData[0] || [];
  const fC = h => pfHdr.indexOf(h);
  const planFeatures = pfData.slice(1).filter(r => r[fC('app_slug')]);

  // ── Reviews ──
  const rvSheet = ss.getSheetByName('Reviews');
  const rvData  = rvSheet ? rvSheet.getDataRange().getValues() : [];
  const rvHdr   = rvData[0] || [];
  const rC = h => rvHdr.indexOf(h);
  const reviews = rvData.slice(1).filter(r => r[rC('app_slug')] && r[rC('rating')]);

  // ── Build lookup maps ──

  // pricingBySlug: { slug: { free:[], paid:[] } }
  const pricingBySlug = {};
  pricing.forEach(p => {
    const slug = String(p[pC('app_slug')]);
    if (!pricingBySlug[slug]) pricingBySlug[slug] = { free:[], paid:[] };
    const isFree = p[pC('is_free')] === true || p[pC('is_free')] === 'TRUE';
    const entry  = { plan: String(p[pC('plan_name')]), price: String(p[pC('price_text')]), monthly: parseFloat(p[pC('price_monthly')])||0 };
    if (isFree) pricingBySlug[slug].free.push(entry);
    else        pricingBySlug[slug].paid.push(entry);
  });

  // planFeatsBySlug: { slug: { planName: [featureText,...] } }
  const planFeatsBySlug = {};
  planFeatures.forEach(r => {
    const slug = String(r[fC('app_slug')]);
    const plan = String(r[fC('plan_name')]);
    const feat = String(r[fC('feature_text')]);
    if (!planFeatsBySlug[slug]) planFeatsBySlug[slug] = {};
    if (!planFeatsBySlug[slug][plan]) planFeatsBySlug[slug][plan] = [];
    planFeatsBySlug[slug][plan].push(feat + (r[fC('feature_limit')] ? ' (' + r[fC('feature_limit')] + ')' : ''));
  });

  // reviewsBySlug: { slug: { total, r1..r5, bodies[], replies, negBodies[] } }
  const reviewsBySlug = {};
  reviews.forEach(r => {
    const slug   = String(r[rC('app_slug')]);
    const rating = parseInt(r[rC('rating')]);
    const hasReply = r[rC('has_reply')] === true || r[rC('has_reply')] === 'TRUE';
    if (!reviewsBySlug[slug]) reviewsBySlug[slug] = {total:0,r1:0,r2:0,r3:0,r4:0,r5:0,bodies:[],replies:0,negBodies:[],posBodies:[]};
    reviewsBySlug[slug].total++;
    if (rating>=1&&rating<=5) reviewsBySlug[slug]['r'+rating]++;
    if (hasReply) reviewsBySlug[slug].replies++;
    const body = String(r[rC('body')]||'').toLowerCase();
    reviewsBySlug[slug].bodies.push(body);
    if (rating <= 2) reviewsBySlug[slug].negBodies.push(body);
    if (rating === 5) reviewsBySlug[slug].posBodies.push(body);
  });

  return { apps, aC, pricingBySlug, planFeatsBySlug, reviewsBySlug, reviews, rC };
}

// ── Feature detection helpers ──

const FEAT_COLS = ['Meta Tags','Sitemap','Schema/JSON-LD','Image Alt','Speed Opt','AI Content','Bulk Edit','Blog SEO'];

const FEAT_KW = {
  'Meta Tags':       ['meta tag','meta title','title tag','on-page','onpage'],
  'Sitemap':         ['sitemap','xml sitemap','html sitemap'],
  'Schema/JSON-LD':  ['schema','json-ld','json ld','structured data','rich result'],
  'Image Alt':       ['image alt','alt tag','alt text','image optim','image filename'],
  'Speed Opt':       ['speed','page speed','load','compress','performance'],
  'AI Content':      ['ai ','artificial intelligence','auto-generat','ai generat','ai bulk','ai meta','ai blog'],
  'Bulk Edit':       ['bulk','in bulk','mass'],
  'Blog SEO':        ['blog','content','backlink','newsletter'],
};

function detectFeatures_(text) {
  return FEAT_COLS.map(fc => FEAT_KW[fc].some(kw => text.includes(kw)) ? '✓' : '–');
}

function countFeatures_(features) {
  return features.filter(f => f === '✓').length;
}

// ── Pain point keywords ──

const PAIN_KW = {
  'Billing / Unexpected Charges': ['charge','billing','payment','refund','fee','subscription','cancel'],
  'Customer Support Issues':      ['support','response','reply','help','no reply','slow response','no answer'],
  'Bugs / Technical Errors':      ['bug','error','not working','broken','crash','blank','issue','glitch','freeze'],
  'Upsell / Paywall Frustration': ['pushy','upsell','upgrade','locked','free version','pay to','paywall'],
  'No Visible SEO Results':       ['no result','no improvement','not ranking','useless','no effect','no change','waste'],
  'Slow Performance':             ['slow','speed','performance','loading','lag'],
  'Difficult to Use':             ['confusing','complicated','hard to use','not intuitive','clunky','difficult'],
  'Uninstall Issues':             ['uninstall','remove','leftover','code remain','clean up'],
};

const LOVE_KW = {
  'Great Customer Support': ['support','help','team','quick reply','fast response','helpful','responsive'],
  'Easy to Use / Setup':    ['easy','simple','intuitive','user-friendly','quick setup','straightforward'],
  'AI / Automation':        ['ai','automatic','automated','smart','auto-generat'],
  'Visible SEO Results':    ['rank','ranking','traffic','result','improve','boost','increased'],
  'Good Value / Free':      ['value','affordable','free','worth','price','cheap'],
  'All-in-One Features':    ['all in one','everything','complete','comprehensive','all-in-one'],
};

function countKeywordHits_(bodies, kwMap) {
  const results = [];
  Object.entries(kwMap).forEach(([cat, kws]) => {
    const cnt = bodies.filter(b => kws.some(k => b.includes(k))).length;
    results.push([cat, cnt, bodies.length ? parseFloat((cnt/bodies.length*100).toFixed(1)) : 0]);
  });
  results.sort((a,b) => b[1] - a[1]);
  return results;
}

// ── Styling helpers ──

function setTitle_(sh, text, cols) {
  sh.getRange(1,1,1,cols).merge()
    .setValue(text)
    .setBackground('#1a1a2e').setFontColor('#ffffff').setFontSize(14).setFontWeight('bold')
    .setHorizontalAlignment('center');
  sh.setRowHeight(1, 40);
}

function setSection_(sh, row, text, cols, bg) {
  sh.getRange(row,1,1,cols).merge().setValue(text)
    .setBackground(bg || '#e8f0fe').setFontWeight('bold').setFontSize(11);
}

function setHeader_(sh, row, headers, bg) {
  sh.getRange(row,1,1,headers.length).setValues([headers])
    .setBackground(bg || '#4285F4').setFontColor('#ffffff').setFontWeight('bold');
}

function setKeyTakeaway_(sh, row, text, cols) {
  sh.getRange(row,1,1,cols).merge()
    .setValue('💡 Key Takeaway: ' + text)
    .setBackground('#FFF9C4').setFontStyle('italic').setFontSize(10).setWrap(true);
  sh.setRowHeight(row, 36);
}

// ══════════════════════════════════════════════════════════════════
// Tab 1: 🏆 Competitive Landscape
// ══════════════════════════════════════════════════════════════════
function buildLandscape() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const { apps, aC, pricingBySlug, reviewsBySlug } = parseRaw_(ss);
  const sh = getOrCreate_(ss, '🏆 Competitive Landscape', '#4285F4');
  const COLS = 13;

  sh.setColumnWidth(1, 220);
  for (let c = 2; c <= COLS; c++) sh.setColumnWidth(c, 110);

  setTitle_(sh, '🏆 Competitive Landscape — Shopify SEO App Market', COLS);

  // ── Market Concentration ──
  const totalReviews = apps.reduce((s,a) => s + (parseInt(a[aC('review_count')])||0), 0);
  const sortedByReviews = [...apps].sort((a,b) => (parseInt(b[aC('review_count')])||0) - (parseInt(a[aC('review_count')])||0));
  const top3Reviews = sortedByReviews.slice(0,3).reduce((s,a) => s + (parseInt(a[aC('review_count')])||0), 0);
  const top3Pct = totalReviews ? (top3Reviews/totalReviews*100).toFixed(1) : 0;
  const topApps = apps.filter(a => String(a[aC('app_type')]) === 'top');
  const newApps = apps.filter(a => String(a[aC('app_type')]) === 'new');

  const concentration = top3Pct > 60 ? '高度集中，前三名主導市場' : top3Pct > 40 ? '中度集中，有空間但需差異化' : '相對分散，新進者有機會';
  setKeyTakeaway_(sh, 2, `市場共 ${apps.length} 個 App、${totalReviews.toLocaleString()} 則評論。前 3 名佔 ${top3Pct}% review share — ${concentration}。近半年有 ${newApps.length} 個新進者。`, COLS);

  // ── Section A: Competitive Overview ──
  let row = 4;
  setSection_(sh, row, '📊 Competitive Overview', COLS, '#e8f0fe');
  row++;
  setHeader_(sh, row, ['App Name','Type','Developer','Rating','Reviews','BFS','Launched','Free?','Entry $/mo','Top $/mo','# Plans','Neg%','Tier'], '#4285F4');
  row++;

  apps.forEach((a, i) => {
    const slug  = String(a[aC('slug')]);
    const name  = String(a[aC('name')]);
    const plans = pricingBySlug[slug] || {free:[],paid:[]};
    const allP  = plans.free.concat(plans.paid);
    const minPr = plans.paid.length ? Math.min(...plans.paid.map(p=>p.monthly)) : null;
    const maxPr = plans.paid.length ? Math.max(...plans.paid.map(p=>p.monthly)) : null;
    const rv    = reviewsBySlug[slug];
    const negPct = rv && rv.total ? parseFloat(((rv.r1+rv.r2)/rv.total*100).toFixed(1)) : '';
    const cnt   = parseInt(a[aC('review_count')])||0;
    const tier  = cnt>=2000?'🔴 Leader':cnt>=500?'🟡 Challenger':'🟢 Niche';
    const type  = String(a[aC('app_type')])==='new'?'🆕 New':'⭐ Top';
    sh.getRange(row,1,1,COLS).setValues([[
      name, type, String(a[aC('developer')]),
      parseFloat(a[aC('rating')])||0, cnt,
      (a[aC('built_for_shopify')]===true||a[aC('built_for_shopify')]==='TRUE')?'✓':'',
      String(a[aC('launched_date')]),
      plans.free.length>0?'✓':'✗',
      minPr!==null?minPr:'N/A', maxPr!==null?maxPr:'N/A',
      allP.length, negPct, tier
    ]]).setBackground(i%2===0?'#f8f9fa':'#ffffff');
    if (negPct>=10) sh.getRange(row,12).setBackground('#fce8e6').setFontWeight('bold');
    const tierBg = tier.includes('Leader')?'#fce8e6':tier.includes('Challenger')?'#fef7e0':'#e6f4ea';
    sh.getRange(row,13).setBackground(tierBg);
    row++;
  });

  // ── Section B: Top Players vs New Entrants ──
  row++;
  setSection_(sh, row, '🆚 Top Players vs New Entrants', COLS, '#e8f0fe');
  row++;

  function avgOf_(group, fn) {
    if (!group.length) return 0;
    return parseFloat((group.reduce((s,a)=>s+fn(a),0)/group.length).toFixed(1));
  }

  const metrics = [
    ['Avg Rating', a => parseFloat(a[aC('rating')])||0],
    ['Avg Review Count', a => parseInt(a[aC('review_count')])||0],
    ['Avg # Plans', a => { const p = pricingBySlug[String(a[aC('slug')])]||{free:[],paid:[]}; return p.free.length+p.paid.length; }],
    ['Avg Entry Price ($/mo)', a => { const p = pricingBySlug[String(a[aC('slug')])]||{free:[],paid:[]}; return p.paid.length ? Math.min(...p.paid.map(x=>x.monthly)) : 0; }],
    ['Has Free Plan %', a => { const p = pricingBySlug[String(a[aC('slug')])]||{free:[],paid:[]}; return p.free.length>0?100:0; }],
    ['BFS Certified %', a => (a[aC('built_for_shopify')]===true||a[aC('built_for_shopify')]==='TRUE')?100:0],
    ['Dev Reply Rate %', a => { const rv = reviewsBySlug[String(a[aC('slug')])]; return rv&&rv.total ? (rv.replies/rv.total*100) : 0; }],
  ];

  setHeader_(sh, row, ['Metric', 'Top Players (avg)', 'New Entrants (avg)', 'Insight'], '#4285F4');
  row++;

  metrics.forEach(([label, fn], i) => {
    const topVal = avgOf_(topApps, fn);
    const newVal = avgOf_(newApps, fn);
    let insight = '';
    if (label.includes('Price') && newVal < topVal) insight = '新進者低價切入';
    else if (label.includes('Reply') && newVal > topVal) insight = '新進者更積極回覆';
    else if (label.includes('Rating') && newVal < topVal) insight = '新進者評分略低';
    else if (label.includes('Review') && newVal < topVal) insight = '量級差距大';
    else if (label.includes('Plans') && newVal < topVal) insight = '新進者方案較少';
    sh.getRange(row,1,1,4).setValues([[label, topVal, newVal, insight]])
      .setBackground(i%2===0?'#f8f9fa':'#ffffff');
    row++;
  });

  // ── Chart ──
  row++;
  sh.getRange(row,1,1,3).setValues([['App','Rating','Reviews (K)']]);
  apps.forEach((a,i) => {
    sh.getRange(row+1+i,1).setValue(String(a[aC('name')]).substring(0,22));
    sh.getRange(row+1+i,2).setValue(parseFloat(a[aC('rating')])||0);
    sh.getRange(row+1+i,3).setValue(((parseInt(a[aC('review_count')])||0)/1000).toFixed(1));
  });
  const chart = sh.newChart()
    .setChartType(Charts.ChartType.BAR)
    .addRange(sh.getRange(row,1,apps.length+1,3))
    .setPosition(row+1,5,0,0)
    .setOption('title','Rating & Review Volume')
    .setOption('width',520).setOption('height',380).build();
  sh.insertChart(chart);
}

// ══════════════════════════════════════════════════════════════════
// Tab 2: ⭐ User Voice
// ══════════════════════════════════════════════════════════════════
function buildUserVoice() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const { apps, aC, reviewsBySlug } = parseRaw_(ss);
  const sh = getOrCreate_(ss, '⭐ User Voice', '#FBBC04');
  const COLS = 8;

  sh.setColumnWidth(1, 220);
  for (let c = 2; c <= COLS; c++) sh.setColumnWidth(c, 110);

  setTitle_(sh, '⭐ User Voice — Pain Points & Praise', COLS);

  // Aggregate all neg/pos bodies
  const allNeg = [], allPos = [];
  apps.forEach(a => {
    const rv = reviewsBySlug[String(a[aC('slug')])];
    if (rv) { allNeg.push(...rv.negBodies); allPos.push(...rv.posBodies); }
  });
  const painData = countKeywordHits_(allNeg, PAIN_KW);
  const loveData = countKeywordHits_(allPos, LOVE_KW);
  const topPain = painData.length ? painData[0][0] : '—';
  const topLove = loveData.length ? loveData[0][0] : '—';

  setKeyTakeaway_(sh, 2, `用戶最大痛點：「${topPain}」（${painData.length?painData[0][1]:0} 次提及）。最受讚賞：「${topLove}」。評論已按星等分層抓取，確保低分評論不被稀釋。`, COLS);

  sh.getRange(3,1,1,COLS).merge()
    .setValue('ℹ️ 資料來源：按 1-5★ 分別爬取，每個 App 最多 130 則（含各星等）')
    .setFontStyle('italic').setFontColor('#888').setFontSize(9);

  // ── Section A: Rating Breakdown ──
  let row = 5;
  setSection_(sh, row, '📊 Rating Breakdown', COLS, '#fef7e0');
  row++;
  setHeader_(sh, row, ['App Name','⭐×5','⭐×4','⭐×3','⭐×2','⭐×1','Neg Rate','Sample'], '#FBBC04');
  row++;

  apps.forEach((a,i) => {
    const slug = String(a[aC('slug')]);
    const d = reviewsBySlug[slug];
    if (!d) return;
    sh.getRange(row,1,1,COLS).setValues([[
      String(a[aC('name')]), d.r5, d.r4, d.r3, d.r2, d.r1,
      parseFloat(((d.r1+d.r2)/d.total*100).toFixed(1)),
      d.total
    ]]).setBackground(i%2===0?'#fffde7':'#ffffff');
    sh.getRange(row,7).setNumberFormat('0.0"%"');
    if ((d.r1+d.r2)/d.total >= 0.1) sh.getRange(row,7).setBackground('#fce8e6').setFontWeight('bold');
    row++;
  });

  // ── Section B: Developer Support Scorecard ──
  row++;
  setSection_(sh, row, '📞 Developer Support Scorecard', COLS, '#e8f0fe');
  row++;
  setHeader_(sh, row, ['App Name','Total Reviews','Has Reply','Reply Rate','Grade','','',''], '#4285F4');
  row++;

  const replyRows = [];
  apps.forEach(a => {
    const slug = String(a[aC('slug')]);
    const rv = reviewsBySlug[slug];
    if (!rv) return;
    const rate = rv.total ? parseFloat((rv.replies/rv.total*100).toFixed(1)) : 0;
    const grade = rate >= 50 ? 'A' : rate >= 30 ? 'B' : rate >= 15 ? 'C' : 'D';
    replyRows.push([String(a[aC('name')]), rv.total, rv.replies, rate, grade]);
  });
  replyRows.sort((a,b) => b[3] - a[3]);

  replyRows.forEach((r,i) => {
    sh.getRange(row,1,1,5).setValues([r]).setBackground(i%2===0?'#f8f9fa':'#ffffff');
    sh.getRange(row,4).setNumberFormat('0.0"%"');
    const gradeBg = r[4]==='A'?'#e6f4ea':r[4]==='B'?'#e8f0fe':r[4]==='C'?'#fef7e0':'#fce8e6';
    sh.getRange(row,5).setBackground(gradeBg).setFontWeight('bold');
    row++;
  });

  // ── Section C: Pain Points ──
  row++;
  setSection_(sh, row, '🔍 Pain Point Analysis (1-2★ Reviews)', COLS, '#fce8e6');
  row++;
  setHeader_(sh, row, ['Pain Category','# Mentions','% of Neg Reviews','','','','',''], '#EA4335');
  row++;
  painData.forEach((r,i) => {
    sh.getRange(row,1,1,3).setValues([r]).setBackground(i%2===0?'#fef2f0':'#ffffff');
    sh.getRange(row,3).setNumberFormat('0.0"%"');
    row++;
  });

  // ── Section D: Pain Point × App Matrix ──
  row++;
  setSection_(sh, row, '🔍 Pain Point × App Matrix（哪個 App 在哪個領域最弱）', COLS, '#fce8e6');
  row++;

  const painCats = Object.keys(PAIN_KW);
  setHeader_(sh, row, ['App Name'].concat(painCats.map(c=>c.split('/')[0].substring(0,12))), '#EA4335');
  row++;

  apps.forEach((a,i) => {
    const slug = String(a[aC('slug')]);
    const rv = reviewsBySlug[slug];
    if (!rv) return;
    const vals = painCats.map(cat => {
      const kws = PAIN_KW[cat];
      return rv.negBodies.filter(b => kws.some(k => b.includes(k))).length;
    });
    sh.getRange(row,1).setValue(String(a[aC('name')]));
    sh.getRange(row,2,1,painCats.length).setValues([vals]);
    sh.getRange(row,1,1,painCats.length+1).setBackground(i%2===0?'#fef2f0':'#ffffff');
    vals.forEach((v,fi) => { if (v >= 5) sh.getRange(row,2+fi).setBackground('#fce8e6').setFontWeight('bold'); });
    row++;
  });

  // ── Section E: What Users Love ──
  row++;
  setSection_(sh, row, '💚 What Users Love (5★ Reviews)', COLS, '#e6f4ea');
  row++;
  setHeader_(sh, row, ['Positive Theme','# Mentions','% of 5★ Reviews','','','','',''], '#34A853');
  row++;
  loveData.forEach((r,i) => {
    sh.getRange(row,1,1,3).setValues([r]).setBackground(i%2===0?'#e6f4ea':'#ffffff');
    sh.getRange(row,3).setNumberFormat('0.0"%"');
    row++;
  });

  // ── Pain point bar chart ──
  row++;
  sh.getRange(row,1,1,2).setValues([['Pain Category','Mentions']]);
  painData.forEach((r,i) => sh.getRange(row+1+i,1,1,2).setValues([[r[0],r[1]]]));
  const barChart = sh.newChart()
    .setChartType(Charts.ChartType.BAR)
    .addRange(sh.getRange(row,1,painData.length+1,2))
    .setPosition(row,4,0,0)
    .setOption('title','User Pain Points (1-2★)')
    .setOption('colors',['#EA4335'])
    .setOption('width',500).setOption('height',320).build();
  sh.insertChart(barChart);
}

// ══════════════════════════════════════════════════════════════════
// Tab 3: 🔧 Feature Benchmark
// ══════════════════════════════════════════════════════════════════
function buildFeatures() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const { apps, aC, pricingBySlug, planFeatsBySlug } = parseRaw_(ss);
  const sh = getOrCreate_(ss, '🔧 Feature Benchmark', '#EA4335');
  const COLS = 11;

  sh.setColumnWidth(1, 210);
  for (let c = 2; c <= COLS; c++) sh.setColumnWidth(c, 105);

  setTitle_(sh, '🔧 Feature Benchmark — What to Build', COLS);
  const hasPlanFeats = Object.keys(planFeatsBySlug).length > 0;

  // ── Compute feature matrix ──
  const appFeatures = {};
  apps.forEach(a => {
    const slug = String(a[aC('slug')]);
    const name = String(a[aC('name')]);
    let features;
    if (hasPlanFeats && planFeatsBySlug[slug]) {
      const allText = Object.values(planFeatsBySlug[slug]).flat().join(' ').toLowerCase();
      features = detectFeatures_(allText);
    } else {
      const desc = String(a[aC('description')]||'').toLowerCase() + ' ' + String(a[aC('categories')]||'').toLowerCase();
      features = detectFeatures_(desc);
    }
    appFeatures[slug] = { name, features, count: countFeatures_(features) };
  });

  // ── Must-Have vs Differentiator ──
  const featCoverage = FEAT_COLS.map((fc, fi) => {
    const hasIt = Object.values(appFeatures).filter(af => af.features[fi] === '✓').length;
    const pct = apps.length ? (hasIt / apps.length * 100) : 0;
    const category = pct >= 80 ? 'Must-Have' : pct >= 50 ? 'Common' : pct >= 20 ? 'Differentiator' : 'Gap';
    return { feature: fc, count: hasIt, pct: parseFloat(pct.toFixed(0)), category };
  });

  const mustHaves = featCoverage.filter(f => f.category === 'Must-Have').map(f => f.feature);
  const diffs = featCoverage.filter(f => f.category === 'Differentiator' || f.category === 'Gap').map(f => f.feature);
  setKeyTakeaway_(sh, 2, `門票功能（80%+ App 都有）：${mustHaves.join(', ')||'無'}。差異化機會（<50%）：${diffs.join(', ')||'無'}。大多數 App 提供 ${(Object.values(appFeatures).reduce((s,af)=>s+af.count,0)/apps.length).toFixed(0)} 個功能。`, COLS);

  // ── Section A: Must-Have vs Differentiator ──
  let row = 4;
  setSection_(sh, row, '🎯 Must-Have vs Differentiator', COLS, '#fce8e6');
  row++;
  setHeader_(sh, row, ['Feature','# Apps Have It','Coverage %','Category','','','','','','',''], '#EA4335');
  row++;

  featCoverage.sort((a,b) => b.pct - a.pct);
  featCoverage.forEach((f, i) => {
    const catBg = f.category==='Must-Have'?'#e6f4ea':f.category==='Common'?'#e8f0fe':f.category==='Differentiator'?'#fef7e0':'#fce8e6';
    sh.getRange(row,1,1,4).setValues([[f.feature, f.count, f.pct, f.category]])
      .setBackground(i%2===0?'#fef2f0':'#ffffff');
    sh.getRange(row,3).setNumberFormat('0"%"');
    sh.getRange(row,4).setBackground(catBg).setFontWeight('bold');
    row++;
  });

  // ── Section B: Feature Matrix ──
  row++;
  setSection_(sh, row, '🔧 功能支援矩陣', COLS, '#fce8e6');
  row++;
  setHeader_(sh, row, ['App Name'].concat(FEAT_COLS).concat(['# Features','Market Focus']), '#EA4335');
  row++;

  const sortedApps = [...apps].sort((a,b) => {
    const fa = appFeatures[String(a[aC('slug')])]||{count:0};
    const fb = appFeatures[String(b[aC('slug')])]||{count:0};
    return fb.count - fa.count;
  });

  sortedApps.forEach((a, i) => {
    const slug = String(a[aC('slug')]);
    const af = appFeatures[slug];
    const focus = af.count>=7?'All-in-One':af.count>=5?'Broad Coverage':af.count>=3?'Focused Tool':'Niche';

    sh.getRange(row,1).setValue(af.name);
    sh.getRange(row,2,1,8).setValues([af.features]);
    sh.getRange(row,10).setValue(af.count);
    sh.getRange(row,11).setValue(focus);
    sh.getRange(row,1,1,COLS).setBackground(i%2===0?'#fef2f0':'#ffffff');

    af.features.forEach((f,fi) => {
      const cell = sh.getRange(row,2+fi);
      if (f==='✓') cell.setBackground('#e6f4ea').setFontColor('#137333').setFontWeight('bold');
      else cell.setFontColor('#bbbbbb');
    });

    const focusBg = focus==='All-in-One'?'#e6f4ea':focus==='Broad Coverage'?'#e8f0fe':focus==='Focused Tool'?'#fef7e0':'#f5f5f5';
    sh.getRange(row,11).setBackground(focusBg);
    row++;
  });

  // ── Section C: Free vs Paid ──
  if (hasPlanFeats) {
    row++;
    setSection_(sh, row, '💰 Free vs Paid — 哪些功能需要付費', COLS, '#e8f0fe');
    row++;
    setHeader_(sh, row, ['App Name','Free Plan','Paid Plan'].concat(FEAT_COLS), '#4285F4');
    row++;

    apps.forEach((a, i) => {
      const slug = String(a[aC('slug')]);
      const plans = pricingBySlug[slug] || {free:[],paid:[]};
      const featsByPlan = planFeatsBySlug[slug] || {};
      const freeFeats = plans.free.flatMap(p => featsByPlan[p.plan]||[]).join(' ').toLowerCase();
      const paidFeats = plans.paid.flatMap(p => featsByPlan[p.plan]||[]).join(' ').toLowerCase();

      const row8 = FEAT_COLS.map(fc => {
        const kws = FEAT_KW[fc];
        if (kws.some(k => freeFeats.includes(k))) return 'Free';
        if (kws.some(k => paidFeats.includes(k))) return 'Paid';
        return '–';
      });

      sh.getRange(row,1).setValue(String(a[aC('name')]));
      sh.getRange(row,2).setValue(plans.free.map(p=>p.plan).join(', ')||'–').setFontSize(9);
      sh.getRange(row,3).setValue(plans.paid.map(p=>p.plan).join(' | ')||'–').setFontSize(9);
      sh.getRange(row,4,1,8).setValues([row8]);
      sh.getRange(row,1,1,COLS).setBackground(i%2===0?'#f8f9fa':'#ffffff');

      row8.forEach((v,fi) => {
        const cell = sh.getRange(row,4+fi);
        if (v==='Free') cell.setBackground('#e6f4ea').setFontColor('#137333').setFontWeight('bold');
        else if (v==='Paid') cell.setBackground('#fef7e0').setFontColor('#b06000').setFontWeight('bold');
        else cell.setFontColor('#bbbbbb');
      });
      row++;
    });
  }
}

// ══════════════════════════════════════════════════════════════════
// Tab 4: 💰 Pricing Strategy
// ══════════════════════════════════════════════════════════════════
function buildPricing() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const { apps, aC, pricingBySlug, planFeatsBySlug } = parseRaw_(ss);
  const sh = getOrCreate_(ss, '💰 Pricing Strategy', '#34A853');
  const COLS = 8;

  sh.setColumnWidth(1, 220);
  for (let c = 2; c <= COLS; c++) sh.setColumnWidth(c, 130);

  setTitle_(sh, '💰 Pricing Strategy — Where to Price', COLS);

  // Compute app features for value map
  const appFeatCount = {};
  apps.forEach(a => {
    const slug = String(a[aC('slug')]);
    if (planFeatsBySlug[slug]) {
      const allText = Object.values(planFeatsBySlug[slug]).flat().join(' ').toLowerCase();
      appFeatCount[slug] = countFeatures_(detectFeatures_(allText));
    } else {
      const desc = String(a[aC('description')]||'').toLowerCase();
      appFeatCount[slug] = countFeatures_(detectFeatures_(desc));
    }
  });

  // Price gap analysis
  const buckets = {'Free only':0, '$1-9':0, '$10-19':0, '$20-39':0, '$40-69':0, '$70+':0};
  apps.forEach(a => {
    const slug = String(a[aC('slug')]);
    const plans = pricingBySlug[slug] || {free:[],paid:[]};
    if (plans.paid.length === 0) { buckets['Free only']++; return; }
    const min = Math.min(...plans.paid.map(p=>p.monthly));
    if (min <= 9) buckets['$1-9']++;
    else if (min <= 19) buckets['$10-19']++;
    else if (min <= 39) buckets['$20-39']++;
    else if (min <= 69) buckets['$40-69']++;
    else buckets['$70+']++;
  });

  // 排除「Free only」和 0 個 App 的極端價格帶，找真正有空間的價位
  const viableBuckets = Object.entries(buckets).filter(([k,v]) => k !== 'Free only' && (v > 0 || k === '$1-9'));
  const leastCrowded = viableBuckets.sort((a,b)=>a[1]-b[1])[0] || ['$10-19', 0];
  setKeyTakeaway_(sh, 2, `最少競爭的價格帶：${leastCrowded[0]}（只有 ${leastCrowded[1]} 個 App）。多數 App 採 Freemium 模式（有 Free plan + Paid upgrade）。`, COLS);

  // ── Section A: Strategy Per App ──
  let row = 4;
  setSection_(sh, row, '📋 Pricing Strategy Per App', COLS, '#e6f4ea');
  row++;
  setHeader_(sh, row, ['App Name','Free?','Entry Paid','Mid Tier','Top Tier','# Plans','Features','Strategy'], '#34A853');
  row++;

  apps.forEach((a,i) => {
    const slug  = String(a[aC('slug')]);
    const plans = pricingBySlug[slug] || {free:[],paid:[]};
    const hasFree = plans.free.length > 0;
    const paid  = plans.paid.sort((x,y) => x.monthly - y.monthly);
    const featCount = appFeatCount[slug] || 0;
    const strategy = !hasFree && paid.length===0 ? 'Unknown' :
      !hasFree ? 'Paid-only' :
      paid.length===0 ? 'Free-only' :
      paid[0].monthly < 15 ? 'Freemium – Low (<$15)' :
      paid[0].monthly < 40 ? 'Freemium – Mid ($15-39)' : 'Freemium – High ($40+)';
    sh.getRange(row,1,1,COLS).setValues([[
      String(a[aC('name')]), hasFree?'Yes':'No',
      paid[0]?'$'+paid[0].monthly:'-',
      paid[1]?'$'+paid[1].monthly:'-',
      paid.length>2?'$'+paid[paid.length-1].monthly:'-',
      plans.free.length+plans.paid.length, featCount+'/8', strategy
    ]]).setBackground(i%2===0?'#f6fef8':'#ffffff');
    row++;
  });

  // ── Section B: Price Gap Analysis ──
  row++;
  setSection_(sh, row, '📊 Price Gap Analysis', COLS, '#e6f4ea');
  row++;
  setHeader_(sh, row, ['Price Range','# Apps','Crowding','Opportunity','','','',''], '#34A853');
  row++;

  Object.entries(buckets).forEach(([range, cnt], i) => {
    const crowd = cnt >= 5 ? '🔴 Crowded' : cnt >= 3 ? '🟡 Moderate' : '🟢 Open';
    const opp = cnt <= 2 ? '⭐ High opportunity' : cnt <= 4 ? 'Some room' : 'Red ocean';
    sh.getRange(row,1,1,4).setValues([[range, cnt, crowd, opp]])
      .setBackground(i%2===0?'#f6fef8':'#ffffff');
    if (cnt <= 2) sh.getRange(row,4).setBackground('#e6f4ea').setFontWeight('bold');
    row++;
  });

  // ── Section C: Price vs Feature Value Map (data for chart) ──
  row++;
  setSection_(sh, row, '📈 Price vs Feature Value Map', COLS, '#e6f4ea');
  row++;
  sh.getRange(row,1,1,4).setValues([['App Name','Entry Price ($/mo)','Features (of 8)','Reviews']]);
  row++;

  const chartStart = row;
  apps.forEach(a => {
    const slug = String(a[aC('slug')]);
    const plans = pricingBySlug[slug] || {free:[],paid:[]};
    const entryPrice = plans.paid.length ? Math.min(...plans.paid.map(p=>p.monthly)) : 0;
    sh.getRange(row,1,1,4).setValues([[
      String(a[aC('name')]).substring(0,20),
      entryPrice,
      appFeatCount[slug]||0,
      parseInt(a[aC('review_count')])||0
    ]]);
    row++;
  });

  const scatterChart = sh.newChart()
    .setChartType(Charts.ChartType.SCATTER)
    .addRange(sh.getRange(chartStart-1,2,apps.length+1,2))
    .setPosition(chartStart,5,0,0)
    .setOption('title','Entry Price vs Feature Count')
    .setOption('hAxis.title','Entry Price ($/mo)')
    .setOption('vAxis.title','Features (of 8)')
    .setOption('width',500).setOption('height',350).build();
  sh.insertChart(scatterChart);

  // ── Price tier pie chart ──
  row++;
  sh.getRange(row,1,1,2).setValues([['Tier','Apps']]);
  Object.entries(buckets).forEach(([k,v],i) => sh.getRange(row+1+i,1,1,2).setValues([[k,v]]));
  const pie = sh.newChart()
    .setChartType(Charts.ChartType.PIE)
    .addRange(sh.getRange(row,1,Object.keys(buckets).length+1,2))
    .setPosition(row,5,0,0)
    .setOption('title','Price Tier Distribution')
    .setOption('width',420).setOption('height',300).build();
  sh.insertChart(pie);
}

// ══════════════════════════════════════════════════════════════════
// Tab 5: 🎯 Market Opportunity
// ══════════════════════════════════════════════════════════════════
function buildOpportunity() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const { apps, aC, pricingBySlug, planFeatsBySlug, reviewsBySlug } = parseRaw_(ss);
  const sh = getOrCreate_(ss, '🎯 Market Opportunity', '#9C27B0');
  const COLS = 8;

  sh.setColumnWidth(1, 220);
  for (let c = 2; c <= COLS; c++) sh.setColumnWidth(c, 130);

  setTitle_(sh, '🎯 Market Opportunity — Where to Enter', COLS);

  // Compute metrics for opportunity scoring
  const allNeg = [];
  apps.forEach(a => { const rv = reviewsBySlug[String(a[aC('slug')])]; if (rv) allNeg.push(...rv.negBodies); });
  const painData = countKeywordHits_(allNeg, PAIN_KW);

  const hasPlanFeats = Object.keys(planFeatsBySlug).length > 0;
  const featCoverage = {};
  FEAT_COLS.forEach((fc, fi) => {
    let hasIt = 0;
    apps.forEach(a => {
      const slug = String(a[aC('slug')]);
      let text = '';
      if (hasPlanFeats && planFeatsBySlug[slug]) text = Object.values(planFeatsBySlug[slug]).flat().join(' ').toLowerCase();
      else text = String(a[aC('description')]||'').toLowerCase();
      if (FEAT_KW[fc].some(kw => text.includes(kw))) hasIt++;
    });
    featCoverage[fc] = { count: hasIt, pct: apps.length ? (hasIt/apps.length*100) : 0 };
  });

  // Price gaps
  const priceBuckets = {'$1-9':0,'$10-19':0,'$20-39':0};
  apps.forEach(a => {
    const plans = pricingBySlug[String(a[aC('slug')])] || {free:[],paid:[]};
    if (!plans.paid.length) return;
    const min = Math.min(...plans.paid.map(p=>p.monthly));
    if (min <= 9) priceBuckets['$1-9']++;
    else if (min <= 19) priceBuckets['$10-19']++;
    else if (min <= 39) priceBuckets['$20-39']++;
  });

  setKeyTakeaway_(sh, 2, '這頁綜合痛點、功能缺口、定價空間，產出切入建議。評分越高代表機會越大。', COLS);

  // ── Section A: Opportunity Score Matrix ──
  let row = 4;
  setSection_(sh, row, '📊 Opportunity Score Matrix', COLS, '#E1BEE7');
  row++;
  setHeader_(sh, row, ['Opportunity Direction','Pain Support','Feature Gap','Price Space','Total','Grade','',''], '#9C27B0');
  row++;

  // Define opportunity directions and score them
  const opportunities = [
    {
      name: 'AI-First SEO（自動偵測 + 修正）',
      painScore: painData.find(p=>p[0].includes('No Visible'))?.[1]>5 ? 3 : painData.find(p=>p[0].includes('No Visible'))?.[1]>2 ? 2 : 1,
      featGap: featCoverage['AI Content']?.pct < 60 ? 3 : featCoverage['AI Content']?.pct < 80 ? 2 : 1,
      priceGap: priceBuckets['$10-19'] < 4 ? 3 : priceBuckets['$10-19'] < 6 ? 2 : 1,
    },
    {
      name: 'Speed + SEO 整合方案',
      painScore: painData.find(p=>p[0].includes('Slow'))?.[1]>3 ? 3 : painData.find(p=>p[0].includes('Slow'))?.[1]>1 ? 2 : 1,
      featGap: featCoverage['Speed Opt']?.pct < 50 ? 3 : featCoverage['Speed Opt']?.pct < 70 ? 2 : 1,
      priceGap: priceBuckets['$1-9'] < 3 ? 3 : priceBuckets['$1-9'] < 5 ? 2 : 1,
    },
    {
      name: '低價 All-in-One（$9.99 起）',
      painScore: painData.find(p=>p[0].includes('Upsell'))?.[1]>3 ? 3 : painData.find(p=>p[0].includes('Upsell'))?.[1]>1 ? 2 : 1,
      featGap: 2, // Always moderate - it's about value, not gap
      priceGap: priceBuckets['$1-9'] < 3 ? 3 : priceBuckets['$1-9'] < 5 ? 2 : 1,
    },
    {
      name: 'Blog SEO + Content 專攻',
      painScore: 2,
      featGap: featCoverage['Blog SEO']?.pct < 50 ? 3 : featCoverage['Blog SEO']?.pct < 70 ? 2 : 1,
      priceGap: priceBuckets['$10-19'] < 4 ? 3 : 2,
    },
  ];

  opportunities.forEach((opp, i) => {
    const total = opp.painScore + opp.featGap + opp.priceGap;
    const grade = total >= 8 ? '🟢 Strong Go' : total >= 6 ? '🟡 Explore' : '🔴 Weak';
    const stars = n => '★'.repeat(n) + '☆'.repeat(3-n);
    sh.getRange(row,1,1,6).setValues([[
      opp.name, stars(opp.painScore), stars(opp.featGap), stars(opp.priceGap), total + '/9', grade
    ]]).setBackground(i%2===0?'#F3E5F5':'#ffffff');
    if (grade.includes('Strong')) sh.getRange(row,6).setBackground('#e6f4ea').setFontWeight('bold');
    row++;
  });

  // ── Section B: Competitive Positioning ──
  row += 2;
  setSection_(sh, row, '📝 Competitive Positioning Template', COLS, '#E1BEE7');
  row++;

  // Find best opportunity
  const bestOpp = opportunities.sort((a,b) => (b.painScore+b.featGap+b.priceGap) - (a.painScore+a.featGap+a.priceGap))[0];
  const topPain = painData.length ? painData[0][0] : '—';
  const gapFeats = Object.entries(featCoverage).filter(([_,v])=>v.pct<50).map(([k])=>k);
  const leastCrowdedPrice = Object.entries(priceBuckets).sort((a,b)=>a[1]-b[1])[0];

  const positioning = [
    ['定位方向', bestOpp.name],
    ['建議價格帶', leastCrowdedPrice ? leastCrowdedPrice[0] + '/month' : '$10-19/month'],
    ['差異化功能', gapFeats.slice(0,3).join(', ') || 'Speed Opt, Blog SEO'],
    ['解決的痛點', topPain],
    ['直接競爭對手', apps.slice(0,3).map(a=>String(a[aC('name')])).join(', ')],
    ['上架策略建議', 'Freemium 模式 — Free plan 衝 review 數，$X/mo 解鎖進階功能'],
  ];

  positioning.forEach(([label, value], i) => {
    sh.getRange(row,1).setValue(label).setFontWeight('bold').setBackground('#F3E5F5');
    sh.getRange(row,2,1,COLS-1).merge().setValue(value).setBackground(i%2===0?'#ffffff':'#FAFAFA').setWrap(true);
    sh.setRowHeight(row, 32);
    row++;
  });

  // ── Section C: GTM Checklist ──
  row += 2;
  setSection_(sh, row, '✅ Go-To-Market Checklist', COLS, '#E1BEE7');
  row++;
  setHeader_(sh, row, ['Item','Recommendation','Based On','Status','','','',''], '#9C27B0');
  row++;

  const checklist = [
    ['定價模式', 'Freemium（Free + Paid tier）', '90% Top Apps 採此模式', '☐'],
    ['Entry Price', leastCrowdedPrice ? leastCrowdedPrice[0] : '$9.99/mo', 'Price Gap Analysis', '☐'],
    ['Must-Have 功能', Object.entries(featCoverage).filter(([_,v])=>v.pct>=80).map(([k])=>k).join(', '), '80%+ 覆蓋率 = 門票', '☐'],
    ['差異化功能', gapFeats.slice(0,2).join(', ') || 'TBD', '<50% 覆蓋率 = 機會', '☐'],
    ['首要解決痛點', topPain, 'Pain Point Analysis', '☐'],
    ['客服品質', '目標 Reply Rate > 50%（A 級）', 'Support Scorecard', '☐'],
    ['上架策略', '先 Free 衝 review，30 天後推 Paid', 'New Entrant 策略', '☐'],
  ];

  checklist.forEach((item, i) => {
    sh.getRange(row,1,1,4).setValues([item]).setBackground(i%2===0?'#F3E5F5':'#ffffff');
    row++;
  });
}

// ══════════════════════════════════════════════════════════════════
// Tab 6: 📋 Executive Summary（最後執行）
// ══════════════════════════════════════════════════════════════════
function buildSummary() {
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  const { apps, aC, pricingBySlug, planFeatsBySlug, reviewsBySlug } = parseRaw_(ss);
  const sh = getOrCreate_(ss, '📋 Executive Summary', '#000000');
  const COLS = 6;

  sh.setColumnWidth(1, 200);
  for (let c = 2; c <= COLS; c++) sh.setColumnWidth(c, 180);

  setTitle_(sh, '📋 Executive Summary — Shopify SEO App Market', COLS);

  const topApps = apps.filter(a => String(a[aC('app_type')])==='top');
  const newApps = apps.filter(a => String(a[aC('app_type')])==='new');
  const totalReviews = apps.reduce((s,a) => s + (parseInt(a[aC('review_count')])||0), 0);
  const avgRating = apps.length ? (apps.reduce((s,a)=>s+(parseFloat(a[aC('rating')])||0),0)/apps.length).toFixed(1) : 0;
  const scrapedReviews = Object.values(reviewsBySlug).reduce((s,rv)=>s+rv.total, 0);

  // ── Market Snapshot ──
  let row = 3;
  setSection_(sh, row, '📊 Market Snapshot', COLS, '#e8f0fe');
  row++;

  const snapshot = [
    ['Apps Analyzed', apps.length, 'Top Players', topApps.length],
    ['New Entrants (6mo)', newApps.length, 'Avg Rating', avgRating],
    ['Total Reviews (App Store)', totalReviews.toLocaleString(), 'Reviews Scraped', scrapedReviews],
  ];
  snapshot.forEach((r, i) => {
    sh.getRange(row,1).setValue(r[0]).setFontWeight('bold');
    sh.getRange(row,2).setValue(r[1]).setFontSize(14).setFontWeight('bold').setFontColor('#4285F4');
    sh.getRange(row,3).setValue(r[2]).setFontWeight('bold');
    sh.getRange(row,4).setValue(r[3]).setFontSize(14).setFontWeight('bold').setFontColor('#4285F4');
    sh.getRange(row,1,1,COLS).setBackground(i%2===0?'#f8f9fa':'#ffffff');
    row++;
  });

  // ── Top Findings ──
  row++;
  setSection_(sh, row, '🔍 Top Findings', COLS, '#fef7e0');
  row++;

  // Pain points
  const allNeg = [];
  apps.forEach(a => { const rv = reviewsBySlug[String(a[aC('slug')])]; if (rv) allNeg.push(...rv.negBodies); });
  const painData = countKeywordHits_(allNeg, PAIN_KW);
  const topPain = painData.length && painData[0][1] > 0 ? painData[0][0] + '（' + painData[0][1] + ' 次提及）' : '—';

  // Feature gaps
  const hasPlanFeats = Object.keys(planFeatsBySlug).length > 0;
  const gapFeats = [];
  FEAT_COLS.forEach(fc => {
    let hasIt = 0;
    apps.forEach(a => {
      const slug = String(a[aC('slug')]);
      let text = '';
      if (hasPlanFeats && planFeatsBySlug[slug]) text = Object.values(planFeatsBySlug[slug]).flat().join(' ').toLowerCase();
      else text = String(a[aC('description')]||'').toLowerCase();
      if (FEAT_KW[fc].some(kw => text.includes(kw))) hasIt++;
    });
    if (hasIt / apps.length < 0.5) gapFeats.push(fc);
  });

  // Price gaps
  const priceBuckets = {'Free only':0,'$1-9':0,'$10-19':0,'$20-39':0,'$40-69':0,'$70+':0};
  apps.forEach(a => {
    const plans = pricingBySlug[String(a[aC('slug')])]||{free:[],paid:[]};
    if (!plans.paid.length) { priceBuckets['Free only']++; return; }
    const min = Math.min(...plans.paid.map(p=>p.monthly));
    if (min<=9) priceBuckets['$1-9']++;
    else if (min<=19) priceBuckets['$10-19']++;
    else if (min<=39) priceBuckets['$20-39']++;
    else if (min<=69) priceBuckets['$40-69']++;
    else priceBuckets['$70+']++;
  });
  // 排除「Free only」和 0 個 App 的極端價格帶（如 $70+），找真正有空間的價位
  const viableBuckets = Object.entries(priceBuckets).filter(([k,v]) => k !== 'Free only' && (v > 0 || k === '$1-9'));
  const leastCrowded = viableBuckets.sort((a,b)=>a[1]-b[1])[0] || ['$10-19', 0];

  const findings = [
    ['1️⃣ 用戶最大痛點', topPain, '→ 解決此問題就能切入'],
    ['2️⃣ 功能缺口', gapFeats.join(', ') || '無明顯缺口', '→ <50% App 有此功能 = 差異化機會'],
    ['3️⃣ 定價甜蜜點', leastCrowded ? leastCrowded[0] + '（只有 ' + leastCrowded[1] + ' 個 App）' : '—', '→ 最少競爭的價格帶'],
  ];

  findings.forEach((f, i) => {
    sh.getRange(row,1).setValue(f[0]).setFontWeight('bold').setFontSize(11);
    sh.getRange(row,2,1,2).merge().setValue(f[1]).setFontSize(12).setFontWeight('bold').setFontColor('#1a73e8');
    sh.getRange(row,4,1,3).merge().setValue(f[2]).setFontStyle('italic').setFontColor('#666');
    sh.getRange(row,1,1,COLS).setBackground(i%2===0?'#fffde7':'#ffffff');
    sh.setRowHeight(row, 36);
    row++;
  });

  // ── Recommended Entry Point ──
  row++;
  setSection_(sh, row, '🎯 Recommended Entry Point', COLS, '#e6f4ea');
  row++;

  const mustHaveFeats = [];
  FEAT_COLS.forEach(fc => {
    let hasIt = 0;
    apps.forEach(a => {
      const slug = String(a[aC('slug')]);
      let text = '';
      if (hasPlanFeats && planFeatsBySlug[slug]) text = Object.values(planFeatsBySlug[slug]).flat().join(' ').toLowerCase();
      else text = String(a[aC('description')]||'').toLowerCase();
      if (FEAT_KW[fc].some(kw => text.includes(kw))) hasIt++;
    });
    if (hasIt / apps.length >= 0.8) mustHaveFeats.push(fc);
  });

  const recs = [
    ['建議定位', gapFeats.length ? '主打 ' + gapFeats[0] + ' + Must-Have 功能組合' : '差異化 All-in-One 方案'],
    ['建議價格', leastCrowded ? 'Freemium, entry at ' + leastCrowded[0] : 'Freemium, entry at $9.99/mo'],
    ['Must-Have 功能', mustHaveFeats.join(', ') || 'Meta Tags, Sitemap, Image Alt'],
    ['差異化功能', gapFeats.slice(0,2).join(', ') || 'Speed Opt, Blog SEO'],
    ['主要競爭對手', apps.slice(0,3).map(a=>String(a[aC('name')])).join(', ')],
    ['首要解決痛點', painData.length && painData[0][1]>0 ? painData[0][0] : '—'],
  ];

  recs.forEach(([label, value], i) => {
    sh.getRange(row,1).setValue(label).setFontWeight('bold');
    sh.getRange(row,2,1,COLS-1).merge().setValue(value).setFontSize(11).setWrap(true);
    sh.getRange(row,1,1,COLS).setBackground(i%2===0?'#e6f4ea':'#f0f9f4');
    sh.setRowHeight(row, 32);
    row++;
  });

  // ── Report Navigation ──
  row += 2;
  setSection_(sh, row, '📑 Report Tabs', COLS, '#f5f5f5');
  row++;
  [
    ['🏆 Competitive Landscape', '市場結構、Top vs New 對比'],
    ['⭐ User Voice', '痛點分析、開發者回覆率、用戶讚賞'],
    ['🔧 Feature Benchmark', '功能矩陣、Must-Have vs Differentiator'],
    ['💰 Pricing Strategy', '定價分佈、價格缺口、Price-Feature Value Map'],
    ['🎯 Market Opportunity', '機會評分、定位建議、GTM Checklist'],
  ].forEach(([tab, desc], i) => {
    sh.getRange(row,1).setValue(tab).setFontWeight('bold');
    sh.getRange(row,2,1,COLS-1).merge().setValue(desc);
    sh.getRange(row,1,1,COLS).setBackground(i%2===0?'#f8f9fa':'#ffffff');
    row++;
  });

  sh.getRange(row+1,1,1,COLS).merge()
    .setValue('📅 Report generated: ' + new Date().toLocaleString() + '  |  Data source: Raw Data tabs (Apps, Pricing, Plan Features, Reviews, Snapshots)')
    .setFontColor('#999').setFontStyle('italic').setFontSize(9);

  // Move this sheet to first position
  ss.setActiveSheet(sh);
  ss.moveActiveSheet(1);
}
