# GLB に埋め込まれた絵だけを小さくする（形はそのまま）。2026年12月20日
# スマホ（iPhone の Safari）で車の3Dモデル（絵 1024×1024）が読み込めず、予備の箱の車が出ていたため、
# スマホ用に絵を 512×512 にした軽い版（web/models/car_*_m.glb）を作る。
#   python3 tools/models/shrink_glb_tex.py 入力.glb 出力.glb [--size 512] [--quality 85]
#   python3 tools/models/shrink_glb_tex.py --check a.glb b.glb   … accessor の数と count・絵の大きさを並べる
import io, json, struct, sys
from PIL import Image

def read_glb(path):
  b = open(path, 'rb').read()
  magic, ver, total = struct.unpack('<III', b[:12])
  assert magic == 0x46546C67, 'GLB ではない: ' + path
  jl, jt = struct.unpack('<II', b[12:20]); assert jt == 0x4E4F534A
  j = json.loads(b[20:20 + jl])
  o = 20 + jl; bl, bt = struct.unpack('<II', b[o:o + 8]); assert bt == 0x004E4942
  return j, b[o + 8:o + 8 + bl]

def write_glb(path, j, binb):
  js = json.dumps(j, separators=(',', ':')).encode()
  js += b' ' * ((4 - len(js) % 4) % 4)
  binb += b'\0' * ((4 - len(binb) % 4) % 4)
  total = 12 + 8 + len(js) + 8 + len(binb)
  with open(path, 'wb') as f:
    f.write(struct.pack('<III', 0x46546C67, 2, total))
    f.write(struct.pack('<II', len(js), 0x4E4F534A)); f.write(js)
    f.write(struct.pack('<II', len(binb), 0x004E4942)); f.write(binb)

def view(binb, bv):
  s = bv.get('byteOffset', 0); return binb[s:s + bv['byteLength']]

def shrink(src, dst, size=512, quality=85):
  j, binb = read_glb(src)
  img_views = {im['bufferView']: im for im in j.get('images', []) if 'bufferView' in im}
  out = bytearray()
  for i, bv in enumerate(j['bufferViews']):
    data = view(binb, bv)
    if i in img_views:
      im = Image.open(io.BytesIO(data)); im.load()
      if max(im.size) > size:
        im = im.resize((size, size) if im.size[0] == im.size[1] else (min(size, im.size[0]), min(size, im.size[1])), Image.LANCZOS)
      buf = io.BytesIO()
      if img_views[i].get('mimeType') == 'image/png':
        im.save(buf, 'PNG', optimize=True)
      else:
        im.convert('RGB').save(buf, 'JPEG', quality=quality, optimize=True)
      data = buf.getvalue()
    out += b'\0' * ((4 - len(out) % 4) % 4)
    bv['byteOffset'] = len(out); bv['byteLength'] = len(data); out += data
  j['buffers'][0]['byteLength'] = len(out)
  write_glb(dst, j, bytes(out))

def summary(path):
  j, binb = read_glb(path)
  sizes = [Image.open(io.BytesIO(view(binb, j['bufferViews'][im['bufferView']]))).size for im in j.get('images', [])]
  acc = [(a.get('type'), a['count']) for a in j['accessors']]
  return acc, sizes

if __name__ == '__main__':
  a = sys.argv[1:]
  if a and a[0] == '--check':
    import os
    (acc0, s0), (acc1, s1) = summary(a[1]), summary(a[2])
    print('accessor 同じ:', acc0 == acc1, len(acc0), '個')
    print('絵:', s0, '→', s1)
    print('大きさ:', os.path.getsize(a[1]), '→', os.path.getsize(a[2]))
    sys.exit(0 if acc0 == acc1 else 1)
  size = int(a[a.index('--size') + 1]) if '--size' in a else 512
  q = int(a[a.index('--quality') + 1]) if '--quality' in a else 85
  shrink(a[0], a[1], size, q)
