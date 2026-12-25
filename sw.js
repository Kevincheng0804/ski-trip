// 離線可用：網頁本體先存在手機。改版時把 V 換掉，使用者會看到「有新版本」
// 改版時，index.html「每日」頁最下面的「第幾版」也要一起改
const V = 'v29';
const SHELL = ['./', 'index.html', 'firebase.js', 'offline-scan.js', 'manifest.webmanifest', 'icon-192.png', 'icon-180.png', 'icon-512.png',
  'subway/pos.json', ...['all', 'simple', 'H', 'M', 'E', 'T', 'S', 'K'].map(k => 'subway/' + k + '.png')];
self.addEventListener('install', e => e.waitUntil(caches.open('app-' + V).then(c => c.addAll(SHELL.map(u => new Request(u, { cache: 'reload' }))))));
self.addEventListener('message', e => { if (e.data === 'go') self.skipWaiting(); });
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(n => (n.startsWith('app-') && n !== 'app-' + V) || n === 'subway-1').map(n => caches.delete(n)))).then(() => self.clients.claim())));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url); if (e.request.method !== 'GET') return;
  if (/\/subway\.html$/.test(u.pathname)) return; // 地鐵圖頁面一律拿最新的
  if (u.origin === location.origin) {
    e.respondWith(caches.open('app-' + V).then(async c => (await c.match(e.request, { ignoreSearch: true })) || (e.request.mode === 'navigate' && await c.match('index.html')) || fetch(e.request)));
  } else if (/^fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)) {
    e.respondWith(caches.open('fonts').then(async c => { const m = await c.match(e.request); if (m) return m; const r = await fetch(e.request); if (r.ok || r.type === 'opaque') c.put(e.request, r.clone()); return r; }));
  }
});
