// Keď bot nebeží, aplikácia ukáže návod namiesto chyby prehliadača.
const PAGE = `<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<body style="background:#0b0e13;color:#eef1f6;font:17px/1.6 system-ui;padding:32px;text-align:center">
<h2>Bot nebeží</h2><p>Zavri aplikáciu a otvor ju znova.</p>
<button onclick="location.reload()" style="font:inherit;padding:12px 24px;border-radius:10px;border:0;background:#3987e5;color:#fff">Skúsiť znova</button>`;
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(clients.claim()));
self.addEventListener("fetch", e => {
  if (e.request.mode === "navigate")
    e.respondWith(fetch(e.request).catch(() => new Response(PAGE, {headers: {"Content-Type": "text/html; charset=utf-8"}})));
});
