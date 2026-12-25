# NeuroSpike Edge

> **Category:** Clinical & Operations Software
> **Summary:** Analytical silicon roofline and spike-sorting quality gate testing whether a neural foundation model and high-density probe channel count fit inside an implant chip, wearable processor, or bedside computer.
> **Primary API Endpoint:** `POST /api/edge/compile`
> **Live Path:** `/p/neurospike-edge/`

## 1. Step-by-step questions: high-channel neural probes stall when decoding models outgrow on-implant memory and heat budgets

- **Why 1:** Teams building high-channel brain probes train accurate neural decoding models on datacenter graphics cards, then discover late in development that the model cannot run inside a sealed cranial implant or wearable processor.
- **Why 2:** Streaming raw voltage from 1,536 channels at 30,000 samples per second and 12 bits per sample generates `552.96 Mbps` of continuous data, which exceeds safe wireless bandwidth through skin and forces spike sorting and decoding onto edge silicon.
- **Why 3:** Every added recording channel expands the working memory needed for live activations, while every million model parameters consumes static random-access memory (SRAM) and burns milliwatts of power that directly heat surrounding brain tissue.
- **Why 4:** Compressing a model down to 2-bit weights saves memory and power, but aggressive compression degrades decoding accuracy past clinical limits—and if probe drift or missed packets corrupt the incoming spikes first, even a fast chip decodes noise.
- **Why 5:** Coupling spike-sorting live readings quality with an analytical silicon roofline check lets chip and probe engineers test channel counts, quantization formats, and thermal rise before committing millions of dollars to custom silicon tape-out.

## 2. Exact limits and pass/hold rules verified by NeuroSpike Edge

Calling `POST /api/edge/compile` validates all inputs hard-stop (rejecting non-finite numbers, bodies over 1 MiB, channel counts outside `1` to `1,000,000`, or unknown chip/quantization names), evaluates both spike sorting and edge silicon budgets, and returns `edge_ready: true` only when every sub-gate passes, alongside a SHA-256 receipt.

- **High-density probe spike sorting (`verify_hd_probe_spike_sorting`):**
  - Computes raw live readings rate as `(channel_count * sample_rate_hz * 12) / 1,000,000` Mbps (default `1,536` channels at `30,000 Hz` = `552.96 Mbps`).
  - Pass thresholds: inter-spike interval (ISI) refractory violation rate `<= 1.5%` (default `0.85%`), unit presence ratio across the recording `>= 0.85` (default `0.94`), post-registration residual probe drift `<= 15.0 µm` (default `6.5 µm`), and direct memory access (DMA) packet drop rate `<= 0.01%` (default `0.0%`).
- **Edge neural foundation model silicon compiler (`compile_edge_nfm_budget`):**
  - Three silicon profiles: `IMPLANT_22NM_FDSOI` (`4.0 MB` SRAM, `12.0 mW` power cap, `2.5 GOPS/mW`, `0.08 °C/mW` thermal slope), `WEARABLE_NPU_5NM` (`64.0 MB`, `450.0 mW`, `4.0 GOPS/mW`, `0.002 °C/mW`), and `BEDSIDE_ICU_GPU` (`16,000.0 MB`, `45,000.0 mW`, `1.2 GOPS/mW`, `0.0 °C/mW`).
  - Four quantization profiles: `FP16` (`2.0` bytes/param, `0.0%` accuracy drop, `1.0x` speedup), `INT8` (`1.0` byte/param, `0.6%` drop, `1.85x`), `INT4` (`0.5` bytes/param, `1.9%` drop, `3.10x`), and `INT2_TERNARY` (`0.25` bytes/param, `4.8%` drop, `4.50x`).
  - Exact equations: weight SRAM = `distilled_params_millions * bytes_per_param` MB; activation SRAM = `(channel_count * 128 * 2) / 1,048,576` MB (256 bytes per channel); operations per frame = `(2 * params * 4 tokens) / 1e9` GOPS; inference power = `(gops_per_frame * frames_per_sec / speedup) / gops_per_mw` mW; latency = `1000 * (gops_per_frame / speedup) / (max_power_mw * gops_per_mw) + 1.8` ms; coupled tissue temperature rise = `inference_power_mw * thermal_c_per_mw` °C.
  - Pass thresholds: total SRAM `<= silicon_sram_limit_mb` (on `IMPLANT_22NM_FDSOI` with the default `3.2M` `INT4` model using `1.6 MB` weights, memory overflows above roughly `9,830` channels), causal streaming latency `<= 20.0 ms`, inference power `<= max_power_mw`, tissue heating `<= 2.0 °C` (ISO 14708-3 ceiling), and quantization accuracy drop `<= 3.0` percentage points (so `INT2_TERNARY` at `4.8%` always holds).

## 3. Where current practice fails and what evidence reviewers require

Machine-learning teams frequently publish offline neural decoder benchmarks on desktop GPUs without accounting for per-channel activation memory, causal 20-millisecond frame windows, or the `2.0 °C` implant heating ceiling. Conversely, silicon teams design memory maps using static parameter counts and overlook how real-time probe drift or dropped live readings packets degrade decoded output.

This tool provides an analytical roofline estimate using simplified silicon profiles and fixed sample sorting metrics in the web form. Before clinical or manufacturing sign-off, hardware teams and regulatory reviewers require post-synthesis register-transfer-level (RTL) power analysis, circuit-level SPICE simulation, physical thermal measurements on taped-out silicon, and spike-sorting validation on real neural recordings.

## Plain Definitions for Every Term Used in This Writeup

- **Activation SRAM:** Temporary on-chip scratchpad memory used to hold live intermediate numbers while a neural network processes incoming brain signals.
- **Causal streaming latency:** The delay from receiving a short window of brain data to producing a decoded command, using only past and present data.
- **DMA (Direct Memory Access):** A hardware pathway that moves recorded brain data straight into memory without waiting on the main processor, preventing dropped packets.
- **FD-SOI (Fully Depleted Silicon-on-Insulator):** A low-power microchip manufacturing process (`22 nm`) commonly used for battery-powered or implanted electronics.
- **GOPS/mW:** Giga-operations per second per milliwatt, a measure of how many billion math calculations a chip performs for each milliwatt of electrical power.
- **ISI violation rate:** Inter-spike interval violation percentage, the share of spikes assigned to one brain cell that occur impossibly close together in time, indicating two cells were mixed up.
- **ISO 14708-3:** The international safety standard for active implantable neurostimulators, including the `2.0 °C` maximum surface temperature rise in tissue.
- **Mbps:** Megabits per second, a measure of how much raw digital data flows from the probe every second.
- **NFM (Neural Foundation Model):** A pre-trained artificial intelligence model adapted to read electrical brain activity across sessions or subjects.
- **Probe drift:** Slow physical movement of a probe relative to brain cells, measured in micrometers (µm), which causes recorded spike shapes to shift.
- **Quantization:** Storing neural network numbers with fewer bits (`FP16`, `INT8`, `INT4`, or `INT2`) to shrink memory and power at the cost of some accuracy.
- **RTL synthesis:** Converting a digital chip design from code into actual transistor-level logic gates to measure real area, speed, and power.
- **SHA-256 receipt:** A 64-character digital fingerprint of a run's inputs and results used to confirm the record has not been altered.
- **SPICE simulation:** Detailed electrical circuit simulation used to verify transistor voltage, current, and heat before fabricating a chip.
- **Spike sorting:** Grouping recorded electrical pulses by the individual brain cell that fired them.
- **SRAM:** Static random-access memory, fast memory built directly onto a processor chip.
- **Unit presence ratio:** The fraction of a recording session during which a tracked brain cell remains continuously detectable.
