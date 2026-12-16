"""Fetch dashboard data from GitHub using paginated GraphQL queries."""

import csv
from datetime import date
import json
import subprocess
import sys


FIELDS = (
    'number', 'user.login', 'base.repo.name', 'base.repo.full_name', 'merged_at',
    'additions', 'deletions', 'review_comment_count', 'requested_reviewers', 'reviewers', 'commit_messages',
)
REVIEW_FIELDS = 'nodes { author { login } state comments { totalCount } } pageInfo { hasNextPage endCursor }'
REQUEST_FIELDS = 'nodes { requestedReviewer { ... on User { login } ... on Bot { login } } } pageInfo { hasNextPage endCursor }'
COMMIT_FIELDS = 'nodes { commit { message } } pageInfo { hasNextPage endCursor }'
PULL_FIELDS = f'''
    number createdAt mergedAt additions deletions author {{ login }}
    reviews(first: 100) {{ {REVIEW_FIELDS} }}
    reviewRequests(first: 100) {{ {REQUEST_FIELDS} }}
    commits(first: 100) {{ {COMMIT_FIELDS} }}
'''
PULL_QUERY = f'''
    query($owner: String!, $name: String!, $cursor: String, $size: Int!) {{
      repository(owner: $owner, name: $name) {{
        pullRequests(first: $size, after: $cursor, orderBy: {{field: CREATED_AT, direction: DESC}}) {{
          nodes {{ {PULL_FIELDS} }}
          pageInfo {{ hasNextPage endCursor }}
        }}
      }}
    }}
'''


def graphql(query, owner, name, cursor=None, size=None):
    command = ['gh', 'api', 'graphql', '-f', f'query={query}', '-f', f'owner={owner}', '-f', f'name={name}']
    if cursor is not None:
        command.extend(['-f', f'cursor={cursor}'])
    if size is not None:
        command.extend(['-F', f'size={size}'])
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or 'GitHub request failed')
    response = json.loads(result.stdout)
    if response.get('errors'):
        raise RuntimeError(json.dumps(response['errors']))
    if not response['data']['repository']:
        raise RuntimeError(f'Repository {owner}/{name} was not found or is inaccessible')
    return response['data']['repository']


def complete_connection(owner, name, number, field, connection, fields):
    nodes = list(connection['nodes'])
    while connection['pageInfo']['hasNextPage']:
        query = f'''
            query($owner: String!, $name: String!, $cursor: String) {{
              repository(owner: $owner, name: $name) {{
                pullRequest(number: {number}) {{ {field}(first: 100, after: $cursor) {{ {fields} }} }}
              }}
            }}
        '''
        connection = graphql(query, owner, name, cursor=connection['pageInfo']['endCursor'])['pullRequest'][field]
        nodes.extend(connection['nodes'])
    return nodes


def write_repository(writer, repo, start_date):
    if repo.count('/') != 1 or not all(repo.split('/')):
        raise ValueError(f'Expected repository in owner/name format: {repo}')
    owner, name = repo.split('/')
    cursor = None
    count = 0
    size = 25
    while True:
        try:
            page = graphql(PULL_QUERY, owner, name, cursor=cursor, size=size)['pullRequests']
        except RuntimeError as error:
            if size > 1 and any(code in str(error) for code in ('HTTP 502', 'HTTP 504', 'HTTP 422')):
                size = max(1, size // 2)
                print(f'Retrying {repo} with batches of {size}: {error}', file=sys.stderr)
                continue
            raise RuntimeError(f'Failed to fetch {repo}: {error}') from error

        for pull in page['nodes']:
            if pull['createdAt'][:10] < start_date:
                return
            number = pull['number']
            reviews = complete_connection(owner, name, number, 'reviews', pull['reviews'], REVIEW_FIELDS)
            requests = complete_connection(owner, name, number, 'reviewRequests', pull['reviewRequests'], REQUEST_FIELDS)
            commits = complete_connection(owner, name, number, 'commits', pull['commits'], COMMIT_FIELDS)
            reviewers = sorted({review['author']['login'] for review in reviews
                                if review['author'] and review['state'] != 'PENDING'})
            requested = sorted({request['requestedReviewer']['login'] for request in requests
                                if request['requestedReviewer'] and request['requestedReviewer'].get('login')})
            writer.writerow([
                number, (pull['author'] or {}).get('login', ''), name, repo, pull['mergedAt'] or '',
                pull['additions'], pull['deletions'], sum(review['comments']['totalCount'] for review in reviews),
                json.dumps([{'login': login} for login in requested]),
                json.dumps([{'login': login} for login in reviewers]),
                json.dumps([commit['commit']['message'] for commit in commits]),
            ])
            count += 1
        print(f'{repo}: fetched {count} PRs', file=sys.stderr)
        if not page['pageInfo']['hasNextPage']:
            return
        cursor = page['pageInfo']['endCursor']


def main():
    output, start_date, *repos = sys.argv[1:]
    date.fromisoformat(start_date)
    with open(output, 'w', newline='', encoding='utf-8') as output_file:
        writer = csv.writer(output_file)
        writer.writerow(FIELDS)
        for repo in repos:
            print(f'Fetching {repo}...', file=sys.stderr)
            write_repository(writer, repo, start_date)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f'Fetch failed: {error}', file=sys.stderr)
        sys.exit(1)
