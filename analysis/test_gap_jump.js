// Logic check for markGapJumpArrows in nifty-chart-core.js (extracted and run in isolation)
const src = require('fs').readFileSync(__dirname + '/../src/nifty_algo/api/static/js/nifty-chart-core.js', 'utf8');
const start = src.indexOf('const GAP_JUMP_MIN_LAKH');
const end = src.indexOf('/** Prefer exchange 1-minute bars');
eval(src.slice(start, end) + ';globalThis.f=markGapJumpArrows');
const mk = (a) => a.map((v, i) => ({ x: new Date(2026, 10, 30, 9, 15 + 5 * i), volDiff: v }));
const cases = [
  ['30 Nov: 91.5 -> 383.3', [0, 20, 55, 91.5, 383.3, 400]],
  ['27 Nov: 5.5 -> 243.6', [0, 5.5, 243.6, -26]],
  ['26 Nov: 24.2 -> 479.6', [0, 24.2, 24.2, 24.2, 479.6, 497]],
  ['3 Dec: -27.6 -> 155.2 (flip)', [0, -27.6, -27.6, 155.2, -79.4]],
  ['4 Dec: 32.8 -> -116.7 (flip)', [0, 36.2, 32.8, -116.7, -116.7]],
  ['-50 -> -300 (PE side grows)', [0, -50, -300]],
  ['-300 -> -120 (shrinks, no arrow)', [0, -300, -120]],
  ['small 10 -> 60 (<100, no arrow)', [0, 10, 60]],
  ['+40% only 100 -> 139 (no arrow)', [0, 100, 139]],
  ['two jumps, first only', [0, 10, 150, 160, 400]],
];
for (const [name, vals] of cases) {
  const c = mk(vals);
  f(c, 'Lakhs');
  console.log(name.padEnd(40), JSON.stringify(c.map((x, i) => (x.gapJump ? `candle#${i}: ${x.gapJumpFrom}->${x.volDiff}` : null)).filter(Boolean)));
}
