"""TribunlEvaluator: independent complete or reject verdicts in Haystack.

Wraps the tribunl SDK. Judging happens server side inside a TEE against a
checklist locked before judging. This component holds no judge logic and
never holds job funds. Complete releases on your rail, reject holds.
"""

from __future__ import annotations

import os
from typing import Any, Optional

from haystack import component
from haystack.utils import Secret

CHECKLIST_JOB_TYPE = {"core": "research", "retail": "retail", "b2b": "b2b"}


@component
class TribunlEvaluator:
    """Judge a deliverable against a brief, return a signed verdict.

    Usage in a pipeline:

    ```python
    from haystack import Pipeline
    from haystack_tribunl import TribunlEvaluator

    pipe = Pipeline()
    pipe.add_component("evaluator", TribunlEvaluator())
    result = pipe.run({"evaluator": {
        "brief": "Summarize the filing in five bullets with citations.",
        "deliverable": agent_output,
        "job_value_usd": 50.0,
    }})
    verdict = result["evaluator"]["verdict"]      # "complete" or "reject"
    decision = result["evaluator"]["decision"]    # "release" or "hold"
    ```

    Authentication: set TRIBUNL_API_KEY (5 free trial verdicts per account
    after a card is saved, core and retail house checklists only), or pass
    api_key as a Haystack Secret. Keyless x402 verdicts with no account are
    also live at POST https://a2a.thetribunl.com/verdicts/keyless, core and
    retail $2, B2B $25, exact-price challenge plus task token. This
    component uses the API key path; keyless payment stays on REST.

    Fail closed: decision is "release" only on a signed complete verdict.
    Reject, payment required, and errors all read "hold".
    """

    def __init__(
        self,
        api_key: Optional[Secret] = None,
        checklist: Optional[str] = None,
        job_type: Optional[str] = None,
        base_url: Optional[str] = None,
        client: Optional[Any] = None,
    ) -> None:
        """
        :param api_key: Tribunl API key as a Haystack Secret. Defaults to
            the TRIBUNL_API_KEY environment variable.
        :param checklist: House checklist name (core, retail, b2b) or a
            pinned author checklist id, author/slug@version.
        :param job_type: Job type override, research, code, data, retail,
            or b2b. Derived from checklist when omitted.
        :param base_url: Tribunl bridge base URL override.
        :param client: Prebuilt tribunl client, for tests. Not serialized.
        """
        self.api_key = api_key or Secret.from_env_var(
            "TRIBUNL_API_KEY", strict=False)
        self.checklist = checklist
        self.job_type = job_type
        self.base_url = base_url
        self._client = client

    def _get_client(self) -> Any:
        if self._client is None:
            from tribunl import TribunlClient

            key = None
            if self.api_key is not None:
                try:
                    key = self.api_key.resolve_value()
                except Exception:
                    key = os.environ.get("TRIBUNL_API_KEY")
            self._client = TribunlClient(api_key=key, base_url=self.base_url)
        return self._client

    def warm_up(self) -> None:
        self._get_client()

    @component.output_types(
        verdict=str, decision=str, evidence=dict, receipt=dict)
    def run(
        self,
        brief: str,
        deliverable: str,
        job_value_usd: float,
        sources: Optional[list] = None,
        checklist: Optional[str] = None,
    ) -> dict:
        """
        Judge one deliverable.

        :param brief: What was asked for, the job brief or rubric text.
        :param deliverable: The delivered work to judge.
        :param job_value_usd: Value of the job in USD. Core and retail
            jobs have a $25 floor.
        :param sources: Optional source list, dicts with id, url, text.
        :param checklist: Per-run checklist override.
        :returns: verdict (complete or reject), decision (release only on
            complete, otherwise hold), evidence (failed checks and
            reasoning), receipt (leaf, receipt URL, raw verdict fields).
        """
        resolved_checklist = checklist or self.checklist
        resolved_type = self.job_type or CHECKLIST_JOB_TYPE.get(
            (resolved_checklist or "").strip().lower(), "research")
        client = self._get_client()
        try:
            result = client.evaluate(
                brief, deliverable, job_type=resolved_type,
                sources=sources, job_value_usd=job_value_usd,
                rubric=resolved_checklist)
        except Exception as exc:
            # Fail closed. Payment required and every other error hold.
            return {
                "verdict": "reject",
                "decision": "hold",
                "evidence": {"error": type(exc).__name__,
                             "detail": str(exc)[:500]},
                "receipt": {},
            }
        return normalize_result(result)


def normalize_result(result: Any) -> dict:
    """Normalize an SDK verdict into component outputs. Fail closed."""
    raw = result if isinstance(result, dict) else getattr(
        result, "__dict__", {}) or {}
    verdict = str(raw.get("verdict") or raw.get("outcome") or "").lower()
    if verdict not in ("complete", "reject"):
        verdict = "reject"
    checks = raw.get("checks") or []
    failed = [c for c in checks if isinstance(c, dict) and str(
        c.get("result", "")).lower() in ("fail", "failed", "reject")]
    evidence = {
        "failed_checks": failed,
        "reasoning": raw.get("reasoning") or raw.get("reason"),
        "checklist": raw.get("rubric") or raw.get("checklist"),
    }
    receipt = {
        "leaf": raw.get("leaf"),
        "receipt_url": raw.get("receipt_url") or raw.get("receiptUrl"),
        "job_id": raw.get("job_id") or raw.get("jobId") or raw.get("id"),
        "signature": raw.get("signature"),
    }
    return {
        "verdict": verdict,
        "decision": "release" if verdict == "complete" else "hold",
        "evidence": evidence,
        "receipt": receipt,
    }
