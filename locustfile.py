import json, random, time
from locust import HttpUser, task, constant


class PollUser(HttpUser):
    """Phone that polls /status every 2 s. Staleness = time between the change and the poll that sees it."""
    wait_time = constant(2)

    def on_start(self):
        self.oid, self.seen = random.randrange(50), -1

    @task
    def poll(self):
        d = self.client.get(f"/status/{self.oid}", name="/status").json()
        if d["version"] != self.seen:
            if self.seen != -1:             # skip the first fetch: no change was observed yet
                self.environment.events.request.fire(request_type="STALENESS", name="poll",
                    response_time=(time.time() - d["changed_at"]) * 1000, response_length=0, exception=None)
            self.seen = d["version"]


class SSEUser(HttpUser):
    """Phone that holds /stream open for 20 s, then reconnects. Staleness = change -> event received."""
    wait_time = constant(0.1)

    @task
    def watch(self):
        oid, start, first = random.randrange(50), time.time(), True
        try:
            with self.client.get(f"/stream/{oid}", stream=True, name="/stream (connect)", timeout=30, catch_response=True) as r:
                for line in r.iter_lines():
                    if time.time() - start > 20:
                        break
                    if line.startswith(b"data:"):
                        d = json.loads(line[5:])
                        if first:           # initial snapshot, not a change
                            first = False
                            continue
                        self.environment.events.request.fire(request_type="STALENESS", name="sse",
                            response_time=(time.time() - d["changed_at"]) * 1000, response_length=len(line), exception=None)
                r.success()
        except Exception as e:
            self.environment.events.request.fire(request_type="SSE", name="stream error",
                response_time=0, response_length=0, exception=e)
