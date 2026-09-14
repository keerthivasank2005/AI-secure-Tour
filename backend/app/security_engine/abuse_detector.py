from typing import Dict, List, Any
from datetime import datetime, timezone, timedelta
import collections


class AbuseDetector:
    def __init__(self):
        self.request_history: Dict[str, List[datetime]] = collections.defaultdict(list)
        self.failed_logins: Dict[str, List[datetime]] = collections.defaultdict(list)

    def record_request(self, client_ip: str) -> float:
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(minutes=1)
        self.request_history[client_ip] = [t for t in self.request_history[client_ip] if t > cutoff]
        self.request_history[client_ip].append(now)
        return float(len(self.request_history[client_ip]))

    def record_failed_login(self, identifier: str) -> int:
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(minutes=10)
        self.failed_logins[identifier] = [t for t in self.failed_logins[identifier] if t > cutoff]
        self.failed_logins[identifier].append(now)
        return len(self.failed_logins[identifier])

    def get_failed_count(self, identifier: str) -> int:
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(minutes=10)
        self.failed_logins[identifier] = [t for t in self.failed_logins[identifier] if t > cutoff]
        return len(self.failed_logins[identifier])

    def clear_failed_logins(self, identifier: str):
        self.failed_logins[identifier] = []


abuse_detector = AbuseDetector()
