"""CampusEats order-status spike: /status/{id} (polling) vs /stream/{id} (SSE)."""
import asyncio, json, random, time
from fastapi import FastAPI
from fastapi.responses import StreamingResponse

STAGES = ["received", "cooking", "ready"]
app = FastAPI()
orders = {i: {"stage": 0, "version": 0, "changed_at": time.time()} for i in range(50)}
subscribers: dict[int, list[asyncio.Queue]] = {i: [] for i in range(50)}


def view(oid: int) -> dict:
    o = orders[oid]
    return {"order": oid, "status": STAGES[o["stage"]], "version": o["version"], "changed_at": o["changed_at"]}


async def simulator():                      # changes the status of a random order every 0.2 s
    while True:
        await asyncio.sleep(0.2)
        oid = random.randrange(50)
        o = orders[oid]
        o["stage"] = (o["stage"] + 1) % 3   # received -> cooking -> ready -> (new order) received
        o["version"] += 1
        o["changed_at"] = time.time()
        for q in subscribers[oid]:
            q.put_nowait(view(oid))


@app.on_event("startup")
async def start():
    asyncio.create_task(simulator())


@app.get("/status/{oid}")                   # variant A: client polls this every 2 s
async def status(oid: int):
    return view(oid)


@app.get("/stream/{oid}")                   # variant B: server pushes only when status changes
async def stream(oid: int):
    q: asyncio.Queue = asyncio.Queue()
    subscribers[oid].append(q)

    async def events():
        try:
            yield f"data: {json.dumps(view(oid))}\n\n"
            while True:
                try:
                    yield f"data: {json.dumps(await asyncio.wait_for(q.get(), 5))}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"   # heartbeat so proxies/clients keep the idle stream open
        finally:
            subscribers[oid].remove(q)
    return StreamingResponse(events(), media_type="text/event-stream")
