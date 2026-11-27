from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from backend.main import app


class ApiContractTests(unittest.TestCase):
    def test_health_contract(self) -> None:
        route = next(route for route in app.routes if getattr(route, "path", None) == "/health")
        self.assertEqual(route.endpoint()["status"], "ok")

    def test_routes_are_registered(self) -> None:
        paths = {getattr(route, "path", "") for route in app.routes}
        self.assertTrue({"/api/audit/text", "/api/audit/file", "/api/versions/compare"}.issubset(paths))


if __name__ == "__main__":
    unittest.main()
