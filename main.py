"""Serve the chat page and connect browser requests to the agent."""

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

from agent.memory import allow_request, open_conversation
from agent.prompt import SYSTEM_PROMPT
from agent.workflow import reply

app = FastAPI(title="EcoGuard")
app.mount("/web", StaticFiles(directory=ROOT / "web"), name="web")
COOKIE = "ds314_session"


class ChatInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    message: str = Field(min_length=1, max_length=1500)


def browser_chat(request, response, *, reset=False):
    current = request.cookies.get(COOKIE)
    token, conversation = open_conversation(current, reset=reset)
    if token != current:
        response.set_cookie(
            COOKIE, token, httponly=True, samesite="strict",
            secure=request.url.scheme == "https" or os.getenv("RENDER") == "true",
        )
    response.headers["Cache-Control"] = "no-store"
    return conversation


@app.get("/health")
def health():
    return {"status": "ok", "service": "EcoGuard"}


@app.get("/")
def home():
    return FileResponse(ROOT / "web" / "index.html")


@app.get("/api/session")
def session(request: Request, response: Response):
    conversation = browser_chat(request, response)
    with conversation.lock:
        configured = bool(SYSTEM_PROMPT.strip() and os.getenv("GEMINI_API_KEY", "").strip())
        return {"configured": configured, "messages": list(conversation.messages)}


@app.post("/api/reset")
def reset(request: Request, response: Response):
    browser_chat(request, response, reset=True)
    return {"messages": []}


@app.post("/api/chat")
def chat(body: ChatInput, request: Request, response: Response):
    # All tools are read-only and public. The limit below protects the model quota.
    conversation = browser_chat(request, response)
    if not conversation.lock.acquire(blocking=False):
        raise HTTPException(409, "Please wait for your previous message to finish.")
    try:
        if not allow_request(conversation):
            raise HTTPException(429, "Too many messages. Please wait a minute and try again.")
        result = reply(body.message, list(conversation.messages), dict(conversation.facts))
        conversation.remember(body.message, result["answer"])
        return result
    finally:
        conversation.lock.release()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))
