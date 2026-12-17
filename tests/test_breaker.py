from app.breaker import CircuitBreaker


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def test_opens_after_failures_and_recovers_after_cooldown():
    clock = Clock()
    b = CircuitBreaker(max_failures=3, cooldown_s=10, clock=clock)
    for _ in range(3):
        assert b.allow()
        b.record_failure()
    assert b.state == "open" and not b.allow()

    clock.now = 10
    assert b.state == "half_open" and b.allow()
    b.record_success()
    assert b.state == "closed"


def test_half_open_failure_reopens():
    clock = Clock()
    b = CircuitBreaker(max_failures=1, cooldown_s=5, clock=clock)
    b.record_failure()
    clock.now = 5
    assert b.state == "half_open"
    b.record_failure()
    assert b.state == "open"
