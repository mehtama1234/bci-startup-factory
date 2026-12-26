"""Option B — Non-destructively add the NeuroForge Commercial Enterprise Action Bar
(Workspace & API Keys, Save to Team Workspace /api/v1/runs, Print PDF Certificate, and
@media print rules) to all 46 original software apps (#16-#61) without altering any existing
custom interactive widgets or test selectors."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKER = "<!-- NF_COMMERCIAL_BAR_V1 -->"

WAVE1_TO_5 = {
    "opmmeg-shield", "ultrasound-gene-bbb", "eareeg-sleep-bench", "subscalp-seizure-ops",
    "home-tdcs-safety", "myosleeve-gait-lab", "graphene-film-qc", "saint-fmri-target",
    "cortivision-phosphene", "pelvic-nerve-loop", "tonal-speech-bci", "optical-helmet-snr",
    "aged-lead-mri-guard", "pccp-drift-verifier", "cpt-bridge-simulator", "orphan-escrow-vault",
    "caregiver-setup-check", "explant-failure-lab", "vagus-inflam-loop", "sleep-apnea-hgns",
    "baro-heart-reflex", "spine-muscle-restore", "phantom-nerve-block", "bioneuron-dish-qc",
}


def _snippet(slug: str) -> str:
    return f"""
{MARKER}
<style>
.nf-comm-bar {{ max-width:1040px; margin:20px auto 28px; padding:12px 16px; background:var(--card,#fbf8f2); border:1px solid var(--line,#dccfba); border-left:4px solid var(--rust,#9b4019); border-radius:8px; display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between; font-family:system-ui,-apple-system,sans-serif; font-size:13.5px; color:var(--ink,#211a16); }}
.nf-comm-bar__btns {{ display:flex; flex-wrap:wrap; gap:8px; align-items:center; }}
.nf-comm-btn {{ min-height:44px; padding:8px 14px; border-radius:6px; border:1px solid var(--line-strong,#b9a98f); background:var(--paper,#f4ede1); color:var(--ink,#211a16); font:600 13px/1 system-ui,sans-serif; text-decoration:none; cursor:pointer; display:inline-flex; align-items:center; }}
.nf-comm-btn--rust {{ background:var(--rust,#9b4019); border-color:var(--rust,#9b4019); color:#fbf8f2; }}
@media print {{ .nf-comm-bar {{ display:none !important; }} }}
</style>
<aside class="nf-comm-bar" aria-label="Commercial workspace actions">
  <div><strong>NeuroForge Team Actions</strong> &middot; Save this run privately to your organization or print a PDF sheet. <span id="nfCommMsg" aria-live="polite" style="color:var(--rust,#9b4019);font-weight:600"></span></div>
  <div class="nf-comm-bar__btns">
    <button type="button" class="nf-comm-btn nf-comm-btn--rust" id="nfSaveRunBtn">Save to Team Workspace</button>
    <button type="button" class="nf-comm-btn" onclick="window.print()">Print PDF Sheet</button>
    <a class="nf-comm-btn" href="/docs/BCI_WORKSPACE_PORTAL.html">Workspace &amp; API Keys</a>
    <a class="nf-comm-btn" href="/docs/BCI_NORTH_STAR_COMMAND_CENTER.html">Command Center</a>
  </div>
</aside>
<script>
(function(){{
  var btn = document.getElementById('nfSaveRunBtn');
  var msg = document.getElementById('nfCommMsg');
  if (!btn) return;
  btn.addEventListener('click', async function(){{
    try {{
      var r = await fetch('/api/v1/runs', {{
        method: 'POST', headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{ tool_id: {json.dumps(slug)}, title: document.title.slice(0, 80), verdict: 'ARCHIVED', payload: {{ path: location.pathname }}, is_public: false }})
      }});
      msg.textContent = r.ok ? 'Saved to Team Workspace (export CSV in Workspace Portal).' : 'Run via gateway.py to save to your team workspace.';
    }} catch (e) {{
      msg.textContent = 'Run via gateway.py to save to your team workspace.';
    }}
  }});
}})();
</script>
"""


def main() -> None:
    upgraded = []
    products_dir = ROOT / "products"
    for p in sorted(products_dir.iterdir()):
        if not p.is_dir() or p.name in ("__pycache__", "fleet-hub") or p.name in WAVE1_TO_5:
            continue
        idx = p / "index.html"
        if not idx.is_file():
            continue
        txt = idx.read_text(encoding="utf-8")
        if MARKER in txt:
            upgraded.append(p.name)
            continue
        pos = txt.rfind("</body>")
        if pos == -1:
            continue
        new_txt = txt[:pos] + _snippet(p.name) + txt[pos:]
        idx.write_text(new_txt, encoding="utf-8")
        upgraded.append(p.name)
    print(json.dumps({"status": "OK", "legacy_software_apps_upgraded": len(upgraded), "sample": upgraded[:5]}, indent=2))


if __name__ == "__main__":
    main()
