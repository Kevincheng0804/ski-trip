# 旅行手帳

行程、每日路線、清單、分帳和個人花費的網頁 App。資料存在 Firebase Firestore，網頁放在 GitHub Pages。

- `index.html`：畫面和功能
- `src/fb.js` → `firebase.js`：Firebase 登入、資料庫、照片、小票辨識。改完要重新打包：
  `npx esbuild src/fb.js --bundle --format=esm --minify --target=safari15 --outfile=firebase.js`
- `sw.js`：離線可用。每次改版都要把裡面的 `V` 換掉
- `firestore.rules`：資料庫的存取規則，要貼到 Firebase 主控台才會生效
- `apps-script/`：小票辨識（Google Apps Script + Gemini）

金鑰、通關碼和行程內容都不放在這個 repo。
