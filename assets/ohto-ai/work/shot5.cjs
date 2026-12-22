const fs = require('fs');
const LOG = 'C:\\Users\\LENOVO X13\\Downloads\\OHTO_AI_LIVE2D\\langcore-live2d-studio\\assets\\ohto-ai\\work\\min2.log';
const log = (s) => fs.appendFileSync(LOG, `${s}\n`);
fs.writeFileSync(LOG, 'started\n');
const { app, BrowserWindow } = require('electron');
process.on('uncaughtException', (e) => log(`uncaught ${e.stack}`));
app.whenReady().then(async () => {
  log('ready');
  const win = new BrowserWindow({ width: 800, height: 600, show: false, webPreferences: { backgroundThrottling: false } });
  log('window');
  await win.loadURL('http://127.0.0.1:5179/?char=ohto-ai');
  log('loaded');
  await new Promise((r) => setTimeout(r, 8000));
  const img = await win.webContents.capturePage();
  log(`captured ${img.getSize().width}x${img.getSize().height}`);
  fs.writeFileSync('C:\\Users\\LENOVO X13\\Downloads\\OHTO_AI_LIVE2D\\langcore-live2d-studio\\assets\\ohto-ai\\work\\min2.png', img.toPNG());
  log('saved');
  app.quit();
});
