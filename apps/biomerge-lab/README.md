# BioMerge Lab

BioMerge Lab runs a fail-closed batch-release and biosecurity check for sonogenetic and biohybrid neural constructs. Every request verifies DNA nucleotide purity, guanine-cytosine synthesis stability, protein folding free-energy change, and gas-vesicle ultrasound collapse margin before sealing the result in a SHA-256 audit ledger.

## Exact pass and hold limits enforced by the biohybrid construct gate

| Parameter or Metric | Pass Window | Hold or Abort Condition |
| --- | --- | --- |
| `dna_sequence` alphabet | Canonical `A`, `C`, `G`, `T` only | Any IUPAC degeneracy code (`R, Y, S, W, K, M, B, D, H, V, N`) or non-base fails closed |
| GC content | `30.0%` to `75.0%` | Sequences outside this range are blocked for synthesis instability |
| `mutation_ddg_kcal_mol` | `<= 2.0 kcal/mol` (domain `-100.0` to `100.0`) | `> 2.0 kcal/mol` flags a destabilizing protein-folding mutation |
| `target_ultrasound_pressure_kpa` | `0.0` to `< gv_collapse_threshold_kpa` | Driving at or above `gv_collapse_threshold_kpa` (`> 0.0` to `100,000.0 kPa`) fails closed |
| Input type hygiene | Finite numbers and non-empty string | Booleans, `NaN`, `Infinity`, or empty strings return HTTP `400` |

Any blocked construct trips the `bci-physics-fail-closed` policy gate and enqueues a high-severity item in `HitlQueue`. All calculations are computer-model drafts and not FDA-cleared clinical claims.

## Run the studio locally, inside Docker, and against the 6-dimension QA suite

```bash
# Run locally on default port 8203
python apps/biomerge-lab/server.py

# Build and run in Docker from the repository root
docker build -f apps/biomerge-lab/Dockerfile -t biomerge-lab .
docker run --rm -p 8203:8203 -e PORT=8203 biomerge-lab

# Run the 6-dimension QA test suite
python tests/startups/test_biomerge-lab_full_suite.py
```

## Call the primary biohybrid construct endpoint with curl and Python

```bash
curl -s -X POST http://127.0.0.1:8203/api/physics/evaluate \
  -H "Content-Type: application/json" \
  -d '{"dna_sequence":"ATGGCTAGCAAAGGTGAAGAACTGTTCACC","mutation_ddg_kcal_mol":-0.6,"target_ultrasound_pressure_kpa":320.0,"gv_collapse_threshold_kpa":550.0}'
```

```python
import urllib.request, json

payload = json.dumps({
    "dna_sequence": "ATGGCTAGCAAAGGTGAAGAACTGTTCACC",
    "mutation_ddg_kcal_mol": -0.6,
    "target_ultrasound_pressure_kpa": 320.0,
    "gv_collapse_threshold_kpa": 550.0,
}).encode("utf-8")
req = urllib.request.Request(
    "http://127.0.0.1:8203/api/physics/evaluate",
    data=payload,
    headers={"Content-Type": "application/json"},
)
with urllib.request.urlopen(req) as resp:
    print(json.loads(resp.read().decode("utf-8"))["result"]["safe"])
```

## Machine-readable discovery routes and studio documentation links

- **Discovery & operational routes:** `GET /health`, `GET /metrics`, `GET /openapi.json`, `GET /llms.txt`, `GET /.well-known/agent.json`, `POST /api/leads`
- **Canonical writeup:** [`content/startups/biomerge-lab.md`](../../content/startups/biomerge-lab.md)
- **Generated HTML artifacts:** [Deck](../../docs/decks/biomerge-lab.html) · [Paper](../../docs/papers/biomerge-lab.html) · [Lean Canvas](../../docs/lean/biomerge-lab.html) · [Research Brief](../../docs/research/biomerge-lab.html)
