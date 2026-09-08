"""Integration checks for completed local runs; skipped before the first run."""
import hashlib
import json
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]


class CompletedRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        completed=sorted((ROOT/'outputs'/'competencia_historica').glob('*/summary.json'))
        if not completed:
            raise unittest.SkipTest('No completed benchmark')
        cls.folder=completed[-1].parent
        cls.audit=cls.read('source_audit')
        cls.predictions=pd.DataFrame(cls.read('predictions'))

    @classmethod
    def read(cls,name):
        return json.loads((cls.folder/(name+'.json')).read_text(encoding='utf-8'))

    def test_original_files_unchanged(self):
        for source in self.audit['source_manifest']:
            path=ROOT/source['source']
            self.assertTrue(path.resolve().is_relative_to((ROOT/'Data').resolve()))
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),source['sha256'])

    def test_financial_information_before_origin(self):
        for row in self.audit['financial_sources']:
            target=pd.Timestamp(row['target'])
            origin=target-pd.DateOffset(months=1)
            cutoff=target-pd.DateOffset(months=4)+pd.offsets.MonthEnd(0)
            for source in row['sources']:
                self.assertLess(pd.Timestamp(source['available']),origin)
                self.assertLessEqual(pd.Timestamp(source['month']),cutoff)

    def test_same_rows_for_every_model(self):
        for track,g in self.predictions.groupby('track'):
            keys=[set(zip(h.target,h.entity,h.agency)) for _,h in g.groupby('model')]
            self.assertTrue(all(s==keys[0] for s in keys))
            self.assertFalse(g.duplicated(['model','target','entity','agency']).any())
        groups=[]
        for track in ['Bancos: historial','Bancos: historial + boletines']:
            g=self.predictions[self.predictions.track.eq(track)]
            groups.append(set(zip(g.model,g.target,g.entity,g.agency,g.actual)))
        self.assertEqual(*groups)

    def test_final_metrics_reconcile(self):
        for row in self.read('summary'):
            g=self.predictions[(self.predictions.track==row['track']) & (self.predictions.model==row['model'])]
            self.assertEqual(len(g),row['n'])
            self.assertEqual(int((g.actual==g.predicted).sum()),row['correct'])
            self.assertAlmostEqual(row['accuracy'],row['correct']/row['n'])
            probabilities=np.array(g.probabilities.tolist())
            self.assertTrue(np.isfinite(probabilities).all() and (probabilities>=0).all())
            np.testing.assert_allclose(probabilities.sum(axis=1),1)
            np.testing.assert_array_equal(probabilities.argmax(axis=1),g.predicted)

    def test_no_september_2026_predictions(self):
        self.assertEqual(set(self.predictions.target),{'2024-09-01','2025-03-01','2025-09-01','2026-03-01'})


if __name__=='__main__':unittest.main()
