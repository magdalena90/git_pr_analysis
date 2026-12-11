"""Exercise the fetcher without requiring GitHub access."""

import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


def fetch_environment(tmp_path):
    gh = tmp_path / 'gh'
    gh.write_text('''#!/usr/bin/env python3
import json
import os
import sys

arguments = dict(arg.split("=", 1) for arg in sys.argv if "=" in arg)
if os.environ.get("FAIL_FETCH"):
    sys.exit(1)
query = arguments["query"]
if os.environ.get("SIMULATE_422") and int(arguments.get("size", "1")) > 1:
    print("gh: The request could not be processed because too many files changed (HTTP 422)", file=sys.stderr)
    sys.exit(1)
end = {"hasNextPage": False, "endCursor": None}
if "pullRequests(first:" in query:
    reviews = {"nodes": [{"author": {"login": "reviewer"}, "state": "APPROVED", "comments": {"totalCount": 1}},
                         {"author": {"login": "reviewer"}, "state": "COMMENTED", "comments": {"totalCount": 1}},
                         {"author": {"login": "pending"}, "state": "PENDING", "comments": {"totalCount": 0}}],
               "pageInfo": {"hasNextPage": True, "endCursor": "reviews-next"}}
    requests = {"nodes": [{"requestedReviewer": {"login": "requested"}}],
                "pageInfo": {"hasNextPage": True, "endCursor": "requests-next"}}
    pull = {"number": 1, "createdAt": "2026-01-02T00:00:00Z", "mergedAt": "2026-02-01T12:00:00Z",
            "author": {"login": "author"}, "additions": 12, "deletions": 3,
            "reviews": reviews, "reviewRequests": requests}
    if arguments.get("cursor") == "pulls-next":
        pull["number"] = 2
        pull["createdAt"] = "2023-12-31T23:59:59Z"
        result = {"pullRequests": {"nodes": [pull], "pageInfo": end}}
    else:
        result = {"pullRequests": {"nodes": [pull],
                  "pageInfo": {"hasNextPage": True, "endCursor": "pulls-next"}}}
elif "reviews(first:" in query:
    assert arguments["cursor"] == "reviews-next"
    result = {"pullRequest": {"reviews": {"nodes": [
        {"author": {"login": "reviewer"}, "state": "APPROVED", "comments": {"totalCount": 0}}
    ], "pageInfo": end}}}
elif "reviewRequests(first:" in query:
    assert arguments["cursor"] == "requests-next"
    result = {"pullRequest": {"reviewRequests": {"nodes": [
        {"requestedReviewer": {"login": "requested"}}
    ], "pageInfo": end}}}
else:
    raise AssertionError(query)
print(json.dumps({"data": {"repository": result}}))
''')
    gh.chmod(0o755)
    output = tmp_path / 'output.csv'
    env = os.environ.copy()
    env['PATH'] = f"{tmp_path}{os.pathsep}{env['PATH']}"
    env['OUTPUT'] = str(output)
    return env, output


def check_fetch_multiple_repositories_and_dashboard(tmp_path):
    env, output = fetch_environment(tmp_path)
    subprocess.run(
        ['bash', str(ROOT / 'fetch_mapper_prs.sh'), 'org/first', 'org/second',
         'org/qgis-one', 'org/My-QgIs-tool', 'qgis-org/other'],
        env=env, check=True,
    )
    with output.open(newline='') as csv_file:
        rows = list(csv.DictReader(csv_file))
    assert [row['base.repo.full_name'] for row in rows] == [
        'org/first', 'org/second', 'org/qgis-one', 'org/My-QgIs-tool', 'qgis-org/other'
    ]
    assert rows[0]['review_comment_count'] == '2'
    assert json.loads(rows[0]['requested_reviewers']) == [{'login': 'requested'}]
    assert json.loads(rows[0]['reviewers']) == [{'login': 'reviewer'}]

    shutil.copy(ROOT / 'app.py', tmp_path / 'app.py')
    (tmp_path / 'data').mkdir()
    shutil.copy(output, tmp_path / 'data' / 'all_prs_detailed_qgis.csv')
    subprocess.run(
        [sys.executable, '-c', '''
import app
assert app.repositories == ["QGIS", "org/first", "org/second", "qgis-org/other"]
assert len(app.df_all_prs[app.df_all_prs.source == "QGIS"]) == 2
assert app.years == [2026]
assert app.reviewers_column == "reviewers"
assert app.calculate_weight(app.df_all_prs, "comments").tolist() == [2, 2, 2, 2, 2]
assert app.app.server.test_client().get("/_dash-layout").status_code == 200
assert app.update_year_graph(app.repositories, "comments").frames
assert app.update_user_graph(app.repositories, 2026, "pr_count").frames
assert app.update_reviews_graph(app.repositories, 2026).frames
assert app.update_year_graph(["QGIS"], "pr_count").frames
assert app.update_user_graph(["QGIS"], 2026, "pr_count").frames
assert app.update_reviews_graph(["QGIS"], 2026).frames
'''],
        cwd=tmp_path, env=env, check=True,
    )


def check_failed_fetch_preserves_existing_output(tmp_path):
    env, output = fetch_environment(tmp_path)
    output.write_text('previous data\n')
    env['FAIL_FETCH'] = '1'
    result = subprocess.run(['bash', str(ROOT / 'fetch_mapper_prs.sh')], env=env)
    assert result.returncode != 0
    assert output.read_text() == 'previous data\n'


class FetchTests(unittest.TestCase):
    def test_multiple_repositories_and_dashboard(self):
        with tempfile.TemporaryDirectory() as directory:
            check_fetch_multiple_repositories_and_dashboard(Path(directory))

    def test_failed_fetch_preserves_existing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            check_failed_fetch_preserves_existing_output(Path(directory))

    def test_oversized_batch_retries_with_smaller_batches(self):
        with tempfile.TemporaryDirectory() as directory:
            env, output = fetch_environment(Path(directory))
            env['SIMULATE_422'] = '1'
            subprocess.run(['bash', str(ROOT / 'fetch_mapper_prs.sh')], env=env, check=True)
            with output.open(newline='') as csv_file:
                self.assertEqual(len(list(csv.DictReader(csv_file))), 1)
