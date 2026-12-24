"""Complete 61-Startup MCP Tool Registry for NeuroForge BCI Startup Factory."""
from __future__ import annotations

from typing import Any, Dict, List

STARTUP_MCP_CATALOG: List[Dict[str, Any]] = [
  {
    "slug": "barriersonix-bbb",
    "name": "BarrierSonix BBB \u00b7 Studio start, an untested idea",
    "kind": "hardware_studio",
    "summary": "Studio start for BarrierSonix BBB, an untested idea by NeuroForge OS: a planned cap that would listen to bubbles while sound opens the brain blood barrier.",
    "gateway_url": "/apps/barriersonix-bbb",
    "openapi_path": "apps/barriersonix-bbb/openapi.json",
    "primary_post": "/api/physics/evaluate",
    "routes": [
      "GET /api/meta",
      "POST /api/physics/evaluate",
      "POST /api/signals/qc",
      "POST /api/signals/simulate",
      "POST /api/signals/ingest",
      "POST /api/decoders/pccp",
      "GET /api/regulatory/dhf",
      "GET /api/regulatory/qsub",
      "GET /api/benchmarks/run",
      "GET /api/economics/model",
      "GET /api/ip/fto",
      "GET /api/ops/supply-chain",
      "GET /api/security/524b",
      "GET /api/org/hiring-plan",
      "GET /api/hardware/export",
      "POST /api/clinical/simulate-efs",
      "GET /api/ethics/neurorights",
      "POST /api/optimizer/run",
      "GET /api/hitl",
      "POST /api/hitl/decide"
    ]
  },
  {
    "slug": "biomerge-lab",
    "name": "BioMerge Lab",
    "kind": "hardware_studio",
    "summary": "First, lab record software that keeps a living batch in the lab until every check is in and a second person signs. The patch comes later.",
    "gateway_url": "/apps/biomerge-lab",
    "openapi_path": "apps/biomerge-lab/openapi.json",
    "primary_post": "/api/physics/evaluate",
    "routes": [
      "GET /api/meta",
      "POST /api/physics/evaluate",
      "POST /api/signals/qc",
      "POST /api/signals/simulate",
      "POST /api/signals/ingest",
      "POST /api/decoders/pccp",
      "GET /api/regulatory/dhf",
      "GET /api/regulatory/qsub",
      "GET /api/benchmarks/run",
      "GET /api/economics/model",
      "GET /api/ip/fto",
      "GET /api/ops/supply-chain",
      "GET /api/security/524b",
      "GET /api/org/hiring-plan",
      "GET /api/hardware/export",
      "POST /api/clinical/simulate-efs",
      "GET /api/ethics/neurorights",
      "POST /api/optimizer/run",
      "GET /api/hitl",
      "POST /api/hitl/decide"
    ]
  },
  {
    "slug": "cortexfilm-studio",
    "name": "CortexFilm Studio \u00b7 a planned film thin enough to follow the brain's folds \u00b7 an untested idea by NeuroForge OS",
    "kind": "hardware_studio",
    "summary": "CortexFilm Studio is a working name for an untested idea: a film thin enough to follow the brain",
    "gateway_url": "/apps/cortexfilm-studio",
    "openapi_path": "apps/cortexfilm-studio/openapi.json",
    "primary_post": "/api/physics/evaluate",
    "routes": [
      "GET /api/meta",
      "POST /api/physics/evaluate",
      "POST /api/signals/qc",
      "POST /api/signals/simulate",
      "POST /api/signals/ingest",
      "POST /api/decoders/pccp",
      "GET /api/regulatory/dhf",
      "GET /api/regulatory/qsub",
      "GET /api/benchmarks/run",
      "GET /api/economics/model",
      "GET /api/ip/fto",
      "GET /api/ops/supply-chain",
      "GET /api/security/524b",
      "GET /api/org/hiring-plan",
      "GET /api/hardware/export",
      "POST /api/clinical/simulate-efs",
      "GET /api/ethics/neurorights",
      "POST /api/optimizer/run",
      "GET /api/hitl",
      "POST /api/hitl/decide"
    ]
  },
  {
    "slug": "ide-pilot-qms",
    "name": "IDE-Pilot QMS \u00b7 studio overview: each safety requirement, threaded to its test and sign-off",
    "kind": "hardware_studio",
    "summary": "IDE-Pilot QMS is our untested idea, with a working name we made up. It is for the head of quality and regulatory work at a young brain-device company, getting ready for a first test in people.",
    "gateway_url": "/apps/ide-pilot-qms",
    "openapi_path": "apps/ide-pilot-qms/openapi.json",
    "primary_post": "/api/physics/evaluate",
    "routes": [
      "GET /api/meta",
      "POST /api/physics/evaluate",
      "POST /api/signals/qc",
      "POST /api/signals/simulate",
      "POST /api/signals/ingest",
      "POST /api/decoders/pccp",
      "GET /api/regulatory/dhf",
      "GET /api/regulatory/qsub",
      "GET /api/benchmarks/run",
      "GET /api/economics/model",
      "GET /api/ip/fto",
      "GET /api/ops/supply-chain",
      "GET /api/security/524b",
      "GET /api/org/hiring-plan",
      "GET /api/hardware/export",
      "POST /api/clinical/simulate-efs",
      "GET /api/ethics/neurorights",
      "POST /api/optimizer/run",
      "GET /api/hitl",
      "POST /api/hitl/decide"
    ]
  },
  {
    "slug": "neuroasic-forge",
    "name": "NeuroASIC Forge \u00b7 studio overview of an untested chip idea",
    "kind": "hardware_studio",
    "summary": "NeuroASIC Forge is a working name for our untested idea: one brain-recording chip design, made once for many implant makers to license. No chip exists.",
    "gateway_url": "/apps/neuroasic-forge",
    "openapi_path": "apps/neuroasic-forge/openapi.json",
    "primary_post": "/api/physics/evaluate",
    "routes": [
      "GET /api/meta",
      "POST /api/physics/evaluate",
      "POST /api/signals/qc",
      "POST /api/signals/simulate",
      "POST /api/signals/ingest",
      "POST /api/decoders/pccp",
      "GET /api/regulatory/dhf",
      "GET /api/regulatory/qsub",
      "GET /api/benchmarks/run",
      "GET /api/economics/model",
      "GET /api/ip/fto",
      "GET /api/ops/supply-chain",
      "GET /api/security/524b",
      "GET /api/org/hiring-plan",
      "GET /api/hardware/export",
      "POST /api/clinical/simulate-efs",
      "GET /api/ethics/neurorights",
      "POST /api/optimizer/run",
      "GET /api/hitl",
      "POST /api/hitl/decide"
    ]
  },
  {
    "slug": "neuroshield-rns",
    "name": "NeuroShield RNS \u00b7 Studio overview of our untested seizure-implant idea",
    "kind": "hardware_studio",
    "summary": "NeuroShield RNS is our untested idea, with a made-up working name: a skull implant that would listen for weeks, then answer a seizure with a short pulse as it starts.",
    "gateway_url": "/apps/neuroshield-rns",
    "openapi_path": "apps/neuroshield-rns/openapi.json",
    "primary_post": "/api/physics/evaluate",
    "routes": [
      "GET /api/meta",
      "POST /api/physics/evaluate",
      "POST /api/signals/qc",
      "POST /api/signals/simulate",
      "POST /api/signals/ingest",
      "POST /api/decoders/pccp",
      "GET /api/regulatory/dhf",
      "GET /api/regulatory/qsub",
      "GET /api/benchmarks/run",
      "GET /api/economics/model",
      "GET /api/ip/fto",
      "GET /api/ops/supply-chain",
      "GET /api/security/524b",
      "GET /api/org/hiring-plan",
      "GET /api/hardware/export",
      "POST /api/clinical/simulate-efs",
      "GET /api/ethics/neurorights",
      "POST /api/optimizer/run",
      "GET /api/hitl",
      "POST /api/hitl/decide"
    ]
  },
  {
    "slug": "optineuro-icu",
    "name": "OptiNeuro ICU \u00b7 an untested idea by NeuroForge OS",
    "kind": "hardware_studio",
    "summary": "Timed light through a soft cap, to watch brain oxygen at the bedside without surgery. An untested idea; nothing is built.",
    "gateway_url": "/apps/optineuro-icu",
    "openapi_path": "apps/optineuro-icu/openapi.json",
    "primary_post": "/api/physics/evaluate",
    "routes": [
      "GET /api/meta",
      "POST /api/physics/evaluate",
      "POST /api/signals/qc",
      "POST /api/signals/simulate",
      "POST /api/signals/ingest",
      "POST /api/decoders/pccp",
      "GET /api/regulatory/dhf",
      "GET /api/regulatory/qsub",
      "GET /api/benchmarks/run",
      "GET /api/economics/model",
      "GET /api/ip/fto",
      "GET /api/ops/supply-chain",
      "GET /api/security/524b",
      "GET /api/org/hiring-plan",
      "GET /api/hardware/export",
      "POST /api/clinical/simulate-efs",
      "GET /api/ethics/neurorights",
      "POST /api/optimizer/run",
      "GET /api/hitl",
      "POST /api/hitl/decide"
    ]
  },
  {
    "slug": "pulsedot-neuro",
    "name": "PulseDot Neuro \u00b7 our untested idea for a cap-powered brain implant \u00b7 workbench start",
    "kind": "hardware_studio",
    "summary": "A planned pea-sized brain implant that a cap would power through the skull, so it would need no neck wires or chest battery.",
    "gateway_url": "/apps/pulsedot-neuro",
    "openapi_path": "apps/pulsedot-neuro/openapi.json",
    "primary_post": "/api/physics/evaluate",
    "routes": [
      "GET /api/meta",
      "POST /api/physics/evaluate",
      "POST /api/signals/qc",
      "POST /api/signals/simulate",
      "POST /api/signals/ingest",
      "POST /api/decoders/pccp",
      "GET /api/regulatory/dhf",
      "GET /api/regulatory/qsub",
      "GET /api/benchmarks/run",
      "GET /api/economics/model",
      "GET /api/ip/fto",
      "GET /api/ops/supply-chain",
      "GET /api/security/524b",
      "GET /api/org/hiring-plan",
      "GET /api/hardware/export",
      "POST /api/clinical/simulate-efs",
      "GET /api/ethics/neurorights",
      "POST /api/optimizer/run",
      "GET /api/hitl",
      "POST /api/hitl/decide"
    ]
  },
  {
    "slug": "rapideeg-icu",
    "name": "RapidEEG ICU \u00b7 Studio overview of our untested bedside brainwave band \u00b7 NeuroForge OS",
    "kind": "hardware_studio",
    "summary": "RapidEEG ICU is our untested idea: a band a nurse could fit at the bedside, so a remote brain doctor could check for seizures no one can see.",
    "gateway_url": "/apps/rapideeg-icu",
    "openapi_path": "apps/rapideeg-icu/openapi.json",
    "primary_post": "/api/physics/evaluate",
    "routes": [
      "GET /api/meta",
      "POST /api/physics/evaluate",
      "POST /api/signals/qc",
      "POST /api/signals/simulate",
      "POST /api/signals/ingest",
      "POST /api/decoders/pccp",
      "GET /api/regulatory/dhf",
      "GET /api/regulatory/qsub",
      "GET /api/benchmarks/run",
      "GET /api/economics/model",
      "GET /api/ip/fto",
      "GET /api/ops/supply-chain",
      "GET /api/security/524b",
      "GET /api/org/hiring-plan",
      "GET /api/hardware/export",
      "POST /api/clinical/simulate-efs",
      "GET /api/ethics/neurorights",
      "POST /api/optimizer/run",
      "GET /api/hitl",
      "POST /api/hitl/decide"
    ]
  },
  {
    "slug": "retinapulse-clinical",
    "name": "RetinaPulse Clinical \u00b7 studio overview \u00b7 untested idea",
    "kind": "hardware_studio",
    "summary": "RetinaPulse Clinical is our untested idea: a chip under the retina, powered by light from camera glasses. This studio holds a working model of the safety software we would build first.",
    "gateway_url": "/apps/retinapulse-clinical",
    "openapi_path": "apps/retinapulse-clinical/openapi.json",
    "primary_post": "/api/physics/evaluate",
    "routes": [
      "GET /api/meta",
      "POST /api/physics/evaluate",
      "POST /api/signals/qc",
      "POST /api/signals/simulate",
      "POST /api/signals/ingest",
      "POST /api/decoders/pccp",
      "GET /api/regulatory/dhf",
      "GET /api/regulatory/qsub",
      "GET /api/benchmarks/run",
      "GET /api/economics/model",
      "GET /api/ip/fto",
      "GET /api/ops/supply-chain",
      "GET /api/security/524b",
      "GET /api/org/hiring-plan",
      "GET /api/hardware/export",
      "POST /api/clinical/simulate-efs",
      "GET /api/ethics/neurorights",
      "POST /api/optimizer/run",
      "GET /api/hitl",
      "POST /api/hitl/decide"
    ]
  },
  {
    "slug": "sonofocus-os",
    "name": "SonoFocus OS \u00b7 Our untested idea: sound aimed through the skull, corrected for each head",
    "kind": "hardware_studio",
    "summary": "It is for adults whose long-lasting pain, hand tremor or depression has not eased on drugs, and for the clinics that treat them.",
    "gateway_url": "/apps/sonofocus-os",
    "openapi_path": "apps/sonofocus-os/openapi.json",
    "primary_post": "/api/physics/evaluate",
    "routes": [
      "GET /api/meta",
      "POST /api/physics/evaluate",
      "POST /api/signals/qc",
      "POST /api/signals/simulate",
      "POST /api/signals/ingest",
      "POST /api/decoders/pccp",
      "GET /api/regulatory/dhf",
      "GET /api/regulatory/qsub",
      "GET /api/benchmarks/run",
      "GET /api/economics/model",
      "GET /api/ip/fto",
      "GET /api/ops/supply-chain",
      "GET /api/security/524b",
      "GET /api/org/hiring-plan",
      "GET /api/hardware/export",
      "POST /api/clinical/simulate-efs",
      "GET /api/ethics/neurorights",
      "POST /api/optimizer/run",
      "GET /api/hitl",
      "POST /api/hitl/decide"
    ]
  },
  {
    "slug": "spikelink-os",
    "name": "SpikeLink OS \u00b7 a typing implant plan, untested",
    "kind": "hardware_studio",
    "summary": "It would stop itself for some faults, such as running too warm. None of it is tested yet.",
    "gateway_url": "/apps/spikelink-os",
    "openapi_path": "apps/spikelink-os/openapi.json",
    "primary_post": "/api/physics/evaluate",
    "routes": [
      "GET /api/meta",
      "POST /api/physics/evaluate",
      "POST /api/signals/qc",
      "POST /api/signals/simulate",
      "POST /api/signals/ingest",
      "POST /api/decoders/pccp",
      "GET /api/regulatory/dhf",
      "GET /api/regulatory/qsub",
      "GET /api/benchmarks/run",
      "GET /api/economics/model",
      "GET /api/ip/fto",
      "GET /api/ops/supply-chain",
      "GET /api/security/524b",
      "GET /api/org/hiring-plan",
      "GET /api/hardware/export",
      "POST /api/clinical/simulate-efs",
      "GET /api/ethics/neurorights",
      "POST /api/optimizer/run",
      "GET /api/hitl",
      "POST /api/hitl/decide"
    ]
  },
  {
    "slug": "steerdbs-neuro",
    "name": "SteerDBS Neuro \u00b7 Studio front page for our untested idea",
    "kind": "hardware_studio",
    "summary": "SteerDBS Neuro is our untested idea for a deep brain stimulation lead whose clinic software would block any setting that crosses a safety line. Nothing is built.",
    "gateway_url": "/apps/steerdbs-neuro",
    "openapi_path": "apps/steerdbs-neuro/openapi.json",
    "primary_post": "/api/physics/evaluate",
    "routes": [
      "GET /api/meta",
      "POST /api/physics/evaluate",
      "POST /api/signals/qc",
      "POST /api/signals/simulate",
      "POST /api/signals/ingest",
      "POST /api/decoders/pccp",
      "GET /api/regulatory/dhf",
      "GET /api/regulatory/qsub",
      "GET /api/benchmarks/run",
      "GET /api/economics/model",
      "GET /api/ip/fto",
      "GET /api/ops/supply-chain",
      "GET /api/security/524b",
      "GET /api/org/hiring-plan",
      "GET /api/hardware/export",
      "POST /api/clinical/simulate-efs",
      "GET /api/ethics/neurorights",
      "POST /api/optimizer/run",
      "GET /api/hitl",
      "POST /api/hitl/decide"
    ]
  },
  {
    "slug": "vaguspulse-bio",
    "name": "VagusPulse Bio \u00b7 Studio overview of our untested nerve implant idea",
    "kind": "hardware_studio",
    "summary": "Studio overview for VagusPulse Bio, our untested idea for a neck implant that would pulse the vagus nerve and listen to its reply before each dose.",
    "gateway_url": "/apps/vaguspulse-bio",
    "openapi_path": "apps/vaguspulse-bio/openapi.json",
    "primary_post": "/api/physics/evaluate",
    "routes": [
      "GET /api/meta",
      "POST /api/physics/evaluate",
      "POST /api/signals/qc",
      "POST /api/signals/simulate",
      "POST /api/signals/ingest",
      "POST /api/decoders/pccp",
      "GET /api/regulatory/dhf",
      "GET /api/regulatory/qsub",
      "GET /api/benchmarks/run",
      "GET /api/economics/model",
      "GET /api/ip/fto",
      "GET /api/ops/supply-chain",
      "GET /api/security/524b",
      "GET /api/org/hiring-plan",
      "GET /api/hardware/export",
      "POST /api/clinical/simulate-efs",
      "GET /api/ethics/neurorights",
      "POST /api/optimizer/run",
      "GET /api/hitl",
      "POST /api/hitl/decide"
    ]
  },
  {
    "slug": "venolink-stent",
    "name": "VenoLink Stent-16 \u00b7 Our untested brain vein implant idea",
    "kind": "hardware_studio",
    "summary": "VenoLink Stent-16 is our untested idea for a brain implant placed through a vein, with no skull opening planned for the stent. Nothing is built or tested.",
    "gateway_url": "/apps/venolink-stent",
    "openapi_path": "apps/venolink-stent/openapi.json",
    "primary_post": "/api/physics/evaluate",
    "routes": [
      "GET /api/meta",
      "POST /api/physics/evaluate",
      "POST /api/signals/qc",
      "POST /api/signals/simulate",
      "POST /api/signals/ingest",
      "POST /api/decoders/pccp",
      "GET /api/regulatory/dhf",
      "GET /api/regulatory/qsub",
      "GET /api/benchmarks/run",
      "GET /api/economics/model",
      "GET /api/ip/fto",
      "GET /api/ops/supply-chain",
      "GET /api/security/524b",
      "GET /api/org/hiring-plan",
      "GET /api/hardware/export",
      "POST /api/clinical/simulate-efs",
      "GET /api/ethics/neurorights",
      "POST /api/optimizer/run",
      "GET /api/hitl",
      "POST /api/hitl/decide"
    ]
  },
  {
    "slug": "fleet-hub",
    "name": "NeuroForge Holdings \u00b7 20-Startup Production Neurotech SaaS Command Center",
    "kind": "product",
    "summary": "Zero-PyPI-dependency, multi-tenant, Stripe-ready neurotech SaaS fleet (40 core startups + 5 new 2026 SignalForge-generated pain-point ventures) with PBKDF2/JWT/X-API-Key auth, 21 CFR Part 11 SHA-256 receipts, PDF 1.4 &am",
    "gateway_url": "/p/fleet-hub/",
    "openapi_path": "products/fleet-hub/openapi.json",
    "primary_post": "/api/fleet/simulate-arr",
    "routes": [
      "GET /api/fleet/catalog",
      "GET /api/fleet/ops-audit",
      "POST /api/fleet/simulate-arr"
    ]
  },
  {
    "slug": "neurobaro-cardio",
    "name": "NeuroBaro Cardio: the dip gauge and settings check (prototype)",
    "kind": "product",
    "summary": "For engineering teams building blood pressure and vagus nerve stimulators. Type the expected dips for your planned settings. This untested prototype checks them against simple built-in rules. It does not use patient data",
    "gateway_url": "/p/neurobaro-cardio/",
    "openapi_path": "products/neurobaro-cardio/openapi.json",
    "primary_post": "/api/baro/verify",
    "routes": [
      "POST /api/baro/verify"
    ]
  },
  {
    "slug": "neurobio-autonomic",
    "name": "NeuroBio Autonomic \u00b7 Check both sides of a nerve-stimulation implant design (prototype)",
    "kind": "product",
    "summary": "For engineers at early bioelectronic medicine startups. They build implants that treat illness with small electric pulses to nerves.",
    "gateway_url": "/p/neurobio-autonomic/",
    "openapi_path": "products/neurobio-autonomic/openapi.json",
    "primary_post": "/api/autonomic/verify",
    "routes": [
      "POST /api/autonomic/verify"
    ]
  },
  {
    "slug": "neuroboardroom-vc",
    "name": "NeuroBoardroom (prototype) \u00b7 Will the cash outlast the next FDA step? A runway check for BCI startups",
    "kind": "product",
    "summary": "Type six numbers and see the month your cash runs out, set against your next FDA step, plus four warning checks.",
    "gateway_url": "/p/neuroboardroom-vc/",
    "openapi_path": "products/neuroboardroom-vc/openapi.json",
    "primary_post": "/api/boardroom/memo",
    "routes": [
      "POST /api/boardroom/memo"
    ]
  },
  {
    "slug": "neurocaregiver-ops",
    "name": "NeuroCaregiver Ops \u00b7 Weekly check screen (software prototype)",
    "kind": "product",
    "summary": "For teams running home studies of BCIs (brain-computer interfaces, devices that read brain signals). Paste a made-up week of tasks. We tell you whether 85% or more were done.",
    "gateway_url": "/p/neurocaregiver-ops/",
    "openapi_path": "products/neurocaregiver-ops/openapi.json",
    "primary_post": "/api/neurocaregiver-ops/verify",
    "routes": [
      "POST /api/neurocaregiver-ops/verify"
    ]
  },
  {
    "slug": "neurochem-ecap",
    "name": "NeuroChem Safety Check (prototype) \u00b7 screen one probe that senses dopamine and shines light",
    "kind": "product",
    "summary": "For early brain-implant research teams. Type four numbers and watch the room left before each limit. Then run the check for a pass or hold.",
    "gateway_url": "/p/neurochem-ecap/",
    "openapi_path": "products/neurochem-ecap/openapi.json",
    "primary_post": "/api/neurochem/verify",
    "routes": [
      "POST /api/neurochem/verify"
    ]
  },
  {
    "slug": "neurocochlear-hear",
    "name": "NeuroCochlear Hear \u00b7 Design check against limits we set (prototype)",
    "kind": "product",
    "summary": "For engineers designing a cochlear implant (an inner-ear hearing implant) or a skin-pad stimulator (for migraine or ADHD, attention deficit hyperactivity disorder).",
    "gateway_url": "/p/neurocochlear-hear/",
    "openapi_path": "products/neurocochlear-hear/openapi.json",
    "primary_post": "/api/cochlear/verify",
    "routes": [
      "POST /api/cochlear/verify"
    ]
  },
  {
    "slug": "neurodata-coop",
    "name": "NeuroData Co-Op \u00b7 consent check (software prototype)",
    "kind": "product",
    "summary": "Paste a consent log. If any row says fail, error, rejected or denied, the whole list goes on hold. A blank or unknown word, such as withdrawn, is marked &ldquo;check needed&rdquo;.",
    "gateway_url": "/p/neurodata-coop/",
    "openapi_path": "products/neurodata-coop/openapi.json",
    "primary_post": "/api/neurodata-coop/verify",
    "routes": [
      "POST /api/neurodata-coop/verify"
    ]
  },
  {
    "slug": "neurodecoder-cloud",
    "name": "NeuroDecoder Cloud (prototype): check a brain-computer interface decoder's trial log",
    "kind": "product",
    "summary": "For research teams who build decoders for a brain-computer interface (BCI). A decoder is software that turns brain signals into cursor moves or words. Paste a trial log. The check reads its slow end and gives pass or hol",
    "gateway_url": "/p/neurodecoder-cloud/",
    "openapi_path": "products/neurodecoder-cloud/openapi.json",
    "primary_post": "/api/decoder/benchmark",
    "routes": [
      "POST /api/decoder/benchmark",
      "POST /api/decoder/upload-eval",
      "GET /api/decoder/history",
      "GET /api/decoder/export-card",
      "GET /api/decoder/export.pdf",
      "GET /api/decoder/export.zip"
    ]
  },
  {
    "slug": "neurodrug-bbb",
    "name": "NeuroDrug BBB (prototype) \u00b7 Check a planned ultrasound brain drug-delivery session",
    "kind": "product",
    "summary": "The first user is not chosen yet. This screen is written for one candidate: a trial coordinator or research nurse checking a focused-ultrasound plan before the session. You use the reading from a short low-power trial ru",
    "gateway_url": "/p/neurodrug-bbb/",
    "openapi_path": "products/neurodrug-bbb/openapi.json",
    "primary_post": "/api/bbb/verify",
    "routes": [
      "POST /api/bbb/verify"
    ]
  },
  {
    "slug": "neuroecap-spine",
    "name": "NeuroECAP Spine \u00b7 Prototype check: is the sensor ready in time to hear the nerve's reply?",
    "kind": "product",
    "summary": "A prototype checker for engineers and regulatory staff building implanted spine and bladder stimulators. Type a device label and three test numbers, then see if they pass.",
    "gateway_url": "/p/neuroecap-spine/",
    "openapi_path": "products/neuroecap-spine/openapi.json",
    "primary_post": "/api/ecap/verify",
    "routes": [
      "POST /api/ecap/verify"
    ]
  },
  {
    "slug": "neuroethics-shield",
    "name": "Neuroethics Shield (prototype): hold a brain-implant company's patient policy to our lines",
    "kind": "product",
    "summary": "Check your answers about a brain-implant company's patient data and patient-care policy against a short list of our own privacy and safety rules. It is for privacy and ethics leads.",
    "gateway_url": "/p/neuroethics-shield/",
    "openapi_path": "products/neuroethics-shield/openapi.json",
    "primary_post": "/api/ethics/audit",
    "routes": [
      "POST /api/ethics/audit",
      "POST /api/ethics/upload-policy",
      "GET /api/ethics/export.pdf",
      "GET /api/ethics/export.zip"
    ]
  },
  {
    "slug": "neuroexit-ip",
    "name": "NeuroExit (prototype) \u00b7 The year ruler: days left to file a US patent after a public showing",
    "kind": "product",
    "summary": "For founders of brain-computer interface (BCI) startups getting ready to file a patent or talk to buyers. Pick the date you first showed the work in public. The ruler counts the days.",
    "gateway_url": "/p/neuroexit-ip/",
    "openapi_path": "products/neuroexit-ip/openapi.json",
    "primary_post": "/api/exit/audit",
    "routes": [
      "POST /api/exit/audit"
    ]
  },
  {
    "slug": "neuroexplant-chain",
    "name": "NeuroSterile Explant Check (prototype)",
    "kind": "product",
    "summary": "For quality teams at brain-implant makers. Paste the log of every handling step. Any step marked fail, failed, error, rejected or denied puts the whole log on hold.",
    "gateway_url": "/p/neuroexplant-chain/",
    "openapi_path": "products/neuroexplant-chain/openapi.json",
    "primary_post": "/api/neuroexplant-chain/verify",
    "routes": [
      "POST /api/neuroexplant-chain/verify"
    ]
  },
  {
    "slug": "neurofab-yield",
    "name": "NeuroFab Yield (prototype): check one wafer's die test results",
    "kind": "product",
    "summary": "Load one wafer's chip test table. The server counts the dies that pass and sets that share against a 70% floor.",
    "gateway_url": "/p/neurofab-yield/",
    "openapi_path": "products/neurofab-yield/openapi.json",
    "primary_post": "/api/fab/release",
    "routes": [
      "POST /api/fab/release",
      "POST /api/fab/upload-wafermap",
      "GET /api/fab/export.pdf",
      "GET /api/fab/export.zip"
    ]
  },
  {
    "slug": "neurofederate-data",
    "name": "NeuroFederate (prototype): practise a shared brain-data study without moving raw data",
    "kind": "product",
    "summary": "For research teams that record brain signals at several hospitals. It simulates one shared model learning across sites while each site keeps its raw data.",
    "gateway_url": "/p/neurofederate-data/",
    "openapi_path": "products/neurofederate-data/openapi.json",
    "primary_post": "/api/federate/run",
    "routes": [
      "POST /api/federate/run"
    ]
  },
  {
    "slug": "neuroforensics-capa",
    "name": "NeuroForensics CAPA (prototype) \u00b7 the lab file and the field file of a returned brain implant, read as one case",
    "kind": "product",
    "summary": "For quality and regulatory staff at brain-computer interface (BCI) implant makers. Enter the lab file's test numbers for a removed implant and the field file's problem seen in patients. You get a plain answer with next s",
    "gateway_url": "/p/neuroforensics-capa/",
    "openapi_path": "products/neuroforensics-capa/openapi.json",
    "primary_post": "/api/forensics/audit",
    "routes": [
      "POST /api/forensics/audit"
    ]
  },
  {
    "slug": "neurohdtcs-fem",
    "name": "NeuroHD-tDCS FEM \u00b7 Plan check: does the field land in its window? (prototype)",
    "kind": "product",
    "summary": "For research teams who plan HD-tDCS sessions. HD-tDCS means high-definition transcranial direct current stimulation: weak current through many small scalp electrodes.",
    "gateway_url": "/p/neurohdtcs-fem/",
    "openapi_path": "products/neurohdtcs-fem/openapi.json",
    "primary_post": "/api/hdtcs/verify",
    "routes": [
      "POST /api/hdtcs/verify"
    ]
  },
  {
    "slug": "neuroicu-critical",
    "name": "NeuroICU Care Desk (prototype): the stopwatch board for a quick brain-wave (EEG) kit",
    "kind": "product",
    "summary": "For hospital ICU (intensive care unit) teams and home care teams judging a quick EEG (brain-wave recording) kit. Use it before a trial to see which places need testing first.",
    "gateway_url": "/p/neuroicu-critical/",
    "openapi_path": "products/neuroicu-critical/openapi.json",
    "primary_post": "/api/care/audit",
    "routes": [
      "POST /api/care/audit"
    ]
  },
  {
    "slug": "neuroinsure-risk",
    "name": "NeuroInsure Risk Desk (prototype)",
    "kind": "product",
    "summary": "Paste the implant's bench-test log: lab tests run on the device before it goes into people. You see whether at least 90% of rows passed.",
    "gateway_url": "/p/neuroinsure-risk/",
    "openapi_path": "products/neuroinsure-risk/openapi.json",
    "primary_post": "/api/neuroinsure-risk/verify",
    "routes": [
      "POST /api/neuroinsure-risk/verify"
    ]
  },
  {
    "slug": "neuromicro-robot",
    "name": "NeuroMicro (prototype) \u00b7 Two lanes, one gate: check a micro-robot plan and a DBS lead setting against guessed limits",
    "kind": "product",
    "summary": "For engineers who design tiny magnetic robots for the brain, or directional DBS (deep brain stimulation) leads. A lead is a thin wire placed in the brain to deliver current. Name your run, set four numbers, and see wheth",
    "gateway_url": "/p/neuromicro-robot/",
    "openapi_path": "products/neuromicro-robot/openapi.json",
    "primary_post": "/api/micro/verify",
    "routes": [
      "POST /api/micro/verify"
    ]
  },
  {
    "slug": "neuroos-interop",
    "name": "NeuroOS Interop (prototype): the millisecond ruler for a BCI bridge's timing",
    "kind": "product",
    "summary": "A bridge is the software that turns decoded brain signals into mouse or switch input on iOS, macOS, Windows or a headset. Type two numbers you measured; read pass or hold.",
    "gateway_url": "/p/neuroos-interop/",
    "openapi_path": "products/neuroos-interop/openapi.json",
    "primary_post": "/api/interop/certify",
    "routes": [
      "POST /api/interop/certify"
    ]
  },
  {
    "slug": "neuroredteam-sec",
    "name": "NeuroRedTeam Security Desk: the attack wall (prototype, 8 fixed attacks on the NeuroForge OS safety checks)",
    "kind": "product",
    "summary": "Answer 3 yes/no questions, then press one button to run the 8 fixed attacks against the NeuroForge OS safety checks, not your device. You get the attack results and a checklist of gaps.",
    "gateway_url": "/p/neuroredteam-sec/",
    "openapi_path": "products/neuroredteam-sec/openapi.json",
    "primary_post": "/api/redteam/run",
    "routes": [
      "POST /api/redteam/run"
    ]
  },
  {
    "slug": "neuroreg-copilot",
    "name": "NeuroReg Copilot (prototype) \u00b7 A first look at an implant's software parts list, one line at a time",
    "kind": "product",
    "summary": "For regulatory and quality staff at implant companies. The FDA (US Food and Drug Administration) asks device makers for a full software parts list and a plan for known flaws. Source not checked here. This prototype gives",
    "gateway_url": "/p/neuroreg-copilot/",
    "openapi_path": "products/neuroreg-copilot/openapi.json",
    "primary_post": "/api/audit/bundle",
    "routes": [
      "POST /api/audit/bundle",
      "POST /api/audit/upload-sbom",
      "GET /api/audit/export.pdf",
      "GET /api/audit/export.zip"
    ]
  },
  {
    "slug": "neurorehab-mobility",
    "name": "NeuroRehab &amp; Mobility OS (prototype): the timing bench for a rehab device design",
    "kind": "product",
    "summary": "Prototype tool. Race a brain-controlled rehab or wheelchair design",
    "gateway_url": "/p/neurorehab-mobility/",
    "openapi_path": "products/neurorehab-mobility/openapi.json",
    "primary_post": "/api/rehab/evaluate",
    "routes": [
      "POST /api/rehab/evaluate"
    ]
  },
  {
    "slug": "neuroreimburse-pro",
    "name": "NeuroReimburse (prototype): check a batch of insurance claims for a brain-device procedure",
    "kind": "product",
    "summary": "Paste or upload your claims list. In one click you see how many claims insurers denied and how much they paid. It also roughly checks whether the standard payment plus add-on is at least $5,000 (an example threshold) abo",
    "gateway_url": "/p/neuroreimburse-pro/",
    "openapi_path": "products/neuroreimburse-pro/openapi.json",
    "primary_post": "/api/reimburse/model",
    "routes": [
      "POST /api/reimburse/model",
      "POST /api/reimburse/upload-claims",
      "GET /api/reimburse/export.pdf",
      "GET /api/reimburse/export.zip"
    ]
  },
  {
    "slug": "neurosafety-bench",
    "name": "NeuroSafety Bench (prototype): four peaks from an implant bench log, held against four limit lines",
    "kind": "product",
    "summary": "For implant hardware engineers and regulatory staff. Paste a bench log. See each peak against its limit line, and whether the run is a pass or a hold.",
    "gateway_url": "/p/neurosafety-bench/",
    "openapi_path": "products/neurosafety-bench/openapi.json",
    "primary_post": "/api/safety/verify",
    "routes": [
      "POST /api/safety/verify",
      "POST /api/safety/upload-benchlog",
      "GET /api/safety/export.pdf",
      "GET /api/safety/export.zip"
    ]
  },
  {
    "slug": "neuroscale-bench",
    "name": "NeuroScale Bench (prototype): the readiness check and trade-off board for an animal-study implant design",
    "kind": "product",
    "summary": "For engineers who test brain implants in sheep, pigs or monkeys. Enter your study and implant. You get a plain list of what passes and what to fix.",
    "gateway_url": "/p/neuroscale-bench/",
    "openapi_path": "products/neuroscale-bench/openapi.json",
    "primary_post": "/api/scale/codesign",
    "routes": [
      "POST /api/scale/codesign"
    ]
  },
  {
    "slug": "neuroseizure-guard",
    "name": "NeuroSeizure Guard \u00b7 Prototype timing check for epilepsy and stroke-rehab implants",
    "kind": "product",
    "summary": "For device engineers. Check a brain implant meant to cut down seizures, a nerve stimulator for stroke rehab used with a powered hand brace, or both.",
    "gateway_url": "/p/neuroseizure-guard/",
    "openapi_path": "products/neuroseizure-guard/openapi.json",
    "primary_post": "/api/seizure/verify",
    "routes": [
      "POST /api/seizure/verify"
    ]
  },
  {
    "slug": "neurosleep-dream",
    "name": "NeuroSleep \u00b7 Stimulator check: two bars (prototype)",
    "kind": "product",
    "summary": "For engineers at sleep device companies. Type your before and after numbers. The number with the stimulator on must pass under two bars: half the before number, and 20 an hour.",
    "gateway_url": "/p/neurosleep-dream/",
    "openapi_path": "products/neurosleep-dream/openapi.json",
    "primary_post": "/api/sleep/verify",
    "routes": [
      "POST /api/sleep/verify"
    ]
  },
  {
    "slug": "neurosonic-noninvasive",
    "name": "NeuroSonic limit check (prototype): six design numbers, three devices outside the head, one gate",
    "kind": "product",
    "summary": "Three devices that work from outside the head: sound through the skull, a sensor helmet and deep-sleep sound cues. Two numbers each. Drag a number to see where it sits.",
    "gateway_url": "/p/neurosonic-noninvasive/",
    "openapi_path": "products/neurosonic-noninvasive/openapi.json",
    "primary_post": "/api/noninvasive/verify",
    "routes": [
      "POST /api/noninvasive/verify"
    ]
  },
  {
    "slug": "neurospike-edge",
    "name": "NeuroSpike Edge (prototype): check if your probe's channel count fits on an implant chip, a wearable AI chip or a bedside computer",
    "kind": "product",
    "summary": "Enter your probe and pick a chip. You get a rough estimate of whether the chip has enough memory, speed and power.",
    "gateway_url": "/p/neurospike-edge/",
    "openapi_path": "products/neurospike-edge/openapi.json",
    "primary_post": "/api/edge/compile",
    "routes": [
      "POST /api/edge/compile"
    ]
  },
  {
    "slug": "neurosterile-hil",
    "name": "NeuroSterile Bench (prototype) \u00b7 Shelf months and battery years for an implant",
    "kind": "product",
    "summary": "For quality teams building brain and nerve implants. A quick on-screen estimate (a desk check) of packaging shelf life and battery wear over 1 to 15 years, before you book lab tests.",
    "gateway_url": "/p/neurosterile-hil/",
    "openapi_path": "products/neurosterile-hil/openapi.json",
    "primary_post": "/api/sterile/verify",
    "routes": [
      "POST /api/sterile/verify"
    ]
  },
  {
    "slug": "neurostim-closedloop",
    "name": "NeuroStim Closed-Loop: hold one stimulator design up to three therapy checks (prototype)",
    "kind": "product",
    "summary": "Prototype for learning only. Not cleared by the FDA. Not for patient care.",
    "gateway_url": "/p/neurostim-closedloop/",
    "openapi_path": "products/neurostim-closedloop/openapi.json",
    "primary_post": "/api/stim/audit",
    "routes": [
      "POST /api/stim/audit"
    ]
  },
  {
    "slug": "neurosurgical-sim",
    "name": "Neurosurgical Sim: room to the limit and the go-or-hold check (prototype)",
    "kind": "product",
    "summary": "For neurosurgery research teams who use a robot to place brain implants, after early cadaver practice and before a formal cadaver lab.",
    "gateway_url": "/p/neurosurgical-sim/",
    "openapi_path": "products/neurosurgical-sim/openapi.json",
    "primary_post": "/api/surgical/rehearse",
    "routes": [
      "POST /api/surgical/rehearse"
    ]
  },
  {
    "slug": "neurotms-clinic",
    "name": "NeuroTMS Clinic (prototype): check one TMS and home tDCS plan against its limits",
    "kind": "product",
    "summary": "For clinic teams who plan brain stimulation, when a patient has clinic TMS sessions and may also use a home tDCS device. Type a name and three numbers. The answer is Ready, inside these untested limits, or Stop, with eac",
    "gateway_url": "/p/neurotms-clinic/",
    "openapi_path": "products/neurotms-clinic/openapi.json",
    "primary_post": "/api/tms/verify",
    "routes": [
      "POST /api/tms/verify",
      "POST /api/tms/export"
    ]
  },
  {
    "slug": "neurotrial-ops",
    "name": "NeuroTrial Ops: check a brain-implant trial screening list against its target month (prototype)",
    "kind": "product",
    "summary": "For teams who run brain-implant trials at several hospitals. Give it a screening list. It forecasts the month your qualified people would all be enrolled, gives pass-or-hold checks and writes a report. For an uploaded li",
    "gateway_url": "/p/neurotrial-ops/",
    "openapi_path": "products/neurotrial-ops/openapi.json",
    "primary_post": "/api/trial/orchestrate",
    "routes": [
      "POST /api/trial/orchestrate",
      "POST /api/trial/upload-cohort",
      "GET /api/trial/export.pdf",
      "GET /api/trial/export.zip"
    ]
  },
  {
    "slug": "neurotwin-arena",
    "name": "NeuroTwin Arena (prototype): one made-up patient group, seven brain-device types, side by side",
    "kind": "product",
    "summary": "For BCI (brain-computer interface) research teams. It estimates how many made-up patients stay free of serious device problems, and how well the signal holds up.",
    "gateway_url": "/p/neurotwin-arena/",
    "openapi_path": "products/neurotwin-arena/openapi.json",
    "primary_post": "/api/twin/simulate",
    "routes": [
      "POST /api/twin/simulate"
    ]
  },
  {
    "slug": "neurovac-diligence",
    "name": "NeuroVAC Diligence Desk (prototype): the runway ruler and first-pass checks for brain-device startups",
    "kind": "product",
    "summary": "A quick first-pass check of a brain-device startup's ownership and cash, for investors and hospital buyers.",
    "gateway_url": "/p/neurovac-diligence/",
    "openapi_path": "products/neurovac-diligence/openapi.json",
    "primary_post": "/api/diligence/evaluate",
    "routes": [
      "POST /api/diligence/evaluate",
      "POST /api/diligence/upload-dataroom",
      "GET /api/diligence/export.pdf",
      "GET /api/diligence/export.zip"
    ]
  },
  {
    "slug": "neurovbc-outcomes",
    "name": "NeuroVBC Outcomes \u00b7 check screen (prototype)",
    "kind": "product",
    "summary": "Paste rows of milestone checks, each with a status, and see whether at least 85% passed. Use made-up rows only, never real patient records.",
    "gateway_url": "/p/neurovbc-outcomes/",
    "openapi_path": "products/neurovbc-outcomes/openapi.json",
    "primary_post": "/api/neurovbc-outcomes/verify",
    "routes": [
      "POST /api/neurovbc-outcomes/verify"
    ]
  },
  {
    "slug": "neurovision-sensory",
    "name": "NeuroVision Sensory \u00b7 Three senses, one verdict: a limit check for implant settings (prototype)",
    "kind": "product",
    "summary": "For teams designing brain implants that restore sight, touch or hearing. Type a few settings and see, in plain words, which ones go past a limit, and in which sense.",
    "gateway_url": "/p/neurovision-sensory/",
    "openapi_path": "products/neurovision-sensory/openapi.json",
    "primary_post": "/api/sensory/verify",
    "routes": [
      "POST /api/sensory/verify"
    ]
  },
  {
    "slug": "neurowear-wetware",
    "name": "NeuroWear Lab Check \u00b7 Prototype desk check for wristbands, light probes and organoid chips",
    "kind": "product",
    "summary": "For teams building muscle-signal wristbands, implanted light probes, or brain organoid chips. Type your bench numbers and watch each one against its line.",
    "gateway_url": "/p/neurowear-wetware/",
    "openapi_path": "products/neurowear-wetware/openapi.json",
    "primary_post": "/api/frontier/verify",
    "routes": [
      "POST /api/frontier/verify"
    ]
  },
  {
    "slug": "neurowellness-claims",
    "name": "NeuroWellness Claims Check (prototype): screen wearable ad copy for medical-sounding words",
    "kind": "product",
    "summary": "For makers of consumer brain and muscle-sensing wearables, such as EEG headbands (brain-wave sensors) and sEMG wristbands (muscle-signal sensors).",
    "gateway_url": "/p/neurowellness-claims/",
    "openapi_path": "products/neurowellness-claims/openapi.json",
    "primary_post": "/api/wellness/audit",
    "routes": [
      "POST /api/wellness/audit"
    ]
  },
  {
    "slug": "neuroxr-rehab",
    "name": "NeuroXR Rehab (prototype): check a speech board's blink rate and a VR room's lag",
    "kind": "product",
    "summary": "Prototype tool. Check an AR speech board",
    "gateway_url": "/p/neuroxr-rehab/",
    "openapi_path": "products/neuroxr-rehab/openapi.json",
    "primary_post": "/api/xr/verify",
    "routes": [
      "POST /api/xr/verify"
    ]
  },
  {
    "slug": "signalqc-cloud",
    "name": "SignalQC Cloud (prototype) \u00b7 Find the flat or overloaded channel in an EEG recording",
    "kind": "product",
    "summary": "For research labs that record EEG (electrical brain activity) and want a quick quality check before analysis. Upload a file and see which channels look flat or overloaded (and, for EDF files, mains hum).",
    "gateway_url": "/p/signalqc-cloud/",
    "openapi_path": "products/signalqc-cloud/openapi.json",
    "primary_post": "/api/qc/analyze",
    "routes": [
      "POST /api/qc/analyze",
      "POST /api/qc/upload-recording",
      "GET /api/qc/export.pdf",
      "GET /api/qc/export.zip"
    ]
  },
  {
    "slug": "venolink-clinical-suite",
    "name": "VenoLink Clinical Suite (prototype): a vein fit check for a planned brain-signal stent, segment by segment",
    "kind": "product",
    "summary": "Holds each vein segment up against size limits we set ourselves for a planned brain-signal stent. It is for device engineers and clinical researchers. This is an untested prototype.",
    "gateway_url": "/p/venolink-clinical-suite/",
    "openapi_path": "products/venolink-clinical-suite/openapi.json",
    "primary_post": "/api/venolink/verify",
    "routes": [
      "POST /api/venolink/verify",
      "POST /api/venolink/upload-vessels",
      "GET /api/venolink/export.pdf",
      "GET /api/venolink/export.zip"
    ]
  }
]

def list_all_61_mcp_tools() -> List[Dict[str, Any]]:
    """Return MCP tool definitions for every one of the 61 startups."""
    tools: List[Dict[str, Any]] = []
    for item in STARTUP_MCP_CATALOG:
        slug = item["slug"]
        tool_name = f"bci_{slug.replace('-', '_')}_check"
        tools.append({
            "name": tool_name,
            "description": f"{item['name']}: {item['summary']}",
            "startup_slug": slug,
            "kind": item["kind"],
            "gateway_url": item["gateway_url"],
            "primary_post": item["primary_post"],
            "inputSchema": {
                "type": "object",
                "additionalProperties": True,
                "description": f"JSON payload for POST {item['primary_post']} (see {item['openapi_path']}).",
            },
        })
    return tools
