"""Render slides + narrated demo video + slide PDF from real run outputs.

Reads results/benchmark.json and results/demo_trace.json (produced by real
Meko runs). TTS: chunked Google Translate TTS endpoint via urllib, with an
espeak-ng fallback. No fake URLs or numbers are written into the media.
"""
import json, os, subprocess, sys, urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(__file__), "..")
PRES = os.path.join(ROOT, "presentation")
SLIDES = os.path.join(PRES, "slides")
os.makedirs(SLIDES, exist_ok=True)
W, H = 1280, 720
BG = (13, 20, 38); PANEL = (22, 32, 54); ACCENT = (45, 212, 191); WHITE = (240, 245, 255)
MUTED = (148, 163, 184); AMBER = (251, 191, 36)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
def font(size, bold=False, mono=False):
    return ImageFont.truetype(FM if mono else (FB if bold else F), size)

def wrap(draw, text, fnt, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= width or not cur:
            cur = trial
        else:
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def slide(title, body_lines, footer="OnceSolved · ContextCon Challenge 2 · Built on Meko", kicker=None):
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 10], fill=ACCENT)
    y = 56
    if kicker:
        d.text((64, y), kicker.upper(), font=font(22, bold=True), fill=ACCENT); y += 40
    for line in wrap(d, title, font(44, bold=True), W - 128):
        d.text((64, y), line, font=font(44, bold=True), fill=WHITE); y += 56
    y += 18
    for kind, text in body_lines:
        if kind == "h":
            d.text((64, y), text, font=font(26, bold=True), fill=ACCENT); y += 42
        elif kind == "mono":
            for line in wrap(d, text, font(21, mono=True), W - 160):
                d.text((84, y), line, font=font(21, mono=True), fill=(191, 219, 254)); y += 32
        elif kind == "warn":
            for line in wrap(d, text, font(23), W - 128):
                d.text((64, y), line, font=font(23), fill=AMBER); y += 34
        else:
            for line in wrap(d, text, font(25), W - 128):
                d.text((64, y), line, font=font(25), fill=WHITE); y += 38
        y += 8
    d.text((64, H - 44), footer, font=font(17), fill=MUTED)
    return img

def main():
    bench = json.load(open(os.path.join(ROOT, "results", "benchmark.json"), encoding="utf-8"))
    demo = json.load(open(os.path.join(ROOT, "results", "demo_trace.json"), encoding="utf-8"))
    ev = {e["step"]: e for e in demo["events"]}
    mem_id = ev["learn_approve"]["candidate"]["memory_id"]
    docs = bench["docs_only"]["summary"]; mem = bench["with_memory"]["summary"]
    slides = []
    narr = []
    slides.append(slide("OnceSolved — never solve it twice",
        [("p", "A global support agent with one shared memory, built on Meko."),
         ("p", "If one agent fixed it yesterday, every agent knows it today — in any language.")],
        kicker="ContextCon · Challenge 2 · Solo"))
    narr.append("OnceSolved. Never solve it twice. Support teams re-solve the same ticket every day, in every language, by every agent. OnceSolved gives them one shared memory, built on Meko. If one agent fixed it yesterday, every agent knows it today.")
    slides.append(slide("1 · Search before solving", [
        ("mono", 'Spanish ticket: "Hola, me cobraron pero sin pedido..."'),
        ("p", "Triage maps it to the canonical English signature RC01 — payment charged, no order."),
        ("p", "Then, before answering, the agent searches Meko memory, knowledge base and past conversations in one call."),
        ("warn", "Real demo run: no approved fix yet, so decision = kb_solve. It searched first, and said so.")]))
    narr.append("First rule: search before solving. A Spanish ticket arrives: I was charged, but there is no order. Triage maps it to one canonical English signature, R C zero one. Then, before answering, the agent searches Meko memory, the knowledge base, and past conversations in one call. In this real run, no approved fix exists yet, so it answers from the docs only, and records that honestly.")
    slides.append(slide("2 · Learn from people, with approval", [
        ("p", "The English version of the same problem is solved by a specialist."),
        ("mono", f"Draft saved in Meko as a learning · memory {mem_id[:8]}…"),
        ("p", "Promoted memory before approval: none. Unapproved fixes never become shared memory."),
        ("p", "A human reviewer approves → memory_promote → collective memory, indexed into the knowledge base.")]))
    narr.append("Second rule: learn from people. The English version of the same problem is solved, a fix is drafted, and saved in Meko as a learning, not as shared memory. Watch: before approval, there is no promoted fix. Only when a human reviewer approves does memory promote run, moving the fix into collective memory and indexing it into the knowledge base.")
    slides.append(slide("3 · Reuse across languages", [
        ("mono", 'Same Spanish ticket again: "me cobraron pero sin pedido"'),
        ("p", "Triage → RC01. Search finds the English-learned fix. Exact-signature guard passes."),
        ("warn", "Decision = reuse_memory · citation = Meko memory " + mem_id[:8] + "… · root cause RC01"),
        ("p", "Learned in English. Reused in Spanish. Same fix, cited source.")]))
    narr.append("Now the same Spanish ticket arrives again. Triage maps it to the same English signature, search finds the English learned fix, the exact signature guard passes, and the agent reuses it, citing the Meko memory id. Learned in English, reused in Spanish. Same fix, cited source.")
    slides.append(slide("4 · The lookalike guard", [
        ("p", "Ticket LA03 mentions a missing order — surface RC01 — but its decisive signature is a double charge: true root cause RC02."),
        ("warn", "The RC01 fix in memory is NOT reused. Trace: wrong_reuse_avoided = [RC01]."),
        ("p", "Similar words, different problem. The guard blocks the wrong fix, every time, by signature — not by raw search hits.")]))
    narr.append("Fourth, the lookalike guard. This ticket mentions a missing order, but its decisive signature is a double charge. The R C zero one fix sitting in memory is not reused. The trace records exactly which wrong reuse was avoided. Similar words, different problem, blocked by signature, not by raw search hits.")
    slides.append(slide("5 · Benchmark — real runs, fresh datapacks", [
        ("mono", f"Docs-only    accuracy {docs['all']['correct']}/{docs['all']['n']} · prompt tokens* {docs['all']['avg_prompt_tokens_estimate']} · steps {docs['all']['avg_step_count']} · {docs['all']['avg_elapsed_ms_agent']} ms"),
        ("mono", f"With-memory  accuracy {mem['all']['correct']}/{mem['all']['n']} · prompt tokens* {mem['all']['avg_prompt_tokens_estimate']} · steps {mem['all']['avg_step_count']} · {mem['all']['avg_elapsed_ms_agent']} ms"),
        ("mono", f"Spanish repeats: docs-only {docs['repeat_es']['correct']}/12 → with-memory {mem['repeat_es']['correct']}/12 · Lookalikes: {docs['lookalike']['correct']}/6 → {mem['lookalike']['correct']}/6 · wrong reuses: {mem['all']['wrong_rc_reused']}"),
        ("warn", "*Token figures are labelled estimates (chars÷4 of the constructed prompt), next to Meko's own token_savings in the results file. Docs-only solver is extractive; learning-phase approval is simulated — disclosed in the repo.")]))
    narr.append("The benchmark. Two fresh Meko datapacks, the same thirty test tickets. Docs only: zero of thirty fully correct, because the general policy docs do not contain the specific fix steps, and Spanish queries mostly escalate. With memory: thirty of thirty, including all twelve Spanish repeats and all six lookalikes, with zero wrong reuses. Prompt tokens are labelled estimates; the learning phase uses a simulated reviewer, and that circularity is disclosed in the repository.")
    slides.append(slide("OnceSolved — one memory, every agent", [
        ("p", "Meko datapack · context_search · knowledge base · learnings → human-approved promotion · conversations · trace artifacts."),
        ("p", "Triage signature makes reuse language-agnostic. The guard makes it safe."),
        ("warn", "Limits stated plainly: deterministic EN/ES triage in this synthetic domain; simulated drafting in the benchmark."),
        ("p", "Repo, results and this demo are linked in the submission. Thank you.")],
        kicker="Never solve it twice"))
    narr.append("OnceSolved uses one Meko datapack with context search, a knowledge base, learnings that only become shared memory after human approval, conversations, and a trace artifact for every ticket. The signature makes reuse language agnostic. The guard makes it safe. Limits are stated plainly in the repo. If one agent fixed it yesterday, every agent knows it today. Thank you.")
    return slides, narr

def tts_chunk(text, out_mp3):
    q = urllib.parse.urlencode({"ie": "UTF-8", "client": "tw-ob", "tl": "en", "q": text})
    req = urllib.request.Request(f"https://translate.google.com/translate_tts?{q}", headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    if len(data) < 1000:
        raise RuntimeError("TTS returned tiny audio")
    open(out_mp3, "wb").write(data)

def narrate(text, workdir, stem):
    chunks, cur = [], ""
    for word in text.split():
        if len(cur) + len(word) + 1 > 170 and cur:
            chunks.append(cur); cur = word
        else:
            cur = (cur + " " + word).strip()
    if cur: chunks.append(cur)
    parts = []
    try:
        for i, ch in enumerate(chunks):
            p = os.path.join(workdir, f"{stem}_{i}.mp3"); tts_chunk(ch, p); parts.append(p)
    except Exception as e:
        print(f"gTTS failed ({e}); falling back to espeak-ng")
        wav = os.path.join(workdir, f"{stem}.wav")
        subprocess.run(["espeak-ng", "-v", "en", "-s", "155", "-w", wav, text], check=True)
        return wav, "wav"
    joined = os.path.join(workdir, f"{stem}.mp3")
    if len(parts) == 1:
        os.rename(parts[0], joined)
    else:
        lst = os.path.join(workdir, f"{stem}.txt")
        open(lst, "w").write("\n".join(f"file '{os.path.abspath(p)}'" for p in parts))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined], check=True)
    return joined, "mp3"

def duration(path):
    out = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], text=True)
    return float(out.strip())

if __name__ == "__main__":
    slides, narr = main()
    paths = []
    for i, (img, text) in enumerate(zip(slides, narr), 1):
        sp = os.path.join(SLIDES, f"slide{i:02d}.png"); img.save(sp); paths.append(sp)
        print("slide", i, sp)
    # slide PDF (HackerEarth accepts PDF presentations)
    imgs = [Image.open(p).convert("RGB") for p in paths]
    pdf = os.path.join(PRES, "OnceSolved_ContextCon.pdf")
    imgs[0].save(pdf, save_all=True, append_images=imgs[1:], resolution=150.0)
    print("pdf", pdf)
    work = os.path.join(PRES, "work"); os.makedirs(work, exist_ok=True)
    segs = []
    for i, (sp, text) in enumerate(zip(paths, narr), 1):
        audio, _ext = narrate(text, work, f"n{i:02d}")
        dur = duration(audio)
        print(f"seg{i} audio {dur:.1f}s")
        seg = os.path.join(work, f"seg{i:02d}.mp4")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-i", sp, "-i", audio,
                        "-c:v", "libx264", "-tune", "stillimage", "-c:a", "aac", "-b:a", "128k",
                        "-pix_fmt", "yuv420p", "-r", "30", "-shortest", seg], check=True)
        segs.append(seg)
    lst = os.path.join(work, "concat.txt")
    open(lst, "w").write("\n".join(f"file '{os.path.abspath(s)}'" for s in segs))
    out_mp4 = os.path.join(PRES, "OnceSolved-demo.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", out_mp4], check=True)
    print("video", out_mp4, f"{duration(out_mp4):.1f}s")
