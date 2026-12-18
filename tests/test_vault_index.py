from __future__ import annotations
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from agentic_trading_lab.vault_index import VaultIndexError,read_vault_markdown

class VaultMarkdownReadTests(unittest.TestCase):
    def test_reads_only_markdown_beneath_explicit_root_and_keeps_source_unchanged(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/"vault"; root.mkdir()
            note=root/"Nested"/"lesson.MD"; note.parent.mkdir()
            note.write_text("# Risk lesson\nKeep the stop fixed.\n",encoding="utf-8")
            (root/"ignore.txt").write_text("not markdown",encoding="utf-8")
            outside=Path(temp)/"outside.md"; outside.write_text("# Outside",encoding="utf-8")
            (root/"linked.md").symlink_to(outside)
            self.assertTrue((root/"linked.md").is_symlink())
            before=sha256(note.read_bytes()).hexdigest()
            notes=read_vault_markdown(root)
            self.assertEqual(len(notes),1)
            self.assertEqual(notes[0].source_path,"Nested/lesson.MD")
            self.assertEqual(notes[0].title,"Risk lesson")
            self.assertEqual(notes[0].revision_id,before)
            self.assertEqual(sha256(note.read_bytes()).hexdigest(),before)

    def test_empty_or_invalid_vault_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            with self.assertRaises(VaultIndexError): read_vault_markdown(root)
            (root/"note.md").write_text("# note",encoding="utf-8")
            with self.assertRaises(VaultIndexError): read_vault_markdown(root,"../personal")
