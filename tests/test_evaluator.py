"""Mocked tests. No network, no spend, no live verdict."""

from haystack import Pipeline

from haystack_tribunl import TribunlEvaluator
from haystack_tribunl.evaluator import normalize_result


class FakeClient:
    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.calls = []

    def evaluate(self, brief, deliverable, **kwargs):
        self.calls.append((brief, deliverable, kwargs))
        if self.error:
            raise self.error
        return self.result


COMPLETE = {
    "verdict": "complete",
    "checks": [{"id": "citations", "result": "pass"}],
    "reasoning": "All claims cited.",
    "rubric": "tribunl/core@0.2",
    "leaf": "abc123",
    "receipt_url": "https://a2a.thetribunl.com/receipt/abc123",
    "job_id": 1,
    "signature": "sig",
}

REJECT = {
    "verdict": "reject",
    "checks": [{"id": "citations", "result": "fail"}],
    "reasoning": "One uncited claim.",
    "leaf": "def456",
}


def run_component(client, **overrides):
    pipe = Pipeline()
    pipe.add_component("evaluator", TribunlEvaluator(client=client))
    inputs = {"brief": "Summarize with citations.",
              "deliverable": "Summary text.",
              "job_value_usd": 50.0}
    inputs.update(overrides)
    return pipe.run({"evaluator": inputs})["evaluator"]


def test_complete_releases():
    out = run_component(FakeClient(COMPLETE))
    assert out["verdict"] == "complete"
    assert out["decision"] == "release"
    assert out["receipt"]["leaf"] == "abc123"
    assert out["evidence"]["failed_checks"] == []


def test_reject_holds_with_failed_checks():
    out = run_component(FakeClient(REJECT))
    assert out["verdict"] == "reject"
    assert out["decision"] == "hold"
    assert out["evidence"]["failed_checks"][0]["id"] == "citations"


def test_error_fails_closed():
    out = run_component(FakeClient(error=RuntimeError("payment required")))
    assert out["verdict"] == "reject"
    assert out["decision"] == "hold"
    assert "payment required" in out["evidence"]["detail"]


def test_unknown_verdict_fails_closed():
    out = normalize_result({"verdict": "maybe"})
    assert out["verdict"] == "reject"
    assert out["decision"] == "hold"


def test_checklist_derives_job_type():
    client = FakeClient(COMPLETE)
    run_component(client, checklist="retail")
    assert client.calls[0][2]["job_type"] == "retail"
    assert client.calls[0][2]["rubric"] == "retail"


def test_pipeline_serialization_roundtrip():
    pipe = Pipeline()
    pipe.add_component("evaluator", TribunlEvaluator(checklist="core"))
    data = pipe.to_dict()
    params = data["components"]["evaluator"]["init_parameters"]
    assert params["checklist"] == "core"
