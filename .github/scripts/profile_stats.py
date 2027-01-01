"""Build the profile stats panel from GitHub's public data."""

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def get_stats(year):
    query = """
    query($start: DateTime!, $cursor: String) {
      user(login: "N-NeelPatel") {
        pullRequests { totalCount }
        issues { totalCount }
        contributionsCollection(from: $start) { totalCommitContributions }
        repositoriesContributedTo(first: 1, includeUserRepositories: false,
          contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, PULL_REQUEST_REVIEW]) { totalCount }
        repositories(first: 100, after: $cursor, ownerAffiliations: OWNER,
          privacy: PUBLIC, isFork: false) {
          nodes { stargazerCount }
          pageInfo { hasNextPage endCursor }
        }
      }
    }
    """
    args = ["gh", "api", "graphql", "-f", f"query={query}", "-f", f"start={year}-01-01T00:00:00Z"]
    stars = 0
    cursor = []
    while True:
        user = json.loads(subprocess.check_output(args + cursor))["data"]["user"]
        repos = user["repositories"]
        stars += sum(repo["stargazerCount"] for repo in repos["nodes"])
        page = repos["pageInfo"]
        if not page["hasNextPage"]:
            break
        cursor = ["-f", "cursor=" + page["endCursor"]]
    return [stars, user["contributionsCollection"]["totalCommitContributions"],
            user["pullRequests"]["totalCount"], user["issues"]["totalCount"],
            user["repositoriesContributedTo"]["totalCount"]]


def panel(year, values):
    labels = ["Stars earned", f"Commits in {year}", "Pull requests", "Issues opened", "External repos"]
    icons = [
        '<path d="M10 1.5 12.7 7 19 7.8 14.5 12.2 15.5 18.4 10 15.4 4.5 18.4 5.5 12.2 1 7.8 7.3 7Z"/>',
        '<circle cx="10" cy="10" r="4.5"/><path d="M1 10h4.5m9 0H19"/>',
        '<circle cx="4" cy="4" r="2"/><circle cx="4" cy="16" r="2"/><circle cx="16" cy="16" r="2"/><path d="M4 6v8M16 14V7q0-3-3-3h-3m3-3-3 3 3 3"/>',
        '<circle cx="10" cy="10" r="8"/><circle cx="10" cy="10" r="2" fill="currentColor" stroke="none"/>',
        '<path d="M17 14H5a2 2 0 0 0 0 4h12V2H5a2 2 0 0 0-2 2v12M7 6h5"/>',
    ]
    svg = ["""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="108" viewBox="0 0 800 108" role="img" aria-labelledby="title">
  <title id="title">GitHub stats</title>
  <style>
    svg {--bg:#ffffff;--line:#d1d9e0;--ink:#1f2328;--dim:#59636e;--green:#218739}
    @media (prefers-color-scheme:dark) {
      svg {--bg:#0d1117;--line:#30363d;--ink:#f0f6fc;--dim:#a3afbe;--green:#3fb950}
    }
    text {font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;font-size:15px;fill:var(--dim)}
    .value {font-size:26px;font-weight:600;fill:var(--ink);font-variant-numeric:tabular-nums}
    .icon {color:var(--green);stroke:currentColor;stroke-width:1.65;stroke-linecap:round;stroke-linejoin:round;fill:none}
  </style>
  <rect x=".5" y=".5" width="799" height="107" rx="12" fill="var(--bg)" stroke="var(--line)"/>
  <path d="M160 26v56M320 26v56M480 26v56M640 26v56" stroke="var(--line)"/>"""]
    for i, (label, value, icon) in enumerate(zip(labels, values, icons, strict=True)):
        offset = round(15 + len(f"{value:,}") * 7.5)
        svg.append(f'''  <g transform="translate({80 + i * 160} 0)">
    <g class="icon" transform="translate({-offset} 30)">{icon}</g>
    <text class="value" x="{-offset + 28}" y="49">{value:,}</text>
    <text text-anchor="middle" y="80">{label}</text>
  </g>''')
    return "\n".join(svg) + "\n</svg>\n"


if __name__ == "__main__":
    year = datetime.now(timezone.utc).year
    Path("assets/github-stats.svg").write_text(panel(year, get_stats(year)))
