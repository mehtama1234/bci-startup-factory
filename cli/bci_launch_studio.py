"""One-Command BCI Investor Pitch-Room Generator CLI.

Usage:
    python cli/bci_launch_studio.py --goal "Restore speech in ALS" --name "VoxForge BCI" --out-dir ./pitch_out
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import List

FACTORY_ROOT = Path(__file__).resolve().parents[1]
if str(FACTORY_ROOT) not in sys.path:
    sys.path.insert(0, str(FACTORY_ROOT))

from packages.bci_pitchroom import generate_investor_pitch_room, render_pitch_room_html


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate a complete BCI Investor Pitch-Room (HTML + JSON).")
    parser.add_argument("--goal", default="Restore high-bandwidth speech and cursor control in ALS patients")
    parser.add_argument("--name", default="VoxForge BCI")
    parser.add_argument("--rounds", type=int, default=20)
    parser.add_argument("--out-dir", default="")
    args = parser.parse_args(argv)

    room = generate_investor_pitch_room(goal_description=args.goal, proposed_name=args.name, optimizer_rounds=args.rounds)
    if args.out_dir:
        out_path = Path(args.out_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        (out_path / "pitch_room.json").write_text(json.dumps(room, indent=2), encoding="utf-8")
        (out_path / "pitch_room.html").write_text(render_pitch_room_html(room), encoding="utf-8")

    print(
        json.dumps(
            {
                "startup_name": room["startup_name"],
                "recommended_modality": room["recommended_modality"],
                "verdict": room["verdict"],
                "pitch_room_ready": room["pitch_room_ready"],
                "pitchroom_sha256": room["pitchroom_sha256"],
                "out_dir": args.out_dir or None,
            },
            indent=2,
        )
    )
    return 0 if room["pitch_room_ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
