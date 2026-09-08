"""Forecast regressions: local sources once, tiny synthetic model fit only."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import joblib
import numpy as np
import openpyxl
import pandas as pd
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.prepare_sbs_history import AGENCIES, load_all_semester_reports, semester_index
from src.predict_september2026 import (
    FINANCE_TRACK, GLOBAL_TRACK, LAST_SEMESTER, ORIGIN, TARGET,
    assemble_forecast, build_forecast_features, clean_json, fit_xgboost,
    make_preprocessor, predict_fitted, write_json,
)
from tools.benchmark.benchmark_data import METRICS, RATINGS, load_monthly, make_feature_row
from tools.benchmark.benchmark_models import transform


def synthetic_frame():
    """Nonconsecutive target classes expose probability-column mapping bugs."""
    n = 36
    y = np.tile([0, 2, 5], n // 3)
    return pd.DataFrame({
        'target': [pd.Timestamp('2025-09-01')] * n,
        'entity': np.tile(['BANK_A', 'BANK_B', 'BANK_C'], n // 3),
        'name': ['Synthetic bank'] * n, 'agency': ['AGENCY'] * n,
        'sector': ['Banco'] * n, 'prev': y.astype(float),
        'prev_age': np.ones(n), 'history_count': np.arange(n) + 1,
        'entity_prev_mean': y.astype(float),
        'prev_label': [RATINGS[i] for i in y],
        'prev2_label': [RATINGS[i] for i in y], 'season': ['9'] * n,
        'has_finance': [True] * n, 'fin_capital': np.linspace(10, 20, n),
        'fin_all_missing': [np.nan] * n, 'y': y,
        'rating': [RATINGS[i] for i in y],
    })


class LocalForecastFeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.history = load_all_semester_reports()
        cls.monthly = load_monthly()[0]
        cls.valid = cls.history.long[
            cls.history.long.Rating.isin(RATINGS)
        ].sort_values(['Periodo', 'Entidad_ID', 'Agencia'])
        fixture = ROOT / 'outputs/competencia_historica/20260908T043556Z/features.json'
        cls.fixture = pd.DataFrame(json.loads(fixture.read_text(encoding='utf-8')))
        cls.fixture['target'] = pd.to_datetime(cls.fixture.target)
        cls.features, cls.roster, cls.sources = build_forecast_features(cls.history, cls.monthly)

    def assert_feature_equal(self, actual, expected):
        if expected is None or (not isinstance(expected, str) and pd.isna(expected)):
            self.assertTrue(pd.isna(actual))
        elif isinstance(expected, (float, int, np.number)) and not isinstance(expected, bool):
            self.assertAlmostEqual(float(actual), float(expected), delta=1e-9)
        else:
            self.assertEqual(actual, expected)

    def test_shared_builder_matches_frozen_benchmark_features(self):
        selected = []
        for date in ['2012-03-01', '2016-09-01', '2024-09-01', '2026-03-01']:
            period = self.fixture[self.fixture.target.eq(pd.Timestamp(date))]
            selected.append(period.head(3))
            selected.append(period[period.has_finance].head(3))
        sample = pd.concat(selected).drop_duplicates(['target', 'entity', 'agency'])
        self.assertGreater(len(sample), 12)
        for expected in sample.to_dict('records'):
            with self.subTest(target=expected['target'], entity=expected['entity'], agency=expected['agency']):
                row, _ = make_feature_row(
                    self.valid, self.monthly, expected['entity'], expected['name'],
                    expected['agency'], expected['target'],
                )
                self.assertNotIn('y', row)
                self.assertNotIn('rating', row)
                for column, value in expected.items():
                    if column not in ('y', 'rating'):
                        self.assert_feature_equal(row.get(column, np.nan), value)

    def test_forecast_roster_is_only_current_ordinary_relationships(self):
        ordinary = self.roster[self.roster.Rating.isin(RATINGS)]
        expected_keys = set(zip(ordinary.Entidad_ID, ordinary.Agencia))
        actual_keys = set(zip(self.features.entity, self.features.agency))
        self.assertEqual(actual_keys, expected_keys)
        self.assertEqual(len(self.features), len(expected_keys))
        self.assertEqual(len(self.features), 150)
        self.assertEqual(self.roster.Entidad_ID.nunique(), 79)
        self.assertEqual(len(self.roster), 79 * len(AGENCIES))
        self.assertTrue(self.features.target.eq(TARGET).all())
        self.assertTrue(self.features.prev_age.eq(1).all())
        self.assertNotIn('y', self.features)
        self.assertNotIn('rating', self.features)
        previous = ordinary.set_index(['Entidad_ID', 'Agencia']).Rating
        for row in self.features.itertuples(index=False):
            self.assertEqual(row.prev_label, previous.loc[(row.entity, row.agency)])

    def test_financial_sources_precede_origin_and_limit(self):
        cutoff = pd.Timestamp('2026-05-31')
        seen = set()
        for record in self.sources:
            for source in record['sources']:
                seen.add(source['source'])
                self.assertLess(pd.Timestamp(source['available']), ORIGIN)
                self.assertLessEqual(pd.Timestamp(source['month']), cutoff)
        self.assertTrue(seen)
        self.assertTrue(self.features.has_finance.any())
        self.assertTrue((~self.features.has_finance).any())

    def test_known_future_report_is_rejected(self):
        fake = self.history.long.iloc[:1].copy()
        fake['Periodo'] = TARGET
        contaminated = SimpleNamespace(long=pd.concat([self.history.long, fake], ignore_index=True))
        with self.assertRaisesRegex(ValueError, 'último reporte'):
            build_forecast_features(contaminated, self.monthly)

    def test_target_and_future_ratings_cannot_change_features(self):
        row = self.features.iloc[0]
        before, before_sources = make_feature_row(
            self.valid, self.monthly, row.entity, row['name'], row.agency, TARGET,
        )
        base = self.valid[(self.valid.Entidad_ID == row.entity) & (self.valid.Agencia == row.agency)].iloc[-1]
        added = []
        for period in [TARGET, pd.Timestamp('2027-03-01')]:
            fake = base.to_dict()
            fake.update(Periodo=period, Orden_Semestral=semester_index(period), Rating='E', Tipo='FUTURE_SECTOR')
            added.append(fake)
        contaminated = pd.concat([self.valid, pd.DataFrame(added)], ignore_index=True).sort_values(
            ['Periodo', 'Entidad_ID', 'Agencia']
        )
        after, after_sources = make_feature_row(
            contaminated, self.monthly, row.entity, row['name'], row.agency, TARGET,
        )
        self.assertEqual(clean_json(before), clean_json(after))
        self.assertEqual(clean_json(before_sources), clean_json(after_sources))


class ForecastUnitTests(unittest.TestCase):
    def test_future_and_late_revision_financial_data_are_excluded(self):
        rows = []
        for month, available, value in [
            ('2026-04-30', '2026-06-30', 11),
            ('2026-05-31', '2026-08-01', 999),
            ('2026-06-30', '2026-07-15', 888),
        ]:
            rows.append(dict(entity='BANK_A', month=pd.Timestamp(month),
                             available=pd.Timestamp(available), source=month,
                             **{metric: value for metric in METRICS}))
        valid = pd.DataFrame([dict(Entidad_ID='BANK_A', Entidad='Bank A', Agencia='AGENCY',
                                   Periodo=LAST_SEMESTER, Orden_Semestral=semester_index(LAST_SEMESTER),
                                   Rating='A', Tipo='Banco')])
        features, sources = make_feature_row(valid, pd.DataFrame(rows), 'BANK_A', 'Bank A', 'AGENCY', TARGET)
        self.assertEqual(features['fin_capital'], 11)
        self.assertEqual([s['source'] for s in sources], ['2026-04-30'])

    def test_current_ret_and_empty_cells_are_not_forecast_ratings(self):
        roster = pd.DataFrame([
            dict(Entidad_ID='A', Entidad='Bank A', Tipo='Banco', Agencia='X', Rating='A', Fuente='marzo2026.xls'),
            dict(Entidad_ID='B', Entidad='Bank B', Tipo='Banco', Agencia='X', Rating='B', Fuente='marzo2026.xls'),
            dict(Entidad_ID='A', Entidad='Bank A', Tipo='Banco', Agencia='Y', Rating='RET', Fuente='marzo2026.xls'),
            dict(Entidad_ID='B', Entidad='Bank B', Tipo='Banco', Agencia='Y', Rating=None, Fuente='marzo2026.xls'),
        ])
        features = pd.DataFrame([
            dict(entity='A', agency='X', has_finance=True, prev_label='A', history_count=10),
            dict(entity='B', agency='X', has_finance=False, prev_label='B', history_count=4),
        ])
        historical = np.eye(len(RATINGS))[[1, 4]]
        financial = np.eye(len(RATINGS))[[0]]
        sources = [dict(entity=e, agency='X', sources=[]) for e in ['A', 'B']]
        result = assemble_forecast(roster, features, historical, financial, sources)
        self.assertEqual(len(result), 4)
        self.assertEqual([r['predicted_rating'] for r in result], ['A+', 'B', None, None])
        self.assertEqual(result[0]['model'], FINANCE_TRACK)
        self.assertEqual(result[1]['model'], GLOBAL_TRACK)
        self.assertTrue(result[0]['disagrees_with_history'])
        self.assertEqual(result[0]['predicted_change'], 'mejora')
        self.assertEqual(result[0]['p_upgrade'], 1)
        self.assertEqual(result[2]['status'], 'not_estimated_retired')
        self.assertEqual(result[3]['status'], 'not_estimated_no_current_rating')
        for row in result[2:]:
            self.assertIsNone(row['probabilities'])
            self.assertIsNone(row['model'])

    def test_preprocessor_is_identical_to_benchmark(self):
        train = synthetic_frame()
        train.loc[0, 'prev'] = np.nan
        test = train.iloc[:3].copy()
        test.loc[test.index[0], 'entity'] = 'UNSEEN'
        test.loc[test.index[0], 'fin_capital'] = 1e12
        for finance in [False, True]:
            with self.subTest(finance=finance):
                expected_train, expected_test = transform(train, test, finance)
                preprocess = make_preprocessor(train, finance)
                actual_train = np.clip(preprocess.fit_transform(train), -8, 8)
                actual_test = np.clip(preprocess.transform(test), -8, 8)
                np.testing.assert_array_equal(actual_train, expected_train)
                np.testing.assert_array_equal(actual_test, expected_test)
                transformed = preprocess.get_feature_names_out()
                self.assertNotIn('numbers__y', transformed)
                self.assertFalse(any(name.startswith('categories__rating_') for name in transformed))

    def test_small_xgboost_roundtrip_preserves_full_class_probabilities(self):
        train = synthetic_frame()
        test = train.iloc[:3].drop(columns=['y', 'rating']).copy()
        test['target'] = TARGET
        config = dict(max_depth=1, n_estimators=3, reg_lambda=10, min_child_weight=1)
        with tempfile.TemporaryDirectory(prefix='sbs-forecast-test-') as temp:
            folder = Path(temp) / 'model'
            probabilities, metadata = fit_xgboost(train, test, config, True, folder)
            self.assertEqual(probabilities.shape, (3, len(RATINGS)))
            self.assertTrue(np.isfinite(probabilities).all())
            self.assertTrue((probabilities >= 0).all())
            np.testing.assert_allclose(probabilities.sum(axis=1), 1)
            classes = np.array([0, 2, 5])
            absent = np.setdiff1d(np.arange(len(RATINGS)), classes)
            np.testing.assert_array_equal(probabilities[:, absent], 0)
            np.testing.assert_array_equal(metadata['classes'], classes)
            model = XGBClassifier()
            model.load_model(folder / 'model.ubj')
            replay = predict_fitted(joblib.load(folder / 'preprocessor.joblib'), model, classes, test)
            np.testing.assert_array_equal(probabilities, replay)
            saved = json.loads((folder / 'metadata.json').read_text(encoding='utf-8'))
            self.assertEqual(saved['training_rows'], len(train))
            self.assertEqual(saved['clip'], [-8, 8])

    def test_training_at_or_after_origin_is_rejected(self):
        frame = synthetic_frame()
        config = dict(max_depth=1, n_estimators=1)
        with tempfile.TemporaryDirectory(prefix='sbs-future-test-') as temp:
            for date in [ORIGIN, TARGET]:
                with self.subTest(date=date):
                    contaminated = frame.copy()
                    contaminated.loc[0, 'target'] = date
                    folder = Path(temp) / str(date.date())
                    with self.assertRaisesRegex(ValueError, 'etiquetas futuras'):
                        fit_xgboost(contaminated, frame.head(1), config, False, folder)
                    self.assertFalse(folder.exists())

    def test_json_has_nulls_instead_of_nan_or_infinity(self):
        value = dict(values=np.array([1., np.nan, np.inf, -np.inf]),
                     count=np.int64(3), flag=np.bool_(True), missing=pd.NA,
                     nat=pd.NaT, period=TARGET, nested={'value': np.float64(np.nan)})
        with tempfile.TemporaryDirectory(prefix='sbs-json-test-') as temp:
            path = Path(temp) / 'example.json'
            write_json(path, value)
            def reject_constant(token):
                raise ValueError('Nonstandard JSON constant: ' + token)
            result = json.loads(path.read_text(encoding='utf-8'), parse_constant=reject_constant)
        self.assertEqual(result['values'], [1., None, None, None])
        self.assertIsNone(result['missing'])
        self.assertIsNone(result['nat'])
        self.assertIsNone(result['nested']['value'])
        self.assertEqual(result['period'], TARGET.isoformat())
        self.assertEqual(result['count'], 3)


class CompletedForecastTests(unittest.TestCase):
    """Audit an existing completed deliverable without rerunning production."""
    @classmethod
    def setUpClass(cls):
        cls.json_path = ROOT / 'Data/reporte semestral 2026.json'
        cls.xlsx_path = ROOT / 'Data/reporte semestral 2026.xlsx'
        if not cls.json_path.exists():
            raise unittest.SkipTest('No completed September forecast yet')

        def reject_constant(token):
            raise ValueError('Nonstandard JSON constant: ' + token)

        cls.report = json.loads(cls.json_path.read_text(encoding='utf-8'), parse_constant=reject_constant)
        cls.folder = (ROOT / cls.report['metadata']['run_directory']).resolve()
        if not cls.folder.is_relative_to((ROOT / 'outputs/prediccion_septiembre2026').resolve()):
            raise AssertionError('Forecast run directory is outside its audit directory')
        if not (cls.folder / 'completion.json').is_file():
            raise unittest.SkipTest('Forecast deliverables are still being published')
        cls.completion = json.loads((cls.folder / 'completion.json').read_text(encoding='utf-8'))
        cls.history = cls.report['history']
        cls.forecast = cls.report['forecast']
        cls.predicted = [r for r in cls.forecast if r['status'] == 'predicted']

    def test_all_original_source_hashes_match(self):
        manifest = self.report['source_manifest']
        self.assertEqual(len(manifest), 158)
        self.assertEqual(len({r['source'] for r in manifest}), len(manifest))
        self.assertEqual(sum('period' in r for r in manifest), 29)
        self.assertEqual(sum('month' in r for r in manifest), 129)
        for source in manifest:
            with self.subTest(source=source['source']):
                path = (ROOT / source['source']).resolve()
                self.assertTrue(any(path.is_relative_to((ROOT / folder).resolve()) for folder in [
                    'Data/reportes_semestrales', 'Data/BM-00101_Boletin_Informativo_Mensual',
                ]))
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), source['sha256'])
        auxiliary = self.report['auxiliary_csv']
        self.assertEqual(auxiliary['rows'], 4078)
        self.assertEqual(auxiliary['disposition'], 'derived_duplicate_not_recounted')
        self.assertEqual(hashlib.sha256((ROOT / auxiliary['source']).read_bytes()).hexdigest(), auxiliary['sha256'])

    def test_observed_and_forecast_records_are_separate_and_unique(self):
        def key(row):
            return (row['period'], row['entity_id'], row['agency'])

        historical_keys = {key(r) for r in self.history}
        forecast_keys = {key(r) for r in self.forecast}
        self.assertEqual(len(historical_keys), len(self.history))
        self.assertEqual(len(forecast_keys), len(self.forecast))
        self.assertTrue(historical_keys.isdisjoint(forecast_keys))
        self.assertEqual({r['kind'] for r in self.history}, {'observed'})
        self.assertEqual({r['kind'] for r in self.forecast}, {'forecast'})
        self.assertEqual(len({r['period'] for r in self.history}), 29)
        self.assertEqual(max(pd.Timestamp(r['period']) for r in self.history), LAST_SEMESTER)
        self.assertTrue(all(pd.Timestamp(r['period']) == TARGET for r in self.forecast))
        self.assertFalse(self.report['metadata']['official'])
        latest = [r for r in self.history if pd.Timestamp(r['period']) == LAST_SEMESTER]
        current = {(r['entity_id'], r['agency']): r['rating'] for r in latest}
        self.assertEqual(set(current), {(r['entity_id'], r['agency']) for r in self.forecast})
        for row in self.forecast:
            self.assertEqual(row['previous_rating'], current[(row['entity_id'], row['agency'])])

    def test_probabilities_coverage_and_unestimated_states(self):
        self.assertEqual(len(self.predicted), 150)
        self.assertEqual(len({r['entity_id'] for r in self.forecast}), 79)
        self.assertEqual(len(self.forecast) - len(self.predicted), 324)
        self.assertEqual(sum(r['model'] == FINANCE_TRACK for r in self.predicted), 42)
        self.assertEqual(sum(r['model'] == GLOBAL_TRACK for r in self.predicted), 108)
        for row in self.forecast:
            with self.subTest(entity=row['entity_id'], agency=row['agency']):
                if row['status'] != 'predicted':
                    self.assertIsNone(row['predicted_rating'])
                    self.assertIsNone(row['probabilities'])
                    self.assertIsNone(row['probability'])
                    self.assertIsNone(row['model'])
                    self.assertNotIn(row['previous_rating'], RATINGS)
                    self.assertEqual(row['status'], 'not_estimated_retired' if row['previous_rating'] == 'RET'
                                     else 'not_estimated_no_current_rating')
                    continue
                self.assertEqual(list(row['probabilities']), RATINGS)
                p = np.array([row['probabilities'][rating] for rating in RATINGS])
                self.assertTrue(np.isfinite(p).all())
                self.assertTrue(((p >= 0) & (p <= 1)).all())
                self.assertAlmostEqual(float(p.sum()), 1)
                self.assertEqual(row['predicted_rating'], RATINGS[int(p.argmax())])
                self.assertAlmostEqual(row['probability'], float(p.max()))
                previous = RATINGS.index(row['previous_rating'])
                self.assertAlmostEqual(row['p_upgrade'], float(p[:previous].sum()))
                self.assertAlmostEqual(row['p_same'], float(p[previous]))
                self.assertAlmostEqual(row['p_downgrade'], float(p[previous + 1:].sum()))
                self.assertAlmostEqual(row['p_upgrade'] + row['p_same'] + row['p_downgrade'], 1)
        summary = self.report['metadata']['summary']
        self.assertEqual(summary['changes'], sum(r['predicted_rating'] != r['previous_rating'] for r in self.predicted))
        self.assertEqual(summary['predicted_ratings'], len(self.predicted))

    def test_saved_models_have_no_target_predictor_and_no_future_training(self):
        expected = {'historical': GLOBAL_TRACK, 'financial': FINANCE_TRACK}
        for directory, track in expected.items():
            with self.subTest(model=directory):
                folder = self.folder / directory
                self.assertGreater((folder / 'model.ubj').stat().st_size, 0)
                self.assertGreater((folder / 'preprocessor.joblib').stat().st_size, 0)
                metadata = json.loads((folder / 'metadata.json').read_text(encoding='utf-8'))
                self.assertEqual(metadata, self.report['metadata']['training'][track])
                self.assertTrue({'y', 'rating', 'target'}.isdisjoint(metadata['input_features']))
                self.assertTrue(set(metadata['input_features']).issuperset({'prev', 'prev_label', 'agency'}))
                self.assertEqual(metadata['clip'], [-8, 8])
                self.assertEqual(pd.Timestamp(metadata['training_last']), LAST_SEMESTER)
                self.assertLess(pd.Timestamp(metadata['training_last']), ORIGIN)
                self.assertGreater(metadata['training_rows'], 0)

    def test_xlsx_matrix_and_detail_reconcile_with_json(self):
        if not self.xlsx_path.is_file():
            self.skipTest('JSON-only forecast: no Excel deliverable')
        wb = openpyxl.load_workbook(self.xlsx_path, data_only=True, read_only=True)
        try:
            self.assertEqual(wb.sheetnames, ['Septiembre 2026', 'Detalle', 'Metodologia'])
            aliases = dict(zip(
                ['Apoyo y Asociados', 'Class y Asociados', 'JCR Latino America', 'Microrate', 'Moodys Local PE', 'PCR'],
                self.report['agencies'],
            ))
            lookup = {(r['entity'], r['agency']): r for r in self.forecast}
            self.assertEqual(len(lookup), len(self.forecast))
            matrix = wb['Septiembre 2026']
            self.assertIn('PREDICCI', matrix['A1'].value)
            self.assertIn('NO es un reporte oficial', matrix['A2'].value)
            headers = next(matrix.iter_rows(min_row=6, max_row=6, values_only=True))
            matrix_rows = list(matrix.iter_rows(min_row=7, max_col=8, values_only=True))
            self.assertEqual(len(matrix_rows), 79)
            for row in matrix_rows:
                for column, agency_short in enumerate(headers[2:], 2):
                    entry = lookup[(row[1], aliases[agency_short])]
                    expected = entry['predicted_rating'] if entry['status'] == 'predicted' else (
                        'S/E (RET previo)' if entry['status'] == 'not_estimated_retired' else '—'
                    )
                    self.assertEqual(row[column], expected)
                    self.assertEqual(row[0], entry['sector'])
            detail_rows = list(wb['Detalle'].iter_rows(min_row=7, max_col=15, values_only=True))
            self.assertEqual(len(detail_rows), len(self.predicted))
            seen = set()
            for row in detail_rows:
                key = (row[1], aliases[row[2]])
                self.assertNotIn(key, seen)
                seen.add(key)
                entry = lookup[key]
                self.assertEqual(entry['status'], 'predicted')
                self.assertEqual(row[:6], (entry['sector'], entry['entity'], row[2], entry['previous_rating'],
                                          entry['predicted_rating'], entry['predicted_change']))
                self.assertEqual(row[6], 'Historial + boletines' if entry['model'] == FINANCE_TRACK else 'Historial')
                for value, field in zip(row[7:11], ['probability', 'p_upgrade', 'p_same', 'p_downgrade']):
                    self.assertAlmostEqual(value, entry[field])
                self.assertEqual(row[11], entry['history_only_rating'])
                self.assertEqual(row[13], entry['history_count'])
                if entry['financial_month'] is None:
                    self.assertEqual(row[12], 'No aplica')
                else:
                    self.assertEqual(pd.Timestamp(row[12]), pd.Timestamp(entry['financial_month']))
            for sheet in wb:
                for row in sheet:
                    self.assertFalse(any(cell.data_type == 'e' for cell in row))
        finally:
            wb.close()

    def test_completion_hashes_match_published_files(self):
        self.assertEqual(self.completion['status'], 'complete')
        self.assertEqual(self.completion['summary'], self.report['metadata']['summary'])
        outputs = self.completion['outputs']
        self.assertTrue(outputs)
        for output in outputs:
            path = (ROOT / output['path']).resolve()
            self.assertIn(path, [self.json_path.resolve(), self.xlsx_path.resolve()])
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), output['sha256'])
        self.assertEqual(self.json_path.read_bytes(), (self.folder / 'report.json').read_bytes())


if __name__ == '__main__':
    unittest.main()
