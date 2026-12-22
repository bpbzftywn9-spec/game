# 広告動画の確かめ。引数：words（文字の決まり）／ video <mp4...>（形式・長さ・音量）
import os,re,sys,json,subprocess
D=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,D)
# 広告に出さない言葉：薬物の言葉（多くの媒体で使えない）、警察を敵に見せる言葉、第十三部の黒幕の名前（結末を見せない）
BAN=['大麻','トクリュウ','警察に追われ','凪']
NEED={'r_':'組織を叩け編','g_':'カラーギャング編','f_':'濡れ衣編','a_':'逮捕編','e_':'脱出編'}
# 裏ストーリーの2本（a_・e_）：入る条件はぼかす（警官を倒すと書かない）。見送りの課金にも触れない（2026年12月22日、オーナーが選んだ案A）
URA_BAN=['警官','100人','百人','500','¥','見送']
def text_of(html):return re.sub(r'<[^>]+>','',html)
def check_words():
  from overlays import OV
  ng=[]
  for k,v in OV.items():
    t=text_of(v)
    for w in BAN+(URA_BAN if k[:2] in ('a_','e_') else []):
      if w in t:ng.append('%s に「%s」'%(k,w))
  for p,n in NEED.items():
    c=sum(1 for k in OV if k.startswith(p))
    if c<3:ng.append('%s（%s*）の文字が %d 個しかない'%(n,p,c))
  return ng
def probe(path):
  r=subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_type,codec_name,width,height,r_frame_rate:format=duration','-of','json',path],capture_output=True,text=True)
  return json.loads(r.stdout or '{}')
def loudness(path):
  r=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',path,'-af','ebur128','-f','null','-'],capture_output=True,text=True)
  m=re.findall(r'I:\s+(-?[\d.]+) LUFS',r.stderr)
  return float(m[-1]) if m else None
def check_video(path):
  if not os.path.exists(path):return ['%s がない'%path]
  j=probe(path);ng=[]
  v=[s for s in j.get('streams',[]) if s['codec_type']=='video'];a=[s for s in j.get('streams',[]) if s['codec_type']=='audio']
  if not v:return ['%s：映像がない'%path]
  v=v[0];d=float(j['format']['duration'])
  if (v['width'],v['height'])!=(1080,1920):ng.append('大きさ %dx%d'%(v['width'],v['height']))
  if v['r_frame_rate']!='30/1':ng.append('fps %s'%v['r_frame_rate'])
  if v['codec_name']!='h264':ng.append('映像 %s'%v['codec_name'])
  if not a or a[0]['codec_name']!='aac':ng.append('音が AAC でない')
  if not 18<=d<=24:ng.append('長さ %.1f 秒'%d)
  L=loudness(path)
  if L is None or not -16<=L<=-12:ng.append('音量 %s LUFS'%L)
  print('  %s：%.1f秒・%s LUFS・%dKB'%(os.path.basename(path),d,L,os.path.getsize(path)//1024))
  return ['%s：%s'%(os.path.basename(path),x) for x in ng]
if __name__=='__main__':
  what=sys.argv[1] if len(sys.argv)>1 else 'words'
  ng=check_words() if what=='words' else sum((check_video(p) for p in sys.argv[2:]),[])
  for x in ng:print('NG',x)
  print('OK' if not ng else '%d 件の NG'%len(ng))
  sys.exit(1 if ng else 0)
