"""Unified Science Kernel Bridge wrapping SDL-OS v96.0 primitives, RDKit/SciPy, AgentGate & SessionPackets."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
import weakref
from contextlib import contextmanager
from fractions import Fraction
from pathlib import Path
from typing import Any, Callable, Iterator, Optional

from .calculators import (
    analyze_smiles_rdkit,
    evaluate_plate_csv,
    evaluate_plate_zprime,
    fit_ic50_curve,
    resolve_ai_for_sciences_root,
)
from .jobs import AsyncScienceJobRunner, GpuRunnerClient
from .reports import (
    build_rocrate_zip,
    create_session_packet,
    render_archival_report_html,
    run_one_byte_tamper_check,
    verify_rocrate_bytes_offline,
)

_ENV_LOCK = threading.Lock()


@contextmanager
def _isolated_local_sqlite_env() -> Iterator[None]:
    """Prevent host SDL_DATABASE_URL / SDL_FRONTIER_LEDGER_DB from diverting local SQLite stores."""
    with _ENV_LOCK:
        saved_url = os.environ.pop("SDL_DATABASE_URL", None)
        saved_ledger = os.environ.pop("SDL_FRONTIER_LEDGER_DB", None)
        try:
            yield
        finally:
            if saved_url is not None:
                os.environ["SDL_DATABASE_URL"] = saved_url
            else:
                os.environ.pop("SDL_DATABASE_URL", None)
            if saved_ledger is not None:
                os.environ["SDL_FRONTIER_LEDGER_DB"] = saved_ledger
            else:
                os.environ.pop("SDL_FRONTIER_LEDGER_DB", None)


class ScienceKernelBridge:
    """In-process + optional HTTP-proxy bridge to SDL-OS v96.0 primitives and RDKit/SciPy calculators."""

    def __init__(
        self,
        slug: str,
        db_path: Optional[str | Path] = None,
        sdl_base_url: Optional[str] = None,
        require_remote: bool = False,
        sdl_repo_root: Optional[str | Path] = None,
    ) -> None:
        self.slug = str(slug or "science").strip() or "science"
        self.sdl_repo_root = resolve_ai_for_sciences_root(sdl_repo_root)
        raw_url = sdl_base_url if sdl_base_url is not None else os.environ.get("SDL_API_BASE_URL", "")
        self.sdl_base_url: Optional[str] = str(raw_url).strip().rstrip("/") or None
        self.require_remote = bool(require_remote)

        self._temp_dir_path: Optional[Path] = None
        self._finalizer: Optional[weakref.finalize] = None
        self.sdl_db_path = self._resolve_sdl_db_path(self.slug, db_path)

        self._compute_mesh: Any = None
        self._research_loop: Any = None
        self._physical_bridge: Any = None
        self._agent_gate: Any = None
        self._session_packets: Any = None
        self._store_lock = threading.Lock()

    def _resolve_sdl_db_path(self, slug: str, db_path: Optional[str | Path]) -> Path:
        if db_path is None or str(db_path).strip() in ("", ":memory:"):
            tmpdir = tempfile.mkdtemp(prefix=f"sf_sdl_{slug}_")
            self._temp_dir_path = Path(tmpdir)
            self._finalizer = weakref.finalize(self, shutil.rmtree, tmpdir, ignore_errors=True)
            return self._temp_dir_path / f"{slug}_sdl.sqlite"
        resolved = Path(db_path)
        sdl_path = resolved.with_name(f"{slug}_sdl.sqlite")
        sdl_path.parent.mkdir(parents=True, exist_ok=True)
        return sdl_path

    def close(self) -> None:
        """Release store references and clean up any ephemeral `:memory:` temporary directory."""
        with self._store_lock:
            self._compute_mesh = None
            self._research_loop = None
            self._physical_bridge = None
            self._agent_gate = None
            self._session_packets = None
        if self._finalizer is not None:
            self._finalizer()
            self._finalizer = None

    @property
    def compute_mesh(self) -> Any:
        with self._store_lock:
            if self._compute_mesh is None:
                from sdl_registry.platform_v96 import ComputeMeshStore

                with _isolated_local_sqlite_env():
                    self._compute_mesh = ComputeMeshStore(db_path=self.sdl_db_path)
            return self._compute_mesh

    @property
    def research_loop(self) -> Any:
        with self._store_lock:
            if self._research_loop is None:
                from sdl_registry.platform_v96 import ResearchLoopStore

                with _isolated_local_sqlite_env():
                    self._research_loop = ResearchLoopStore(db_path=self.sdl_db_path)
            return self._research_loop

    @property
    def physical_bridge(self) -> Any:
        with self._store_lock:
            if self._physical_bridge is None:
                from sdl_registry.platform_v96 import PhysicalBridgeStore

                with _isolated_local_sqlite_env():
                    self._physical_bridge = PhysicalBridgeStore(db_path=self.sdl_db_path)
            return self._physical_bridge

    @property
    def agent_gate(self) -> Any:
        with self._store_lock:
            if self._agent_gate is None:
                from sdl_registry.agent_gate_v92 import AgentGateStore

                with _isolated_local_sqlite_env():
                    self._agent_gate = AgentGateStore(db_path=self.sdl_db_path)
            return self._agent_gate

    @property
    def session_packets(self) -> Any:
        with self._store_lock:
            if self._session_packets is None:
                from sdl_registry.session_packet_store_v94 import SessionPacketStore

                with _isolated_local_sqlite_env():
                    self._session_packets = SessionPacketStore(db_path=self.sdl_db_path)
            return self._session_packets

    def _call_remote_or_local(
        self,
        method: str,
        path: str,
        payload: Optional[dict[str, Any]],
        local_fn: Callable[[], Any],
        *,
        http_timeout_s: float = 10.0,
    ) -> Any:
        if not self.sdl_base_url:
            res = local_fn()
            if isinstance(res, dict):
                return {**res, "execution_mode": "in_process"}
            return res

        url = f"{self.sdl_base_url}/api/frontier{path}"
        data_bytes: Optional[bytes] = None
        headers = {"Accept": "application/json"}
        if method.upper() in ("POST", "PUT", "PATCH"):
            data_bytes = json.dumps(payload or {}).encode("utf-8")
            headers["Content-Type"] = "application/json"

        req = urllib.request.Request(url=url, data=data_bytes, headers=headers, method=method.upper())
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        try:
            with opener.open(req, timeout=http_timeout_s) as resp:
                raw = resp.read().decode("utf-8")
                parsed = json.loads(raw)
                if isinstance(parsed, dict):
                    return {**parsed, "execution_mode": "http_proxy", "proxy_target": self.sdl_base_url}
                return parsed
        except urllib.error.HTTPError as exc:
            if exc.code == 404 and self.require_remote:
                return None
            if self.require_remote:
                raise RuntimeError(f"Remote SDL proxy failed ({exc.code}) for {method} {path}: {exc}") from exc
            res = local_fn()
            if isinstance(res, dict):
                return {**res, "execution_mode": "in_process_fallback", "proxy_error": str(exc)}
            return res
        except Exception as exc:  # noqa: BLE001
            if self.require_remote:
                raise RuntimeError(f"Remote SDL proxy failed for {method} {path}: {exc}") from exc
            res = local_fn()
            if isinstance(res, dict):
                return {**res, "execution_mode": "in_process_fallback", "proxy_error": str(exc)}
            return res

    # --- Primitive 1: Managed GPU Simulation & Co-Folding Runner Mesh ---
    def list_engines(self) -> dict[str, Any]:
        def _local() -> dict[str, Any]:
            from sdl_registry.platform_v96 import SUPPORTED_ENGINES

            return {"count": len(SUPPORTED_ENGINES), "engines": SUPPORTED_ENGINES}

        return self._call_remote_or_local("GET", "/platform/v96/compute/engines", None, _local)

    def set_compute_budget(self, workspace: str, max_budget_usd: float) -> dict[str, Any]:
        payload = {"workspace": workspace, "max_budget_usd": float(max_budget_usd)}
        return self._call_remote_or_local(
            "POST",
            "/platform/v96/compute/budgets",
            payload,
            lambda: self.compute_mesh.set_budget(workspace, float(max_budget_usd)),
        )

    def get_compute_budget(self, workspace: str) -> dict[str, Any]:
        return {**self.compute_mesh.get_budget(workspace), "execution_mode": "in_process"}

    def submit_compute_job(
        self,
        workspace: str,
        engine: str,
        params: dict[str, Any],
        msa_cache_key: Optional[str] = None,
    ) -> dict[str, Any]:
        payload = {
            "workspace": workspace,
            "engine": engine,
            "params": dict(params or {}),
            "msa_cache_key": msa_cache_key,
        }
        res = self._call_remote_or_local(
            "POST",
            "/platform/v96/compute/jobs",
            payload,
            lambda: self.compute_mesh.submit_job(
                workspace=workspace,
                engine=engine,
                params=dict(params or {}),
                msa_cache_key=msa_cache_key,
            ),
        )
        gpu_client = GpuRunnerClient()
        if (
            isinstance(res, dict)
            and gpu_client.runner_url
            and res.get("status") != "BLOCKED_BUDGET_EXCEEDED"
            and not res.get("cache_hit")
        ):
            gpu_dispatch = gpu_client.dispatch(
                engine,
                dict(params or {}),
                require_remote=self.require_remote,
            )
            res["runtime_mode"] = gpu_dispatch["runtime_mode"]
            res["remote_dispatched"] = gpu_dispatch["remote_dispatched"]
            if gpu_dispatch["runtime_mode"] == "remote_gpu_runner" and res.get("job_id"):
                with self.compute_mesh._db.tenant_transaction(workspace) as conn:
                    conn.execute(
                        "UPDATE compute_mesh_jobs_v96 SET runtime_mode = ? WHERE workspace = ? AND job_id = ?",
                        (gpu_dispatch["runtime_mode"], workspace, str(res["job_id"])),
                    )
            if gpu_dispatch.get("fallback_reason"):
                res["fallback_reason"] = gpu_dispatch["fallback_reason"]
            if gpu_dispatch.get("remote_result") is not None:
                res["remote_result"] = gpu_dispatch["remote_result"]
            if gpu_dispatch.get("disclosure"):
                res["disclosure"] = gpu_dispatch["disclosure"]
        return res

    def list_compute_jobs(self, workspace: str, limit: int = 25) -> dict[str, Any]:
        capped = max(1, min(200, int(limit)))
        with self.compute_mesh._db.tenant_transaction(workspace) as conn:
            rows = conn.execute(
                """
                SELECT job_id, workspace, engine, input_sha256, est_cost_usd,
                       runtime_mode, cache_hit, status, result_json, created_at_utc
                FROM compute_mesh_jobs_v96
                WHERE workspace = ?
                ORDER BY created_at_utc DESC
                LIMIT ?
                """,
                (workspace, capped),
            ).fetchall()
        items = [
            {
                "job_id": r[0],
                "workspace": r[1],
                "engine": r[2],
                "input_sha256": r[3],
                "est_cost_usd": float(r[4]),
                "runtime_mode": r[5],
                "cache_hit": bool(r[6]),
                "status": r[7],
                "result": json.loads(r[8] or "{}"),
                "created_at_utc": r[9],
            }
            for r in rows
        ]
        return {"workspace": workspace, "count": len(items), "items": items, "execution_mode": "in_process"}

    # --- Primitive 2: Formal, Symbolic & 3D Solver-Residual Verification Kernel ---
    def verify_formal_contract(
        self,
        lean_code: str = "",
        unit_a: str = "deg",
        unit_b: str = "deg",
        range_a: tuple[float, float] = (5.0, 85.0),
        range_b: tuple[float, float] = (0.0, 90.0),
    ) -> dict[str, Any]:
        def _local() -> dict[str, Any]:
            from sdl_registry.platform_v96 import verify_formal_contract as _verify

            return _verify(
                lean_code=lean_code,
                unit_a=unit_a,
                unit_b=unit_b,
                range_a=(float(range_a[0]), float(range_a[1])),
                range_b=(float(range_b[0]), float(range_b[1])),
            )

        payload = {
            "lean_code": lean_code,
            "unit_a": unit_a,
            "unit_b": unit_b,
            "range_a": [float(range_a[0]), float(range_a[1])],
            "range_b": [float(range_b[0]), float(range_b[1])],
        }
        res = self._call_remote_or_local("POST", "/platform/v96/formal/verify", payload, _local)

        # Ensure inverted range_a[0] > range_a[1] always emits an explicit counterexample witness
        a_lo = Fraction(str(range_a[0]))
        a_hi = Fraction(str(range_a[1]))
        if a_lo > a_hi:
            res["range_contained"] = False
            res["passed"] = False
            if res.get("counterexample") is None:
                res["counterexample"] = {
                    "violating_value": float(a_lo),
                    "reason": f"Inverted interval: lower bound {float(a_lo)} > upper bound {float(a_hi)}",
                }
            res["plain_summary"] = (
                f"Stopped before simulation: inverted interval [{float(a_lo)}, {float(a_hi)}] "
                f"(lower bound exceeds upper bound)."
            )

        # Never claim "Lean 4 verified" when no Lean 4 binary is present on host
        res["lean4_executed"] = False
        try:
            from .z3_verifier import verify_contract_z3

            z3_out = verify_contract_z3(
                unit_a=unit_a,
                unit_b=unit_b,
                range_a=(float(range_a[0]), float(range_a[1])),
                range_b=(float(range_b[0]), float(range_b[1])),
            )
            res["z3_executed"] = z3_out["z3_executed"]
            res["z3_version"] = z3_out["z3_version"]
            res["z3_status"] = z3_out["z3_status"]
            res["solver"] = z3_out["solver"]
            res["evidence_label"] = z3_out["evidence_label"]
            if z3_out["z3_executed"] and res.get("passed"):
                res["plain_summary"] = z3_out["plain_summary"]
        except Exception:  # noqa: BLE001
            pass
        if shutil.which("lean") is None:
            res["lean4_binary_present"] = False
            res["lean4_executed"] = False
            if res.get("kernel_mode") == "live_lean4_kernel":
                res["kernel_mode"] = "exact_rational_fallback_no_lean_binary"
            if isinstance(res.get("plain_summary"), str) and "lean 4 verified" in res["plain_summary"].lower():
                res["plain_summary"] = (
                    "Checked with exact fraction math; contract structured for Lean 4 (no Lean 4 binary installed on this host)."
                )
        return res

    def verify_mechanism_chain(self, mech_a_id: str, mech_b_id: str) -> dict[str, Any]:
        from sdl_registry.formalgen_verifier_v90 import verify_mechanism_chain as _verify_chain

        return {**_verify_chain(mech_a_id, mech_b_id), "execution_mode": "in_process"}

    def list_mechanisms(self) -> list[dict[str, Any]]:
        from sdl_registry.formalgen_verifier_v90 import MECHANISM_LIBRARY

        return list(MECHANISM_LIBRARY)

    def check_conservation(
        self,
        quantity_name: str,
        values: list[float],
        max_relative_drift: float = 0.01,
    ) -> dict[str, Any]:
        def _local() -> dict[str, Any]:
            from sdl_registry.platform_v96 import check_conservation_trajectory

            return check_conservation_trajectory(
                quantity_name=quantity_name,
                values=list(values),
                max_relative_drift=float(max_relative_drift),
            )

        payload = {
            "quantity_name": quantity_name,
            "values": [float(v) for v in values],
            "max_relative_drift": float(max_relative_drift),
        }
        return self._call_remote_or_local("POST", "/platform/v96/formal/conservation", payload, _local)

    def check_conservation_trajectory(
        self,
        quantity_name: str,
        values: list[float],
        max_relative_drift: float = 0.01,
    ) -> dict[str, Any]:
        return self.check_conservation(quantity_name=quantity_name, values=values, max_relative_drift=max_relative_drift)

    def evaluate_3d_residual_gate(
        self,
        domain: str,
        pde_residual_l2: float,
        residual_threshold: float = 1e-3,
        spatial_ood_score: float = 0.0,
        ood_threshold: float = 0.35,
    ) -> dict[str, Any]:
        def _local() -> dict[str, Any]:
            from sdl_registry.platform_v96 import evaluate_3d_solver_residual_gate

            return evaluate_3d_solver_residual_gate(
                domain=domain,
                pde_residual_l2=float(pde_residual_l2),
                residual_threshold=float(residual_threshold),
                spatial_ood_score=float(spatial_ood_score),
                ood_threshold=float(ood_threshold),
            )

        payload = {
            "domain": domain,
            "pde_residual_l2": float(pde_residual_l2),
            "residual_threshold": float(residual_threshold),
            "spatial_ood_score": float(spatial_ood_score),
            "ood_threshold": float(ood_threshold),
        }
        return self._call_remote_or_local("POST", "/platform/v96/formal/solver-residual", payload, _local)

    # --- Primitive 3: Long-Horizon Research Tree & Tiered Autonomy ---
    def create_research_tree(
        self,
        workspace: str,
        objective: str,
        max_budget_usd: float = 500.0,
    ) -> dict[str, Any]:
        payload = {
            "workspace": workspace,
            "objective": objective,
            "max_budget_usd": float(max_budget_usd),
        }
        return self._call_remote_or_local(
            "POST",
            "/platform/v96/research/trees",
            payload,
            lambda: self.research_loop.create_tree(
                workspace=workspace,
                objective=objective,
                max_budget_usd=float(max_budget_usd),
            ),
        )

    def add_research_branch(
        self,
        workspace: str,
        tree_id: str,
        hypothesis: str,
        parent_branch_id: Optional[str] = None,
        score: Optional[float] = None,
        cost_usd: float = 0.0,
        status: str = "ACTIVE",
        dead_end_reason: Optional[str] = None,
        artifacts: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        payload = {
            "workspace": workspace,
            "hypothesis": hypothesis,
            "parent_branch_id": parent_branch_id,
            "score": score,
            "cost_usd": float(cost_usd),
            "status": status,
            "dead_end_reason": dead_end_reason,
            "artifacts": dict(artifacts or {}),
        }
        return self._call_remote_or_local(
            "POST",
            f"/platform/v96/research/trees/{urllib.parse.quote(tree_id, safe='')}/branches",
            payload,
            lambda: self.research_loop.add_branch(
                workspace=workspace,
                tree_id=tree_id,
                hypothesis=hypothesis,
                parent_branch_id=parent_branch_id,
                score=score,
                cost_usd=float(cost_usd),
                status=status,
                dead_end_reason=dead_end_reason,
                artifacts=dict(artifacts or {}),
            ),
        )

    def get_world_model(self, workspace: str, tree_id: str) -> Optional[dict[str, Any]]:
        q = urllib.parse.urlencode({"workspace": workspace})
        return self._call_remote_or_local(
            "GET",
            f"/platform/v96/research/trees/{urllib.parse.quote(tree_id, safe='')}/world-model?{q}",
            None,
            lambda: self.research_loop.get_world_model(workspace=workspace, tree_id=tree_id),
        )

    def list_research_trees(self, workspace: str, limit: int = 25) -> dict[str, Any]:
        capped = max(1, min(200, int(limit)))
        with self.research_loop._db.tenant_transaction(workspace) as conn:
            rows = conn.execute(
                """
                SELECT tree_id, workspace, objective, max_budget_usd, created_at_utc
                FROM research_trees_v96
                WHERE workspace = ?
                ORDER BY created_at_utc DESC
                LIMIT ?
                """,
                (workspace, capped),
            ).fetchall()
        items = [
            {
                "tree_id": r[0],
                "workspace": r[1],
                "objective": r[2],
                "max_budget_usd": float(r[3]),
                "created_at_utc": r[4],
            }
            for r in rows
        ]
        return {"workspace": workspace, "count": len(items), "items": items, "execution_mode": "in_process"}

    def evaluate_autonomy_tier(
        self,
        action_type: str,
        estimated_cost_usd: float = 0.0,
        touches_physical_lab: bool = False,
        involves_dna_or_precursor: bool = False,
        deterministic_verifier_passed: bool = False,
        auto_approve_budget_cap_usd: float = 250.0,
        human_gate_threshold_usd: float = 25000.0,
    ) -> dict[str, Any]:
        from sdl_registry.platform_v96 import evaluate_autonomy_tier as _eval_tier

        def _local() -> dict[str, Any]:
            return _eval_tier(
                action_type=action_type,
                estimated_cost_usd=float(estimated_cost_usd),
                touches_physical_lab=bool(touches_physical_lab),
                involves_dna_or_precursor=bool(involves_dna_or_precursor),
                deterministic_verifier_passed=bool(deterministic_verifier_passed),
                auto_approve_budget_cap_usd=float(auto_approve_budget_cap_usd),
                human_gate_threshold_usd=float(human_gate_threshold_usd),
            )

        if float(auto_approve_budget_cap_usd) != 250.0 or float(human_gate_threshold_usd) != 25000.0:
            return {**_local(), "execution_mode": "in_process"}

        payload = {
            "action_type": action_type,
            "estimated_cost_usd": float(estimated_cost_usd),
            "touches_physical_lab": bool(touches_physical_lab),
            "involves_dna_or_precursor": bool(involves_dna_or_precursor),
            "deterministic_verifier_passed": bool(deterministic_verifier_passed),
        }
        return self._call_remote_or_local("POST", "/platform/v96/research/autonomy-tier", payload, _local)

    # --- Primitive 4: Analytical Instrument Adapter Bus ---
    def fit_spr_bli(
        self,
        times_s: list[float],
        responses_ru: list[float],
        analyte_conc_nm: float,
        dissociation_start_s: float,
    ) -> dict[str, Any]:
        def _local() -> dict[str, Any]:
            from sdl_registry.platform_v96 import fit_spr_bli_kinetics

            return fit_spr_bli_kinetics(
                times_s=list(times_s),
                responses_ru=list(responses_ru),
                analyte_conc_nm=float(analyte_conc_nm),
                dissociation_start_s=float(dissociation_start_s),
            )

        payload = {
            "times_s": [float(x) for x in times_s],
            "responses_ru": [float(y) for y in responses_ru],
            "analyte_conc_nm": float(analyte_conc_nm),
            "dissociation_start_s": float(dissociation_start_s),
        }
        return self._call_remote_or_local("POST", "/platform/v96/instruments/spr-bli", payload, _local)

    def fit_michaelis_menten(
        self,
        substrate_um: list[float],
        velocity_um_s: list[float],
        enzyme_conc_um: float = 0.1,
    ) -> dict[str, Any]:
        def _local() -> dict[str, Any]:
            from sdl_registry.platform_v96 import fit_michaelis_menten as _fit_mm

            return _fit_mm(
                substrate_um=list(substrate_um),
                velocity_um_s=list(velocity_um_s),
                enzyme_conc_um=float(enzyme_conc_um),
            )

        payload = {
            "substrate_um": [float(x) for x in substrate_um],
            "velocity_um_s": [float(y) for y in velocity_um_s],
            "enzyme_conc_um": float(enzyme_conc_um),
        }
        return self._call_remote_or_local("POST", "/platform/v96/instruments/enzyme-mm", payload, _local)

    def check_anndata_gate(
        self,
        train_genes: list[str],
        holdout_genes: list[str],
        train_cell_lines: list[str],
        holdout_cell_lines: list[str],
        control_cell_count: int,
        perturbed_cell_count: int,
    ) -> dict[str, Any]:
        def _local() -> dict[str, Any]:
            from sdl_registry.platform_v96 import check_anndata_perturbation_gate

            return check_anndata_perturbation_gate(
                train_genes=list(train_genes),
                holdout_genes=list(holdout_genes),
                train_cell_lines=list(train_cell_lines),
                holdout_cell_lines=list(holdout_cell_lines),
                control_cell_count=int(control_cell_count),
                perturbed_cell_count=int(perturbed_cell_count),
            )

        payload = {
            "train_genes": list(train_genes),
            "holdout_genes": list(holdout_genes),
            "train_cell_lines": list(train_cell_lines),
            "holdout_cell_lines": list(holdout_cell_lines),
            "control_cell_count": int(control_cell_count),
            "perturbed_cell_count": int(perturbed_cell_count),
        }
        return self._call_remote_or_local("POST", "/platform/v96/instruments/anndata-gate", payload, _local)

    def validate_mixture_bom(
        self,
        recipe_name: str,
        components: list[dict[str, Any]],
        tolerance_pct: float = 0.05,
    ) -> dict[str, Any]:
        from sdl_registry.platform_v96 import validate_mixture_bom as _validate_bom

        def _local() -> dict[str, Any]:
            return _validate_bom(
                recipe_name=recipe_name,
                components=list(components),
                tolerance_pct=float(tolerance_pct),
            )

        if float(tolerance_pct) != 0.05:
            return {**_local(), "execution_mode": "in_process"}

        payload = {"recipe_name": recipe_name, "components": list(components)}
        return self._call_remote_or_local("POST", "/platform/v96/instruments/mixture-bom", payload, _local)

    def validate_3d_mesh(
        self,
        part_name: str,
        vertex_count: int,
        face_count: int,
        watertight: bool,
        min_jacobian: float,
        max_aspect_ratio: float,
    ) -> dict[str, Any]:
        def _local() -> dict[str, Any]:
            from sdl_registry.platform_v96 import validate_3d_mesh_cad

            return validate_3d_mesh_cad(
                part_name=part_name,
                vertex_count=int(vertex_count),
                face_count=int(face_count),
                watertight=bool(watertight),
                min_jacobian=float(min_jacobian),
                max_aspect_ratio=float(max_aspect_ratio),
            )

        payload = {
            "part_name": part_name,
            "vertex_count": int(vertex_count),
            "face_count": int(face_count),
            "watertight": bool(watertight),
            "min_jacobian": float(min_jacobian),
            "max_aspect_ratio": float(max_aspect_ratio),
        }
        return self._call_remote_or_local("POST", "/platform/v96/instruments/mesh-3d", payload, _local)

    # --- Primitive 5: Physical Lab, χDL Synthesis, VLA Telemetry & Webhooks ---
    def screen_chemical_precursor(self, smiles: str = "", chemical_name: str = "") -> dict[str, Any]:
        def _local() -> dict[str, Any]:
            from sdl_registry.platform_v96 import screen_chemical_precursor as _screen

            return _screen(smiles=smiles, chemical_name=chemical_name)

        payload = {"smiles": smiles, "chemical_name": chemical_name}
        return self._call_remote_or_local("POST", "/platform/v96/physical/chemical-precursor-screen", payload, _local)

    def compile_xdl_plan(
        self,
        protocol_name: str,
        steps: list[dict[str, Any]],
        max_temp_c: float = 120.0,
        max_volume_ml: float = 250.0,
    ) -> dict[str, Any]:
        def _local() -> dict[str, Any]:
            from sdl_registry.platform_v96 import compile_xdl_plan as _compile

            return _compile(
                protocol_name=protocol_name,
                steps=list(steps),
                max_temp_c=float(max_temp_c),
                max_volume_ml=float(max_volume_ml),
            )

        payload = {
            "protocol_name": protocol_name,
            "steps": list(steps),
            "max_temp_c": float(max_temp_c),
            "max_volume_ml": float(max_volume_ml),
        }
        return self._call_remote_or_local("POST", "/platform/v96/physical/xdl-compile", payload, _local)

    def record_vla_telemetry(
        self,
        workspace: str,
        robot_id: str,
        skill_name: str,
        vision_confidence: float,
        peak_force_n: float,
        force_limit_n: float = 15.0,
        min_vision_conf: float = 0.85,
        extra: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        def _local() -> dict[str, Any]:
            return self.physical_bridge.record_vla_telemetry(
                workspace=workspace,
                robot_id=robot_id,
                skill_name=skill_name,
                vision_confidence=float(vision_confidence),
                peak_force_n=float(peak_force_n),
                force_limit_n=float(force_limit_n),
                min_vision_conf=float(min_vision_conf),
                extra=extra,
            )

        if float(force_limit_n) != 15.0 or float(min_vision_conf) != 0.85 or extra is not None:
            return {**_local(), "execution_mode": "in_process"}

        payload = {
            "workspace": workspace,
            "robot_id": robot_id,
            "skill_name": skill_name,
            "vision_confidence": float(vision_confidence),
            "peak_force_n": float(peak_force_n),
        }
        return self._call_remote_or_local("POST", "/platform/v96/physical/vla-telemetry", payload, _local)

    def list_vla_telemetry(self, workspace: str, limit: int = 25) -> dict[str, Any]:
        capped = max(1, min(200, int(limit)))
        with self.physical_bridge._db.tenant_transaction(workspace) as conn:
            rows = conn.execute(
                """
                SELECT telemetry_id, workspace, robot_id, skill_name, vision_confidence,
                       peak_force_n, interlock_tripped, payload_json, created_at_utc
                FROM vla_telemetry_v96
                WHERE workspace = ?
                ORDER BY created_at_utc DESC
                LIMIT ?
                """,
                (workspace, capped),
            ).fetchall()
        items = [
            {
                "telemetry_id": r[0],
                "workspace": r[1],
                "robot_id": r[2],
                "skill_name": r[3],
                "vision_confidence": float(r[4]),
                "peak_force_n": float(r[5]),
                "interlock_tripped": bool(r[6]),
                "verdict": "HALTED_SAFETY_INTERLOCK" if r[6] else "POST_CONDITION_VERIFIED",
                "extra": json.loads(r[7] or "{}"),
                "created_at_utc": r[8],
            }
            for r in rows
        ]
        return {"workspace": workspace, "count": len(items), "items": items, "execution_mode": "in_process"}

    def register_webhook(
        self,
        workspace: str,
        foundry_name: str,
        callback_url: str,
        events: Optional[list[str]] = None,
    ) -> dict[str, Any]:
        payload = {
            "workspace": workspace,
            "foundry_name": foundry_name,
            "callback_url": callback_url,
            "events": events,
        }
        return self._call_remote_or_local(
            "POST",
            "/platform/v96/physical/webhooks",
            payload,
            lambda: self.physical_bridge.register_webhook(
                workspace=workspace,
                foundry_name=foundry_name,
                callback_url=callback_url,
                events=events,
            ),
        )

    def list_webhooks(self, workspace: str, limit: int = 25) -> dict[str, Any]:
        capped = max(1, min(200, int(limit)))
        with self.physical_bridge._db.tenant_transaction(workspace) as conn:
            rows = conn.execute(
                """
                SELECT webhook_id, workspace, foundry_name, callback_url, events_json, created_at_utc
                FROM foundry_webhooks_v96
                WHERE workspace = ?
                ORDER BY created_at_utc DESC
                LIMIT ?
                """,
                (workspace, capped),
            ).fetchall()
        items = [
            {
                "webhook_id": r[0],
                "workspace": r[1],
                "foundry_name": r[2],
                "callback_url": r[3],
                "events": json.loads(r[4] or "[]"),
                "created_at_utc": r[5],
            }
            for r in rows
        ]
        return {"workspace": workspace, "count": len(items), "items": items, "execution_mode": "in_process"}

    # --- Primitive 6: Patent Evidence Graph & Compliance Packs ---
    def extract_patent_evidence(self, source_id: str, raw_text: str) -> dict[str, Any]:
        def _local() -> dict[str, Any]:
            from sdl_registry.platform_v96 import extract_patent_evidence as _extract

            return _extract(source_id=source_id, raw_text=raw_text)

        payload = {"source_id": source_id, "raw_text": raw_text}
        return self._call_remote_or_local("POST", "/platform/v96/compliance/patent-extract", payload, _local)

    def build_compliance_pack(
        self,
        regime: str,
        workspace: str,
        study_id: str,
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        def _local() -> dict[str, Any]:
            from sdl_registry.platform_v96 import build_compliance_pack as _build_pack

            return _build_pack(
                regime=regime,
                workspace=workspace,
                study_id=study_id,
                metadata=dict(metadata or {}),
            )

        payload = {
            "regime": regime,
            "workspace": workspace,
            "study_id": study_id,
            "metadata": dict(metadata or {}),
        }
        return self._call_remote_or_local("POST", "/platform/v96/compliance/packs", payload, _local)

    # --- Blocking Agent Gate (`agent_gate_v92`) ---
    def create_agent_gate_request(
        self,
        workspace: str,
        agent_name: str,
        tool_name: str,
        summary: str,
        estimated_cost_usd: float = 0.0,
        payload: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        body = {
            "workspace": workspace,
            "agent_name": agent_name,
            "tool_name": tool_name,
            "summary": summary,
            "estimated_cost_usd": float(estimated_cost_usd),
            "payload": dict(payload or {}),
        }
        return self._call_remote_or_local(
            "POST",
            "/agent-gate/request",
            body,
            lambda: self.agent_gate.create_request(
                workspace=workspace,
                agent_name=agent_name,
                tool_name=tool_name,
                summary=summary,
                estimated_cost_usd=float(estimated_cost_usd),
                payload=dict(payload or {}),
            ),
        )

    def list_agent_gate_requests(self, workspace: str, limit: int = 25) -> dict[str, Any]:
        capped = max(1, min(100, int(limit)))
        q = urllib.parse.urlencode({"workspace": workspace, "limit": capped})

        def _local() -> dict[str, Any]:
            items = self.agent_gate.list_requests(workspace=workspace, limit=capped)
            pending_count = sum(1 for it in items if it.get("status") == "PENDING")
            return {"workspace": workspace, "pending_count": pending_count, "items": items}

        return self._call_remote_or_local("GET", f"/agent-gate/queue?{q}", None, _local)

    def get_agent_gate_request(self, workspace: str, action_id: str) -> Optional[dict[str, Any]]:
        rec = self.agent_gate.get_request(workspace=workspace, action_id=action_id)
        if rec is None:
            return None
        return {**rec, "execution_mode": "in_process"}

    def decide_agent_gate_request(
        self,
        workspace: str,
        action_id: str,
        decision: str,
        reviewer_name: str,
        reason: str,
    ) -> Optional[dict[str, Any]]:
        body = {
            "workspace": workspace,
            "decision": decision,
            "reviewer_name": reviewer_name,
            "reason": reason,
        }
        return self._call_remote_or_local(
            "POST",
            f"/agent-gate/{urllib.parse.quote(action_id, safe='')}/decide",
            body,
            lambda: self.agent_gate.decide_request(
                workspace=workspace,
                action_id=action_id,
                decision=decision,
                reviewer_name=reviewer_name,
                reason=reason,
            ),
        )

    def wait_for_agent_gate_decision(
        self,
        workspace: str,
        action_id: str,
        timeout_s: float = 10.0,
        poll_interval_s: float = 0.15,
    ) -> Optional[dict[str, Any]]:
        capped = max(0.05, min(25.0, float(timeout_s)))
        body = {"workspace": workspace, "timeout_s": capped}
        return self._call_remote_or_local(
            "POST",
            f"/agent-gate/{urllib.parse.quote(action_id, safe='')}/wait",
            body,
            lambda: self.agent_gate.wait_for_decision(
                workspace=workspace,
                action_id=action_id,
                timeout_s=capped,
                poll_interval_s=poll_interval_s,
            ),
            http_timeout_s=max(10.0, capped + 5.0),
        )

    # --- RDKit & SciPy Calculators ---
    def analyze_smiles_rdkit(self, smiles: str) -> dict[str, Any]:
        return self._call_remote_or_local(
            "POST",
            "/practitioner/smiles",
            {"smiles": smiles},
            lambda: analyze_smiles_rdkit(smiles),
        )

    def fit_ic50_curve(self, csv_text: str) -> dict[str, Any]:
        return self._call_remote_or_local(
            "POST",
            "/practitioner/ic50-fit",
            {"csv_text": csv_text},
            lambda: fit_ic50_curve(csv_text),
        )

    def evaluate_plate_zprime(self, pos_values: list[float], neg_values: list[float]) -> dict[str, Any]:
        return self._call_remote_or_local(
            "POST",
            "/practitioner/zprime",
            {"pos_values": list(pos_values), "neg_values": list(neg_values)},
            lambda: evaluate_plate_zprime(pos_values, neg_values),
        )

    def evaluate_plate_csv(self, csv_text: str) -> dict[str, Any]:
        return self._call_remote_or_local(
            "POST",
            "/practitioner/plate-qc",
            {"csv_text": csv_text},
            lambda: evaluate_plate_csv(csv_text),
        )

    # --- Session Packets, Printable HTML Reports & Offline Verification ---
    def create_session_packet(
        self,
        workspace: str,
        persona: str = "scientist",
        reviewer_name: str = "Workbench Practitioner",
        completed_steps: Optional[list[Any]] = None,
        events: Optional[list[dict[str, Any]]] = None,
        artifacts: Optional[dict[str, Any]] = None,
        summary_title: Optional[str] = None,
        extra: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        return create_session_packet(
            self.session_packets,
            workspace=workspace,
            persona=persona,
            reviewer_name=reviewer_name,
            completed_steps=completed_steps,
            events=events,
            artifacts=artifacts,
            summary_title=summary_title,
            extra=extra,
        )

    def get_session_packet(self, packet_id: str) -> Optional[dict[str, Any]]:
        return self.session_packets.get_packet(packet_id)

    def render_printable_report_html(self, packet: dict[str, Any]) -> str:
        return render_archival_report_html(packet)

    def build_rocrate_zip(self, packet: dict[str, Any]) -> bytes:
        return build_rocrate_zip(packet)

    def verify_rocrate_bytes_offline(self, zip_bytes: bytes) -> dict[str, Any]:
        return verify_rocrate_bytes_offline(zip_bytes)

    def run_one_byte_tamper_check(self, packet: dict[str, Any]) -> dict[str, Any]:
        return run_one_byte_tamper_check(packet)
