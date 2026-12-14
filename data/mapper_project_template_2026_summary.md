# mapper-project-template: 2026 activity

Source: `data/all_prs_detailed_qgis.csv`, filtered to `base.repo.name == mapper-project-template` and `merged_at` in 2026 → `data/mapper_project_template_2026.csv`.

The CSV has no `created_at`, so the year comes from `merged_at`. That means only merged PRs are counted. The 164 open or closed-unmerged mapper PRs have no date and are left out.

## Totals

- **460 PRs merged** in 2026 (2024: 117, 2025: 345), so roughly a third more than last year.
- 1,490 commits, +192k / −122k lines. Median PR size is about 92 lines changed.
- 27 of the 460 are `dp-actions` bot PRs (`build: update environment.yml`).
- Busiest months: October (56) and November (52). Quietest: September (26).
- Top authors: WillBriggs-SI 159, stuartbrown4 65, nestorSag 58, magdalena90 44, rob-webster 39.

## PRs by conventional-commit type

Each PR gets the type of its first conventional commit. Follow-up commits like "fix: copilot comments" are skipped.

| Type | PRs |
|---|---|
| feat | 125 |
| fix | 116 (+1 `bug:`) |
| chore | 90 |
| refactor | 58 |
| build | 30 |
| perf | 15 |
| docs | 11 |
| ci | 4 |
| test | 1 |
| no prefix | 9 |

Counted across all commits instead: fix 398, chore 398, feat 296, refactor 163, no prefix 107.

## What happened, in plain language

**Q1: decoupling and new model capabilities.** The template moved away from the monolithic `space-intelligence` package toward smaller libraries (`si.cluster`, `si.bbox`, sidepot for stacks) and dropped `si-predict`/datacube references. Deep learning was added: PyTorch models, ONNX conversion of all models, a ViT segmentation architecture, and a delta transformer for LaMa. RiskMapper joined the template. Config handling was reworked to use Hydra, with dedicated config parsers and a custom resolver. CODEOWNERS changed many times.

**Q2: pipelines, tooling and environments.** Pixel extraction became a script, with retries and protection against race conditions. A batch-predict dashboard, an AzureML runner for DL training and a guided project-setup script were added. Ice-farm code came into the template. In June, **pixi** arrived as the environment manager. A large number of config-key and path fixes followed the config refactor.

**Q3: sampling and training-data quality.** The work focused on automatic and UMAP-based sample generation, proportional and manual sample weighting, the BGM workflow, LaMa training-geometry gathering for PT classes, and `max_pixels_per_geom_id` caps. Dagster/data-prep CI was fixed. Icing split PT from F. Model diagnostics notebooks started posting stats straight to GitHub issues.

**Q4: post-processing and project lifecycle.** This was the busiest stretch. Post-processing was refactored into composable steps, with deforestation sieves and smoothing, Markov corridors and per-change uncertainty thresholds. End-of-project automation was added: Okapi issues, audit-grade catalogue tasks, map stats posted to issues, and QGIS project initialisation. New inputs included Fields of the World, Overture roads and GEDI. October had a security fix that pinned certificates after the eMudhra CA compromise. December finished the **move from mamba to pixi** and delivered a run of Dask performance wins (blockwise smoothing, Markov and interpolation).

**Recurring themes:** performance at scale with Dask/Coiled (chunking, blockwise ops, worker memory), making the template config-driven instead of hard-coded, and removing deprecated notebooks and features (spatioing, grid and point review).
