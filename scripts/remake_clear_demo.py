"""Remake OnceSolved live demo: natural human-like neural voice (edge-tts en-IN-NeerjaNeural), loudnorm, burned captions. Synthetic narration, not a real human recording.
Reuses video/parts/s1.png..s7.png. Output video/OnceSolved-live-demo-clear.mp4
"""
import asyncio, os, re, subprocess
import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "video", "clear")
os.makedirs(OUT, exist_ok=True)
VOICE = "en-IN-NeerjaNeural"
RATE = "-10%"

SCENES = [
 "OnceSolved. Never solve it twice. This is the live demo, running in your browser. A support agent searches human-approved memory before solving. So the same problem is never solved twice.",
 "One. A Spanish ticket arrives: charged, but no order. Triage maps it to root cause R C zero one. Search finds no approved fix yet. So the agent answers from product documents. It drafts a private hypothesis. And it escalates. Five steps. Nothing is shared yet.",
 "Two. A human clicks Promote. The exact same ticket now reuses the approved fix, with its memory citation. Four steps. The trace is SHA-256 hashed. And the page verified that hash live.",
 "Three. Lookalike safety. Six tickets mention a different problem than their decisive signature. Wrong-fix reuses right now: zero out of six. Reuse only follows the exact signature.",
 "Four. The controlled benchmark, rerun for real on local Meko. Thirty test tickets. Documents only: zero correct. With memory: thirty of thirty. Zero wrong reuses. And the honest limit: the learning phase is simulated, and disclosed in the repository.",
 "Five. What is live, and what is not. This Pages demo is live. The full Worker needs Cloudflare, Gemini, and Meko secrets, supplied securely. Until then, it reports exactly that, instead of pretending.",
 "Try it yourself. Open the live demo. Run the Spanish cold ticket. Promote the fix. And run it warm. Thank you.",
]

def dur(p):
    r = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p],capture_output=True,text=True)
    return float(r.stdout.strip())

def ts(t):
    return f"{int(t//3600):02d}:{int((t%3600)//60):02d}:{t%60:06.3f}".replace(".",",")

def make_cues(text, total):
    chunks=[]
    for sent in re.split(r"(?<=[.!?])\s+", text.strip()):
        if len(sent) <= 52:
            chunks.append(sent)
        else:
            # split long sentence at commas / conjunctions
            pieces = re.split(r"(?<=,)\s+|(?=\s+(?:and|but|so)\s+)", sent)
            cur=""
            for pc in pieces:
                pc=pc.strip()
                if not pc: continue
                if len(cur)+len(pc)+1 <= 52:
                    cur=(cur+" "+pc).strip()
                else:
                    if cur: chunks.append(cur)
                    cur=pc
            if cur: chunks.append(cur)
    weights=[max(len(c),6) for c in chunks]
    tot=sum(weights); t=0.15; out=[]
    for c,w in zip(chunks,weights):
        span=total*w/tot
        out.append((t, t+span, c)); t+=span
    if out: out[-1]=(out[-1][0], total-0.05, out[-1][2])
    return out

async def tts(text, path):
    await edge_tts.Communicate(text, VOICE, rate=RATE).save(path)

async def main():
    parts=[]
    for i, text in enumerate(SCENES,1):
        img=os.path.join(ROOT,"video","parts",f"s{i}.png")
        mp3=os.path.join(OUT,f"c{i}.mp3")
        wav=os.path.join(OUT,f"c{i}.wav")
        srt=os.path.join(OUT,f"c{i}.srt")
        seg=os.path.join(OUT,f"seg{i}.mp4")
        if not (os.path.exists(mp3) and os.path.getsize(mp3)>1000):
            await tts(text, mp3)
        d=dur(mp3)
        subprocess.run(["ffmpeg","-y","-v","error","-i",mp3,"-ar","48000","-ac","1",wav],check=True)
        with open(srt,"w") as f:
            for n,(a,b,c) in enumerate(make_cues(text,d),1):
                f.write(f"{n}\n{ts(a)} --> {ts(b)}\n{c}\n\n")
        subprocess.run(["ffmpeg","-y","-v","error","-loop","1","-framerate","30","-i",img,"-i",wav,
            "-vf",f"subtitles={srt}","-af","highpass=f=70,loudnorm=I=-16:TP=-1.5:LRA=11",
            "-c:v","libx264","-preset","ultrafast","-crf","19",
            "-pix_fmt","yuv420p","-r","30","-c:a","aac","-b:a","160k","-ar","48000","-shortest",seg],check=True)
        parts.append(seg); print(f"scene {i}: {d:.1f}s")
    lst=os.path.join(OUT,"list.txt")
    with open(lst,"w") as f:
        for p in parts: f.write(f"file '{p}'\n")
    final=os.path.join(ROOT,"video","OnceSolved-live-demo-clear.mp4")
    subprocess.run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",lst,"-c","copy",final],check=True)
    print("final",final,dur(final))

if __name__=="__main__":
    asyncio.run(main())
