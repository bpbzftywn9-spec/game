# 縦型広告動画（1080×1920・30fps）を組み立てる。引数：story / battle / city（2026年12月18日）、raid / gang / framed（第十部〜第十三部、12月20日）、arrest / escape（裏ストーリー、12月22日）
import subprocess,os,sys,json
D=os.path.dirname(os.path.abspath(__file__))
WEB=os.path.normpath(os.path.join(D,'..','..','web'))
CUT=os.path.join(WEB,'cut')
BGM=os.path.join(WEB,'bgm')
FPS=30
def run(cmd):
  r=subprocess.run(cmd,capture_output=True,text=True)
  if r.returncode:print(' '.join(cmd)[:400]);print(r.stderr[-2500:]);raise SystemExit(1)
# 1つの場面：プレイ画面（撮ったコマ）か章の動画。文字は [名前, 出る時刻, 消える時刻]（場面の頭からの秒）
def play(shot,f0,f1,ov=()):return dict(k='play',shot=shot,f0=f0,f1=f1,dur=(f1-f0)/FPS,ov=list(ov))
def clip(name,ss,dur,cx=.5,ov=()):return dict(k='clip',name=name,ss=ss,dur=dur,cx=cx,ov=list(ov))
def end(bg_shot,bg_f,dur=3.3):return dict(k='end',shot=bg_shot,f=bg_f,dur=dur,ov=[])
# 題字の画面：プレイ画面の1コマをぼかして暗くし、ゆっくり寄る（終わりの画面と同じ絵の作り方。文字は ov）
def card(bg_shot,bg_f,dur,ov=()):return dict(k='card',shot=bg_shot,f=bg_f,dur=dur,ov=list(ov))
def seg_video(i,s,tmp):
  out=os.path.join(tmp,'seg%02d.mp4'%i)
  enc=['-c:v','libx264','-preset','medium','-crf','15','-pix_fmt','yuv420p','-r',str(FPS),'-an']
  if s['k']=='play':
    n=s['f1']-s['f0']
    run(['ffmpeg','-v','error','-y','-framerate',str(FPS),'-start_number',str(s['f0']),'-i',os.path.join(D,'hi',s['shot'],'f%04d.jpg'),'-frames:v',str(n),
         '-vf','scale=1080:1920:flags=lanczos,setsar=1']+enc+[out])
  elif s['k']=='clip':
    # 縦の画面：うしろはぼかした同じ動画、まん中に大きく（高さ760、横は cx を中心に1080で切る）、少しずつ寄る
    H=760;Wf=int(round(1280*H/704/2)*2)
    x=max(0,min(Wf-1080,int(Wf*s['cx']-540)))
    d=s['dur']
    fc=("[0:v]split=2[a][b];"
        "[a]scale=-2:1920,crop=1080:1920,gblur=sigma=28,eq=brightness=-0.22:saturation=1.15[bg];"
        "[b]scale=%d:%d:flags=lanczos,crop=1080:%d:%d:0,scale=w='1080*(1+0.05*t/%f)':h=-2:eval=frame:flags=bicubic,crop=1080:%d[fg];"
        "[bg][fg]overlay=x=0:y=%d:shortest=1,setsar=1,fps=%d"%(Wf,H,H,x,d,H,(1920-H)//2,FPS))
    run(['ffmpeg','-v','error','-y','-ss',str(s['ss']),'-t',str(d),'-i',os.path.join(CUT,s['name']+'.mp4'),'-filter_complex',fc]+enc+['-t',str(d),out])
  else:
    # 終わりの画面：プレイ画面の1コマをぼかして暗くし、ゆっくり寄る
    d=s['dur']
    run(['ffmpeg','-v','error','-y','-loop','1','-framerate',str(FPS),'-i',os.path.join(D,'hi',s['shot'],'f%04d.jpg'%s['f']),'-t',str(d),
         '-vf',"scale=1080:1920,gblur=sigma=22,eq=brightness=-0.30:saturation=1.1,scale=w='1080*(1+0.04*t/%f)':h=-2:eval=frame,crop=1080:1920,setsar=1"%d]+enc+[out])
  return out
def build(name,segs,music,out):
  tmp=os.path.join(D,'build',name);os.makedirs(tmp,exist_ok=True)
  files=[seg_video(i,s,tmp) for i,s in enumerate(segs)]
  lst=os.path.join(tmp,'list.txt');open(lst,'w').write(''.join("file '%s'\n"%f for f in files))
  base=os.path.join(tmp,'base.mp4')
  run(['ffmpeg','-v','error','-y','-f','concat','-safe','0','-i',lst,'-c','copy',base])
  total=sum(s['dur'] for s in segs)
  # 文字の絵を重ねる（下から少し上がりながら出て、消える）
  ins=['-i',base];fc=[];last='[0:v]';k=1;t=0.0
  ovs=[]
  for s in segs:
    # プレイ画面で文字があるときは、文字の後ろの上の方を少し暗くする（ネオンの上でも読めるように）
    if s['k']=='play' and s['ov']:ovs.append(('shade_top',t,t+s['dur']))
    for (n,a,b) in s['ov']:ovs.append((n,t+a,t+b))
    # 隅の札：HUD のあるプレイ画面は、ゲームのボタンが見えるので札を付けない（地図と重なるため）
    if s['k']=='play' and not s['shot'].startswith('fighthud'):ovs.append(('lbl_play_k' if s['shot'].startswith('ura_box') else 'lbl_play',t,t+s['dur']))
    if s['k']=='clip':ovs.append(('lbl_movie',t,t+s['dur']))
    if s['k']=='end':ovs.append(('end',t+.15,t+s['dur']+1))
    t+=s['dur']
  for (n,a,b) in ovs:
    ins+=['-loop','1','-framerate',str(FPS),'-t','%.3f'%(total+.5),'-i',os.path.join(D,'ov',n+'.png')]
    small=n.startswith('lbl_') or n.startswith('shade')
    fd=.0 if small else .22
    fo=b-.22 if not small else b
    f="[%d:v]format=rgba"%k
    if not small:f+=",fade=in:st=%.3f:d=%.3f:alpha=1,fade=out:st=%.3f:d=0.22:alpha=1"%(a,fd,fo)
    f+="[o%d]"%k
    fc.append(f)
    y="0" if small else "'if(lt(t,%.3f),0,if(lt(t,%.3f),36*(1-(t-%.3f)/%.3f),0))'"%(a,a+fd,a,fd)
    fc.append("%s[o%d]overlay=x=0:y=%s:enable='between(t,%.3f,%.3f)'[v%d]"%(last,k,y,a,b,k))
    last='[v%d]'%k;k+=1
  # 音：BGM（頭から）。最後の1.6秒で消す。SNS向けに音量をそろえる
  ins+=['-i',os.path.join(BGM,music+'.mp3')]
  fc.append("[%d:a]atrim=0:%.3f,asetpts=PTS-STARTPTS,afade=in:st=0:d=0.25,afade=out:st=%.3f:d=1.6,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]"%(k,total,total-1.6))
  run(['ffmpeg','-v','error','-y']+ins+['-filter_complex',';'.join(fc),'-map',last,'-map','[aout]',
       '-c:v','libx264','-preset','slow','-crf','21','-maxrate','9M','-bufsize','18M','-pix_fmt','yuv420p','-profile:v','high','-level','4.1','-r',str(FPS),
       '-c:a','aac','-b:a','160k','-movflags','+faststart','-t','%.3f'%total,out])
  print(name,'%.1f s'%total,out,os.path.getsize(out)//1024,'KB')
AD={
 'story':(dict(music='title_theme'),[
   play('gate',0,90,[('s_hook',.15,2.9)]),
   clip('p10c2',.6,2.4,.45,[('s_2',.15,2.3)]),
   clip('p8c2',1.0,2.3,.5,[('s_3',.15,2.2)]),
   play('fight',8,92,[('s_4',.15,2.7)]),
   clip('p6c3',.8,2.0,.5,[('s_5',.15,1.9)]),
   clip('p9c5',1.0,2.0,.5),
   clip('p5c5',.8,2.2,.5,[('s_7',.15,2.1)]),
   clip('p4c5',1.0,2.6,.5,[('s_6',.15,2.5)]),
   end('gate',95)]),
 'battle':(dict(music='street_fight'),[
   play('fighthud',0,48,[('b_hook',.1,1.55)]),
   play('fighthud',48,108,[('b_2',.05,1.95)]),
   play('fighthud',108,168,[('b_3',.1,1.95)]),
   clip('p8c2',.8,2.0,.5,[('b_4',.1,1.9)]),
   clip('p8c4',.8,2.0,.5),
   clip('p8c5',1.0,2.0,.5,[('b_5',.1,1.9)]),
   play('fighthud2',66,100),
   play('fighthud',168,236,[('b_6',.15,2.2)]),
   end('fighthud',236)]),
 'city':(dict(music='nakasu_night'),[
   play('gate',0,84,[('c_hook',.1,2.7)]),
   play('yatai',0,72,[('c_yatai',.1,2.3)]),
   play('tenjin',0,66,[('c_tenjin',.1,2.1)]),
   play('chika',12,75,[('c_chika',.1,2.0)]),
   play('ohori',0,66,[('c_ohori',.1,2.1)]),
   play('car',0,72,[('c_car',.1,2.3)]),
   clip('p5c1',1.0,2.2,.42,[('c_clip',.1,2.1)]),
   play('fight',26,92,[('c_fight',.1,2.1)]),
   end('yatai',83)]),
 # --- 第十部〜第十三部の予告編（2026年12月20日）---
 # 組織を叩け編：第十部（国際犯罪グループ）＋第十二部（密売組織）。薬物の言葉は出さない
 'raid':(dict(music='wanted_chase'),[
   clip('p10c1',1.0,2.6,.45,[('r_hook',.15,2.5)]),
   clip('p10c3',.5,2.0,.5,[('r_2',.1,1.9)]),
   play('carport',0,72,[('r_3',.1,2.3)]),
   clip('p12c2',2.0,2.2,.6),
   clip('p12c4',.3,2.4,.5,[('r_4',.15,2.3)]),
   play('fightsuit',15,93,[('r_5',.15,2.5)]),
   clip('p10c5',.8,2.2,.45,[('r_6',.1,2.1)]),
   clip('p12c5',1.0,2.6,.5,[('r_7',.15,2.5)]),
   end('fightsuit',99)]),
 # カラーギャング編：第十一部。白バイ隊員は味方
 'gang':(dict(music='street_fight'),[
   clip('p11c1',.8,2.6,.4,[('g_hook',.15,2.5)]),
   clip('p11c2',.3,2.2,.5,[('g_2',.1,2.1)]),
   play('fightblue',0,58,[('g_3',.1,1.85)]),
   play('fightblue',58,118,[('g_4',.05,1.9)]),
   clip('p11c3',1.0,2.2,.45,[('g_5',.1,2.1)]),
   play('fightblue2',30,92,[('b_3',.1,1.95)]),
   clip('p11c5',2.0,2.4,.55,[('g_6',.1,2.3)]),
   clip('p11c4',1.0,2.2,.5,[('s_7',.1,2.1)]),
   end('fightblue2',80)]),
 # 濡れ衣編：第十三部。黒幕の名前と結末は見せない
 'framed':(dict(music='tension'),[
   clip('p13c1',.5,2.8,.55,[('f_hook',.15,2.7)]),
   play('rainwalk',0,72,[('f_2',.1,2.3)]),
   clip('p13c4',.2,2.4,.45,[('f_3',.1,2.3)]),
   play('fightrain',5,71,[('f_4',.1,2.1)]),
   clip('p13c3',1.0,2.6,.5,[('f_5',.15,2.5)]),
   clip('p13c2',1.0,2.0,.65,[('f_6',.1,1.9)]),
   clip('p13c5',1.5,3.3,.5,[('f_7',.3,3.3)]),
   end('rainwalk',74)]),
 # --- 裏ストーリー「留置場の二十日」（2026年12月22日）。すべて実際のプレイ画面（tools/ads/ura_shots.py）---
 # 逮捕編：入る条件はぼかし、警官を倒す場面は映さない。選ぶ画面（¥500）は映さない
 'arrest':(dict(music='tension'),[
   play('ura_walk',4,70,[('a_hook',.15,2.1)]),
   play('ura_ring',12,84,[('a_2',.2,2.35)]),
   play('ura_arrest',6,60),
   play('ura_renkou',55,100),  # 連行（後ろ手に手錠・芦塚刑事が腕をつかむ。2026年12月23日）
   play('ura_drive',6,45),  # 覆面パトカーが走り去る
   card('ura_tori',30,1.8,[('a_title',.1,1.8)]),
   play('ura_tori',4,64,[('a_3',.1,1.9)]),
   play('ura_cell',0,75,[('a_4',.1,2.4)]),
   play('ura_box1',24,104,[('a_5',.15,2.6)]),
   play('ura_box10',0,72,[('a_6',.1,2.3)]),
   end('ura_cell',40)]),
 # 脱出編：進め方を STEP 1〜4 で。一の箱は 113 コマ目までがパズルの画面（114 から留置室）
 'escape':(dict(music='talk_warm'),[
   play('ura_ring',14,84,[('e_hook',.15,2.2)]),
   play('ura_arrest',6,66,[('e_1',.1,1.9)]),
   play('ura_renkou',50,95),  # 連行（2026年12月23日）
   play('ura_tenko',0,54,[('e_2',.1,1.75)]),
   play('ura_box1',10,113,[('e_3',.1,3.3)]),
   play('ura_box10',0,72,[('e_4',.1,2.3)]),
   play('ura_memo',0,60,[('e_5',.1,1.9)]),
   play('ura_final',6,72,[('e_6',.1,2.1)]),
   play('ura_out',0,66,[('e_7',.1,2.1)]),
   end('ura_out',80)]),
}
if __name__=='__main__':
  os.makedirs(os.path.join(D,'out'),exist_ok=True)
  for n in sys.argv[1:]:
    cfg,segs=AD[n]
    build(n,segs,cfg['music'],os.path.join(D,'out','nakasu_ad_%s.mp4'%n))
