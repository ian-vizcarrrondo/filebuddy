import html
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from filebuddy import converters as c


class ConversionResourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.src = self.root / "résumé & notes.pdf"
        self.src.write_bytes(b"sample")
        self.doc = MagicMock()
        self.page = MagicMock()
        self.page.get_text.return_value = "hello"
        self.doc.__iter__.side_effect = lambda: iter([self.page])
        self.doc.page_count = 1
        self.fitz = types.ModuleType("pymupdf")
        self.fitz.open = MagicMock(return_value=self.doc)
        self.modules = patch.dict("sys.modules", {"pymupdf": self.fitz})
        self.modules.start()
        self.addCleanup(self.modules.stop)

    def test_pdf_text_closes_document_on_success(self):
        output = c.convert_pdf(self.src, self.root, "txt", {})[0]
        self.assertIn("hello", output.read_text(encoding="utf-8"))
        self.doc.close.assert_called_once_with()

    def test_pdf_text_closes_document_on_read_failure(self):
        self.page.get_text.side_effect = RuntimeError("read failed")
        with self.assertRaisesRegex(RuntimeError, "read failed"):
            c.convert_pdf(self.src, self.root, "txt", {})
        self.doc.close.assert_called_once_with()

    def test_pdf_raster_closes_document_on_render_failure(self):
        self.page.get_pixmap.side_effect = RuntimeError("render failed")
        with self.assertRaisesRegex(RuntimeError, "render failed"):
            c.convert_pdf(self.src, self.root, "png", {})
        self.doc.close.assert_called_once_with()

    def test_pdf_raster_closes_document_on_success(self):
        c.convert_pdf(self.src, self.root, "png", {})
        self.page.get_pixmap.return_value.save.assert_called_once()
        self.doc.close.assert_called_once_with()

    def test_pdf_invalid_target_closes_document(self):
        with self.assertRaises(c.ConversionError):
            c.convert_pdf(self.src, self.root, "exe", {})
        self.doc.close.assert_called_once_with()

    def test_pdf_html_escapes_filename_and_closes(self):
        output = c.convert_pdf(self.src, self.root, "html", {})[0]
        self.assertIn("<title>résumé &amp; notes</title>", output.read_text(encoding="utf-8"))
        self.doc.close.assert_called_once_with()

    def test_docx_converter_closes_on_success_and_failure(self):
        for fail in (False, True):
            with self.subTest(fail=fail):
                self.doc.reset_mock()
                cv = MagicMock()
                if fail:
                    cv.convert.side_effect = RuntimeError("convert failed")
                factory = MagicMock(return_value=cv)
                module = types.ModuleType("pdf2docx")
                module.Converter = factory
                with patch.dict("sys.modules", {"pdf2docx": module}):
                    if fail:
                        with self.assertRaisesRegex(RuntimeError, "convert failed"):
                            c.convert_pdf(self.src, self.root, "docx", {})
                    else:
                        c.convert_pdf(self.src, self.root, "docx", {})
                cv.close.assert_called_once_with()
                self.doc.close.assert_called_once_with()

    def test_docx_constructor_failure_still_closes_source_document(self):
        module = types.ModuleType("pdf2docx")
        module.Converter = MagicMock(side_effect=RuntimeError("open failed"))
        with patch.dict("sys.modules", {"pdf2docx": module}):
            with self.assertRaisesRegex(RuntimeError, "open failed"):
                c.convert_pdf(self.src, self.root, "docx", {})
        self.doc.close.assert_called_once_with()

    def test_text_html_escapes_filename_and_content(self):
        src = self.root / "résumé & notes.txt"
        src.write_text("<script>alert('x')</script>", encoding="utf-8")
        output = c.convert_text(src, self.root, "html", {})[0]
        data = output.read_text(encoding="utf-8")
        self.assertIn("<title>résumé &amp; notes</title>", data)
        self.assertIn(html.escape(src.read_text(encoding="utf-8")), data)

    def test_text_pdf_writer_closes_on_success_and_render_failure(self):
        src = self.root / "notes.txt"
        src.write_text("hello", encoding="utf-8")
        for fail in (False, True):
            with self.subTest(fail=fail):
                story, writer = MagicMock(), MagicMock()
                story.place.return_value = (False, None)
                if fail:
                    story.draw.side_effect = RuntimeError("draw failed")
                self.fitz.Story = MagicMock(return_value=story)
                self.fitz.DocumentWriter = MagicMock(return_value=writer)
                self.fitz.paper_rect = MagicMock(return_value=MagicMock())
                if fail:
                    with self.assertRaisesRegex(RuntimeError, "draw failed"):
                        c.convert_text(src, self.root, "pdf", {})
                else:
                    c.convert_text(src, self.root, "pdf", {})
                writer.close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()

