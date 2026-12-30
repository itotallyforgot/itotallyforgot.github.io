"""Tests for scripts/check_site.py. Run: python -m unittest discover tests"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_site.py"


def essay_md(title, date, series=None, part=None):
    fm = [f'title: "{title}"', f"date: {date}", 'description: "x"', "layout: essay"]
    if series:
        fm += [f'series: "{series}"', f"series_part: {part}"]
    return "---\n" + "\n".join(fm) + "\n---\n\nBody.\n"


def build(root: Path, essays: dict, index_links, home_links, page_links=None):
    """essays: slug -> (md text). Writes a source tree and a fake _site."""
    site = root / "_site"
    for slug, md in essays.items():
        (root / "essays" / slug).mkdir(parents=True)
        (root / "essays" / slug / "index.md").write_text(md, encoding="utf-8")
        (site / "essays" / slug).mkdir(parents=True)
        links = "".join(f'<a href="{h}">x</a>' for h in (page_links or {}).get(slug, []))
        (site / "essays" / slug / "index.html").write_text(f"<html>{links}</html>", encoding="utf-8")
    (site / "essays" / "index.html").write_text(
        "".join(f'<a href="{h}">x</a>' for h in index_links), encoding="utf-8")
    (site / "index.html").write_text(
        "".join(f'<a href="{h}">x</a>' for h in home_links), encoding="utf-8")
    return site


def run(root: Path):
    return subprocess.run([sys.executable, str(SCRIPT), "--source", str(root), str(root / "_site")],
                          capture_output=True, text=True)


class CheckSite(unittest.TestCase):
    def test_passes_when_every_essay_is_linked_and_series_complete(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            build(root,
                  {"a": essay_md("A", "2026-01-01", "S", 1), "b": essay_md("B", "2026-02-01", "S", 2)},
                  ["/essays/a/", "/essays/b/"], ["/essays/a/", "/essays/b/"],
                  {"a": ["/essays/b/"], "b": ["/essays/a/"]})
            r = run(root)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_fails_when_essay_missing_from_index(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            build(root, {"a": essay_md("A", "2026-01-01"), "b": essay_md("B", "2026-02-01")},
                  ["/essays/a/"], ["/essays/a/", "/essays/b/"])
            r = run(root)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("/essays/b/", r.stdout)

    def test_fails_on_broken_internal_link(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            build(root, {"a": essay_md("A", "2026-01-01")}, ["/essays/a/"], ["/essays/a/"],
                  {"a": ["/essays/gone/", "/assets/img/missing.png"]})
            r = run(root)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("/essays/gone/", r.stdout)
            self.assertIn("missing.png", r.stdout)

    def test_fails_when_series_part_does_not_link_siblings(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            build(root,
                  {"a": essay_md("A", "2026-01-01", "S", 1), "b": essay_md("B", "2026-02-01", "S", 2)},
                  ["/essays/a/", "/essays/b/"], ["/essays/a/", "/essays/b/"],
                  {"b": ["/essays/a/"]})
            r = run(root)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("series", r.stdout.lower())

    def test_fails_on_series_numbering_gap(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            build(root,
                  {"a": essay_md("A", "2026-01-01", "S", 1), "c": essay_md("C", "2026-03-01", "S", 3)},
                  ["/essays/a/", "/essays/c/"], ["/essays/a/", "/essays/c/"],
                  {"a": ["/essays/c/"], "c": ["/essays/a/"]})
            r = run(root)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("part", r.stdout.lower())

    def _image_page(self, root, with_script):
        site = build(root, {"a": essay_md("A", "2026-01-01")}, ["/essays/a/"], ["/essays/a/"])
        (site / "assets" / "img").mkdir(parents=True)
        (site / "assets" / "img" / "c.png").write_bytes(b"png")
        (site / "assets" / "js").mkdir(parents=True)
        (site / "assets" / "js" / "zoom.js").write_text("//", encoding="utf-8")
        script = '<script src="/assets/js/zoom.js" defer></script>' if with_script else ""
        (site / "essays" / "a" / "index.html").write_text(
            f'<html><main class="essay-page"><article><img src="/assets/img/c.png" alt="c"></article></main>{script}</html>',
            encoding="utf-8")

    def test_fails_when_page_with_images_lacks_zoom(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self._image_page(root, with_script=False)
            r = run(root)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("zoom", r.stdout)

    def test_passes_when_page_with_images_loads_zoom(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self._image_page(root, with_script=True)
            r = run(root)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
