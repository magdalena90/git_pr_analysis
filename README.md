# PR Visualisations Dashboard

Interactive Dash dashboard for visualizing Pull Request data from Space Intelligence repositories.

## Local Development

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the dashboard:
```bash
python app.py
```

3. Open your browser at `http://localhost:8050`

## Features

- **Repository Selection**: Select any combination of repositories present in the input data. Repository names containing `qgis` are grouped under QGIS, regardless of capitalization.
- **Year Comparison**: Animated visualization comparing merged PR activity between years.
- **User Comparison**: Compare contributors and reviewers for a selected year.
- **Custom Aliases**: User-friendly display names for contributors.

## Fetching Data

Install Python 3 and the GitHub CLI (`gh`), then authenticate with `gh auth login` using an account that can access the repositories. Run:

```bash
bash fetch_mapper_prs.sh
```

By default this fetches all PRs created since 2024-01-01 from `Space-Intelligence/mapper-project-template` and replaces `data/all_prs_detailed_qgis.csv`, the dashboard input. It does not modify `data/all_prs_detailed_qgis_2025.csv`, the historical reference copy. The existing input is replaced only after the full fetch succeeds.

To fetch multiple repositories into the same file, pass their full GitHub names:

```bash
bash fetch_mapper_prs.sh \
  Space-Intelligence/mapper-project-template \
  Space-Intelligence/si-dp \
  Space-Intelligence/space-intelligence \
  Space-Intelligence/growth-tracker \
  Space-Intelligence/spatio \
  Space-Intelligence/qgis-plugins \
  Space-Intelligence/qgis-layers-panel-colours \
  Space-Intelligence/qgis-spatial-bookmarks \
  Space-Intelligence/qgis-which-si-tile \
  Space-Intelligence/qgis-coordinate-slice-maker \
  Space-Intelligence/qgis-review-zonal-stats \
  Space-Intelligence/qgis-raster-editor \
  Space-Intelligence/qgis-cog-loader \
  Space-Intelligence/qgis-geometry-loader \
  Space-Intelligence/qgis-auto-styler-tool \
  Space-Intelligence/qgis-s2-viewer \
  Space-Intelligence/qgis-si-value-tool \
  Space-Intelligence/qgis-climate-plotter \
  Space-Intelligence/qgis-landsat-ts \
  Space-Intelligence/qgis-im-feeling-lucky \
  Space-Intelligence/qgis-canopy-cover \
  Space-Intelligence/qgis-reference-square \
  Space-Intelligence/qgis-spatio-loader \
  Space-Intelligence/qgis-esri-satellite-dates \
  Space-Intelligence/qgis-map-issue-pngs \
  Space-Intelligence/qgis-layers-panel-colours \
  Space-Intelligence/qgis-sample-editor \
  Space-Intelligence/qgis-geovibes

```

Each continuation backslash must be the last character on its line, with no trailing spaces. Wait for `Wrote PR data to ...` before restarting the dashboard; progress messages alone do not mean the combined CSV has been saved. A failed fetch leaves the previous CSV unchanged.

Set `START_DATE=YYYY-MM-DD` to change the creation-date cutoff or `OUTPUT=/path/to/file.csv` to write elsewhere. The fetch uses GitHub's GraphQL API to retrieve PRs, reviews, and commits in batches, with additional requests when lists need pagination. The `commit_messages` CSV column contains a JSON array of full commit messages for each PR. Progress is printed as batches complete. Restart the dashboard after fetching; it reads the CSV on startup.

The charts include merged PRs only and group them by their merge date. Review comments are GitHub's PR review comments, not general conversation comments. The reviewer chart counts each person once per PR when they submitted a non-pending review; the count is attributed to the PR's merge date, not the review date. For older CSVs without submitted-review data, it instead shows requested reviewers. As in the original dashboard, the bot `dp-actions[bot]` and PRs with more than 30,000 additions are excluded.

## Examples

Here are some of the visualisations created with this dashboard

Comparison between number of PRs created in 2024 vs 2025
<img width="1465" height="489" alt="image" src="https://github.com/user-attachments/assets/3038be62-255f-4c28-8aa0-0de28c1e98a5" />

PRs in 2025 by user
<img width="1528" height="487" alt="image" src="https://github.com/user-attachments/assets/1890e1df-d1fe-4388-a2ed-6b41b26ed82e" />

## Tests

```bash
python -m unittest discover -s tests -v
```

The tests mock GitHub responses and do not require authentication.

The dashboard requires the following CSV file in the `data/` directory:
- `all_prs_detailed_qgis.csv` - Combined PR data from all repositories (Mapper Template, Space Intelligence, and QGIS Plugin)

