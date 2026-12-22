# NeuroCaregiver Ops (`neurocaregiver-ops`)

Prototype, untested studio idea. Not a medical device.

It checks how a family carer's week of home BCI (brain-computer interface) device tasks went. It is for study coordinators. You paste a task list with a `status` column. Tasks marked `fail`, `failed`, `missed`, `skipped`, `no`, `not done`, `error`, `rejected`, `denied`, or left blank count as not done. If 85% or more went fine, the week is "on track". 85% is a starting guess, not a clinical standard. It does not measure burnout yet.

Generated with SignalForge App Studio (`telemetry` template).

## Run locally
```bash
python app.py            # or PORT=9041 python app.py
# App: http://127.0.0.1:8400/   Overview: /landing   Deck: /deck   Technical notes: /whitepaper
```

Developer only: `/portal`, `/docs` and `POST /mcp` are served by the shared runtime. Do not give these to pilot users. Put the app behind a proxy that only passes `/`, `/landing`, `/deck`, `/whitepaper`, `/ui/*` and `/api/*`.

Each browser tab gets its own test workspace (random tenant ID, `viewer` role).

Pricing is not built. Example prices, not live: Pro $599/month, Enterprise $2,299/month.
