# NeuroDecoder Cloud

> **Category:** Clinical & Operations Software
> **Summary:** Decoder verification platform that evaluates brain-computer interface trial logs at the 95th-percentile latency tail alongside cursor, continual-learning, speech, and zero-shot transfer checks.
> **Primary API Endpoint:** `POST /api/decoder/upload-eval` (and `POST /api/decoder/benchmark`)
> **Live Path:** `/p/neurodecoder-cloud/`

## 1. Step-by-step questions behind tail-latency and drift gating for neural decoders

- **Why 1 — Why do brain-computer interface (BCI) decoders that score well on average still feel unusable to paralyzed patients?**
  A motor or speech decoder converts live neural firing into cursor velocity or synthesized words. Even if the average response delay is 18 milliseconds (ms), occasional slow spikes above 40 ms break the user's closed-loop visual and auditory feedback, causing cursor overshoot, missed targets, and broken speech cadence.
- **Why 2 — Why do average metrics hide this failure during offline algorithm testing?**
  Mean latency averages out the slowest 5% of trials, and single-day offline benchmarks do not expose cross-day signal drift caused by micromotion of implanted electrodes or scar-tissue encapsulation around the recording contacts.
- **Why 3 — Why does overnight recalibration create a second failure mode called catastrophic forgetting?**
  When teams update neural network weights nightly to track signal drift, unconstrained retraining can improve today's accuracy while silently degrading performance on earlier movement or phoneme tasks that were not practiced that day.
- **Why 4 — Why do regulators block field updates to adaptive BCI software?**
  Under Food and Drug Administration (FDA) guidance on Predetermined Change Control Plans (PCCPs), a manufacturer cannot push updated decoder weights to implanted patients without proving in advance that every update stays inside pre-specified bounds on latency, accuracy, prior-task retention, and weight divergence.
- **Why 5 — Why does NeuroDecoder Cloud gate release on p95 tail latency plus four coupled simulation checks?**
  `POST /api/decoder/upload-eval` sorts every trial's `latency_ms` to read the 95th percentile (`p95`), enforces hard floors on target hit rate and word error rate (WER), feeds those measurements into closed-loop cursor, continual-learning, speech-phoneme, and neural foundation model (NFM) transfer checks, and exports a SHA-256 fingerprinted PDF report and ZIP bundle.

## 2. Exact limits and pass/hold rules verified by NeuroDecoder Cloud

When a team uploads a trial log CSV to `POST /api/decoder/upload-eval`, empty cells are omitted from averages, negative or non-finite numbers return HTTP 400, and a missing `target_hit` column fails closed to `0.0%` hit rate. Missing `latency_ms`, `bitrate_bps`, or `wer_pct` columns fall back to stand-in defaults (`20.0 ms`, `4.5 bps`, `12.0%`), which the interface explicitly warns are not measured data. Overall release (`decoder_ready = true`) requires every gate to pass:

- **95th-percentile trial delay (`p95_latency_ms`):** Must be `<= 40.0 ms`, computed from the sorted `latency_ms` values at index `int(0.95 * (n - 1))`.
- **Target hit rate (`target_hit_rate_pct`):** Must be `>= 85.0%` across rows with a recognized hit value (`1`, `true`, `yes`, `y`, `hit`).
- **Trial-log mean word error rate (`mean_wer_pct`):** Must be `<= 20.0%` for the CSV gate.
- **Speech-phoneme decoder gate (`speech`):** Evaluates the uploaded `mean_wer_pct` against a stricter `<= 15.0%` word error rate limit, alongside phoneme error rate, `72.0` words per minute speaking rate, and `110.0 ms` streaming audio latency.
- **Closed-loop cursor, continual-learning, and NFM transfer gates:** On `POST /api/decoder/benchmark`, teams can also supply `neural_snr_db` (default `14.5 dB`), `cross_day_drift_pct` (`12.0%`), `edge_latency_ms` (`18.0 ms`), `pccp_abstention_enabled` (`true`), `baseline_accuracy_pct` (`91.5%`), `adapted_accuracy_pct` (`93.2%`), `prior_task_retention_pct` (`90.4%`), `weight_kl_divergence` (`0.08`), `zero_shot_day0_acc_pct` (`78.4%`), and `few_shot_5min_acc_pct` (`91.6%`).
- **Artifacts and history:** `GET /api/decoder/history`, `GET /api/decoder/export-card`, `GET /api/decoder/export.pdf`, and `GET /api/decoder/export.zip` produce SHA-256 fingerprinted model cards and dossier bundles.

## 3. Where current practice fails and what evidence reviewers require

Academic and early startup BCI labs routinely evaluate decoders on cherry-picked offline sessions using mean accuracy, without logging worst-case tail latency or verifying that overnight adaptation preserves earlier skills. Because NeuroDecoder Cloud's upload route combines real CSV trial metrics with fixed simulator inputs for continual learning and new-user transfer, a passing report is an engineering pre-check rather than clinical proof. FDA reviewers evaluating a BCI under an Investigational Device Exemption (IDE) or PCCP require locked clinical study protocols, prospective multi-day closed-loop human trials, software verification under IEC 62304, and independent validation of every adaptive update boundary.

## Plain Definitions for Every Term Used in This Writeup

- **BCI (Brain-Computer Interface):** A system that records brain signals and translates them into commands for external devices such as cursors or speech synthesizers.
- **Bitrate (bps):** Bits per second, a measure of how much usable information a user transmits through a decoder each second.
- **Catastrophic forgetting:** A drop in accuracy on previously learned tasks after a neural network is updated on new data.
- **Closed-loop control:** Real-time operation where the user sees or hears the decoder's output immediately and adjusts their brain signals in response.
- **Cross-day drift:** Gradual shift in recorded neural signal patterns from one day to the next due to microscopic probe movement or tissue response.
- **FDA (Food and Drug Administration):** The United States federal agency responsible for regulating medical devices and clinical trials.
- **IDE (Investigational Device Exemption):** FDA authorization allowing an unapproved medical device to be tested in a clinical study with human participants.
- **IEC 62304:** The international standard defining lifecycle and verification requirements for medical device software.
- **KL divergence (`weight_kl_divergence`):** A mathematical measure of how far an updated model's probability distribution has moved from its previous version.
- **NFM (Neural Foundation Model):** A large neural network pre-trained across many recording sessions to transfer rapidly to a new user.
- **p95 latency:** The 95th-percentile delay, meaning 95 out of 100 trials finish faster than this value and 5 out of 100 are slower.
- **PCCP (Predetermined Change Control Plan):** An FDA regulatory framework specifying in advance how an AI-enabled medical device may safely update itself after authorization.
- **Phoneme:** The smallest distinct unit of sound in spoken language.
- **SHA-256 fingerprint:** A 64-character tamper-proof hash computed from a report or bundle so any later alteration can be detected.
- **WER (Word Error Rate):** The percentage of decoded words that are substituted, deleted, or inserted incorrectly compared to the intended sentence.
