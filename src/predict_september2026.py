"""Local XGBoost forecast. Never treats generated reports as training sources.

Run: .venv-benchmark/Scripts/python.exe src/predict_september2026.py
The Excel exporter uses the bundled Node + @oai/artifact-tool runtime. Override
its paths with SBS_NODE and SBS_NODE_MODULES, or use --json-only without Node.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits
from xgboost import XGBClassifier

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.prepare_sbs_history import AGENCIES, PROJECT_ROOT, load_all_semester_reports
from tools.benchmark.benchmark_data import (
    METRICS, RANK, RATINGS, build_dataset, load_monthly, make_feature_row,
)
from tools.benchmark.benchmark_models import CATEGORICAL, HISTORY_NUMERIC

TARGET = pd.Timestamp('2026-09-01')
ORIGIN = pd.Timestamp('2026-08-01')
LAST_SEMESTER = pd.Timestamp('2026-03-01')
SELECTION = PROJECT_ROOT/'outputs/competencia_historica/20260908T043556Z/selection.json'
GLOBAL_TRACK = 'Todas: historial'
FINANCE_TRACK = 'Bancos: historial + boletines'
OUTPUT_NAME = 'reporte semestral 2026'
WARNINGS = [
    'Predicción de septiembre de 2026, NO reporte oficial ni calificación emitida por la SBS o una agencia.',
    'Se estima la nota condicionada a que continúe la relación entidad-clasificadora de marzo de 2026. No se predicen altas, retiros ni nueva cobertura.',
    'Todos los reportes y boletines se leen. De los boletines se usan diez indicadores de la hoja 3, no todas las hojas ni todas sus variables.',
    'XGBoost financiero se aplica donde existen boletines vinculables; en el resto se usa XGBoost histórico. Esta combinación no fue evaluada como un único sistema.',
    'En la prueba global el XGBoost histórico acertó 503/555 frente a 500/555 de persistencia; no acertó ninguno de los 30 cambios reales de nota.',
    'En bancos con boletines XGBoost acertó 142/149, frente a 143/149 de persistencia. Añadir boletines no garantiza mayor exactitud.',
    'Las probabilidades son salidas del modelo NO calibradas; no son porcentajes garantizados de acierto ni confianza estadística.',
    'Corte informativo convencional: antes del 01/08/2026; boletines hasta mayo de 2026. Disponibilidad supuesta: dos fines de mes después, respetando actualizaciones explícitas posteriores.',
    'Las fuentes pueden incluir revisiones retrospectivas. No se dispone de todas las fechas originales de publicación; no es una reconstrucción point-in-time certificada.',
    'El ratio de capital puede corresponder a un mes anterior al boletín. Se conserva su rótulo original en la auditoría.',
    'Marzo de 2012 aporta antecedentes; los objetivos del modelo global empiezan en septiembre de 2012. Se reentrena incluyendo los antiguos cortes de prueba hasta marzo de 2026, sin atribuirles una nueva exactitud fuera de muestra.',
]


def clean_json(value):
    if isinstance(value, dict):
        return {str(k): clean_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [clean_json(v) for v in value]
    if value is None or value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, (pd.Timestamp, datetime)):
        return value.isoformat()
    if isinstance(value, Path):
        return value.as_posix()
    if isinstance(value, np.generic):
        return clean_json(value.item())
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def write_json(path, value):
    path.write_text(json.dumps(clean_json(value), ensure_ascii=False, indent=2,
                               allow_nan=False)+'\n', encoding='utf-8')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reconcile_auxiliary_csv(frame, path):
    """A prepared export is not a second independent set of training examples."""
    if not path.exists():
        return None
    copy = pd.read_csv(path)
    keys = ['target', 'entity', 'agency']
    if set(copy.columns) != set(frame.columns) or len(copy) != len(frame):
        raise ValueError('El CSV auxiliar difiere del esquema/conteo reconstruido; revisar antes de entrenar.')
    copy['target'] = pd.to_datetime(copy.target)
    if copy.duplicated(keys).any() or frame.duplicated(keys).any():
        raise ValueError('Claves duplicadas en el CSV auxiliar o en los datos reconstruidos.')
    left, right = (d.sort_values(keys).reset_index(drop=True) for d in (frame, copy))
    for column in frame.columns:
        if column in ('y','prev','prev_age','history_count','has_finance','fin_age','fin_count'):
            ok = np.array_equal(left[column].to_numpy(dtype=float),
                                right[column].to_numpy(dtype=float), equal_nan=True)
        elif pd.api.types.is_numeric_dtype(left[column]):
            ok = np.allclose(left[column].to_numpy(dtype=float),
                             right[column].to_numpy(dtype=float), rtol=0, atol=1e-9, equal_nan=True)
        else:
            ok = left[column].fillna('').astype(str).equals(right[column].fillna('').astype(str))
        if not ok:
            raise ValueError(f'El CSV auxiliar difiere de los originales en {column}; no se mezclan fuentes.')
    return dict(source=path.relative_to(PROJECT_ROOT).as_posix(), sha256=digest(path),
                rows=len(copy), disposition='derived_duplicate_not_recounted',
                comparison='Exact keys, discrete values and missingness; continuous rtol=0, atol=1e-9')


def build_forecast_features(history, monthly):
    if history.long.Periodo.max() != LAST_SEMESTER:
        raise ValueError('Se requiere que marzo de 2026 sea el último reporte; no incorporar septiembre de 2026 real.')
    valid = history.long[history.long.Rating.isin(RATINGS)].sort_values(['Periodo','Entidad_ID','Agencia'])
    roster = history.long[history.long.Periodo == LAST_SEMESTER].copy()
    records, sources = [], []
    for row in roster[roster.Rating.isin(RATINGS)].itertuples(index=False):
        record, used = make_feature_row(valid, monthly, row.Entidad_ID, row.Entidad, row.Agencia, TARGET)
        records.append(record)
        sources.append(dict(entity=row.Entidad_ID, agency=row.Agencia, target=TARGET, sources=used))
    return pd.DataFrame(records), roster, sources


def make_preprocessor(frame, finance):
    numeric = HISTORY_NUMERIC + ([c for c in frame if c.startswith('fin_')] if finance else [])
    return ColumnTransformer([
        ('numbers', make_pipeline(SimpleImputer(strategy='median', add_indicator=True,
                                               keep_empty_features=True), StandardScaler()), numeric),
        ('categories', OneHotEncoder(handle_unknown='ignore', sparse_output=False), CATEGORICAL),
    ])


def predict_fitted(preprocess, model, classes, frame):
    probabilities = np.zeros((len(frame), len(RATINGS)))
    matrix = np.clip(preprocess.transform(frame), -8, 8)
    probabilities[:, classes] = model.predict_proba(matrix)
    if not np.isfinite(probabilities).all() or (probabilities < 0).any():
        raise ValueError('Probabilidades inválidas.')
    probabilities /= probabilities.sum(axis=1, keepdims=True)
    return probabilities


def fit_xgboost(train, test, config, finance, folder):
    if train.empty or (train.target >= ORIGIN).any():
        raise ValueError('Entrenamiento vacío o con etiquetas futuras.')
    folder.mkdir(parents=True, exist_ok=False)
    preprocess = make_preprocessor(train, finance)
    matrix = np.clip(preprocess.fit_transform(train), -8, 8)
    classes = np.unique(train.y.to_numpy(dtype=int))
    if len(classes) < 2:
        raise ValueError('XGBoost requiere al menos dos clases observadas.')
    model = XGBClassifier(**config, objective='multi:softprob', num_class=len(classes),
                          learning_rate=.05, subsample=.85, colsample_bytree=.85,
                          random_state=2026, n_jobs=1, tree_method='hist', eval_metric='mlogloss')
    with threadpool_limits(limits=1):
        model.fit(matrix, np.searchsorted(classes, train.y.to_numpy(dtype=int)))
        probabilities = predict_fitted(preprocess, model, classes, test)
    model.save_model(folder/'model.ubj')
    joblib.dump(preprocess, folder/'preprocessor.joblib')
    metadata = dict(config=config, finance=finance, classes=classes,
                    absent_classes=[r for i,r in enumerate(RATINGS) if i not in classes],
                    clip=[-8,8], seed=2026, training_rows=len(train),
                    training_first=train.target.min(), training_last=train.target.max(),
                    training_classes=train.rating.value_counts().to_dict(),
                    input_features=[c for _,_,columns in preprocess.transformers if isinstance(columns,list) for c in columns],
                    transformed_features=list(preprocess.get_feature_names_out()))
    write_json(folder/'metadata.json', metadata)
    # Verify serialization, not merely that files exist. Load only our own artifacts.
    restored = XGBClassifier()
    restored.load_model(folder/'model.ubj')
    replay = predict_fitted(joblib.load(folder/'preprocessor.joblib'), restored, classes, test)
    np.testing.assert_allclose(probabilities, replay, rtol=0, atol=0)
    return probabilities, metadata


def assemble_forecast(roster, features, global_probs, financial_probs, sources):
    forecasts = {}
    source_map = {(s['entity'],s['agency']):s['sources'] for s in sources}
    fin_index = 0
    for row, historical in zip(features.itertuples(index=False), global_probs):
        p = financial_probs[fin_index] if row.has_finance else historical
        if row.has_finance:
            fin_index += 1
        predicted, previous = int(p.argmax()), RANK[row.prev_label]
        used = source_map[(row.entity,row.agency)]
        forecasts[(row.entity,row.agency)] = dict(
            status='predicted', predicted_rating=RATINGS[predicted],
            model=FINANCE_TRACK if row.has_finance else GLOBAL_TRACK,
            probability=float(p[predicted]), probabilities=dict(zip(RATINGS,p.tolist())),
            p_upgrade=float(p[:previous].sum()), p_same=float(p[previous]),
            p_downgrade=float(p[previous+1:].sum()),
            predicted_change='mejora' if predicted<previous else ('rebaja' if predicted>previous else 'sin cambio'),
            history_only_rating=RATINGS[int(historical.argmax())],
            history_only_probabilities=dict(zip(RATINGS,historical.tolist())),
            disagrees_with_history=predicted != int(historical.argmax()),
            history_count=int(row.history_count), financial_sources=used,
            financial_month=max((s['month'] for s in used), default=None),
        )
    result = []
    for row in roster.itertuples(index=False):
        base = dict(period=TARGET, kind='forecast', entity_id=row.Entidad_ID, entity=row.Entidad,
                    sector=row.Tipo, agency=row.Agencia, previous_period=LAST_SEMESTER,
                    previous_rating=row.Rating, previous_source=row.Fuente)
        estimate = forecasts.get((row.Entidad_ID,row.Agencia))
        if estimate is None:
            estimate = dict(status='not_estimated_retired' if pd.notna(row.Rating) and row.Rating == 'RET' else 'not_estimated_no_current_rating',
                            predicted_rating=None, model=None, probability=None, probabilities=None)
        base.update(estimate)
        result.append(base)
    return result


def export_excel(run_dir, node=None, modules=None):
    runtime = Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/node'
    node = Path(node or os.environ.get('SBS_NODE', runtime/'bin/node.exe'))
    modules = Path(modules or os.environ.get('SBS_NODE_MODULES', runtime/'node_modules')).resolve()
    if not node.is_file() or not (modules/'@oai/artifact-tool').is_dir():
        raise RuntimeError('Excel requiere Node y @oai/artifact-tool. Configure SBS_NODE/SBS_NODE_MODULES o use --json-only.')
    # Isolated per-run module resolution; never installs into or edits the runtime.
    link = run_dir/'node_modules'
    if not link.exists():
        if os.name == 'nt':
            script = "New-Item -ItemType Junction -Path $env:SBS_LINK -Target $env:SBS_MODULES | Out-Null"
            subprocess.run(['powershell','-NoProfile','-Command',script], check=True,
                           env={**os.environ,'SBS_LINK':str(link),'SBS_MODULES':str(modules)})
        else:
            link.symlink_to(modules, target_is_directory=True)
    builder = run_dir/'export_semestral.mjs'
    shutil.copy2(PROJECT_ROOT/'src/export_semestral.mjs', builder)
    subprocess.run([str(node), str(builder), str(run_dir/'report.json'),
                    str(run_dir/(OUTPUT_NAME+'.xlsx')), str(run_dir)], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json-only', action='store_true', help='Solo modelo y JSON, sin Excel.')
    parser.add_argument('--replace', action='store_true', help='Reemplazar únicamente los dos entregables de Data; conservar ejecuciones.')
    args = parser.parse_args()
    destinations = [PROJECT_ROOT/'Data'/(OUTPUT_NAME+'.json')]
    if not args.json_only:
        destinations.append(PROJECT_ROOT/'Data'/(OUTPUT_NAME+'.xlsx'))
    if not args.replace and any(p.exists() for p in destinations):
        parser.error('Ya existe un entregable. Use --replace para regenerarlo; las ejecuciones anteriores se conservan.')
    generated = datetime.now(timezone.utc)
    run_dir = PROJECT_ROOT/'outputs/prediccion_septiembre2026'/generated.strftime('%Y%m%dT%H%M%S%fZ')
    run_dir.mkdir(parents=True, exist_ok=False)
    print('Leyendo y verificando todas las fuentes originales...', flush=True)
    history = load_all_semester_reports()
    monthly_bundle = load_monthly()
    monthly = monthly_bundle[0]
    features, roster, future_sources = build_forecast_features(history, monthly)
    frame, audit = build_dataset(history, monthly_bundle)
    audit['auxiliary_csv'] = reconcile_auxiliary_csv(frame, PROJECT_ROOT/'dataset_SBS_completo.csv')
    audit['forecast_financial_sources'] = future_sources
    used_bulletins = {s['source'] for row in audit['financial_sources']+future_sources for s in row['sources']}
    audit['financial_source_usage'] = dict(
        inventoried=len(monthly_bundle[1]), contributing=len(used_bulletins),
        unused=[dict(source=s['source'], month=s['month'], available=s['assumed_available'],
                     explicit_updates=s['explicit_updates'],
                     reason='No eligible historical/forecast feature window under the frozen availability rules')
                for s in monthly_bundle[1] if s['source'] not in used_bulletins])
    configs = json.loads(SELECTION.read_text(encoding='utf-8'))['selected']
    train = frame[(frame.target >= '2012-09-01') & (frame.target < ORIGIN)].copy()
    bank_train = frame[frame.has_finance & (frame.target >= '2016-03-01') & (frame.target < ORIGIN)].copy()
    # Explicitly align optional missing financial columns; no target labels in features.
    for c in [c for c in frame if c.startswith('fin_')]:
        if c not in features:
            features[c] = np.nan
    print(f'Entrenando XGBoost histórico: {len(train)} casos; financiero: {len(bank_train)} casos.', flush=True)
    global_p, global_meta = fit_xgboost(train, features, configs[GLOBAL_TRACK]['configs']['XGBoost'], False, run_dir/'historical')
    bank_test = features[features.has_finance].copy()
    if bank_test.empty:
        raise ValueError('No existen bancos vinculables: revisar fuentes antes de omitir la variante financiera.')
    bank_p, bank_meta = fit_xgboost(bank_train, bank_test, configs[FINANCE_TRACK]['configs']['XGBoost'], True, run_dir/'financial')
    forecast = assemble_forecast(roster, features, global_p, bank_p, future_sources)
    predicted = [r for r in forecast if r['status']=='predicted']
    historical = history.long.rename(columns={
        'Periodo':'period','Periodo_Etiqueta':'period_label','Orden_Semestral':'semester_index',
        'Fuente':'source','Tipo':'sector','Entidad':'entity','Entidad_ID':'entity_id',
        'Agencia':'agency','Rating':'rating','Indicador_Cambio':'change_indicator',
        'Tiene_Clasificacion':'has_rating'}).assign(kind='observed').to_dict('records')
    summary = dict(entities=int(roster.Entidad_ID.nunique()), predicted_ratings=len(predicted),
                   financial_predictions=int(features.has_finance.sum()),
                   historical_predictions=int((~features.has_finance).sum()),
                   not_estimated=len(forecast)-len(predicted),
                   changes=sum(r['predicted_change']!='sin cambio' for r in predicted),
                   routing_disagreements=sum(r['disagrees_with_history'] for r in predicted),
                   ratings=pd.Series([r['predicted_rating'] for r in predicted]).value_counts().to_dict())
    report = dict(schema_version='1.0', metadata=dict(
        target=TARGET, target_label='Septiembre 2026', kind='forecast', official=False,
        generated_at=generated, information_cutoff_exclusive=ORIGIN,
        latest_semester=LAST_SEMESTER, latest_bulletin=monthly.month.max(),
        financial_month_limit=TARGET-pd.DateOffset(months=4)+pd.offsets.MonthEnd(0),
        source_report_count=len(history.reports), source_bulletin_count=len(monthly_bundle[1]),
        run_directory=run_dir.relative_to(PROJECT_ROOT).as_posix(),
        selection_source=SELECTION.relative_to(PROJECT_ROOT).as_posix(), selection_sha256=digest(SELECTION),
        route_policy='Financial XGBoost if has_finance; otherwise global historical XGBoost',
        route_jointly_benchmarked=False, probability_calibrated=False, warnings=WARNINGS,
        financial_source_usage=audit['financial_source_usage'],
        unmatched_monthly_headers=audit['unmatched_monthly_headers'],
        summary=summary, training={GLOBAL_TRACK:global_meta,FINANCE_TRACK:bank_meta}),
        rating_scale=[dict(rating=r,rank=i) for i,r in enumerate(RATINGS)],
        agencies=AGENCIES, history=historical, forecast=forecast,
        monthly_metrics=METRICS, monthly=monthly.rename(columns={'entity':'entity_id'}).to_dict('records'),
        source_manifest=audit['source_manifest'], auxiliary_csv=audit['auxiliary_csv'])
    write_json(run_dir/'report.json', report)
    write_json(run_dir/'source_audit.json', audit)
    write_json(run_dir/'training_features.json', frame.to_dict('records'))
    write_json(run_dir/'forecast_features.json', features.to_dict('records'))
    write_json(run_dir/'environment.json', dict(python=platform.python_version(),
        packages={p:importlib.metadata.version(p) for p in ['numpy','pandas','scipy','scikit-learn','xgboost','openpyxl','xlrd','joblib']},
        code_sha256={p.relative_to(PROJECT_ROOT).as_posix():digest(p)
                     for folder in [PROJECT_ROOT/'src',PROJECT_ROOT/'tools/benchmark']
                     for p in folder.iterdir() if p.suffix in ('.py','.mjs')}))
    if not args.json_only:
        print('Preparando y verificando el Excel...', flush=True)
        export_excel(run_dir)
    for source in audit['source_manifest'] + ([audit['auxiliary_csv']] if audit['auxiliary_csv'] else []):
        if digest(PROJECT_ROOT/source['source']) != source['sha256']:
            raise ValueError('Cambió una fuente durante la ejecución: '+source['source'])
    for dest in destinations:
        shutil.copy2(run_dir/('report.json' if dest.suffix=='.json' else dest.name), dest)
    write_json(run_dir/'completion.json', dict(status='complete', summary=summary,
               outputs=[dict(path=p.relative_to(PROJECT_ROOT).as_posix(),sha256=digest(p)) for p in destinations]))
    print(json.dumps(summary,ensure_ascii=False), flush=True)
    print(f'Listo: {destinations}; auditoría: {run_dir}', flush=True)


if __name__ == '__main__':
    main()
