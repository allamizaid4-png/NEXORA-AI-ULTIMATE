import os
from typing import Any, AsyncIterator

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI
from pydantic import BaseModel, ConfigDict

APP_NAME = "NEXORA AI Gateway"
GATEWAY_API_KEY = os.getenv("GATEWAY_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
LOCAL_BASE_URL = os.getenv("LOCAL_BASE_URL", "http://127.0.0.1:11434/v1")
LOCAL_API_KEY = os.getenv("LOCAL_API_KEY", "ollama")
ALLOWED_ORIGINS = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost").split(",") if x.strip()]

app = FastAPI(title=APP_NAME, version="0.1.0")
app.add_middleware(
    CORSMiddleware, allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False, allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)

class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="allow")
    model: str
    messages: list[dict[str, Any]]
    temperature: float | None = None
    top_p: float | None = None
    max_tokens: int | None = None
    stream: bool = False

def check_gateway_key(authorization: str | None) -> None:
    if not GATEWAY_API_KEY:
        raise HTTPException(503, "Server is not configured: set GATEWAY_API_KEY.")
    if authorization != f"Bearer {GATEWAY_API_KEY}":
        raise HTTPException(401, "Invalid gateway API key.")

def get_provider(alias: str) -> tuple[AsyncOpenAI, str]:
    if alias.startswith("openai:"):
        if not OPENAI_API_KEY:
            raise HTTPException(503, "OpenAI provider is not configured.")
        return AsyncOpenAI(api_key=OPENAI_API_KEY, base_url=OPENAI_BASE_URL), alias.removeprefix("openai:")
    if alias.startswith("local:"):
        return AsyncOpenAI(api_key=LOCAL_API_KEY, base_url=LOCAL_BASE_URL), alias.removeprefix("local:")
    raise HTTPException(400, "Model must begin with 'openai:' or 'local:'.")

@app.get("/health")
async def health():
    return {"status": "ok", "service": APP_NAME}

@app.get("/v1/models")
async def models(authorization: str | None = Header(default=None)):
    check_gateway_key(authorization)
    data = [{"id": "local:<model-id>", "object": "model", "owned_by": "local-backend"}]
    if OPENAI_API_KEY:
        data.insert(0, {"id": "openai:<model-id>", "object": "model", "owned_by": "openai"})
    return {"object": "list", "data": data}

@app.post("/v1/chat/completions")
async def chat_completions(request: ChatRequest, authorization: str | None = Header(default=None)):
    check_gateway_key(authorization)
    client, model_id = get_provider(request.model)
    payload = request.model_dump(exclude={"model", "stream"}, exclude_none=True)
    if request.stream:
        async def event_stream() -> AsyncIterator[str]:
            try:
                stream = await client.chat.completions.create(model=model_id, stream=True, **payload)
                async for chunk in stream:
                    yield f"data: {chunk.model_dump_json()}\\n\\n"
                yield "data: [DONE]\\n\\n"
            except Exception:
                yield 'data: {"error":{"message":"Provider request failed"}}\\n\\n'
                yield "data: [DONE]\\n\\n"
            finally:
                await client.close()
        return StreamingResponse(event_stream(), media_type="text/event-stream")
    try:
        result = await client.chat.completions.create(model=model_id, **payload)
        return result.model_dump()
    except Exception as exc:
        raise HTTPException(502, f"Model provider request failed: {type(exc).__name__}")
    finally:
        await client.close()
