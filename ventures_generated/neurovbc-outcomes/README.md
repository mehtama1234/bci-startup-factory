# NeuroVBC Outcomes (`neurovbc-outcomes`) - prototype

Checks whether a batch of neurorehab milestone records meets an 85% pass rate, as used in an outcomes-based (value-based) payer contract.
This is an untested studio prototype. It only counts rows in a CSV file. It does not judge clinical outcomes or settle payments. Do not upload real patient data.

Generated with **SignalForge App Studio** (`finance` template).

## Run Locally
```bash
python app.py            # set PORT to change the port (default 8400)
# Open http://127.0.0.1:8400/ (App), /portal (Dev Console), /docs (API list), POST /mcp (MCP JSON-RPC)
```

## CSV format
First line is the column names and must include `status`. Rows with status fail, error, rejected or denied count as failed; anything else, including blank, counts as passed. The app warns you about blank statuses before you check.
Pricing in the app is an example price, not live. Checkout is not built yet.
