import time


class CircuitBreaker:
    """Opens after `max_failures` failures in a row; lets one call through after `cooldown_s`."""

    def __init__(self, max_failures: int, cooldown_s: float, clock=time.monotonic):
        self.max_failures = max_failures
        self.cooldown_s = cooldown_s
        self.clock = clock
        self.failures = 0
        self.opened_at: float | None = None

    @property
    def state(self) -> str:
        if self.opened_at is None:
            return "closed"
        if self.clock() - self.opened_at >= self.cooldown_s:
            return "half_open"
        return "open"

    def allow(self) -> bool:
        return self.state != "open"

    def record_success(self) -> None:
        self.failures = 0
        self.opened_at = None

    def record_failure(self) -> None:
        self.failures += 1
        if self.failures >= self.max_failures or self.state == "half_open":
            self.opened_at = self.clock()
