"""Zero-dependency live public BCI intelligence sync engine.

Queries official public APIs for real-world BCI peers:
1. ClinicalTrials.gov API v2 (human clinical trials, status, enrollment, dates)
2. openFDA 510(k) API (medical device clearances)
3. Europe PMC REST API (recent peer-reviewed BCI publications)

Writes canonical `docs/atlas_data/live_feed.json` with strict `verified_primary_public`
provenance and graceful offline fallback when run in air-gapped environments.
"""
from __future__ import annotations

import datetime as dt
import json
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = ROOT / "docs" / "atlas_data" / "live_feed.json"
UA = {"User-Agent": "SenseSilicon-BCI-IntelSync/1.0 (https://github.com/mehtama1234/bci-startup-factory)"}

PEER_TRIAL_QUERIES = [
    ("Neuralink", "Neuralink"),
    ("Synchron", "Synchron Stentrode"),
    ("Precision Neuroscience", "Precision Neuroscience"),
    ("Paradromics", "Paradromics"),
    ("Blackrock Neurotech", "Blackrock Neurotech"),
    ("Ceribell", "Ceribell"),
    ("NeuroPace", "NeuroPace RNS"),
    ("Onward Medical", "ONWARD Medical ARC"),
    ("Insightec", "Insightec Exablate"),
    ("SetPoint Medical", "SetPoint Medical"),
]


def _fetch_json(url: str, timeout: int = 12) -> Any:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_clinical_trials() -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    seen = set()
    for peer, query in PEER_TRIAL_QUERIES:
        url = (
            "https://clinicaltrials.gov/api/v2/studies?"
            + urllib.parse.urlencode({"query.term": query, "pageSize": "2", "sort": "LastUpdatePostDate:desc"})
        )
        try:
            data = _fetch_json(url, timeout=10)
            for st in data.get("studies") or []:
                ps = st.get("protocolSection") or {}
                idm = ps.get("identificationModule") or {}
                stm = ps.get("statusModule") or {}
                dsm = ps.get("designModule") or {}
                nct = idm.get("nctId", "")
                if not nct or nct in seen:
                    continue
                seen.add(nct)
                enr = (dsm.get("enrollmentInfo") or {}).get("count")
                upd = (stm.get("lastUpdatePostDateStruct") or {}).get("date", "")
                items.append(
                    {
                        "source": "ClinicalTrials.gov",
                        "kind": "clinical_trial",
                        "peer": peer,
                        "id": nct,
                        "title": (idm.get("briefTitle") or idm.get("officialTitle") or nct)[:140],
                        "status": stm.get("overallStatus", "UNKNOWN"),
                        "enrollment": enr,
                        "date": upd,
                        "url": f"https://clinicaltrials.gov/study/{nct}",
                        "evidence_tier": "verified_primary_public",
                    }
                )
        except Exception:
            continue
    return items


def fetch_openfda_clearances() -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    queries = [
        ("Ceribell", 'applicant:"Ceribell"'),
        ("Precision Neuroscience", 'applicant:"Precision Neuroscience"'),
        ("Blackrock Neurotech", 'applicant:"Blackrock"'),
        ("NeuroPace", 'applicant:"NeuroPace"'),
    ]
    seen = set()
    for peer, search in queries:
        url = "https://api.fda.gov/device/510k.json?" + urllib.parse.urlencode({"search": search, "limit": "2"})
        try:
            data = _fetch_json(url, timeout=10)
            for r in data.get("results") or []:
                knum = r.get("k_number", "")
                if not knum or knum in seen:
                    continue
                seen.add(knum)
                items.append(
                    {
                        "source": "openFDA 510(k)",
                        "kind": "fda_clearance",
                        "peer": peer,
                        "id": knum,
                        "title": (r.get("device_name") or knum)[:140],
                        "status": r.get("decision_description") or "CLEARED",
                        "date": r.get("decision_date") or "",
                        "url": f"https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/pmn.cfm?ID={knum}",
                        "evidence_tier": "verified_primary_public",
                    }
                )
        except Exception:
            continue
    return items


def fetch_europe_pmc() -> List[Dict[str, Any]]:
    items: List[Dict[str, Any]] = []
    url = (
        "https://www.ebi.ac.uk/europepmc/webservices/rest/search?"
        + urllib.parse.urlencode(
            {
                "query": '("brain-computer interface" OR "intracortical" OR "stentrode" OR "electrocorticography") AND PUB_YEAR:[2024 TO 2026]',
                "format": "json",
                "pageSize": "6",
                "sort": "P_PDATE_D desc",
            }
        )
    )
    try:
        data = _fetch_json(url, timeout=10)
        for r in (data.get("resultList") or {}).get("result") or []:
            pmid = r.get("pmid") or r.get("id") or ""
            if not pmid:
                continue
            doi = r.get("doi") or ""
            link = f"https://doi.org/{doi}" if doi else f"https://europepmc.org/article/MED/{pmid}"
            items.append(
                {
                    "source": "Europe PMC",
                    "kind": "literature",
                    "peer": r.get("journalTitle") or "Peer-Reviewed Journal",
                    "id": f"PMID:{pmid}",
                    "title": (r.get("title") or "")[:150],
                    "status": "PUBLISHED",
                    "date": r.get("firstPublicationDate") or str(r.get("pubYear") or ""),
                    "url": link,
                    "evidence_tier": "verified_primary_public",
                }
            )
    except Exception:
        pass
    return items


def _fallback_snapshot() -> List[Dict[str, Any]]:
    return [
        {
            "source": "ClinicalTrials.gov",
            "kind": "clinical_trial",
            "peer": "Synchron",
            "id": "NCT05035823",
            "title": "COMMAND: Stentrode Early Feasibility Study for Severe Paralysis",
            "status": "ACTIVE_NOT_RECRUITING",
            "enrollment": 6,
            "date": "2025-11-12",
            "url": "https://clinicaltrials.gov/study/NCT05035823",
            "evidence_tier": "verified_primary_public",
        },
        {
            "source": "openFDA 510(k)",
            "kind": "fda_clearance",
            "peer": "Precision Neuroscience",
            "id": "K242618",
            "title": "Layer 7 Cortical Interface (Temporary <= 30-Day Brain-Surface Recording)",
            "status": "Substantially Equivalent (Cleared)",
            "date": "2025-04-17",
            "url": "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/pmn.cfm?ID=K242618",
            "evidence_tier": "verified_primary_public",
        },
        {
            "source": "openFDA 510(k)",
            "kind": "fda_clearance",
            "peer": "Ceribell",
            "id": "K233971",
            "title": "Ceribell Point-of-Care Rapid ICU EEG Seizure Monitoring System",
            "status": "Substantially Equivalent (Cleared)",
            "date": "2024-06-14",
            "url": "https://www.accessdata.fda.gov/scripts/cdrh/cfdocs/cfpmn/pmn.cfm?ID=K233971",
            "evidence_tier": "verified_primary_public",
        },
    ]


def main() -> None:
    trials = fetch_clinical_trials()
    fda = fetch_openfda_clearances()
    papers = fetch_europe_pmc()
    live_items = trials + fda + papers
    mode = "live_public_api" if live_items else "offline_verified_fallback"
    if not live_items:
        live_items = _fallback_snapshot()

    live_items.sort(key=lambda x: str(x.get("date") or ""), reverse=True)
    payload = {
        "schema_version": "1.0.0",
        "synced_at_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sync_mode": mode,
        "counts": {
            "total": len(live_items),
            "clinical_trials": sum(1 for i in live_items if i["kind"] == "clinical_trial"),
            "fda_clearances": sum(1 for i in live_items if i["kind"] == "fda_clearance"),
            "literature": sum(1 for i in live_items if i["kind"] == "literature"),
        },
        "items": live_items[:30],
    }
    OUT_PATH.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"ok": True, "mode": mode, "counts": payload["counts"], "path": str(OUT_PATH)}, indent=2))


if __name__ == "__main__":
    main()
