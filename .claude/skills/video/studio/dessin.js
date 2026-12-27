// Photographie un plan dessiné, image par image. Lancé par dessin.py.
const { chromium } = require('playwright');
const { pathToFileURL } = require('url');
const { writeFileSync } = require('fs');

const { page: fichier, dossier, largeur, hauteur, echelle, ips, images } = JSON.parse(process.argv[2]);

(async () => {
  const navigateur = await chromium.launch();
  try {
    const page = await navigateur.newPage({ viewport: { width: largeur, height: hauteur } });
    const erreurs = [];
    page.on('pageerror', e => erreurs.push(e.message));
    page.on('requestfailed', r => erreurs.push('fichier introuvable : ' + r.url()));
    await page.addInitScript(() => {
      // Le hasard est fixé et le temps arrêté : chaque lancement donne le même dessin.
      let graine = 1;
      Math.random = () => ((graine = (graine * 16807) % 2147483647) - 1) / 2147483646;
      const pause = new CSSStyleSheet();
      pause.replaceSync('*,*::before,*::after{animation-play-state:paused!important;transition:none!important}');
      document.adoptedStyleSheets = [pause];
    });
    await page.goto(pathToFileURL(fichier).href);
    await page.evaluate(async () => {
      await document.fonts.ready;
      await Promise.all([...document.images].map(i => i.decode().catch(() => {})));
      window.__animations = document.getAnimations();
    });
    const cdp = await page.context().newCDPSession(page);
    const cadre = { x: 0, y: 0, width: largeur, height: hauteur, scale: echelle };
    for (const n of images) {
      await page.evaluate(t => {
        for (const a of window.__animations) a.currentTime = t * 1000;
        for (const s of document.querySelectorAll('svg')) { s.pauseAnimations(); s.setCurrentTime(t); }
        if (typeof window.image === 'function') window.image(t);
      }, n / ips);
      const { data } = await cdp.send('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true, clip: cadre });
      writeFileSync(`${dossier}/${String(n).padStart(5, '0')}.png`, Buffer.from(data, 'base64'));
    }
    if (erreurs.length) throw new Error([...new Set(erreurs)].join('\n'));
  } finally {
    await navigateur.close();
  }
})().catch(e => { console.error(e.message); process.exit(1); });
