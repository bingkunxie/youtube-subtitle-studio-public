import os,sys,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
nv=Path(sys.prefix)/'Lib/site-packages/nvidia'
handles=[]
for p in nv.glob('*/bin'):
    os.environ['PATH']=str(p)+os.pathsep+os.environ['PATH']
    handles.append(os.add_dll_directory(str(p)))
from faster_whisper import WhisperModel,BatchedInferencePipeline
src=Path(sys.argv[1])
dst=Path(sys.argv[2])
device=sys.argv[3] if len(sys.argv)>3 else 'cuda'
model=WhisperModel(str(ROOT/'models/whisper'),device=device,compute_type='float16' if device=='cuda' else 'int8',cpu_threads=8,local_files_only=True)
pipe=BatchedInferencePipeline(model)
from faster_whisper.audio import decode_audio
from faster_whisper.vad import get_speech_timestamps
audio=decode_audio(str(src))
import numpy as np
# Preserve dialogue under music. Choose low-energy cut points instead of deleting quiet passages.
clips=[]
start=0
while start<len(audio):
    if len(audio)-start<29*16000:end=len(audio)
    else:
        lo=start+20*16000
        vol=np.mean(audio[lo:lo+8*16000].reshape(-1,800)**2,axis=1)
        end=lo+(int(np.argmin(np.convolve(vol,np.ones(6),'valid')))+3)*800
    clips.append(dict(start=start/16000,end=end/16000))
    start=end
if not clips:raise ValueError('未检测到日语对白')
segments,info=pipe.transcribe(audio,language='ja',batch_size=7 if device=='cuda' else 2,beam_size=4,
    clip_timestamps=clips,
    word_timestamps=True,condition_on_previous_text=False,without_timestamps=False,no_repeat_ngram_size=6)
def collect(stream,base,scale):
    rows=[]
    for s in stream:
        if s.words:
            words=[[round(w.start,3),round(w.end,3),w.word,round(w.probability,3)] for w in s.words]
            rows.append([s.start,s.end,s.text,words,round(s.avg_logprob,3),round(s.no_speech_prob,3)])
        if len(rows)%10==1:print('progress',round(base+s.end/info.duration*scale,1),flush=True)
    return rows
rows=collect(segments,0,62)
voices=get_speech_timestamps(audio,threshold=.22,min_silence_duration_ms=520,speech_pad_ms=440,min_speech_duration_ms=90,max_speech_duration_s=26)
speech=[]
for part in voices:
    a,b=part['start']/16000,part['end']/16000
    if speech and b-speech[-1]['start']<28 and a-speech[-1]['end']<1.6:
        speech[-1]['end']=b
    else:speech.append(dict(start=a,end=b))
core=[]
if speech:
    parts,_=pipe.transcribe(audio,language='ja',batch_size=6 if device=='cuda' else 2,beam_size=5,
        clip_timestamps=speech,word_timestamps=True,condition_on_previous_text=False,without_timestamps=False)
    core=collect(parts,62,38)
if not rows:raise ValueError('未检测到日语对白')
tmp=dst.with_suffix('.tmp')
tmp.write_text(json.dumps(dict(duration=info.duration,rows=rows,core=core),ensure_ascii=False),encoding='utf8')
tmp.replace(dst)
print('done',len(rows))
