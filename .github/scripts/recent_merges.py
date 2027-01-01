"""Show the latest public merge in each of three different upstream projects."""

import json
import re
import subprocess
from pathlib import Path
from urllib.parse import urlencode

AUTHOR = "N-NeelPatel"
START = "<!-- recent-merges:start -->"
END = "<!-- recent-merges:end -->"


def search(page):
    query = urlencode({
        "q": f"is:pr is:merged is:public author:{AUTHOR} -user:{AUTHOR}",
        "sort": "updated", "order": "desc", "per_page": 100, "page": page,
    })
    return json.loads(subprocess.check_output(["gh", "api", f"search/issues?{query}"]))


def latest():
    best = {}
    for page in range(1, 11):
        data = search(page)
        if data["incomplete_results"]:
            raise RuntimeError("Incomplete GitHub search. Keeping existing entries.")
        items = data["items"]
        for pr in items:
            merged = pr["pull_request"]["merged_at"]
            match = re.fullmatch(r"https://github\.com/([\w.-]+/[\w.-]+)/pull/(\d+)", pr["html_url"])
            if not match or not merged or pr["user"]["login"].lower() != AUTHOR.lower():
                continue
            repo, number = match.groups()
            if repo.split("/")[0].lower() == AUTHOR.lower():
                continue
            if repo not in best or merged > best[repo][0]:
                best[repo] = (merged, repo, number, pr["title"])
        rows = sorted(best.values(), reverse=True)[:3]
        # A PR cannot have merged later than its last update.
        if len(rows) == 3 and (not items or items[-1]["updated_at"] <= rows[-1][0]):
            return rows
        if len(items) < 100:
            break
    raise RuntimeError("Could not verify three latest projects. Keeping existing entries.")


def render(rows):
    lines = ["| Merged | Pull request | Change |", "| --- | --- | --- |"]
    for merged, repo, number, title in rows:
        title = re.sub(r"^[\w-]+(?:\([^)]+\))?!?:\s+", "", title)
        title = " ".join(title.split())
        title = title[:1].upper() + title[1:]
        # Keep PR titles from breaking the table or injecting markup.
        title = re.sub(r"([^\w .,!?/-])", lambda m: f"&#{ord(m[0])};", title)
        link = f"[{repo}#{number}](https://github.com/{repo}/pull/{number})"
        lines.append(f"| {merged[:10]} | {link} | {title} |")
    return "\n".join(lines)


def refresh(path):
    text = path.read_text()
    if text.count(START) != 1 or text.count(END) != 1 or text.index(END) < text.index(START):
        raise ValueError("Expected one marked section in README.md")
    before, after = text.split(START)[0], text.split(END)[1]
    path.write_text(f"{before}{START}\n\n{render(latest())}\n\n{END}{after}")


if __name__ == "__main__":
    refresh(Path("README.md"))
