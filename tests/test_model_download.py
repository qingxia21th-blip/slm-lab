"""Check pinned downloads and checksum failures without network access."""
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from model import download_model


class ModelDownloadTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.destination = self.root / 'model'
        self.content = b'{"model_type":"qwen2"}'
        self.revision = 'a' * 40
        manifest = {
            'repo_id': 'Qwen/Qwen2.5-1.5B-Instruct',
            'revision': self.revision,
            'files': [{'name': 'config.json', 'size': len(self.content),
                       'sha256': hashlib.sha256(self.content).hexdigest()}],
        }
        self.manifest_path = self.root / 'model_manifest.json'
        self.manifest_path.write_text(json.dumps(manifest), encoding='utf-8')
        self.manifest_bytes = self.manifest_path.read_bytes()
        self.enterContext(patch.object(download_model, 'ROOT', self.root))
        self.enterContext(patch.object(download_model, 'DEST', self.destination))
        self.enterContext(redirect_stdout(io.StringIO()))

    def test_download_uses_recorded_revision_and_preserves_manifest(self):
        def download(command, **kwargs):
            self.assertIn(f'/resolve/{self.revision}/config.json', command[-3])
            Path(command[-1]).write_bytes(self.content)

        with patch.object(download_model.subprocess, 'run', side_effect=download) as request:
            download_model.main()
        request.assert_called_once()
        self.assertEqual((self.destination / 'config.json').read_bytes(), self.content)
        self.assertEqual(self.manifest_path.read_bytes(), self.manifest_bytes)
        self.assertFalse((self.root / 'model_source.json').exists())

    def test_existing_valid_file_is_verified_without_download(self):
        self.destination.mkdir()
        (self.destination / 'config.json').write_bytes(self.content)
        with patch.object(download_model.subprocess, 'run') as request:
            download_model.main()
        request.assert_not_called()

    def test_corrupt_existing_file_is_rejected(self):
        self.destination.mkdir()
        target = self.destination / 'config.json'
        target.write_bytes(b'x' * len(self.content))
        with self.assertRaisesRegex(RuntimeError, 'SHA-256 mismatch'):
            download_model.main()
        self.assertEqual(self.manifest_path.read_bytes(), self.manifest_bytes)

    def test_bad_download_is_not_promoted_to_model_file(self):
        def download(command, **kwargs):
            Path(command[-1]).write_bytes(b'x' * len(self.content))

        with patch.object(download_model.subprocess, 'run', side_effect=download):
            with self.assertRaisesRegex(RuntimeError, 'SHA-256 mismatch'):
                download_model.main()
        self.assertFalse((self.destination / 'config.json').exists())
        self.assertEqual(self.manifest_path.read_bytes(), self.manifest_bytes)

    def test_first_range_download_creates_cache_directories(self):
        def download(command, **kwargs):
            Path(command[-1]).write_bytes(self.content)

        chunks = self.root / '.runtime' / 'model_chunks' / self.revision / 'model.safetensors'
        target = self.root / 'model.safetensors.part'
        with patch.object(download_model.subprocess, 'run', side_effect=download):
            download_model.download_large('https://example.com/pinned-file', target,
                                          len(self.content), chunks)
        self.assertEqual(target.read_bytes(), self.content)


if __name__ == '__main__':
    unittest.main()
