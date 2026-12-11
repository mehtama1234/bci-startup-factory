"""Master 10-Gate End-to-End BCI Foundry Orchestrator (Idea -> Physics -> Silicon -> RF -> HIL -> DHR -> GLP -> SIV -> Payer -> Post-Market)."""
from .master_foundry import run_master_foundry_audit

__all__ = ["run_master_foundry_audit"]
