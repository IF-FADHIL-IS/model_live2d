const fs = require('fs');
fs.writeFileSync('C:\\Users\\LENOVO X13\\Downloads\\OHTO_AI_LIVE2D\\langcore-live2d-studio\\assets\\ohto-ai\\work\\min.log', 'started\n');
const { app } = require('electron');
app.whenReady().then(() => {
  fs.appendFileSync('C:\\Users\\LENOVO X13\\Downloads\\OHTO_AI_LIVE2D\\langcore-live2d-studio\\assets\\ohto-ai\\work\\min.log', 'ready\n');
  app.quit();
});
