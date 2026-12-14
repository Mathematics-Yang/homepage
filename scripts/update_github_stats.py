"""Fetch public repositories and monthly stars for the homepage and offline export."""

import json
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import requests

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = PROJECT_ROOT / "content"
PROFILE_PATH = CONTENT_DIR / "profile.json"
SNAPSHOT_PATH = CONTENT_DIR / "github_stats.json"


def get_github_token():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        return token
    try:
        return (
            (PROJECT_ROOT / "github_token.txt")
            .read_text(encoding="utf-8")
            .strip()
            .strip("\"'")
        )
    except FileNotFoundError:
        return ""


def github_pages(path, token, *, accept="application/vnd.github+json"):
    """Follow every page. Any failed request invalidates the entire refresh."""
    headers = {"Accept": accept, "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    url = f"https://api.github.com/{path}?per_page=100"
    with requests.Session() as session:
        while url:
            response = session.get(url, headers=headers, timeout=8)
            response.raise_for_status()
            items = response.json()
            if not isinstance(items, list):
                raise ValueError(f"Unexpected GitHub response for {path}")
            yield from items
            url = response.links.get("next", {}).get("url")


def order_projects(repositories, featured):
    """Keep the author's picks first, then sort by stars and recent activity."""
    priority = {name: i for i, name in enumerate(featured)}
    recent = sorted(
        repositories, key=lambda repo: repo.get("pushed_at") or "", reverse=True
    )
    return sorted(
        recent,
        key=lambda repo: (
            priority.get(repo["name"], len(priority)),
            -repo["stargazers_count"],
        ),
    )


def select_popular_repositories(username, repositories, featured, limit=12):
    """Keep the author's picks, then fill the list with the most starred projects."""
    candidates = [
        repo
        for repo in repositories
        if not repo.get("fork")
        and not repo.get("archived")
        and repo["name"].lower() not in {username.lower(), "homepage"}
    ]
    candidates = order_projects(candidates, featured)
    fields = (
        "name",
        "html_url",
        "stargazers_count",
        "description",
        "language",
        "pushed_at",
    )
    return [{field: repo.get(field) for field in fields} for repo in candidates[:limit]]


def monthly_history(counts, through):
    """Keep one entry per month, including quiet months and the current partial month."""
    if not counts:
        return []
    year, month = map(int, min(counts).split("-"))
    result = []
    total = 0
    while (year, month) <= (through.year, through.month):
        key = f"{year:04d}-{month:02d}"
        total += counts.get(key, 0)
        result.append({"month": key, "stars": total})
        year, month = year + month // 12, month % 12 + 1
    return result


def fetch_snapshot(profile):
    username = profile["github_url"].rstrip("/").split("/")[-1]
    if not username:
        raise ValueError("Missing GitHub username in content/profile.json")
    token = get_github_token()
    repos = list(github_pages(f"users/{username}/repos", token))
    if not repos:
        raise ValueError("No public repositories returned by GitHub")

    def star_counts(repo):
        events = github_pages(
            f"repos/{username}/{repo['name']}/stargazers",
            token,
            accept="application/vnd.github.star+json",
        )
        counts = Counter(
            datetime.strptime(event["starred_at"], "%Y-%m-%dT%H:%M:%SZ").strftime(
                "%Y-%m"
            )
            for event in events
        )
        if sum(counts.values()) != repo["stargazers_count"]:
            raise ValueError(f"Incomplete star history for {repo['name']}")
        return counts

    counts = Counter()
    with ThreadPoolExecutor(max_workers=6) as executor:
        for repo_counts in executor.map(
            star_counts, (r for r in repos if r["stargazers_count"])
        ):
            counts.update(repo_counts)

    now = datetime.now(timezone.utc)
    return {
        "version": 3,
        "username": username,
        "generated_at": now.isoformat().replace("+00:00", "Z"),
        "avatar_url": repos[0]["owner"]["avatar_url"],
        "total_repos": len(repos),
        "total_stars": sum(counts.values()),
        "popular_repos": select_popular_repositories(
            username, repos, profile["featured_projects"]
        ),
        "star_history": monthly_history(counts, now),
    }


def comparable_snapshot(snapshot):
    """Return the data fields that should trigger a repository update."""
    return {key: value for key, value in snapshot.items() if key != "generated_at"}


def read_existing_snapshot():
    try:
        with SNAPSHOT_PATH.open(encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError):
        return None


def write_snapshot(snapshot):
    SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = SNAPSHOT_PATH.with_suffix(".json.tmp")
    with temporary_path.open("w", encoding="utf-8", newline="\n") as file:
        json.dump(snapshot, file, ensure_ascii=False, indent=2)
        file.write("\n")
    os.replace(temporary_path, SNAPSHOT_PATH)


def main():
    profile = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
    snapshot = fetch_snapshot(profile)
    existing_snapshot = read_existing_snapshot()
    if existing_snapshot and comparable_snapshot(
        existing_snapshot
    ) == comparable_snapshot(snapshot):
        print("GitHub 统计数据没有变化，无需更新快照。")
        return

    write_snapshot(snapshot)
    print(f"GitHub 统计快照已更新: {SNAPSHOT_PATH}")


if __name__ == "__main__":
    main()
