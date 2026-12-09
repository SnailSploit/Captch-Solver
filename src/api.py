import asyncio
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl
from typing import Literal, Optional
from src.solver import solve_url

app = FastAPI(title="CaptchaSolver", version="1.0.0")


class SolveRequest(BaseModel):
    url: str
    captcha_type: Literal["recaptcha_v2", "hcaptcha", "turnstile", "auto"] = "auto"


class SolveResponse(BaseModel):
    success: bool
    token: Optional[str] = None
    captcha_type: Optional[str] = None
    cookies: Optional[dict] = None
    error: Optional[str] = None


@app.post("/solve", response_model=SolveResponse)
async def solve(req: SolveRequest):
    try:
        result = await solve_url(str(req.url), req.captcha_type)
        return SolveResponse(**result)
    except asyncio.TimeoutError:
        raise HTTPException(status_code=504, detail="Solve timeout")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health():
    return {"status": "ok"}
