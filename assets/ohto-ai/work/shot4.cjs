const fs = require('fs');
const path = require('path');
const { app, BrowserWindow } = require('electron');

const work = 'C:\\Users\\LENOVO X13\\Downloads\\OHTO_AI_LIVE2D\\langcore-live2d-studio\\assets\\ohto-ai\\work';
const LOG = path.join(work, 'shot.log');
const log = (s) => fs.appendFileSync(LOG, `${s}\n`);

const url = process.argv[2] || 'http://127.0.0.1:5179/?char=ohto-ai';
const out = process.argv[3] || path.join(work, 'shot.png');
const waitMs = Number(process.argv[4] || 9000);
const width = Number(process.argv[5] || 1440);
const height = Number(process.argv[6] || 900);

fs.writeFileSync(LOG, `start url=${url} out=${out}\n`);
process.on('uncaughtException', (e) => log(`uncaught ${e.stack}`));

app.whenReady().then(async () => {
  log('ready');
  const win = new BrowserWindow({
    width,
    height,
    show: false,
    webPreferences: { backgroundThrottling: false },
  });
  win.webContents.on('console-message', (_e, level, message) => log(`[console:${level}] ${message}`));
  win.webContents.on('render-process-gone', (_e, d) => log(`render gone ${JSON.stringify(d)}`));
  await win.loadURL(url);
  log('loaded');
  await new Promise((r) => setTimeout(r, waitMs));
  const img = await win.webContents.capturePage();
  fs.writeFileSync(out, img.toPNG());
  log(`saved ${out} ${img.getSize().width}x${img.getSize().height}`);
  app.quit();
}).catch((e) => log(`error ${e.stack}`));
