"""Reproducible historical model competition. No September 2026 forecast."""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
import sys
from datetime import datetime,timezone
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

# Permit direct execution from any working directory as well as python -m.
if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.benchmark.benchmark_data import PROJECT_ROOT,RATINGS,build_dataset
from tools.benchmark.benchmark_models import GRIDS,K,predict,transform

VALIDATION=pd.to_datetime(['2022-03-01','2022-09-01','2023-03-01','2023-09-01','2024-03-01'])
HOLDOUT=pd.to_datetime(['2024-09-01','2025-03-01','2025-09-01','2026-03-01'])
TRACKS={'Todas: historial':False,'Bancos: historial':False,'Bancos: historial + boletines':True}


def write_json(path,value):
    def convert(v):
        if isinstance(v,(pd.Timestamp,datetime)):return v.isoformat()
        if isinstance(v,np.generic):return v.item()
        if isinstance(v,Path):return str(v)
        raise TypeError(type(v).__name__)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,default=convert),encoding='utf-8')


def scores(y,probs,prev):
    y=np.asarray(y,dtype=int);prev=np.asarray(prev,dtype=float)
    pred=probs.argmax(axis=1)
    known=np.isfinite(prev);changed=known&(y!=prev)
    downgrade=known&(y>prev);alert=known&(pred>prev)
    rps=np.mean((np.cumsum(probs,axis=1)[:,:-1]-(y[:,None]<=np.arange(K-1)))**2,axis=1)
    return dict(n=len(y),correct=int((pred==y).sum()),accuracy=float((pred==y).mean()),
                mae=float(np.abs(pred-y).mean()),rps=float(rps.mean()),
                changed_n=int(changed.sum()),changed_correct=int(((pred==y)&changed).sum()),
                changed_accuracy=float((pred[changed]==y[changed]).mean()) if changed.any() else None,
                downgrades=int(downgrade.sum()),downgrades_detected=int((downgrade&alert).sum()),
                downgrade_recall=float(alert[downgrade].mean()) if downgrade.any() else None,
                downgrade_alerts=int(alert.sum()),false_downgrade_alerts=int((alert&~downgrade).sum()),
                cold_start_n=int((~known).sum()),
                cold_start_correct=int(((pred==y)&~known).sum()))


def evaluate(frame,dates,name,config,finance,phase,track):
    predictions,folds,diagnostics=[],[],[]
    for date in dates:
        train=frame[frame.target<date].copy()
        test=frame[frame.target==date].copy()
        if len(train)<30 or not len(test):
            raise ValueError(f'Insufficient split {track} {date}: {len(train)}/{len(test)}')
        assert train.target.max() < date-pd.DateOffset(months=1)
        y=train.y.to_numpy(dtype=int)
        if name=='Persistencia':
            mode=int(np.bincount(y,minlength=K).argmax())
            labels=test.prev.fillna(mode).to_numpy(dtype=int)
            probs=np.eye(K)[labels]
        else:
            X,Z=transform(train,test,finance)
            with threadpool_limits(limits=1):
                probs,notes=predict(name,config,X,y,Z)
            diagnostics += [dict(target=str(date.date()),message=n) for n in notes]
        fold=scores(test.y,probs,test.prev)
        folds.append(dict(track=track,model=name,phase=phase,target=str(date.date()),
                          training_n=len(train),training_last=str(train.target.max().date()),**fold))
        for row,p in zip(test.itertuples(index=False),probs):
            predictions.append(dict(track=track,phase=phase,model=name,target=str(date.date()),
                                    entity=row.entity,name=row.name,agency=row.agency,
                                    actual=int(row.y),actual_rating=RATINGS[row.y],
                                    previous=int(row.prev) if pd.notna(row.prev) else None,
                                    predicted=int(p.argmax()),predicted_rating=RATINGS[int(p.argmax())],
                                    probabilities=p.tolist()))
    y=np.array([r['actual'] for r in predictions]);p=np.array([r['probabilities'] for r in predictions])
    prev=np.array([r['previous'] if r['previous'] is not None else np.nan for r in predictions])
    return scores(y,p,prev),predictions,folds,diagnostics


def paired_bootstrap(predictions):
    frame=pd.DataFrame(predictions)
    results=[]
    for track,group in frame.groupby('track'):
        base=group[group.model=='Persistencia'][['target','entity','agency','predicted','actual']]
        base=base.assign(base_correct=base.predicted==base.actual).drop(columns=['predicted','actual'])
        for model,g in group.groupby('model'):
            if model=='Persistencia':continue
            paired=g.merge(base,on=['target','entity','agency'],validate='one_to_one')
            paired['delta']=(paired.predicted==paired.actual).astype(int)-paired.base_correct.astype(int)
            clusters=paired.groupby('entity').delta.agg(['sum','count']).to_numpy()
            rng=np.random.default_rng(2026)
            draws=rng.integers(0,len(clusters),size=(2000,len(clusters)))
            totals=clusters[draws].sum(axis=1)
            differences=totals[:,0]/totals[:,1]
            results.append(dict(track=track,model=model,entities=len(clusters),
                                accuracy_difference=float(paired.delta.mean()),
                                cluster_ci95=np.quantile(differences,[.025,.975]).tolist()))
    return results


def report(out,summary,folds,selected,audit,uncertainty,notes):
    lines=['# Competencia histórica de calificaciones SBS','',
           'Solo datos locales. No se ha generado un pronóstico de septiembre de 2026.','',
           '## Diseño','',
           '- Validación: cinco cortes entre marzo 2022 y marzo 2024.',
           '- Prueba final: septiembre 2024, marzo 2025, septiembre 2025 y marzo 2026.',
           '- Hiperparámetros congelados antes de la prueba. Reentrenamiento expansivo en cada corte.',
           '- Exactitud de nota exacta como criterio principal; RPS como desempate.',
           '- El MLP promedia tres semillas fijas. Ordered Logit usa penalización L2, no un modelo jerárquico bayesiano.',
           '- Solo se predicen filas con nota ordinaria publicada; no retiros, ausencia ni cobertura de agencias.','',
           '## Prueba final — todos los cortes','',
           '| Ámbito | Modelo | Aciertos / casos | Exactitud | Error en escalones | RPS | Aciertos en cambios | Rebajas detectadas / reales | Falsas alertas de rebaja |',
           '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for s in summary:
        lines.append(f"| {s['track']} | {s['model']} | {s['correct']}/{s['n']} | {100*s['accuracy']:.2f}% | {s['mae']:.3f} | {s['rps']:.5f} | {s['changed_correct']}/{s['changed_n']} | {s['downgrades_detected']}/{s['downgrades']} | {s['false_downgrade_alerts']} |")
    lines += ['', '## Solo septiembre — dos cortes finales','',
              '| Ámbito | Modelo | Aciertos / casos | Exactitud |','|---|---|---:|---:|']
    for track in TRACKS:
        for model in ['Persistencia',*GRIDS]:
            ss=[f for f in folds if f['track']==track and f['model']==model and '-09-' in f['target']]
            n=sum(f['n'] for f in ss);correct=sum(f['correct'] for f in ss)
            lines.append(f'| {track} | {model} | {correct}/{n} | {100*correct/n:.2f}% |')
    lines += ['', '## Resultado de selección previa a la prueba','']
    for track,choice in selected.items():
        lines.append(f"- {track}: familia seleccionada en validación: **{choice['validation_winner']}**. Parámetros y todas las alternativas en `selection.json`.")
    lines += ['', '## Diferencia de exactitud frente a persistencia','',
              'Intervalos descriptivos por bootstrap de entidades. No controlan por completo los choques comunes de cada semestre ni la selección entre modelos.','',
              '| Ámbito | Modelo | Diferencia (puntos porcentuales) | Intervalo 95% |',
              '|---|---|---:|---:|']
    for r in uncertainty:
        lo,hi=np.array(r['cluster_ci95'])*100
        lines.append(f"| {r['track']} | {r['model']} | {100*r['accuracy_difference']:.2f} | [{lo:.2f}, {hi:.2f}] |")
    coverage=audit['coverage']
    lines += ['', '## Cobertura y límites','',
              f"- Fuentes leídas: {audit['source_reports']} semestrales y {audit['bulletins']} boletines; {audit['monthly_rows']} filas bancarias mensuales extraídas de diez ratios de la hoja 3.",
              f"- Filas ordinarias históricas: {audit['ordinary_rows']}. Filas por ámbito: {coverage}.",
              '- Todos los archivos se inventarían; no todas sus hojas son predictores. Los meses posteriores al corte admisible no se usan en cada pronóstico.',
              '- Bancos con y sin finanzas usan exactamente las mismas filas y fechas de entrenamiento/prueba.',
              '- Las aseguradoras, cajas y cooperativas permanecen en el ámbito histórico, no reciben ratios bancarios.',
              '- Antigüedad financiera máxima: dos meses respecto del corte mayo/noviembre; no se rellenan indefinidamente instituciones desaparecidas.',
              '- Se respetan las fechas explícitas de actualización; en su ausencia se supone disponibilidad dos fines de mes después del mes reportado.',
              '- No se conocen todas las versiones originales ni sus fechas de publicación. No es un backtest point-in-time certificado; los reportes semestrales también pueden contener revisiones y nombres normalizados retrospectivamente.',
              '- Las notas A+ a E son ordinales. RET y celdas vacías se excluyen como objetivos; las notas previas faltantes se conservan como casos sin historia.',
              '- Identidad: las equivalencias de encabezados bancarios son explícitas. No se modelan fusiones o traspasos automáticamente.',
              f"- Encabezados bancarios sin correspondencia: {audit['unmatched_monthly_headers']}.",
              f"- Advertencias de ajuste registradas: {len(notes)}. Revisar diagnostics.json; no se ocultaron ni cambiaron configuraciones después de la prueba.",
              '- Esta comparación no agota todas las arquitecturas ni presupuestos de optimización y no certifica qué modelo ganará en septiembre 2026.','',
              '## Auditoría','',
              '`protocol.md`: protocolo previo; `source_audit.json`: huellas y procedencia temporal; `selection.json`: validación y parámetros; `predictions.json`: probabilidades históricas por fila; `fold_metrics.json`: resultados por corte; `summary.json`: agregado; `environment.json`: versiones.']
    (out/'RESULTADOS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output-dir',type=Path)
    args=parser.parse_args()
    out=args.output_dir or PROJECT_ROOT/'outputs'/'competencia_historica'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    out.mkdir(parents=True,exist_ok=False)
    protocol=(PROJECT_ROOT/'docs'/'protocolo_competencia.md').read_text(encoding='utf-8')
    (out/'protocol.md').write_text(protocol,encoding='utf-8')
    write_json(out/'environment.json',dict(python=platform.python_version(),
               packages={p:importlib.metadata.version(p) for p in ['numpy','pandas','scipy','scikit-learn','xgboost','openpyxl','xlrd']},
               code_sha256={p.relative_to(PROJECT_ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
                            for folder in [PROJECT_ROOT/'src', PROJECT_ROOT/'tools'/'benchmark']
                            for p in sorted(folder.glob('*.py'))},
               protocol_sha256=hashlib.sha256(protocol.encode()).hexdigest()))
    print(f'Resultados: {out}',flush=True)
    frame,audit=build_dataset()
    full=frame[frame.target>=pd.Timestamp('2012-09-01')].copy()
    banks=frame[frame.has_finance & (frame.target>=pd.Timestamp('2016-03-01'))].copy()
    datasets={name:(full if name.startswith('Todas') else banks) for name in TRACKS}
    audit['coverage']={k:len(v) for k,v in datasets.items()}
    audit['holdout_coverage']={k:v[v.target.isin(HOLDOUT)].groupby('target').size().to_dict() for k,v in datasets.items()}
    audit['holdout_coverage']={k:{str(d.date()):int(n) for d,n in v.items()} for k,v in audit['holdout_coverage'].items()}
    write_json(out/'source_audit.json',audit)
    write_json(out/'features.json',json.loads(frame.to_json(orient='records',date_format='iso')))
    print(f"Datos preparados: {audit['coverage']}",flush=True)
    selected,validation,diagnostics={},{},[]
    # All selection is completed and saved BEFORE any holdout predictions.
    for track,finance in TRACKS.items():
        data=datasets[track]; choices={}; candidates=[]
        baseline,_,_,_=evaluate(data,VALIDATION,'Persistencia',{},finance,'validation',track)
        candidates.append(dict(model='Persistencia',config={},metrics=baseline))
        for model,configs in GRIDS.items():
            trials=[]
            for number,config in enumerate(configs):
                result,_,_,warnings_=evaluate(data,VALIDATION,model,config,finance,'validation',track)
                trials.append(dict(model=model,config=config,metrics=result))
                diagnostics.extend(dict(track=track,model=model,config=number,phase='validation',**w) for w in warnings_)
                print(f"Validación {track} | {model} {number+1}/3: {result['accuracy']:.4f}",flush=True)
            best=max(trials,key=lambda r:(r['metrics']['accuracy'],-r['metrics']['rps']))
            choices[model]=best['config'];candidates+=trials
        winner=max(candidates,key=lambda r:(r['metrics']['accuracy'],-r['metrics']['rps']))['model']
        selected[track]=dict(configs=choices,validation_winner=winner)
        validation[track]=candidates
    write_json(out/'selection.json',dict(selected=selected,validation=validation))
    print('Selección congelada. Comienza prueba final.',flush=True)
    summary,all_predictions,fold_metrics=[],[],[]
    for track,finance in TRACKS.items():
        for model in ['Persistencia',*GRIDS]:
            config=selected[track]['configs'].get(model,{})
            metrics,preds,folds,warnings_=evaluate(datasets[track],HOLDOUT,model,config,finance,'holdout',track)
            summary.append(dict(track=track,model=model,**metrics))
            all_predictions+=preds;fold_metrics+=folds
            diagnostics.extend(dict(track=track,model=model,phase='holdout',**w) for w in warnings_)
            print(f"Prueba {track} | {model}: {metrics['correct']}/{metrics['n']} ({metrics['accuracy']:.4f})",flush=True)
    uncertainty=paired_bootstrap(all_predictions)
    for name,value in [('summary',summary),('predictions',all_predictions),('fold_metrics',fold_metrics),
                       ('diagnostics',diagnostics),('uncertainty',uncertainty)]:write_json(out/(name+'.json'),value)
    report(out,summary,fold_metrics,selected,audit,uncertainty,diagnostics)
    print(f'Terminado: {out / "RESULTADOS.md"}',flush=True)


if __name__=='__main__':main()
