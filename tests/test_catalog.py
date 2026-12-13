"""Guards on the shared catalog that a broken publish would otherwise spread to every app.

Run: python3 -m unittest discover tests     (publish.yml runs it before publishing)
"""
import tomllib
import unittest
from pathlib import Path

CATALOG = Path(__file__).resolve().parents[1] / "catalog/libs.versions.toml"


def catalog() -> dict:
    return tomllib.loads(CATALOG.read_text())


def major(version: str) -> int:
    return int(version.split(".")[0])


class CatalogTest(unittest.TestCase):
    def test_parses_with_the_three_sections(self):
        c = catalog()
        for section in ("versions", "libraries", "plugins"):
            self.assertIn(section, c)

    def test_every_version_ref_exists(self):
        c = catalog()
        versions = c["versions"]
        for kind in ("libraries", "plugins"):
            for alias, spec in c[kind].items():
                ref = spec.get("version", {}).get("ref") if isinstance(spec.get("version"), dict) else spec.get("version.ref")
                if ref is not None:
                    self.assertIn(ref, versions, f"{kind}.{alias} refers to missing version '{ref}'")

    def test_kmp_modules_can_take_the_android_library_plugin(self):
        # AGP 9 refuses com.android.application/library next to kotlin.multiplatform;
        # KMP modules use this plugin instead (kotlin { android { } }).
        plugin = catalog()["plugins"]["android-kotlin-multiplatform-library"]
        self.assertEqual("com.android.kotlin.multiplatform.library", plugin["id"])
        self.assertEqual("agp", plugin["version"]["ref"])

    def test_play_publisher_major_matches_agp(self):
        # Play Publisher 3.x reads BaseAppModuleExtension, removed in AGP 9; 4.x drops AGP < 9.
        v = catalog()["versions"]
        self.assertEqual(major(v["agp"]) >= 9, major(v["playPublisher"]) >= 4,
                         f"agp {v['agp']} with playPublisher {v['playPublisher']} cannot apply together")


if __name__ == "__main__":
    unittest.main()
