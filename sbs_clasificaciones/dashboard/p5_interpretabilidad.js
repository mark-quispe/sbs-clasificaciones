/* Pestaña 5 — Interpretabilidad de XGBoost (SHAP exacto) y coeficientes del modelo ordinal. */

pestana("interpretabilidad", "Interpretabilidad", (panel) => {
  const I = D.interpretabilidad;
  const CONTRASTES = { baja_vs_mantiene: "Hacia una baja (baja vs. mantiene)", sube_vs_mantiene: "Hacia una subida (sube vs. mantiene)" };
  const colorContraste = (t, c) => (c === "baja_vs_mantiene" ? t.neg : t.pos);
  const xgbPron = D.pronostico.filter((f) => f.modelo === "xgboost");
  // Bancos primero (prioridad del proyecto); dentro de cada grupo, mayor probabilidad de cambio primero.
  const pares = I.locales.map((l, i) => {
    const f = xgbPron.find((x) => x.entidad === l.entidad && x.clasificadora === l.clasificadora) || {};
    return { i, l, f, pcambio: 1 - l.p_mantiene, banco: f.tipo_entidad === "Banco" };
  }).sort((a, b) => (b.banco - a.banco) || (b.pcambio - a.pcambio));
  const varsDep = Object.keys(I.dependencias);
  const pendiente = ENLACES.parPendiente && pares.find((p) => p.l.entidad === ENLACES.parPendiente.entidad && p.l.clasificadora === ENLACES.parPendiente.clasificadora);
  const estado = { par: String((pendiente || pares[0]).i), variable: varsDep[0], contraste: "baja_vs_mantiene" };

  panel.append(el("h2", { text: "Interpretabilidad del modelo XGBoost" }),
    el("p", { class: "intro", text: "Aportes SHAP de XGBoost en log-odds frente a “mantiene”: positivo en “baja” empuja a una rebaja; positivo en “sube”, a una mejora. " +
      "La importancia global usa las 3.745 transiciones de entrenamiento." }));

  const opcionPar = (p) => ({ valor: String(p.i),
    texto: `${p.l.entidad} — ${corto(p.l.clasificadora)} · ${p.f.categoria_previa || ""} → ${p.f.categoria_pronosticada || ""} · P(cambio) ${pct(p.pcambio, 0)}` });
  const fPar = selector("Pronóstico a explicar", [
    { grupo: "Bancos", opciones: pares.filter((p) => p.banco).map(opcionPar) },
    { grupo: "Otras entidades", opciones: pares.filter((p) => !p.banco).map(opcionPar) },
  ], estado.par, (v) => { estado.par = v; actualizarLocal(); });
  ENLACES.seleccionarPar = (entidad, clasificadora) => {
    const p = pares.find((x) => x.l.entidad === entidad && x.l.clasificadora === clasificadora);
    if (!p) return;
    estado.par = String(p.i); fPar.control.value = estado.par; actualizarLocal();
    ENLACES.parPendiente = null;
    // Esperar el cierre de la ficha flotante y la colocación de la nueva pestaña.
    setTimeout(() => requestAnimationFrame(() => {
      document.dispatchEvent(new Event("suspender-hover-navegacion"));
      narrativa.setAttribute("tabindex", "-1");
      narrativa.setAttribute("aria-label", `Explicación de ${entidad}, ${corto(clasificadora)}`);
      narrativa.classList.add("explicacion-destino");
      panel.classList.add("destino-explicacion-activo");
      document.dispatchEvent(new Event("iniciar-enfasis-explicacion"));
      narrativa.scrollIntoView({ block: "start", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
      narrativa.focus({ preventScroll: true });
    }), 180);
  };
  const fVar = selector("Variable", varsDep.map((v) => ({ valor: v, texto: etiquetaVar(v) })), estado.variable, (v) => { estado.variable = v; actualizarDep(); });
  const fCon = selector("Contraste", Object.entries(CONTRASTES).map(([k, t]) => ({ valor: k, texto: t })), estado.contraste, (v) => { estado.contraste = v; actualizarDep(); });
  panel.append(el("div", { class: "filtros" }, fPar.nodo));

  const narrativa = el("section", { id: "explicacion-par", class: "tarjeta c12 texto" });
  const rej = el("div", { class: "rejilla" }, narrativa,
    tarjeta({ id: "i-probs", titulo: "Probabilidades del pronóstico", nota: "XGBoost, par seleccionado", clase: "c4", altura: 230 }),
    tarjeta({ id: "i-local-baja", titulo: "Factores hacia una baja", nota: "Aporte SHAP (log-odds baja vs. mantiene) del par seleccionado", clase: "c4", altura: 300 }),
    tarjeta({ id: "i-local-sube", titulo: "Factores hacia una subida", nota: "Aporte SHAP (log-odds sube vs. mantiene) del par seleccionado", clase: "c4", altura: 300 }),
    tarjeta({ id: "i-global", titulo: "Importancia global de las variables", nota: "Media del |aporte SHAP| en la historia de entrenamiento, por contraste (15 variables principales)", clase: "c7", altura: 520 }),
    tarjeta({ id: "i-dep", titulo: "Dependencia SHAP", nota: "Cómo cambia el aporte de la variable según su valor (muestra de 1.500 transiciones)", clase: "c5", altura: 520 }),
    tarjeta({ id: "i-ordinal", titulo: "Contraste: coeficientes de la regresión logística ordinal", nota: "Variables estandarizadas; positivo = hacia una subida, negativo = hacia una baja (15 mayores en valor absoluto)", clase: "c7", altura: 480 }),
  );
  const tGan = el("section", { class: "tarjeta c5" });
  rej.append(tGan);
  panel.append(rej);
  document.getElementById("i-dep").before(el("div", { class: "filtros filtros-dependencia" }, fVar.nodo, fCon.nodo));

  // Importancia global
  const total = new Map();
  for (const r of I.importancia_shap) total.set(r.variable, r.total);
  const top = [...total.entries()].sort((a, b) => b[1] - a[1]).slice(0, 15).map(([v]) => v).reverse();
  const valorImp = (v, c) => (I.importancia_shap.find((r) => r.variable === v && r.contraste === c) || {}).media_abs_shap || 0;
  registrar("i-global", (t) => ({
    data: Object.entries(CONTRASTES).map(([c, nombre]) => ({ type: "bar", orientation: "h", name: nombre, y: top.map(etiquetaVar), x: top.map((v) => valorImp(v, c)),
      customdata: top.map((v) => DESC[v] || v), marker: { color: colorContraste(t, c) },
      hovertemplate: "<b>%{y}</b><br>%{customdata}<br>|SHAP| medio: <b>%{x:.3f}</b><extra></extra>" })),
    layout: { barmode: "group", bargap: 0.3, bargroupgap: 0.08, margin: { l: 10, r: 20, t: 30, b: 40 }, xaxis: { title: { text: "Media de |aporte SHAP| (log-odds)" } } },
  }), () => ({ columnas: [{ t: "Variable" }, { t: "Descripción" }, { t: "Hacia baja", num: true }, { t: "Hacia subida", num: true }],
    filas: top.slice().reverse().map((v) => [etiquetaVar(v), DESC[v] || v, fmt(valorImp(v, "baja_vs_mantiene"), 3), fmt(valorImp(v, "sube_vs_mantiene"), 3)]) }));

  // Ganancia
  tGan.append(el("header", {}, el("div", {}, el("h3", { text: "Importancia por ganancia (XGBoost)" }),
    el("p", { class: "nota", text: "Mejora total de la función de pérdida aportada por los cortes en cada variable" }))),
    el("div", { class: "vista-tabla fija" }, tablaDatos([{ t: "Variable" }, { t: "Ganancia", num: true }],
      I.importancia_ganancia.slice(0, 20).map((g) => [etiquetaVar(g.variable), fmt(g.ganancia, 1)]))));

  // Coeficientes ordinales
  const etiquetaColumna = (c) => {
    if (c.startsWith("missingindicator_")) return `Falta: ${etiquetaVar(c.replace("missingindicator_", ""))}`;
    for (const cat of D.variables_modelo.categoricas) if (c.startsWith(cat + "_")) return `${etiquetaVar(cat)}: ${cat === "clasificadora" ? corto(c.slice(cat.length + 1)) : c.slice(cat.length + 1)}`;
    return etiquetaVar(c);
  };
  const coefs = I.coeficientes_ordinal.slice(0, 15).reverse();
  registrar("i-ordinal", (t) => ({
    data: [{ type: "bar", orientation: "h", y: coefs.map((c) => etiquetaColumna(c.columna)), x: coefs.map((c) => c.coeficiente),
      marker: { color: coefs.map((c) => (c.coeficiente >= 0 ? t.pos : t.neg)) }, hovertemplate: "%{y}<br>coeficiente <b>%{x:.3f}</b><extra></extra>" }],
    layout: { showlegend: false, bargap: 0.3, margin: { l: 10, r: 20, t: 10, b: 40 }, xaxis: { title: { text: "Coeficiente (por desviación estándar)" }, zeroline: true, zerolinecolor: t.axis } },
  }), () => ({ columnas: [{ t: "Variable" }, { t: "Coeficiente", num: true }], filas: coefs.slice().reverse().map((c) => [etiquetaColumna(c.columna), fmt(c.coeficiente, 4)]) }));

  // Dependencia
  function actualizarDep() {
    const dep = I.dependencias[estado.variable], v = estado.variable;
    const esTexto = dep.valor.some((x) => typeof x === "string");
    const esNivel = v === "nivel_previo" || v === "nivel_otras";
    registrar("i-dep", (t) => {
      const color = colorContraste(t, estado.contraste);
      if (esTexto) {
        const cats = [...new Set(dep.valor.filter((x) => x !== null))].sort();
        return { data: cats.map((c) => ({ type: "box", name: v === "clasificadora" ? corto(c) : c, y: dep[estado.contraste].filter((_, k) => dep.valor[k] === c),
          boxpoints: false, line: { color, width: 1.5 }, fillcolor: conAlfa(color, 0.12), showlegend: false, hoverinfo: "y" })),
          layout: { yaxis: { title: { text: "Aporte SHAP (log-odds)" }, zeroline: true, zerolinecolor: t.axis }, xaxis: { type: "category" } } };
      }
      const pts = dep.valor.map((x, k) => [x, dep[estado.contraste][k]]).filter(([x]) => x !== null);
      return { data: [{ type: "scatter", mode: "markers", x: pts.map((p) => p[0]), y: pts.map((p) => p[1]),
        marker: { size: 7, color: conAlfa(color, 0.55), line: { color: t.surface, width: 1 } },
        hovertemplate: `${etiquetaVar(v)} = %{x:.2f}<br>aporte <b>%{y:.3f}</b><extra></extra>` }],
        layout: { showlegend: false, hovermode: "closest", yaxis: { title: { text: "Aporte SHAP (log-odds)" }, zeroline: true, zerolinecolor: t.axis },
          xaxis: Object.assign({ title: { text: etiquetaVar(v) } }, esNivel ? { tickvals: CATS.map((_, i) => i), ticktext: CATS } : {}) } };
    }, () => ({ columnas: [{ t: etiquetaVar(v) }, { t: "Aporte", num: true }],
      filas: dep.valor.map((x, k) => [x === null ? "—" : (typeof x === "string" ? x : fmt(x, 3)), fmt(dep[estado.contraste][k], 3)]).slice(0, 300) }));
  }

  // Explicación local
  const valorLegible = valorVariable;
  function barrasFactores(id, bloque, contraste) {
    const fs = bloque.factores.slice().reverse();
    registrar(id, (t) => ({
      data: [{ type: "bar", orientation: "h", y: fs.map((f) => `${etiquetaVar(f.variable)} = ${valorLegible(f.variable, f.valor)}`), x: fs.map((f) => f.aporte),
        marker: { color: fs.map((f) => (f.aporte >= 0 ? colorContraste(t, contraste) : t.neutro)) },
        customdata: fs.map((f) => DESC[f.variable] || f.variable), hovertemplate: "%{y}<br>%{customdata}<br>aporte <b>%{x:+.3f}</b><extra></extra>" }],
      layout: { showlegend: false, bargap: 0.3, margin: { l: 10, r: 20, t: 10, b: 40 }, xaxis: { title: { text: "Aporte (log-odds)" }, zeroline: true, zerolinecolor: t.axis } },
    }), () => ({ columnas: [{ t: "Variable" }, { t: "Valor" }, { t: "Aporte", num: true }],
      filas: bloque.factores.map((f) => [etiquetaVar(f.variable), valorLegible(f.variable, f.valor), fmt(f.aporte, 3)]) }));
  }
  function actualizarLocal() {
    const p = pares.find((x) => String(x.i) === estado.par);
    const l = p.l, f = p.f;
    registrar("i-probs", (t) => ({
      data: [{ type: "bar", orientation: "h", y: ["Baja", "Mantiene", "Sube"], x: [l.p_baja, l.p_mantiene, l.p_sube].map((v) => 100 * v),
        marker: { color: [t.neg, t.neutro, t.pos] }, text: [l.p_baja, l.p_mantiene, l.p_sube].map((v) => pct(v)), textposition: "outside",
        textfont: { color: t.ink2 }, cliponaxis: false, hovertemplate: "%{y}: <b>%{x:.1f}%</b><extra></extra>" }],
      layout: { showlegend: false, bargap: 0.35, margin: { l: 10, r: 50, t: 10, b: 36 }, xaxis: { range: [0, 110], title: { text: "%" } }, yaxis: { autorange: "reversed" } },
    }), () => ({ columnas: [{ t: "Movimiento" }, { t: "Probabilidad", num: true }], filas: [["Baja", pct(l.p_baja)], ["Mantiene", pct(l.p_mantiene)], ["Sube", pct(l.p_sube)]] }));
    barrasFactores("i-local-baja", l.baja_vs_mantiene, "baja_vs_mantiene");
    barrasFactores("i-local-sube", l.sube_vs_mantiene, "sube_vs_mantiene");

    const listaCompacta = (bloque, signo) => {
      const factores = bloque.factores.filter(x => signo > 0 ? x.aporte > 0 : x.aporte < 0).slice(0,3);
      return factores.length ? el("div", {class:"factores-mini"}, factores.map(x =>
        el("span", {title:`Aporte: ${x.aporte > 0 ? "+" : ""}${fmt(x.aporte,3)} log-odds`},
          etiquetaVar(x.variable), el("b", {text:valorLegible(x.variable,x.valor)})))) : "—";
    };
    narrativa.classList.remove("texto");
    narrativa.classList.add("explicacion-compacta");
    narrativa.replaceChildren(
      el("div", {class:"exp-mini-cab"},el("h3", {text:`${l.entidad} · ${corto(l.clasificadora)}`}),
        el("span", {class:"exp-mini-resultado"}, f.categoria_previa || "—", " → ",
          el("strong", {text:f.categoria_pronosticada||"—"}), ` · ${MOV[f.movimiento_predicho]||"—"}`)),
      el("div", {class:"exp-mini-probs"},
        el("span", {}, "Baja ",el("b",{text:pct(l.p_baja)})),
        el("span", {}, "Mantiene ",el("b",{text:pct(l.p_mantiene)})),
        el("span", {}, "Sube ",el("b",{text:pct(l.p_sube)})),
        el("span",{class:"exp-mini-consenso",text:`${f.modelos_que_predicen_cambio??0}/4 modelos anticipan cambio`})),
      el("div",{class:"exp-mini-tabla"},tablaDatos([{t:"Movimiento"},{t:"Favorecen"},{t:"Frenan"}], [
        ["Baja",listaCompacta(l.baja_vs_mantiene,1),listaCompacta(l.baja_vs_mantiene,-1)],
        ["Subida",listaCompacta(l.sube_vs_mantiene,1),listaCompacta(l.sube_vs_mantiene,-1)]
      ])),
      el("details",{class:"exp-mini-ayuda"},el("summary",{text:"Sobre los aportes"}),
        el("p",{text:`Base: ${G.reporte_previo_nombre}. Proyección: ${G.objetivo_nombre}. Se muestran hasta tres factores por sentido. Los valores junto a cada factor son sus valores observados; el tooltip muestra su aporte SHAP en log-odds frente a mantiene. Los aportes no indican causalidad.`})));

  }

  actualizarLocal();
  actualizarDep();
});
