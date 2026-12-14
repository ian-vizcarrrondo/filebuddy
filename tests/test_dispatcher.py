import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from filebuddy import converters as c


class DispatcherTests(unittest.TestCase):
    def test_rejected_targets_do_not_create_output_directory(self):
        for name, target in (("input.txt", "exe"), ("input.unknown", "pdf"),
                             ("input.txt", "stl (relief / lithophane)"),
                             ("input.png", "stl (relief bogus")):
            with self.subTest(name=name, target=target), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                src = root / name
                src.write_text("source")
                out = root / "new" / "outputs"
                engine = types.ModuleType("filebuddy.image3d")
                engine.image_to_relief_stl = lambda *args: root / "wrong.stl"
                with patch.dict("sys.modules", {"filebuddy.image3d": engine}):
                    with self.assertRaises(c.ConversionError):
                        c.convert(src, out, target)
                self.assertFalse(out.exists())
                self.assertEqual(src.read_text(), "source")

    def test_valid_relief_is_dispatched_after_directory_creation(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src = root / "photo.png"
            src.write_bytes(b"sample")
            out = root / "output"
            opts = {"width": 120}
            engine = types.ModuleType("filebuddy.image3d")

            def relief(source, destination, options):
                self.assertEqual(source, src)
                self.assertTrue(destination.is_dir())
                self.assertIs(options, opts)
                return destination / "photo.stl"

            engine.image_to_relief_stl = relief
            with patch.dict("sys.modules", {"filebuddy.image3d": engine}):
                self.assertEqual(c.convert(src, out, c.IMAGE_3D_TARGETS[0], opts), [out / "photo.stl"])

    def test_text_conversion_preserves_source_and_existing_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src = root / "notes.md"
            src.write_text("hello", encoding="utf-8")
            (root / "notes.txt").write_text("keep", encoding="utf-8")
            self.assertEqual(c.convert(src, root, "txt"), [root / "notes (1).txt"])
            self.assertEqual((root / "notes (1).txt").read_text(), "hello")
            self.assertEqual((root / "notes.txt").read_text(), "keep")
            self.assertEqual(src.read_text(), "hello")


if __name__ == "__main__":
    unittest.main()
