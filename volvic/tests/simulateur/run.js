// Banc de test : pilote le simulateur officiel NumWorks (Epsilon) dans Chromium headless.
// Usage : node run.js config.json
// config = { scripts: [{name, file}], lock: true, steps: [...], out: "dir" }
// steps : {t:"type", v:"12.5"} | {t:"key", k:"exe"} | {t:"wait", ms} | {t:"shot", n:"nom"}
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const CHAR = {
  '0': 'zero', '1': 'one', '2': 'two', '3': 'three', '4': 'four', '5': 'five',
  '6': 'six', '7': 'seven', '8': 'eight', '9': 'nine', '.': 'dot', '-': 'minus',
  '+': 'plus', '*': 'multiplication', '/': 'division', '(': 'left-parenthesis',
  ')': 'right-parenthesis', '^': 'power',
};

(async () => {
  const cfg = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
  const out = cfg.out || 'out';
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 900, height: 1000 }, deviceScaleFactor: 1 });
  const logs = [];
  page.on('console', (m) => logs.push('[console] ' + m.text()));
  page.on('pageerror', (e) => logs.push('[pageerror] ' + e.message));
  await page.goto('file://' + path.resolve(__dirname, 'sim.html') + (cfg.lang ? '' : ''));
  await page.waitForFunction(() => window.SIM !== undefined, null, { timeout: 60000 });
  await page.evaluate(() => window.SIM.whenLoaded());
  const args = [];
  for (const s of cfg.scripts || []) {
    const content = fs.readFileSync(s.file, 'utf8');
    args.push('--code-script', s.name + ':' + content);
  }
  if (cfg.lock !== false) args.push('--code-lock-on-console');
  args.push('--open-app', 'code');
  await page.evaluate(async (a) => {
    window.SIM.language = 'fr';
    window.SIM.arguments = a;
    await window.SIM.reset();
    await window.SIM.whenLoaded();
  }, args);
  await page.waitForTimeout(cfg.bootWait || 1500);

  const press = async (k) => {
    await page.evaluate((k) => window.SIM.keys.down(k), k);
    await page.waitForTimeout(cfg.keyDown || 40);
    await page.evaluate((k) => window.SIM.keys.up(k), k);
    await page.waitForTimeout(cfg.keyGap || 60);
  };
  let n = 0;
  for (const st of cfg.steps || []) {
    if (st.t === 'type') {
      for (const ch of String(st.v)) {
        if (!CHAR[ch]) throw new Error('caractere non gere: ' + ch);
        await press(CHAR[ch]);
      }
    } else if (st.t === 'key') {
      await press(st.k);
    } else if (st.t === 'line') { // saisie + EXE
      for (const ch of String(st.v)) await press(CHAR[ch]);
      await press('exe');
      await page.waitForTimeout(st.ms || 250);
    } else if (st.t === 'wait') {
      await page.waitForTimeout(st.ms);
    } else if (st.t === 'shot') {
      n++;
      const b64 = await page.evaluate(async () => {
        const blob = await window.SIM.screenshot({ to: 'blob' });
        const buf = new Uint8Array(await blob.arrayBuffer());
        let s = '';
        for (let i = 0; i < buf.length; i++) s += String.fromCharCode(buf[i]);
        return btoa(s);
      });
      const f = path.join(out, String(n).padStart(3, '0') + '_' + (st.n || 'shot') + '.png');
      fs.writeFileSync(f, Buffer.from(b64, 'base64'));
      console.log('shot', f);
    }
  }
  if (logs.length) console.log(logs.join('\n'));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
