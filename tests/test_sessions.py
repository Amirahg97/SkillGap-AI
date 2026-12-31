import unittest
from agents.session_registry import SessionRegistry, SessionUnavailable


class SessionTests(unittest.TestCase):
    def test_expiration_and_limit(self):
        clock = [0]
        deleted = []
        registry = SessionRegistry(delete=deleted.append, ttl=10, capacity=1, clock=lambda: clock[0])
        first = registry.create()
        registry.release(first, keep=True)
        with self.assertRaises(SessionUnavailable):
            registry.create()
        clock[0] = 11
        second = registry.create()
        self.assertNotEqual(first, second)
        self.assertEqual(deleted, [first])
        with self.assertRaises(SessionUnavailable):
            registry.claim(first)

    def test_no_concurrent_or_replayed_resume(self):
        deleted = []
        registry = SessionRegistry(delete=deleted.append)
        token = registry.create()
        with self.assertRaises(SessionUnavailable):
            registry.claim(token)
        registry.release(token, keep=True)
        registry.claim(token)
        with self.assertRaises(SessionUnavailable):
            registry.claim(token)
        registry.release(token)
        with self.assertRaises(SessionUnavailable):
            registry.claim(token)
        self.assertEqual(deleted, [token])
