import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from diagnostics import Diagnostics
from game import Campaign

class DiagnosticsTests(unittest.TestCase):
    def test_export_and_terminal_deduplication(self):
        with tempfile.TemporaryDirectory() as directory:
            c=Campaign(seed=17)
            w=c.world
            d=Diagnostics(directory)
            d.start(c.seed,c.index,w)
            w.step(1,False)
            d.observe(w,1,False)
            w.die("test")
            d.observe(w,0,False)
            d.observe(w,0,False)
            self.assertIn("ZIP guardado",d.export())
            with ZipFile(next(Path(directory).glob("*.zip"))) as z:
                rows=[json.loads(line) for line in z.read("gameplay.jsonl").splitlines()]
            self.assertEqual(rows[0]["seed"],17)
            self.assertEqual(sum(r["event"]=="death" for r in rows),1)
            self.assertEqual(rows[-1]["cause"],"test")
