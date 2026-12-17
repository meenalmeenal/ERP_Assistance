# AI Support Ticket Assistant
Python 3.10+, no packages to install. Assignment brief: `docs/ASSIGNMENT.md`.

```bash
cp .env.example .env    # add LLM_API_KEY (free key: console.groq.com)
python -m solution index --tickets data/tickets/past_tickets.json
python -m solution predict --input my_tickets.jsonl --output predictions.jsonl
python -m solution evaluate --gold data/tickets/practice_tickets.json --out submission/metrics.json
python -m solution view --predictions predictions.jsonl --ticket-id T-90001 --role client
```
