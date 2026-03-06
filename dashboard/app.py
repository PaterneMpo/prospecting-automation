"""
app.py — FastAPI Dashboard
"""

import os
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, BackgroundTasks, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Prospecting Automation Demo", version="1.0.0")
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))

pipeline_state: dict = {
    "status": "idle",
    "current_run": None,
    "history": [],
}


class RunRequest(BaseModel):
    mode: str = "demo"
    query: str = "Sales Director SaaS"
    count: int = 10


async def run_pipeline_async(req: RunRequest):
    import sys
    sys.path.insert(0, str(Path(__file__).parent.parent))

    pipeline_state["status"] = "running"
    pipeline_state["current_run"] = {
        "started_at": datetime.now().isoformat(),
        "mode": req.mode, "query": req.query, "count": req.count,
        "leads": [], "total_scraped": 0, "total_enriched": 0, "total_crm_written": 0,
    }

    try:
        from pipeline.orchestrator import run_pipeline
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None, lambda: run_pipeline(mode=req.mode, query=req.query, count=req.count)
        )
        from dataclasses import asdict
        result_dict = asdict(result)
        pipeline_state["current_run"] = result_dict
        pipeline_state["status"] = "done"
        pipeline_state["history"] = [result_dict] + pipeline_state["history"][:9]
    except Exception as e:
        pipeline_state["status"] = "error"
        if pipeline_state["current_run"]:
            pipeline_state["current_run"]["error"] = str(e)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.post("/api/pipeline/run")
async def trigger_pipeline(req: RunRequest, background_tasks: BackgroundTasks):
    if pipeline_state["status"] == "running":
        return JSONResponse({"error": "Pipeline already running"}, status_code=409)
    background_tasks.add_task(run_pipeline_async, req)
    return {"message": "Pipeline started", "mode": req.mode}


@app.get("/api/pipeline/status")
async def get_status():
    return {"status": pipeline_state["status"], "current_run": pipeline_state["current_run"]}


@app.get("/api/pipeline/history")
async def get_history():
    return {"runs": pipeline_state["history"]}


@app.post("/api/pipeline/reset")
async def reset():
    pipeline_state["status"] = "idle"
    pipeline_state["current_run"] = None
    return {"message": "Reset OK"}


@app.get("/health")
async def health():
    return {"status": "ok", "timestamp": datetime.now().isoformat()}
