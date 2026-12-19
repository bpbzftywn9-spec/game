# ホーム画面のアイコン（web/icons/）を、タイトル画面と同じ書体で作る（2026年12月19日。AIの生成は使わない）
# 使い方：nakasu-night/ で `CHROME=/path/to/chromium python3 tools/icons/make_icons.py`
#   icon-512.png / icon-192.png … Android のアイコン（角は Android が丸める）
#   icon-maskable-512.png       … 形を切り抜かれてもいいように、文字を真ん中の円（直径の8割）に収めたもの
#   apple-touch-icon.png        … iPhone のアイコン（180×180・透明なし）
import asyncio, os
from playwright.async_api import async_playwright
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','web','icons')
FONT="@import url('https://fonts.googleapis.com/css2?family=Dela+Gothic+One&display=swap');"
def page(size,scale):
  # scale：文字の大きさ（maskable は小さめにして真ん中に収める）
  s=size*scale
  return f"""<html><head><meta charset="utf-8"><style>{FONT}
html,body{{margin:0;width:{size}px;height:{size}px;overflow:hidden}}
body{{background:radial-gradient(circle at 50% 42%,#2a1450 0%,#14092e 45%,#07081a 100%);display:flex;flex-direction:column;align-items:center;justify-content:center;font-family:'Dela Gothic One',sans-serif}}
.a{{font-size:{s*.40:.1f}px;line-height:1;color:#fff;letter-spacing:{s*.01:.1f}px;text-shadow:0 0 {s*.03:.1f}px #ff3d8b,0 0 {s*.08:.1f}px #ff3d8b,{s*.012:.1f}px {s*.012:.1f}px 0 #5a0028}}
.b{{font-size:{s*.115:.1f}px;line-height:1;margin-top:{s*.06:.1f}px;color:#ffe3a0;letter-spacing:{s*.006:.1f}px;text-shadow:0 0 {s*.025:.1f}px #ffb238,0 0 {s*.05:.1f}px #ff7a00}}
</style></head><body><div class="a">仁義</div><div class="b">中洲ナイト</div></body></html>"""
ICONS=[('icon-512.png',512,1.0),('icon-192.png',192,1.0),('icon-maskable-512.png',512,.78),('apple-touch-icon.png',180,1.0)]
async def main():
  os.makedirs(OUT,exist_ok=True)
  async with async_playwright() as p:
    b=await p.chromium.launch(**({'executable_path':os.environ['CHROME']} if os.environ.get('CHROME') else {}))
    for name,size,scale in ICONS:
      pg=await b.new_page(viewport={'width':size,'height':size})
      await pg.set_content(page(size,scale))
      await pg.evaluate("document.fonts.ready")
      await pg.wait_for_timeout(300)
      ok=await pg.evaluate("document.fonts.check('40px \"Dela Gothic One\"','仁')")
      await pg.screenshot(path=os.path.join(OUT,name),omit_background=False)
      print(name,size,'font',ok,flush=True)
      await pg.close()
    await b.close()
asyncio.run(main())
