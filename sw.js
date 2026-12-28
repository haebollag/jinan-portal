/* 진안군 생활 포털 서비스워커 — 네트워크 우선(network-first), 오프라인일 때만 캐시 사용.
 * 같은 출처(same-origin) GET만 다룬다. 외부 앱 링크는 건드리지 않는다.
 * apps.json 은 HTTP 캐시를 건너뛰고(no-store) 매번 새로 받는다.
 */
const CACHE = 'jinan-portal-v10';
const SHELL = [
  '/', '/index.html', '/apps.json', '/manifest.json?v=2',
  '/assets/hero-jinan-clay.webp', '/assets/logo-portal.webp',
  '/assets/icon-bus.webp', '/assets/icon-pay.webp', '/assets/icon-calendar.webp',
  '/assets/icon-apply.webp', '/assets/icon-issue.webp',
  '/icon-192.png?v=2', '/icon-512.png?v=2', '/icon-maskable-512.png?v=2',
  '/apple-touch-icon.png?v=2', '/favicon-32.png?v=2', '/favicon-16.png?v=2', '/favicon.ico?v=2', '/og-image.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE).then((c) => c.addAll(SHELL)).catch(() => {}).then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  let url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (req.method !== 'GET') return;
  if (url.origin !== self.location.origin) return;

  const isData = url.pathname === '/apps.json';

  event.respondWith(
    fetch(isData ? new Request(req.url, { cache: 'no-store' }) : req)
      .then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
        }
        return res;
      })
      .catch(() =>
        caches.match(req).then((hit) =>
          hit || (req.mode === 'navigate' ? caches.match('/index.html') : undefined)
        )
      )
  );
});
