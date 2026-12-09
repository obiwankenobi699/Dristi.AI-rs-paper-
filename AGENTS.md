# DRISHTI AI research-paper instructions

## Purpose and names

- This repository is for an IEEE-style research paper about **DRISHTI AI**, an AI-assisted camera monitoring and footage-retrieval system. The implementation repositories retain their original Nazar AI names; use **DRISHTI AI** in manuscript prose, figures, captions, and the title.
- Write a **system implementation paper**. Explain what was built, how it works, and its limitations. Add experimental results only after a documented evaluation has been run.
- Read [evidence-map.md](evidence-map.md) before drafting or revising a technical claim. Update that map when the source implementation or evidence changes.

## Sources and claim discipline

- Baseline web/backend source: private [`obiwankenobi699/Nazar-AI`](https://github.com/obiwankenobi699/Nazar-AI) at commit [`c508ad9dc9d49997286293a27ac3cb1b7ea41cb4`](https://github.com/obiwankenobi699/Nazar-AI/commit/c508ad9dc9d49997286293a27ac3cb1b7ea41cb4). Baseline mobile source: private [`obiwankenobi699/nazarai-mobile`](https://github.com/obiwankenobi699/nazarai-mobile) at commit [`1d5448becfb8fb5b0cac568fbde2c8021732661e`](https://github.com/obiwankenobi699/nazarai-mobile/commit/1d5448becfb8fb5b0cac568fbde2c8021732661e).
- The main repository has `docs/` architecture, version, decision, and bug notes. Use these to locate and interpret behavior, then verify every current-state claim against code at the baseline commit. Some older docs describe replaced models and databases.
- The local main checkout at `/home/mukul/Main/Projects/NAZAR_AI/` contains uncommitted work. Label any local-only behavior as such; do not merge it into the committed baseline without updating the evidence map and recording a new commit.
- Classify each statement as **implemented**, **configuration-dependent**, **prototype**, **planned**, **documented but unverified**, or **measured**. Code presence proves an implementation path, not detection accuracy, reliability, deployment readiness, or real-world benefit.
- Do not invent datasets, sample sizes, confusion matrices, precision, recall, F1, latency, throughput, costs, or comparative advantages. Retain explicit `TODO: measure` markers until results and methods are available. Do not turn README use cases or roadmap text into experimental findings.
- Treat the separate Expo mobile app and the `hawkwatch-mobile/` copy in the main repository as prototypes unless integration and end-to-end behavior are verified. Note placeholder authentication, demo notifications, and mock event fallback when discussing them.
- For related work and contextual statistics, find primary scholarly or institutional sources and verify each citation. Code links in the evidence map establish implementation provenance; they do not replace scholarly references in the paper. Never fabricate a DOI, bibliography entry, quote, or page number.
- Do not copy secrets, private footage, personal data from runtime databases, or API keys into this repository or the manuscript.

## Authors and acknowledgments

| Role | Name | Supplied affiliation | Email |
| --- | --- | --- | --- |
| Corresponding author | Mukul Mishra | B.Tech in Computer Science & Engineering, A.K.T.U., Delhi, India | mukulmishra795@gmail.com |
| Author | Yuvraj Sharma | B.Tech in Computer Science & Engineering, A.K.T.U., Delhi, India | 266cse2324@rkgit.edu.in |
| Author | Rajesh Kumar | B.Tech in Computer Science & Engineering, A.K.T.U., Delhi, India | rathore63raj@gmail.com |

- Dr. Gaganjot Kaur is the mentor. Place her in a proposed acknowledgment only after the authors approve the wording and confirm the venue's rules. Do not add her to the author block without an explicit authorship decision.
- Student IDs are internal coordination data and do not belong in the IEEE author block unless a college requirement explicitly calls for them. Confirm the formal institutional name and author affiliations before submission.

## IEEE manuscript workflow

- Use the official [IEEE conference LaTeX template](https://conferences.ieeeauthorcenter.ieee.org/write-your-paper/authoring-tools-and-templates/) in `IEEEtran` **conference** mode. The official [conference paper structure guidance](https://conferences.ieeeauthorcenter.ieee.org/write-your-paper/structure-your-paper/) covers title, abstract, introduction, methods, results and discussion, conclusion, acknowledgments, and references. A chosen conference's author instructions supersede this generic starting point.
- Prepare the paper in LaTeX and deliver a compiled PDF alongside its source. Keep figures legible in the two-column layout, use numbered IEEE citations, and remove all template guidance text before submission. Use the venue's page limit and anonymization rules once known; do not guess them.
- Draft a specific research question and contribution, then system architecture and reproducible methods. Separate prior work from implementation. The abstract must reflect actual methods and results; IEEE's general conference guidance specifies a single paragraph of up to 250 words and 3–5 keywords.
- Compile with `tectonic main.tex` (which also runs BibTeX) or `latexmk -pdf -interaction=nonstopmode -halt-on-error main.tex` when available. The source uses the locally installed Times New Roman font through `fontspec`; install that font or select an equivalent Times-compatible font before rebuilding elsewhere. Check the PDF visually, inspect compilation warnings, and validate references. The first build may download TeX packages.
- Do not describe a paper as IEEE-published or IEEE-approved merely because it uses an IEEE template. Submission, review, and acceptance are separate steps.

## Before calling a draft complete

1. Recheck both repository baselines and every technical claim in `evidence-map.md`.
2. Cite external claims and related work with verified primary sources; make figures and tables traceable to data or code.
3. Confirm Rajesh Kumar's affiliation and email, all author approvals, mentor acknowledgment, venue, and any ethics or footage-permission requirements.
4. Run the LaTeX compiler, resolve errors and substantive warnings, inspect the PDF, and report any checks that could not run.
