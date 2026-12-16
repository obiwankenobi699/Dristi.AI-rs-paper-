# DRISHTI AI evidence map

This file records what can currently be supported about **DRISHTI AI** for the extended IEEE-style implementation manuscript. Reviewed 9 December 2026. The implementation is named Nazar AI in source. Both source repositories are private; readers need access to open their code links. This is a source inventory, not an evaluation or a claim of publication readiness.

## Baseline and evidence rules

| Source | Pinned revision | Role |
| --- | --- | --- |
| [Nazar-AI web/backend](https://github.com/obiwankenobi699/Nazar-AI) | [`c508ad9`](https://github.com/obiwankenobi699/Nazar-AI/commit/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4) | Implemented web UI, APIs, Python services, runtime design, and `docs/` notes |
| [nazarai-mobile](https://github.com/obiwankenobi699/nazarai-mobile) | [`1d5448b`](https://github.com/obiwankenobi699/nazarai-mobile/commit/1d5448becfb8fb5b0cac568fbde2c8021732661e) | Separate Expo/React Native prototype |

The local web/backend checkout has uncommitted changes, so only the pinned commits define this map's implementation baseline. Read code before prose docs when they conflict. An implemented feature means the code path exists; operational success and accuracy require separate tests. Runtime credentials, camera hardware, and external services affect actual behavior.

### Main repository documentation map

The [docs home](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/docs/00-HOME.md) indexes the knowledge base. Use the [realtime architecture](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/docs/architecture/realtime-stream/stream-arch-v2.md) and [search architecture](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/docs/architecture/search/search-arch-v3.md) to understand the intended current pipeline; use [version notes](https://github.com/obiwankenobi699/Nazar-AI/tree/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/docs/versions) for change history, [decisions](https://github.com/obiwankenobi699/Nazar-AI/tree/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/docs/decisions) for design rationale, [bugs](https://github.com/obiwankenobi699/Nazar-AI/tree/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/docs/bugs) for known failures, and the [roadmap](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/docs/roadmap/ROADMAP.md) only for planned work. Recheck code for every present-tense assertion.

## What the system is

DRISHTI AI is a camera-monitoring and footage-search prototype with a Next.js operator interface and a Python FastAPI retrieval/streaming service. It accepts webcam or configured DVR sources, samples frames, uses browser-side motion/pose/face signals to select frames, requests vision-model event descriptions, stores selected frame embeddings for text or image search, and can dispatch configured alerts. A separate Expo app explores mobile capture and notification flows. These are architectural capabilities, **not** verified safety outcomes. [Runtime and entry points](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/AGENTS.md), [web dependencies](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/package.json), [mobile dependencies](https://github.com/obiwankenobi699/nazarai-mobile/blob/1d5448becfb8fb5b0cac568fbde2c8021732661e/package.json).

**Processing path:** webcam/DVR video → browser frame capture and local filter/face/pose hints → OpenAI event analysis → alert persistence and configured notifications; coverage images eligible only after live acceptance, and selected event images → FastAPI embedding → Jina CLIP v2 vectors in Qdrant plus separate thumbnails → text/image search and optional text-query reranking. This describes code paths, not measured timing or completeness.

### Implemented architecture and source trail

| Area | Evidence-backed description | Primary code |
| --- | --- | --- |
| Web/backend split | Next.js serves the interface and API routes; FastAPI serves embedding, search, system, and stream routers. The normal development command starts both. | [package.json](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/package.json), [server.py](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/scripts/server.py) |
| Camera input | The source manager supports a webcam and four configured DVR identifiers; DVR viewing uses a WebRTC/WHEP client, with MediaMTX and FFmpeg in the backend path. Four identifiers do not establish four-camera performance. | [manager.ts](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/lib/streams/manager.ts), [dvr.ts](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/lib/streams/dvr.ts), [mediamtx service](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/scripts/services/mediamtx_service.py) |
| Frame selection | The realtime page runs a browser detection loop and a separate periodic vision-analysis loop. A motion/anomaly/cooldown filter gates frames sent for analysis; the approximately 90% filtering figure in comments is an expectation, not a measured result. | [realtime page](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/app/pages/realtimeStreamPage/page.tsx), [frame filter](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/lib/frame-filter.ts) |
| Local vision hints | TensorFlow.js dynamically loads BlazeFace and pose-detection modules, with WebGL and CPU backend paths. The realtime code uses face and pose hints for the vision request. | [loader](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/lib/tensorflow-loader.ts), [realtime page](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/app/pages/realtimeStreamPage/page.tsx) |
| Event analysis | The server action sends a sampled frame and optional hints to an OpenAI vision model and requests structured events with description, event type, danger flag, pose category, and model-reported confidence. The committed default is `gpt-4o`; `OPENAI_MODEL` can override it. Model-reported confidence is not calibrated accuracy. | [actions.ts](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/app/pages/realtimeStreamPage/actions.ts) |
| Retrieval index | Python uses `jinaai/jina-clip-v2` for image and text embeddings, Qdrant for vector storage/search, and JPEG thumbnails stored separately. The ingestion service uses SSIM near-duplicate checking. | [Jina service](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/scripts/services/jinaai_service.py), [Qdrant service](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/scripts/services/qdrant_service.py), [embed router](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/scripts/routers/embed.py), [dedup service](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/scripts/services/dedup_service.py) |
| Search | Text or image queries embed into the Jina space and search Qdrant; text results can receive an OpenAI Boolean visual relevance filter that retains vector order. Its executable default model is `gpt-4o` (overridable), despite older `gpt-4o-mini` comments. The committed text/image score thresholds (`0.13`/`0.30`) are explicitly labeled testing values. The reranker returns vector candidates when unavailable or on error, so do not claim every result is visually confirmed. | [search router](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/scripts/routers/search.py) |
| Persistence | SQLite stores clips, alerts, and chat sessions/messages; Qdrant stores indexed frame vectors. Supabase is used for web authentication. A database row or index point is not proof that all video evidence is retained. | [SQLite schema](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/utils/db/index.ts), [Supabase server client](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/utils/supabase/server.ts) |
| Alerts and assistance | Dangerous events invoke email, Telegram, and WhatsApp routes independently; delivery depends on provider configuration and request success. Single-stream code checks selected persistence/notification responses and surfaces failures; multi-camera code still has silent catches. Neither proves recipient receipt. A chat route uses recent event context for operator questions. | [realtime page](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/app/pages/realtimeStreamPage/page.tsx), [email route](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/app/api/send-email/route.ts), [chat route](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/app/api/chat/route.ts) |
| Operator views | The app includes realtime, multi-camera, library, search, statistics, health, and upload pages. Health checks report service and dependency readiness; they are not end-to-end accuracy tests. | [pages](https://github.com/obiwankenobi699/Nazar-AI/tree/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/app/pages), [health route](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/app/api/health/route.ts) |

### Mobile scope

The separate repository is an Expo/React Native app with a camera view, a periodic analysis loop, local notifications, and a Supabase helper module. Its login screen currently uses placeholder credential checking rather than the Supabase helper, the notification screen loads demo entries when empty, and AI analysis can return mock events when an image or key is unavailable. Its AI helper reads an `EXPO_PUBLIC_` API key and enables browser-style client SDK access in development; do not describe this as a secure production backend integration. The main repository also contains a `hawkwatch-mobile/` tree and documents its mobile integration as an open issue. [Mobile live view](https://github.com/obiwankenobi699/nazarai-mobile/blob/1d5448becfb8fb5b0cac568fbde2c8021732661e/app/%28tabs%29/live.tsx), [login](https://github.com/obiwankenobi699/nazarai-mobile/blob/1d5448becfb8fb5b0cac568fbde2c8021732661e/app/%28auth%29/login.tsx), [AI helper](https://github.com/obiwankenobi699/nazarai-mobile/blob/1d5448becfb8fb5b0cac568fbde2c8021732661e/lib/aiDetection.ts), [notifications](https://github.com/obiwankenobi699/nazarai-mobile/blob/1d5448becfb8fb5b0cac568fbde2c8021732661e/app/%28tabs%29/notifications.tsx), [mobile issue in main repo](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/docs/bugs/mobile/BUG-024.md).

## Limits and contradictions to resolve before drafting results

- **Supplied sample and proposed architecture:** The local `sample-and-guide/IEEE{Research paper }.pdf` is a formatting/topic example, not evidence for DRISHTI AI performance. Its unsupported percentages must not be reused. `sample-and-guide/nazar_ai_Architectire.md` proposes a YOLO-class edge detector, learned per-camera baseline, operator-feedback training, and cross-camera correlation. These are not implemented at the pinned web/backend commit. The implemented local tier uses BlazeFace, MoveNet, and a heuristic `FrameFilter`; no weight fine-tuning script or trained checkpoint was found.
- **Different live-loop schedules:** The single-stream page runs a roughly 10-Hz local detection throttle, 3-s analysis interval, and strict `>30`-s forced check. Multi-camera `CameraSlot` limits local inference to roughly 3 Hz, runs analysis every 10 s, and uses a strict `>60`-s forced check. [Single stream](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/app/pages/realtimeStreamPage/page.tsx), [multi-camera slot](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/components/CameraSlot.tsx).
- **Observed synthetic gate behavior:** The paper repo's `benchmarks/filter-benchmark.mjs` loads the pinned TypeScript filter from Git and runs deterministic 160-by-90 fixtures with 120 simulated 3-s opportunities each. It sent 0/120 static, 1/120 motion-only, and 119/120 repeated low-body-pose fixtures. The first motion-only send occurs while the adaptive motion baseline develops. Results are in `benchmarks/filter-results.json`. The forced-call wrapper, camera capture, models, network, and alerts are excluded. These are test-harness outcomes, not event accuracy or field performance.

- **Product claims versus demonstrated performance:** README descriptions of threat prevention, low false positives, and immediate response are product goals or qualitative claims. No benchmark dataset, confusion matrix, measured detection latency, or controlled comparison is established by those descriptions. [README](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/README.md).
- **Older docs versus current code:** The older [AI pipeline note](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/docs/architecture/ai-pipeline/ARCH-ai-pipeline.md) names SigLIP, ChromaDB, and Gemini; committed services use Jina CLIP v2 and Qdrant, with an OpenAI rerank path. The [Search V3 note](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/docs/architecture/search/search-arch-v3.md) contains both proposed production thresholds and testing thresholds; cite executable values as current configuration.
- **Model specificity:** Different routes can select different OpenAI models. The realtime action defaults to `gpt-4o`, the chat route specifies `gpt-4o-mini`, and environment variables can alter some calls. State the model per component and evaluation run, rather than claiming one model powers the entire system. [Realtime action](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/app/pages/realtimeStreamPage/actions.ts), [chat route](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/app/api/chat/route.ts).
- **Upload path:** The upload page samples a local video at three-second intervals and can save a clip through the database route. The separate `/api/analyze` and `/api/upload` endpoints return mock data or a placeholder; do not describe them as full forensic upload services. [Upload page](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/app/pages/upload/page.tsx), [analyze route](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/app/api/analyze/route.ts), [upload route](https://github.com/obiwankenobi699/Nazar-AI/blob/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4/app/api/upload/route.ts).
- **Deployment and privacy:** No production field trial, consent protocol, demographic assessment, or regulatory compliance proof is in this baseline. These require explicit evidence before manuscript claims. Do not use identifiable footage in figures without permission.

## Evaluation needed for a defensible system paper

1. **Research question and dataset:** Define event classes and negatives, source and permission for footage, train/test separation if any, number of clips/frames, camera conditions, ground-truth labeling procedure, and privacy handling.
2. **Detection:** Measure event-level precision, recall, F1, false alerts per camera-hour, missed-event rate, and time from event onset to alert. Define how `isDangerous` and event types map to ground truth.
3. **Retrieval:** Create labeled text and image queries; report Recall@K, Precision@K or mAP, plus failure cases. Compare with an explicit baseline and test the effect of the visual reranker and chosen score thresholds.
4. **System costs:** Measure per-camera frame gate pass rate, model calls, embedding and search latency, end-to-end alert delay, compute/memory use, and API cost under specified hardware/network conditions; repeat across webcam and DVR inputs.
5. **Robustness and ethics:** Test lighting, occlusion, camera angle, multi-camera load, service outages, and notification failures. Document false positives, human review, data retention, consent, and risks of automated surveillance decisions.

Until those runs are recorded, mark the relevant outcomes `Not measured` in tables; distinguish analytical models from observed results. Keep raw results, scripts, configuration, model versions, hardware, dates, and an explanation of statistical treatment with the paper artifacts.

## IEEE source links for later authoring

- [IEEE conference authoring tools and official templates](https://conferences.ieeeauthorcenter.ieee.org/write-your-paper/authoring-tools-and-templates/)
- [IEEE conference paper structure guidance](https://conferences.ieeeauthorcenter.ieee.org/write-your-paper/structure-your-paper/)
- [IEEE conference publishing information](https://events.ieee.org/planning-basics/ieee-conference-publications/publishing-information-for-ieee-conference-authors/)

These describe preparation and formatting, not peer review or acceptance. Once the target venue is selected, check its current template, page limit, anonymization, disclosure, and submission rules.


## Extended manuscript audit and reproducibility (9 December 2026)

Both baseline objects were re-read. The main local HEAD matches `c508ad9`; the mobile checkout's current HEAD differs, so mobile claims were checked using `git show 1d5448b:<path>` and the GitHub connector at that revision. No uncommitted product behavior was incorporated. GitHub's pinned docs home was read through the connected tool. No Nazar AI-specific MCP tool was exposed in the session. The sample PDF and architecture brief were inspected; neither supplies DRISHTI AI performance results.

### Additional verified implementation details

All paths below are relative to [the pinned main tree](https://github.com/obiwankenobi699/Nazar-AI/tree/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4), unless stated otherwise.

| Finding | Classification | Source and exact boundary |
| --- | --- | --- |
| DVR media and signaling differ | Implemented/configuration-dependent | `lib/streams/dvr.ts`, `app/api/stream/[id]/whep/route.ts`, `scripts/routers/stream.py`, `scripts/generate-mediamtx-config.py`: WHEP signaling proxies; configured FFmpeg H.264 transcode and MediaMTX media delivery. |
| Gate order and state | Implemented | `lib/frame-filter.ts`: warmup then motion rejection, then scoring, then cooldown. Emergency evidence does not bypass the initial motion gate. No-motion early returns do not reset stored `bodyLowStreak`, despite a zero in that return's debug object. |
| Coverage is conditional | Implemented | `app/pages/realtimeStreamPage/page.tsx` and `components/CameraSlot.tsx`: counter increments before rejection; fourth-opportunity indexing runs only after accepted/forced selection and with pose keypoints. It is not independent full-scene coverage. |
| Forced timer is separate | Implemented | Same callers: strict `>30000`/`>60000` conditions; timestamp updated at forced selection, not successful response; ordinary gate sends do not reset it. |
| Live-mode ingestion differs | Implemented | Single stream has ordinary limit 5, with required dangerous-image exception. Multi-camera has limit 3 and skips some event embedding when coverage already scheduled. A dangerous alert need not have a matching dangerous vector entry. |
| Ingestion ordering and thumbnail | Implemented | `scripts/routers/embed.py`, `scripts/services/jinaai_service.py`, `scripts/services/dedup_service.py`: vector computed before per-camera lock and SSIM check; force bypass; JPEG aspect-preserving bound 512×288, quality 80. Failed upsert attempts thumbnail cleanup. |
| Search branch semantics | Implemented/configuration-dependent | `scripts/routers/search.py`: image takes embedding precedence; text cache only; fetch up to min(3K,N), build at most 2K candidates, Boolean visual filtering for text, preserve vector order, truncate to K. Valid all-false response is empty; optional review failure returns vector candidates. |
| Cache | Implemented | `scripts/routers/search.py`: 600-s TTL, maximum 100 successful text-only entries, key includes index version, text, filters, K. Index mutations update version in `scripts/services/qdrant_service.py`. No measured 800-ms saving is claimed from a comment. |
| Index retention | Implemented | `scripts/services/qdrant_service.py`: default maximum 2000 points, oldest creation-time entries and thumbnails pruned after ingestion. Count bound, not days of video. |
| SQLite retention | Implemented | `utils/db/index.ts`: WAL, schema and migrations, 30-day cutoff for alerts/unpinned sessions, 24-h last-prune guard invoked at singleton initialization. Not a continuously scheduled daily prune or a universal 30-day policy. |
| Assistance | Implemented/configuration-dependent | `app/api/chat/route.ts` uses supplied events and `gpt-4o-mini`; `app/api/summary/route.ts` uses supplied key moments and `gpt-4o`. Neither independently reinspects video. |
| Authentication scope | Implemented with limitations | `utils/supabase/middleware.ts`: root/protected-prefix checks, early return for other paths; inspected APIs do not establish comprehensive authorization. No penetration-test claim. |
| Health | Implemented | `app/api/health/route.ts`: probes, environment-presence checks, heuristic score; not measured uptime/accuracy or successful external-provider authentication. |
| Mobile fallback | Prototype | Pinned `lib/aiDetection.ts`, `app/(auth)/login.tsx`, `app/(tabs)/notifications.tsx`, `app/(tabs)/live.tsx`: mocks can occur for absent image/configuration or API failure; placeholder login and demo notifications remain. |

### Calculation and experiment provenance

- `benchmarks/filter-benchmark.mjs` was rerun against the baseline on Node v26.13.1 / Intel Core i5-12450H. The exact counts remained **0, 1, 119 of 120**. The pre-existing recorded output reports 20-repetition medians of **110.626, 110.494, and 112.042 ms per 120 filter calls**. Those values now appear in the fixture-results table as isolated synthetic-filter timing; the simulated canvas and clock exclude the forced wrapper, camera, detectors, network, and all services. A verification rerun gave 109.136, 109.594, and 109.977 ms, showing modest timing variation without changing the exact decisions.
- `benchmarks/static-analysis.py` checks relevant source constants through Git and produces `benchmarks/static-results.json`. It makes **analytical calculations**, not field measurements: exact timer grid, initial forced opportunity at zero, interval `[0,3600)`, successful selected captures, no retries/jitter, no ordinary gate sends in forced-only cases.
- Derived forced periods: 33 s / 70 s; first-hour forced counts: 110 / 52; all-opportunity counts: 1200 / 360. Coverage-eligible counts under the additional nonempty-pose assumption: 28 / 13, before deduplication and failures.
- Historical tariff arithmetic uses the official OpenAI **1 October 2024** announcement, explicitly not current billing. The revised script uses documented low-detail image counts of 85 and 2833 tokens for the respective models and gives separate, explicit 1000-text/100-output token sensitivity examples. These are analytical, not observed DRISHTI AI expenditure.
- Energy points use assumed constant loads, not device ratings or measurements. Float32 vector payload arithmetic excludes database/index overhead, thumbnails, and model memory. Retention calculations use assumed aggregate successful stored-image rates.

### Verified external comparison sources

| Source | What it supports |
| --- | --- |
| [NoScope, PVLDB 2017](https://www.vldb.org/pvldb/vol10/p1586-kang.pdf) | Specialized binary-query cascades; published 265–15,500× real-time and reference-accuracy context; not DRISHTI AI speedup. |
| [CLIP, ICML 2021](https://proceedings.mlr.press/v139/radford21a.html) | Image/text representation approach and bibliography. |
| [Jina CLIP v2, revised 2025](https://arxiv.org/abs/2412.08802) | Multilingual multimodal representation; original submission December 2024 distinguished from revision. |
| [BlazeFace](https://arxiv.org/abs/1907.05047) / [MoveNet tutorial](https://www.tensorflow.org/hub/tutorials/movenet) | Published component context; no application latency or incident accuracy transfer. |
| [SSIM primary paper](https://live.ece.utexas.edu/publications/2004/zwang_ssim_ieeeip2004.pdf) | Structural image similarity method. |
| [Qdrant overview](https://qdrant.tech/documentation/overview/) | Vector/payload retrieval capability; product claims are verified in pinned code. |
| [UCF-Crime primary paper](https://openaccess.thecvf.com/content_cvpr_2018/papers/Sultani_Real-World_Anomaly_Detection_CVPR_2018_paper.pdf), [author institution metadata](https://stars.library.ucf.edu/scopus2015/10160/) | 1900 videos, 128 hours, 13 anomalies; bibliography pages 6479–6488. Dataset was not run in this study. |
| [MLCommons inference](https://mlcommons.org/benchmarks/inference-datacenter/) | Whole-system wall-power measurement boundary; no MLPerf submission/certification claimed. |
| [OpenAI historical tariff](https://openai.com/index/api-prompt-caching/) | Dated 2024 prices for named model snapshots, used only for an illustrative calculation. |

### Authoring and remaining submission requirements

The manuscript has 10 numbered main sections and separate end matter, with source-traceable vector diagrams, linked IEEE citations, and PDF bookmarks. It remains an extended draft, not an accepted or submission-ready paper. The three author names and contact emails have been supplied; the user directed use of Raj Kumar Goel Institute of Technology, Ghaziabad, in the author blocks. Individual enrollment, detailed contribution assignments, conflicts/funding, author approval, acknowledgment approval, venue length/anonymization, and applicable ethics requirements remain unconfirmed. No declaration of no conflicts, institutional exemption, or unanimous approval is included. Real-world accuracy, reliability, power, and actual provider costs remain unmeasured.

Build: `tectonic main.tex` (or the locally available `/tmp/tectonic main.tex`). Times New Roman is required for the body, with standard Times small caps supplied for the missing font shape. The only runnable repository checks are the filter harness, static analysis, and LaTeX build; no project formatter/linter configuration exists. Visual inspection and PDF link/outline checks accompany the build. IEEE PDF eXpress cannot be run without the target venue's conference access details.

Current validation: 17-page PDF, 9 vector figures, 12 tables, 120 PDF links (39 external); no overfull boxes or unresolved references. Some underfull boxes remain, mostly around long model identifiers and bibliography links. All extracted text lies within page bounds. The filter and revised static calculations were rerun; the four storage/cache contracts were executed earlier on the same pinned source. Host Fontconfig emits configuration diagnostics outside the TeX log.

## Revision audit (11 December 2026)

- **Implemented / executed:** The same pinned `FrameFilter.evaluate` fixture run records 0/120, 1/120, and 119/120 acceptances. `benchmarks/pipeline-tests.py` executes pinned ingestion, SSIM, Qdrant pruning, and versioned cache code in isolation with a deterministic encoder; four contracts pass in `benchmarks/pipeline-results.json`. The encoder stub does not establish Jina or remote-model quality.
- **Proposed / modeled:** No Qwen2.5-VL serving path or checked checkpoint exists at `c508ad9`. The local scenario assumes 150 W incremental draw, 3 s inference, and US$0.15/kWh, excluding idle power and hardware. Forced-only 110 calls/hour is a floor under the ideal single-stream schedule; 1200 all-opportunity calls/hour is the ceiling. Hosted cost rows count low-detail image tokens only, then the text derives prompt/output terms. Comparability of event quality remains unverified.
- **Author data:** The manuscript now uses the supplied three email addresses and Raj Kumar Goel Institute of Technology, Ghaziabad, Uttar Pradesh, per the author's latest direction. Individual affiliation and author approval, mentor acknowledgment, conflict declaration, venue/anonymization rules, and any footage permission remain to be confirmed.
- **Unmeasured:** No permissioned webcam recording, provider usage log, smart-plug trace, frozen labeled 200-image index, or public Zenodo DOI was supplied or created. The manuscript labels those outcomes `Not measured` and does not infer field accuracy or operational savings from component tests.
- **References:** Zhu et al., NeurIPS 2024 Datasets and Benchmarks Track is a primary survey source for the Introduction. RKGIT's official institute disclosure verifies the college and Ghaziabad location; it does not verify each author's enrollment.

## Author and local-model revision audit (11 December 2026)

- The user explicitly directed a four-author layout with Rajesh Kumar below Mukul Mishra and Gaganjot Kaur below Yuvraj Sharma. The user later identified Mukul as lead and principal contributor, Yuvraj as the next contributor, Rajesh as a smaller contributor, and Gaganjot as mentor. RKGIT's current CSE faculty profile lists Dr. Gaganjot Kaur as an associate professor in that department: https://www.rkgit.edu.in/Departments/courses/btech/cse/Faculty%20Profile/ . A publicly listed 2025 RKGIT conference program associates `gaganjot28784@gmail.com` with her: https://aece2025.rkgitedu.in/wp-content/uploads/2025/11/Website-Schedule.pdf . Confirm preferred submission contact and each detailed contribution role before submission.
- The official Qwen repository identifies `Qwen2.5-VL-3B-Instruct` as a 3B-class instruction-tuned vision-language model. Its pinned configuration at `de2d1939c63683578824ad657aa31af7042a7731` specifies language hidden size 2048, 36 language layers, vision depth 32, and image patch size 14. This is a concrete fine-tuning base, not proof of a DRISHTI AI adapter or inference run. The pinned Nazar AI source contains no fine-tuning job or checkpoint. A search of local project and model-cache file names found no Nazar-specific adapter or training record; an unrelated `Verif.ai` detector checkpoint was excluded. The current laptop GPU reports 4096 MiB; no claim is made that the unquantized 7.52 GB Qwen repository fits it.

## Executed component replay and usage probe (11 December 2026)

Author contact correction: the corresponding user's latest instruction gives Yuvraj Sharma's manuscript email as `codewyuu@gmail.com`, superseding the older address recorded in project coordination instructions. The user subsequently supplied the relative contribution order, identified Gaganjot Kaur as mentor, and requested separate architecture and manuscript-work entries for each contributor. The manuscript uses this user-directed distribution; detailed individual tasks and approval by all authors still require confirmation. The supplied example image describes a different blockchain paper and names Yash Bahuguna rather than Rajesh Kumar.

| Claim | Evidence and exact boundary | Classification |
| --- | --- | --- |
| The pinned browser gate can be replayed on bundled video | `benchmarks/video-benchmark.mjs` loads `lib/frame-filter.ts` from `c508ad9` by `git show`, serves pinned `public/videos/*.mp4`, and runs the installed BlazeFace and MoveNet Lightning browser bundles. Filter state resets for each clip. Pose inference is synchronized to seeks, unlike the production asynchronous perception loop. | Executed component replay |
| Three-second selection | `benchmarks/video-results.json`: 14 clips, 720.20898 s total; 246 sampled opportunities, 36 filter accepts, 24 forced checks, 57 in the union. Median combined face/pose time 140.65 ms; median filter time 0.70 ms. | Measured on bundled clips, not event accuracy |
| Ten-second selection | `benchmarks/video-results-10s.json`: 80 opportunities, 16 filter accepts, 17 forced checks, 30 in the union. Median combined face/pose time 126.65 ms; median filter time 0.65 ms. | Measured on bundled clips, not event accuracy |
| Remote token usage | `benchmarks/api-usage.mjs` transpiles and executes pinned `app/pages/realtimeStreamPage/actions.ts::detectEvents` with a procedural 128×128 PNG, using the configured API key without saving it. `benchmarks/api-usage-results.json`: two successful tool calls per model; `gpt-4o` 411 input/40 output tokens on each, `gpt-4o-mini` 3159 input/41 output on each; the latter's second response reports 3072 cached input tokens. | Measured provider response usage, not invoice charge or event quality |

The 14 MP4 clips are present in the private product tree at the pinned revision. No provenance, license, independent onset/offset labels, or verified permission record was found. The paper repository stores hashes and counters, not video frames. A reviewer needs controlled access to the private source and clips to rerun the replay; the artifact is not independently reproducible from public files. No Zenodo DOI has been invented. The four synthetic requests did not use footage. The 2024 tariff calculations in the paper are illustrative, not current billing. A provider usage/billing export and wall-power trace were not available for this run.

Two modern primary scholarly sources were added to the literature review: Zanella et al., LAVAD, CVPR 2024, and Maaz et al., Video-ChatGPT, ACL 2024, pp. 12585–12602, DOI `10.18653/v1/2024.acl-long.679`. The comparison is task-based; neither paper's metric is presented as a DRISHTI AI result. Private product GitHub links were removed from the manuscript bibliography to make the draft anonymizable; implementation provenance remains in this internal evidence map.

## Paired selection analysis (13 December 2026)

Both pinned revisions resolved locally. Rechecked the live predicates in
`c508ad9:app/pages/realtimeStreamPage/page.tsx` (466–511) and
`c508ad9:components/CameraSlot.tsx` (325–349). Both increment before rejection,
then require a multiple of four and nonempty pose keypoints for background
eligibility. The separate event path is outside this comparison.

- **Measured from existing traces.** `benchmarks/selection-analysis.py` matches
  the 14 clip hashes across the two saved replays. Of 21 and 14 additional
  forced selections, 14 in each schedule were at clip start. Excluding those
  first rows leaves 43/232 and 16/66 selected. Five clips at each interval
  have gate acceptances. The replay recreates FrameFilter and clears the
  previous pose hint and forced timer per clip. It reuses the MoveNet instance
  without an explicit smoothing reset. The simulated clock also persists
  between clips until the first sampled frame resets it.
- **Derived policy comparison.** `benchmarks/selection-results.json` records
  paired counts by hash. With first periodic position four, requiring live
  selection leaves 9 of 25 candidates (4 vs. 7 clips) at 3 s and 2 of 7
  (1 vs. 5 clips) at 10 s. Positions one through three are sensitivity
  scenarios. Independent indexing is hypothetical. No index was written or
  queried in this analysis. No new video decoding or provider calls occurred.
- **Regression rerun.** The three filter counts (0, 1, 119) and four local
  pipeline contracts passed again. The original reported timings are unchanged.

### Clock correction and controlled trials

The archived paper runner at 4582bde constructs FrameFilter before rewinding
the simulated clock. The pinned filter stores Date.now() at construction and
adds zeros to the adaptive history while elapsed time is below 1500 ms.
Reconstructed warmup includes 150/246 and 53/80 rows, with nine entire clips
per schedule. These traces cannot estimate normal operation. Restricting
phase four to later rows yields 7/12 and 2/3 without repairing history.
The updated runner resets before construction and marks new outputs.

Measured in 18 deterministic pairs using the pinned filter and synthetic
inputs only (filter-benchmark.mjs --clock-test, clock-results.json). The
five-tick offset increased motion-only acceptances from one to three or six.
An initial assertion assuming monotonic suppression failed. The revised
check captures this exploratory finding. With 11 ticks of offset the
low-body fixture fell from 11 to zero at both intervals. No new video or
end-to-end evaluation is claimed.

### Synthetic initialization figure and post hoc check (16 December 2026)

- **Measured.** Replaying the pinned filter with `--clock-test` reproduced
  `benchmarks/clock-results.json` byte for byte. The 120-observation
  fixtures also reproduced 0, 1 and 119 acceptances. No video was rerun.
  Run `/usr/bin/python3 figures/initialization.py` with Pycairo to render
  the PDF. The script checks the static zeros and paired pose counts.
- **Derived after inspecting the trials.** In each 12-observation run,
  warmup contributes w = offset + 1 zeros for reset after construction,
  or w = 1 for reset before construction. Alternating images then give
  mean j/(w+j) on the j-th subsequent observation. The motion-only score
  is round(min(30, 12(w+j)/j)). Apply the threshold of 22 and a minimum
  six-second gap between acceptances. Static inputs never pass motion.
  Supplied low-body hints qualify on all 12-w changed observations, with
  repeated low-body evidence bypassing cooldown after the first.
  These rules reproduce both counts in all 18 pairs. This is an internal
  consistency check on deterministic fixtures, not independent validation.

### Synthetic onset sweep and offline checks (16 December 2026)

- **Measured on generated arrays.** Node v26.15.0, pinned web revision
  c508ad9, TypeScript filter loaded from Git. See
  [method](benchmarks/README.md), [implementation](benchmarks/filter-benchmark.mjs)
  and [counts](benchmarks/comparison-results.json). The 3468 runs are
  two schedules times three change levels times two pose conditions times
  289 onset positions. Excluding the first row is a second analysis of the
  same runs. The sweep does not contain video, predicted poses or event labels.
- **Derived from recorded counts.** The live rows of the matched-budget table
  use totals.live.hits with low=false and after=false. Random means divide
  totals.random.hits by 100. Delay is delaySum/hits. The indexing table
  uses phases[3] at percent=2. Differences count added candidate opportunities,
  never writes or search hits. The onset graph reads the neutral miss lists.
- **Post hoc explanation.** In the pinned filter, updateBaseline includes the
  current change, and the adaptive denominator is used only above 0.001.
  At 2% motion, 19 prior zero observations make the mean exactly 0.001.
  The first affected ten-second timestamp is 190 s. The complete set of
  72 missed starts agrees with the independent grid calculation in
  [evaluation-tests.py](benchmarks/evaluation-tests.py). This is the
  implemented fallback behavior, not evidence that a production fix improves
  task accuracy.
- **Regression checks.** The four pinned ingestion and cache contracts
  reproduced pipeline-results.json using cached dependencies. The original
  archived-trace analysis and clock trials also reproduced their JSON.
- **Implemented, unverified on video.** The replay now requires an explicit
  media directory, creates a fresh smoothed MoveNet instance per clip and
  supports reverse order. Analysis checks both directions with timing
  fields excluded. Positive and deliberately mismatched trace fixtures
  exercise the checker. No detector rerun or public-dataset evaluation
  occurred. Historical clips remain excluded from new runs.
- **Planned.** Labeled tracks, event delay and accuracy, retrieval relevance,
  recording-group uncertainty, real detector order checks, access-control
  remediation and submission approvals remain unverified. The working
  manuscript supersedes the extended resource discussion above.

### Local annotation adapter

The preparation and labeled-analysis scripts implement a future study.
An offline 300-frame FFmpeg test pattern and generated XML verified one
conversion, an interval at frames [40,200), and reachability on two mock
decision grids. Unit tests cover discontinuous labels, a frame-count mismatch,
a zero budget, grouped calculations on fixtures and an order mismatch.
No CAVIAR performance, detector inference, or real-video confidence interval
is supported by these checks. The source catalog is the University of
Edinburgh CAVIAR project linked in the benchmark guide.

### Continuous denominator experiment (16 December 2026)

- **Prototype.** Only the study harness replaces the low-mean fallback
  with motion divided by max(mean, 0.001). The pinned product is unchanged.
  The test followed the earlier onset sweep. No literature priority is claimed.
- **Measured on synthetic inputs.** [Study code](benchmarks/robustness.mjs)
  and [results](benchmarks/robustness-results.json) cover 8400 quiet and
  3200 perturbation or negative trials with both filters per trial.
  The 2% / 12 s quiet cell yielded 72 versus 240 hits at 2202 versus
  2412 selections. Negative controls yielded 3843 versus 4003 selections.
  The independent test derives quiet hits and total delays from the grid.
- **Scope.** The four panels in figures/robustness.pdf use the stored
  JSON via figures/robustness.py. The matched counts apply separately to
  each filter's offline comparators. There was no labeled video evaluation.
