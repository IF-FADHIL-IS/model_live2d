const fs = require('fs');
const path = require('path');
const { app, BrowserWindow } = require('electron');

const work = __dirname;
const LOG = path.join(work, 'shot_repo.log');
const log = (s) => fs.appendFileSync(LOG, `${s}\n`);

const url = process.env.SHOT_URL || 'http://127.0.0.1:5180/?char=ohto-ai';
const outDir = process.env.SHOT_OUTDIR || path.join(work, 'final_review', 'browser_after');
const waitMs = Number(process.env.SHOT_WAIT || 9000);
const width = Number(process.env.SHOT_W || 1440);
const height = Number(process.env.SHOT_H || 900);
const posesFile = process.env.SHOT_POSES_FILE || path.join(work, 'poses.json');
const poses = JSON.parse(fs.readFileSync(posesFile, 'utf8'));

fs.mkdirSync(outDir, { recursive: true });
fs.writeFileSync(LOG, `start url=${url} poses=${poses.length}\n`);
process.on('uncaughtException', (e) => { log(`uncaught ${e.stack}`); try { app.quit(); } catch {} });
setTimeout(() => { log('watchdog quit'); try { app.quit(); } catch { process.exit(1); } }, 180000).unref?.();

app.commandLine.appendSwitch('disable-http-cache');
app.whenReady().then(async () => {
  log('ready');
  const win = new BrowserWindow({
    width,
    height,
    show: false,
    webPreferences: { backgroundThrottling: false },
  });
  win.webContents.on('console-message', (event) => {
    try {
      log(`[console] ${event.message ?? JSON.stringify(event)}`);
    } catch {
      log('[console] <unreadable>');
    }
  });
  win.webContents.on('render-process-gone', (_e, d) => log(`render gone ${JSON.stringify(d)}`));
  await win.loadURL(url);
  log('loaded');
  await new Promise((r) => setTimeout(r, waitMs));
  await win.webContents.executeJavaScript(`
    window.set = (pairs) => {
      const inputs = [...document.querySelectorAll('input[type=range]')];
      const out = [];
      for (let i = 0; i < pairs.length; i += 2) {
        const label = pairs[i];
        const value = pairs[i + 1];
        const el = inputs.find((e) => e.getAttribute('aria-label') === label);
        if (!el) { out.push([label, 'missing']); continue; }
        const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set;
        setter.call(el, String(value));
        el.dispatchEvent(new Event('input', { bubbles: true }));
        el.dispatchEvent(new Event('change', { bubbles: true }));
        out.push([label, value]);
      }
      return out;
    };
    window.clickText = (text) => {
      const els = [...document.querySelectorAll('button')];
      const el = els.find((e) => (e.textContent || '').trim() === text);
      if (el) { el.click(); return true; }
      return false;
    };
    1;
  `);
  for (const pose of poses) {
    if (pose.js) {
      const res = await win.webContents.executeJavaScript(pose.js);
      log(`pose ${pose.name}: ${JSON.stringify(res)}`);
    }
    await new Promise((r) => setTimeout(r, 1200));
    const img = await win.webContents.capturePage();
    const out = path.join(outDir, `${pose.name}.png`);
    fs.writeFileSync(out, img.toPNG());
    log(`saved ${out}`);
  }
  app.quit();
}).catch((e) => log(`error ${e.stack}`));
