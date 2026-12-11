#!/usr/bin/env bash
set -euo pipefail

script_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
output=${OUTPUT:-"$script_dir/data/all_prs_detailed_qgis.csv"}
start_date=${START_DATE:-2024-01-01}
repos=("$@")
if ((${#repos[@]} == 0)); then
  repos=("Space-Intelligence/mapper-project-template")
fi

tmp_output=$(mktemp "${output}.tmp.XXXXXX")
trap 'rm -f "$tmp_output"' EXIT

python3 "$script_dir/fetch_mapper_prs.py" "$tmp_output" "$start_date" "${repos[@]}"

mv "$tmp_output" "$output"
echo "Wrote PR data to $output"
