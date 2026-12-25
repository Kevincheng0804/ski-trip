// 把 Firebase 包成網頁原本用的資料庫介面（db / user / assets / sample）
import { initializeApp } from 'firebase/app';
import { getAuth, GoogleAuthProvider, onAuthStateChanged, signInWithPopup, signOut } from 'firebase/auth';
import { initializeFirestore, persistentLocalCache, persistentMultipleTabManager, doc, collection, query, orderBy, limit, getDoc, getDocs, setDoc, updateDoc, deleteDoc, onSnapshot } from 'firebase/firestore';

// 這組設定本來就會公開；資料由 firestore.rules 保護
const app = initializeApp({
  apiKey: 'AIzaSyCwT5Wbgo20hzvNSbgLvpYQX8RihHPWXok',
  authDomain: 'ski-trip-1ac82.firebaseapp.com',
  projectId: 'ski-trip-1ac82',
  storageBucket: 'ski-trip-1ac82.firebasestorage.app',
  messagingSenderId: '99421499604',
  appId: '1:99421499604:web:2e32fb5fb92b149e394b41'
});
const SCAN_URL = 'https://script.google.com/macros/s/AKfycbzqjVmF73XnQ-24EXvh7aZ3BtqWaGHlnlcR-QyWreuE-BZ8A92l_KkD8oqrmsq7Gnl4Lw/exec';
const auth = getAuth(app);
const fs = initializeFirestore(app, { ignoreUndefinedProperties: true, localCache: persistentLocalCache({ tabManager: persistentMultipleTabManager() }) });

/* ---- 資料庫 ---- */
const meta = m => ({ fromCache: m.fromCache && navigator.onLine });
const dSnap = s => ({ id: s.id, exists: s.exists(), data: () => s.data(), metadata: meta(s.metadata) });
const qSnap = s => ({ size: s.size, docs: s.docs.map(d => ({ id: d.id, exists: true, data: () => d.data() })), metadata: meta(s.metadata) });
// 沒網路時 Firestore 會先存在手機、連線後自動補傳，但 Promise 要等連線才完成；這裡不讓畫面卡住
const settle = p => Promise.race([p, new Promise(ok => setTimeout(ok, navigator.onLine ? 6000 : 50))]);
const docApi = r => ({
  id: r.id,
  get: () => getDoc(r).then(dSnap),
  set: d => settle(setDoc(r, d)),
  update: d => settle(updateDoc(r, d)),
  delete: () => settle(deleteDoc(r)),
  onSnapshot: (ok, no) => onSnapshot(r, s => ok(dSnap(s)), e => { console.warn(r.path, e.code); no && no(e); })
});
const colApi = (path, cons = []) => {
  const c = collection(fs, path), q = () => query(c, ...cons);
  return {
    add: async d => { const r = doc(c); await settle(setDoc(r, d)); return docApi(r); },
    doc: id => docApi(doc(c, id)),
    orderBy: (f, dir) => colApi(path, [...cons, orderBy(f, dir)]),
    limit: n => colApi(path, [...cons, limit(n)]),
    get: () => getDocs(q()).then(qSnap),
    onSnapshot: (ok, no) => onSnapshot(q(), s => ok(qSnap(s)), e => { console.warn(path, e.code); no && no(e); })
  };
};
const db = { doc: p => docApi(doc(fs, p)), collection: p => colApi(p) };

/* ---- 照片：縮小後存進資料庫（免費方案沒有檔案空間） ---- */
async function shrink(file, side, q) {
  const url = URL.createObjectURL(file), im = new Image();
  try {
    await new Promise((ok, no) => { im.onload = ok; im.onerror = () => no(Object.assign(new Error('這張照片打不開，換一張試試。'), { code: 'unsupported_type' })); im.src = url; });
    const k = Math.min(1, side / Math.max(im.naturalWidth, im.naturalHeight)), c = document.createElement('canvas');
    c.width = Math.max(1, Math.round(im.naturalWidth * k)); c.height = Math.max(1, Math.round(im.naturalHeight * k));
    const g = c.getContext('2d'); g.fillStyle = '#fff'; g.fillRect(0, 0, c.width, c.height); g.drawImage(im, 0, 0, c.width, c.height);
    return c.toDataURL('image/jpeg', q);
  } finally { URL.revokeObjectURL(url); }
}
const cache = {};
const assets = {
  async upload(file) {
    let d; for (const [s, q] of [[1400, .7], [1100, .6], [800, .5]]) { d = await shrink(file, s, q); if (d.length < 700000) break; }
    const r = doc(collection(fs, 'photos')); cache[r.id] = Promise.resolve(d);
    await settle(setDoc(r, { d, by: auth.currentUser.uid, at: Date.now() }));
    return { id: r.id };
  },
  delete: id => { delete cache[id]; return settle(deleteDoc(doc(fs, 'photos', id))); }
};
const photo = id => cache[id] = cache[id] || getDoc(doc(fs, 'photos', id)).then(s => {
  const d = s.exists() && String(s.data().d || ''); if (!/^data:image\/jpeg;base64,/.test(d)) throw new Error('no photo'); return d;
}).catch(e => { delete cache[id]; throw e; });
window.loadPhoto = (img, id) => { img.removeAttribute('src'); photo(id).then(d => { img.src = d; }, () => { img.alt = '照片讀不到'; }); };
const fill = n => { if (n.nodeType === 1) for (const i of [...(n.matches('img[data-ph]') ? [n] : []), ...n.querySelectorAll('img[data-ph]')]) if (!i.src) window.loadPhoto(i, i.dataset.ph); };
new MutationObserver(l => l.forEach(m => m.addedNodes.forEach(fill))).observe(document.body, { childList: true, subtree: true });

/* ---- 小票辨識：交給 Apps Script → Gemini ---- */
const err = (code, message) => Object.assign(new Error(message || code), { code });
const sample = {
  async scan(file, accurate, kind) {
    const pass = localStorage.getItem('scan-pass'); if (!pass) throw err('need_pass');
    if (!navigator.onLine) throw err('offline');
    const image = (await shrink(file, 1600, .85)).split(',')[1];
    const ac = new AbortController(), t = setTimeout(() => ac.abort(), accurate ? 150000 : 60000);
    let r;
    // 用純文字送，瀏覽器才不會先送一個 Apps Script 不支援的預檢請求
    try { r = await (await fetch(SCAN_URL, { method: 'POST', body: JSON.stringify({ pass, image, accurate: !!accurate, kind: kind || 'receipt' }), signal: ac.signal })).json(); }
    catch (e) { throw err('network'); } finally { clearTimeout(t); }
    if (!r || !r.ok) throw err(r && /通關碼/.test(r.message) ? 'bad_pass' : 'scan_failed', r && r.message);
    return r.data;
  }
};

/* ---- 登入 ---- */
let had = false;
const signed = new Promise(ok => onAuthStateChanged(auth, u => {
  window.SIGNED_OUT = !u;
  if (u) { had = true; ok(u); } else if (had) location.reload();
  window.regate && window.regate();
}));
window.googleLogin = () => signInWithPopup(auth, new GoogleAuthProvider());
window.googleLogout = () => signOut(auth);
const parts = { db, assets, sample, user: { id: async () => (await signed).uid } };
window.backendReady(async n => { await signed; return parts[n]; });
