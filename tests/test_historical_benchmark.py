import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import check_grad

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from tools.benchmark.benchmark_data import METRICS,bank_key,finance_features
from tools.benchmark.benchmark_models import PenalizedOrderedLogit,transform
from tools.benchmark.run_historical_benchmark import scores


class TemporalBenchmarkTests(unittest.TestCase):
    def test_gradient(self):
        rng=np.random.default_rng(42)
        X=rng.normal(size=(30,4));y=rng.integers(0,5,size=30)
        model=PenalizedOrderedLogit(alpha=.03,n_classes=5)
        params=rng.normal(scale=.3,size=8)
        error=check_grad(lambda p:model.objective(p,X,y)[0],
                         lambda p:model.objective(p,X,y)[1],params)
        self.assertLess(error,1e-5)

    def test_ordinal_probabilities(self):
        X=np.linspace(-3,3,150)[:,None]
        y=np.digitize(X[:,0],[-1,1])
        model=PenalizedOrderedLogit(alpha=.001,n_classes=3).fit(X,y)
        p=model.predict_proba(X)
        self.assertTrue(model.success_)
        self.assertTrue((np.diff(model.theta_)>0).all())
        np.testing.assert_allclose(p.sum(axis=1),1)
        self.assertGreater((p.argmax(axis=1)==y).mean(),.95)

    def test_temporal_revision_and_future_exclusion(self):
        rows=[]
        for month,value,available in [('2024-04-30',1,'2024-06-30'),
                                      ('2024-05-31',999,'2024-08-15'),
                                      ('2024-06-30',888,'2024-07-01')]:
            rows.append(dict(entity='B',month=pd.Timestamp(month),available=pd.Timestamp(available),
                             source=month,**{k:value for k in METRICS}))
        f,sources=finance_features(pd.DataFrame(rows),'B',pd.Timestamp('2024-09-01'))
        self.assertEqual(f['fin_capital'],1)
        self.assertEqual(len(sources),1)

    def test_old_financial_data_not_carried_forever(self):
        frame=pd.DataFrame([dict(entity='B',month=pd.Timestamp('2023-12-31'),
                                available=pd.Timestamp('2024-02-29'),source='old',
                                **{k:1 for k in METRICS})])
        self.assertEqual(finance_features(frame,'B',pd.Timestamp('2024-09-01')),({},[]))

    def test_bank_aliases_and_unmatched(self):
        self.assertEqual(bank_key('B. BBVA Perú*'),'BBVA')
        self.assertEqual(bank_key('B. De Crédito del Perú (con sucursales en el exterior)'),'BANCODECREDITO')
        self.assertEqual(bank_key('Alfin Banco*** 1/'),'ALFINBANCO')
        self.assertIsNone(bank_key('B. Cencosud'))

    def test_metrics(self):
        y=np.array([0,2,1]);pred=np.eye(13)[[0,1,2]]
        s=scores(y,pred,[0,1,1])
        self.assertEqual(s['correct'],1)
        self.assertEqual(s['downgrades'],1)
        self.assertEqual(s['downgrades_detected'],0)
        self.assertEqual(s['false_downgrade_alerts'],1)
        self.assertAlmostEqual(s['rps'],2/3/12)

    def test_train_only_preprocessing(self):
        train=pd.DataFrame(dict(prev=[0.,1.,np.nan],prev_age=[1.,1.,1.],history_count=[1,2,3],
                                entity_prev_mean=[0.,1.,2.],entity=['A','B','C'],agency=['X']*3,
                                sector=['Banco']*3,prev_label=['A+','A','MISSING'],
                                prev2_label=['MISSING']*3,season=['9']*3))
        test=train.iloc[:1].copy();test['entity']='UNSEEN';test['prev']=1e9
        a,b=transform(train,test,False)
        test['prev']=-1e9
        c,d=transform(train,test,False)
        np.testing.assert_array_equal(a,c)
        self.assertTrue(np.isfinite(b).all() and np.isfinite(d).all())


if __name__=='__main__':unittest.main()
