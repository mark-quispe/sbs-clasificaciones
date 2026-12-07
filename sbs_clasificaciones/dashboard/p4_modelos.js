/* Pestaña 4 — Comparación de los cuatro modelos (validación walk-forward y pronóstico). */

pestana("modelos", "Comparativo de modelos", (panel) => {
  const M = D.modelos;
  const colorComparativa = (t,k) => {
    const oscuro = document.documentElement.dataset.theme === "dark";
    const colores = oscuro ? {xgboost:"#4bbcab",logit_ordinal:"#e5b84b",random_forest:"#dc869c",hist_gradient_boosting:"#e59857"}
      : {xgboost:"#197e72",logit_ordinal:"#947015",random_forest:"#ac4565",hist_gradient_boosting:"#b85e22"};
    return colores[k] || t.muted;
  };
  const TODOS = [...MODELOS, ...Object.keys(G.baselines)];
  const RES = Object.fromEntries(M.resumen.map((r) => [r.modelo, r]));
  const sel = M.seleccion.modelo_seleccionado;
  const estado = { modelo: sel };

  panel.append(el("h2", { text: "Comparativo de modelos" }),
    el("p", { class: "intro", text: `Validación walk-forward en ${M.periodos_evaluacion.length} reportes (${etiquetaPeriodo(M.periodos_evaluacion[0])} – ` +
      `${etiquetaPeriodo(M.periodos_evaluacion[M.periodos_evaluacion.length - 1])}, ${fmt(M.filas_evaluadas, 0)} pares): cada modelo se entrena solo con ` +
      `reportes anteriores y datos disponibles 4 meses antes. Hiperparámetros ajustados en ` +
      `${etiquetaPeriodo(M.periodos_ajuste[0])}–${etiquetaPeriodo(M.periodos_ajuste[M.periodos_ajuste.length - 1])}, fuera de la evaluación. Se elige por F1 macro.` }));

  const fModelo = selector("Modelo (detalle por reporte)", MODELOS.map((m) => ({ valor: m, texto: nombreModelo(m) })), sel, (v) => { estado.modelo = v; actualizarDetalle(); });
  panel.append(el("div", { class: "filtros" }, fModelo.nodo));

  const r = RES[sel], rp = RES.persistencia;
  panel.append(el("div", { class: "kpis" },
    kpi("Modelo seleccionado", nombreModelo(sel), `Mejor F1 macro de los cuatro modelos`),
    kpi("F1 macro", fmt(r.f1_macro, 3), `Persistencia: ${fmt(rp.f1_macro, 3)} · IC 95% ${fmt(r.f1_macro_ic_inf, 3)}–${fmt(r.f1_macro_ic_sup, 3)}`),
    kpi("Cambios detectados", pct(r.deteccion_cambios), `${fmt(Math.round(r.deteccion_cambios * r.cambios_reales), 0)} de ${r.cambios_reales} cambios reales, con la dirección correcta`),
    kpi("Falsas alarmas", pct(r.falsas_alarmas), "Pares estables para los que se predijo un cambio"),
    kpi("Exactitud de categoría", pct(r.exactitud_categoria), `Persistencia: ${pct(rp.exactitud_categoria)}`),
  ));

  // Prioridad del proyecto: desempeño en bancos (mismas predicciones walk-forward, filtradas a tipo Banco).
  const MB = Object.fromEntries((M.metricas_bancos || []).map((x) => [x.modelo, x]));
  const pronBancos = D.pronostico.filter((f) => f.tipo_entidad === "Banco");
  const cambiosBanco = (k) => pronBancos.filter((f) => f.modelo === k && f.movimiento_predicho !== "mantiene");
  const mb = MB[sel] || {};
  panel.append(el("section", { class: "tarjeta", style: "margin-bottom:28px" },
    el("header", {}, el("div", {}, el("h3", { text: "Desempeño en bancos" }),
      el("p", { class: "nota", text: `Validación walk-forward restringida a entidades de tipo Banco: ${fmt(mb.n || 0, 0)} pares y ${mb.cambios_reales || 0} cambios reales en ${M.periodos_evaluacion.length} reportes.` }))),
    el("div", { class: "vista-tabla fija" }, tablaDatos(
      [{ t: "Modelo" }, { t: "F1 macro", num: true }, { t: "IC 95%", num: true }, { t: "Exact. balanceada", num: true }, { t: "Detección de cambios", num: true },
        { t: "Falsas alarmas", num: true }, { t: "Exact. categoría", num: true }, { t: `Cambios proyectados ${G.objetivo_nombre}`, num: true }],
      TODOS.filter((k) => MB[k]).map((k) => { const x = MB[k]; return [nombreModelo(k) + (k === sel ? " ★" : ""), fmt(x.f1_macro, 3),
        `${fmt(x.f1_macro_ic_inf, 3)}–${fmt(x.f1_macro_ic_sup, 3)}`, fmt(x.exactitud_balanceada, 3),
        x.deteccion_cambios === null ? "—" : pct(x.deteccion_cambios), pct(x.falsas_alarmas), pct(x.exactitud_categoria),
        MODELOS.includes(k) ? String(cambiosBanco(k).length) : "—"]; }))),
    el("p", { class: "texto" }, `En bancos los cambios son todavía más escasos y el historial domina: ` +
      `para ${G.objetivo_nombre}, ${nombreModelo(sel)} proyecta ${cambiosBanco(sel).length} cambios en ${pronBancos.filter((f) => f.modelo === sel).length} clasificaciones bancarias` +
      (MODELOS.filter((k) => k !== sel && cambiosBanco(k).length).length
        ? `; los modelos alternativos proponen: ${MODELOS.filter((k) => k !== sel && cambiosBanco(k).length).map((k) => `${nombreModelo(k)} — ${cambiosBanco(k).map((f) => `${f.entidad} (${corto(f.clasificadora)}) ${f.categoria_previa}→${f.categoria_pronosticada}`).join(", ")}`).join("; ")}.`
        : ".")),
  ));

  const METRICAS = [
    { k: "f1_macro", t: "F1 macro (criterio)" }, { k: "exactitud_balanceada", t: "Exactitud balanceada" },
    { k: "deteccion_cambios", t: "Detección de cambios" }, { k: "exactitud_categoria", t: "Exactitud de categoría" },
  ];
  const rej = el("div", { class: "rejilla" },
    tarjeta({ id: "m-ic", titulo: "Métricas fuera de muestra con intervalo de confianza del 95%", nota: "Bootstrap por reportes completos; los baselines en gris", clase: "c12", altura: 330 }),
    tarjeta({ id: "m-periodo", titulo: "F1 macro por reporte evaluado", nota: "Cada punto es un reporte semestral predicho sin ver sus datos", clase: "c7", altura: 340 }),
    tarjeta({ id: "m-backtest", titulo: "Cambios reales, predichos y acertados", nota: "Modelo elegido en el filtro", clase: "c5", altura: 340 }),
    tarjeta({ id: "m-confusion", titulo: "Matrices de confusión (todos los reportes evaluados)", nota: "Filas = movimiento real, columnas = movimiento predicho. Diagonal jade: aciertos; cobre: errores. Intensidad = porcentaje de la fila; cifras = pares.", clase: "c12", altura: 300 }),
    tarjeta({ id: "m-pronostico", titulo: `Pronóstico ${G.objetivo_nombre} por modelo`, nota: "Número de pares por movimiento predicho", clase: "c6", altura: 280 }),
  );
  const tMetricas = el("section", { class: "tarjeta c6" });
  const tCambios = el("section", { class: "tarjeta c12" });
  const tSeg = el("section", { class: "tarjeta c6" });
  const tarjetasModelo = el("div", { class: "rejilla c12", style: "grid-column: span 12" });
  const metodo = el("section", { class: "tarjeta c6 texto" });
  rej.append(tMetricas, tCambios, tSeg, metodo, tarjetasModelo);
  panel.append(rej);

  // IC por métrica (pequeños múltiplos)
  registrar("m-ic", (t) => {
    const data = [];
    METRICAS.forEach((m, j) => {
      const ax = j === 0 ? "" : String(j + 1);
      TODOS.forEach((k) => {
        const x = RES[k][m.k], lo = RES[k][`${m.k}_ic_inf`], hi = RES[k][`${m.k}_ic_sup`];
        data.push({ type: "scatter", mode: "markers", name: nombreModelo(k), legendgroup: k, showlegend: j === 0,
          x: [x], y: [nombreModelo(k)], xaxis: `x${ax}`, yaxis: `y${ax}`,
          error_x: { type: "data", symmetric: false, array: [hi - x], arrayminus: [x - lo], color: colorComparativa(t, k), thickness: 2, width: 0 },
          marker: { size: 10, color: colorComparativa(t, k), symbol: SLOT_MODELO[k] ? "circle" : "diamond", line: { color: t.surface, width: 2 } },
          hovertemplate: `${nombreModelo(k)}<br>${m.t}: <b>%{x:.3f}</b><br>IC 95% ${fmt(lo, 3)}–${fmt(hi, 3)}<extra></extra>` });
      });
    });
    const layout = { grid: { rows: 1, columns: METRICAS.length, pattern: "independent", xgap: 0.06 }, margin: { l: 10, r: 10, t: 64, b: 48 },
      legend: { orientation: "h", x: 0, y: 1.04, yanchor: "bottom" }, annotations: [] };
    METRICAS.forEach((m, j) => {
      const ax = j === 0 ? "" : String(j + 1);
      layout[`xaxis${ax}`] = { title: { text: m.t }, rangemode: "tozero" };
      layout[`yaxis${ax}`] = { type: "category", autorange: "reversed", showticklabels: j === 0, categoryarray: TODOS.map(nombreModelo) };
    });
    return { data, layout };
  }, () => ({ columnas: [{ t: "Modelo" }, ...METRICAS.map((m) => ({ t: m.t, num: true }))],
    filas: TODOS.map((k) => [nombreModelo(k), ...METRICAS.map((m) => `${fmt(RES[k][m.k], 3)} [${fmt(RES[k][`${m.k}_ic_inf`], 3)}–${fmt(RES[k][`${m.k}_ic_sup`], 3)}]`)]) }));

  // F1 por periodo
  const PP = M.por_periodo, periodos = M.periodos_evaluacion;
  registrar("m-periodo", (t) => ({
    data: [...MODELOS, "persistencia"].map((k) => ({
      type: "scatter", mode: "lines+markers", name: nombreModelo(k), x: periodos.map(etiquetaPeriodo),
      y: periodos.map((p) => (PP.find((f) => f.modelo === k && f.periodo === p) || {}).f1_macro ?? null),
      line: { color: colorComparativa(t, k), width: k === sel ? 2.5 : 2, dash: trazoModelo(k) }, marker: { size: 7, color: colorComparativa(t, k), line: { color: t.surface, width: 2 } },
      hovertemplate: `${nombreModelo(k)}: <b>%{y:.3f}</b><extra></extra>` })),
    layout: { hovermode: "x unified", xaxis: Object.assign({ tickangle: -45 }, SPIKE), yaxis: { title: { text: "F1 macro" }, rangemode: "tozero" } },
  }), () => ({ columnas: [{ t: "Reporte" }, ...[...MODELOS, "persistencia"].map((k) => ({ t: nombreModelo(k), num: true }))],
    filas: periodos.map((p) => [etiquetaPeriodo(p), ...[...MODELOS, "persistencia"].map((k) => fmt((PP.find((f) => f.modelo === k && f.periodo === p) || {}).f1_macro, 3))]) }));

  function actualizarDetalle() {
    const bt = M.backtest.filter((f) => f.modelo === estado.modelo);
    registrar("m-backtest", (t) => ({
      data: [
        { type: "bar", name: "Cambios reales", x: bt.map((f) => etiquetaPeriodo(f.periodo)), y: bt.map((f) => f.cambios_reales), marker: { color: document.documentElement.dataset.theme === "dark" ? "#e6e6e6" : "#50545a" } },
        { type: "bar", name: "Cambios predichos", x: bt.map((f) => etiquetaPeriodo(f.periodo)), y: bt.map((f) => f.cambios_predichos), marker: { color: document.documentElement.dataset.theme === "dark" ? "#e5b84b" : "#947015" } },
        { type: "bar", name: "Acertados (dirección correcta)", x: bt.map((f) => etiquetaPeriodo(f.periodo)), y: bt.map((f) => f.cambios_acertados), marker: { color: document.documentElement.dataset.theme === "dark" ? "#4bbcab" : "#197e72" } },
      ],
      layout: { barmode: "group", bargap: 0.25, bargroupgap: 0.1, hovermode: "x unified", xaxis: { tickangle: -45 }, yaxis: { title: { text: "Pares" } } },
    }), () => ({ columnas: [{ t: "Reporte" }, { t: "Reales", num: true }, { t: "Predichos", num: true }, { t: "Acertados", num: true }],
      filas: bt.map((f) => [etiquetaPeriodo(f.periodo), f.cambios_reales, f.cambios_predichos, f.cambios_acertados]) }));
  }
  actualizarDetalle();

  // Matrices de confusión
  const ETQ_MOV = ["Baja", "Mantiene", "Sube"];
  registrar("m-confusion", (t) => {
    const data = [], layout = { grid: { rows: 1, columns: MODELOS.length, pattern: "independent", xgap: 0.08 }, margin: { l: 70, r: 10, t: 30, b: 50 }, annotations: [] };
    MODELOS.forEach((k, j) => {
      const ax = j === 0 ? "" : String(j + 1), cm = M.matrices_confusion[k];
      const filaPct = cm.map((f) => { const s = f.reduce((a, b) => a + b, 0); return f.map((v) => (s ? (100 * v) / s : 0)); });
      data.push({ type: "heatmap", z: filaPct.map((fila,i) => fila.map((v,j) => i === j ? v : -v)), x: ETQ_MOV, y: ETQ_MOV, xaxis: `x${ax}`, yaxis: `y${ax}`, customdata: cm.map((fila,i) => fila.map((n,j) => [n,filaPct[i][j]])), zmin: -100, zmax: 100, showscale: false, xgap: 2, ygap: 2,
        colorscale: document.documentElement.dataset.theme === "dark"
          ? [[0,"#e59857"],[.3,"#855335"],[.499,t.surface],[.5,t.surface],[.501,"#19342f"],[.7,"#2b8777"],[1,"#a8ded3"]]
          : [[0,"#ac5529"],[.3,"#e8b69b"],[.499,t.surface],[.5,t.surface],[.501,"#e1f1ed"],[.7,"#81bbad"],[1,"#217c69"]],
        text: cm.map((f) => f.map(String)), texttemplate: "%{text}", textfont: { size: 12 },
        hovertemplate: `${nombreModelo(k)}<br>Real %{y} → predicho %{x}<br><b>%{customdata[0]}</b> pares (%{customdata[1]:.0f}% de la fila)<extra></extra>` });
      layout[`xaxis${ax}`] = { title: { text: nombreModelo(k) }, type: "category", showgrid: false };
      layout[`yaxis${ax}`] = { type: "category", autorange: "reversed", showgrid: false, showticklabels: j === 0 };
    });
    return { data, layout };
  }, () => ({ columnas: [{ t: "Modelo" }, { t: "Real" }, ...ETQ_MOV.map((m) => ({ t: `Pred. ${m}`, num: true }))],
    filas: MODELOS.flatMap((k) => M.matrices_confusion[k].map((f, i) => [nombreModelo(k), ETQ_MOV[i], ...f])) }));

  // Pronóstico por modelo
  const pron = D.pronostico;
  const cuenta = (k, m) => pron.filter((f) => f.modelo === k && f.movimiento_predicho === m).length;
  registrar("m-pronostico", (t) => ({
    data: ["baja", "mantiene", "sube"].map((m) => ({ type: "bar", orientation: "h", name: MOV[m], y: MODELOS.map(nombreModelo), x: MODELOS.map((k) => cuenta(k, m)),
      marker: { color: colorMov(t, m), line: { color: t.surface, width: 2 } }, text: MODELOS.map((k) => (m !== "mantiene" && cuenta(k, m) ? cuenta(k, m) : "")),
      textposition: "inside", insidetextanchor: "middle", textfont: { color: "#ffffff" }, hovertemplate: `%{y}<br>${MOV[m]}: <b>%{x}</b><extra></extra>` })),
    layout: { barmode: "stack", bargap: 0.45, margin: { l: 10, r: 20, t: 30, b: 40 }, yaxis: { autorange: "reversed" }, xaxis: { title: { text: "Pares" } } },
  }), () => ({ columnas: [{ t: "Modelo" }, { t: "Baja", num: true }, { t: "Mantiene", num: true }, { t: "Sube", num: true }],
    filas: MODELOS.map((k) => [nombreModelo(k), cuenta(k, "baja"), cuenta(k, "mantiene"), cuenta(k, "sube")]) }));

  // Tabla completa de métricas
  tMetricas.append(el("header", {}, el("div", {}, el("h3", { text: "Tabla de métricas (walk-forward)" }),
    el("p", { class: "nota", text: "Todas las métricas sobre los mismos pares; log-loss menor es mejor" }))),
    el("div", { class: "vista-tabla fija" }, tablaDatos(
      [{ t: "Modelo" }, { t: "F1 macro", num: true }, { t: "Exact. bal.", num: true }, { t: "F1 baja", num: true }, { t: "F1 sube", num: true },
        { t: "Precisión cambios", num: true }, { t: "Falsas alarmas", num: true }, { t: "Exact. categoría", num: true }, { t: "MAE escalones", num: true }, { t: "Log-loss", num: true }],
      TODOS.map((k) => { const x = RES[k]; return [nombreModelo(k) + (k === sel ? " ★" : ""), fmt(x.f1_macro, 3), fmt(x.exactitud_balanceada, 3), fmt(x.f1_baja, 3), fmt(x.f1_sube, 3),
        x.precision_cambios === null ? "—" : pct(x.precision_cambios), pct(x.falsas_alarmas), pct(x.exactitud_categoria), fmt(x.mae_escalones, 3), x.log_loss === null || x.log_loss === undefined ? "—" : fmt(x.log_loss, 3)]; }))));

  // Pares con algún cambio predicho
  const pares = new Map();
  for (const f of pron) { const k = `${f.entidad}|${f.clasificadora}`; if (!pares.has(k)) pares.set(k, { f, por: {} }); pares.get(k).por[f.modelo] = f; }
  const conCambio = [...pares.values()].filter((p) => p.f.modelos_que_predicen_cambio > 0)
    .sort((a, b) => b.f.modelos_que_predicen_cambio - a.f.modelos_que_predicen_cambio || a.f.entidad.localeCompare(b.f.entidad));
  const celda = (f) => (f ? chipCalif(f.categoria_pronosticada, f.movimiento_predicho) : "—");
  tCambios.append(el("header", {}, el("div", {}, el("h3", { text: `Pares para los que al menos un modelo predice un cambio — ${G.objetivo_nombre}` }),
    el("p", { class: "nota", text: `${conCambio.length} pares; ▲ marco verde: sube; ▼ marco rojo: baja respecto de ${G.reporte_previo_nombre}. El resto de pares se mantiene en los cuatro modelos.` }))),
    el("div", { class: "vista-tabla fija" }, tablaDatos(
      [{ t: "Entidad" }, { t: "Clasificadora" }, { t: etiquetaPeriodo(G.reporte_previo) }, ...MODELOS.map((k) => ({ t: nombreModelo(k) + (k === sel ? " ★" : "") })), { t: "Modelos con cambio", num: true }],
      conCambio.map((p) => [p.f.entidad, corto(p.f.clasificadora), p.f.categoria_previa, ...MODELOS.map((k) => celda(p.por[k])), `${p.f.modelos_que_predicen_cambio} de 4`]))));

  // Por grupo de entidades
  tSeg.append(el("header", {}, el("div", {}, el("h3", { text: "Desempeño según disponibilidad del boletín" }),
    el("p", { class: "nota", text: "Bancos con variables financieras frente al resto de entidades" }))),
    el("div", { class: "vista-tabla fija" }, tablaDatos(
      [{ t: "Modelo" }, { t: "Grupo" }, { t: "Pares", num: true }, { t: "Cambios", num: true }, { t: "F1 macro", num: true }, { t: "Detección", num: true }, { t: "Falsas alarmas", num: true }],
      M.por_segmento.filter((s) => TODOS.includes(s.modelo)).map((s) => [nombreModelo(s.modelo), s.grupo, s.n, s.cambios_reales, fmt(s.f1_macro, 3), s.deteccion_cambios === null ? "—" : pct(s.deteccion_cambios), pct(s.falsas_alarmas)]))));

  // Metodología
  const dif = M.seleccion.diferencias_vs_xgboost;
  metodo.append(el("h3", { text: "Cómo se comparan los modelos" }),
    el("p", {}, el("strong", { text: "Objetivo común. " }), "Los cuatro modelos predicen la dirección del movimiento de cada par (entidad, clasificadora) entre el reporte previo y el objetivo; la categoría proyectada es la previa desplazada un escalón en esa dirección. Así un modelo no puede acertar solo repitiendo la calificación anterior."),
    el("p", {}, el("strong", { text: "Sin fuga temporal. " }), "Cada fila usa el reporte semestral anterior y el boletín de 4 meses antes del objetivo; encoders, imputadores y escaladores se ajustan dentro de cada partición de entrenamiento."),
    el("p", {}, el("strong", { text: "Por qué F1 macro. " }), `La persistencia acierta el ${pct(rp.exactitud_categoria)} de las categorías sin detectar ningún cambio; el F1 macro promedia baja, mantiene y sube con el mismo peso y castiga tanto no anticipar cambios como inventarlos.`),
    el("p", {}, el("strong", { text: "Diferencia de F1 macro, XGBoost menos cada alternativa. " }),
      Object.entries(dif).map(([k, d]) => `${nombreModelo(k)}: ${d.diferencia >= 0 ? "+" : ""}${fmt(d.diferencia, 3)} (IC 95% ${fmt(d.ic_inf, 3)} a ${fmt(d.ic_sup, 3)})`).join("; ") +
      ". Un intervalo que incluye el cero indica que la diferencia no es concluyente."),
    el("p", {}, el("strong", { text: "Lectura honesta. " }), "Los cuatro modelos superan con claridad a la persistencia y al momentum, pero las diferencias entre modelos son pequeñas frente a su incertidumbre; anticipar cambios de calificación con seis meses de anticipación es intrínsecamente difícil."));

  // Tarjetas de cada modelo
  for (const k of MODELOS) {
    const info = M.modelos[k];
    const hp = Object.entries(info.hiperparametros).map(([a, b]) => [a === "alfa_peso" ? "peso de clases (α)" : a, typeof b === "number" ? (Number.isInteger(b) ? String(b) : fmt(b, 4)) : String(b)]);
    tarjetasModelo.append(el("section", { class: "tarjeta c6 modelo-tarjeta" },
      el("h4", {}, el("span", { class: "punto", style: `background:var(--series-${SLOT_MODELO[k]})` }), info.nombre, k === sel ? el("span", { class: "badge", style: "margin-left:8px", text: "Seleccionado" }) : null),
      el("p", { class: "texto", text: info.justificacion }),
      el("dl", {}, hp.flatMap(([a, b]) => [el("dt", { text: a }), el("dd", { text: b })]),
        el("dt", { text: "candidatos evaluados" }), el("dd", { text: String(info.candidatos) }),
        el("dt", { text: "F1 macro (evaluación)" }), el("dd", { text: fmt(RES[k].f1_macro, 3) }))));
  }
});
