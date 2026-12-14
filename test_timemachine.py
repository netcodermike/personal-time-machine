import tempfile, unittest
from pathlib import Path
from timemachine import History
class HistoryTests(unittest.TestCase):
    def test_round_trip_and_dedup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'source'; root.mkdir(); (root/'hello.txt').write_text('first\n')
            h=History(root); a=h.snapshot('first'); h.snapshot('identical')
            self.assertEqual(len(list((h.store/'objects').iterdir())),1)
            (root/'hello.txt').write_text('second\n'); b=h.snapshot('second')
            self.assertIn('-first',h.diff(a,b)); self.assertIn('+second',h.diff(a,b))
            h.restore(a,Path(tmp)/'restored')
            self.assertEqual((Path(tmp)/'restored/hello.txt').read_text(),'first\n')
            with self.assertRaises(FileExistsError): h.restore(a,root)
    def test_rejects_revision_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError): History(tmp).load('../../x')

    def test_verification_counts_objects_and_failed_restore_is_not_published(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            root = work / 'source'
            root.mkdir()
            (root / 'a.txt').write_text('shared')
            (root / 'b.txt').write_text('shared')
            (root / 'c.txt').write_text('distinct')
            history = History(root)
            revision = history.snapshot()
            self.assertEqual(history.verify(revision), {'revision': revision, 'files': 3, 'unique_objects': 2})
            digest = history.load(revision)['files']['c.txt']
            history.object_path(digest).write_text('damaged')
            with self.assertRaisesRegex(ValueError, 'Corrupted object'):
                history.verify(revision)
            destination = work / 'restored'
            with self.assertRaisesRegex(ValueError, 'Corrupted object'):
                history.restore(revision, destination)
            self.assertFalse(destination.exists())
            self.assertEqual(list(work.glob('.time-machine-restore-*')), [])
            with self.assertRaises(FileNotFoundError):
                history.restore('ffffff', destination)
            self.assertFalse(destination.exists())
if __name__=='__main__': unittest.main()
