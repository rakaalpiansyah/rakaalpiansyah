"""Guard against visible seams when the profile is rebuilt."""
from html.parser import HTMLParser
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

from scripts import build_profile

ROOT = Path(__file__).resolve().parents[1]


class Layout(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []
        self.sources = []

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            self.images.append(dict(attrs))
        elif tag == "source":
            self.sources.append(dict(attrs)["srcset"])


class ProfileTests(unittest.TestCase):
    def test_panorama_layout(self):
        layout = Layout()
        markup = (ROOT / "README.md").read_text(encoding="utf-8")
        layout.feed(markup)
        # Inter-tag whitespace can force the last social link onto another line.
        self.assertNotRegex(markup, r"</a>\s+<a")
        self.assertEqual([img["width"] for img in layout.images],
                         ["100%"] + ["25%"] * 4 + ["100%"] * 4)
        self.assertEqual(len(layout.sources), 3)
        for img in layout.images:
            self.assertEqual(img["align"], "middle")
            self.assertTrue(img["alt"])
        for path in layout.sources + [img["src"] for img in layout.images]:
            with self.subTest(path=path):
                svg = ET.parse(ROOT / path).getroot()
                width, height = map(float, svg.get("viewBox").split()[2:])
                self.assertEqual(float(svg.get("width")), width)
                self.assertEqual(float(svg.get("height")), height)
                self.assertEqual(svg.get("preserveAspectRatio"), "none")
                ids = [node.get("id") for node in svg.iter() if "id" in node.attrib]
                self.assertEqual(len(ids), len(set(ids)))

    def test_built_artwork_matches_sources(self):
        from unittest.mock import patch

        def check(name, width, height, title, content):
            artwork = (ROOT / "assets" / f"{name}.svg").read_text(encoding="utf-8")
            self.assertIn(content, artwork, "Run python scripts/build_profile.py")
        with patch.object(build_profile, "save", check):
            build_profile.build()
