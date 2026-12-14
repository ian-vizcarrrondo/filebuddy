import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from filebuddy.converters import ConversionError, convert_office


class OfficeIsolationTests(unittest.TestCase):
    def test_success_preserves_existing_outputs_and_shared_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src = root / "résumé [draft].doc"
            src.write_text("source")
            (root / "résumé [draft].pdf").write_text("existing")
            shared = root / ".filebuddy_tmp"
            shared.mkdir()
            (shared / "keep.txt").write_text("unrelated")
            jobs = []

            def run(command, **kwargs):
                job = Path(command[command.index("--outdir") + 1])
                jobs.append(job)
                (job / "résumé [draft].pdf").write_text("converted")

            with patch("filebuddy.converters.find_soffice", return_value="soffice"), patch("filebuddy.converters.subprocess.run", side_effect=run):
                result = convert_office(src, root, "pdf", {})
            self.assertEqual(result, [root / "résumé [draft] (1).pdf"])
            self.assertEqual(result[0].read_text(), "converted")
            self.assertEqual((root / "résumé [draft].pdf").read_text(), "existing")
            self.assertEqual((shared / "keep.txt").read_text(), "unrelated")
            self.assertFalse(jobs[0].exists())
            self.assertEqual(src.read_text(), "source")

    def test_failed_and_missing_output_jobs_are_cleaned(self):
        for failure in (subprocess.CalledProcessError(1, "soffice"), subprocess.TimeoutExpired("soffice", 300), None):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                src = root / "document.doc"
                src.write_text("source")
                jobs = []

                def run(command, **kwargs):
                    job = Path(command[command.index("--outdir") + 1])
                    jobs.append(job)
                    (job / "partial.tmp").write_text("partial")
                    if failure:
                        raise failure

                with patch("filebuddy.converters.find_soffice", return_value="soffice"), patch("filebuddy.converters.subprocess.run", side_effect=run):
                    with self.assertRaises(type(failure) if failure else ConversionError):
                        convert_office(src, root, "pdf", {})
                self.assertFalse(jobs[0].exists())
                self.assertEqual(list(root.iterdir()), [src])


if __name__ == "__main__":
    unittest.main()
