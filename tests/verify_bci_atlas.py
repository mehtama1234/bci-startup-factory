"""Verification suite for the BCI Industry, Patent & Science Intelligence Atlas.

Validates:
1. Data, schema, referential integrity, strict provenance, placeholder rejection,
   and plain-English cliché/buzzword lint across:
   - atlas_data/startups.json
   - atlas_data/patents.json
   - atlas_data/literature.json
2. Live gateway.py routes, allowlist path-traversal hardening, and cross-links
   using a single shared build_gateway_server("127.0.0.1", 0) instance.
3. Playwright DPR-2 audit on /atlas across 1440x900 Light, 1440x900 Warm Dark
   (research-dark), 390x844 Mobile, and 1440x900 @media print, plus search,
   modality filter, and interactive SVG chart clicks.
"""
from __future__ import annotations

import http.client
import json
import os
import re
import sys
import tempfile
import threading
from pathlib import Path
from typing import Any, Dict, Iterable, List, Set, Tuple

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

MODALITY_ENUM: Set[str] = {
    "intracortical",
    "ecog",
    "endovascular",
    "tfus",
    "bbb_fus",
    "td-fnirs",
    "noninvasive_eeg",
    "rapid_icu_eeg",
    "biohybrid",
    "retinal",
    "wireless_me",
    "closed_loop_rns",
    "bioelectronic_vns",
    "directional_dbs",
    "spinal_bci",
    "cmos_afe",
}

ALLOWED_EVIDENCE_TIERS: Set[str] = {
    "verified_primary_public",
    "verified_local_repo",
    "in_silico_engineering_model",
    "illustrative_commercial_model",
}

ALLOWED_SOURCE_TYPES: Set[str] = {
    "fda_database",
    "uspto_google_patents",
    "crossref_pubmed_openalex",
    "official_company_site",
    "local_repo_artifact",
    "engineering_simulation",
    "market_model_estimate",
}

ALLOWED_CATEGORIES: Set[str] = {"implant", "noninvasive", "infra"}
ALLOWED_JURISDICTIONS: Set[str] = {"US", "WO", "EP", "CN", "JP", "GB", "DE"}
ALLOWED_PATENT_STATUSES: Set[str] = {"Application", "Granted", "Expired"}
ALLOWED_CROWDEDNESS: Set[str] = {"high", "moderate", "open"}
ALLOWED_READINESS: Set[str] = {"lab_only", "clinic_ready"}

EXPECTED_OUR_SLUGS: Set[str] = {
    "spikelink-os",
    "sonofocus-os",
    "biomerge-lab",
    "optineuro-icu",
    "cortexfilm-studio",
    "retinapulse-clinical",
    "neuroasic-forge",
    "ide-pilot-qms",
    "venolink-stent",
    "pulsedot-neuro",
    "neuroshield-rns",
    "vaguspulse-bio",
    "barriersonix-bbb",
    "steerdbs-neuro",
    "rapideeg-icu",
}

EXPECTED_PEER_IDS: Set[str] = {
    "neuralink",
    "synchron",
    "precision-neuroscience",
    "paradromics",
    "blackrock-neurotech",
    "science-corp",
    "forest-neurotech",
    "nudge",
    "kernel",
    "neurable",
    "openbci",
    "emotiv",
    "ceribell",
    "cortical-labs",
    "motif-neurotech",
    "mintneuro",
    "onward-medical",
    "neuropace",
    "setpoint-medical",
    "insightec",
    "carthera",
    "inbrain-neuroelectronics",
    "cortec",
}

REQUIRED_PATENT_LAYER_IDS: Set[str] = {
    "electrodes_biomaterials",
    "hermetic_packaging_feedthroughs",
    "wireless_power_sar",
    "cmos_afe_decoders",
    "closed_loop_stimulation",
    "focused_ultrasound_bbb",
}

REQUIRED_JOURNAL_IDS: Set[str] = {
    "nature",
    "nature-bme",
    "nature-neuroscience",
    "science",
    "science-translational-medicine",
    "nejm",
    "lancet-neurology",
    "journal-of-neural-engineering",
    "ieee-tbme-tnsre",
}

REQUIRED_CONFERENCE_IDS: Set[str] = {
    "sfn",
    "bci-society",
    "ieee-ner-embc",
    "nans",
    "cns",
}

ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

PLACEHOLDER_RE = re.compile(
    r"(?:\bTBD\b|\bTODO\b|\bN/A\b|US0000000|10\.0000/|example\.com|unverified_pending_lookup)",
    re.IGNORECASE,
)

CLICHE_RE = re.compile(
    r"\b(?:paradigm shift|game[- ]changer|disruptive|revolutionary|synergy|"
    r"cutting[- ]edge|next[- ]generation|world[- ]class|best[- ]in[- ]class|"
    r"holistic|leverage|unlock(?:ing)? value|democratize|10x better|"
    r"moonshot|turnkey|silver bullet|bleeding[- ]edge)\b",
    re.IGNORECASE,
)

FORBIDDEN_GREEN_HEX_RE = re.compile(
    r"#(?:00ff00|008000|16a34a|22c55e|10b981|15803d|4ade80|2e7d32|166534|34d399|064e3b|6ee7b7|a7f3d0|86efac)\b",
    re.IGNORECASE,
)

AUDIT_JS = """() => {
  const parseRgba = (s) => {
    if (!s) return null;
    const trimmed = String(s).trim();
    if (!trimmed || trimmed === 'none' || trimmed === 'transparent') return null;
    const hm = trimmed.match(/^#([0-9a-f]{3}|[0-9a-f]{4}|[0-9a-f]{6}|[0-9a-f]{8})$/i);
    if (hm) {
      let h = hm[1];
      if (h.length === 3 || h.length === 4) {
        h = h.split('').map((c) => c + c).join('');
      }
      const r = parseInt(h.slice(0, 2), 16);
      const g = parseInt(h.slice(2, 4), 16);
      const b = parseInt(h.slice(4, 6), 16);
      const a = h.length === 8 ? parseInt(h.slice(6, 8), 16) / 255 : 1;
      if (a === 0) return null;
      return [r, g, b, a];
    }
    const m = trimmed.match(/rgba?\\((\\d+(?:\\.\\d+)?),\\s*(\\d+(?:\\.\\d+)?),\\s*(\\d+(?:\\.\\d+)?)(?:,\\s*(\\d+(?:\\.\\d+)?))?\\)/i);
    if (!m) return null;
    const a = m[4] !== undefined ? parseFloat(m[4]) : 1;
    if (a === 0) return null;
    return [parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3]), a];
  };
  const isGreen = (c) => {
    if (!c) return false;
    const [r, g, b] = c;
    return g > r + 12 && g >= b && g > 60;
  };
  const relLum = ([r, g, b]) => {
    const ch = [r, g, b].map((v) => {
      const x = v / 255;
      return x <= 0.03928 ? x / 12.92 : Math.pow((x + 0.055) / 1.055, 2.4);
    });
    return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
  };
  const contrast = (c1, c2) => {
    if (!c1 || !c2) return 21;
    const l1 = relLum(c1), l2 = relLum(c2);
    return (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
  };

  const greenViolations = [];
  const lowContrastRustOrEspresso = [];
  const rootCs = getComputedStyle(document.documentElement);
  const rustColor = parseRgba(rootCs.getPropertyValue('--rust')) || parseRgba('rgb(154, 74, 34)');
  const espressoColor = parseRgba(rootCs.getPropertyValue('--espresso')) || parseRgba('rgb(58, 46, 38)');
  const eqColor = (a, b) => a && b && Math.abs(a[0] - b[0]) < 3 && Math.abs(a[1] - b[1]) < 3 && Math.abs(a[2] - b[2]) < 3;

  for (const el of document.querySelectorAll('*')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    for (const prop of ['backgroundColor', 'color', 'borderTopColor', 'borderRightColor', 'borderBottomColor', 'borderLeftColor', 'fill', 'stroke']) {
      const parsed = parseRgba(cs[prop]);
      if (isGreen(parsed)) {
        greenViolations.push({
          tag: el.tagName.toLowerCase(),
          cls: String(el.className || '').slice(0, 60),
          prop,
          val: cs[prop],
        });
        if (greenViolations.length >= 10) break;
      }
    }
    const bgParsed = parseRgba(cs.backgroundColor);
    const fgParsed = parseRgba(cs.color);
    const r = el.getBoundingClientRect();
    if (bgParsed && fgParsed && r.width > 12 && r.height > 12 && (el.innerText || '').trim().length > 0) {
      if (eqColor(bgParsed, rustColor) || eqColor(bgParsed, espressoColor)) {
        const cr = contrast(fgParsed, bgParsed);
        if (cr < 4.5) {
          lowContrastRustOrEspresso.push({
            tag: el.tagName.toLowerCase(),
            cls: String(el.className || '').slice(0, 60),
            bg: cs.backgroundColor,
            fg: cs.color,
            contrast: Number(cr.toFixed(2)),
          });
        }
      }
    }
    if (greenViolations.length >= 10) break;
  }

  const scrollWidth = document.documentElement.scrollWidth;
  const clientWidth = document.documentElement.clientWidth;
  const overflowX = scrollWidth > clientWidth + 2;

  const bodyCs = getComputedStyle(document.body);
  const rootBg = parseRgba(bodyCs.backgroundColor) || parseRgba(rootCs.backgroundColor);
  const rootFg = parseRgba(bodyCs.color);
  const chartIds = ['svg-modality-2x2', 'svg-patent-matrix', 'svg-literature-radar', 'svg-ours-vs-peers'];
  const charts = {};
  for (const cid of chartIds) {
    const host = document.getElementById(cid);
    if (!host) {
      charts[cid] = { present: false, width: 0, height: 0, primitives: 0 };
      continue;
    }
    const svg = host.tagName.toLowerCase() === 'svg' ? host : host.querySelector('svg');
    const target = svg || host;
    const rect = target.getBoundingClientRect();
    const prims = target.querySelectorAll('circle, rect, path, polygon, line, polyline').length;
    charts[cid] = {
      present: Boolean(svg),
      width: Math.round(rect.width),
      height: Math.round(rect.height),
      primitives: prims,
    };
  }

  return {
    theme: document.documentElement.getAttribute('data-theme') || '',
    sdThemeStorage: window.localStorage ? window.localStorage.getItem('sd_theme') : null,
    bg: bodyCs.backgroundColor,
    fg: bodyCs.color,
    bgLum: rootBg ? Number(relLum(rootBg).toFixed(4)) : 1,
    contrastRatio: Number(contrast(rootFg, rootBg).toFixed(2)),
    greenViolations,
    lowContrastRustOrEspresso,
    overflowX,
    scrollWidth,
    clientWidth,
    charts,
  };
}"""


def _load_json(path: Path) -> Dict[str, Any]:
    assert path.is_file(), f"Missing required atlas data file: {path}"
    raw = path.read_text(encoding="utf-8")
    assert not PLACEHOLDER_RE.search(raw), f"Forbidden placeholder or unverified token found in {path.name}: {PLACEHOLDER_RE.search(raw).group(0)}"  # type: ignore[union-attr]
    data = json.loads(raw)
    assert isinstance(data, dict), f"{path.name} root must be a JSON object"
    return data


def _require_nonempty_str(val: Any, ctx: str) -> str:
    assert isinstance(val, str) and val.strip(), f"Expected non-empty string for {ctx}, got {val!r}"
    return val.strip()


def _lint_narrative(text: Any, ctx: str) -> str:
    s = _require_nonempty_str(text, ctx)
    m = CLICHE_RE.search(s)
    assert not m, f"Cliché/buzzword '{m.group(0)}' detected in {ctx}: {s!r}"  # type: ignore[union-attr]
    pm = PLACEHOLDER_RE.search(s)
    assert not pm, f"Placeholder '{pm.group(0)}' detected in {ctx}: {s!r}"  # type: ignore[union-attr]
    return s


def _validate_provenance_list(prov: Any, ctx: str) -> None:
    assert isinstance(prov, list) and len(prov) >= 1, f"{ctx}.provenance must be a non-empty list"
    for idx, item in enumerate(prov):
        ictx = f"{ctx}.provenance[{idx}]"
        assert isinstance(item, dict), f"{ictx} must be an object"
        tier = item.get("evidence_tier")
        assert tier in ALLOWED_EVIDENCE_TIERS, f"{ictx}.evidence_tier invalid: {tier!r}"
        stype = item.get("source_type")
        assert stype in ALLOWED_SOURCE_TYPES, f"{ictx}.source_type invalid: {stype!r}"
        _require_nonempty_str(item.get("source_ref"), f"{ictx}.source_ref")
        vdate = item.get("verified_at")
        assert isinstance(vdate, str) and ISO_DATE_RE.match(vdate), f"{ictx}.verified_at must be YYYY-MM-DD, got {vdate!r}"
        _lint_narrative(item.get("boundary_note"), f"{ictx}.boundary_note")


def _check_score(val: Any, ctx: str) -> float:
    assert isinstance(val, (int, float)) and not isinstance(val, bool), f"{ctx} must be numeric, got {val!r}"
    assert 0 <= float(val) <= 100, f"{ctx} out of [0, 100] range: {val}"
    return float(val)


def validate_startups_data() -> Tuple[Dict[str, Any], Set[str], Set[str]]:
    data = _load_json(FACTORY_ROOT / "atlas_data" / "startups.json")
    _require_nonempty_str(data.get("schema_version"), "startups.schema_version")
    vdate = data.get("generated_at")
    assert isinstance(vdate, str) and ISO_DATE_RE.match(vdate), f"startups.generated_at invalid: {vdate!r}"
    _lint_narrative(data.get("truth_in_evidence_notice"), "startups.truth_in_evidence_notice")

    counts = data.get("counts")
    assert isinstance(counts, dict), "startups.counts must be an object"
    assert counts.get("ours") == 15 and counts.get("peers") == 23 and counts.get("total") == 38, (
        f"startups.counts mismatch: {counts!r}"
    )

    startups = data.get("startups")
    assert isinstance(startups, list) and len(startups) == 38, (
        f"startups[] must have 38 entries, got {len(startups) if isinstance(startups, list) else type(startups)}"
    )

    vision_slugs = {p.stem for p in (FACTORY_ROOT / "visions").glob("*.json")}
    assert vision_slugs == EXPECTED_OUR_SLUGS, f"visions/*.json slugs drifted: {vision_slugs ^ EXPECTED_OUR_SLUGS}"

    by_id: Dict[str, Dict[str, Any]] = {}
    our_ids: Set[str] = set()
    peer_ids: Set[str] = set()

    for idx, entry in enumerate(startups):
        ectx = f"startups[{idx}]"
        assert isinstance(entry, dict), f"{ectx} must be an object"
        sid = _require_nonempty_str(entry.get("id"), f"{ectx}.id")
        assert sid not in by_id, f"Duplicate startup id: {sid}"
        by_id[sid] = entry
        _require_nonempty_str(entry.get("name"), f"{ectx}.name")
        cohort = entry.get("cohort")
        assert cohort in {"ours", "peer"}, f"{ectx}.cohort invalid: {cohort!r}"
        if cohort == "ours":
            our_ids.add(sid)
        else:
            peer_ids.add(sid)

        mod = entry.get("modality")
        assert mod in MODALITY_ENUM, f"{ectx} ({sid}).modality invalid: {mod!r}"
        _require_nonempty_str(entry.get("modality_label"), f"{ectx}.modality_label")
        cat = entry.get("category")
        assert cat in ALLOWED_CATEGORIES, f"{ectx} ({sid}).category invalid: {cat!r}"
        _require_nonempty_str(entry.get("regulatory_pathway"), f"{ectx}.regulatory_pathway")
        _lint_narrative(entry.get("stage_summary"), f"{ectx} ({sid}).stage_summary")

        coords = entry.get("coordinates_2x2")
        assert isinstance(coords, dict), f"{ectx}.coordinates_2x2 must be an object"
        _check_score(coords.get("invasiveness_0_to_100"), f"{ectx}.coordinates_2x2.invasiveness_0_to_100")
        _check_score(coords.get("signal_bandwidth_0_to_100"), f"{ectx}.coordinates_2x2.signal_bandwidth_0_to_100")
        _lint_narrative(coords.get("rationale"), f"{ectx} ({sid}).coordinates_2x2.rationale")

        pb = entry.get("playbook")
        assert isinstance(pb, dict), f"{ectx}.playbook must be an object"
        for field in ("problem_solved", "why_hard", "unique_value", "why_care_and_buyer", "target_buyer", "monetization"):
            _lint_narrative(pb.get(field), f"{ectx} ({sid}).playbook.{field}")
        channels = pb.get("distribution_channels")
        assert isinstance(channels, list) and len(channels) >= 1, f"{ectx} ({sid}).playbook.distribution_channels must be non-empty"
        for cidx, ch in enumerate(channels):
            _lint_narrative(ch, f"{ectx} ({sid}).playbook.distribution_channels[{cidx}]")

        plinks = entry.get("peer_links")
        assert isinstance(plinks, list), f"{ectx} ({sid}).peer_links must be a list"
        _validate_provenance_list(entry.get("provenance"), f"{ectx} ({sid})")

    assert our_ids == EXPECTED_OUR_SLUGS, f"our startup IDs mismatch: missing={EXPECTED_OUR_SLUGS - our_ids}, extra={our_ids - EXPECTED_OUR_SLUGS}"
    assert peer_ids == EXPECTED_PEER_IDS, f"peer IDs mismatch: missing={EXPECTED_PEER_IDS - peer_ids}, extra={peer_ids - EXPECTED_PEER_IDS}"

    all_ids = set(by_id.keys())
    for sid, entry in by_id.items():
        for link in entry["peer_links"]:
            assert link in all_ids, f"startups ({sid}).peer_links references unknown id: {link!r}"

    comp = data.get("our_15_vs_peers")
    assert isinstance(comp, dict), "startups.our_15_vs_peers must be an object"
    _lint_narrative(comp.get("summary"), "our_15_vs_peers.summary")

    czones = comp.get("crowded_zones")
    assert isinstance(czones, list) and len(czones) >= 1, "our_15_vs_peers.crowded_zones must be non-empty"
    for idx, z in enumerate(czones):
        zctx = f"our_15_vs_peers.crowded_zones[{idx}]"
        assert isinstance(z, dict), f"{zctx} must be an object"
        _lint_narrative(z.get("zone"), f"{zctx}.zone")
        _require_nonempty_str(z.get("modality"), f"{zctx}.modality")
        peers_p = z.get("peers_present")
        ours_p = z.get("our_startups_present")
        assert isinstance(peers_p, list) and len(peers_p) >= 1, f"{zctx}.peers_present must be non-empty"
        assert isinstance(ours_p, list), f"{zctx}.our_startups_present must be a list"
        for pid in peers_p:
            assert pid in peer_ids, f"{zctx}.peers_present unknown peer: {pid!r}"
        for oid in ours_p:
            assert oid in our_ids, f"{zctx}.our_startups_present unknown our slug: {oid!r}"
        _lint_narrative(z.get("why_crowded"), f"{zctx}.why_crowded")
        _validate_provenance_list(z.get("provenance"), zctx)

    owedges = comp.get("open_wedges")
    assert isinstance(owedges, list) and len(owedges) >= 1, "our_15_vs_peers.open_wedges must be non-empty"
    for idx, w in enumerate(owedges):
        wctx = f"our_15_vs_peers.open_wedges[{idx}]"
        assert isinstance(w, dict), f"{wctx} must be an object"
        _lint_narrative(w.get("wedge"), f"{wctx}.wedge")
        _require_nonempty_str(w.get("modality"), f"{wctx}.modality")
        ours_t = w.get("our_startups_targeting")
        assert isinstance(ours_t, list) and len(ours_t) >= 1, f"{wctx}.our_startups_targeting must be non-empty"
        for oid in ours_t:
            assert oid in our_ids, f"{wctx}.our_startups_targeting unknown our slug: {oid!r}"
        _lint_narrative(w.get("peer_gap"), f"{wctx}.peer_gap")
        _lint_narrative(w.get("defensibility_note"), f"{wctx}.defensibility_note")
        _validate_provenance_list(w.get("provenance"), wctx)

    mrows = comp.get("modality_comparison_rows")
    assert isinstance(mrows, list) and len(mrows) >= 1, "our_15_vs_peers.modality_comparison_rows must be non-empty"
    for idx, row in enumerate(mrows):
        rctx = f"our_15_vs_peers.modality_comparison_rows[{idx}]"
        assert isinstance(row, dict), f"{rctx} must be an object"
        mod = row.get("modality")
        assert mod in MODALITY_ENUM, f"{rctx}.modality invalid: {mod!r}"
        _require_nonempty_str(row.get("modality_label"), f"{rctx}.modality_label")
        assert row.get("crowdedness_level") in ALLOWED_CROWDEDNESS, f"{rctx}.crowdedness_level invalid: {row.get('crowdedness_level')!r}"
        ours_l = row.get("our_startups")
        peers_l = row.get("real_world_peers")
        assert isinstance(ours_l, list) and isinstance(peers_l, list), f"{rctx} startup lists must be arrays"
        for oid in ours_l:
            assert oid in our_ids, f"{rctx}.our_startups unknown slug: {oid!r}"
        for pid in peers_l:
            assert pid in peer_ids, f"{rctx}.real_world_peers unknown peer: {pid!r}"
        _lint_narrative(row.get("plain_english_takeaway"), f"{rctx}.plain_english_takeaway")
        _validate_provenance_list(row.get("provenance"), rctx)

    return data, our_ids, peer_ids


def validate_patents_data(our_ids: Set[str], peer_ids: Set[str]) -> Dict[str, Any]:
    data = _load_json(FACTORY_ROOT / "atlas_data" / "patents.json")
    _require_nonempty_str(data.get("schema_version"), "patents.schema_version")
    vdate = data.get("generated_at")
    assert isinstance(vdate, str) and ISO_DATE_RE.match(vdate), f"patents.generated_at invalid: {vdate!r}"
    notice = _lint_narrative(data.get("not_legal_advice_notice"), "patents.not_legal_advice_notice")
    assert "not" in notice.lower() or "never" in notice.lower(), "patents.not_legal_advice_notice must clearly state it is not legal advice"

    layers = data.get("layers")
    assert isinstance(layers, list) and len(layers) == 6, (
        f"patents.layers must have 6 entries, got {len(layers) if isinstance(layers, list) else type(layers)}"
    )

    seen_layers: Set[str] = set()
    for idx, layer in enumerate(layers):
        lctx = f"patents.layers[{idx}]"
        assert isinstance(layer, dict), f"{lctx} must be an object"
        lid = _require_nonempty_str(layer.get("id"), f"{lctx}.id")
        seen_layers.add(lid)
        _require_nonempty_str(layer.get("name"), f"{lctx}.name")
        _lint_narrative(layer.get("plain_summary"), f"{lctx} ({lid}).plain_summary")
        _check_score(layer.get("crowdedness_score_0_to_100"), f"{lctx}.crowdedness_score_0_to_100")
        _check_score(layer.get("white_space_score_0_to_100"), f"{lctx}.white_space_score_0_to_100")

        for list_field in ("crowded_zones", "white_space_opportunities", "design_around_notes"):
            items = layer.get(list_field)
            assert isinstance(items, list) and len(items) >= 1, f"{lctx} ({lid}).{list_field} must be non-empty"
            for i_idx, item in enumerate(items):
                _lint_narrative(item, f"{lctx} ({lid}).{list_field}[{i_idx}]")

        families = layer.get("verified_families")
        assert isinstance(families, list) and len(families) >= 1, f"{lctx} ({lid}).verified_families must have >= 1 entry"
        for fidx, fam in enumerate(families):
            fctx = f"{lctx} ({lid}).verified_families[{fidx}]"
            assert isinstance(fam, dict), f"{fctx} must be an object"
            _require_nonempty_str(fam.get("publication_number"), f"{fctx}.publication_number")
            _require_nonempty_str(fam.get("assignee"), f"{fctx}.assignee")
            _require_nonempty_str(fam.get("title"), f"{fctx}.title")
            jur = fam.get("jurisdiction")
            assert jur in ALLOWED_JURISDICTIONS, f"{fctx}.jurisdiction invalid: {jur!r}"
            yr = fam.get("year")
            assert isinstance(yr, int) and 1980 <= yr <= 2030, f"{fctx}.year invalid: {yr!r}"
            st = fam.get("status")
            assert st in ALLOWED_PATENT_STATUSES, f"{fctx}.status invalid: {st!r}"
            surl = _require_nonempty_str(fam.get("source_url"), f"{fctx}.source_url")
            assert surl.startswith("https://"), f"{fctx}.source_url must start with https://, got {surl!r}"
            _lint_narrative(fam.get("plain_claim_summary"), f"{fctx}.plain_claim_summary")
            _validate_provenance_list(fam.get("provenance"), fctx)

        mapped_ours = layer.get("mapped_our_startups")
        mapped_peers = layer.get("mapped_peers")
        assert isinstance(mapped_ours, list) and len(mapped_ours) >= 1, f"{lctx} ({lid}).mapped_our_startups must be non-empty"
        assert isinstance(mapped_peers, list) and len(mapped_peers) >= 1, f"{lctx} ({lid}).mapped_peers must be non-empty"
        for oid in mapped_ours:
            assert oid in our_ids, f"{lctx} ({lid}).mapped_our_startups unknown slug: {oid!r}"
        for pid in mapped_peers:
            assert pid in peer_ids, f"{lctx} ({lid}).mapped_peers unknown peer: {pid!r}"
        _validate_provenance_list(layer.get("provenance"), f"{lctx} ({lid})")

    assert seen_layers == REQUIRED_PATENT_LAYER_IDS, (
        f"patents.layers mismatch: missing={REQUIRED_PATENT_LAYER_IDS - seen_layers}, extra={seen_layers - REQUIRED_PATENT_LAYER_IDS}"
    )
    return data


def validate_literature_data(our_ids: Set[str]) -> Dict[str, Any]:
    data = _load_json(FACTORY_ROOT / "atlas_data" / "literature.json")
    _require_nonempty_str(data.get("schema_version"), "literature.schema_version")
    vdate = data.get("generated_at")
    assert isinstance(vdate, str) and ISO_DATE_RE.match(vdate), f"literature.generated_at invalid: {vdate!r}"
    _lint_narrative(data.get("truth_in_evidence_notice"), "literature.truth_in_evidence_notice")

    venues = data.get("venues")
    assert isinstance(venues, list) and len(venues) >= 14, (
        f"literature.venues must have >= 14 entries, got {len(venues) if isinstance(venues, list) else type(venues)}"
    )

    venue_by_id: Dict[str, Dict[str, Any]] = {}
    for idx, v in enumerate(venues):
        vctx = f"literature.venues[{idx}]"
        assert isinstance(v, dict), f"{vctx} must be an object"
        vid = _require_nonempty_str(v.get("id"), f"{vctx}.id")
        assert vid not in venue_by_id, f"Duplicate venue id: {vid}"
        venue_by_id[vid] = v
        _require_nonempty_str(v.get("name"), f"{vctx}.name")
        vtype = v.get("venue_type")
        assert vtype in {"journal", "conference"}, f"{vctx}.venue_type invalid: {vtype!r}"
        _check_score(v.get("signal_strength_0_to_100"), f"{vctx}.signal_strength_0_to_100")
        _check_score(v.get("clinical_readiness_0_to_100"), f"{vctx}.clinical_readiness_0_to_100")
        _lint_narrative(v.get("plain_focus"), f"{vctx} ({vid}).plain_focus")
        _validate_provenance_list(v.get("provenance"), f"{vctx} ({vid})")

    for jid in REQUIRED_JOURNAL_IDS:
        assert jid in venue_by_id and venue_by_id[jid]["venue_type"] == "journal", f"Missing/mis-typed required journal venue: {jid}"
    for cid in REQUIRED_CONFERENCE_IDS:
        assert cid in venue_by_id and venue_by_id[cid]["venue_type"] == "conference", f"Missing/mis-typed required conference venue: {cid}"

    entries = data.get("entries")
    assert isinstance(entries, list) and len(entries) >= 14, "literature.entries must have >= 14 entries"

    entries_by_venue: Dict[str, List[Dict[str, Any]]] = {}
    referenced_our_slugs: Set[str] = set()
    seen_entry_ids: Set[str] = set()

    for idx, e in enumerate(entries):
        ectx = f"literature.entries[{idx}]"
        assert isinstance(e, dict), f"{ectx} must be an object"
        eid = _require_nonempty_str(e.get("id"), f"{ectx}.id")
        assert eid not in seen_entry_ids, f"Duplicate literature entry id: {eid}"
        seen_entry_ids.add(eid)

        vid = _require_nonempty_str(e.get("venue_id"), f"{ectx}.venue_id")
        assert vid in venue_by_id, f"{ectx} ({eid}) unknown venue_id: {vid!r}"
        entries_by_venue.setdefault(vid, []).append(e)

        _require_nonempty_str(e.get("venue_name"), f"{ectx}.venue_name")
        vtype = e.get("venue_type")
        assert vtype == venue_by_id[vid]["venue_type"], f"{ectx} ({eid}).venue_type mismatches venue {vid}"

        _require_nonempty_str(e.get("title"), f"{ectx}.title")
        _require_nonempty_str(e.get("authors_or_group"), f"{ectx}.authors_or_group")
        yr = e.get("year")
        assert isinstance(yr, int) and 1990 <= yr <= 2030, f"{ectx}.year invalid: {yr!r}"
        _require_nonempty_str(e.get("citation_id"), f"{ectx}.citation_id")
        surl = _require_nonempty_str(e.get("source_url"), f"{ectx}.source_url")
        assert surl.startswith("https://"), f"{ectx} ({eid}).source_url must start with https://, got {surl!r}"

        mod = e.get("modality")
        assert mod in MODALITY_ENUM, f"{ectx} ({eid}).modality invalid: {mod!r}"
        _lint_narrative(e.get("problem_solved"), f"{ectx} ({eid}).problem_solved")
        _lint_narrative(e.get("why_hard"), f"{ectx} ({eid}).why_hard")

        readiness = e.get("translation_readiness")
        assert readiness in ALLOWED_READINESS, f"{ectx} ({eid}).translation_readiness invalid: {readiness!r}"
        _lint_narrative(e.get("readiness_reason"), f"{ectx} ({eid}).readiness_reason")

        acc = e.get("accelerates")
        thr = e.get("threatens")
        assert isinstance(acc, list) and isinstance(thr, list), f"{ectx} ({eid}) accelerates/threatens must be arrays"
        assert len(acc) + len(thr) >= 1, f"{ectx} ({eid}) must map to at least one startup in accelerates or threatens"

        for rel_name, rel_list in (("accelerates", acc), ("threatens", thr)):
            for ridx, item in enumerate(rel_list):
                rctx = f"{ectx} ({eid}).{rel_name}[{ridx}]"
                assert isinstance(item, dict), f"{rctx} must be an object"
                sid = _require_nonempty_str(item.get("startup_id"), f"{rctx}.startup_id")
                assert sid in our_ids, f"{rctx}.startup_id must be one of our 15 slugs, got {sid!r}"
                referenced_our_slugs.add(sid)
                _lint_narrative(item.get("reason"), f"{rctx}.reason")

        _validate_provenance_list(e.get("provenance"), f"{ectx} ({eid})")

    all_required_venues = REQUIRED_JOURNAL_IDS | REQUIRED_CONFERENCE_IDS
    for vid in all_required_venues:
        assert len(entries_by_venue.get(vid, [])) >= 1, f"Required venue '{vid}' has zero entries in literature.entries[]"

    # Paired venue sub-venue/track coverage
    def _venue_blob(vid: str) -> str:
        parts = []
        for item in entries_by_venue.get(vid, []):
            parts.append(str(item.get("sub_venue") or ""))
            parts.append(str(item.get("venue_name") or ""))
            parts.append(str(item.get("title") or ""))
            parts.append(str(item.get("citation_id") or ""))
        return " ".join(parts).lower()

    tbme_blob = _venue_blob("ieee-tbme-tnsre")
    assert "tbme" in tbme_blob and "tnsre" in tbme_blob, (
        "ieee-tbme-tnsre entries must explicitly cover both IEEE TBME and IEEE TNSRE"
    )
    ner_blob = _venue_blob("ieee-ner-embc")
    assert "ner" in ner_blob and "embc" in ner_blob, (
        "ieee-ner-embc entries must explicitly cover both IEEE NER and IEEE EMBC"
    )
    cns_blob = _venue_blob("cns")
    assert "congress of neurological surgeons" in cns_blob or "cognitive neuroscience society" in cns_blob, (
        "cns entries must explicitly document Congress of Neurological Surgeons and/or Cognitive Neuroscience Society"
    )

    missing_startup_refs = our_ids - referenced_our_slugs
    assert not missing_startup_refs, (
        f"literature.entries[] accelerates/threatens must cover all 15 of our startups; missing: {sorted(missing_startup_refs)}"
    )
    return data


def _http_get(port: int, path: str) -> Tuple[int, Dict[str, str], str]:
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    try:
        conn.request("GET", path)
        resp = conn.getresponse()
        headers = {k.lower(): v for k, v in resp.getheaders()}
        body = resp.read().decode("utf-8", errors="replace")
        return resp.status, headers, body
    finally:
        conn.close()


def verify_gateway_and_playwright() -> Dict[str, Any]:
    from playwright.sync_api import sync_playwright
    from gateway import build_gateway_server

    env_keys = ("SF_DATA_DIR", "SF_LAUNCH_APPS_DIR", "NEUROFORGE_RATE_LIMIT_RPM")
    saved_env = {k: os.environ.get(k) for k in env_keys}

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp_root = Path(tmp)
        os.environ["SF_DATA_DIR"] = str(tmp_root / "gw_data")
        os.environ["SF_LAUNCH_APPS_DIR"] = str(tmp_root / "gw_apps")
        os.environ["NEUROFORGE_RATE_LIMIT_RPM"] = "100000"

        server, _fleet = build_gateway_server(host="127.0.0.1", port=0)
        port = server.server_address[1]
        base = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        try:
            # 1. HTTP & Path Traversal checks
            st_atlas, hdr_atlas, html_atlas = _http_get(port, "/atlas")
            assert st_atlas == 200, f"GET /atlas expected 200, got {st_atlas}"
            assert "text/html" in hdr_atlas.get("content-type", ""), f"GET /atlas bad content-type: {hdr_atlas}"
            assert "fonts.googleapis.com" not in html_atlas, "External fonts.googleapis.com reference forbidden in /atlas"
            assert not FORBIDDEN_GREEN_HEX_RE.search(html_atlas), "Forbidden green hex detected in /atlas HTML"
            for required_token in (
                "sd-kit/tokens.css",
                "sd-kit/fonts.css",
                "sd-kit/signal-desk-ui.css",
                "data-sd-toggle-theme",
                "atlas-search",
                "svg-modality-2x2",
                "svg-patent-matrix",
                "svg-literature-radar",
                "svg-ours-vs-peers",
            ):
                assert required_token in html_atlas, f"GET /atlas missing required UI hook/asset: {required_token}"

            st_alias, _, html_alias = _http_get(port, "/BCI_INTELLIGENCE_ATLAS.html")
            assert st_alias == 200 and "svg-modality-2x2" in html_alias, f"GET /BCI_INTELLIGENCE_ATLAS.html failed: {st_alias}"

            for fname in (
                "startups.json",
                "patents.json",
                "literature.json",
                "clinical_trials.json",
                "regulatory_reimbursement.json",
                "capital_ma.json",
                "supply_chain_sites.json",
                "knowledge_graph.json",
                "strategy_matrix.json",
            ):
                st_j, hdr_j, body_j = _http_get(port, f"/atlas_data/{fname}")
                assert st_j == 200, f"GET /atlas_data/{fname} expected 200, got {st_j}"
                assert "application/json" in hdr_j.get("content-type", ""), f"/atlas_data/{fname} bad content-type: {hdr_j}"
                json.loads(body_j)

            for bad_path in (
                "/atlas_data/../gateway.py",
                "/atlas_data/%2e%2e/gateway.py",
                "/atlas_data/unknown.json",
                "/atlas/memo/../gateway.py",
                "/atlas/memo/unknown_startup_xyz",
                "/atlas/decks/../gateway.py",
                "/atlas/decks/no_such_deck",
            ):
                st_bad, _, _ = _http_get(port, bad_path)
                assert st_bad == 404, f"GET {bad_path} expected 404, got {st_bad}"

            for pub_route in (
                "/atlas/graph",
                "/glossary",
                "/atlas/whitepaper",
                "/atlas/decks",
                "/atlas/decks/studio-investor-deck",
                "/atlas/decks/hospital-acquirer-deck",
                "/atlas/decks/technical-regulatory-deck",
                "/atlas/decks/real-world-hard-questions-deck",
                "/atlas/decks/spikelink-os",
            ):
                st_p, _, html_p = _http_get(port, pub_route)
                assert st_p == 200, f"GET {pub_route} expected 200, got {st_p}"
                assert not FORBIDDEN_GREEN_HEX_RE.search(html_p), f"Forbidden green hex in {pub_route}"
                assert not CLICHE_RE.search(html_p), f"Cliche detected in {pub_route}: {CLICHE_RE.search(html_p).group(0)!r}"

            for memo_id in ("spikelink-os", "neuralink"):
                st_m, hdr_m, html_m = _http_get(port, f"/atlas/memo/{memo_id}")
                assert st_m == 200, f"GET /atlas/memo/{memo_id} expected 200, got {st_m}"
                assert "text/html" in hdr_m.get("content-type", ""), f"/atlas/memo/{memo_id} bad content-type"
                assert "6-Layer Diligence Memo" in html_m and not FORBIDDEN_GREEN_HEX_RE.search(html_m), (
                    f"/atlas/memo/{memo_id} missing memo header or contains green hex"
                )

            # Live Atlas MCP discovery & JSON-RPC 2.0 tool calls
            st_mt, _, body_mt = _http_get(port, "/atlas/mcp/tools")
            assert st_mt == 200, f"GET /atlas/mcp/tools expected 200, got {st_mt}"
            mt_json = json.loads(body_mt)
            assert len(mt_json.get("tools", [])) == 9, f"Expected 9 Atlas MCP tools, got {mt_json}"

            st_mf, _, body_mf = _http_get(port, "/atlas/manifest")
            assert st_mf == 200, f"GET /atlas/manifest expected 200, got {st_mf}"
            mf_json = json.loads(body_mf)
            assert mf_json.get("ok") is True and mf_json.get("verified_files") == 9 and mf_json.get("verified_static_memos") == 38, (
                f"GET /atlas/manifest failed integrity check: {mf_json}"
            )

            def _http_post_json(path_str: str, payload: Dict[str, Any]) -> Tuple[int, Dict[str, Any]]:
                conn = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
                try:
                    raw = json.dumps(payload).encode("utf-8")
                    conn.request("POST", path_str, body=raw, headers={"Content-Type": "application/json"})
                    resp = conn.getresponse()
                    return resp.status, json.loads(resp.read().decode("utf-8"))
                finally:
                    conn.close()

            st_rpc1, rpc_list = _http_post_json("/atlas/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
            assert st_rpc1 == 200 and len(rpc_list["result"]["tools"]) == 9, f"tools/list failed: {rpc_list}"
            st_rpc2, rpc_sim = _http_post_json(
                "/atlas/mcp",
                {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "atlas_simulate_portfolio", "arguments": {"budget_usd_m": 120}}},
            )
            assert st_rpc2 == 200 and rpc_sim["result"]["structuredContent"]["funded_count"] >= 5, f"atlas_simulate_portfolio failed: {rpc_sim}"
            st_rpc3, rpc_sc = _http_post_json(
                "/atlas/mcp",
                {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "atlas_supply_chain_bottlenecks", "arguments": {"startup_id": "spikelink-os"}}},
            )
            assert st_rpc3 == 200 and len(rpc_sc["result"]["structuredContent"]["supply_chain_nodes"]) >= 3, f"atlas_supply_chain_bottlenecks failed: {rpc_sc}"
            st_rpc4, rpc_vs = _http_post_json(
                "/atlas/mcp",
                {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "atlas_score_new_venture", "arguments": {"modality": "ecog", "fda_pathway_id": "510k", "budget_usd_m": 20}}},
            )
            assert st_rpc4 == 200 and rpc_vs["result"]["structuredContent"]["feasibility_score_0_to_100"] >= 40, f"atlas_score_new_venture failed: {rpc_vs}"
            st_rpc5, rpc_int = _http_post_json(
                "/atlas/mcp",
                {"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "atlas_verify_integrity", "arguments": {}}},
            )
            assert st_rpc5 == 200 and rpc_int["result"]["structuredContent"]["ok"] is True, f"atlas_verify_integrity failed: {rpc_int}"
            st_rpc6, rpc_kg = _http_post_json(
                "/atlas/mcp",
                {"jsonrpc": "2.0", "id": 6, "method": "tools/call", "params": {"name": "atlas_query_knowledge_graph", "arguments": {"node_id": "prob_paralysis_speech"}}},
            )
            assert st_rpc6 == 200 and len(rpc_kg["result"]["structuredContent"]["connected_startups"]) >= 5, f"atlas_query_knowledge_graph failed: {rpc_kg}"

            st_pb, _, html_pb = _http_get(port, "/playbooks")
            assert st_pb == 200, f"GET /playbooks expected 200, got {st_pb}"
            assert 'href="/atlas"' in html_pb, "GET /playbooks missing cross-link href='/atlas'"
            assert "sd-kit/core.css" not in html_pb, "GET /playbooks still references missing sd-kit/core.css"
            assert "sd-kit/tokens.css" in html_pb and "sd-kit/signal-desk-ui.css" in html_pb, (
                "GET /playbooks must load sd-kit/tokens.css and sd-kit/signal-desk-ui.css"
            )
            assert "fonts.googleapis.com" not in html_pb, "GET /playbooks must not load Google Fonts CDN"
            assert not FORBIDDEN_GREEN_HEX_RE.search(html_pb), "Forbidden green hex detected in /playbooks"

            st_root, _, html_root = _http_get(port, "/")
            assert st_root == 200 and 'href="/atlas"' in html_root, "GET / missing portal link href='/atlas'"

            # 2. Playwright DPR-2 Checks against the same server
            failures: List[str] = []
            details: Dict[str, Any] = {}

            def _attach_error_listeners(page: Any, tag: str, c_errs: List[str], p_errs: List[str], f_reqs: List[str]) -> None:
                page.on("console", lambda m: c_errs.append(f"{tag}: {m.text}") if m.type == "error" else None)
                page.on("pageerror", lambda e: p_errs.append(f"{tag}: {e}"))
                page.on("response", lambda r: f_reqs.append(f"{tag}: {r.status} {r.url}") if r.status >= 400 else None)
                page.on("requestfailed", lambda r: f_reqs.append(f"{tag}: FAILED {r.url}"))

            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                try:
                    # 2a. Verify /playbooks has zero missing CSS/font 404s or console errors
                    ctx_pb = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_pb = ctx_pb.new_page()
                    pb_c, pb_p, pb_r = [], [], []
                    _attach_error_listeners(page_pb, "/playbooks", pb_c, pb_p, pb_r)
                    resp_pb = page_pb.goto(f"{base}/playbooks", wait_until="networkidle", timeout=25000)
                    if not resp_pb or resp_pb.status != 200:
                        failures.append(f"/playbooks status {resp_pb.status if resp_pb else 0}")
                    if pb_c or pb_p or pb_r:
                        failures.append(f"/playbooks browser errors: console={pb_c} page={pb_p} net={pb_r}")
                    ctx_pb.close()

                    # 2b. Desktop 1440x900 Light + Warm Dark + Interactions
                    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page = ctx.new_page()
                    c_errs: List[str] = []
                    p_errs: List[str] = []
                    f_reqs: List[str] = []
                    _attach_error_listeners(page, "/atlas(1440)", c_errs, p_errs, f_reqs)

                    resp = page.goto(f"{base}/atlas", wait_until="networkidle", timeout=25000)
                    if not resp or resp.status != 200:
                        failures.append(f"/atlas 1440x900 HTTP {resp.status if resp else 0}")
                    page.wait_for_selector("#svg-modality-2x2 circle", timeout=15000)
                    page.wait_for_timeout(350)

                    light_audit = page.evaluate(AUDIT_JS)
                    details["light_1440"] = light_audit
                    if light_audit["theme"] != "research-light":
                        failures.append(f"Expected initial data-theme='research-light', got {light_audit['theme']!r}")
                    if light_audit["contrastRatio"] < 4.5:
                        failures.append(f"Light theme contrast {light_audit['contrastRatio']} < 4.5")
                    if light_audit["greenViolations"]:
                        failures.append(f"Light theme green violations: {light_audit['greenViolations'][:3]}")
                    if light_audit["lowContrastRustOrEspresso"]:
                        failures.append(f"Light theme low contrast rust/espresso: {light_audit['lowContrastRustOrEspresso'][:3]}")
                    if light_audit["overflowX"]:
                        failures.append(f"Light 1440x900 overflow: {light_audit['scrollWidth']} > {light_audit['clientWidth']}")
                    for cid, cinfo in light_audit["charts"].items():
                        if not cinfo["present"] or cinfo["width"] < 120 or cinfo["height"] < 80 or cinfo["primitives"] < 4:
                            failures.append(f"Chart {cid} missing or empty in Light mode: {cinfo}")

                    # Toggle Warm Dark (research-dark)
                    toggle_btn = page.locator("[data-sd-toggle-theme]").first
                    if toggle_btn.count() == 0:
                        failures.append("Missing [data-sd-toggle-theme] button")
                    else:
                        toggle_btn.click()
                        page.wait_for_timeout(200)
                        dark_audit = page.evaluate(AUDIT_JS)
                        details["dark_1440"] = dark_audit
                        if dark_audit["theme"] != "research-dark":
                            failures.append(f"Dark toggle expected data-theme='research-dark', got {dark_audit['theme']!r}")
                        if dark_audit["sdThemeStorage"] != "research-dark":
                            failures.append(f"Expected localStorage sd_theme='research-dark', got {dark_audit['sdThemeStorage']!r}")
                        if dark_audit["bgLum"] >= 0.15:
                            failures.append(f"Dark theme bgLum {dark_audit['bgLum']} >= 0.15 (bg={dark_audit['bg']})")
                        if dark_audit["contrastRatio"] < 4.5:
                            failures.append(f"Dark theme contrast {dark_audit['contrastRatio']} < 4.5")
                        if dark_audit["greenViolations"]:
                            failures.append(f"Dark theme green violations: {dark_audit['greenViolations'][:3]}")
                        if dark_audit["lowContrastRustOrEspresso"]:
                            failures.append(f"Dark theme low contrast rust/espresso: {dark_audit['lowContrastRustOrEspresso'][:3]}")
                        if dark_audit["overflowX"]:
                            failures.append(f"Dark 1440x900 overflow: {dark_audit['scrollWidth']} > {dark_audit['clientWidth']}")

                        # Toggle back to Light
                        toggle_btn.click()
                        page.wait_for_timeout(150)

                    # Instant search + zero-result search regression check
                    search_input = page.locator("#atlas-search").first
                    if search_input.count() == 0:
                        failures.append("Missing #atlas-search input")
                    else:
                        before_search = page.evaluate("document.body.innerText")
                        search_input.fill("Neuralink")
                        page.wait_for_timeout(200)
                        after_search = page.evaluate("document.body.innerText")
                        if after_search == before_search or "Neuralink" not in after_search:
                            failures.append("#atlas-search for 'Neuralink' produced no filtering update")

                        # Zero-result search regression check
                        search_input.fill("zzzz_no_such_bci_entity_99999")
                        page.wait_for_timeout(200)
                        badge_text = (page.locator("#startup-count-badge").inner_text() or "").strip()
                        drawer_text = page.locator("#selected-startup-drawer").inner_text() or ""
                        readout_text = page.locator("#modality-2x2-readout").inner_text() or ""
                        if badge_text != "0 shown":
                            failures.append(f"Zero-result search expected #startup-count-badge == '0 shown', got {badge_text!r}")
                        if "No startups match" not in drawer_text or "SpikeLink OS" in drawer_text:
                            failures.append(f"Zero-result search stale/bad #selected-startup-drawer: {drawer_text[:120]!r}")
                        if "SpikeLink OS" in readout_text:
                            failures.append(f"Zero-result search leaked 'SpikeLink OS' into #modality-2x2-readout: {readout_text!r}")

                        search_input.fill("")
                        page.wait_for_timeout(150)

                    # Modality filter click check
                    mod_btn = page.locator("[data-modality]:not([data-modality='all'])").first
                    if mod_btn.count() == 0:
                        mod_btn = page.locator("[data-filter-modality]:not([data-filter-modality='all'])").first
                    if mod_btn.count() == 0:
                        failures.append("Missing modality filter pills ([data-modality])")
                    else:
                        before_mod = page.evaluate("document.body.innerText")
                        mod_btn.click()
                        page.wait_for_timeout(200)
                        after_mod = page.evaluate("document.body.innerText")
                        if after_mod == before_mod:
                            failures.append("Clicking modality filter pill produced no DOM update")
                        all_btn = page.locator("[data-modality='all'], [data-filter-modality='all']").first
                        if all_btn.count() > 0:
                            all_btn.click()
                            page.wait_for_timeout(150)

                    # Interactive SVG chart click checks (verify ALL 8 clickable SVG charts + Comparator + Budget Slider)
                    chart_probes = [
                        ("#svg-modality-2x2", "#svg-modality-2x2 [data-startup-id]", 1, None),
                        ("#svg-patent-matrix", "#svg-patent-matrix [data-layer-id]", 1, None),
                        ("#svg-literature-radar", "#svg-literature-radar [data-venue-id]", 0, "[data-pick-venue='all']"),
                        ("#svg-ours-vs-peers", "#svg-ours-vs-peers [data-lane-mod]", 0, "[data-modality='all']"),
                        ("#svg-clinical-pipeline", "#svg-clinical-pipeline [data-trial-nct]", 1, None),
                        ("#svg-fda-matrix", "#svg-fda-matrix [data-pathway-id]", 2, None),
                        ("#svg-capital-frontier", "#svg-capital-frontier [data-cap-startup]", 3, None),
                        ("#svg-supply-chain-risk", "#svg-supply-chain-risk [data-supply-node]", 2, None),
                    ]
                    if page.locator("#dossier-5-layer").count() == 0:
                        failures.append("Missing 6-layer strategic dossier panel (#dossier-5-layer) inside #selected-startup-drawer")
                    if page.locator("#svg-portfolio-sim rect").count() == 0:
                        failures.append("Chart 8 (#svg-portfolio-sim) rendered 0 portfolio sequencing bars")
                    cmp_btn = page.locator("[data-cmp-preset]").nth(1)
                    if cmp_btn.count() > 0:
                        before_cmp = page.locator("#comparator-body").inner_text()
                        cmp_btn.click()
                        page.wait_for_timeout(150)
                        if page.locator("#comparator-body").inner_text() == before_cmp:
                            failures.append("Comparator preset click produced no update in #comparator-body")
                    slider = page.locator("#budget-slider")
                    if slider.count() > 0:
                        before_sim = page.locator("#portfolio-sim-readout").inner_text()
                        slider.fill("40")
                        slider.dispatch_event("input")
                        page.wait_for_timeout(150)
                        if page.locator("#portfolio-sim-readout").inner_text() == before_sim:
                            failures.append("Portfolio budget slider input produced no update in #portfolio-sim-readout")
                        slider.fill("120")
                        slider.dispatch_event("input")
                        page.wait_for_timeout(100)

                    # Section 10 Venture Scorer interaction
                    vs_pw = page.locator("#vs-pathway")
                    if vs_pw.count() > 0:
                        before_vs = page.locator("#vs-verdict-badge").inner_text()
                        vs_pw.select_option("pma_class_iii")
                        page.wait_for_timeout(150)
                        if page.locator("#vs-verdict-badge").inner_text() == before_vs:
                            failures.append("Venture Scorer #vs-pathway change produced no update in #vs-verdict-badge")
                        vs_pw.select_option("510k")
                        page.wait_for_timeout(100)

                    # Quick Jump Command Palette interaction
                    cmdk_open = page.locator("#cmdk-open-btn")
                    if cmdk_open.count() > 0:
                        cmdk_open.click()
                        page.wait_for_timeout(150)
                        page.locator("#cmdk-input").fill("Synchron")
                        page.wait_for_timeout(150)
                        if page.locator("#cmdk-results .cmdk-item").count() == 0:
                            failures.append("Command palette search for 'Synchron' returned 0 hits")
                        page.locator("#cmdk-close-btn").click()
                        page.wait_for_timeout(100)

                    # Pillar 1 Craft Guards: single-line topbar (<=58px), Scalp-to-Neuron Cutaway click, Plain<->Tech toggle
                    tb_h = page.evaluate("() => { const t = document.querySelector('.topbar'); return t ? t.getBoundingClientRect().height : 0; }")
                    if tb_h > 58:
                        failures.append(f"Topbar wrapped on 1440px desktop (height={tb_h:.1f}px > 58px)")
                    cut_layer = page.locator("#svg-anatomy-cutaway [data-depth-layer='cortex']")
                    if cut_layer.count() > 0:
                        before_cut = page.locator("#cutaway-readout").inner_text()
                        cut_layer.click(force=True)
                        page.wait_for_timeout(120)
                        if page.locator("#cutaway-readout").inner_text() == before_cut:
                            failures.append("Clicking #svg-anatomy-cutaway layer produced no update in #cutaway-readout")
                    mode_btn = page.locator("#modeToggleBtn")
                    if mode_btn.count() > 0:
                        before_mode = page.locator("#cutaway-readout").inner_text()
                        mode_btn.click()
                        page.wait_for_timeout(100)
                        if page.locator("#cutaway-readout").inner_text() == before_mode:
                            failures.append("Clicking #modeToggleBtn produced no Plain<->Tech update")
                        mode_btn.click()
                        page.wait_for_timeout(80)
                    for chart_id, marker_sel, pick_idx, reset_sel in chart_probes:
                        loc = page.locator(marker_sel)
                        if loc.count() == 0:
                            failures.append(f"{chart_id}: no clickable markers matched {marker_sel!r}")
                            continue
                        target_idx = pick_idx if loc.count() > pick_idx else 0
                        before_svg = page.evaluate("document.body.innerText")
                        loc.nth(target_idx).scroll_into_view_if_needed()
                        loc.nth(target_idx).click(force=True)
                        page.wait_for_timeout(200)
                        after_svg = page.evaluate("document.body.innerText")
                        if after_svg == before_svg:
                            failures.append(f"{chart_id}: clicking {marker_sel!r} (index {target_idx}) produced no observable DOM update")
                        if reset_sel:
                            rbtn = page.locator(reset_sel).first
                            if rbtn.count() > 0:
                                rbtn.click()
                                page.wait_for_timeout(150)

                    # Ensure all filters are reset before @media print
                    all_mod_btn = page.locator("[data-modality='all']").first
                    if all_mod_btn.count() > 0:
                        all_mod_btn.click()
                        page.wait_for_timeout(100)
                    all_ven_btn = page.locator("[data-pick-venue='all']").first
                    if all_ven_btn.count() > 0:
                        all_ven_btn.click()
                        page.wait_for_timeout(100)

                    if c_errs or p_errs or f_reqs:
                        failures.append(f"/atlas 1440x900 errors: console={c_errs} page={p_errs} net={f_reqs}")

                    # 2c. @media print check at 1440x900
                    page.emulate_media(media="print")
                    page.wait_for_timeout(200)
                    print_audit = page.evaluate(
                        """() => {
                          const hiddenTargets = Array.from(document.querySelectorAll('.topbar, .no-print, #atlas-search'));
                          const stillVisible = hiddenTargets.filter((el) => {
                            const cs = getComputedStyle(el);
                            const r = el.getBoundingClientRect();
                            return cs.display !== 'none' && cs.visibility !== 'hidden' && r.height > 2 && r.width > 2;
                          }).map((el) => el.id || el.className || el.tagName);
                          return {
                            stillVisible,
                            overflowX: document.documentElement.scrollWidth > document.documentElement.clientWidth + 2,
                            scrollWidth: document.documentElement.scrollWidth,
                            clientWidth: document.documentElement.clientWidth,
                            textLen: (document.body.innerText || '').trim().length,
                          };
                        }"""
                    )
                    details["print_1440"] = print_audit
                    if print_audit["stillVisible"]:
                        failures.append(f"/atlas @media print did not hide chrome/inputs: {print_audit['stillVisible']}")
                    if print_audit["overflowX"]:
                        failures.append(f"/atlas @media print horizontal overflow: {print_audit['scrollWidth']} > {print_audit['clientWidth']}")
                    if print_audit["textLen"] < 500:
                        failures.append(f"/atlas @media print body unexpectedly short: {print_audit['textLen']}")
                    ctx.close()

                    # 2d. Mobile 390x844
                    ctx_m = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)
                    page_m = ctx_m.new_page()
                    mc_errs, mp_errs, mf_reqs = [], [], []
                    _attach_error_listeners(page_m, "/atlas(390)", mc_errs, mp_errs, mf_reqs)
                    resp_m = page_m.goto(f"{base}/atlas", wait_until="networkidle", timeout=25000)
                    if not resp_m or resp_m.status != 200:
                        failures.append(f"/atlas 390x844 HTTP {resp_m.status if resp_m else 0}")
                    page_m.wait_for_timeout(300)
                    mob_audit = page_m.evaluate(AUDIT_JS)
                    details["mobile_390"] = mob_audit
                    if mob_audit["overflowX"]:
                        failures.append(f"/atlas 390x844 overflow: {mob_audit['scrollWidth']} > {mob_audit['clientWidth']}")
                    if mob_audit["greenViolations"]:
                        failures.append(f"/atlas 390x844 green violations: {mob_audit['greenViolations'][:3]}")
                    if mc_errs or mp_errs or mf_reqs:
                        failures.append(f"/atlas 390x844 errors: console={mc_errs} page={mp_errs} net={mf_reqs}")
                    ctx_m.close()

                    # North Star Flagship Front Door (/home -> docs/index.html)
                    ctx_h = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_h = ctx_h.new_page()
                    hc_errs, hp_errs, hf_reqs = [], [], []
                    _attach_error_listeners(page_h, "/home(1440)", hc_errs, hp_errs, hf_reqs)
                    resp_h = page_h.goto(f"{base}/home", wait_until="networkidle", timeout=25000)
                    if not resp_h or resp_h.status != 200:
                        failures.append(f"/home HTTP {resp_h.status if resp_h else 0}")
                    page_h.wait_for_timeout(300)
                    home_audit = page_h.evaluate(AUDIT_JS)
                    if home_audit["overflowX"]:
                        failures.append(f"/home 1440x900 overflow: {home_audit['scrollWidth']} > {home_audit['clientWidth']}")
                    if home_audit["greenViolations"]:
                        failures.append(f"/home green violations: {home_audit['greenViolations'][:3]}")
                    # The home page is the guide only; the role picker, heat check and search live on /explore.
                    ctx_x = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_x = ctx_x.new_page()
                    xc_errs, xp_errs, xf_reqs = [], [], []
                    _attach_error_listeners(page_x, "/explore(1440)", xc_errs, xp_errs, xf_reqs)
                    resp_x = page_x.goto(f"{base}/explore", wait_until="networkidle", timeout=25000)
                    if not resp_x or resp_x.status != 200:
                        failures.append(f"/explore HTTP {resp_x.status if resp_x else 0}")
                    page_x.wait_for_timeout(300)
                    ex_audit = page_x.evaluate(AUDIT_JS)
                    if ex_audit["overflowX"]:
                        failures.append(f"/explore 1440x900 overflow: {ex_audit['scrollWidth']} > {ex_audit['clientWidth']}")
                    if ex_audit["greenViolations"]:
                        failures.append(f"/explore green violations: {ex_audit['greenViolations'][:3]}")
                    # Role switcher check
                    page_x.locator('[data-role="founder"]').click()
                    if "Knowledge Graph" not in (page_x.locator("#ns-role-panel").text_content() or ""):
                        failures.append("/explore role switcher did not update to Founder recommendations")
                    # Venture Workbench layer + thermal conflict check
                    page_x.locator('[data-wb-layer="cortex"]').click()
                    page_x.locator("#wb-power").fill("76")
                    page_x.locator("#wb-power").dispatch_event("input")
                    # The landing page marks the over-limit state with data-state="over" and plain words;
                    # older builds printed "CONFLICT".
                    wb_txt = page_x.locator("#wb-output").text_content() or ""
                    wb_state = page_x.locator("#wb-output").get_attribute("data-state") or ""
                    if wb_state != "over" and "CONFLICT" not in wb_txt:
                        failures.append("/explore heat check did not show the 2.0 C over-limit state at 76 mW")
                    # Live 38-startup search check
                    page_x.locator("#ns-search").fill("SpikeLink")
                    page_x.wait_for_timeout(150)
                    if "SpikeLink OS" not in (page_x.locator("#ns-search-results").text_content() or ""):
                        failures.append("/explore live 38-startup search did not match SpikeLink OS")
                    if xc_errs or xp_errs or xf_reqs:
                        failures.append(f"/explore errors: console={xc_errs} page={xp_errs} net={xf_reqs}")
                    ctx_x.close()
                    # The home page must link to /explore
                    if not page_h.locator('a[href^="explore.html"]').count():
                        failures.append("/home does not link to explore.html")
                    # Universal ⌘K Command Palette check (sense-cmdk.js)
                    page_h.locator("#sense-cmdk-fab").click()
                    page_h.wait_for_timeout(200)
                    if not page_h.locator("#sense-cmdk-modal.is-open").is_visible():
                        failures.append("/home universal ⌘K palette did not open")
                    page_h.locator("#sense-cmdk-input").fill("SpikeLink")
                    page_h.wait_for_timeout(150)
                    if "SpikeLink OS" not in (page_h.locator("#sense-cmdk-list").text_content() or ""):
                        failures.append("/home universal ⌘K search did not match SpikeLink OS")
                    page_h.keyboard.press("Escape")
                    if hc_errs or hp_errs or hf_reqs:
                        failures.append(f"/home errors: console={hc_errs} page={hp_errs} net={hf_reqs}")
                    ctx_h.close()

                    # Head-to-Head Venture Comparator (/compare -> docs/BCI_HEAD_TO_HEAD.html)
                    ctx_c = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_c = ctx_c.new_page()
                    cc_errs, cp_errs, cf_reqs = [], [], []
                    _attach_error_listeners(page_c, "/compare(1440)", cc_errs, cp_errs, cf_reqs)
                    resp_c = page_c.goto(f"{base}/compare", wait_until="networkidle", timeout=25000)
                    if not resp_c or resp_c.status != 200:
                        failures.append(f"/compare HTTP {resp_c.status if resp_c else 0}")
                    page_c.wait_for_timeout(300)
                    cmp_audit = page_c.evaluate(AUDIT_JS)
                    if cmp_audit["overflowX"]:
                        failures.append(f"/compare 1440x900 overflow: {cmp_audit['scrollWidth']} > {cmp_audit['clientWidth']}")
                    if cmp_audit["greenViolations"]:
                        failures.append(f"/compare green violations: {cmp_audit['greenViolations'][:3]}")
                    # Default 3-way matchup check + Dumbbell SVG + Preset click + Share URL
                    if "SpikeLink OS" not in (page_c.locator("#cmp-thead").text_content() or ""):
                        failures.append("/compare missing default SpikeLink OS column")
                    if page_c.locator("#svg-dumbbell circle").count() < 6:
                        failures.append("/compare Dumbbell SVG did not render 3-way circles")
                    page_c.locator('[data-preset="rapideeg-icu,ceribell,"]').click()
                    page_c.wait_for_timeout(150)
                    if "Ceribell" not in (page_c.locator("#cmp-thead").text_content() or ""):
                        failures.append("/compare preset RapidEEG vs Ceribell did not update table")
                    page_c.locator("#cmpCopyLinkBtn").click()
                    if "a=rapideeg-icu" not in page_c.url:
                        failures.append(f"/compare Share Link did not update URL query params: {page_c.url}")
                    if cc_errs or cp_errs or cf_reqs:
                        failures.append(f"/compare errors: console={cc_errs} page={cp_errs} net={cf_reqs}")
                    ctx_c.close()

                    # Hospital CFO & Studio Capital Allocator (/roi -> docs/BCI_CAPITAL_HOSPITAL_ROI.html)
                    ctx_r = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_r = ctx_r.new_page()
                    rc_errs, rp_errs, rf_reqs = [], [], []
                    _attach_error_listeners(page_r, "/roi(1440)", rc_errs, rp_errs, rf_reqs)
                    resp_r = page_r.goto(f"{base}/roi", wait_until="networkidle", timeout=25000)
                    if not resp_r or resp_r.status != 200:
                        failures.append(f"/roi HTTP {resp_r.status if resp_r else 0}")
                    page_r.wait_for_timeout(300)
                    roi_audit = page_r.evaluate(AUDIT_JS)
                    if roi_audit["overflowX"]:
                        failures.append(f"/roi 1440x900 overflow: {roi_audit['scrollWidth']} > {roi_audit['clientWidth']}")
                    if roi_audit["greenViolations"]:
                        failures.append(f"/roi green violations: {roi_audit['greenViolations'][:3]}")
                    # Trigger hospital negative-margin CONFLICT state
                    page_r.locator("#cfo-device").fill("55000")
                    page_r.locator("#cfo-device").dispatch_event("input")
                    if "CONFLICT" not in (page_r.locator("#cfo-verdict").text_content() or ""):
                        failures.append("/roi Hospital CFO simulator did not trigger CONFLICT on negative margin")
                    # Verify Studio Capital Allocator loaded all 15 startup cards
                    if page_r.locator("#fund-startups-grid .funded-card").count() != 15:
                        failures.append(f"/roi expected 15 studio startup cards, got {page_r.locator('#fund-startups-grid .funded-card').count()}")
                    if rc_errs or rp_errs or rf_reqs:
                        failures.append(f"/roi errors: console={rc_errs} page={rp_errs} net={rf_reqs}")
                    ctx_r.close()

                    # FDA Submission Readiness & Trial Site Planner (/fda -> docs/BCI_FDA_TRIAL_PLANNER.html)
                    ctx_f = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_f = ctx_f.new_page()
                    fc_errs, fp_errs, ff_reqs = [], [], []
                    _attach_error_listeners(page_f, "/fda(1440)", fc_errs, fp_errs, ff_reqs)
                    resp_f = page_f.goto(f"{base}/fda", wait_until="networkidle", timeout=25000)
                    if not resp_f or resp_f.status != 200:
                        failures.append(f"/fda HTTP {resp_f.status if resp_f else 0}")
                    page_f.wait_for_timeout(300)
                    fda_audit = page_f.evaluate(AUDIT_JS)
                    if fda_audit["overflowX"]:
                        failures.append(f"/fda 1440x900 overflow: {fda_audit['scrollWidth']} > {fda_audit['clientWidth']}")
                    if fda_audit["greenViolations"]:
                        failures.append(f"/fda green violations: {fda_audit['greenViolations'][:3]}")
                    if page_f.locator('[data-doc-id]').count() != 14:
                        failures.append(f"/fda expected 14 checklist items, got {page_f.locator('[data-doc-id]').count()}")
                    # Uncheck mandatory safety gate d1 -> must trigger CONFLICT
                    page_f.locator('[data-doc-id="d1"]').uncheck()
                    if "CONFLICT" not in (page_f.locator("#fda-banner-tag").text_content() or ""):
                        failures.append("/fda unchecking mandatory gate d1 did not trigger FDA CLINICAL HOLD CONFLICT")
                    if page_f.locator("#svg-supply-bars rect").count() < 12:
                        failures.append("/fda supply-chain SVG did not render all 6 bottleneck bars")
                    if fc_errs or fp_errs or ff_reqs:
                        failures.append(f"/fda errors: console={fc_errs} page={fp_errs} net={ff_reqs}")
                    ctx_f.close()

                    # Patent Design-Around & Science Radar (/patents -> docs/BCI_PATENT_SCIENCE_RADAR.html)
                    ctx_p = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_p = ctx_p.new_page()
                    pc_errs, pp_errs, pf_reqs = [], [], []
                    _attach_error_listeners(page_p, "/patents(1440)", pc_errs, pp_errs, pf_reqs)
                    resp_p = page_p.goto(f"{base}/patents", wait_until="networkidle", timeout=25000)
                    if not resp_p or resp_p.status != 200:
                        failures.append(f"/patents HTTP {resp_p.status if resp_p else 0}")
                    page_p.wait_for_timeout(300)
                    pat_audit = page_p.evaluate(AUDIT_JS)
                    if pat_audit["overflowX"]:
                        failures.append(f"/patents 1440x900 overflow: {pat_audit['scrollWidth']} > {pat_audit['clientWidth']}")
                    if pat_audit["greenViolations"]:
                        failures.append(f"/patents green violations: {pat_audit['greenViolations'][:3]}")
                    if page_p.locator("#svg-pat-quadrant circle").count() != 6:
                        failures.append(f"/patents expected 6 quadrant circles, got {page_p.locator('#svg-pat-quadrant circle').count()}")
                    # Filter science to Clinic-Ready Only
                    page_p.locator('[data-ready="clinic_ready"]').click()
                    page_p.wait_for_timeout(150)
                    if page_p.locator("#sci-cards-grid .sci-card").count() < 1:
                        failures.append("/patents clinic_ready filter returned 0 science cards")
                    if pc_errs or pp_errs or pf_reqs:
                        failures.append(f"/patents errors: console={pc_errs} page={pp_errs} net={pf_reqs}")
                    ctx_p.close()

                    # Developer MCP Playground & SHA-256 Integrity Console (/developer -> docs/BCI_DEVELOPER_MCP_CONSOLE.html)
                    ctx_d = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_d = ctx_d.new_page()
                    dc_errs, dp_errs, df_reqs = [], [], []
                    _attach_error_listeners(page_d, "/developer(1440)", dc_errs, dp_errs, df_reqs)
                    resp_d = page_d.goto(f"{base}/developer", wait_until="networkidle", timeout=25000)
                    if not resp_d or resp_d.status != 200:
                        failures.append(f"/developer HTTP {resp_d.status if resp_d else 0}")
                    page_d.wait_for_timeout(300)
                    dev_audit = page_d.evaluate(AUDIT_JS)
                    if dev_audit["overflowX"]:
                        failures.append(f"/developer 1440x900 overflow: {dev_audit['scrollWidth']} > {dev_audit['clientWidth']}")
                    if dev_audit["greenViolations"]:
                        failures.append(f"/developer green violations: {dev_audit['greenViolations'][:3]}")
                    if page_d.locator("#sha-table-body tr").count() < 9:
                        failures.append(f"/developer expected >=9 SHA-256 manifest rows, got {page_d.locator('#sha-table-body tr').count()}")
                    # Execute a live JSON-RPC 2.0 MCP tool call against POST /atlas/mcp
                    page_d.locator("#mcp-run-btn").click()
                    page_d.wait_for_timeout(400)
                    if "OK" not in (page_d.locator("#mcp-latency-badge").text_content() or ""):
                        failures.append(f"/developer live MCP execution did not return OK: {page_d.locator('#mcp-latency-badge').text_content()}")
                    if dc_errs or dp_errs or df_reqs:
                        failures.append(f"/developer errors: console={dc_errs} page={dp_errs} net={df_reqs}")
                    ctx_d.close()

                    # M&A Exit & Strategic Acquirer Matchmaker (/exits) + Offline Deal-Room .zip (/atlas/bundle.zip)
                    ctx_e = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_e = ctx_e.new_page()
                    ec_errs, ep_errs, ef_reqs = [], [], []
                    _attach_error_listeners(page_e, "/exits(1440)", ec_errs, ep_errs, ef_reqs)
                    resp_e = page_e.goto(f"{base}/exits", wait_until="networkidle", timeout=25000)
                    if not resp_e or resp_e.status != 200:
                        failures.append(f"/exits HTTP {resp_e.status if resp_e else 0}")
                    page_e.wait_for_timeout(300)
                    ex_audit = page_e.evaluate(AUDIT_JS)
                    if ex_audit["overflowX"]:
                        failures.append(f"/exits 1440x900 overflow: {ex_audit['scrollWidth']} > {ex_audit['clientWidth']}")
                    if ex_audit["greenViolations"]:
                        failures.append(f"/exits green violations: {ex_audit['greenViolations'][:3]}")
                    if page_e.locator("#acq-list .acq-btn").count() < 6:
                        failures.append(f"/exits expected >=6 strategic acquirers, got {page_e.locator('#acq-list .acq-btn').count()}")
                    if page_e.locator("#comps-grid .comp-card").count() < 9:
                        failures.append(f"/exits expected >=9 comps cards, got {page_e.locator('#comps-grid .comp-card').count()}")
                    if ec_errs or ep_errs or ef_reqs:
                        failures.append(f"/exits errors: console={ec_errs} page={ep_errs} net={ef_reqs}")
                    ctx_e.close()

                    # Verify live GET /atlas/bundle.zip returns a valid SHA-256 verified offline ZIP
                    import http.client as _hc, io as _io, zipfile as _zf
                    _conn = _hc.HTTPConnection("127.0.0.1", port, timeout=25)
                    _conn.request("GET", "/atlas/bundle.zip")
                    _zresp = _conn.getresponse()
                    _zraw = _zresp.read()
                    _conn.close()
                    if _zresp.status != 200:
                        failures.append(f"/atlas/bundle.zip HTTP {_zresp.status}")
                    else:
                        with _zf.ZipFile(_io.BytesIO(_zraw), "r") as zobj:
                            znames = set(zobj.namelist())
                            for req_f in ("index.html", "BCI_MA_EXIT_MATCHMAKER.html", "BCI_VENTURE_GRADER.html", "BUNDLE_MANIFEST.json"):
                                if req_f not in znames:
                                    failures.append(f"/atlas/bundle.zip missing {req_f}")

                    # 7-Layer BCI Venture Grader (/grader -> docs/BCI_VENTURE_GRADER.html)
                    ctx_g = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_g = ctx_g.new_page()
                    gc_errs, gp_errs, gf_reqs = [], [], []
                    _attach_error_listeners(page_g, "/grader(1440)", gc_errs, gp_errs, gf_reqs)
                    resp_g = page_g.goto(f"{base}/grader", wait_until="networkidle", timeout=25000)
                    if not resp_g or resp_g.status != 200:
                        failures.append(f"/grader HTTP {resp_g.status if resp_g else 0}")
                    page_g.wait_for_timeout(250)
                    gr_audit = page_g.evaluate(AUDIT_JS)
                    if gr_audit["overflowX"]:
                        failures.append(f"/grader 1440x900 overflow: {gr_audit['scrollWidth']} > {gr_audit['clientWidth']}")
                    if gr_audit["greenViolations"]:
                        failures.append(f"/grader green violations: {gr_audit['greenViolations'][:3]}")
                    # Trigger hard-blocker CONFLICT state (Intracortical + 510(k) + 78 mW)
                    page_g.locator("#g-mod").select_option("intracortical")
                    page_g.locator("#g-fda").select_option("510k")
                    page_g.locator("#g-power").fill("78")
                    page_g.locator("#g-power").dispatch_event("input")
                    if "CONFLICT" not in (page_g.locator("#gr-verdict-tag").text_content() or ""):
                        failures.append("/grader did not trigger CONFLICT on Intracortical + 510(k) + 78 mW")
                    if gc_errs or gp_errs or gf_reqs:
                        failures.append(f"/grader errors: console={gc_errs} page={gp_errs} net={gf_reqs}")
                    ctx_g.close()

                    # 90-Day BCI Startup Launch Planner (/launch -> docs/BCI_90DAY_LAUNCH_PLANNER.html)
                    ctx_l = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_l = ctx_l.new_page()
                    lc_errs, lp_errs, lf_reqs = [], [], []
                    _attach_error_listeners(page_l, "/launch(1440)", lc_errs, lp_errs, lf_reqs)
                    resp_l = page_l.goto(f"{base}/launch", wait_until="networkidle", timeout=25000)
                    if not resp_l or resp_l.status != 200:
                        failures.append(f"/launch HTTP {resp_l.status if resp_l else 0}")
                    page_l.wait_for_timeout(300)
                    lp_audit = page_l.evaluate(AUDIT_JS)
                    if lp_audit["overflowX"]:
                        failures.append(f"/launch 1440x900 overflow: {lp_audit['scrollWidth']} > {lp_audit['clientWidth']}")
                    if lp_audit["greenViolations"]:
                        failures.append(f"/launch green violations: {lp_audit['greenViolations'][:3]}")
                    if page_l.locator("#svg-gantt rect").count() < 4:
                        failures.append("/launch Gantt SVG did not render all 4 swimlane bars")
                    page_l.locator("#lp-slip").fill("16")
                    page_l.locator("#lp-slip").dispatch_event("input")
                    if "CONFLICT" not in (page_l.locator("#lp-slip-verdict").text_content() or ""):
                        failures.append("/launch slippage slider did not trigger CONFLICT at +16 weeks")
                    if lc_errs or lp_errs or lf_reqs:
                        failures.append(f"/launch errors: console={lc_errs} page={lp_errs} net={lf_reqs}")
                    ctx_l.close()

                    # 4-Law BCI Hardware Physics & Safety Benchtop (/physics -> docs/BCI_PHYSICS_SAFETY_BENCH.html)
                    ctx_ph = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_ph = ctx_ph.new_page()
                    phc_errs, php_errs, phf_reqs = [], [], []
                    _attach_error_listeners(page_ph, "/physics(1440)", phc_errs, php_errs, phf_reqs)
                    resp_ph = page_ph.goto(f"{base}/physics", wait_until="networkidle", timeout=25000)
                    if not resp_ph or resp_ph.status != 200:
                        failures.append(f"/physics HTTP {resp_ph.status if resp_ph else 0}")
                    page_ph.wait_for_timeout(250)
                    ph_audit = page_ph.evaluate(AUDIT_JS)
                    if ph_audit["overflowX"]:
                        failures.append(f"/physics 1440x900 overflow: {ph_audit['scrollWidth']} > {ph_audit['clientWidth']}")
                    if ph_audit["greenViolations"]:
                        failures.append(f"/physics green violations: {ph_audit['greenViolations'][:3]}")
                    if "HOLDING" not in (page_ph.locator("#ph-banner-tag").text_content() or ""):
                        failures.append("/physics default SpikeLink preset did not show ALL 4 LAWS HOLDING")
                    page_ph.locator('[data-hw="overload"]').click()
                    if "CONFLICT" not in (page_ph.locator("#ph-banner-tag").text_content() or ""):
                        failures.append("/physics overload fault preset did not trigger CONFLICT interlock")
                    if phc_errs or php_errs or phf_reqs:
                        failures.append(f"/physics errors: console={phc_errs} page={php_errs} net={phf_reqs}")
                    ctx_ph.close()

                    # Neural Decoder & 365-Day Chronic Drift Lab (/decoder -> docs/BCI_DECODER_DRIFT_LAB.html)
                    ctx_dc = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_dc = ctx_dc.new_page()
                    dcc_errs, dcp_errs, dcf_reqs = [], [], []
                    _attach_error_listeners(page_dc, "/decoder(1440)", dcc_errs, dcp_errs, dcf_reqs)
                    resp_dc = page_dc.goto(f"{base}/decoder", wait_until="networkidle", timeout=25000)
                    if not resp_dc or resp_dc.status != 200:
                        failures.append(f"/decoder HTTP {resp_dc.status if resp_dc else 0}")
                    page_dc.wait_for_timeout(250)
                    dc_audit = page_dc.evaluate(AUDIT_JS)
                    if dc_audit["overflowX"]:
                        failures.append(f"/decoder 1440x900 overflow: {dc_audit['scrollWidth']} > {dc_audit['clientWidth']}")
                    if dc_audit["greenViolations"]:
                        failures.append(f"/decoder green violations: {dc_audit['greenViolations'][:3]}")
                    if "READY" not in (page_dc.locator("#dc-banner-tag").text_content() or ""):
                        failures.append("/decoder default NDT3 preset did not show HOME-USE READY")
                    page_dc.locator("#dc-day").fill("365")
                    page_dc.locator("#dc-day").dispatch_event("input")
                    page_dc.locator("#dc-drift").fill("55")
                    page_dc.locator("#dc-drift").dispatch_event("input")
                    page_dc.locator("#dc-recal").uncheck()
                    if "CONFLICT" not in (page_dc.locator("#dc-banner-tag").text_content() or ""):
                        failures.append("/decoder disabling auto-recalibration at Day 365 did not trigger CONFLICT")
                    if dcc_errs or dcp_errs or dcf_reqs:
                        failures.append(f"/decoder errors: console={dcc_errs} page={dcp_errs} net={dcf_reqs}")
                    ctx_dc.close()

                    # FDA 524B Cybersecurity & Neural Privacy Workbench (/security -> docs/BCI_CYBER_PRIVACY_AUDITOR.html)
                    ctx_cy = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_cy = ctx_cy.new_page()
                    cyc_errs, cyp_errs, cyf_reqs = [], [], []
                    _attach_error_listeners(page_cy, "/security(1440)", cyc_errs, cyp_errs, cyf_reqs)
                    resp_cy = page_cy.goto(f"{base}/security", wait_until="networkidle", timeout=25000)
                    if not resp_cy or resp_cy.status != 200:
                        failures.append(f"/security HTTP {resp_cy.status if resp_cy else 0}")
                    page_cy.wait_for_timeout(250)
                    cy_audit = page_cy.evaluate(AUDIT_JS)
                    if cy_audit["overflowX"]:
                        failures.append(f"/security 1440x900 overflow: {cy_audit['scrollWidth']} > {cy_audit['clientWidth']}")
                    if cy_audit["greenViolations"]:
                        failures.append(f"/security green violations: {cy_audit['greenViolations'][:3]}")
                    if "COMPLIANT" not in (page_cy.locator("#cy-banner-tag").text_content() or ""):
                        failures.append("/security default SpikeLink preset did not show 524B COMPLIANT")
                    page_cy.locator('[data-sec="unsecured"]').click()
                    if "CONFLICT" not in (page_cy.locator("#cy-banner-tag").text_content() or ""):
                        failures.append("/security unsecured fault preset did not trigger FDA 524B CONFLICT")
                    if cyc_errs or cyp_errs or cyf_reqs:
                        failures.append(f"/security errors: console={cyc_errs} page={cyp_errs} net={cyf_reqs}")
                    ctx_cy.close()

                    # Surgical OR, 5-Year Hermetic Reliability & Explant Safety (/clinical-ops -> docs/BCI_CLINICAL_OR_LIFECYCLE.html)
                    ctx_co = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_co = ctx_co.new_page()
                    coc_errs, cop_errs, cof_reqs = [], [], []
                    _attach_error_listeners(page_co, "/clinical-ops(1440)", coc_errs, cop_errs, cof_reqs)
                    resp_co = page_co.goto(f"{base}/clinical-ops", wait_until="networkidle", timeout=25000)
                    if not resp_co or resp_co.status != 200:
                        failures.append(f"/clinical-ops HTTP {resp_co.status if resp_co else 0}")
                    page_co.wait_for_timeout(250)
                    co_audit = page_co.evaluate(AUDIT_JS)
                    if co_audit["overflowX"]:
                        failures.append(f"/clinical-ops 1440x900 overflow: {co_audit['scrollWidth']} > {co_audit['clientWidth']}")
                    if co_audit["greenViolations"]:
                        failures.append(f"/clinical-ops green violations: {co_audit['greenViolations'][:3]}")
                    if "READY" not in (page_co.locator("#co-banner-tag").text_content() or ""):
                        failures.append("/clinical-ops default VenoLink preset did not show IRB & OR READY")
                    page_co.locator('[data-op="fault"]').click()
                    if "CONFLICT" not in (page_co.locator("#co-banner-tag").text_content() or ""):
                        failures.append("/clinical-ops fault preset did not trigger IRB / EXPLANT CONFLICT")
                    if coc_errs or cop_errs or cof_reqs:
                        failures.append(f"/clinical-ops errors: console={coc_errs} page={cop_errs} net={cof_reqs}")
                    ctx_co.close()

                    # 15-Startup Executive Readiness Scorecard (/scorecard -> docs/BCI_EXECUTIVE_SCORECARD.html)
                    ctx_sc = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_sc = ctx_sc.new_page()
                    scc_errs, scp_errs, scf_reqs = [], [], []
                    _attach_error_listeners(page_sc, "/scorecard(1440)", scc_errs, scp_errs, scf_reqs)
                    resp_sc = page_sc.goto(f"{base}/scorecard", wait_until="networkidle", timeout=25000)
                    if not resp_sc or resp_sc.status != 200:
                        failures.append(f"/scorecard HTTP {resp_sc.status if resp_sc else 0}")
                    page_sc.wait_for_timeout(300)
                    sc_audit = page_sc.evaluate(AUDIT_JS)
                    if sc_audit["overflowX"]:
                        failures.append(f"/scorecard 1440x900 overflow: {sc_audit['scrollWidth']} > {sc_audit['clientWidth']}")
                    if sc_audit["greenViolations"]:
                        failures.append(f"/scorecard green violations: {sc_audit['greenViolations'][:3]}")
                    if page_sc.locator("#sc-tbody tr").count() != 15:
                        failures.append(f"/scorecard expected 15 startup rows, got {page_sc.locator('#sc-tbody tr').count()}")
                    page_sc.locator('[data-wave="wave_1_fast_cash"]').click()
                    if page_sc.locator("#sc-tbody tr").count() < 4:
                        failures.append("/scorecard Wave 1 filter returned < 4 rows")
                    if scc_errs or scp_errs or scf_reqs:
                        failures.append(f"/scorecard errors: console={scc_errs} page={scp_errs} net={scf_reqs}")
                    ctx_sc.close()

                    # CMOS Neural ASIC & AFE Silicon Floorplanner (/silicon -> docs/BCI_ASIC_FLOORPLANNER.html)
                    ctx_si = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_si = ctx_si.new_page()
                    sic_errs, sip_errs, sif_reqs = [], [], []
                    _attach_error_listeners(page_si, "/silicon(1440)", sic_errs, sip_errs, sif_reqs)
                    resp_si = page_si.goto(f"{base}/silicon", wait_until="networkidle", timeout=25000)
                    if not resp_si or resp_si.status != 200:
                        failures.append(f"/silicon HTTP {resp_si.status if resp_si else 0}")
                    page_si.wait_for_timeout(250)
                    si_audit = page_si.evaluate(AUDIT_JS)
                    if si_audit["overflowX"]:
                        failures.append(f"/silicon 1440x900 overflow: {si_audit['scrollWidth']} > {si_audit['clientWidth']}")
                    if si_audit["greenViolations"]:
                        failures.append(f"/silicon green violations: {si_audit['greenViolations'][:3]}")
                    if "READY" not in (page_si.locator("#si-banner-tag").text_content() or ""):
                        failures.append("/silicon default SpikeLink-1024 preset did not show TAPE-OUT READY")
                    page_si.locator('[data-chip="fault"]').click()
                    if "CONFLICT" not in (page_si.locator("#si-banner-tag").text_content() or ""):
                        failures.append("/silicon fault preset did not trigger SILICON TAPE-OUT CONFLICT")
                    if sic_errs or sip_errs or sif_reqs:
                        failures.append(f"/silicon errors: console={sic_errs} page={sip_errs} net={sif_reqs}")
                    ctx_si.close()

                    # CMS Reimbursement, NTAP & Commercial Payer Coverage Workbench (/reimbursement -> docs/BCI_REIMBURSEMENT_PAYER.html)
                    ctx_pm = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                    page_pm = ctx_pm.new_page()
                    pmc_errs, pmp_errs, pmf_reqs = [], [], []
                    _attach_error_listeners(page_pm, "/reimbursement(1440)", pmc_errs, pmp_errs, pmf_reqs)
                    resp_pm = page_pm.goto(f"{base}/reimbursement", wait_until="networkidle", timeout=25000)
                    if not resp_pm or resp_pm.status != 200:
                        failures.append(f"/reimbursement HTTP {resp_pm.status if resp_pm else 0}")
                    page_pm.wait_for_timeout(250)
                    pm_audit = page_pm.evaluate(AUDIT_JS)
                    if pm_audit["overflowX"]:
                        failures.append(f"/reimbursement 1440x900 overflow: {pm_audit['scrollWidth']} > {pm_audit['clientWidth']}")
                    if pm_audit["greenViolations"]:
                        failures.append(f"/reimbursement green violations: {pm_audit['greenViolations'][:3]}")
                    if "COVERED" not in (page_pm.locator("#pm-banner-tag").text_content() or ""):
                        failures.append("/reimbursement default SpikeLink NTAP preset did not show COVERED")
                    if page_pm.locator("#pm-code-rows tr").count() < 9:
                        failures.append(f"/reimbursement loaded fewer than 9 verified CMS codes ({page_pm.locator('#pm-code-rows tr').count()})")
                    page_pm.locator('[data-plan="fault"]').click()
                    if "CONFLICT" not in (page_pm.locator("#pm-banner-tag").text_content() or ""):
                        failures.append("/reimbursement fault preset did not trigger REIMBURSEMENT CONFLICT")
                    if pmc_errs or pmp_errs or pmf_reqs:
                        failures.append(f"/reimbursement errors: console={pmc_errs} page={pmp_errs} net={pmf_reqs}")
                    ctx_pm.close()

                    # First-Principles Course, SOTA White Paper & Conference Keynote Deck (/course, /first-principles-paper, /conference-deck)
                    for fp_route, fp_label, fp_check in [
                        ("/course", "/course(1440)", lambda pg: pg.locator(".cr-mod").count() >= 8 and pg.locator(".art-figure img").count() >= 6),
                        ("/first-principles-paper", "/first-principles-paper(1440)", lambda pg: pg.locator(".wp-fig img").count() >= 4),
                        ("/conference-deck", "/conference-deck(1440)", lambda pg: pg.locator(".slide").count() >= 16),
                        ("/encyclopedia", "/encyclopedia(1440)", lambda pg: pg.locator(".c-card").count() == 18 and pg.locator(".st-card").count() == 38),
                        # house-style pass: the step diagram and the shared-core chart are HTML now (.hp-steps, .hp-core), and the page
                        # carries its drawn figure (.hk-figure svg); its three figures each carry one evidence label
                        ("/platform", "/platform(1440)", lambda pg: pg.locator(".hp-steps .hp-step").count() == 4 and pg.locator(".hp-core .hp-seg").count() == 4 and pg.locator(".hk-figure svg").count() == 1 and pg.locator("[data-hk-label]").count() == 3 and pg.locator(".pl-card").count() >= 6),
                        ("/community", "/community(1440)", lambda pg: pg.locator("#comm-list .cm-item").count() >= 3),
                        ("/pricing", "/pricing(1440)", lambda pg: pg.locator(".tier-card").count() == 3),
                        ("/fundraising-deck", "/fundraising-deck(1440)", lambda pg: pg.locator(".slide").count() == 10),
                    ]:
                        ctx_fp = browser.new_context(viewport={"width": 1440, "height": 900}, device_scale_factor=2)
                        page_fp = ctx_fp.new_page()
                        fpc_errs, fpp_errs, fpf_reqs = [], [], []
                        _attach_error_listeners(page_fp, fp_label, fpc_errs, fpp_errs, fpf_reqs)
                        resp_fp = page_fp.goto(f"{base}{fp_route}", wait_until="networkidle", timeout=25000)
                        if not resp_fp or resp_fp.status != 200:
                            failures.append(f"{fp_route} HTTP {resp_fp.status if resp_fp else 0}")
                        page_fp.wait_for_timeout(250)
                        fp_audit = page_fp.evaluate(AUDIT_JS)
                        if fp_audit["overflowX"]:
                            failures.append(f"{fp_route} 1440x900 overflow: {fp_audit['scrollWidth']} > {fp_audit['clientWidth']}")
                        if fp_audit["greenViolations"]:
                            failures.append(f"{fp_route} green violations: {fp_audit['greenViolations'][:3]}")
                        if not fp_check(page_fp):
                            failures.append(f"{fp_route} structural/illustration assertion failed")
                        if fpc_errs or fpp_errs or fpf_reqs:
                            failures.append(f"{fp_route} errors: console={fpc_errs} page={fpp_errs} net={fpf_reqs}")
                        ctx_fp.close()
                finally:
                    browser.close()

            assert not failures, "Playwright DPR-2 / Atlas UI checks failed:\n  - " + "\n  - ".join(failures)
            return details
        finally:
            server.shutdown()
            server.server_close()
            for k, old_v in saved_env.items():
                if old_v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = old_v


def validate_clinical_trials_data(our_ids: Set[str], peer_ids: Set[str]) -> Dict[str, Any]:
    path = FACTORY_ROOT / "atlas_data" / "clinical_trials.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    errors: List[str] = []
    nct_re = re.compile(r"^NCT\d{8}$")
    allowed_stages = {"efs_ide", "pivotal", "post_approval", "clinical_validation"}
    trials = data.get("trials") or []
    if len(trials) < 20:
        errors.append(f"clinical_trials.json expected >=20 verified trials, got {len(trials)}")
    seen_ncts: Set[str] = set()
    for i, t in enumerate(trials):
        nct = str(t.get("nct_id", ""))
        if not nct_re.match(nct):
            errors.append(f"trial[{i}] invalid NCT ID: {nct!r}")
        if nct in seen_ncts:
            errors.append(f"duplicate NCT ID: {nct}")
        seen_ncts.add(nct)
        if t.get("stage") not in allowed_stages:
            errors.append(f"{nct} invalid stage: {t.get('stage')!r}")
        if t.get("modality") not in MODALITY_ENUM:
            errors.append(f"{nct} invalid modality: {t.get('modality')!r}")
        if t.get("peer_id") not in peer_ids:
            errors.append(f"{nct} unknown peer_id: {t.get('peer_id')!r}")
        for sid in t.get("maps_to_our_startups") or []:
            if sid not in our_ids:
                errors.append(f"{nct} unknown mapped startup: {sid!r}")
        for f in ("short_name", "primary_endpoint_plain", "why_it_matters_plain", "verified_readout_or_bar"):
            val = str(t.get(f, ""))
            if not val.strip():
                errors.append(f"{nct} missing {f}")
            if PLACEHOLDER_RE.search(val):
                errors.append(f"{nct}.{f} contains placeholder")
            if CLICHE_RE.search(val):
                errors.append(f"{nct}.{f} contains cliche: {CLICHE_RE.search(val).group(0)!r}")
        if not t.get("provenance"):
            errors.append(f"{nct} missing provenance")
    assert not errors, "clinical_trials.json validation failed:\n  - " + "\n  - ".join(errors)
    return data


def validate_regulatory_data(our_ids: Set[str]) -> Dict[str, Any]:
    path = FACTORY_ROOT / "atlas_data" / "regulatory_reimbursement.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    errors: List[str] = []
    pathways = data.get("pathways") or []
    codes = data.get("reimbursement_codes") or []
    profiles = data.get("startup_regulatory_profiles") or []
    if len(pathways) != 5:
        errors.append(f"expected 5 FDA pathways, got {len(pathways)}")
    if len(codes) < 8:
        errors.append(f"expected >=8 CMS reimbursement codes, got {len(codes)}")
    pw_ids = {p["id"] for p in pathways}
    prof_ids = {p["startup_id"] for p in profiles}
    if prof_ids != our_ids:
        errors.append(f"startup_regulatory_profiles mismatch: missing={our_ids - prof_ids}, extra={prof_ids - our_ids}")
    for p in profiles:
        if p.get("fda_pathway_id") not in pw_ids:
            errors.append(f"profile {p['startup_id']} unknown fda_pathway_id {p.get('fda_pathway_id')!r}")
        for f in ("nearest_fda_precedent", "hospital_roi_driver_plain", "biggest_reimbursement_bottleneck"):
            val = str(p.get(f, ""))
            if PLACEHOLDER_RE.search(val):
                errors.append(f"profile {p['startup_id']}.{f} contains placeholder")
            if CLICHE_RE.search(val):
                errors.append(f"profile {p['startup_id']}.{f} contains cliche")
        if not p.get("provenance"):
            errors.append(f"profile {p['startup_id']} missing provenance")
    assert not errors, "regulatory_reimbursement.json validation failed:\n  - " + "\n  - ".join(errors)
    return data


def validate_capital_ma_data(our_ids: Set[str], peer_ids: Set[str]) -> Dict[str, Any]:
    path = FACTORY_ROOT / "atlas_data" / "capital_ma.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    errors: List[str] = []
    comps = data.get("public_and_private_comps") or []
    acqs = data.get("strategic_acquirers") or []
    profs = data.get("startup_capital_profiles") or []
    if len(comps) < 8:
        errors.append(f"capital_ma.json expected >=8 comps, got {len(comps)}")
    if len(acqs) < 5:
        errors.append(f"capital_ma.json expected >=5 strategic acquirers, got {len(acqs)}")
    for c in comps:
        if c.get("peer_id") not in peer_ids:
            errors.append(f"comp unknown peer_id: {c.get('peer_id')!r}")
        if not c.get("provenance"):
            errors.append(f"comp {c.get('name')} missing provenance")
    prof_ids = {p["startup_id"] for p in profs}
    if prof_ids != our_ids:
        errors.append(f"startup_capital_profiles mismatch: missing={our_ids - prof_ids}")
    for p in profs:
        note = str(p.get("capital_efficiency_note_plain", ""))
        if PLACEHOLDER_RE.search(note):
            errors.append(f"capital profile {p['startup_id']} contains placeholder")
        if CLICHE_RE.search(note):
            errors.append(f"capital profile {p['startup_id']} contains cliche")
    assert not errors, "capital_ma.json validation failed:\n  - " + "\n  - ".join(errors)
    return data


def validate_supply_chain_and_static_bundle(our_ids: Set[str], peer_ids: Set[str]) -> Dict[str, Any]:
    path = FACTORY_ROOT / "atlas_data" / "supply_chain_sites.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    nodes = data.get("supply_chain_nodes") or []
    sites = data.get("clinical_trial_sites") or []
    assert len(nodes) >= 6, f"Expected >=6 supply-chain nodes, got {len(nodes)}"
    assert len(sites) >= 6, f"Expected >=6 clinical trial sites, got {len(sites)}"
    for n in nodes:
        for sid in n.get("affected_our_startups") or []:
            assert sid in our_ids, f"Supply-chain node {n['id']} unknown startup {sid}"
        assert n.get("provenance"), f"Supply-chain node {n['id']} missing provenance"
    for st in sites:
        for sid in st.get("target_our_startups") or []:
            assert sid in our_ids, f"Clinical site {st['id']} unknown startup {sid}"
        assert st.get("provenance"), f"Clinical site {st['id']} missing provenance"

    # Verify Python SDK directly
    from packages.atlas_sdk import BCIAtlasClient
    sdk = BCIAtlasClient()
    assert sdk.search("Synchron")["counts"]["startups"] >= 1
    assert sdk.get_dossier("spikelink-os") is not None
    assert sdk.compare_startups(["spikelink-os", "neuralink"])["found"] == 2
    assert sdk.check_patent_layer("electrodes_biomaterials") is not None
    assert sdk.simulate_portfolio(120)["funded_count"] >= 5
    assert len(sdk.supply_chain_bottlenecks("spikelink-os")["supply_chain_nodes"]) >= 3

    # Verify static GitHub Pages bundle under docs/
    docs_data = FACTORY_ROOT / "docs" / "atlas_data"
    docs_memos = FACTORY_ROOT / "docs" / "memos"
    for fname in ("startups.json", "patents.json", "literature.json", "clinical_trials.json", "regulatory_reimbursement.json", "capital_ma.json", "supply_chain_sites.json", "strategy_matrix.json"):
        assert (docs_data / fname).is_file(), f"Missing static GitHub Pages file: docs/atlas_data/{fname}"
    assert (docs_memos / "index.html").is_file(), "Missing docs/memos/index.html"
    for sid in our_ids | peer_ids:
        assert (docs_memos / f"{sid}.html").is_file(), f"Missing static memo docs/memos/{sid}.html"

    # Verify White Paper + 3 Master Decks + 15 Startup Decks (zero clichés, zero green)
    wp_path = FACTORY_ROOT / "docs" / "BCI_ATLAS_WHITEPAPER.html"
    decks_dir = FACTORY_ROOT / "docs" / "decks"
    pub_files = [
        wp_path,
        decks_dir / "index.html",
        decks_dir / "studio-investor-deck.html",
        decks_dir / "hospital-acquirer-deck.html",
        decks_dir / "technical-regulatory-deck.html",
        decks_dir / "real-world-hard-questions-deck.html",
    ] + [decks_dir / f"{sid}.html" for sid in sorted(our_ids)]
    for pf in pub_files:
        assert pf.is_file(), f"Missing publication HTML: {pf}"
        txt = pf.read_text(encoding="utf-8")
        assert not FORBIDDEN_GREEN_HEX_RE.search(txt), f"Forbidden green hex in {pf.name}"
        assert not CLICHE_RE.search(txt), f"Cliche in {pf.name}: {CLICHE_RE.search(txt).group(0)!r}"

    # Repo-wide zero-cliché & plain-English clarity check across ALL docs/*.html, docs/decks/*.html, docs/memos/*.html, apps/*/*.html
    gl_path = FACTORY_ROOT / "docs" / "BCI_PLAIN_GLOSSARY.html"
    assert gl_path.is_file(), "Missing docs/BCI_PLAIN_GLOSSARY.html"
    for pat in ("docs/*.html", "docs/decks/*.html", "docs/memos/*.html", "apps/*/*.html"):
        for html_file in sorted(FACTORY_ROOT.glob(pat)):
            txt = html_file.read_text(encoding="utf-8", errors="ignore")
            m = CLICHE_RE.search(txt)
            assert not m, f"Repo-wide cliché detected in {html_file.relative_to(FACTORY_ROOT)}: {m.group(0)!r}"
    return data


def validate_strategy_matrix_data(our_ids: Set[str], peer_ids: Set[str]) -> Dict[str, Any]:
    path = FACTORY_ROOT / "atlas_data" / "strategy_matrix.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    dossiers = data.get("dossiers") or []
    got_ids = {d["startup_id"] for d in dossiers}
    expected = our_ids | peer_ids
    assert got_ids == expected, f"strategy_matrix.json dossier mismatch: missing={expected - got_ids}"
    for d in dossiers:
        assert (
            d.get("patent_summary")
            and d.get("literature_summary")
            and d.get("clinical_trials_summary")
            and d.get("regulatory_summary")
            and d.get("capital_summary")
            and d.get("supply_chain_summary")
        ), f"strategy_matrix dossier {d['startup_id']} missing 7-layer sections"
    ours_with_lit = sum(
        1 for d in dossiers
        if d["cohort"] == "ours" and (d["literature_summary"]["accelerating_count"] + d["literature_summary"]["threatening_count"]) > 0
    )
    assert ours_with_lit == 15, f"Expected all 15 internal startups to have linked literature signals, got {ours_with_lit}"
    return data


def main() -> int:
    startups_data, our_ids, peer_ids = validate_startups_data()
    patents_data = validate_patents_data(our_ids, peer_ids)
    lit_data = validate_literature_data(our_ids)
    trials_data = validate_clinical_trials_data(our_ids, peer_ids)
    reg_data = validate_regulatory_data(our_ids)
    cap_data = validate_capital_ma_data(our_ids, peer_ids)
    sc_data = validate_supply_chain_and_static_bundle(our_ids, peer_ids)
    matrix_data = validate_strategy_matrix_data(our_ids, peer_ids)
    ui_details = verify_gateway_and_playwright()
    print(
        json.dumps(
            {
                "status": "PASS",
                "startups": startups_data["counts"],
                "patent_layers": len(patents_data["layers"]),
                "patent_families": sum(len(l["verified_families"]) for l in patents_data["layers"]),
                "literature_venues": len(lit_data["venues"]),
                "literature_entries": len(lit_data["entries"]),
                "clinical_trials": len(trials_data["trials"]),
                "fda_pathways": len(reg_data["pathways"]),
                "cms_billing_codes": len(reg_data["reimbursement_codes"]),
                "capital_comps": len(cap_data["public_and_private_comps"]),
                "strategic_acquirers": len(cap_data["strategic_acquirers"]),
                "supply_chain_nodes": len(sc_data["supply_chain_nodes"]),
                "clinical_trial_sites": len(sc_data["clinical_trial_sites"]),
                "strategy_dossiers": len(matrix_data["dossiers"]),
                "light_contrast": ui_details["light_1440"]["contrastRatio"],
                "dark_bg_lum": ui_details["dark_1440"]["bgLum"],
                "dark_contrast": ui_details["dark_1440"]["contrastRatio"],
            },
            indent=2,
        )
    )
    print("[PASS] 7-Layer BCI Intelligence Atlas, MCP Server, Python SDK & Static Deal-Room (Wave 4) verified E2E!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
