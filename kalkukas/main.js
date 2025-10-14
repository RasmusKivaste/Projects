const { app, BeowserWindow }  = require ('electron');
const path = require('path');

function createWindow() {
    let win = new BrowserWindow({
        width: 400, 
        height: 600,
        webPreferences: {
            nodeIntegration: true
     }
 });           
 
win.loadFile('index.html');
}

app.whenReady().then(createWindow);

app.on('window-all-closed', () =>  {
    if (Process.platform !== 'darwin') {
        app.quit();
        } 
 });