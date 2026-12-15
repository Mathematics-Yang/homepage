"""Render the academic homepage with the same templates in Flask and static exports."""

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urljoin

import markdown
from flask import (
    Flask,
    abort,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
)

from scripts.update_github_stats import (
    CONTENT_DIR,
    PROFILE_PATH,
    fetch_snapshot,
    order_projects,
    read_existing_snapshot,
)

BASE_DIR = Path(__file__).resolve().parent
PUBLIC = BASE_DIR / "public"
ASSET_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".webp",
    ".gif",
    ".svg",
    ".css",
    ".js",
    ".woff",
    ".woff2",
}
app = Flask(__name__, static_folder=None)
config = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))


def calculate_asset_version():
    """Version both the Flask page and the static export from the same public files."""
    digest = hashlib.sha256()
    for path in sorted(PUBLIC.rglob("*")):
        if path.is_file():
            digest.update(path.relative_to(PUBLIC).as_posix().encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()[:12]


ASSET_VERSION = calculate_asset_version()


@app.after_request
def add_cache_headers(response):
    """Cache stable assets in browsers and the HTML briefly at the edge."""
    if request.method not in {"GET", "HEAD"} or response.status_code not in {200, 304}:
        return response

    if request.path == "/":
        response.headers["Cache-Control"] = (
            "public, max-age=0, s-maxage=3600, stale-while-revalidate=86400"
        )
    elif re.fullmatch(r"/fonts/[\w-]+\.[0-9a-f]{12}\.woff2", request.path):
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    elif Path(request.path).suffix.lower() in ASSET_EXTENSIONS:
        response.headers["Cache-Control"] = (
            "public, max-age=31536000, immutable"
            if request.args.get("v") == ASSET_VERSION
            else "public, max-age=3600, stale-while-revalidate=86400"
        )
    return response


LANGUAGE_COLORS = {
    "C": "#555555",
    "C++": "#f34b7d",
    "Cython": "#fedf5b",
    "Dockerfile": "#384d54",
    "HTML": "#e34c26",
    "JavaScript": "#f1e05a",
    "Jupyter Notebook": "#da5b0b",
    "Python": "#3572a5",
    "Shell": "#89e051",
    "TypeScript": "#3178c6",
}
MARKDOWN_EXTENSIONS = ["extra", "codehilite", "toc", "tables", "md_in_html"]
MARKDOWN_EXTENSION_CONFIGS = {
    "codehilite": {"css_class": "highlight", "linenums": False}
}
CENTERED_DIV_PATTERN = re.compile(
    r"<div(?P<attributes>[^>]*\balign\s*=\s*['\"]center['\"][^>]*)>",
    re.IGNORECASE,
)
MARKDOWN_IMAGE_PATTERN = re.compile(r"<img\b[^>]*>", re.IGNORECASE)


def defer_markdown_image(match):
    """Keep below-the-fold Markdown images out of the first-page loading."""
    tag = match.group(0)
    attributes = []
    if not re.search(r"\bloading\s*=", tag, re.IGNORECASE):
        attributes.append('loading="lazy"')
    if not re.search(r"\bdecoding\s*=", tag, re.IGNORECASE):
        attributes.append('decoding="async"')
    if not re.search(r"\bfetchpriority\s*=", tag, re.IGNORECASE):
        attributes.append('fetchpriority="low"')
    if not attributes:
        return tag

    ending = " />" if tag.endswith("/>") else ">"
    content = tag[:-1].rstrip().removesuffix("/").rstrip()
    return f"{content} {' '.join(attributes)}{ending}"


def render_markdown(markdown_text):
    """Render Markdown, including Markdown nested in centered HTML containers."""

    def enable_nested_markdown(match):
        attributes = match.group("attributes")
        if re.search(r"\bmarkdown\s*=", attributes, re.IGNORECASE):
            return match.group(0)
        return f'<div{attributes} markdown="1">'

    normalized_text = CENTERED_DIV_PATTERN.sub(enable_nested_markdown, markdown_text)
    rendered_html = markdown.markdown(
        normalized_text,
        extensions=MARKDOWN_EXTENSIONS,
        extension_configs=MARKDOWN_EXTENSION_CONFIGS,
    )
    return MARKDOWN_IMAGE_PATTERN.sub(defer_markdown_image, rendered_html)


def render_introduction(language):
    path = CONTENT_DIR / f"introduction.{language}.md"
    return render_markdown(path.read_text(encoding="utf-8"))


def load_github_snapshot():
    """Read the latest local snapshot, fetching one only if the account is missing."""
    username = config["github_url"].rstrip("/").split("/")[-1]
    snapshot = read_existing_snapshot()
    if snapshot and snapshot.get("username") == username:
        return snapshot
    try:
        return fetch_snapshot(config)
    except Exception:
        app.logger.exception("GitHub statistics unavailable for %s", username)
        return {"username": username, "popular_repos": [], "star_history": []}


def prepare_projects(repositories):
    """Apply local copy and featured order without waiting for the next GitHub refresh."""
    projects = []
    for repo in repositories:
        descriptions = config.get("project_descriptions", {}).get(repo["name"], {})
        projects.append(
            {
                **repo,
                "description_zh": descriptions.get("zh") or repo.get("description"),
                "description_en": descriptions.get("en") or repo.get("description"),
                "language_color": LANGUAGE_COLORS.get(repo.get("language"), "#94a3b8"),
            }
        )
    return order_projects(projects, config["featured_projects"])


def arxiv_citation(paper):
    """Build a paste-ready entry from the same metadata shown in the paper list."""
    identifier = paper["arxiv_id"]
    fields = {
        "title": "{" + paper["title_en"] + "}",
        "author": " and ".join(paper["authors"]),
        "year": paper["date"][:4],
        "eprint": identifier,
        "archivePrefix": "arXiv",
        "primaryClass": paper["subjects"].split()[0],
        "url": paper["url"],
    }
    body = ",\n".join(f"  {key} = {{{value}}}" for key, value in fields.items())
    return "@misc{arxiv" + identifier.replace(".", "") + ",\n" + body + "\n}"


def star_trend(history):
    """Use a zero baseline and preserve every month, including months with no new stars."""
    if len(history) < 2:
        return None
    peak = max(point["stars"] for point in history)
    step = 10 ** max(0, len(str(peak)) - 2)
    ceiling = max(2, (peak + 2 * step - 1) // (2 * step) * 2 * step)
    points = [
        {
            **point,
            "x": round(100 * i / (len(history) - 1), 3),
            "y": round(100 - 100 * point["stars"] / ceiling, 3),
        }
        for i, point in enumerate(history)
    ]
    return {
        "points": points,
        "line": " ".join(f"{p['x']},{p['y']}" for p in points),
        "ceiling": ceiling,
        "delta": history[-1]["stars"] - history[-2]["stars"],
    }


def homepage_context(github_info, *, static=False):
    prefix = "" if static else "/"

    def asset(filename):
        return f"{prefix}{filename}?v={ASSET_VERSION}"

    site_url = config.get("site_url", "").rstrip("/")
    avatar = (
        asset("media/avatar.webp")
        if (PUBLIC / "media/avatar.webp").is_file()
        else github_info.get("avatar_url")
    )
    wallpaper = config.get("background", {}).get("image")
    # Preloads must use exactly the same hashed URLs as the stylesheet.
    fonts = [
        prefix + path.relative_to(PUBLIC).as_posix()
        for family in ("inter", "newsreader")
        for path in (PUBLIC / "fonts").glob(f"{family}.*.woff2")
    ]
    projects = prepare_projects(github_info["popular_repos"])
    ranked = sorted(
        (repo for repo in projects if repo["stargazers_count"] > 0),
        key=lambda repo: repo["stargazers_count"],
        reverse=True,
    )
    history = github_info.get("star_history", [])
    return {
        "config": config,
        "github_info": github_info,
        "projects": projects,
        "ranked": ranked[:3],
        "trend": (
            star_trend(history)
            if history and history[-1]["stars"] == github_info.get("total_stars")
            else None
        ),
        "now": datetime.now(),
        "asset": asset,
        "preload_fonts": fonts,
        "arxiv_citation": arxiv_citation,
        "background_path": (
            asset(wallpaper) if wallpaper and (PUBLIC / wallpaper).is_file() else None
        ),
        "avatar_path": avatar,
        "canonical_url": f"{site_url}/" if site_url else None,
        "share_image": (
            urljoin(f"{site_url}/", avatar.lstrip("/")) if site_url and avatar else None
        ),
        "render_markdown": render_markdown,
        "intro_en": render_introduction("en"),
        "intro_zh": render_introduction("zh"),
    }


def render_homepage(*, static=False):
    return render_template(
        "index.html", **homepage_context(load_github_snapshot(), static=static)
    )


@app.route("/")
def index():
    return render_homepage()


@app.route("/api/config")
def get_config():
    """Only publish the site identity and description through this endpoint."""
    public_fields = ("site_url", "github_url", "name", "name_zh", "bio", "updated")
    return jsonify({key: config[key] for key in public_fields if key in config})


@app.route("/<path:filename>")
def serve_asset(filename):
    if Path(filename).suffix.lower() not in ASSET_EXTENSIONS:
        abort(404)
    if filename in {"avatar.webp", "background.webp"}:
        return redirect(f"/media/{filename}", code=308)
    return send_from_directory(PUBLIC, filename)


def _publish_static_files(staged, target):
    """Replace files from a complete build, publishing the HTML last."""
    files = {p.relative_to(staged) for p in staged.rglob("*") if p.is_file()}
    obsolete = []
    previous = target.rglob("*") if (target / "index.html").is_file() else ()
    for path in previous:
        relative = path.relative_to(target)
        # Only manage site assets. Keep CNAME, .nojekyll and other hosting files.
        if relative in files or not path.is_file() or path.is_symlink():
            continue
        managed = len(relative.parts) == 1 or relative.parts[0] in {"media", "fonts"}
        if managed and path.suffix.lower() in ASSET_EXTENSIONS:
            obsolete.append(relative)

    # A linked output directory must never redirect writes or cleanup outside this build.
    for relative in files.union(obsolete):
        if not (target / relative).resolve().is_relative_to(target):
            raise ValueError(
                f"Static output path escapes the build directory: {relative}"
            )

    for relative in sorted(files, key=lambda name: name == Path("index.html")):
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        (staged / relative).replace(destination)
    for relative in obsolete:
        (target / relative).unlink()


def generate_static_html(output=None):
    """Render into a fresh staging directory before updating the published site."""
    target = Path(output) if output else BASE_DIR / "static_build"
    if target.is_symlink():
        raise ValueError("Use a regular directory for the static export")
    target = target.resolve()
    if PUBLIC.is_relative_to(target) or target.is_relative_to(PUBLIC):
        raise ValueError("The build directory cannot overlap public/")

    with app.app_context():
        html = render_homepage(static=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".tmp-export-", dir=target.parent) as temp:
        staged = Path(temp) / "site"
        shutil.copytree(PUBLIC, staged)
        (staged / "index.html").write_text(html, encoding="utf-8")
        _publish_static_files(staged, target)
    print(f"Static homepage exported to {target}")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        nargs="?",
        default="run",
        choices=("run", "build", "generate_static"),
        metavar="{run,build}",
        help="Run the local server (default) or build the static site.",
    )
    if parser.parse_args().command in {"build", "generate_static"}:
        sys.exit(0 if generate_static_html() else 1)
    debug = os.environ.get("FLASK_DEBUG", "").lower() in {"1", "true", "yes"}
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "5000"))
    app.run(debug=debug, host=host, port=port)
