"""Build the short OnceSolved live-demo video (slideshow + espeak narration).

Inputs: video-assets/scene1-cold.png, video-assets/scene2-warm-guard.png
(screenshots of the live GitHub Pages demo after a real cold run and a real
warm+guard run). Output: video/OnceSolved-live-demo.mp4.
All numbers spoken/written are OnceSolved's own measured results.
"""
import os, subprocess, textwrap
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1920, 1080
BG = (15, 20, 25); CARD = (26, 34, 44); FG = (232, 238, 244); MUT = (159, 176, 192); ACC = (242, 181, 69); GRN = (55, 201, 120)

def font(sz, bold=False):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()

def slide(title, lines, accent=ACC):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.rounded_rectangle([110, 110, 1810, 970], 28, fill=CARD)
    d.rectangle([110, 110, 1810, 126], fill=accent)
    y = 210
    for ln in title.split("\n"):
        d.text((170, y), ln, font=font(64, True), fill=FG); y += 86
    y += 30
    for ln in lines:
        for part in textwrap.wrap(ln, 62):
            d.text((170, y), part, font=font(38), fill=MUT); y += 58
        y += 14
    d.text((170, 900), "OnceSolved · ContextCon Challenge 2 · original build", font=font(28), fill=MUT)
    return im

def shot(path, crop=None):
    im = Image.new("RGB", (W, H), BG)
    s = Image.open(path).convert("RGB")
    if crop: s = s.crop(crop)
    s.thumbnail((1760, 980))
    im.paste(s, ((W - s.width)//2, (H - s.height)//2))
    return im

def speak(text, wav):
    subprocess.run(["espeak-ng", "-v", "en+f3", "-s", "152", "-w", wav, text], check=True)
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav], capture_output=True, text=True)
    return float(r.stdout.strip())

def main():
    out = os.path.join(ROOT, "video"); os.makedirs(out, exist_ok=True); os.makedirs(os.path.join(out, "parts"), exist_ok=True)
    s2 = os.path.join(ROOT, "video-assets", "scene2-warm-guard.png")
    s2im = Image.open(s2); gw, gh = s2im.size
    scenes = [
        (slide("OnceSolved\nNever Solve It Twice", ["Live demo — a global support memory that searches human-approved fixes before solving again.", "Cold ticket → private hypothesis → human promotion → warm reuse."]), 
         "OnceSolved. Never solve it twice. This is the live demo, running in your browser. A support agent searches human-approved memory before solving, so the same problem is never solved twice."),
        (shot(os.path.join(ROOT, "video-assets", "scene1-cold.png")),
         "One. A Spanish ticket arrives: charged, but no order. Triage maps it to root cause R C zero one. Search finds no approved fix yet, so the agent answers from product docs, drafts a private hypothesis, and escalates. Five steps. Nothing is shared yet."),
        (shot(s2),
         "Two. A human clicks Promote. The exact same ticket now reuses the approved fix, with its memory citation, in four steps. The trace is SHA-256 hashed, and the page verified that hash live."),
        (shot(s2, crop=(0, int(gh*0.62), gw, gh)),
         "Three. Lookalike safety. Six tickets that mention a different problem than their decisive signature. Wrong-fix reuses right now: zero out of six. Reuse only follows the exact signature."),
        (slide("Measured benchmark\n(real Meko run)", ["30 test tickets, fresh datapacks per arm, real local Meko.", "Documents only: 0 of 30 correct · 3.0 avg steps · 412.5 ms avg · token estimate 122.7", "With memory: 30 of 30 correct · 4.0 avg steps · 509.3 ms avg · token estimate 108.1", "Wrong root-cause reuses: 0 in both arms.", "Honest limit: learning-phase fixes are drafted from the playbook by a simulated specialist and approved by a simulated reviewer in this benchmark — full disclosure in the repo. Token figures are labelled estimates; Gemini real usage needs a key."]),
         "Four. The controlled benchmark, rerun for real on local Meko. Thirty test tickets. Documents only: zero correct. With memory: thirty of thirty. Zero wrong reuses. And the honest limit: the learning phase is simulated, disclosed in the repository."),
        (slide("Live stack\nand one honest blocker", ["GitHub Pages demo: live now (this video was recorded from it).", "Cloudflare Worker + D1 + Gemini + Meko MCP code is in web/ and unit-tested.", "Exact blocker for a workers.dev URL: no Cloudflare, Gemini, or Meko Cloud secrets are in this environment. LIVE_DEPLOY.md lists the secure steps. Nothing here is faked."]),
         "Five. What is live, and what is not. This Pages demo is live. The full Worker needs Cloudflare, Gemini, and Meko secrets, supplied securely. Until then it reports exactly that, instead of pretending."),
        (slide("Try it yourself", ["Live demo: vikashthakur2208-alt.github.io/oncesolved", "Repo: github.com/vikashthakur2208-alt/oncesolved", "Run the Spanish cold ticket, promote the fix, run it warm."]),
         "Try it yourself. Open the live demo, run the Spanish cold ticket, promote the fix, and run it warm. Thank you."),
    ]
    parts = []
    for i, (im, text) in enumerate(scenes, 1):
        img = os.path.join(out, "parts", f"s{i}.png"); wav = os.path.join(out, "parts", f"s{i}.wav"); mp4 = os.path.join(out, "parts", f"s{i}.mp4")
        im.save(img); dur = speak(text, wav)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", img, "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-shortest", mp4], check=True)
        parts.append(mp4); print(f"scene {i}: {dur:.1f}s")
    lst = os.path.join(out, "parts", "list.txt")
    open(lst, "w").write("\n".join(f"file '{p}'" for p in parts))
    final = os.path.join(out, "OnceSolved-live-demo.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", final], check=True)
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,size", "-of", "csv=p=0", final], capture_output=True, text=True)
    print("final:", final, r.stdout.strip())

if __name__ == "__main__":
    main()
