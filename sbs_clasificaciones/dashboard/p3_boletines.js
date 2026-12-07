const colorBancoBoletin = () => document.documentElement.dataset.theme === "dark" ? "#4bbcab" : "#197e72";
const colorSistemaBoletin = () => document.documentElement.dataset.theme === "dark" ? "#e5b84b" : "#947015";
/* Pestaña 3 — Boletines mensuales de la banca múltiple (BM-00101): evolución histórica. */

const B = D.boletin;
const VARB = Object.fromEntries(B.variables.map((v) => [v.codigo, v]));
/* Opciones del selector = filas de la hoja 3 "Indicadores Financieros" del mes elegido,
   con sus secciones, orden y etiquetas tal como en el Excel. */
function opcionesHoja(periodo) {
  const grupos = [];
  for (const [seccion, etiqueta, variable] of B.hojas_indicadores[periodo].filas) {
    if (!grupos.length || grupos[grupos.length - 1].grupo !== seccion) grupos.push({ grupo: seccion, opciones: [] });
    grupos[grupos.length - 1].opciones.push({ valor: variable, texto: etiqueta + (VARB[variable] && VARB[variable].variable_modelo ? "  ●" : "") });
  }
  return grupos;
}
function nombreEntidad(e) { return e === B.sistema ? B.sistema_etiqueta : e; }
function serieB(variable, entidad) { return (B.valores[variable] || {})[entidad] || B.periodos.map(() => null); }
const BANCOS = B.entidades.filter((e) => e !== B.sistema);
// Dirección "buena" de los indicadores destacados (para el color del delta)
const KPI_SISTEMA = [
  { codigo: "ratio_de_capital_global", sube_es_bueno: true, unidad: "%" },
  { codigo: "creditos_atrasados_criterio_sbs_creditos_directos", sube_es_bueno: false, unidad: "%" },
  { codigo: "utilidad_neta_anualizada_patrimonio_promedio", sube_es_bueno: true, unidad: "%" },
  { codigo: "ratio_de_liquidez_mn_promedio_de_saldos_del_mes", sube_es_bueno: true, unidad: "%" },
];

pestana("boletines", "Boletines mensuales", (panel) => {
  const estado = { variable: "creditos_atrasados_criterio_sbs_creditos_directos", banco: "BANCO DE CREDITO",
    desde: B.periodos[0], hasta: B.periodos[B.periodos.length - 1] };
  const hastaUrl = new URLSearchParams(location.search).get("hasta");
  if (B.periodos.includes(hastaUrl)) estado.hasta = hastaUrl;

  panel.append(el("h2", { text: "Boletines mensuales de la banca múltiple" }),
    el("p", { class: "intro", text: `Apoyo a la calificación de los bancos: ${B.periodos.length} boletines (${etiquetaPeriodo(B.periodos[0])} – ` +
      `${etiquetaPeriodo(B.periodos[B.periodos.length - 1])}). ● = indicador que usan los modelos.` }));

  const opP = B.periodos.map((p) => ({ valor: p, texto: etiquetaPeriodo(p) }));
  const fVar = selector("Indicador", opcionesHoja(estado.hasta), estado.variable, (v) => { estado.variable = v; actualizar(); });
  let hojaOpciones = estado.hasta;
  function sincronizarIndicadores(periodo) {
    if (periodo === hojaOpciones) return;
    const grupos = opcionesHoja(periodo);
    fVar.control.opciones(grupos);
    const disponibles = grupos.flatMap((g) => g.opciones.map((o) => o.valor));
    if (!disponibles.includes(estado.variable)) estado.variable = disponibles[0];
    fVar.control.value = estado.variable;
    hojaOpciones = periodo;
  }
  const fBanco = selector("Banco destacado", BANCOS.map((e) => ({ valor: e, texto: e })), estado.banco, (v) => { estado.banco = v; actualizar(); });
  const fDesde = selector("Desde", opP, estado.desde, (v) => { estado.desde = v; actualizar(); });
  const fHasta = selector("Hasta", opP, estado.hasta, (v) => { estado.hasta = v; actualizar(); });
  panel.append(el("div", { class: "filtros" }, fVar.nodo, fBanco.nodo, fDesde.nodo, fHasta.nodo));

  const kpis = el("div", { class: "kpis" });
  const rej = el("div", { class: "rejilla" },
    tarjeta({ id: "b-evolucion", titulo: "Evolución del indicador", nota: "Banco destacado y total del sistema; el resto de bancos en gris como contexto", clase: "c12", altura: 380 }),
    tarjeta({ id: "b-ranking", titulo: "Comparación entre bancos", nota: "Valor en el mes final del rango; la línea vertical es el total del sistema", clase: "c6", altura: 460 }),
    tarjeta({ id: "b-cuota", titulo: "Cuota de mercado por activos", nota: "Activo total del banco / activo total de la banca múltiple, mes final del rango", clase: "c6", altura: 460 }),
    tarjeta({ id: "b-activo", titulo: "Activo total del banco destacado", nota: "Millones de soles", clase: "c6", altura: 300 }),
    tarjeta({ id: "b-cuota-tiempo", titulo: "Cuota de mercado del banco destacado", nota: "% del activo de la banca múltiple", clase: "c6", altura: 300 }),
  );
  const tablaUltimo = el("section", { class: "tarjeta c12" });
  tablaUltimo.style.marginTop = "30px";
  panel.append(kpis, rej, tablaUltimo, el("section", { class: "tarjeta texto", style: "margin-top:16px" },
    el("p", {}, el("strong", { text: "Notas de lectura. " }),
      "El Ratio de Capital Global se publica con uno o dos meses de rezago (la fecha real del dato figura en la etiqueta del boletín); ",
      "el boletín de febrero 2026 repite los valores de julio 2025. Los ceros reportados (p.ej. morosidad de Citibank) son valores, no faltantes. ",
      "Cuando un banco se publica con y sin sucursales en el exterior se usa la versión con sucursales.")));

  let destinoTabla = null;
  function irAValor(entidad, periodo, variable) {
    if (!B.periodos.includes(periodo) || !B.entidades.includes(entidad)) return;
    destinoTabla = { entidad, periodo, variable };
    actualizar();
    requestAnimationFrame(() => {
      const celdas = [...tablaUltimo.querySelectorAll("td[data-banco]")];
      const celda = celdas.find(n => n.dataset.banco === entidad && n.dataset.variable === variable);
      if (!celda) return;
      celda.classList.add("destino-grafico");
      celda.tabIndex = -1;
      celda.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth", block: "center", inline: "center" });
      celda.focus({ preventScroll: true });
    });
  }
  for (const id of ["b-evolucion", "b-ranking", "b-cuota", "b-activo", "b-cuota-tiempo"]) {
    eventosGrafico(id, { plotly_click: ev => {
      const punto = ev.points && ev.points[0];
      if (punto && punto.customdata) irAValor(...punto.customdata);
    }});
    const card = document.getElementById(id).closest(".tarjeta");
    card.querySelector(".nota").append(" · Clic en un valor para localizarlo en la tabla completa.");
  }

  // Prueba reversible: identificar una serie de contexto sin cambiar la selección.
  let explorarOtrosBancos = false;
  const graficoExplorable = document.getElementById("b-evolucion");
  graficoExplorable.style.position = "relative";
  const botonExplorar = el("button", { type: "button", class: "explorar-compacto", "aria-pressed": "false",
    title: "Explorar otros bancos al pasar el mouse", "aria-label": "Explorar entidades", text: "Explorar" });
  graficoExplorable.parentElement.style.position = "relative";
  graficoExplorable.parentElement.append(botonExplorar);
  const colocarExplorar = () => {
    const leyenda = graficoExplorable.querySelector(".legend");
    if (!leyenda) { botonExplorar.hidden = true; return; }
    const caja = leyenda.getBoundingClientRect(), contenedor = graficoExplorable.parentElement.getBoundingClientRect();
    const izquierda = caja.right - contenedor.left + 14;
    const cabeTexto = izquierda + 80 < contenedor.width - 16;
    botonExplorar.classList.toggle("solo-icono", !cabeTexto);
    botonExplorar.style.left = `${Math.min(izquierda, contenedor.width - (cabeTexto ? 90 : 46))}px`;
    botonExplorar.style.top = `${caja.top - contenedor.top + (caja.height - 26) / 2}px`;
    botonExplorar.hidden = false;
  };
  botonExplorar.addEventListener("click", () => {
    restaurarFantasma(); explorarOtrosBancos = !explorarOtrosBancos;
    botonExplorar.setAttribute("aria-pressed", String(explorarOtrosBancos));
    botonExplorar.title = explorarOtrosBancos ? "Desactivar exploración de entidades" : "Explorar otros bancos al pasar el mouse";
    dibujar("b-evolucion");
  });
  let fantasmaActivo = null;
  let esperaFantasma;
  function restaurarFantasma() {
    clearTimeout(esperaFantasma);
    const nodo = document.getElementById("b-evolucion");
    if (fantasmaActivo !== null && nodo && nodo.data && nodo.data[fantasmaActivo]) {
      const anterior = fantasmaActivo; fantasmaActivo = null;
      Plotly.restyle(nodo, { "line.color": tema().deemph, "line.width": 1 }, [anterior]);
    }
  }
  const eventosEvolucion = GRAFICOS.get("b-evolucion").eventos;
  eventosEvolucion.plotly_hover = ev => {
    if (!explorarOtrosBancos) return;
    const punto = ev.points && ev.points[0];
    if (!punto) return;
    const nodo = document.getElementById("b-evolucion");
    const indice = punto.curveNumber;
    const esContexto = punto.data && punto.data.showlegend === false;
    clearTimeout(esperaFantasma);
    if (fantasmaActivo === indice && esContexto) return;
    restaurarFantasma();
    if (!esContexto) return;
    esperaFantasma = setTimeout(() => {
      fantasmaActivo = indice;
      Plotly.restyle(nodo, { "line.color": tema().ink2, "line.width": 2.5 }, [indice]);
    }, 60);
  };
  eventosEvolucion.plotly_afterplot = colocarExplorar;
  eventosEvolucion.plotly_unhover = restaurarFantasma;
  document.getElementById("b-evolucion").addEventListener("pointerleave", restaurarFantasma);

  function indices() {
    const i0 = B.periodos.indexOf(estado.desde), i1 = B.periodos.indexOf(estado.hasta);
    return i0 <= i1 ? [i0, i1] : [i1, i0];
  }

  function actualizar() {
    restaurarFantasma();
    const [i0, i1] = indices();
    sincronizarIndicadores(B.periodos[i1]);
    const periodos = B.periodos.slice(i0, i1 + 1), xs = periodos.map(etiquetaPeriodo);
    const v = VARB[estado.variable];
    const mesFinal = etiquetaPeriodo(B.periodos[i1]);

    kpis.replaceChildren(...KPI_SISTEMA.map((k) => {
      const s = serieB(k.codigo, B.sistema), actual = s[i1], previo = i1 >= 12 ? s[i1 - 12] : null;
      const d = actual !== null && previo !== null ? actual - previo : null;
      const bueno = d === null ? null : (d >= 0) === k.sube_es_bueno;
      return kpi(`${VARB[k.codigo].corta} — sistema, ${mesFinal}`, actual === null ? "—" : fmt(actual, 2) + k.unidad,
        d === null ? "Sin dato de 12 meses antes" : `${d >= 0 ? "▲ +" : "▼ "}${fmt(d, 2)} pp frente a ${etiquetaPeriodo(B.periodos[i1 - 12])}`,
        d === null ? "" : bueno ? "delta-bueno" : "delta-malo");
    }));

    // Evolución
    registrar("b-evolucion", (t) => {
      const otros = BANCOS.filter((e) => e !== estado.banco).map((e) => ({
        type: "scatter", mode: "lines", name: e, customdata: periodos.map(p => [e, p, estado.variable]), x: xs, y: serieB(estado.variable, e).slice(i0, i1 + 1), connectgaps: false,
        line: { color: t.deemph, width: 1 }, showlegend: false, hoverinfo: explorarOtrosBancos ? "all" : "skip",
        hovertemplate: explorarOtrosBancos ? `<b>${e}</b><br>%{x}<br>${v.corta}: <b>%{y:.2f}</b><extra></extra>` : null,
      }));
      return {
        data: [...otros,
          { type: "scatter", mode: "lines", name: B.sistema_etiqueta, customdata: periodos.map(p => [B.sistema, p, estado.variable]), x: xs, y: serieB(estado.variable, B.sistema).slice(i0, i1 + 1),
            line: { color: colorSistemaBoletin(), width: 2.5, dash: "dash" }, hovertemplate: explorarOtrosBancos ? `<b>${B.sistema_etiqueta}</b><br>%{x}<br>${v.corta}: <b>%{y:.2f}</b><extra></extra>` : `${B.sistema_etiqueta}: <b>%{y:.2f}</b><extra></extra>` },
          { type: "scatter", mode: "lines", name: estado.banco, customdata: periodos.map(p => [estado.banco, p, estado.variable]), x: xs, y: serieB(estado.variable, estado.banco).slice(i0, i1 + 1),
            line: { color: colorBancoBoletin(), width: 3, dash: "solid" }, hovertemplate: explorarOtrosBancos ? `<b>${estado.banco}</b><br>%{x}<br>${v.corta}: <b>%{y:.2f}</b><extra></extra>` : `${estado.banco}: <b>%{y:.2f}</b><extra></extra>` }],
        layout: { hovermode: explorarOtrosBancos ? "closest" : "x unified", hoverdistance: explorarOtrosBancos ? 18 : 100, xaxis: Object.assign({ nticks: 14 }, SPIKE), yaxis: { title: { text: v.corta } } },
      };
    }, () => ({ columnas: [{ t: "Mes" }, { t: estado.banco, num: true }, { t: B.sistema_etiqueta, num: true }],
      filas: periodos.map((p, k) => [etiquetaPeriodo(p), fmt(serieB(estado.variable, estado.banco)[i0 + k], 2), fmt(serieB(estado.variable, B.sistema)[i0 + k], 2)]) }));

    // Ranking en el mes final
    const valores = BANCOS.map((e) => ({ e, val: serieB(estado.variable, e)[i1] })).filter((d) => d.val !== null).sort((a, b) => a.val - b.val);
    const sistemaFinal = serieB(estado.variable, B.sistema)[i1];
    registrar("b-ranking", (t) => ({
      data: [{ type: "bar", orientation: "h", y: valores.map((d) => d.e), customdata: valores.map(d => [d.e, B.periodos[i1], estado.variable]), x: valores.map((d) => d.val),
        marker: { color: valores.map((d) => (d.e === estado.banco ? colorBancoBoletin() : t.deemph)) },
        hovertemplate: "%{y}<br><b>%{x:.2f}</b><extra></extra>" }],
      layout: { showlegend: false, bargap: 0.3, margin: { l: 10, r: 20, t: 24, b: 40 }, xaxis: { title: { text: `${v.corta} — ${mesFinal}` } },
        shapes: sistemaFinal === null ? [] : [{ type: "line", x0: sistemaFinal, x1: sistemaFinal, yref: "paper", y0: 0, y1: 1, line: { color: colorSistemaBoletin(), width: 2, dash: "dash" } }],
        annotations: sistemaFinal === null ? [] : [{ x: sistemaFinal, y: 1, yref: "paper", yanchor: "bottom", text: `Sistema ${fmt(sistemaFinal, 2)}`, showarrow: false, font: { color: colorSistemaBoletin(), size: 11 } }] },
    }), () => ({ columnas: [{ t: "Banco" }, { t: v.corta, num: true }], filas: valores.slice().reverse().map((d) => [d.e, fmt(d.val, 2)]) }));

    // Cuota de mercado en el mes final y en el tiempo
    const act = (e) => (B.cuentas.activo[e] || [])[i1] ?? null;
    const totalFinal = act(B.sistema);
    const cuotas = BANCOS.map((e) => ({ e, val: act(e) !== null && totalFinal ? (100 * act(e)) / totalFinal : null }))
      .filter((d) => d.val !== null).sort((a, b) => a.val - b.val);
    registrar("b-cuota", (t) => ({
      data: [{ type: "bar", orientation: "h", y: cuotas.map((d) => d.e), customdata: cuotas.map(d => [d.e, B.periodos[i1], "__cuota_activo"]), x: cuotas.map((d) => d.val),
        marker: { color: cuotas.map((d) => (d.e === estado.banco ? colorBancoBoletin() : t.deemph)) },
        hovertemplate: "%{y}<br><b>%{x:.2f}%</b> del activo del sistema<extra></extra>" }],
      layout: { showlegend: false, bargap: 0.3, margin: { l: 10, r: 20, t: 10, b: 40 }, xaxis: { title: { text: `% del activo — ${mesFinal}` } } },
    }), () => ({ columnas: [{ t: "Banco" }, { t: "Cuota %", num: true }], filas: cuotas.slice().reverse().map((d) => [d.e, fmt(d.val, 2)]) }));

    const activoBanco = (B.cuentas.activo[estado.banco] || []).slice(i0, i1 + 1);
    const activoSis = (B.cuentas.activo[B.sistema] || []).slice(i0, i1 + 1);
    registrar("b-activo", (t) => ({
      data: [{ type: "scatter", mode: "lines", fill: "tozeroy", x: xs, y: activoBanco, customdata: periodos.map(p => [estado.banco, p, "__activo"]), line: { color: colorBancoBoletin(), width: 3, dash: "solid" },
        fillcolor: conAlfa(colorBancoBoletin(), 0.10), hovertemplate: "%{x}<br><b>S/ %{y:,.0f}</b> millones<extra></extra>" }],
      layout: { showlegend: false, hovermode: "x unified", xaxis: Object.assign({ nticks: 10 }, SPIKE), yaxis: { title: { text: "S/ millones" }, tickformat: ",.0f" } },
    }), () => ({ columnas: [{ t: "Mes" }, { t: "Activo (S/ millones)", num: true }], filas: periodos.map((p, k) => [etiquetaPeriodo(p), fmt(activoBanco[k], 0)]) }));
    const cuotaT = activoBanco.map((a, k) => (a !== null && activoSis[k] ? (100 * a) / activoSis[k] : null));
    registrar("b-cuota-tiempo", (t) => ({
      data: [{ type: "scatter", mode: "lines", x: xs, y: cuotaT, customdata: periodos.map(p => [estado.banco, p, "__cuota_activo"]), line: { color: colorBancoBoletin(), width: 3, dash: "solid" }, hovertemplate: "%{x}<br><b>%{y:.2f}%</b><extra></extra>" }],
      layout: { showlegend: false, hovermode: "x unified", xaxis: Object.assign({ nticks: 10 }, SPIKE), yaxis: { title: { text: "% del activo" }, rangemode: "tozero" } },
    }), () => ({ columnas: [{ t: "Mes" }, { t: "Cuota %", num: true }], filas: periodos.map((p, k) => [etiquetaPeriodo(p), fmt(cuotaT[k], 2)]) }));

    // Réplica de la hoja "Indicadores Financieros por Empresa Bancaria" del boletín del mes final:
    // mismas filas, secciones, etiquetas, columnas y formato que el Excel, para cotejar celda por celda.
    const indiceHoja = destinoTabla ? B.periodos.indexOf(destinoTabla.periodo) : i1;
    const bancoHoja = destinoTabla ? destinoTabla.entidad : estado.banco;
    const variableHoja = destinoTabla ? destinoTabla.variable : estado.variable;
    const periodoHoja = B.periodos[indiceHoja], H = B.hojas_indicadores[periodoHoja];
    const [anio, mes] = periodoHoja.split("-").map(Number);
    const ultimoDia = new Date(anio, mes, 0).getDate();
    const MESES_LARGOS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"];
    const letraCol = (n) => { let s = ""; n += 1; while (n > 0) { const r = (n - 1) % 26; s = String.fromCharCode(65 + r) + s; n = Math.floor((n - 1) / 26); } return s; };
    const fmtExcel = (v, etq) => (v === null || v === undefined ? "" : v === 0 ? "-" : /S\/\.? ?Miles/i.test(etq) ? fmt(v, 0) : fmt(v, 2));
    const usadas = new Set(B.variables.filter((x) => x.variable_modelo).map((x) => x.codigo));
    const cab = el("tr", {}, el("th", { text: "" }), H.columnas.map(([ent, orig]) => el("th", { class: ent === bancoHoja ? "num col-activa" : "num" }, orig,
      ent !== B.sistema && normalizar(orig) !== normalizar(ent) ? el("div", { class: "canonico", text: `(${ent})` }) : null)));
    const cuerpo = el("tbody");
    let seccionPrev = null;
    for (const [seccion, etiqueta, variable, fila] of H.filas) {
      if (seccion !== seccionPrev) {
        cuerpo.append(el("tr", { class: "seccion-hoja" }, el("td", { colspan: String(1 + H.columnas.length), text: seccion })));
        seccionPrev = seccion;
      }
      const activa = variable === variableHoja;
      const tr = el("tr", { class: activa ? "fila-activa" : null }, el("td", { class: "etq-hoja" }, etiqueta, usadas.has(variable) ? el("span", { class: "etiqueta-modelo", title: "Usado por los modelos", text: "●" }) : null));
      for (const [ent, orig, columna] of H.columnas) {
        const v = serieB(variable, ent)[indiceHoja];
        tr.append(el("td", { "data-banco": ent, "data-variable": variable, class: ["num", ent === bancoHoja ? "col-activa" : "", activa && ent === bancoHoja ? "celda-activa" : ""].join(" ").trim(), title: `${orig} · ${etiqueta}\nExcel: hoja ${H.hoja}, celda ${letraCol(columna)}${fila + 1}` }, fmtExcel(v, etiqueta)));
      }
      cuerpo.append(tr);
    }
    cuerpo.append(el("tr", { class: "seccion-hoja" }, el("td", { colspan: String(1 + H.columnas.length), text: "Complemento: activos y cuota de mercado (calculada)" })));
    for (const [codigo, titulo] of [["__activo", "Activo total (S/ millones)"], ["__cuota_activo", "Cuota de mercado por activos (%)"]]) {
      const tr = el("tr", { class: variableHoja === codigo ? "fila-activa" : null }, el("td", { class: "etq-hoja", text: titulo }));
      const total = (B.cuentas.activo[B.sistema] || [])[indiceHoja];
      for (const [ent] of H.columnas) {
        const activo = (B.cuentas.activo[ent] || [])[indiceHoja];
        const valor = codigo === "__activo" ? activo : activo != null && total ? 100 * activo / total : null;
        tr.append(el("td", { "data-banco": ent, "data-variable": codigo,
          class: `num ${ent === bancoHoja ? "col-activa" : ""} ${ent === bancoHoja && variableHoja === codigo ? "celda-activa" : ""}`,
          text: valor == null ? "—" : fmt(valor, codigo === "__activo" ? 0 : 2) }));
      }
      cuerpo.append(tr);
    }
    tablaUltimo.replaceChildren(
      destinoTabla ? el("div", { class: "contexto-destino", role: "status" },
        el("span", { text: `Valor seleccionado: ${nombreEntidad(bancoHoja)} · ${etiquetaPeriodo(periodoHoja)}` }),
        el("button", { type: "button", class: "boton discreto", text: "Volver al mes final del rango", onclick: () => { destinoTabla = null; actualizar(); } })) : el("div", { hidden: true }),
      el("header", {}, el("div", {}, el("h3", { text: `Indicadores Financieros por Empresa Bancaria — al ${ultimoDia} de ${MESES_LARGOS[mes - 1]} de ${anio} (en porcentaje)` }),
        el("p", { class: "nota", text: `Réplica de la hoja ${H.hoja} del archivo Data/BM-00101_Boletin_Informativo_Mensual/${anio}/${H.archivo}, con el mismo orden de filas y columnas. ` +
          `Pase el cursor sobre un valor para ver su celda en el Excel. Entre paréntesis, el nombre con que la entidad figura en el reporte semestral. ● = indicador usado por los modelos. Cambie el mes con el filtro "Hasta".` }))),
      el("div", { class: "vista-tabla fija hoja-excel" }, el("table", { class: "datos" }, el("thead", {}, cab), cuerpo)));
  }

  actualizar();
}, "adicional");
