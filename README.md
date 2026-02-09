# BugSqaudLauncher

> A sleek and modern Electron-based game launcher for managing and launching WTF.

---

## 📦 Features

- Launch WTF with one click  
- Minimize, close, or control the app window directly from the UI  
- View game stats (coming soon)  
- Fully customizable UI (themes, buttons, panels)  
- Easy-to-run via npm

*Future updates may include animated overlays and interactive UI elements.*

---

## How to Run

1. Clone the repository:
   ```bash
   git clone https://github.com/unclemelo/BugSqaudLauncher.git
   ```
2. Navigate to the project folder:
   ```bash
   cd BugSqaudLauncher
   ```
3. Install dependencies:
   ```bash
   npm install
   ```
4. Start the Electron app:
   ```bash
   npm run start
   ```

> Once started, the launcher window should appear. Use the buttons to interact with your game.  

**GIF Placeholder:**  
![Launcher demo GIF](./assets/demo.gif)  

---

## 🖼 Screenshots

**Main Window:**  
![Main Window Screenshot](./assets/main-window.png)   

---

## 🔧 Configuration

You can modify the following files to customize the launcher:

- `preload.js` – Exposes game control functions to the renderer  
- `main.js` – Handles Electron main process and window events  

---

## 🛠 Troubleshooting

- **Launcher doesn’t start:** Ensure all dependencies are installed (`npm install`)  
- **Game doesn’t launch:** Verify the game path in `main.js`  
- **Electron errors:** Check the console for details and ensure Node.js is updated  

---

## 📌 Future Plans

- Add animated launch sequences  
- Implement real-time game stats  
- Support for multiple games  
- Dark and light theme toggle  
