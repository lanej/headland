import json
import unittest
from xml.etree import ElementTree as ET

from build import SOURCE


KIT = SOURCE.parent / "brand/headland"


class HeadlandTests(unittest.TestCase):
    def test_brand_palette_tracks_exports(self):
        data = (SOURCE / "generated/colors.json").read_bytes()
        self.assertEqual((KIT / "palette/colors.json").read_bytes(), data)
        colors = json.loads(data)
        swatches = json.loads((KIT / "palette/swatches.json").read_text())
        css = (KIT / "palette/headland-swatches.css").read_text()
        self.assertEqual(swatches, {
            group: [dict(name=name, key=key, hex=colors["palette"][key])
                    for key, name in names.items()]
            for group, names in colors["palette_names"].items()
        })
        for family in swatches.values():
            for swatch in family:
                slug = swatch["name"].lower().replace(" ", "-")
                self.assertIn(f'--headland-color-{slug}: {swatch["hex"]};', css)

    def test_embedded_marks(self):
        def shapes(path):
            return [(e.get("d"), e.get("fill")) for e in ET.parse(path).iter()
                    if e.get("d") and e.get("fill")]

        primary = shapes(KIT / "marks/headland.svg")
        compact = KIT / "marks/headland-small.svg"
        self.assertEqual(compact.read_bytes(), (KIT / "icons/favicon.svg").read_bytes())
        for path in [KIT / "marks/lockup-dark.svg", KIT / "marks/lockup-light.svg",
                     *KIT.glob("artwork/*.svg"), KIT / "Headland-Brand-Sheet.svg"]:
            with self.subTest(path=path.name):
                artwork = shapes(path)
                self.assertEqual(artwork[:len(primary)], primary)
                if path.name == "Headland-Brand-Sheet.svg":
                    self.assertEqual(artwork.count(primary[0]), 2)
                    self.assertIn(shapes(compact)[0], artwork)
