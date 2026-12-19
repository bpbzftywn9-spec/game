/* 仁義 中洲ナイト：ホーム画面のアイコンから開くための小さな仕組み（2026年12月19日）。
   ページを開くとき（navigate）だけ通信の結果を見て、電波がなくて開けなかったら「電波がつながっていません」の画面を出す。
   それ以外の通信（絵・音・動画・決済）には触らない。何も保存しない（古い版が残らないように。更新はいままでどおりすぐ届く）。 */
const OFFLINE='<!DOCTYPE html><html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'+
  '<title>仁義 中洲ナイト</title><style>html,body{margin:0;height:100%;background:#07081a;color:#fff;font-family:"Hiragino Kaku Gothic ProN","Hiragino Sans","Noto Sans JP",sans-serif}'+
  'body{display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:24px;box-sizing:border-box}'+
  'h1{font-size:22px;margin:0 0 12px;color:#ffe3a0;text-shadow:0 0 12px #ffb238}p{font-size:15px;line-height:1.7;margin:0 0 22px;opacity:.9}'+
  'button{font:inherit;font-size:17px;font-weight:900;padding:12px 34px;border-radius:30px;border:2px solid #fff3e0;color:#fff;background:linear-gradient(90deg,#ff3d8b,#ff8a3d)}</style></head>'+
  '<body><h1>電波がつながっていません</h1><p>つながってから、もう一度開いてください。</p><button onclick="location.reload()">もう一度</button></body></html>';
self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil((async()=>{
  if(self.registration.navigationPreload){try{await self.registration.navigationPreload.enable();}catch(_){}}
  await self.clients.claim();})()));
self.addEventListener('fetch',e=>{
  if(e.request.mode!=='navigate')return;
  e.respondWith((async()=>{
    try{const pre=await e.preloadResponse;if(pre)return pre;return await fetch(e.request);}
    catch(_){return new Response(OFFLINE,{status:200,headers:{'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'}});}
  })());
});
