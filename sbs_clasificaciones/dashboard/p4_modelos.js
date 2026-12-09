/* Pestaña 4 — Comparación de los cuatro modelos (validación walk-forward y pronóstico). */

pestana("modelos", "Comparativo de modelos", (panel) => {
  const M = D.modelos;
  const colorComparativa = (t,k) => {
    const oscuro = document.documentElement.dataset.theme === "dark";
    const colores = oscuro ? {xgboost:"#4bbcab",logit_ordinal:"#e5b84b",random_forest:"#dc869c",mlp:"#e59857"}
      : {xgboost:"#197e72",logit_ordinal:"#947015",random_forest:"#ac4565",mlp:"#b85e22"};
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
      `${etiquetaPeriodo(M.periodos_ajuste[0])}–${etiquetaPeriodo(M.periodos_ajuste[M.periodos_ajuste.length - 1])}, fuera de la evaluación. Se elige por F1 de cambios: XGBoost, salvo que otro modelo sea claramente mejor.` }));

  const fModelo = selector("Modelo (detalle por reporte)", MODELOS.map((m) => ({ valor: m, texto: nombreModelo(m) })), sel, (v) => { estado.modelo = v; actualizarDetalle(); });
  panel.append(el("div", { class: "filtros" }, fModelo.nodo));

  const r = RES[sel], rp = RES.persistencia;
  panel.append(el("div", { class: "kpis" },
    kpi("Modelo seleccionado", nombreModelo(sel), M.seleccion.mejor_puntaje && M.seleccion.mejor_puntaje !== sel
      ? `${nombreModelo(M.seleccion.mejor_puntaje)} puntúa ${fmt(RES[M.seleccion.mejor_puntaje].f1_cambios, 3)}, pero la diferencia no es concluyente`
      : "Mejor F1 de cambios de los cuatro modelos"),
    kpi("F1 de cambios", fmt(r.f1_cambios, 3), `Persistencia: ${fmt(rp.f1_cambios, 3)} · IC 95% ${fmt(r.f1_cambios_ic_inf, 3)}–${fmt(r.f1_cambios_ic_sup, 3)}`),
    kpi("Cambios detectados", pct(r.deteccion_cambios), `${fmt(Math.round(r.deteccion_cambios * r.cambios_reales), 0)} de ${r.cambios_reales} cambios reales, con la dirección correcta`),
    kpi("Falsas alarmas", pct(r.falsas_alarmas), "Pares estables para los que se predijo un cambio"),
    kpi("Exactitud de categoría", pct(r.exactitud_categoria), `Persistencia: ${pct(rp.exactitud_categoria)}`),
  ));

  // Examen: la proyección frente al reporte real ya publicado (solo se muestra; no entrenó ni eligió nada).
  const EX = IMPORTADOS.has(G.objetivo) ? M.examen : null;
  if (EX) {
    const EM = Object.fromEntries(EX.metricas.map((x) => [x.modelo, x]));
    const movDe = (prev, cat) => { const a = CATS.indexOf(prev), b = CATS.indexOf(cat); return a < 0 || b < 0 || a === b ? "mantiene" : b < a ? "sube" : "baja"; };
    const det = RES[sel].deteccion_cambios, n = EX.cambios_reales;
    const esperado = det * n;
    const comb = (a, b) => { let c = 1; for (let i = 1; i <= b; i++) c = (c * (a - b + i)) / i; return c; };
    const pExacto = (k) => comb(n, k) * Math.pow(det, k) * Math.pow(1 - det, n - k);
    const acSel = EM[sel].cambios_acertados;
    const pCola = acSel === 0 ? pExacto(0) : Array.from({ length: n - acSel + 1 }, (_, i) => pExacto(acSel + i)).reduce((a, b) => a + b, 0);
    const btSel = M.backtest.filter((f) => f.modelo === sel), promCambios = btSel.reduce((s, f) => s + f.cambios_reales, 0) / btSel.length;
    const filasEx = [...MODELOS, "persistencia"].filter((k) => EM[k]).map((k) => { const x = EM[k]; return [
      nombreModelo(k) + (k === sel ? " ★" : ""), fmt(x.f1_cambios, 3), String(x.cambios_predichos), `${x.cambios_acertados} de ${x.cambios_reales}`,
      pct(x.exactitud_categoria), RES[k] ? fmt(RES[k].f1_cambios, 3) : "—"]; });
    panel.append(el("section", { class: "tarjeta", style: "margin-bottom:28px" },
      el("header", {}, el("div", {}, el("h3", { text: `Examen: proyección frente al reporte real de ${G.objetivo_nombre}` }),
        el("p", { class: "nota", text: `${EX.reporte} se publicó después de la proyección: no se usó para entrenar ni para elegir el modelo. ` +
          `Cuentan ${EX.comparables} pares comparables. No cuentan ${EX.retiradas} ${EX.retiradas === 1 ? "retiro" : "retiros"} y ${EX.no_figuran} pares sin resultado en el reporte real: la SBS dejó de incluir las cooperativas, algunas clasificadoras dejaron de calificar a una entidad sin marcar RET y otras entidades salieron del reporte. Ni retiros ni ausencias implican un cambio de calidad; ` +
          `${EX.pares_nuevos} pares nuevos no tenían proyección.` }))),
      el("div", { class: "vista-tabla fija" }, tablaDatos(
        [{ t: "Modelo" }, { t: "F1 de cambios", num: true }, { t: "Cambios marcados", num: true }, { t: "Acertados", num: true },
          { t: "Exact. categoría", num: true }, { t: "F1 de cambios histórico", num: true }], filasEx)),
      el("h4", { text: `Los ${n} cambios reales y lo que proyectó cada modelo`, style: "margin:20px 0 8px" }),
      el("div", { class: "vista-tabla fija" }, tablaDatos(
        [{ t: "Entidad" }, { t: "Clasificadora" }, { t: etiquetaPeriodo(G.reporte_previo) }, { t: "Real" },
          ...MODELOS.map((k) => ({ t: nombreModelo(k) + (k === sel ? " ★" : "") }))],
        EX.detalle_cambios.map((d) => [d.entidad, corto(d.clasificadora), d.categoria_previa, chipCalif(d.categoria_real, d.movimiento_real),
          ...MODELOS.map((k) => { const c = d.prediccion[k]; return c ? chipCalif(c, movDe(d.categoria_previa, c)) : "—"; })]))),
      el("p", { class: "texto" }, `En ${G.objetivo_nombre.toLowerCase()} hubo ${n} cambios comparables; el promedio de los reportes evaluados es ${fmt(promCambios, 1)}. ${nombreModelo(sel)} marcó ${EM[sel].cambios_predichos} y acertó ${EM[sel].cambios_acertados}. ` +
        `Con su detección histórica (${pct(det)} de los cambios), lo esperable era acertar unos ${fmt(esperado, 1)} de ${n}; ${acSel === 0 ? "no acertar ninguno" : `acertar ${acSel} o más`} ocurre por azar en alrededor del ${pct(pCola)} de los semestres de este tamaño. ` +
        `El resultado de un solo semestre no alcanza para elegir modelo: por eso la elección se hace con los ${M.periodos_evaluacion.length} reportes de la validación, y el modelo que más acertó aquí no se adopta si no es mejor en la historia. ` +
        `La pestaña 1 muestra la comparación celda por celda.`)));
  }

  // Regla de decisión: de las probabilidades al movimiento proyectado.
  const RD = M.regla_decision;
  if (RD && RD.regla === "cuota_direccion") {
    const fila = (k, x, etq) => [nombreModelo(k) + (k === sel ? " ★" : ""), etq, fmt(x.f1_cambios, 3), `${x.aciertos} de ${x.cambios_predichos}`,
      fmt(x.f1_cambios_2018_2021, 3), fmt(x.f1_cambios_2022_2026, 3), pct(x.exactitud_categoria)];
    const ventanas = [...new Set(RD.sensibilidad.map((s) => s.ventana))];
    const sens = (k, w) => RD.sensibilidad.find((s) => s.modelo === k && s.ventana === w);
    const vSel = RD.por_modelo.find((x) => x.modelo === sel);
    const peores = RD.por_modelo.filter((x) => x.vigente.f1_cambios < x.argmax.f1_cambios).map((x) => x.modelo);
    panel.append(el("section", { class: "tarjeta", style: "margin-bottom:28px" },
      el("header", {}, el("div", {}, el("h3", { text: "Regla de decisión: cuota por dirección" }),
        el("p", { class: "nota", text: `Cómo se pasa de las probabilidades al movimiento proyectado. Vigente desde la revisión de ${G.objetivo_nombre.toLowerCase()}.` }))),
      el("div", { class: "texto" },
        el("p", {}, el("strong", { text: "Cómo funciona. " }), `Para cada reporte se estima cuántas subidas y cuántas bajadas esperar con la tasa de los últimos ${RD.ventana} reportes ya publicados, ` +
          "y se marcan los pares en los que el modelo ve más clara la dirección (mayor probabilidad de subir menos probabilidad de bajar, o al revés) hasta llenar cada cuota."),
        el("p", {}, el("strong", { text: "Por qué. " }), "La regla anterior marcaba un cambio solo si su probabilidad superaba la de mantener. Los modelos ordenan bien las subidas pero les dan probabilidades bajas, " +
          `así que casi solo se marcaban bajadas, también en ciclos de mejora. Con la cuota, ${nombreModelo(sel)} pasa de ${fmt(vSel.argmax.f1_cambios, 3)} a ${fmt(vSel.vigente.f1_cambios, 3)} de F1 de cambios ` +
          `y marca ${vSel.vigente.cambios_predichos} cambios en lugar de ${vSel.argmax.cambios_predichos}.`),
        el("p", {}, el("strong", { text: "Cautela. " }), "La mejora es estable en las dos mitades de la validación pero pequeña frente al ruido. La regla se diseñó después de ver la falla de septiembre; " +
          `por eso la ventana (${RD.ventana} reportes) y el modelo se eligieron solo con la historia, no con el resultado de septiembre.` +
          (peores.length ? ` En ${peores.map(nombreModelo).join(", ")} la cuota no mejora el F1 de cambios (sí la exactitud de categoría): la regla favorece a ${nombreModelo(sel)}, que ordena mejor.` : ""))),
      el("div", { class: "vista-tabla fija" }, tablaDatos(
        [{ t: "Modelo" }, { t: "Regla" }, { t: "F1 de cambios", num: true }, { t: "Aciertos de marcados", num: true },
          { t: "F1 2018–2021", num: true }, { t: "F1 2022–2026", num: true }, { t: "Exact. categoría", num: true }],
        RD.por_modelo.flatMap((x) => [fila(x.modelo, x.vigente, "Cuota por dirección"), fila(x.modelo, x.argmax, "Anterior (supera a mantener)")]))),
      el("h4", { text: "Sensibilidad a la ventana de la cuota (F1 de cambios histórico)", style: "margin:20px 0 8px" }),
      el("div", { class: "vista-tabla fija" }, tablaDatos(
        [{ t: "Modelo" }, ...ventanas.map((w) => ({ t: `${w} reportes${w === RD.ventana ? " ★" : ""}`, num: true }))],
        MODELOS.map((k) => [nombreModelo(k) + (k === sel ? " ★" : ""), ...ventanas.map((w) => fmt((sens(k, w) || {}).f1_cambios, 3))])))));
  }

  // Prioridad del proyecto: desempeño en bancos (mismas predicciones walk-forward, filtradas a tipo Banco).
  const MB = Object.fromEntries((M.metricas_bancos || []).map((x) => [x.modelo, x]));
  const pronBancos = D.pronostico.filter((f) => f.tipo_entidad === "Banco");
  const cambiosBanco = (k) => pronBancos.filter((f) => f.modelo === k && f.movimiento_predicho !== "mantiene");
  const mb = MB[sel] || {};
  panel.append(el("section", { class: "tarjeta", style: "margin-bottom:28px" },
    el("header", {}, el("div", {}, el("h3", { text: "Desempeño en bancos" }),
      el("p", { class: "nota", text: `Validación walk-forward restringida a entidades de tipo Banco: ${fmt(mb.n || 0, 0)} pares y ${mb.cambios_reales || 0} cambios reales en ${M.periodos_evaluacion.length} reportes.` }))),
    el("div", { class: "vista-tabla fija" }, tablaDatos(
      [{ t: "Modelo" }, { t: "F1 de cambios", num: true }, { t: "IC 95%", num: true }, { t: "F1 macro", num: true }, { t: "Detección de cambios", num: true },
        { t: "Falsas alarmas", num: true }, { t: "Exact. categoría", num: true }, { t: `Cambios proyectados ${G.objetivo_nombre}`, num: true }],
      TODOS.filter((k) => MB[k]).map((k) => { const x = MB[k]; return [nombreModelo(k) + (k === sel ? " ★" : ""), fmt(x.f1_cambios, 3),
        `${fmt(x.f1_cambios_ic_inf, 3)}–${fmt(x.f1_cambios_ic_sup, 3)}`, fmt(x.f1_macro, 3),
        x.deteccion_cambios === null ? "—" : pct(x.deteccion_cambios), pct(x.falsas_alarmas), pct(x.exactitud_categoria),
        MODELOS.includes(k) ? String(cambiosBanco(k).length) : "—"]; }))),
    el("p", { class: "texto" }, `En bancos los cambios son todavía más escasos y el historial domina: ` +
      `para ${G.objetivo_nombre}, ${nombreModelo(sel)} proyecta ${cambiosBanco(sel).length} cambios en ${pronBancos.filter((f) => f.modelo === sel).length} clasificaciones bancarias` +
      (MODELOS.filter((k) => k !== sel && cambiosBanco(k).length).length
        ? `; los modelos alternativos proponen: ${MODELOS.filter((k) => k !== sel && cambiosBanco(k).length).map((k) => `${nombreModelo(k)} — ${cambiosBanco(k).map((f) => `${f.entidad} (${corto(f.clasificadora)}) ${f.categoria_previa}→${f.categoria_pronosticada}`).join(", ")}`).join("; ")}.`
        : ".")),
  ));

  const METRICAS = [
    { k: "f1_cambios", t: "F1 de cambios (criterio)" }, { k: "f1_macro", t: "F1 macro" },
    { k: "deteccion_cambios", t: "Detección de cambios" }, { k: "exactitud_categoria", t: "Exactitud de categoría" },
  ];
  const rej = el("div", { class: "rejilla" },
    tarjeta({ id: "m-ic", titulo: "Métricas fuera de muestra con intervalo de confianza del 95%", nota: "Bootstrap por reportes completos; los baselines en gris", clase: "c12", altura: 330 }),
    tarjeta({ id: "m-periodo", titulo: "F1 de cambios por reporte evaluado", nota: "Cada punto es un reporte semestral predicho sin ver sus datos; con pocos cambios por reporte, la serie salta mucho", clase: "c7", altura: 340 }),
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
      y: periodos.map((p) => (PP.find((f) => f.modelo === k && f.periodo === p) || {}).f1_cambios ?? null),
      line: { color: colorComparativa(t, k), width: k === sel ? 2.5 : 2, dash: trazoModelo(k) }, marker: { size: 7, color: colorComparativa(t, k), line: { color: t.surface, width: 2 } },
      hovertemplate: `${nombreModelo(k)}: <b>%{y:.3f}</b><extra></extra>` })),
    layout: { hovermode: "x unified", xaxis: Object.assign({ tickangle: -45 }, SPIKE), yaxis: { title: { text: "F1 de cambios" }, rangemode: "tozero" } },
  }), () => ({ columnas: [{ t: "Reporte" }, ...[...MODELOS, "persistencia"].map((k) => ({ t: nombreModelo(k), num: true }))],
    filas: periodos.map((p) => [etiquetaPeriodo(p), ...[...MODELOS, "persistencia"].map((k) => fmt((PP.find((f) => f.modelo === k && f.periodo === p) || {}).f1_cambios, 3))]) }));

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
    el("p", { class: "nota", text: "Todas las métricas sobre los mismos pares; log-loss menor es mejor. ROC-AUC y PR-AUC miden cómo ordenan las probabilidades (macro: uno contra el resto; cambio: P(cambio) = 1 − P(mantiene)), sin depender de la regla de decisión. Las de persistencia y momentum no tienen probabilidades." }))),
    el("div", { class: "vista-tabla fija" }, tablaDatos(
      [{ t: "Modelo" }, { t: "F1 de cambios", num: true }, { t: "F1 macro", num: true }, { t: "Exact. bal.", num: true }, { t: "F1 baja", num: true }, { t: "F1 sube", num: true },
        { t: "Precisión cambios", num: true }, { t: "Falsas alarmas", num: true }, { t: "Exact. categoría", num: true }, { t: "MAE escalones", num: true }, { t: "Log-loss", num: true },
        { t: "ROC-AUC macro", num: true }, { t: "PR-AUC macro", num: true }, { t: "ROC-AUC cambio", num: true }, { t: "PR-AUC cambio", num: true }],
      TODOS.map((k) => { const x = RES[k]; return [nombreModelo(k) + (k === sel ? " ★" : ""), fmt(x.f1_cambios, 3), fmt(x.f1_macro, 3), fmt(x.exactitud_balanceada, 3), fmt(x.f1_baja, 3), fmt(x.f1_sube, 3),
        x.precision_cambios === null ? "—" : pct(x.precision_cambios), pct(x.falsas_alarmas), pct(x.exactitud_categoria), fmt(x.mae_escalones, 3), ...["log_loss", "roc_auc_macro", "pr_auc_macro", "roc_auc_cambio", "pr_auc_cambio"].map((c) => (x[c] === null || x[c] === undefined ? "—" : fmt(x[c], 3)))]; }))));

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
      [{ t: "Modelo" }, { t: "Grupo" }, { t: "Pares", num: true }, { t: "Cambios", num: true }, { t: "F1 de cambios", num: true }, { t: "Detección", num: true }, { t: "Falsas alarmas", num: true }],
      M.por_segmento.filter((s) => TODOS.includes(s.modelo)).map((s) => [nombreModelo(s.modelo), s.grupo, s.n, s.cambios_reales, fmt(s.f1_cambios, 3), s.deteccion_cambios === null ? "—" : pct(s.deteccion_cambios), pct(s.falsas_alarmas)]))));

  // Metodología
  const dif = M.seleccion.diferencias_vs_xgboost;
  metodo.append(el("h3", { text: "Cómo se comparan los modelos" }),
    el("p", {}, el("strong", { text: "Objetivo común. " }), "Los cuatro modelos predicen la dirección del movimiento de cada par (entidad, clasificadora) entre el reporte previo y el objetivo; la categoría proyectada es la previa desplazada un escalón en esa dirección. Así un modelo no puede acertar solo repitiendo la calificación anterior."),
    el("p", {}, el("strong", { text: "Sin fuga temporal. " }), "Cada fila usa el reporte semestral anterior y el boletín de 4 meses antes del objetivo; encoders, imputadores y escaladores se ajustan dentro de cada partición de entrenamiento."),
    el("p", {}, el("strong", { text: "Por qué F1 de cambios. " }), `La persistencia acierta el ${pct(rp.exactitud_categoria)} de las categorías sin anticipar ningún cambio, así que la exactitud no sirve para comparar. ` +
      "El F1 de cambios mira solo los cambios: 2 × aciertos / (cambios marcados + cambios reales), donde un acierto es un cambio marcado en la dirección correcta. Castiga tanto no anticipar cambios como inventarlos, y repetir la calificación previa obtiene 0. El F1 macro queda como métrica secundaria."),
    el("p", {}, el("strong", { text: "Regla de selección. " }), "XGBoost es el modelo principal. Otro modelo lo reemplaza solo si el intervalo al 95 % de la diferencia de F1 de cambios queda entero a su favor; con unos 8 cambios por semestre, diferencias menores son ruido."),
    el("p", {}, el("strong", { text: "Diferencia de F1 de cambios, XGBoost menos cada alternativa. " }),
      Object.entries(dif).map(([k, d]) => `${nombreModelo(k)}: ${d.diferencia >= 0 ? "+" : ""}${fmt(d.diferencia, 3)} (IC 95% ${fmt(d.ic_inf, 3)} a ${fmt(d.ic_sup, 3)})`).join("; ") +
      ". Un intervalo que incluye el cero indica que la diferencia no es concluyente."),
    el("p", {}, el("strong", { text: "Regla de decisión. " }), "Todos los modelos, en la validación y en el pronóstico, usan la misma cuota por dirección: las métricas comparan cómo ordenan los pares, con la misma cantidad de marcas."),
    el("p", {}, el("strong", { text: "Lectura honesta. " }), "Los cuatro modelos superan con claridad a la persistencia y al momentum, pero las diferencias entre modelos son pequeñas frente a su incertidumbre; anticipar cambios de calificación con seis meses de anticipación es intrínsecamente difícil."));

  // Límite de acierto y pruebas de mejora (resumen curado de experimentos/)
  const PM = M.pruebas_mejora;
  if (PM) {
    const L = PM.limite;
    panel.append(el("section", { class: "tarjeta", style: "margin-top:28px" },
      el("header", {}, el("div", {}, el("h3", { text: "Límite de acierto y pruebas para superarlo" }),
        el("p", { class: "nota", text: PM.nota }))),
      el("div", { class: "kpis" },
        kpi("Techo histórico", `${fmt(L.techo_historico[0], 2)}–${fmt(L.techo_historico[1], 2)}`, "F1 de cambios alcanzado por todas las variantes probadas"),
        kpi("Ruido por azar", `±${fmt(L.ruido, 2)}`, "Variación esperable sin que el modelo cambie"),
        kpi(`${nombreModelo(sel)} hoy`, fmt(RES[sel].f1_cambios, 3), `IC 95% ${fmt(RES[sel].f1_cambios_ic_inf, 3)}–${fmt(RES[sel].f1_cambios_ic_sup, 3)}`)),
      el("h4", { text: "Por qué hay un techo", style: "margin:16px 0 8px" }),
      el("div", { class: "texto" }, ...L.hechos.map((h) => el("p", {}, el("strong", { text: `${h.titulo}. ` }), h.texto))),
      el("h4", { text: "Variantes probadas", style: "margin:20px 0 8px" }),
      el("div", { class: "vista-tabla fija" }, tablaDatos(
        [{ t: "Variante" }, { t: "Idea" }, { t: "F1 histórico", num: true }, { t: "Acierta (marca) de 131", num: true },
          ...(IMPORTADOS.has(G.objetivo) ? [{ t: `${G.objetivo_nombre}: acierta de 6`, num: true }] : []), { t: "Decisión" }],
        PM.pruebas.map((x) => [x.nombre, x.idea, fmt(x.f1_hist, 3), `${x.acierta_hist} (${x.marca_hist})`, ...(IMPORTADOS.has(G.objetivo) ? [`${x.acierta_sep} (marca ${x.marca_sep})`] : []), x.decision]))),
      el("h4", { text: PM.separacion.titulo, style: "margin:20px 0 8px" }),
      el("p", { class: "texto", text: PM.separacion.texto }),
      el("div", { class: "vista-tabla fija" }, tablaDatos(
        [{ t: "Modelo" }, { t: "Un solo modelo", num: true }, { t: "Bancos y resto por separado", num: true }],
        PM.separacion.filas.map((x) => [nombreModelo(x.modelo), fmt(x.conjunto, 3), fmt(x.separado, 3)]))),
      el("p", { class: "texto", style: "margin-top:16px" }, el("strong", { text: "Conclusión. " }), PM.conclusion)));
  }

  // Tarjetas de cada modelo
  for (const k of MODELOS) {
    const info = M.modelos[k];
    const hp = Object.entries(info.hiperparametros).map(([a, b]) => [a === "alfa_peso" ? "peso de clases (α)" : a, typeof b === "number" ? (Number.isInteger(b) ? String(b) : fmt(b, 4)) : String(b)]);
    tarjetasModelo.append(el("section", { class: "tarjeta c6 modelo-tarjeta" },
      el("h4", {}, el("span", { class: "punto", style: `background:var(--series-${SLOT_MODELO[k]})` }), info.nombre, k === sel ? el("span", { class: "badge", style: "margin-left:8px", text: "Seleccionado" }) : null),
      el("p", { class: "texto", text: info.justificacion }),
      el("dl", {}, hp.flatMap(([a, b]) => [el("dt", { text: a }), el("dd", { text: b })]),
        el("dt", { text: "candidatos evaluados" }), el("dd", { text: String(info.candidatos) }),
        el("dt", { text: "F1 de cambios (evaluación)" }), el("dd", { text: fmt(RES[k].f1_cambios, 3) }),
        el("dt", { text: "F1 macro (evaluación)" }), el("dd", { text: fmt(RES[k].f1_macro, 3) }))));
  }
});
