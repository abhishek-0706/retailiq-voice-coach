"""Edit the captured app flows with Indian-accent narration into a short MP4."""
import json,subprocess,wave,math,re,hashlib
from pathlib import Path
from array import array
import imageio_ffmpeg
ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/"artifacts/video_v2";AUDIO=OUT/"audio";RENDER=OUT/"render";RENDER.mkdir(parents=True,exist_ok=True)
CARDS=OUT/"cards" if (OUT/"cards").exists() else ROOT/"docs/demo/v2-assets"
FF=imageio_ffmpeg.get_ffmpeg_exe()
MANIFEST={x["name"]:x for x in json.loads((AUDIO/"manifest.json").read_text(encoding="utf-8"))}
production=[]


def execute(args):
 target=Path(args[-1]);marker=target.with_suffix('.rendered.json');signature=None
 if target.parent==RENDER:
  inputs=[Path(args[i+1]) for i,v in enumerate(args[:-1]) if v=='-i']
  source=''.join(str(p.stat().st_mtime_ns)+':'+str(p.stat().st_size) for p in inputs if p.exists())
  signature=hashlib.sha256((json.dumps(args)+source).encode()).hexdigest()
  if target.exists() and marker.exists() and marker.read_text()==signature:return
 proc=subprocess.run([FF,'-y','-hide_banner','-loglevel','error',*args],capture_output=True,text=True)
 if proc.returncode:raise RuntimeError(proc.stderr[-1800:])
 if signature:marker.write_text(signature)


def native_ranges(parts,audio_path):
 # Only trim long silence; retain a natural pause on each side of an edit.
 with wave.open(str(audio_path),'rb') as w:
  rate=w.getframerate();pcm=array('h');pcm.frombytes(w.readframes(w.getnframes()))
 result=[]
 for begin,end in parts:
  step=.05;silent_start=None;cuts=[]
  for n in range(int((end-begin)/step)):
   t=begin+n*step;start=int(t*rate);chunk=pcm[start:start+int(step*rate)]
   quiet=not chunk or sum(v*v for v in chunk)/len(chunk)<220**2
   if quiet and silent_start is None:silent_start=t
   if not quiet and silent_start is not None:
    if t-silent_start>2.5:cuts.append((silent_start+.6,t-.6))
    silent_start=None
  if silent_start is not None and end-silent_start>2.5:cuts.append((silent_start+.6,end-.6))
  cursor=begin
  for a,b in cuts:
   if a>cursor:result.append([cursor,a])
   cursor=b
  if cursor<end:result.append([cursor,end])
 return [[a,b] for a,b in result if b-a>.05]


def screen_clip(name,capture,ranges,narration=None):
 dest=RENDER/(name+'.mp4');raw=capture['raw_video']
 source_duration=sum(b-a for a,b in ranges)
 filters=[];labels=[]
 if narration:
  narr=MANIFEST[narration];target=max(source_duration,narr['seconds']+.25)
  for i,(a,b) in enumerate(ranges):filters.append(f'[0:v]trim=start={a:.4f}:end={b:.4f},setpts=PTS-STARTPTS[v{i}]');labels.append(f'[v{i}]')
  filters.append(''.join(labels)+f'concat=n={len(ranges)}:v=1:a=0[joined]')
  filters.append(f'[joined]fps=25,scale=1600:900,tpad=stop_mode=clone:stop_duration={max(0,target-source_duration)+.1:.4f},trim=duration={target:.4f},setsar=1[v]')
  filters.append(f'[1:a]loudnorm=I=-16:TP=-1.5:LRA=11,apad,atrim=duration={target:.4f},asetpts=PTS-STARTPTS[a]')
  inputs=['-i',raw,'-i',narr['path']]
 else:
  mix=OUT/(capture['mode']+'-live-mix.wav');ranges=native_ranges(ranges,mix);target=sum(b-a for a,b in ranges)
  for i,(a,b) in enumerate(ranges):
   filters.append(f'[0:v]trim=start={a:.4f}:end={b:.4f},setpts=PTS-STARTPTS[v{i}]')
   filters.append(f'[1:a]atrim=start={a:.4f}:end={b:.4f},asetpts=PTS-STARTPTS[a{i}]')
   labels.extend([f'[v{i}]',f'[a{i}]'])
  filters.append(''.join(labels)+f'concat=n={len(ranges)}:v=1:a=1[vv][aa]')
  filters.append('[vv]fps=25,scale=1600:900,setsar=1[v]');filters.append('[aa]loudnorm=I=-16:TP=-1.5:LRA=11[a]')
  inputs=['-i',raw,'-i',str(mix)]
 execute([*inputs,'-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-t',f'{target:.4f}','-c:v','libx264','-preset','veryfast','-crf','22','-threads','4','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-ar','48000','-ac','2','-movflags','+faststart',str(dest)])
 production.append({'name':name,'seconds':target,'file':str(dest),'narration':narration,'source_ranges':ranges})
 print(name,round(target,1),'seconds rendered',flush=True)
 return dest


def intro_clip():
 name='00-introduction';dest=RENDER/(name+'.mp4');narr=MANIFEST['narration_1'];length=narr['seconds']+.25
 spans=[min(8,length*.24),min(12,length*.36)];spans.append(length-sum(spans))
 files=['intro','problem','solution'];inputs=[];filters=[]
 for i,(file,span) in enumerate(zip(files,spans)):
  inputs+=['-loop','1','-framerate','25','-i',str(CARDS/(file+'.png'))]
  filters.append(f'[{i}:v]trim=duration={span:.4f},setpts=PTS-STARTPTS[v{i}]')
 inputs+=['-i',narr['path']]
 filters+=['[v0][v1][v2]concat=n=3:v=1:a=0,setsar=1[v]',f'[3:a]loudnorm=I=-16:TP=-1.5:LRA=11,apad,atrim=duration={length:.4f}[a]']
 execute([*inputs,'-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-t',str(length),'-c:v','libx264','-preset','veryfast','-crf','22','-threads','4','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-ar','48000','-ac','2',str(dest)])
 production.append({'name':name,'seconds':length,'file':str(dest),'narration':'narration_1'})
 print('Introduction rendered',flush=True)


def closing_clip(capture,screen_range):
 narr=MANIFEST['narration_7'];dest=RENDER/'08-closing.mp4';length=narr['seconds']+.25;screen_seconds=min(7,length*.4)
 a,b=screen_range
 filters=[f'[0:v]trim=start={a:.4f}:end={min(b,a+screen_seconds):.4f},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=8,trim=duration={screen_seconds:.4f}[screen]',f'[1:v]trim=duration={length-screen_seconds:.4f},setpts=PTS-STARTPTS[card]','[screen][card]concat=n=2:v=1:a=0,fps=25,setsar=1[v]',f'[2:a]loudnorm=I=-16:TP=-1.5:LRA=11,apad,atrim=duration={length:.4f}[a]']
 execute(['-i',capture['raw_video'],'-loop','1','-framerate','25','-i',str(CARDS/'closing.png'),'-i',narr['path'],'-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-t',str(length),'-c:v','libx264','-preset','veryfast','-crf','22','-threads','4','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-ar','48000','-ac','2',str(dest)])
 production.append({'name':'08-closing','seconds':length,'file':str(dest),'narration':'narration_7'})
 print('Closing rendered',flush=True)


def stamp(seconds):
 ms=round(seconds*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
 return f'{h:02d}:{m:02d}:{s:02d},{ms:03d}'


def main():
 practice=json.loads((OUT/'practice-capture.json').read_text(encoding='utf-8'));assist=json.loads((OUT/'assist-capture.json').read_text(encoding='utf-8'))
 intro_clip()
 for cap in [practice,assist]:
  for segment in cap['ranges']:
   if segment['name']=='insights':continue
   screen_clip(segment['name'],cap,segment['parts'],segment['narration'])
 insights=next(s for s in assist['ranges'] if s['name']=='insights');closing_clip(assist,insights['parts'][0])
 listing=OUT/'final-concat.txt';listing.write_text(''.join("file '"+p['file'].replace('\\','/')+"'\n" for p in production),encoding='utf-8')
 target=ROOT/'docs/demo';target.mkdir(exist_ok=True,parents=True)
 dest=target/'RetailIQ_EvolveX_Indian_Hindi_Bengali_Demo.mp4'
 execute(['-f','concat','-safe','0','-i',str(listing),'-c','copy','-movflags','+faststart',str(dest)])
 # Copy-ready English narration subtitles; live speech remains visible in the app transcript.
 srt=[];cursor=0;index=1
 for clip in production:
  if clip.get('narration'):
   text=MANIFEST[clip['narration']]['text'];sentences=re.split(r'(?<=[.!?])\s+',text.replace('\n',' '));weights=[max(1,len(s.split())) for s in sentences];total=sum(weights);pos=cursor
   for sentence,weight in zip(sentences,weights):
    end=pos+clip['seconds']*weight/total;srt.append(f'{index}\n{stamp(pos)} --> {stamp(end)}\n{sentence}\n');pos=end;index+=1
  cursor+=clip['seconds']
 (target/'RetailIQ_EvolveX_Indian_Narration.srt').write_text('\n'.join(srt),encoding='utf-8')
 report={'file':str(dest),'seconds':sum(p['seconds'] for p in production),'clips':production,'narration':'Indian English, Google Cloud Chirp3 HD stock voice','demo_languages':['Hindi','Bengali'],'synthetic_demo_user_audio':True,'real_gemini_backend_responses':True,'editing':'Extraction waits and long silent pauses trimmed; responses are not scripted or replaced.'}
 (OUT/'production_manifest.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
 print('FINAL',dest,'seconds',round(report['seconds'],1),'bytes',dest.stat().st_size,flush=True)

if __name__=='__main__':main()
