"""Check repository links, homepage rendering and snapshot updates offline."""

import json
import re
import tempfile
import unittest
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.parse import unquote, urlsplit

import app as site
from scripts import update_github_stats as stats


class PageLinks(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.ids = []
        self.targets = set()
        self.resources = set()
        self.links = set()
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        for key in ("aria-controls", "aria-labelledby", "aria-describedby"):
            self.targets.update(attrs.get(key, "").split())
        if tag == "a" and attrs.get("href"):
            self.links.add(attrs["href"])
        url = urlsplit(attrs.get("href") or attrs.get("src") or "")
        if not url.scheme and not url.netloc:
            if url.fragment:
                self.targets.add(url.fragment)
            if url.path:
                self.resources.add(url.path)


class RepositoryTests(unittest.TestCase):
    def test_local_documentation_links_match_filename_case(self):
        documents = [
            site.BASE_DIR / "README.md",
            *(site.BASE_DIR / "docs").rglob("*.md"),
            *site.PUBLIC.rglob("NOTICE.md"),
        ]
        for document in documents:
            text = document.read_text(encoding="utf-8")
            links = PageLinks(site.render_markdown(text))
            for link in links.resources:
                with self.subTest(document=document.name, link=link):
                    # Windows can open a path whose capitalization fails on Linux.
                    current = document.parent
                    for part in Path(unquote(link)).parts:
                        if part == "..":
                            current = current.parent
                        else:
                            self.assertIn(part, {p.name for p in current.iterdir()})
                            current /= part

    def test_workflow_uses_current_script_and_snapshot_paths(self):
        workflow = site.BASE_DIR / ".github/workflows/update-github-stats.yml"
        commands = workflow.read_text(encoding="utf-8")
        for path in (Path(stats.__file__).resolve(), stats.SNAPSHOT_PATH):
            self.assertIn(path.relative_to(site.BASE_DIR).as_posix(), commands)


class HomepageTests(unittest.TestCase):
    def setUp(self):
        offline = patch.object(site, "fetch_snapshot", side_effect=AssertionError)
        self.addCleanup(offline.stop)
        self.network = offline.start()
        self.client = site.app.test_client()

    def test_flask_assets_and_navigation(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        page = PageLinks(response.get_data(as_text=True))
        self.assertEqual(len(page.ids), len(set(page.ids)))
        self.assertFalse(page.targets.difference(page.ids))
        self.assertIn("/homepage.js", page.resources)
        for path in page.resources:
            with self.subTest(path=path), self.client.get(path) as asset:
                self.assertEqual(asset.status_code, 200)
        self.network.assert_not_called()

    def test_readme_links_and_sharing_metadata(self):
        url = site.config["site_url"]
        readme = (site.BASE_DIR / "README.md").read_text(encoding="utf-8")
        links = PageLinks(site.render_markdown(readme)).links
        self.assertIn(url, links)
        html = self.client.get("/").get_data(as_text=True)
        ids = set(PageLinks(html).ids)
        for link in links:
            if link.startswith(url + "#"):
                self.assertIn(urlsplit(link).fragment, ids)
        with site.app.app_context():
            static = site.render_homepage(static=True)
        for page in (html, static):
            self.assertIn(f'<link rel="canonical" href="{url}">', page)
            self.assertIn(f'<meta property="og:url" content="{url}">', page)
            self.assertIn(f'property="og:image" content="{url}media/avatar.webp', page)
            self.assertNotIn("utm_", page)
        self.network.assert_not_called()

    def test_english_default_and_separate_academic_name(self):
        html = self.client.get("/").get_data(as_text=True)
        self.assertIn('<html lang="en"', html)
        script = self.client.get("/homepage.js")
        with script:
            js = script.get_data(as_text=True)
        startup = html.split("<script>", 1)[1].split("</script>", 1)[0]
        self.assertNotIn("navigator.language", startup + js)
        self.assertNotIn("root.lang =", startup)
        self.assertNotRegex(startup + js, r"""(?:getItem|setItem)\(['"]language['"]""")
        self.assertIn('lang="en" aria-pressed="true"', html)
        self.assertIn('lang="zh-CN" aria-pressed="false"', html)
        self.assertIn("localStorage.getItem('theme')", startup)
        self.assertIn('id="profile-name">' + site.config["name"], html)
        username = site.config["github_url"].rstrip("/").split("/")[-1]
        self.assertRegex(html, r"</i>\s*" + re.escape(username) + r"\s*</a>")
        self.assertIn("open-source tutorials", html)
        self.assertIn("开源教学项目", html)

    def test_news_keeps_papers_and_experience_separate_from_projects(self):
        html = self.client.get("/").get_data(as_text=True)
        news = html.split('id="news"', 1)[1].split("</section>", 1)[0]
        self.assertNotIn("github.com", news)
        self.assertNotIn('href="#projects"', news)
        for id_ in ("phase-tree", "cgmpinn", "experience"):
            self.assertIn(f'href="#{id_}"', news)
        self.assertIn("MemTensor", news)
        if len(site.config["news"]) <= 4:
            self.assertNotIn("older-news", news)
        self.assertIn("Toy-MiniMind", html.split('id="projects"', 1)[1])

    def test_star_panel_is_visible_and_consistent(self):
        snapshot = stats.read_existing_snapshot()
        html = self.client.get("/").get_data(as_text=True)
        self.assertNotIn("calendar", snapshot)
        self.assertNotRegex(html.lower(), r"contribution|commits|贡献日历|提交次数")
        self.assertIn('id="github"', html)
        self.assertIn('id="star-graph"', html)
        self.assertNotIn('role="tabpanel"', html)
        for months in (0, 6, 12):
            self.assertIn(f'data-months="{months}"', html)
        context = site.homepage_context(snapshot)
        chart = context["trend"]
        self.assertEqual(chart["points"][-1]["stars"], snapshot["total_stars"])
        self.assertEqual(chart["points"][0]["x"], 0)
        self.assertEqual(chart["points"][-1]["x"], 100)
        self.assertEqual(
            chart["delta"],
            snapshot["total_stars"] - snapshot["star_history"][-2]["stars"],
        )
        counts = [repo["stargazers_count"] for repo in context["ranked"]]
        expected = sorted(
            (repo["stargazers_count"] for repo in snapshot["popular_repos"]),
            reverse=True,
        )
        self.assertEqual(counts, expected[:3])

    def test_sparse_months_and_year_boundary(self):
        history = stats.monthly_history({"2023-12": 4, "2024-02": 3}, date(2026, 3, 2))
        self.assertEqual(len(history), 28)
        self.assertEqual(history[1], {"month": "2024-01", "stars": 4})
        self.assertEqual(history[2], {"month": "2024-02", "stars": 7})
        self.assertEqual(history[-1], {"month": "2026-03", "stars": 7})
        self.assertEqual(site.star_trend(history)["delta"], 0)

    def test_incomplete_or_missing_history_never_fakes_a_curve(self):
        self.assertIsNone(site.star_trend([]))
        self.assertIsNone(site.star_trend([{"month": "2026-01", "stars": 0}]))
        data = stats.read_existing_snapshot()
        data["star_history"] = [
            {"month": "2026-01", "stars": 0},
            {"month": "2026-02", "stars": 0},
        ]
        self.assertEqual(site.star_trend(data["star_history"])["points"][0]["y"], 100)
        data["total_stars"] = 92
        with patch.object(site, "read_existing_snapshot", return_value=data):
            html = self.client.get("/").get_data(as_text=True)
        self.assertNotIn('id="star-graph"', html)
        self.assertIn("<strong>92</strong>", html)

    def test_offline_fallback_keeps_the_project_link(self):
        self.network.side_effect = OSError("offline")
        with (
            patch.object(site, "read_existing_snapshot", return_value=None),
            self.assertLogs(site.app.logger, "ERROR"),
        ):
            html = self.client.get("/").get_data(as_text=True)
        self.assertIn('id="projects"', html)
        self.assertIn(site.config["github_url"] + "?tab=repositories", html)
        self.assertNotIn('id="star-graph"', html)
        page = PageLinks(html)
        self.assertFalse(page.targets.difference(page.ids))

    def test_only_public_assets_are_served(self):
        for path in (
            "/content/profile.json",
            "/assets/source/avatar.png",
            "/assets/styles.css",
            "/github_token.txt",
        ):
            self.assertEqual(self.client.get(path).status_code, 404)

    def test_config_only_returns_public_profile_fields(self):
        with patch.dict(site.config, {"private_note": "draft", "github_token": "test"}):
            public = self.client.get("/api/config").get_json()
        self.assertEqual(public["site_url"], site.config["site_url"])
        self.assertEqual(public["name"], site.config["name"])
        self.assertFalse({"private_note", "github_token", "contact"} & public.keys())

    def test_original_image_urls_redirect_to_media(self):
        for name in ("avatar.webp", "background.webp"):
            with self.subTest(name=name):
                response = self.client.get("/" + name)
                self.assertEqual(response.status_code, 308)
                self.assertEqual(urlsplit(response.location).path, "/media/" + name)
                with self.client.get(response.location) as asset:
                    self.assertEqual(asset.status_code, 200)
                    self.assertEqual(asset.mimetype, "image/webp")

    def test_export_can_run_in_a_subdirectory(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "site"
            self.assertTrue(site.generate_static_html(output))
            html = (output / "index.html").read_text(encoding="utf-8")
            self.assertIn('<html lang="en"', html)
            self.assertIn('lang="en" aria-pressed="true"', html)
            page = PageLinks(html)
            self.assertIn("homepage.js", page.resources)
            self.assertIn("media/avatar.webp", page.resources)
            self.assertIn("media/background.webp", page.resources)
            self.assertEqual(
                {p for p in page.resources if p.endswith(".css")}, {"styles.css"}
            )
            css = (output / "styles.css").read_text(encoding="utf-8")
            css_urls = set(re.findall(r"""url\(["']?([^"')]+)""", css))
            fonts = {p for p in page.resources if p.endswith(".woff2")}
            self.assertEqual(len(fonts), 2)
            self.assertTrue(fonts <= css_urls)
            page.resources.update(css_urls)
            # Every deployed font, image, script and stylesheet should have a consumer.
            assets = {
                file.relative_to(output).as_posix()
                for file in output.rglob("*")
                if file.suffix in site.ASSET_EXTENSIONS
            }
            self.assertEqual(assets, page.resources)
            for path in page.resources:
                self.assertFalse(path.startswith("/"), path)
                self.assertTrue((output / path).is_file(), path)
            for theme in ("day", "night", "portrait-day", "portrait-night"):
                self.assertIn(f"media/qinling-{theme}.webp", page.resources)
            self.assertFalse((output / "assets").exists())
            self.assertFalse((output / "content").exists())
            self.network.assert_not_called()

    def test_personal_note_does_not_duplicate_a_project_card(self):
        html = self.client.get("/").get_data(as_text=True)
        note = html.split('id="more"', 1)[1].split("</section>", 1)[0]
        self.assertNotIn("PINN-from-Scratch", note)
        self.assertIn(site.config["contact"]["email"], note)
        for language in ("zh", "en"):
            self.assertIn(site.render_markdown(site.config["personal"][language]), note)

    def test_reexport_prunes_stale_assets_and_keeps_hosting_files(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "site"
            site.generate_static_html(output)
            stale = ["media/obsolete-demo.webp", "fonts/old.woff2", "unused.css"]
            extra = ["CNAME", ".nojekyll", "robots.txt", "custom/widget.js"]
            for name in stale + extra:
                path = output / name
                path.parent.mkdir(exist_ok=True)
                path.write_text("existing", encoding="utf-8")

            site.generate_static_html(output)
            for name in stale:
                self.assertFalse((output / name).exists(), name)
            for name in extra:
                self.assertEqual(
                    (output / name).read_text(encoding="utf-8"), "existing"
                )
            self.assertEqual(
                (output / "media/avatar.webp").read_bytes(),
                (site.PUBLIC / "media/avatar.webp").read_bytes(),
            )
            self.assertFalse(list(Path(directory).glob(".tmp-export-*")))

    def test_staging_failure_leaves_last_export_intact(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "site"
            site.generate_static_html(output)
            previous = (output / "index.html").read_bytes()
            previous_image = output / "media/previous.webp"
            previous_image.write_bytes(b"old")
            with patch.object(
                site.shutil, "copytree", side_effect=OSError("copy failed")
            ):
                with self.assertRaisesRegex(OSError, "copy failed"):
                    site.generate_static_html(output)
            self.assertEqual((output / "index.html").read_bytes(), previous)
            self.assertEqual(previous_image.read_bytes(), b"old")
            self.assertFalse(list(Path(directory).glob(".tmp-export-*")))

    def test_static_build_cannot_replace_sources(self):
        for directory in (site.BASE_DIR, site.PUBLIC, site.PUBLIC / "media"):
            with self.subTest(directory=directory), self.assertRaises(ValueError):
                site.generate_static_html(directory)

    def test_history_ranges_adjust_to_shorter_histories(self):
        data = stats.read_existing_snapshot()
        history = data["star_history"]
        for months, options in [(6, []), (7, ["6", "0"]), (13, ["6", "12", "0"])]:
            with self.subTest(months=months):
                data["star_history"] = history[-months:]
                with patch.object(site, "read_existing_snapshot", return_value=data):
                    html = self.client.get("/").get_data(as_text=True)
                self.assertEqual(re.findall(r'data-months="(\d+)"', html), options)
                self.assertIn('id="star-graph"', html)

    def test_citations_match_the_visible_author_order(self):
        for paper in site.config["selected_articles"]:
            entry = site.arxiv_citation(paper)
            self.assertIn(" and ".join(paper["authors"]), entry)
            self.assertIn("{{" + paper["title_en"] + "}}", entry)
            self.assertIn("eprint = {" + paper["arxiv_id"] + "}", entry)

    def test_featured_projects_precede_popular_repositories(self):
        repos = [
            {"name": "popular", "stargazers_count": 100},
            {"name": "chosen", "stargazers_count": 1},
            {"name": "homepage", "stargazers_count": 50},
        ]
        selected = stats.select_popular_repositories(
            "example", repos, ["chosen"], limit=2
        )
        self.assertEqual([repo["name"] for repo in selected], ["chosen", "popular"])


class SnapshotTests(unittest.TestCase):
    def test_github_pagination(self):
        first = Mock(links={"next": {"url": "https://api.github.com/results?page=2"}})
        first.json.return_value = [1, 2]
        last = Mock(links={})
        last.json.return_value = [3]
        with patch.object(stats.requests, "Session") as session:
            request = session.return_value.__enter__.return_value.get
            request.side_effect = [first, last]
            self.assertEqual(list(stats.github_pages("results", "")), [1, 2, 3])
            self.assertEqual(request.call_count, 2)

    @patch.object(stats, "get_github_token", return_value="")
    def test_refresh_and_incomplete_response(self, _token):
        repos = [
            {"name": "library", "stargazers_count": 2, "owner": {"avatar_url": ""}}
        ]
        events = [
            {"starred_at": "2023-04-10T01:00:00Z"},
            {"starred_at": "2024-01-10T01:00:00Z"},
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "stats.json"
            with (
                patch.object(stats, "SNAPSHOT_PATH", path),
                patch.object(stats, "github_pages") as pages,
            ):
                pages.side_effect = [repos, events, repos, events[:1]]
                stats.main()
                complete = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual(complete["total_stars"], 2)
                self.assertEqual(complete["star_history"][-1]["stars"], 2)
                with self.assertRaisesRegex(ValueError, "Incomplete star history"):
                    stats.main()
                self.assertEqual(stats.read_existing_snapshot(), complete)
                self.assertTrue(
                    all("repos" in call.args[0] for call in pages.call_args_list)
                )


if __name__ == "__main__":
    unittest.main()
