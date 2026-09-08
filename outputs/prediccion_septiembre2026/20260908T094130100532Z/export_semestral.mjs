// Spreadsheet presentation only. All fitted-model values come from report.json.
import fs from 'node:fs/promises';
import path from 'node:path';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';

const [input, output, auditDirectory] = process.argv.slice(2);
if (!input || !output || !auditDirectory) throw new Error('Usage: export_semestral.mjs report.json output.xlsx audit_directory');
const report = JSON.parse(await fs.readFile(input, 'utf8'));
if (report.metadata.official !== false || report.metadata.target.slice(0,10) !== '2026-09-01') {
  throw new Error('Only the non-official September 2026 forecast can be exported.');
}
const wb = Workbook.create();
const matrix = wb.worksheets.add('Septiembre 2026');
const details = wb.worksheets.add('Detalle');
const method = wb.worksheets.add('Metodologia');
const dark = '#233D53';
const muted = '#526375';
const blue = '#155E75';
const agencyShort = ['Apoyo y Asociados', 'Class y Asociados', 'JCR Latino America', 'Microrate', 'Moodys Local PE', 'PCR'];
const agencyMap = new Map(report.agencies.map((a,i)=>[a,agencyShort[i]]));

function heading(sheet, lastCol, title, notes) {
  sheet.showGridLines = false;
  sheet.getRange(`A1:${lastCol}5`).format.font = { name:'Arial',size:10,color:muted };
  sheet.mergeCells(`A1:${lastCol}1`);
  sheet.getRange('A1').values = [[title]];
  sheet.getRange(`A1:${lastCol}1`).format.font = {name:'Arial',size:16,bold:true,color:dark};
  sheet.getRange(`A1:${lastCol}1`).format.rowHeight = 29;
  notes.forEach((note,i)=>{
    const r=i+2;
    sheet.mergeCells(`A${r}:${lastCol}${r}`);
    sheet.getRange(`A${r}`).values = [[note]];
    sheet.getRange(`A${r}:${lastCol}${r}`).format.wrapText = true;
    sheet.getRange(`A${r}:${lastCol}${r}`).format.rowHeight = 26;
  });
  sheet.freezePanes.freezeRows(6);
}

function table(sheet, headers, rows, widths, name, rowHeight=32) {
  const endRow=6+rows.length;
  const lastCol=String.fromCharCode(64+headers.length);
  const range=sheet.getRange(`A6:${lastCol}${endRow}`);
  range.values=[headers,...rows];
  range.format.font={name:'Arial',size:10,color:dark};
  range.format.rowHeight=rowHeight;
  range.format.verticalAlignment='center';
  range.format.wrapText=true;
  widths.forEach((w,i)=>sheet.getRange(`${String.fromCharCode(65+i)}6:${String.fromCharCode(65+i)}${endRow}`).format.columnWidth=w);
  const t=sheet.tables.add(`A6:${lastCol}${endRow}`,true,name);
  t.showFilterButton=true;
  const header=sheet.getRange(`A6:${lastCol}6`);
  header.format.fill=dark;
  header.format.font={name:'Arial',size:10,bold:true,color:'#FFFFFF'};
  header.format.rowHeight=46;
  for(let r=7;r<=endRow;r++) {
    const rr=sheet.getRange(`A${r}:${lastCol}${r}`);
    rr.format.fill=r%2===0?'#F0F4F7':'#FFFFFF';
    rr.format.borders={bottom:{style:'thin',color:'#DFE6ED'}};
  }
  return endRow;
}

const grouped = new Map();
for(const r of report.forecast) {
  if(!grouped.has(r.entity_id)) grouped.set(r.entity_id,{entity:r.entity,sector:r.sector,ratings:new Map()});
  grouped.get(r.entity_id).ratings.set(r.agency,r);
}
const matrixRows=[...grouped.values()].map(e=>[e.sector,e.entity,...report.agencies.map(a=>{
  const r=e.ratings.get(a);
  return r.status==='predicted'?r.predicted_rating:(r.status==='not_estimated_retired'?'S/E (RET previo)':'—');
})]);
heading(matrix,'H','Reporte semestral 2026 · Septiembre · PREDICCIÓN',[
  'Estimación propia con XGBoost. NO es un reporte oficial ni una nota emitida por una clasificadora.',
  'Fuentes: 29 cortes semestrales (marzo 2012–marzo 2026) y 129 boletines (septiembre 2015–mayo 2026).',
  '— = sin estimación por ausencia de nota previa. S/E (RET previo) = retiro observado en marzo, sin predicción de estado futuro.',
  'Cada celda con nota es una estimación entidad–clasificadora. Variante, probabilidades y límites: hojas Detalle y Metodologia.',
]);
const matrixEnd=table(matrix,['Tipo de entidad','Entidad',...agencyShort],matrixRows,[20,40,23,23,23,23,23,23],'NotasSeptiembre');
matrix.getRange(`C7:H${matrixEnd}`).format.horizontalAlignment='center';
matrix.getRange(`C7:H${matrixEnd}`).format.font={name:'Arial',size:11,color:blue,bold:true};

const predicted=report.forecast.filter(r=>r.status==='predicted');
heading(details,'O','Detalle de las notas estimadas · Septiembre 2026',[
  'Nota anterior: marzo de 2026. Nota estimada: categoría con mayor probabilidad del modelo seleccionado para esa fila.',
  'Probabilidades NO calibradas: no equivalen a exactitud garantizada. Las 13 probabilidades completas están en el JSON.',
  'Historial + boletines se usa solo en bancos vinculables; Historial se usa en el resto. No se promedian las variantes.',
  'Solo historial es una referencia del modelo global. Las discrepancias se señalan para revisión, no se corrigen manualmente.',
]);
const detailRows=predicted.map(r=>[r.sector,r.entity,agencyMap.get(r.agency),r.previous_rating,r.predicted_rating,
  r.predicted_change,r.model.startsWith('Bancos')?'Historial + boletines':'Historial',r.probability,
  r.p_upgrade,r.p_same,r.p_downgrade,r.history_only_rating,
  r.financial_month?r.financial_month.slice(0,10):'No aplica',r.history_count,
  r.disagrees_with_history?'Variante discrepa':(r.predicted_change!=='sin cambio'?'Nota distinta':'—')]);
const detailEnd=table(details,['Tipo','Entidad','Clasificadora','Nota mar. 2026','Estimada sep. 2026','Cambio estimado',
  'Variante XGBoost','P(nota estimada)','P(mejora)','P(igual)','P(rebaja)','Solo historial','Boletín hasta',
  'Notas previas','Revisión'],detailRows,[19,38,24,13,13,16,23,16,13,13,13,13,16,13,23],'DetalleNotas');
details.getRange(`H7:K${detailEnd}`).setNumberFormat('0.0%');
details.getRange(`N7:N${detailEnd}`).setNumberFormat('0');
details.getRange(`M7:M${detailEnd}`).setNumberFormat('yyyy-mm-dd');
details.getRange(`D7:F${detailEnd}`).format.horizontalAlignment='center';
details.getRange(`L7:O${detailEnd}`).format.horizontalAlignment='center';
details.getRange(`E7:E${detailEnd}`).format.font={name:'Arial',size:11,color:blue,bold:true};
details.getRange(`O7:O${detailEnd}`).conditionalFormats.add('containsText',{
  text:'discrepa',format:{fill:'#FFF2CC',font:{color:'#7F4F00',bold:true}}
});

heading(method,'B','Metodología, alcance y procedencia',[
  'Leer antes de interpretar las notas o utilizar las probabilidades. No es asesoramiento de inversión.',
  'Originales intactos; fechas, huellas SHA-256, variables y modelos guardados en la carpeta de ejecución.',
]);
const m=report.metadata;
const methodRows=[
  ['Periodo objetivo','Septiembre 2026 (periodo semestral, no fecha de publicación inferida)'],
  ['Generado (UTC)',m.generated_at],
  ['Corte informativo','Antes del 01/08/2026; último reporte: marzo de 2026; último boletín: mayo de 2026.'],
  ['Unidad de predicción','Una nota por entidad y clasificadora. Las entidades pueden tener varias notas.'],
  ['Cobertura',`${m.summary.entities} entidades del último corte; ${m.summary.predicted_ratings} notas estimadas. No se estima nueva cobertura de agencias.`],
  ['Variante con boletines',`${m.summary.financial_predictions} notas; ${m.training['Bancos: historial + boletines'].training_rows} casos de entrenamiento desde marzo de 2016.`],
  ['Variante histórica',`${m.summary.historical_predictions} notas publicadas por esta variante; entrenada con ${m.training['Todas: historial'].training_rows} casos desde septiembre de 2012.`],
  ['Parámetros históricos',JSON.stringify(m.training['Todas: historial'].config)],
  ['Parámetros financieros',JSON.stringify(m.training['Bancos: historial + boletines'].config)],
  ['Ajuste común','Semilla 2026; learning_rate 0,05; subsample y colsample_bytree 0,85; preprocesamiento y límites del benchmark.'],
  ['Datos semestrales','Data/reportes_semestrales/ · 29 originales · todas las notas históricas ordinarias; RET/vacíos no son clases de entrenamiento.'],
  ['Datos mensuales',`Data/BM-00101_Boletin_Informativo_Mensual/ · ${m.source_bulletin_count} leídos; ${m.financial_source_usage.contributing} aportan variables. Los demás quedan fuera por disponibilidad/ventanas temporales. Diez indicadores de la hoja 3.`],
  ['Indicadores',Object.values(report.monthly_metrics).join('; ')],
  ['Variables temporales','Nota previa y penúltima, antigüedad, número de antecedentes, media de últimas notas de la entidad; ratios, diferencias y dispersión de seis meses cuando están disponibles.'],
  ['CSV auxiliar',report.auxiliary_csv?'dataset_SBS_completo.csv: exportación equivalente de los 4.078 casos; verificada y no duplicada en entrenamiento.':'No presente.'],
  ['Historial para dashboard','JSON: history = observado (29 cortes); forecast = estimado; monthly = indicadores. No se ha creado HTML ni dashboard.'],
  ['Selección congelada',m.selection_source],
  ['Auditoría de ejecución',m.run_directory],
  ...m.warnings.map((w,i)=>[`Limitación ${i+1}`,w]),
  ...report.agencies.map((a,i)=>[agencyShort[i],a]),
];
const methodEnd=table(method,['Concepto','Definición / evidencia'],methodRows,[30,132],'MetodologiaReporte',44);
method.getRange('B8').values=[[new Date(m.generated_at)]];
method.getRange('B8').setNumberFormat('yyyy-mm-dd hh:mm:ss "UTC"');
method.getRange('B8').format.horizontalAlignment='left';
methodRows.forEach((r,i)=>{
  if(r[1].length>190) method.getRange(`A${i+7}:B${i+7}`).format.rowHeight=68;
  if(r[1].length>400) method.getRange(`A${i+7}:B${i+7}`).format.rowHeight=98;
});

// Inspect before delivery and render representative regions of every authored tab.
const inspection=await wb.inspect({kind:'workbook,sheet,table',maxChars:7000,tableMaxRows:4,tableMaxCols:8});
await fs.writeFile(path.join(auditDirectory,'workbook_inspection.json'),JSON.stringify(inspection,null,2));
const errors=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#N/A|#NAME\\?|#NUM!',
  options:{useRegex:true,maxResults:100},maxChars:5000});
await fs.writeFile(path.join(auditDirectory,'workbook_errors.json'),JSON.stringify(errors,null,2));
for(const [sheetName,range,file] of [
  ['Septiembre 2026','A1:H19','preview_reporte.png'],
  ['Detalle','A1:O15','preview_detalle.png'],
  ['Metodologia','A1:B20','preview_metodologia.png'],
  ['Metodologia',`A21:B${methodEnd}`,'preview_limitaciones.png'],
]) {
  const blob=await wb.render({sheetName,range,scale:1,format:'png'});
  await fs.writeFile(path.join(auditDirectory,file),new Uint8Array(await blob.arrayBuffer()));
}
const xlsx=await SpreadsheetFile.exportXlsx(wb);
await xlsx.save(output);
console.log(JSON.stringify({output,sheets:3,predictions:predicted.length,entities:matrixRows.length}));
