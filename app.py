import time
import uuid
from collections import deque

from fastapi import FastAPI, Request
from fastapi.responses import Response, JSONResponse
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST

app = FastAPI()

EMAIL = "22f1001328@ds.study.iitm.ac.in"
START_TIME = time.time()

REQUEST_COUNTER = Counter("http_requests_total", "Total HTTP requests received")

LOG_BUFFER = deque(maxlen=1000)


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    request_id = str(uuid.uuid4())
    request.state.request_id = request_id

    REQUEST_COUNTER.inc()

    response = await call_next(request)

    LOG_BUFFER.append({
        "level": "info",
        "ts": time.time(),
        "path": request.url.path,
        "request_id": request_id,
        "status": response.status_code,
    })

    response.headers["X-Request-ID"] = request_id
    return response


@app.get("/work")
async def work(n: int = 1):
    total = 0
    for i in range(max(n, 0)):
        total += i * i  # trivial CPU work per unit
    return {"email": EMAIL, "done": n}


@app.get("/metrics")
async def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/healthz")
async def healthz():
    uptime = time.time() - START_TIME
    return {"status": "ok", "uptime_s": uptime}


@app.get("/logs/tail")
async def logs_tail(limit: int = 10):
    entries = list(LOG_BUFFER)[-limit:]
    return JSONResponse(content=entries)