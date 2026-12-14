"""LibSeat booking spike: v1 = confirm inside request, v2 = queue + worker thread."""
import os, queue, threading, time
from fastapi import FastAPI

CONFIRM_SECONDS = 0.3                     # slow confirmation step (~300 ms)
WORKERS = int(os.getenv("WORKERS", "1"))  # worker threads draining the queue

app = FastAPI()
jobs: "queue.Queue[tuple[dict, float]]" = queue.Queue()
stats = {"confirmed": 0, "max_delay_s": 0.0}


def confirm(booking: dict) -> None:
    time.sleep(CONFIRM_SECONDS)           # stands in for seat lock + email/SMS


def worker() -> None:
    while True:
        booking, queued_at = jobs.get()
        confirm(booking)
        stats["confirmed"] += 1
        stats["max_delay_s"] = max(stats["max_delay_s"], time.time() - queued_at)
        jobs.task_done()


for _ in range(WORKERS):
    threading.Thread(target=worker, daemon=True).start()


@app.post("/v1/bookings")                 # sync def -> runs in FastAPI threadpool
def book_v1(booking: dict):
    confirm(booking)                      # client waits for the confirmation
    return {"status": "confirmed"}


@app.post("/v2/bookings")
def book_v2(booking: dict):
    jobs.put((booking, time.time()))      # hand off, answer immediately
    return {"status": "received"}


@app.get("/v2/stats")
def v2_stats():
    return {"queue_depth": jobs.qsize(), **stats}
