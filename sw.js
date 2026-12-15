const CACHE='baanracer-v10';
const FILES=['./', 'index.html', 'blok.html', 'duik.html', 'manifest.webmanifest', 'snd/beep.mp3', 'snd/claps.mp3', 'snd/crowd_loop.mp3', 'snd/dive.mp3', 'snd/grandpa_allez.mp3', 'snd/marks.mp3', 'snd/mom_finish.mp3', 'snd/mom_komaan.mp3', 'snd/whistle_long.mp3', 'snd/whistle_short.mp3', 'fonts/kaushan-script-latin-400-normal.woff2', 'fonts/montserrat-latin-500-normal.woff2', 'fonts/montserrat-latin-600-normal.woff2', 'fonts/montserrat-latin-700-normal.woff2', 'fonts/montserrat-latin-800-italic.woff2', 'fonts/montserrat-latin-800-normal.woff2', 'fonts/montserrat-latin-900-italic.woff2', 'icons/apple-touch-icon.png', 'icons/favicon.png', 'icons/icon-192.png', 'icons/icon-512.png', 'icons/maskable-512.png'];
self.addEventListener('install',e=>{e.waitUntil(caches.open(CACHE).then(c=>c.addAll(FILES)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  if(e.request.method!=='GET')return;
  const url=new URL(e.request.url);
  if(url.origin!==location.origin)return;
  // page: network first so updates arrive, cache when offline
  if(e.request.mode==='navigate'){
    e.respondWith(fetch(e.request.url,{cache:'no-cache'}).then(r=>{const c=r.clone();caches.open(CACHE).then(x=>x.put('index.html',c));return r}).catch(()=>caches.match('index.html')));
    return;
  }
  e.respondWith(caches.match(e.request).then(r=>r||fetch(e.request).then(n=>{const c=n.clone();caches.open(CACHE).then(x=>x.put(e.request,c));return n})));
});
