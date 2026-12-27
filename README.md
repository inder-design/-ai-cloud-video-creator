# AI Cloud Video Creator — Starter MVP

A small web app that accepts a topic and creates a narrated MP4 using scene title cards, text-to-speech, and FFmpeg.

## Requirements
- Python 3.10+
- FFmpeg installed and available on PATH
- Internet access for gTTS voice generation

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload
```
Open http://127.0.0.1:8000

## Current MVP capabilities
- Web dashboard
- Punjabi / Hindi / English selection
- Topic-based starter script
- Voiceover via gTTS
- Generated scene cards
- MP4 rendering and download
- Background job status polling

## Important limitations
This is a runnable starter, not yet a fully autonomous generative-video platform:
- Script generation currently uses a simple template. Add an LLM provider for factual, richer scripts.
- Visuals are designed scene cards, not AI-generated photorealistic images.
- The app stores jobs in memory; use Redis + Celery/RQ and a database for production.
- Local output storage is used; connect object storage (e.g. Supabase Storage or S3) for cloud deployment.
- gTTS requires internet and may not provide ideal Punjabi voice quality. Test language output before production use.
- Do not deploy publicly without authentication, rate limits, job isolation, and upload/output security.

## Production next steps
1. Add an LLM adapter (Gemini or another provider) and source citations/fact checks for documentary topics.
2. Add image generation per scene, with provider-specific API adapter.
3. Add optional image-to-video generation.
4. Add Redis queue and persistent database.
5. Add cloud object storage and signed download URLs.
6. Add user authentication, quotas, moderation, and monitoring.
7. Deploy API + worker on a server with FFmpeg; deploy frontend/API together or split them.

## API
- `GET /api/health`
- `POST /api/create-video` (multipart: topic, language, duration)
- `GET /api/video-status/{job_id}`


## Deploy on Render from iPhone
1. Create a GitHub account and a **public** repository.
2. Upload the project files, keeping `static/index.html` inside the `static` folder.
3. Create a Render account and choose **New > Web Service**.
4. Connect GitHub and select this repository.
5. Choose the **Free** plan and Docker runtime, then deploy.
6. Open the `onrender.com` URL when the deploy finishes.

The Dockerfile installs FFmpeg. Render's free filesystem is ephemeral and the service may sleep after inactivity; generated videos can be lost after restarts. This starter is for testing, not production.


## AI scene images
The app now attempts to generate one cinematic 16:9 image per scene using the Pollinations image endpoint. If image generation fails or is rate-limited, it falls back to a local title card so video rendering can continue. You can optionally set `POLLINATIONS_API_KEY` in Render Environment if your provider account requires a key. Public endpoint availability, rate limits, and terms may change; this is not guaranteed unlimited free service.
