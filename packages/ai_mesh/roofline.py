"""Hardware roofline & KV-cache economics engine (zero-dependency Python 3 stdlib).

Inspired by inferlens-bench: models hardware ceilings (`HardwareProfile`),
transformer KV-cache memory footprints (`estimate_kv_cache_gb`), and full
prefill/decode roofline latency & unit-economics (`analyze_roofline`).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, ClassVar, Literal

BottleneckType = Literal["memory_bandwidth", "compute"]

_GIB = 1024.0**3


@dataclass(frozen=True)
class HardwareProfile:
    """Accelerator or host memory/compute roofline specification."""

    name: str
    vram_gb: float
    hbm_bandwidth_tb_s: float
    fp16_tflops: float
    fp8_tflops: float | None = None
    default_hourly_usd: float = 0.0
    gpu_count: int = 1

    H100_SXM: ClassVar[HardwareProfile]
    A100_80GB: ClassVar[HardwareProfile]
    L4_24GB: ClassVar[HardwareProfile]
    B200_SXM: ClassVar[HardwareProfile]
    CPU_LOCAL: ClassVar[HardwareProfile]

    def __post_init__(self) -> None:
        if self.vram_gb <= 0 or self.hbm_bandwidth_tb_s <= 0 or self.fp16_tflops <= 0:
            raise ValueError("vram_gb, hbm_bandwidth_tb_s, and fp16_tflops must be > 0")
        if self.gpu_count < 1:
            raise ValueError("gpu_count must be >= 1")

    @property
    def total_vram_gb(self) -> float:
        return self.vram_gb * self.gpu_count

    @property
    def total_bandwidth_tb_s(self) -> float:
        return self.hbm_bandwidth_tb_s * self.gpu_count

    @property
    def bandwidth_gb_s(self) -> float:
        return self.total_bandwidth_tb_s * 1000.0

    def peak_tflops(self, dtype_bytes: float) -> float:
        if dtype_bytes <= 1.0 and self.fp8_tflops is not None:
            return self.fp8_tflops * self.gpu_count
        return self.fp16_tflops * self.gpu_count


H100_SXM = HardwareProfile(
    name="NVIDIA H100 SXM5 80GB",
    vram_gb=80.0,
    hbm_bandwidth_tb_s=3.35,
    fp16_tflops=989.0,
    fp8_tflops=1979.0,
    default_hourly_usd=2.99,
)

A100_80GB = HardwareProfile(
    name="NVIDIA A100 SXM4 80GB",
    vram_gb=80.0,
    hbm_bandwidth_tb_s=2.039,
    fp16_tflops=312.0,
    fp8_tflops=312.0,
    default_hourly_usd=1.79,
)

L4_24GB = HardwareProfile(
    name="NVIDIA L4 24GB",
    vram_gb=24.0,
    hbm_bandwidth_tb_s=0.30,
    fp16_tflops=121.0,
    fp8_tflops=242.0,
    default_hourly_usd=0.65,
)

B200_SXM = HardwareProfile(
    name="NVIDIA B200 SXM 192GB",
    vram_gb=192.0,
    hbm_bandwidth_tb_s=8.0,
    fp16_tflops=2250.0,
    fp8_tflops=4500.0,
    default_hourly_usd=6.50,
)

CPU_LOCAL = HardwareProfile(
    name="Local Workstation CPU (DDR5)",
    vram_gb=32.0,
    hbm_bandwidth_tb_s=0.08,
    fp16_tflops=4.0,
    fp8_tflops=8.0,
    default_hourly_usd=0.05,
)

HardwareProfile.H100_SXM = H100_SXM
HardwareProfile.A100_80GB = A100_80GB
HardwareProfile.L4_24GB = L4_24GB
HardwareProfile.B200_SXM = B200_SXM
HardwareProfile.CPU_LOCAL = CPU_LOCAL

HARDWARE_PROFILES: dict[str, HardwareProfile] = {
    "H100_SXM": H100_SXM,
    "A100_80GB": A100_80GB,
    "L4_24GB": L4_24GB,
    "B200_SXM": B200_SXM,
    "CPU_LOCAL": CPU_LOCAL,
}


@dataclass(frozen=True)
class ModelSpec:
    """Transformer architecture and precision specification for roofline/KV modeling."""

    params_b: float
    layers: int
    kv_heads: int
    head_dim: int
    dtype_bytes: float = 2.0
    name: str = "custom-model"
    kv_dtype_bytes: float | None = None

    def __post_init__(self) -> None:
        if self.params_b <= 0 or self.layers <= 0 or self.kv_heads <= 0 or self.head_dim <= 0:
            raise ValueError("params_b, layers, kv_heads, and head_dim must be > 0")
        if self.dtype_bytes <= 0:
            raise ValueError("dtype_bytes must be > 0")
        if self.kv_dtype_bytes is not None and self.kv_dtype_bytes <= 0:
            raise ValueError("kv_dtype_bytes must be > 0")


@dataclass(frozen=True)
class RooflineReport:
    """Hardware roofline, latency ceiling, KV-cache footprint, and $/1M-token economics."""

    arithmetic_intensity: float
    ridge_point: float
    bottleneck: BottleneckType
    est_ttft_ms: float
    est_itl_ms: float
    tokens_per_sec: float
    cost_per_million_tokens_usd: float
    kv_cache_gb: float
    fits_vram: bool
    model_weights_gb: float = 0.0
    prefill_arithmetic_intensity: float = 0.0
    decode_arithmetic_intensity: float = 0.0
    prefill_bottleneck: BottleneckType = "compute"
    decode_bottleneck: BottleneckType = "memory_bandwidth"
    hardware_name: str = ""
    model_name: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _unpack_model(model: Any) -> tuple[float, int, int, int, float, float, str]:
    """Extract (params_b, layers, kv_heads, head_dim, dtype_bytes, kv_bytes, name)."""
    if isinstance(model, ModelSpec):
        kv_b = model.kv_dtype_bytes if model.kv_dtype_bytes is not None else model.dtype_bytes
        return (
            float(model.params_b),
            int(model.layers),
            int(model.kv_heads),
            int(model.head_dim),
            float(model.dtype_bytes),
            float(kv_b),
            model.name,
        )
    # Duck-type compatibility with packages.ai_mesh.router.ModelSpec
    params_b = float(getattr(model, "params_b", getattr(model, "params_billion", 0.0)))
    layers = int(getattr(model, "layers", getattr(model, "num_layers", 0)))
    kv_heads = int(getattr(model, "kv_heads", getattr(model, "num_kv_heads", 0)))
    head_dim = int(getattr(model, "head_dim", 0))
    dtype_bytes = float(getattr(model, "dtype_bytes", 2.0))
    kv_bytes = float(getattr(model, "kv_dtype_bytes", None) or dtype_bytes)
    name = str(getattr(model, "name", "custom-model"))
    if params_b <= 0 or layers <= 0 or kv_heads <= 0 or head_dim <= 0 or dtype_bytes <= 0:
        raise ValueError("Invalid model specification attributes")
    return params_b, layers, kv_heads, head_dim, dtype_bytes, kv_bytes, name


def estimate_kv_cache_gb(model: Any, batch_size: int, seq_len: int) -> float:
    """Estimate KV-cache memory in GiB for (batch_size, seq_len) across all layers."""
    if batch_size <= 0 or seq_len <= 0:
        raise ValueError("batch_size and seq_len must be > 0")
    _, layers, kv_heads, head_dim, _, kv_bytes, _ = _unpack_model(model)
    bytes_per_token = 2.0 * layers * kv_heads * head_dim * kv_bytes
    total_bytes = bytes_per_token * batch_size * seq_len
    return round(total_bytes / _GIB, 6)


def analyze_roofline(
    hw: HardwareProfile,
    model: Any,
    batch_size: int,
    prompt_len: int,
    gen_len: int,
    gpu_hourly_usd: float | None = None,
    *,
    vram_utilization: float = 0.92,
) -> RooflineReport:
    """Compute hardware roofline bounds, TTFT/ITL ceilings, KV footprint, and $/1M tokens."""
    if batch_size <= 0 or prompt_len <= 0:
        raise ValueError("batch_size and prompt_len must be > 0")
    if gen_len < 0:
        raise ValueError("gen_len must be >= 0")
    if not (0.1 <= vram_utilization <= 1.0):
        raise ValueError("vram_utilization must be in [0.1, 1.0]")

    hourly_usd = hw.default_hourly_usd if gpu_hourly_usd is None else float(gpu_hourly_usd)
    if hourly_usd < 0.0:
        raise ValueError("gpu_hourly_usd must be >= 0")

    params_b, layers, kv_heads, head_dim, dtype_bytes, kv_bytes, model_name = _unpack_model(model)

    peak_tflops = hw.peak_tflops(dtype_bytes)
    bw_tb_s = hw.total_bandwidth_tb_s
    ridge_point = peak_tflops / bw_tb_s  # FLOPs / byte

    params = params_b * 1e9
    weight_bytes = params * dtype_bytes
    model_weights_gb = weight_bytes / _GIB
    kv_bytes_per_tok = 2.0 * layers * kv_heads * head_dim * kv_bytes

    total_seq_len = prompt_len + gen_len
    kv_cache_gb = estimate_kv_cache_gb(model, batch_size, total_seq_len)
    fits_vram = (model_weights_gb + kv_cache_gb) <= (hw.total_vram_gb * vram_utilization)

    # Prefill phase: 2 * P * B * prompt_len FLOPs; reads weights + writes prompt KV cache
    prefill_flops = 2.0 * params * batch_size * prompt_len
    prefill_kv_bytes = kv_bytes_per_tok * batch_size * prompt_len
    prefill_bytes = weight_bytes + prefill_kv_bytes
    prefill_ai = prefill_flops / prefill_bytes
    prefill_bottleneck: BottleneckType = (
        "compute" if prefill_ai >= ridge_point else "memory_bandwidth"
    )
    prefill_compute_s = prefill_flops / (peak_tflops * 1e12)
    prefill_mem_s = prefill_bytes / (bw_tb_s * 1e12)
    prefill_s = max(prefill_compute_s, prefill_mem_s)
    est_ttft_ms = prefill_s * 1000.0

    # Decode phase: per step generates 1 token/seq; reads weights + average active KV cache
    avg_ctx = prompt_len + (0.5 * gen_len if gen_len > 0 else 0.0)
    decode_flops_step = 2.0 * params * batch_size
    decode_kv_bytes_step = kv_bytes_per_tok * batch_size * avg_ctx
    decode_bytes_step = weight_bytes + decode_kv_bytes_step
    decode_ai = decode_flops_step / decode_bytes_step
    decode_bottleneck: BottleneckType = (
        "compute" if decode_ai >= ridge_point else "memory_bandwidth"
    )
    decode_compute_s = decode_flops_step / (peak_tflops * 1e12)
    decode_mem_s = decode_bytes_step / (bw_tb_s * 1e12)
    decode_step_s = max(decode_compute_s, decode_mem_s)
    est_itl_ms = decode_step_s * 1000.0

    # Aggregate request arithmetic intensity and bottleneck classification
    total_flops = prefill_flops + gen_len * decode_flops_step
    total_bytes = prefill_bytes + gen_len * decode_bytes_step
    arithmetic_intensity = total_flops / total_bytes
    bottleneck: BottleneckType = (
        "compute" if arithmetic_intensity >= ridge_point else "memory_bandwidth"
    )

    # Throughput and cost economics
    total_time_s = prefill_s + gen_len * decode_step_s
    billed_tokens = batch_size * (gen_len if gen_len > 0 else prompt_len)
    tokens_per_sec = (billed_tokens / total_time_s) if total_time_s > 0 else 0.0
    cost_per_million = (
        ((hourly_usd / 3600.0) / tokens_per_sec) * 1_000_000.0
        if tokens_per_sec > 0
        else 0.0
    )

    return RooflineReport(
        arithmetic_intensity=round(arithmetic_intensity, 3),
        ridge_point=round(ridge_point, 3),
        bottleneck=bottleneck,
        est_ttft_ms=round(est_ttft_ms, 3),
        est_itl_ms=round(est_itl_ms, 3),
        tokens_per_sec=round(tokens_per_sec, 2),
        cost_per_million_tokens_usd=round(cost_per_million, 4),
        kv_cache_gb=round(kv_cache_gb, 4),
        fits_vram=fits_vram,
        model_weights_gb=round(model_weights_gb, 3),
        prefill_arithmetic_intensity=round(prefill_ai, 3),
        decode_arithmetic_intensity=round(decode_ai, 3),
        prefill_bottleneck=prefill_bottleneck,
        decode_bottleneck=decode_bottleneck,
        hardware_name=hw.name,
        model_name=model_name,
    )
