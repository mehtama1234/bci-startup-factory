"""Clinical Trial Site Activation, IRB/GCP, 21 CFR Part 11 eCRF, and Neurosurgical OR Readiness Gate."""
from .site_activation import verify_clinical_site_readiness

__all__ = ["verify_clinical_site_readiness"]
