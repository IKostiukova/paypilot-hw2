"""Input/output tokens and price of one run, from the stand's traces.

The report keeps only a total per case (and only the last turn of a dialogue),
so the split needed for pricing is read from the traces of the run's time window.
Run it from this directory, pointing at the stand's compose file:

    docker compose -f <stand>/docker-compose.yml exec -T stand cat traces/traces.jsonl \
      | python3 cost_from_traces.py reports/<report>.json
"""
import json
import sys
from datetime import datetime

PRICE_IN, PRICE_OUT = 1.00, 5.00  # claude-haiku-4-5, USD per 1M tokens

report = json.load(open(sys.argv[1], encoding="utf-8"))
end = datetime.fromisoformat(report["ran_at"]).timestamp()
start = end - report["elapsed"] - 1


def walk(span):
    yield span
    for child in span.get("children", []):
        yield from walk(child)


turns = calls = tokens_in = tokens_out = 0
for line in sys.stdin:
    root = json.loads(line)
    if root.get("name") != "agent.request" or not start <= root["started_at"] <= end:
        continue
    turns += 1
    calls += sum(s.get("name") == "llm.call" for s in walk(root))
    tokens_in += root["attributes"].get("gen_ai.usage.total_input_tokens", 0)
    tokens_out += root["attributes"].get("gen_ai.usage.total_output_tokens", 0)

cost = (tokens_in * PRICE_IN + tokens_out * PRICE_OUT) / 1_000_000
print(f"chat requests {turns}, model calls {calls}, input {tokens_in}, "
      f"output {tokens_out}, report 'tokens' column "
      f"{sum(c['tokens'] for c in report['cases'])}, cost ${cost:.4f}")
