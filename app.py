import os, re, uuid, subprocess, shutil
from pathlib import Path
from fastapi import FastAPI, Form, BackgroundTasks
from fastapi.responses import HTMLResponse, FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageDraw, ImageFont
from gtts import gTTS

BASE = Path(__file__).parent
OUT = BASE / "outputs"
OUT.mkdir(exist_ok=True)
app = FastAPI(title="AI Cloud Video Creator")
app.mount("/static", StaticFiles(directory=BASE / "static"), name="static")
app.mount("/outputs", StaticFiles(directory=OUT), name="outputs")
JOBS = {}

def clean_name(s):
    return re.sub(r"[^a-zA-Z0-9_-]+", "-", s.strip())[:40] or "video"

def make_script(topic, language, duration):
    # Starter script engine. Replace with an LLM provider for richer scripts.
    intros = {
        "Punjabi": f"ਅੱਜ ਅਸੀਂ ਜਾਣਾਂਗੇ {topic} ਬਾਰੇ। ਇਹ ਵਿਸ਼ਾ ਸਾਡੇ ਲਈ ਕਈ ਦਿਲਚਸਪ ਗੱਲਾਂ ਲੈ ਕੇ ਆਉਂਦਾ ਹੈ।",
        "Hindi": f"आज हम {topic} के बारे में जानेंगे। यह विषय कई रोचक जानकारियाँ सामने लाता है।",
        "English": f"Today, we are exploring {topic}. This subject has several interesting details worth discovering."
    }
    bodies = {
        "Punjabi": [
            f"{topic} ਨੂੰ ਸਮਝਣ ਲਈ ਇਸਦਾ ਪਿਛੋਕੜ ਜਾਣਨਾ ਜ਼ਰੂਰੀ ਹੈ।",
            "ਇਸ ਨਾਲ ਜੁੜੇ ਮੁੱਖ ਤੱਥ ਸਾਨੂੰ ਇਸਦੀ ਮਹੱਤਤਾ ਸਮਝਾਉਂਦੇ ਹਨ।",
            "ਇਸ ਵਿਸ਼ੇ ਤੋਂ ਸਾਨੂੰ ਨਵੀਂ ਜਾਣਕਾਰੀ ਅਤੇ ਸੋਚਣ ਲਈ ਕਈ ਪੱਖ ਮਿਲਦੇ ਹਨ।",
            "ਆਓ, ਇਸ ਜਾਣਕਾਰੀ ਨੂੰ ਯਾਦ ਰੱਖੀਏ ਅਤੇ ਹੋਰ ਸਿੱਖਣ ਦੀ ਕੋਸ਼ਿਸ਼ ਕਰੀਏ।"
        ],
        "Hindi": [
            f"{topic} को समझने के लिए इसकी पृष्ठभूमि जानना ज़रूरी है।",
            "इससे जुड़े मुख्य तथ्य इसकी अहमियत को स्पष्ट करते हैं।",
            "यह विषय हमें नई जानकारी और सोचने के कई पहलू देता है।",
            "इस जानकारी को याद रखें और आगे भी सीखते रहें।"
        ],
        "English": [
            f"To understand {topic}, it helps to look at its background.",
            "The key details reveal why this subject matters.",
            "It offers useful information and several perspectives to consider.",
            "Keep exploring the topic and learning from reliable sources."
        ]
    }
    count = 4 if duration == "1–3 minutes" else 3
    return [intros[language]] + bodies[language][:count]

def get_font(size):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansGurmukhi-Regular.ttf",
        "C:/Windows/Fonts/arial.ttf"
    ]
    for p in candidates:
        if os.path.exists(p):
            try: return ImageFont.truetype(p, size)
            except: pass
    return ImageFont.load_default()

def wrap_text(draw, text, font, max_width):
    words, lines, line = text.split(), [], ""
    for word in words:
        test = (line + " " + word).strip()
        if draw.textbbox((0,0), test, font=font)[2] <= max_width:
            line = test
        else:
            if line: lines.append(line)
            line = word
    if line: lines.append(line)
    return lines

def make_card(text, topic, path, idx, total):
    img = Image.new("RGB", (1280, 720), (15, 23, 42))
    d = ImageDraw.Draw(img)
    # subtle layered gradient-like panels
    d.rounded_rectangle((55, 55, 1225, 665), radius=34, fill=(24, 38, 65), outline=(65, 92, 130), width=3)
    d.text((95, 92), "AI CLOUD VIDEO CREATOR", font=get_font(27), fill=(130, 190, 255))
    d.text((95, 150), topic[:70], font=get_font(43), fill=(255,255,255))
    font = get_font(38)
    lines = wrap_text(d, text, font, 1060)
    y = 300
    for line in lines[:5]:
        d.text((105, y), line, font=font, fill=(235, 241, 250))
        y += 62
    d.text((105, 610), f"SCENE {idx+1} / {total}", font=get_font(24), fill=(145, 170, 205))
    img.save(path)

def render_job(job_id, topic, language, duration):
    try:
        JOBS[job_id]["status"] = "Creating scenes"
        sentences = make_script(topic, language, duration)
        work = OUT / job_id
        work.mkdir(exist_ok=True)
        audio_paths, card_paths = [], []
        for i, sentence in enumerate(sentences):
            card = work / f"scene_{i:02d}.png"
            make_card(sentence, topic, card, i, len(sentences))
            card_paths.append(card)
            audio = work / f"voice_{i:02d}.mp3"
            try:
                lang_code = {"Punjabi":"pa", "Hindi":"hi", "English":"en"}[language]
                gTTS(sentence, lang=lang_code).save(str(audio))
                audio_paths.append(audio)
            except Exception:
                audio_paths.append(None)
        JOBS[job_id]["status"] = "Rendering video"
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise RuntimeError("FFmpeg is not installed. Install FFmpeg and restart the app.")
        segments = []
        for i, card in enumerate(card_paths):
            seg = work / f"segment_{i:02d}.mp4"
            audio = audio_paths[i]
            if audio and audio.exists():
                cmd = [ffmpeg, "-y", "-loop", "1", "-i", str(card), "-i", str(audio),
                       "-c:v", "libx264", "-tune", "stillimage", "-c:a", "aac",
                       "-b:a", "128k", "-pix_fmt", "yuv420p", "-shortest", "-vf", "scale=1280:720", str(seg)]
            else:
                cmd = [ffmpeg, "-y", "-loop", "1", "-i", str(card), "-f", "lavfi",
                       "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                       "-t", "5", "-c:v", "libx264", "-c:a", "aac", "-pix_fmt", "yuv420p",
                       "-shortest", str(seg)]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            segments.append(seg)
        concat = work / "concat.txt"
        concat.write_text("".join(f"file '{p.as_posix()}'\n" for p in segments), encoding="utf-8")
        final = OUT / f"{job_id}.mp4"
        subprocess.run([ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat),
                        "-c", "copy", str(final)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        JOBS[job_id].update(status="Completed", url=f"/outputs/{job_id}.mp4", script=sentences)
    except Exception as e:
        JOBS[job_id].update(status="Failed", error=str(e))

@app.get("/", response_class=HTMLResponse)
def home():
    return (BASE / "static" / "index.html").read_text(encoding="utf-8")

@app.post("/api/create-video")
def create_video(background_tasks: BackgroundTasks, topic: str = Form(...),
                 language: str = Form("Punjabi"), duration: str = Form("1–3 minutes")):
    if not topic.strip():
        return JSONResponse({"error":"Please enter a topic"}, status_code=400)
    job_id = uuid.uuid4().hex[:12]
    JOBS[job_id] = {"status":"Queued", "topic":topic}
    background_tasks.add_task(render_job, job_id, topic.strip(), language, duration)
    return {"job_id":job_id, "status":"Queued"}

@app.get("/api/video-status/{job_id}")
def video_status(job_id: str):
    return JOBS.get(job_id, {"status":"Not found"})

@app.get("/api/health")
def health():
    return {"ok": True, "app":"AI Cloud Video Creator"}
