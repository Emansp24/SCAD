import random
from locust import HttpUser, task, between


class Student(HttpUser):
    wait_time = between(0.5, 1.5)         # a student retries/clicks every 0.5-1.5 s at 8:00
    ENDPOINT = "/v1/bookings"             # overridden by the V2Student subclass

    @task
    def book(self):
        self.client.post(self.ENDPOINT, json={
            "student_id": random.randint(1, 600),
            "seat_id": random.randint(1, 200),
        }, name=self.ENDPOINT)


class V1Student(Student):
    ENDPOINT = "/v1/bookings"


class V2Student(Student):
    ENDPOINT = "/v2/bookings"
