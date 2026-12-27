// 접수용 앱: 설치 가능하도록 두는 최소한의 서비스 워커 (항상 최신 화면을 받아 옵니다)
self.addEventListener('install',e=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{});
