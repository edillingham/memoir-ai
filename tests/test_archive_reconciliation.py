import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

spec = importlib.util.spec_from_file_location(
    "memoir_archive",
    ROOT / "scripts/memoir_archive.py",
)
archive = importlib.util.module_from_spec(spec)
spec.loader.exec_module(archive)


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        root = Path(self.temp.name)
        archive.DEST = root / "interviews"
        archive.QUARANTINE = root / "deleted-interviews"
        archive.DEST.mkdir()

        self.live = self.create_archive("live-chat")
        self.deleted = self.create_archive("deleted-chat")

        output = contextlib.redirect_stdout(io.StringIO())
        output.__enter__()
        self.addCleanup(output.__exit__, None, None, None)

    def create_archive(self, chat_id):
        folder = archive.DEST / archive.archive_folder_name(chat_id)
        folder.mkdir()
        (folder / "revision-1.json").write_text("{}")
        (folder / "revision-2.json").write_text("{}")
        return folder

    def test_dry_run_changes_nothing(self):
        archive.reconcile_archives({"live-chat"}, dry_run=True)

        self.assertTrue(self.live.exists())
        self.assertTrue(self.deleted.exists())
        self.assertFalse(archive.QUARANTINE.exists())

    def test_deleted_chat_quarantined_with_all_revisions(self):
        archive.reconcile_archives({"live-chat"})

        target = archive.QUARANTINE / self.deleted.name

        self.assertTrue(self.live.exists())
        self.assertFalse(self.deleted.exists())
        self.assertTrue((target / "revision-1.json").exists())
        self.assertTrue((target / "revision-2.json").exists())

    def test_empty_database_refused(self):
        with self.assertRaises(RuntimeError):
            archive.reconcile_archives(set())

        self.assertTrue(self.live.exists())
        self.assertTrue(self.deleted.exists())

    def test_destination_collision_refused(self):
        target = archive.QUARANTINE / self.deleted.name
        target.mkdir(parents=True)

        with self.assertRaises(RuntimeError):
            archive.reconcile_archives({"live-chat"})

        self.assertTrue(self.deleted.exists())

    def test_repeated_reconciliation(self):
        archive.reconcile_archives({"live-chat"})
        archive.reconcile_archives({"live-chat"})

        self.assertTrue(self.live.exists())
        self.assertTrue(
            (archive.QUARANTINE / self.deleted.name).exists()
        )

    def test_unrecognized_directory_preserved(self):
        unrelated = archive.DEST / "unrecognized"
        unrelated.mkdir()

        archive.reconcile_archives({"live-chat"})

        self.assertTrue(unrelated.exists())


if __name__ == "__main__":
    unittest.main()
