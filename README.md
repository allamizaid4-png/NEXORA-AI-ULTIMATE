# NEXORA AI Gateway

An open-source, self-hostable API gateway for coding assistants. It routes requests to:
- **OpenAI** (optional hosted provider; requires your own API key and remains subject to OpenAI service rules).
- **A local or self-hosted OpenAI-compatible model server** such as Ollama or vLLM.
- **A tablet-side local inference endpoint** such as llama.cpp server when reachable on the same network.

This is the server foundation, not a modified ChatGPT APK. The uploaded APK cannot have its server-side behavior replaced by changing URLs alone; a compatible client integration or a separately built Android app is needed.

## Features
- OpenAI-compatible `POST /v1/chat/completions` endpoint.
- Provider routing: `openai:<model-id>` or `local:<model-id>`.
- Gateway API-key protection.
- Provider credentials remain on the server, never in the Android APK.
- Environment-based configuration.

## Run locally
1. Copy `.env.example` to `.env` and set a long random `GATEWAY_API_KEY`.
2. Optionally add `OPENAI_API_KEY`.
3. Install Python 3.11+ and run:

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --host 0.0.0.0 --port 8000
```

## Configure a local model server
For Ollama:
- `LOCAL_BASE_URL=http://127.0.0.1:11434/v1`
- `LOCAL_API_KEY=ollama`

For vLLM or another OpenAI-compatible server, set `LOCAL_BASE_URL` and `LOCAL_API_KEY` to its endpoint and key. The model must already be installed/served by that backend.

## Example request
```bash
curl http://localhost:8000/v1/chat/completions \
  -H "Authorization: Bearer change-this-to-a-long-random-secret" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "local:qwen3-coder",
    "messages": [{"role": "user", "content": "Write a Python function to sort a list."}]
  }'
```

For OpenAI, use `"model": "openai:<your-enabled-model-id>"`.

## Deployment notes
- Do not commit `.env`, API keys, or passwords.
- Use HTTPS and a reverse proxy before exposing the service publicly.
- Restrict CORS to your actual app origin in production.
- Add rate limits, request-size limits, monitoring, and user authentication before multi-user deployment.
- The gateway is configurable, but does not remove provider policies or safety rules. It is intended for legitimate software development, learning, debugging, and defensive security work.

## API
- `GET /health` — health check.
- `GET /v1/models` — configured model aliases.
- `POST /v1/chat/completions` — OpenAI-compatible chat endpoint.

## Status
Starter implementation. Deployment credentials and a model backend are required before it can answer requests. No live server is deployed by this repository alone.
