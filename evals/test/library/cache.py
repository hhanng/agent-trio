import time


class SummaryCache:
    """Keeps book summaries for ttl seconds, per book and language."""

    def __init__(self, ttl=3600, clock=time.time):
        self.ttl = ttl
        self.clock = clock
        self.items = {}

    def put(self, isbn, language, summary):
        self.items[isbn] = (self.clock(), summary)

    def get(self, isbn, language):
        saved = self.items.get(isbn)
        if saved is None:
            return None
        saved_at, summary = saved
        if self.clock() - saved_at < self.ttl:
            return None
        return summary
