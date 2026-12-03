import json

import redis
from django.conf import settings


class Memory:
    """Per-job key/value store. Values are JSON; keys are namespaced by job id."""

    def __init__(self, url=None, client=None, prefix="job"):
        self.prefix = prefix
        self.client = client or redis.Redis.from_url(
            url or settings.REDIS_URL, decode_responses=True
        )

    def _key(self, job_id, key):
        return f"{self.prefix}:{job_id}:{key}"

    def set(self, job_id, key, value):
        self.client.set(self._key(job_id, key), json.dumps(value, default=str))

    def get(self, job_id, key, default=None):
        raw = self.client.get(self._key(job_id, key))
        if raw is None:
            return default
        return json.loads(raw)

    def delete(self, job_id, key):
        self.client.delete(self._key(job_id, key))

    def keys(self, job_id):
        pattern = self._key(job_id, "*")
        prefix_length = len(self._key(job_id, ""))
        return sorted(key[prefix_length:] for key in self.client.scan_iter(match=pattern))

    def clear(self, job_id):
        keys = list(self.client.scan_iter(match=self._key(job_id, "*")))
        if keys:
            self.client.delete(*keys)
