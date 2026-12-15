import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from filebuddy import converters as c


class MediaProcessTests(unittest.TestCase):
    def test_ffmpeg_never_overwrites_or_reads_interactive_input(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src = root / "音声 track.mp3"
            src.write_bytes(b"source")
            existing = root / "音声 track.wav"
            existing.write_bytes(b"keep")
            commands = []

            def run(command, **kwargs):
                commands.append((command, kwargs))
                Path(command[-1]).write_bytes(b"converted")
                return subprocess.CompletedProcess(command, 0, "", "")

            with patch.object(c, "ffmpeg_exe", return_value="ffmpeg"), patch.object(c.subprocess, "run", side_effect=run):
                result = c.convert_media(src, root, "wav", {})
            command, kwargs = commands[0]
            self.assertIn("-n", command)
            self.assertNotIn("-y", command)
            self.assertIn("-nostdin", command)
            self.assertEqual(command[command.index("-i") + 1], str(src))
            self.assertEqual(kwargs["errors"], "replace")
            self.assertEqual(result, [root / "音声 track (1).wav"])
            self.assertEqual(existing.read_bytes(), b"keep")
            self.assertEqual(src.read_bytes(), b"source")

    def test_process_failure_is_reported_with_bounded_diagnostic(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            src = root / "clip.mov"
            src.write_bytes(b"source")
            for stderr in ("", "x" * 700):
                with self.subTest(stderr_length=len(stderr)):
                    result = subprocess.CompletedProcess([], 1, "", stderr)
                    with patch.object(c, "ffmpeg_exe", return_value="ffmpeg"), patch.object(c.subprocess, "run", return_value=result):
                        with self.assertRaises(c.ConversionError) as caught:
                            c.convert_media(src, root, "mp4", {})
                    self.assertEqual(str(caught.exception), stderr[-500:] or "ffmpeg failed")


if __name__ == "__main__":
    unittest.main()

