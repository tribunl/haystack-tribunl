# haystack-tribunl

**Your agent said it's done. Is it?**

Haystack component for Tribunl, the verification layer for AI. Delivered
work is judged against a checklist locked before judging, inside a TEE,
and returns a signed complete or reject verdict with Merkle evidence.
Tribunl has no stake in complete versus reject, and never holds job
funds. Your rail holds funds, complete releases, reject holds. That
pattern is Pay on Complete: https://thetribunl.com/pay-on-complete/

## Install

```bash
pip install haystack-tribunl
```

Get an API key at https://thetribunl.com/account/ and set it:

```bash
export TRIBUNL_API_KEY=your-key-here
```

Trials: 5 free verdicts per account after a card is saved, core and
retail house checklists only. After trials, core and retail verdicts
are $2, B2B is $25, same fee complete or reject. Core and retail job
value floor is $25.

Haystack integrations listing pending maintainer review:
deepset-ai/haystack-integrations issue 937. Not listed yet, no
endorsement claimed.

Keyless verdicts with no account, email, card, or API key are live at
POST https://a2a.thetribunl.com/verdicts/keyless, exact-price x402
challenge plus task token. This component uses the API key path.

## Usage

```python
from haystack import Pipeline
from haystack_tribunl import TribunlEvaluator

pipe = Pipeline()
pipe.add_component("evaluator", TribunlEvaluator(checklist="core"))

result = pipe.run({"evaluator": {
    "brief": "Summarize the filing in five bullets, every claim cited.",
    "deliverable": agent_output,
    "job_value_usd": 50.0,
}})

out = result["evaluator"]
out["verdict"]    # "complete" or "reject"
out["decision"]   # "release" only on complete, otherwise "hold"
out["evidence"]   # failed checks and reasoning
out["receipt"]    # leaf, receipt URL, job id, signature
```

Fail closed by design: reject, payment required, and errors all read
decision "hold". Only a signed complete verdict reads "release".

Checklists: house core, retail, b2b, or a pinned author checklist id
such as tribunl/mcp-tool-safety@0.2. Named and author checklists are
never covered by trials.

## Links

- Site: https://thetribunl.com
- Verdicts: https://thetribunl.com/verdicts/
- Concierge, does the legwork for humans: https://thetribunl.com/concierge/
- Docs: https://thetribunl.com/docs/

If Tribunl is useful to your agents, a [star](https://github.com/tribunl/haystack-tribunl) helps other developers find it.

## License

MIT
