# Nazar AI — Pipeline v2 (cascade + edge/cloud split + feedback loop)

```
                              IP CAMERA(S)
                          ┌───────┬───────┬───────┐
                          │ CAM-1 │ CAM-2 │ CAM-N │
                          └───┬───┴───┬───┴───┬───┘
                              │  RTSP │       │
                              ▼       ▼       ▼
╔═══════════════════════════════════════════════════════════════════════╗
║  EDGE  (on-prem / near-camera box — low latency, works if net is down) ║
║                                                                        ║
║   ┌─────────────┐                                                     ║
║   │Video Decode │  per-camera decode, timestamp sync                  ║
║   └──────┬──────┘                                                     ║
║          │ ALL frames                                                 ║
║          ▼                                                            ║
║   ┌─────────────────────┐                                             ║
║   │  FAST PERCEPTION      │  cheap detector + tracker, runs on 100%    ║
║   │  (YOLO-class + track) │  of frames — this is the "tripwire" tier   ║
║   └──────────┬───────────┘                                            ║
║              │                                                        ║
║              ▼                                                        ║
║   ┌───────────────────────────┐        ┌───────────────────────────┐ ║
║   │ PER-CAMERA BASELINE MODEL │◀──────▶│ FRAME / EVENT FILTERING    │ ║
║   │ learned "normal" for THIS │        │ STITCH/BOLT-like temporal  │ ║
║   │ camera (traffic, lighting,│        │ grouping · dedup · debounce│ ║
║   │ typical objects/zones)    │        │ → candidate segments only  │ ║
║   └────────────▲──────────────┘        └──────────────┬─────────────┘ ║
║                │ updates baseline                      │              ║
║                │ (see feedback loop below)      relevant temporal      ║
║                │                                   segments only       ║
╚════════════════│═════════════════════════════════════│═══════════════╝
                 │                                      │ (only flagged
                 │                                      │  clips leave
                 │                                      │  the edge)
                 │                                      ▼
╔════════════════│══════════════════════════════════════════════════════╗
║  CLOUD  (expensive compute — only sees the small filtered fraction)   ║
║         │                                                              ║
║         │                          ┌───────────────────────┐          ║
║         │                          │  VIDEO VLM            │          ║
║         │                          │  (Qwen / InternVL /    │          ║
║         │                          │   proprietary VLM)     │          ║
║         │                          └───────────┬────────────┘          ║
║         │                                      ▼                       ║
║         │                          ┌───────────────────────┐          ║
║         │                          │ EVENT UNDERSTANDING    │          ║
║         │                          │ + confidence scoring   │          ║
║         │                          └───────────┬────────────┘          ║
║         │                     ┌────────────────┼────────────────┐      ║
║         │                     ▼                ▼                ▼      ║
║         │                  FALL           VIOLENCE          OTHER      ║
║         │               detected          detected         events     ║
║         │                     └────────────────┼────────────────┘      ║
║         │                                      ▼                       ║
║         │                    ┌─────────────────────────────┐          ║
║         │                    │ CROSS-CAMERA CORRELATION     │          ║
║         │                    │ stitch same incident across  │          ║
║         │                    │ CAM-1..CAM-N + badge/PACS data│          ║
║         │                    └───────────────┬───────────────┘          ║
║         │                                    ▼                          ║
║         │                          ┌───────────────────┐               ║
║         │                          │   EVENT DATABASE   │               ║
║         │                          └─────────┬───────────┘               ║
║         │               ┌────────────────────┼────────────────────┐    ║
║         │               ▼                    ▼                    ▼    ║
║         │           ┌────────┐          ┌─────────┐         ┌─────────┐║
║         │           │ ALERT  │          │ SEARCH  │         │ REPORTS │║
║         │           │(push/  │          │(NL query│         │(trends, │║
║         │           │ email/ │          │ → clip) │         │ occup., │║
║         │           │ SMS)   │          │         │         │ safety) │║
║         │           └───┬────┘          └─────────┘         └─────────┘║
╚═════════│═══════════════│════════════════════════════════════════════╝
          │               │
          │               ▼
          │      ┌──────────────────────────┐
          │      │ OPERATOR REVIEW           │
          │      │ confirm / dismiss alert   │
          │      └────────────┬───────────────┘
          │                   │ labeled feedback
          └───────────────────┘
          (feeds BACK into the per-camera baseline model on the edge —
           this loop is what actually drives false-alert reduction and
           lets accuracy hold steady even as frames get filtered harder)
```

## What each new piece buys you (vs. v1)

- **Edge/Cloud boundary** — only the small filtered fraction of video ever leaves the site. This is the actual cost lever, not the cascade alone.
- **Per-camera baseline model** — turns "is this frame interesting" into a learned, camera-specific question instead of a generic threshold. Same fast detector, smarter gate.
- **Feedback loop (Operator Review → Baseline)** — closes the loop. Without this, your filter stays fixed and accuracy erodes over time as scenes drift (new furniture, seasonal lighting, construction, etc.). With it, the filter gets *more* selective and *more* accurate simultaneously — which is how you keep accuracy while compute keeps dropping.
- **Cross-camera correlation** — one real-world incident often crosses multiple camera FOVs; without this step you'd log it as N disconnected events instead of one.
