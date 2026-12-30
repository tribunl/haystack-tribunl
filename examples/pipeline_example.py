"""Real Haystack pipeline example.

Set TRIBUNL_API_KEY first. 5 free trial verdicts per account after a card
is saved, core and retail house checklists only. After trials, core and
retail verdicts are $2, B2B is $25, same fee complete or reject.
"""

import os

from haystack import Pipeline

from haystack_tribunl import TribunlEvaluator


def main() -> None:
    if not os.environ.get("TRIBUNL_API_KEY"):
        raise SystemExit("Set TRIBUNL_API_KEY, get a key at "
                         "https://thetribunl.com/account/")
    pipe = Pipeline()
    pipe.add_component("evaluator", TribunlEvaluator(checklist="core"))
    result = pipe.run({"evaluator": {
        "brief": "Summarize the filing in five bullets, every claim cited.",
        "deliverable": "Replace with your agent output.",
        "job_value_usd": 50.0,
    }})
    out = result["evaluator"]
    print(out["verdict"], out["decision"])
    print(out["evidence"])
    print(out["receipt"])


if __name__ == "__main__":
    main()
