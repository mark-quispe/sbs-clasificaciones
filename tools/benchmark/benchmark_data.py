"""Local-only, auditable temporal features. Never modifies original workbooks."""
from __future__ import annotations

import hashlib
import re
from io import BytesIO
from pathlib import Path

import numpy as np
import openpyxl
import pandas as pd
import xlrd

from src.prepare_sbs_history import PROJECT_ROOT, entity_identifier, load_all_semester_reports, semester_index

RATINGS = ['A+', 'A', 'A-', 'B+', 'B', 'B-', 'C+', 'C', 'C-', 'D+', 'D', 'D-', 'E']
RANK = {r: i for i, r in enumerate(RATINGS)}
MONTHS = dict(zip(['en','fe','ma','ab','my','jn','jl','ag','se','oc','no','di'], range(1,13)))
METRICS = {
    'capital': 'Ratio de Capital Global',
    'leverage': 'Pasivo Total / Capital Social y Reservas',
    'arrears': 'Créditos Atrasados (criterio SBS)',
    'refinanced': 'Créditos Refinanciados y Reestructurados / Créditos Directos',
    'provisions': 'Provisiones / Créditos Atrasados',
    'efficiency': 'Gastos de Operación / Margen Financiero Total',
    'roe': 'Utilidad Neta Anualizada / Patrimonio Promedio',
    'roa': 'Utilidad Neta Anualizada / Activo Promedio',
    'liquidity_mn': 'Ratio de Liquidez MN',
    'liquidity_me': 'Ratio de Liquidez ME',
}
# Explicit name equivalences, not learned from ratings. Separate identities are not merged.
BANK_NAMES = {
    'BCONTINENTAL':'BBVA', 'BBB VAPERU':'BBVA', 'BBBVAPERU':'BBVA',
    'BDECOMERCIO':'BANCOM', 'BANCOM':'BANCOM',
    'BDECREDITODELPERU':'BANCODECREDITO',
    'BFINANCIERO':'BANCOPICHINCHA', 'BPICHINCHA':'BANCOPICHINCHA',
    'BINTERAMERICANODEFINANZAS':'BANBIF', 'SCOTIABANKPERU':'SCOTIABANKPERU',
    'CITIBANK':'CITIBANKDELPERU', 'INTERBANK':'INTERBANK', 'MIBANCO':'MIBANCO',
    'BGNB':'BANCOGNB', 'BFALABELLAPERU':'BANCOFALABELLA',
    'BSANTANDERPERU':'SANTANDERPERU', 'BRIPLEY':'BANCORIPLEY',
    'BAZTECAPERU':'ALFINBANCO', 'ALFINBANCO':'ALFINBANCO',
    'DEUTSCHEBANKPERU':'DEUTSCHEBANKPERU', 'BICBC':'ICBCPERUBANKSA',
    'BCHINAPERU':'BANKOFCHINAPERU', 'BANKOFCHINA':'BANKOFCHINAPERU',
    'BBCIPERU':'BANCOBCI', 'COMPARTAMOSBANCO':'COMPARTAMOSBANCO',
    'SANTANDERCONSUMERBANK':'BNSANTANDERCONS',
}


def bank_key(name):
    clean = re.sub(r'\([^)]*\)|\*+|\d+/', '', str(name))
    return BANK_NAMES.get(entity_identifier(clean))


def read_indicator_rows(path):
    raw = path.read_bytes()
    if raw.startswith(b'PK'):
        wb = openpyxl.load_workbook(BytesIO(raw), read_only=True, data_only=True)
        rows = list(wb['3'].iter_rows(max_row=50, values_only=True))
        wb.close()
    else:
        wb = xlrd.open_workbook(file_contents=raw)
        sheet = wb.sheet_by_name('3')
        rows = [sheet.row_values(i) for i in range(min(50, sheet.nrows))]
        if isinstance(rows[2][0], (int, float)):
            rows[2][0] = xlrd.xldate_as_datetime(rows[2][0], wb.datemode)
        wb.release_resources()
    return rows, raw


def load_monthly():
    records, manifest, unmatched = [], [], set()
    paths = sorted((PROJECT_ROOT/'Data'/'BM-00101_Boletin_Informativo_Mensual').rglob('*.XLS'))
    for path in paths:
        match = re.fullmatch(r'BM-00101-([a-z]{2})(\d{4})', path.stem, re.I)
        if not match:
            raise ValueError(f'Unrecognized bulletin {path}')
        month = pd.Timestamp(int(match[2]), MONTHS[match[1].lower()], 1) + pd.offsets.MonthEnd(0)
        rows, raw = read_indicator_rows(path)
        actual_month = pd.Timestamp(rows[2][0])
        if actual_month != month:
            raise ValueError(f'Filename/header date mismatch: {path}: {actual_month} != {month}')
        available = month + pd.offsets.MonthEnd(2)
        updates = []
        for row in rows[:8]:
            for value in row:
                if isinstance(value, str) and 'actualiz' in value.lower():
                    for d,m,y in re.findall(r'(\d{1,2})[-./](\d{1,2})[-./](\d{4})', value):
                        updates.append(pd.Timestamp(int(y),int(m),int(d)))
        if updates:
            available = max(available, max(updates))
        loc = {}
        for metric, label in METRICS.items():
            matches = [i for i,row in enumerate(rows) if row and isinstance(row[0],str)
                       and row[0].strip().startswith(label)]
            if len(matches) != 1:
                raise ValueError(f'{path}: ambiguous/missing {metric}: {matches}')
            loc[metric] = matches[0]
        source = str(path.relative_to(PROJECT_ROOT))
        manifest.append(dict(source=source, sha256=hashlib.sha256(raw).hexdigest(),
                             month=str(month.date()), assumed_available=str(available.date()),
                             explicit_updates=[str(d.date()) for d in updates],
                             metric_rows={k:v+1 for k,v in loc.items()},
                             capital_label=rows[loc['capital']][0]))
        # Row 7 contains stale template labels (HSBC). Only authoritative row 6 is used.
        for col, name in enumerate(rows[5]):
            if not name or col == 0:
                continue
            if 'TOTAL BANCA' in str(name).upper():
                break
            key = bank_key(name)
            if key is None:
                unmatched.add(str(name))
                continue
            rec = dict(entity=key, month=month, available=available, source=source, header=str(name))
            for metric, row in loc.items():
                value = rows[row][col]
                rec[metric] = float(value) if isinstance(value,(float,int)) and np.isfinite(value) else np.nan
            if sum(pd.notna(rec[k]) for k in METRICS) >= 5:
                records.append(rec)
    frame = pd.DataFrame(records).sort_values(['entity','month'])
    if frame.duplicated(['entity','month']).any():
        raise ValueError('Duplicate bank-month after explicit mapping')
    return frame, manifest, sorted(unmatched)


def finance_features(monthly, entity, target):
    origin = target - pd.DateOffset(months=1)
    cutoff = target - pd.DateOffset(months=4) + pd.offsets.MonthEnd(0)
    eligible = monthly[(monthly.entity == entity) & (monthly.month <= cutoff)
                       & (monthly.available < origin)]
    if eligible.empty:
        return {}, []
    last = eligible.iloc[-1]
    age = (cutoff.year-last.month.year)*12 + cutoff.month-last.month.month
    if age > 2:
        return {}, []
    window = eligible[eligible.month > cutoff-pd.DateOffset(months=6)]
    lag = eligible[eligible.month == last.month-pd.offsets.MonthEnd(6)]
    features = dict(fin_age=float(age), fin_count=float(len(window)))
    for metric in METRICS:
        features['fin_'+metric] = last[metric]
        features['fin_'+metric+'_delta6'] = last[metric]-lag.iloc[-1][metric] if len(lag) else np.nan
        features['fin_'+metric+'_std6'] = window[metric].std(ddof=0) if len(window)>=3 else np.nan
    used = pd.concat([window, eligible.tail(1), lag]).drop_duplicates(['entity','month'])
    assert (used.available < origin).all() and (used.month <= cutoff).all()
    sources = used[['source','month','available']].to_dict('records')
    return features, sources


def make_feature_row(valid, monthly, entity, name, agency, target):
    """One causal feature row, shared by backtests and live inference. No target label."""
    before = valid[(valid.Entidad_ID == entity) & (valid.Periodo < target)]
    agency_history = before[before.Agencia == agency]
    previous = agency_history.iloc[-1] if len(agency_history) else None
    previous2 = agency_history.iloc[-2] if len(agency_history)>1 else None
    latest_entity = before[before.Periodo == before.Periodo.max()] if len(before) else before
    rec = dict(target=target, entity=entity, name=name, agency=agency,
               sector=str(before.iloc[-1].Tipo) if len(before) else 'UNKNOWN',
               prev=RANK[previous.Rating] if previous is not None else np.nan,
               prev_label=previous.Rating if previous is not None else 'MISSING',
               prev2_label=previous2.Rating if previous2 is not None else 'MISSING',
               history_count=len(agency_history),
               prev_age=semester_index(target)-int(previous.Orden_Semestral) if previous is not None else np.nan,
               entity_prev_mean=latest_entity.Rating.map(RANK).mean(),
               season=str(target.month), has_finance=False)
    features, sources = finance_features(monthly, entity, target)
    if features:
        rec.update(features)
        rec['has_finance'] = True
    return rec, sources


def build_dataset(history=None, monthly_bundle=None):
    history = history if history is not None else load_all_semester_reports()
    monthly, original_manifest, unmatched = monthly_bundle if monthly_bundle is not None else load_monthly()
    manifest = list(original_manifest)
    long = history.long
    valid = long[long.Rating.isin(RATINGS)].sort_values(['Periodo','Entidad_ID','Agencia'])
    records, financial_sources = [], []
    for row in valid.itertuples(index=False):
        rec, sources = make_feature_row(valid, monthly, row.Entidad_ID, row.Entidad,
                                       row.Agencia, row.Periodo)
        rec.update(y=RANK[row.Rating], rating=row.Rating)
        if sources:
            financial_sources.append(dict(target=str(row.Periodo.date()),entity=row.Entidad_ID,
                                          agency=row.Agencia,sources=sources))
        records.append(rec)
    for report in history.reports:
        manifest.append(dict(source=str(report.path.relative_to(PROJECT_ROOT)),
                             sha256=hashlib.sha256(report.path.read_bytes()).hexdigest(),
                             period=str(report.period.date())))
    frame = pd.DataFrame(records)
    audit = dict(source_manifest=manifest, unmatched_monthly_headers=unmatched,
                 financial_sources=financial_sources,
                 source_reports=len(history.reports), bulletins=len(manifest)-len(history.reports),
                 rating_counts=long.Rating.fillna('EMPTY').value_counts().to_dict(),
                 entity_finance_coverage=frame.groupby('entity').has_finance.any().to_dict(),
                 monthly_rows=len(monthly), ordinary_rows=len(frame))
    return frame, audit
