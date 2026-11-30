"""Regression tests for the deterministic policy and the fail-closed path."""

import json
import unittest
from unittest import mock
from urllib.error import URLError

from agent import Description, Ticket, decide, handle, ollama_describer


class PolicyTests(unittest.TestCase):
    def test_human_review_wins_over_urgency(self):
        d = Description(topic="billing", urgency=5, needs_human=True)
        self.assertEqual(decide(d).action, "escalate")

    def test_high_urgency_escalates(self):
        d = Description(topic="bug", urgency=4, needs_human=False)
        self.assertEqual(decide(d).action, "escalate")

    def test_low_risk_answers(self):
        d = Description(topic="general", urgency=2, needs_human=False)
        self.assertEqual(decide(d).action, "answer")

    def test_out_of_range_urgency_rejected(self):
        with self.assertRaises(ValueError):
            Description(topic="general", urgency=9, needs_human=False)


class FailClosedTests(unittest.TestCase):
    def test_describer_error_escalates(self):
        def broken(_ticket):
            raise RuntimeError("model timeout")

        decision = handle(Ticket(id="X", text="anything"), describer=broken)
        self.assertEqual(decision.action, "escalate")
        self.assertIn("RuntimeError", decision.reason)


def _fake_ollama_response(content: str):
    response = mock.MagicMock()
    response.__enter__.return_value.read.return_value = json.dumps(
        {"message": {"role": "assistant", "content": content}}
    ).encode("utf-8")
    return response


class OllamaDescriberTests(unittest.TestCase):
    def test_valid_json_becomes_description(self):
        content = json.dumps({"topic": "billing", "urgency": 3, "needs_human": False})
        with mock.patch("agent.urllib.request.urlopen", return_value=_fake_ollama_response(content)):
            d = ollama_describer(Ticket(id="O1", text="my invoice is wrong"))
        self.assertEqual(d, Description(topic="billing", urgency=3, needs_human=False))

    def test_non_integer_urgency_escalates(self):
        content = json.dumps({"topic": "bug", "urgency": "high", "needs_human": False})
        with mock.patch("agent.urllib.request.urlopen", return_value=_fake_ollama_response(content)):
            decision = handle(Ticket(id="O2", text="crash"), describer=ollama_describer)
        self.assertEqual(decision.action, "escalate")
        self.assertIn("ValueError", decision.reason)

    def test_unreachable_ollama_escalates(self):
        with mock.patch("agent.urllib.request.urlopen", side_effect=URLError("connection refused")):
            decision = handle(Ticket(id="O3", text="hello"), describer=ollama_describer)
        self.assertEqual(decision.action, "escalate")
        self.assertIn("URLError", decision.reason)


if __name__ == "__main__":
    unittest.main()
