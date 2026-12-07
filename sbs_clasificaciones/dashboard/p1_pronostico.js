/* Pestaña 1 — Clasificaciones e Informes Semestrales (réplica funcional del reporte SBS).
   Filas: solo las entidades del reporte semestral. El boletín mensual no agrega entidades:
   para las que figuran en él es información de apoyo, visible en el detalle de cada clasificación. */

pestana("pronostico", `Proyección ${G.objetivo_nombre}`, (panel) => {
  const S = D.semestral, PRON = D.pronostico, APOYO = D.apoyo_boletin;
  const OBJ = G.objetivo;
  const MESES_SBS = { "03": "MARZO", "09": "SEPTIEMBRE" };
  const etiquetaSBS = (p) => `${p.slice(0, 4)} - ${MESES_SBS[p.slice(5)]}`;
  // La proyección tiene su propia opción: si se importa el reporte real del mismo periodo, ambos se listan por separado.
  // Con el reporte real del periodo proyectado importado, «Proyección vs real» es una opción más del periodo.
  const PROY = "proyeccion", COMP = "comparacion";
  const REAL = IMPORTADOS.get(OBJ) || null;
  const pDe = (v) => (v === PROY || v === COMP ? OBJ : v);
  const periodos = [PROY, ...(REAL ? [COMP] : []), ...S.periodos.slice().reverse()];
  const textoPeriodo = (v) => etiquetaSBS(pDe(v)) + (v === PROY ? " (PROYECCIÓN)" : v === COMP ? " (PROYECCIÓN VS REAL)" : IMPORTADOS.has(v) ? " (IMPORTADO)" : "");
  const MOV_CODIGO = { 0: "mantiene", 1: "sube", 2: "baja" };
  const HIST = S.filas.map((f) => ({ p: f[0], tipo: S.tipos[f[1]], ent: S.entidades[f[2]], cla: S.clasificadoras[f[3]], cat: f[4], niv: f[5], mov: MOV_CODIGO[f[6]] }));
  const histPorClave = new Map(HIST.map((r) => [`${r.ent}|${r.cla}|${r.p}`, r]));
  const BT = new Map(D.modelos.backtest_xgb.filas.map((f) => [`${f[0]}|${f[1]}|${f[2]}`, f]));
  const tipos = [...new Set(HIST.map((r) => r.tipo))].sort((a, b) => (a === "Banco" ? -1 : b === "Banco" ? 1 : a.localeCompare(b)));
  const estado = { periodo: REAL ? COMP : PROY, tipo: "", modelo: G.modelo_seleccionado, texto: "", elegida: null, cla: "", soloCambios: false };
  let vigentes = [];
  const periodoUrl = new URLSearchParams(location.search).get("periodo");
  if (periodoUrl !== OBJ && periodos.includes(periodoUrl)) estado.periodo = periodoUrl;

  // ---- Criterios de búsqueda ----
  const seccion = (letra, texto) => el("h2", { class: "seccion-titulo" }, el("span", { class: "letra-seccion", text: letra }), texto);
  panel.append(seccion("A", "Criterios de búsqueda"));
  // Lista por grupos (el título del grupo hace de etiqueta y cada fecha va sin sufijo): proyección y reportes
  // originales siempre; «Reportes importados» aparece desde la primera importación.
  const opcionesPeriodo = () => {
    const fecha = (p) => ({ valor: p, texto: etiquetaSBS(pDe(p)) });
    const reales = periodos.filter((p) => p !== PROY && p !== COMP);
    const importados = reales.filter((p) => IMPORTADOS.has(p));
    return [{ grupo: "Proyección del modelo", opciones: [fecha(PROY), REAL ? { valor: COMP, texto: `${etiquetaSBS(OBJ)} · VS REAL` } : null].filter(Boolean) },
      importados.length ? { grupo: "Reportes importados", opciones: importados.map(fecha) } : null,
      { grupo: "Reportes originales (Data/)", opciones: reales.filter((p) => !IMPORTADOS.has(p)).map(fecha) }].filter(Boolean);
  };
  const fPeriodo = desplegable("Periodo", opcionesPeriodo(), estado.periodo, (v) => { estado.periodo = v; marcarPasos(); consultar(true); });
  // Flechas junto al desplegable: saltan un año en el mismo mes del reporte (sep 2021 → sep 2022).
  // El periodo proyectado se alcanza por su opción de proyección salvo que exista su reporte publicado (importado).
  const masAnios = (v, d) => {
    const p = pDe(v), q = `${Number(p.slice(0, 4)) + d}${p.slice(4)}`;
    return S.periodos.includes(q) ? q : q === OBJ ? PROY : null;
  };
  const paso = (d, simbolo, texto) => el("button", { type: "button", class: "paso", title: texto, "aria-label": texto, text: simbolo,
    onclick: () => { const p = masAnios(estado.periodo, d); if (!p) return; fPeriodo.control.value = p; estado.periodo = p; marcarPasos(); consultar(true); } });
  const pasoArriba = paso(1, "▲", "Un año después"), pasoAbajo = paso(-1, "▼", "Un año antes");
  const marcarPasos = () => {
    pasoArriba.disabled = !masAnios(estado.periodo, 1);
    pasoAbajo.disabled = !masAnios(estado.periodo, -1);
  };
  marcarPasos();
  const fTipo = selector("Tipo de entidad", [{ valor: "", texto: "Todos" }, ...tipos.map((t) => ({ valor: t, texto: t }))], "", (v) => { estado.tipo = v; consultar(true); });
  const fModelo = selector("Modelo de proyección", MODELOS.map((m) => ({ valor: m, texto: nombreModelo(m) + (m === G.modelo_seleccionado ? " (seleccionado)" : "") })),
    estado.modelo, (v) => { estado.modelo = v; consultar(true); });
  const soloCambios = el("input", { type: "checkbox", onchange: () => { estado.soloCambios = soloCambios.checked; consultar(true); } });
  const pilaPeriodo = el("div", { class: "pila" }, el("div", { class: "con-pasos" }, fPeriodo.nodo, el("div", { class: "pasos" }, pasoArriba, pasoAbajo)),
    el("label", { class: "check bajo-campo" }, soloCambios, "Solo entidades con cambios"));
  // Entidad: vacía lista todas las del periodo (del tipo elegido); al escribir, solo las que coinciden. Elegir una deja
  // solo esa entidad en la tabla; con texto parcial quedan todas las que lo contienen.
  const alfa = (a, b) => normalizar(a).localeCompare(normalizar(b));
  const opcionesEntidad = () => {
    const tipoDe = new Map(filasDelPeriodo().map((f) => [f.ent, f.tipo]));
    const ordenGrupo = (a, b) => (a === b ? 0 : a === "Banco" ? -1 : b === "Banco" ? 1 : alfa(a, b));
    const propias = [...tipoDe.keys()].filter((e) => !estado.tipo || tipoDe.get(e) === estado.tipo)
      .sort((a, b) => (estado.tipo ? 0 : ordenGrupo(tipoDe.get(a), tipoDe.get(b))) || alfa(a, b))
      .map((e) => ({ valor: e, grupo: tipoDe.get(e) }));
    // Con texto escrito también se ofrecen las de otros tipos; elegirlas cambia el tipo a todos.
    const otras = estado.tipo && estado.texto.trim() ? [...tipoDe.keys()].filter((e) => tipoDe.get(e) !== estado.tipo).sort(alfa)
      .map((e) => ({ valor: e, grupo: "Otros tipos de entidad", atenuada: true })) : [];
    return propias.concat(otras);
  };
  const fEnt = buscador({ etiqueta: "Entidad", placeholder: "Escriba o elija una entidad", opciones: opcionesEntidad,
    onCambio: (texto, elegida) => {
      estado.texto = texto; estado.elegida = elegida;
      if (elegida) {
        const suyas = filasDelPeriodo().filter((f) => f.ent === elegida);
        if (estado.tipo && !suyas.some((f) => f.tipo === estado.tipo)) { estado.tipo = ""; fTipo.control.value = ""; }
        if (estado.cla && !suyas.some((f) => f.cla === estado.cla)) estado.cla = "";
      }
      consultar(Boolean(elegida));
    } });
  panel.append(el("div", { class: "filtros con-pila" }, pilaPeriodo, fTipo.nodo, fEnt.nodo,
    el("button", { class: "boton secundario", type: "button", text: "Exportar", onclick: () => exportar() }),
    el("button", { class: "boton secundario", type: "button", text: "Importar",
      title: "Agregar un reporte semestral publicado (mismo formato que Data/reportes_semestrales, p. ej. septiembre2026.xls). No recalcula los modelos.",
      onclick: () => importarArchivo() })));

  // ---- Resultado ----
  const resumen = el("div", { class: "libro bancos-primero" });
  // Con bancos y otras entidades a la vez, el resumen de las otras queda plegado bajo el de bancos (se abre con un clic).
  let otrasAbierto = false;
  // En vigilancia: las N calificaciones con mayor probabilidad de cambio (1 − P(mantiene)) según el modelo elegido.
  // La predicción casi siempre es «mantiene»; la probabilidad ordena mejor cuáles podrían moverse.
  const N_VIGILANCIA = 20;
  const enVigilancia = () => new Map(PRON.filter((f) => f.modelo === estado.modelo).map((f) => [f, 1 - f.p_mantiene])
    .sort((a, b) => b[1] - a[1]).slice(0, N_VIGILANCIA).map(([f, p], i) => [`${f.entidad}|${f.clasificadora}`, { puesto: i + 1, p, f }]));
  let vigilados = new Map();
  // Respaldo histórico (validación fuera de muestra de XGBoost): qué parte de los cambios reales de cada reporte
  // cayó entre sus N calificaciones con mayor P(cambio), frente a la predicción directa del modelo.
  const CAPTURA = (() => {
    const porP = new Map();
    for (const f of BT.values()) {
      const ahora = histPorClave.get(`${f[1]}|${f[2]}|${f[0]}`), antes = histPorClave.get(`${f[1]}|${f[2]}|${restarMeses(f[0], 6)}`);
      if (!ahora || !antes || ahora.niv === null || antes.niv === null) continue;
      if (!porP.has(f[0])) porP.set(f[0], []);
      porP.get(f[0]).push({ pc: 1 - f[5], cambio: ahora.niv !== antes.niv, pred: f[3] !== 1 });
    }
    let total = 0, top = 0, directa = 0;
    for (const lista of porP.values()) {
      total += lista.filter((x) => x.cambio).length;
      directa += lista.filter((x) => x.cambio && x.pred).length;
      top += lista.slice().sort((a, b) => b.pc - a.pc).slice(0, N_VIGILANCIA).filter((x) => x.cambio).length;
    }
    return { reportes: porP.size, total, top, directa };
  })();
  const listaVigilancia = el("div", { class: "vigilancia-cuerpo" });
  const resumenVigilancia = el("summary", {});
  const bloqueVigilancia = el("details", { class: "vigilancia-lista" }, resumenVigilancia, listaVigilancia);
  const contTabla = el("div", { class: "reporte-envoltura" });
  // El selector de modelo va junto al título «Resultado» y solo se muestra en el periodo proyectado.
  const tituloResultado = seccion("B", "Resultado");
  tituloResultado.append(el("div", { class: "control-titulo" }, fModelo.nodo));
  const irAPeriodo = (v) => { fPeriodo.control.value = v; estado.periodo = v; marcarPasos(); consultar(true); };
  const notaTabla = el("p", { class: "nota-linea" });
  const leyendaComparacion = el("div", { class: "leyenda leyenda-comparacion", hidden: true },
    el("span", { class: "item" }, el("span", { class: "comp-nota ok", text: "✓ acertó" }), "La proyección dio la misma categoría que el reporte real"),
    el("span", { class: "item" }, el("span", { class: "comp-nota error", text: "✗ proy. C-" }), "La proyección dio otra categoría (la indicada)"),
    el("span", { class: "item" }, el("span", { class: "comp-nota ausente", text: "tipo excluido" }), "La SBS dejó de incluir ese tipo de entidad (p. ej., cooperativas)"),
    el("span", { class: "item" }, el("span", { class: "comp-nota ausente", text: "sin esta clasif." }), "La entidad sigue, pero esa clasificadora ya no la califica (sin RET)"),
    el("span", { class: "item" }, el("span", { class: "comp-nota ausente", text: "entidad salió" }), "La entidad ya no aparece en el reporte real"),
    el("span", { class: "item" }, el("span", { class: "comp-nota nueva", text: "nueva" }), "En el reporte real, sin proyección (no estaba en el reporte base)"));
  panel.append(tituloResultado, resumen, bloqueVigilancia, notaTabla,
    contTabla,
    el("div", { class: "leyenda" },
      el("span", { class: "item" }, chipCalif("A", "sube"), "Sube respecto del periodo anterior"),
      el("span", { class: "item" }, chipCalif("B+", "baja"), "Baja respecto del periodo anterior"),
      el("span", { class: "item" }, chipCalif("A-", "mantiene"), "Se mantiene"),
      el("span", { class: "item" }, chipCalif("RET", "baja"), "Calificación retirada"),
      el("span", { class: "item" }, chipCalif("A", "mantiene", { class: "calif mantiene vigilancia" }), `En vigilancia: entre las ${N_VIGILANCIA} con mayor probabilidad de cambio (solo en la proyección)`),
      el("span", { class: "item" }, el("span", { class: "etiqueta-modelo", text: "BM" }), "Entidad con información del Boletín Informativo Mensual (apoyo a la calificación)")),
    leyendaComparacion);

  const esProyeccion = () => estado.periodo === PROY || estado.periodo === COMP;
  const apoyoDe = (p, ent) => ((APOYO.periodos[p] || {}).entidades || {})[ent] || null;

  const comparando = () => estado.periodo === COMP && REAL !== null;
  // Por qué una calificación proyectada no tiene resultado en el reporte real (no es un RET).
  const AUSENCIA = {
    tipo: { corto: "tipo excluido", largo: (f) => `El reporte real ya no incluye «${f.tipo}»: la SBS dejó de publicar este tipo de entidad.` },
    clasificadora: { corto: "sin esta clasif.", largo: (f) => `La entidad sigue en el reporte real, pero ${f.cla} ya no la califica (sin marca RET).` },
    entidad: { corto: "entidad salió", largo: (f) => `La entidad ya no aparece en el reporte real con ninguna clasificadora.` },
  };
  const notaAusencia = (f) => el("span", { class: "comp-nota ausente", text: AUSENCIA[f.ausencia || "entidad"].corto, title: AUSENCIA[f.ausencia || "entidad"].largo(f) });
  // Movimiento de la calificación real respecto del reporte base (el mismo criterio que la proyección).
  const movimientoReal = (cat, prev) => {
    if (cat === "RET") return "ret";
    const a = CATS.indexOf(cat), b = CATS.indexOf(prev);
    return a < 0 || b < 0 ? "mantiene" : a < b ? "sube" : a > b ? "baja" : "mantiene";
  };

  function filasDelPeriodo() {
    if (esProyeccion()) {
      const proy = PRON.filter((f) => f.modelo === estado.modelo).map((f) => ({
        p: OBJ, proy: true, tipo: f.tipo_entidad, ent: f.entidad, cla: f.clasificadora, cat: f.categoria_pronosticada,
        mov: f.movimiento_predicho, prev: f.categoria_previa, ref: f, real: null,
      }));
      if (!comparando()) return proy;
      // Cada calificación proyectada lleva la publicada en el reporte real; las del real sin proyección se agregan como «nuevas».
      const reales = new Map(HIST.filter((h) => h.p === OBJ).map((h) => [`${h.ent}|${h.cla}`, h]));
      const tiposReal = new Set([...reales.values()].map((h) => h.tipo)), entsReal = new Set([...reales.values()].map((h) => h.ent));
      for (const f of proy) {
        const h = reales.get(`${f.ent}|${f.cla}`);
        if (h) { f.real = { cat: h.cat, mov: movimientoReal(h.cat, f.prev) }; reales.delete(`${f.ent}|${f.cla}`); }
        else f.ausencia = !tiposReal.has(f.tipo) ? "tipo" : entsReal.has(f.ent) ? "clasificadora" : "entidad";
      }
      const nuevas = [...reales.values()].map((h) => {
        const prev = (histPorClave.get(`${h.ent}|${h.cla}|${G.reporte_previo}`) || {}).cat || null;
        const mov = prev ? movimientoReal(h.cat, prev) : "mantiene";
        return { p: OBJ, proy: false, nueva: true, tipo: h.tipo, ent: h.ent, cla: h.cla, cat: h.cat, mov, prev, ref: h, real: { cat: h.cat, mov } };
      });
      return proy.concat(nuevas);
    }
    return HIST.filter((h) => h.p === estado.periodo).map((h) => ({
      p: h.p, tipo: h.tipo, ent: h.ent, cla: h.cla, cat: h.cat, mov: h.mov,
      prev: (histPorClave.get(`${h.ent}|${h.cla}|${restarMeses(h.p, 6)}`) || {}).cat || null, ref: h,
    }));
  }

  function filas() {
    const q = normalizar(estado.texto.trim());
    const coincide = (f) => (estado.elegida ? f.ent === estado.elegida : !q || normalizar(f.ent).includes(q));
    let r = filasDelPeriodo().filter((f) => (!estado.tipo || f.tipo === estado.tipo) && coincide(f));
    if (estado.cla) { const ents = new Set(r.filter((f) => f.cla === estado.cla).map((f) => f.ent)); r = r.filter((f) => ents.has(f.ent)); }
    if (estado.soloCambios) {
      const ents = new Set(r.filter((f) => f.mov !== "mantiene" || (f.real && f.real.mov !== "mantiene")).map((f) => f.ent));
      r = r.filter((f) => ents.has(f.ent));
    }
    return r;
  }

  function mostrarSelectorModelo() {
    const visible = esProyeccion();
    const estaba = !fModelo.nodo.classList.contains("oculto");
    fModelo.nodo.classList.toggle("oculto", !visible);
    if (visible && !estaba && !MOV_REDUCIDO) {
      fModelo.nodo.classList.remove("aparece-filtro"); void fModelo.nodo.offsetWidth; fModelo.nodo.classList.add("aparece-filtro");
    }
  }

  function consultar(avisar) {
    TIP.ocultar();
    mostrarSelectorModelo();
    vigentes = filas();
    const porEntidad = new Map();
    for (const f of vigentes) {
      if (!porEntidad.has(f.ent)) porEntidad.set(f.ent, { tipo: f.tipo, celdas: {} });
      porEntidad.get(f.ent).celdas[f.cla] = f;
    }
    const alfa = (a, b) => normalizar(a).localeCompare(normalizar(b));
    const entidades = [...porEntidad.keys()].sort(alfa);
    const bancos = entidades.filter((e) => porEntidad.get(e).tipo === "Banco");
    const otras = entidades.filter((e) => porEntidad.get(e).tipo !== "Banco");

    // Resumen: primero los bancos.
    const cuenta = (lista) => {
      const fs = vigentes.filter((f) => lista.includes(f.ent));
      // RET se cuenta aparte: la SBS la marca con ↓, pero es una calificación retirada, no una bajada.
      return { n: fs.length, e: lista.length, sube: fs.filter((f) => f.mov === "sube").length,
        baja: fs.filter((f) => f.mov === "baja" && f.cat !== "RET").length, ret: fs.filter((f) => f.cat === "RET").length,
        esperados: fs.reduce((a, f) => a + (f.proy ? 1 - f.ref.p_mantiene : 0), 0) };
    };
    const cb = cuenta(bancos), co = cuenta(otras);
    const importado = IMPORTADOS.get(estado.periodo);
    const fuente = esProyeccion() ? `Proyección ${nombreModelo(estado.modelo)}`
      : importado ? `Reporte importado (${importado.archivo})` : "Clasificaciones publicadas";
    // Solo el nombre del grupo y las cifras: periodo y fuente ya los dice el selector (el detalle queda en el title).
    const asiento = (nombre, c) => el("div", { class: "asiento", title: `${etiquetaSBS(pDe(estado.periodo))} · ${c.e} entidades · ${fuente}` },
      el("div", { class: "grupo-nombre", text: nombre }),
      el("div", { class: "cifra" }, textoAnimado(`libro|${nombre}|n`, String(c.n)), el("small", { text: "clasificaciones" })),
      el("div", { class: "cifra sube" }, textoAnimado(`libro|${nombre}|s`, `▲ ${c.sube}`), el("small", { text: "suben" })),
      el("div", { class: "cifra baja" }, textoAnimado(`libro|${nombre}|b`, `▼ ${c.baja}`), el("small", { text: "bajan" })),
      esProyeccion() ? el("div", { class: "cifra esperados", title: "Suma de las probabilidades de cambio (1 − P(mantiene)) de cada calificación: cuántos cambios cabe esperar aunque el modelo prediga «mantiene» en casi todas" },
        textoAnimado(`libro|${nombre}|e`, `≈ ${fmt(c.esperados, 1)}`), el("small", { text: "cambios esperados" }))
        : el("div", { class: "cifra ret" }, textoAnimado(`libro|${nombre}|r`, `⚠ ${c.ret}`), el("small", { text: "retiradas" })));
    // En la comparación, el resumen evalúa la proyección contra el reporte real (solo calificaciones presentes en ambos).
    const cuentaComp = (lista) => {
      const fs = vigentes.filter((f) => lista.includes(f.ent));
      const ambos = fs.filter((f) => f.proy && f.real);
      const cambios = ambos.filter((f) => f.real.mov === "sube" || f.real.mov === "baja");
      return { e: lista.length, n: ambos.length, exacta: ambos.filter((f) => f.real.cat === f.cat).length,
        repetir: ambos.filter((f) => f.real.cat === f.prev).length, cambios: cambios.length,
        anticipados: cambios.filter((f) => f.mov === f.real.mov).length,
        falsas: ambos.filter((f) => f.mov !== "mantiene" && f.real.mov === "mantiene").length,
        ausentes: fs.filter((f) => f.proy && !f.real).length, nuevas: fs.filter((f) => f.nueva).length };
    };
    const asientoComp = (nombre, c) => el("div", { class: "asiento comp", title: `Proyección vs real ${etiquetaSBS(OBJ)} · ` +
        `${c.n} calificaciones en ambos · ${nombreModelo(estado.modelo)}` +
        (c.ausentes ? ` · ${c.ausentes} sin resultado en el reporte real` : "") + (c.nuevas ? ` · ${c.nuevas} ${c.nuevas === 1 ? "nueva" : "nuevas"}` : "") },
      el("div", { class: "grupo-nombre", text: nombre }),
      el("div", { class: "cifra", title: `${c.exacta} de ${c.n} con la misma categoría` },
        textoAnimado(`comp|${nombre}|a`, pct(c.exacta / c.n)), el("small", { text: "categoría acertada" })),
      el("div", { class: "cifra referencia", title: `Acierto de repetir la calificación de ${G.reporte_previo_nombre} (${c.repetir} de ${c.n}): la referencia mínima` },
        textoAnimado(`comp|${nombre}|r`, pct(c.repetir / c.n)), el("small", { text: `repetir ${G.reporte_previo_nombre.toLowerCase()}` })),
      el("div", { class: "cifra sube", title: "Calificaciones que subieron o bajaron en el reporte real, y cuántas tenían ese mismo movimiento en la proyección" },
        textoAnimado(`comp|${nombre}|c`, `${c.anticipados} de ${c.cambios}`), el("small", { text: "cambios anticipados" })),
      el("div", { class: "cifra baja", title: "La proyección marcaba un cambio y la calificación real se mantuvo" },
        textoAnimado(`comp|${nombre}|f`, String(c.falsas)), el("small", { text: "falsas alarmas" })));
    const asientoDe = (nombre, lista, c) => (comparando() ? asientoComp(nombre, cuentaComp(lista)) : asiento(nombre, c));
    const plegable = (nodo) => {
      const accion = el("span", { class: "otras-accion" });
      const caja = el("div", { class: "otras-plegable" });
      const pintarEstado = () => {
        caja.classList.toggle("abierto", otrasAbierto);
        boton.setAttribute("aria-expanded", String(otrasAbierto));
        accion.textContent = otrasAbierto ? "▾ Ocultar" : "▸ Ver resumen";
      };
      const boton = el("button", { type: "button", class: "otras-cabecera", title: `${co.e} entidades · ${co.n} clasificaciones`,
        onclick: () => { otrasAbierto = !otrasAbierto; pintarEstado(); } },
        el("span", { class: "grupo-nombre", text: "Otras entidades" }), accion);
      caja.append(boton, el("div", { class: "otras-cuerpo" }, el("div", {}, nodo)));
      pintarEstado();
      return caja;
    };
    const nodoOtras = co.e ? asientoDe("Otras entidades", otras, co) : null;
    resumen.replaceChildren(...[cb.e ? asientoDe("Bancos", bancos, cb) : null,
      nodoOtras && cb.e ? plegable(nodoOtras) : nodoOtras].filter(Boolean));
    leyendaComparacion.hidden = !comparando();
    vigilados = esProyeccion() ? enVigilancia() : new Map();
    pintarVigilancia();
    notaTabla.textContent = "" +
      (comparando() ? ` Cada celda es la calificación real; debajo, si la proyección acertó.`
        : esProyeccion() ? ` Parte de ${G.reporte_previo_nombre}: no anticipa retiros ni entidades nuevas.` : "");
    // Acceso directo a la comparación desde la proyección sola y desde el reporte real importado.
    if (REAL && (estado.periodo === PROY || estado.periodo === OBJ)) notaTabla.append(" ", el("button", { type: "button", class: "enlace fuerte",
      text: `Comparar la proyección con el reporte real (${REAL.archivo}) →`, onclick: () => irAPeriodo(COMP) }));
    // Encabezado de cada clasificadora: un clic deja solo las entidades que califica y resalta su columna; otro clic lo quita.
    const enFiltro = (c) => estado.cla === c;
    const cab = el("tr", {}, el("th", { class: "izq", text: "Tipo de entidad" }), el("th", { class: "izq", text: "Entidad" }),
      CLASIFICADORAS.map((c, j) => el("th", { "data-col": String(j), class: enFiltro(c) ? "col-filtro" : null },
        el("button", { type: "button", class: "cab-cla", "aria-pressed": String(enFiltro(c)),
          title: enFiltro(c) ? "Quitar el filtro y ver todas las entidades" : `Ver solo las entidades calificadas por ${c}`,
          onclick: () => { estado.cla = enFiltro(c) ? "" : c; consultar(true); } },
          c, enFiltro(c) ? el("span", { class: "quitar", "aria-hidden": "true", text: "✕" }) : null))));
    const cuerpo = el("tbody");
    // El tipo se escribe solo cuando cambia respecto de la fila anterior (no «Banco» en cada fila).
    const agregar = (lista) => {
      let tipoPrevio = null;
      for (const e of lista) {
        const info = porEntidad.get(e);
        const apoyo = apoyoDe(pDe(estado.periodo), e);
        const tr = el("tr", { "data-entidad": e }, el("td", { class: "tipo izq", text: info.tipo === tipoPrevio ? "" : info.tipo, title: info.tipo }),
          el("td", { class: "izq entidad" }, e, apoyo ? el("span", { class: "etiqueta-modelo", title: "Cuenta con información del Boletín Informativo Mensual (apoyo a la calificación)", text: "BM" }) : null));
        CLASIFICADORAS.forEach((c, j) => {
          const f = info.celdas[c];
          const claseCol = enFiltro(c) ? "col-filtro" : null;
          if (!f) { tr.append(el("td", { "data-col": String(j), class: claseCol })); return; }
          if (comparando()) { tr.append(el("td", { "data-col": String(j), class: claseCol }, celdaComparacion(f))); return; }
          const titulo = esProyeccion()
            ? `${e} — ${c}\nProyección ${f.cat} (anterior ${f.prev}) · P(baja) ${pct(f.ref.p_baja)} · P(mantiene) ${pct(f.ref.p_mantiene)} · P(sube) ${pct(f.ref.p_sube)}`
            : `${e} — ${c}\n${f.cat}${f.prev ? ` (anterior ${f.prev})` : ""}`;
          const vig = vigilados.get(`${e}|${c}`);
          const chip = chipCalif(f.cat, f.mov, { "aria-label": titulo + (vig ? `\nEn vigilancia: puesto ${vig.puesto} por probabilidad de cambio` : ""),
            onclick: () => abrirDetalle(f), onpointerenter: (e) => TIP.mostrar(contenidoTip(f), e), onpointermove: (e) => TIP.mover(e), onpointerleave: () => TIP.ocultar() });
          if (vig) chip.classList.add("vigilancia");
          tr.append(el("td", { "data-col": String(j), class: claseCol }, chip));
        });
        cuerpo.append(tr);
        tipoPrevio = info.tipo;
      }
    };
    const agrupar = !estado.tipo && bancos.length && otras.length;
    if (agrupar) cuerpo.append(el("tr", { class: "grupo" }, el("td", { colspan: String(2 + CLASIFICADORAS.length) }, "Bancos", el("span", { class: "cuenta", text: `${bancos.length} entidades` }))));
    agregar(bancos);
    if (agrupar) cuerpo.append(el("tr", { class: "grupo" }, el("td", { colspan: String(2 + CLASIFICADORAS.length) }, "Otras entidades del sistema financiero y de seguros", el("span", { class: "cuenta", text: `${otras.length} entidades` }))));
    agregar(otras);
    if (!entidades.length) cuerpo.append(el("tr", {}, el("td", { colspan: String(2 + CLASIFICADORAS.length), text: "No hay clasificaciones con los criterios seleccionados." })));
    const fechaReporte = pDe(estado.periodo);
    const mesReporte = { "03": "Marzo", "09": "Septiembre" }[fechaReporte.slice(5)] || fechaReporte.slice(5);
    const modoReporte = estado.periodo === PROY ? "Proyección" : estado.periodo === COMP ? "Proyección vs. real" : "Reporte semestral";
    const franjaPeriodo = el("tr", { class: "cab-periodo" }, el("th", { colspan: String(2 + CLASIFICADORAS.length) },
      el("div", { class: "periodo-tabla", "aria-live": "polite" },
        el("span", { class: "periodo-tabla-fecha", text: `${mesReporte} ${fechaReporte.slice(0, 4)}` }),
        el("span", { class: "periodo-tabla-modo", text: modoReporte }))));
    const tabla = el("table", { class: "reporte" }, el("thead", {}, franjaPeriodo, cab), cuerpo);
    contTabla.replaceChildren(tabla);
    instalarMira(tabla);
    aparecer(cuerpo.querySelectorAll("tr:not(.grupo)"));
    if (avisar) {
      const sube = cb.sube + co.sube, baja = cb.baja + co.baja, ret = cb.ret + co.ret;
      aviso(textoPeriodo(estado.periodo), `${estado.cla ? `Solo calificadas por ${corto(estado.cla)} · ` : ""}${vigentes.length} clasificaciones · ▲ ${sube} suben · ▼ ${baja} bajan${ret ? ` · ⚠ ${ret} retiradas` : ""}`, baja > sube ? "baja" : sube > baja ? "sube" : "");
    }
  }

  // Celda de la comparación: calificación real (con su movimiento) y, debajo, el resultado de la proyección.
  function celdaComparacion(f) {
    const vig = vigilados.get(`${f.ent}|${f.cla}`);
    const props = (texto) => ({ "aria-label": `${f.ent} — ${f.cla}\n${texto}`, onclick: () => abrirDetalle(f),
      onpointerenter: (e) => TIP.mostrar(contenidoTip(f), e), onpointermove: (e) => TIP.mover(e), onpointerleave: () => TIP.ocultar() });
    if (!f.real) {
      const chip = chipCalif(f.cat, f.mov, Object.assign(props(`Proyección ${f.cat}; ${AUSENCIA[f.ausencia || "entidad"].largo(f)}`), { class: "calif mantiene ausente" }));
      return el("div", { class: "comp" }, chip, notaAusencia(f));
    }
    const acierto = f.real.cat === f.cat;
    const chip = chipCalif(f.real.cat, f.real.mov, props(f.nueva ? `Real ${f.real.cat}; sin proyección`
      : `Real ${f.real.cat} · proyección ${f.cat} · ${acierto ? "acertó" : "no acertó"}`));
    if (vig) chip.classList.add("vigilancia");
    const estadoComparacion = f.nueva ? "nueva" : acierto ? "coincide" : "difiere";
    const marca = !f.nueva && acierto ? el("span", {
      class: "comp-check", text: "✓", role: "img", "aria-label": "La proyección coincide con el reporte real",
      title: "La proyección coincide con el reporte real" }) : null;
    const nota = f.nueva ? el("span", { class: "comp-meta", text: "Sin proyección" })
      : !acierto ? el("span", { class: "comp-prediccion", title: `Proyección: ${f.cat} · Real: ${f.real.cat}` },
          el("span", { text: "Proy." }), el("b", { text: f.cat })) : null;
    return el("div", { class: `comp comp-comparacion ${estadoComparacion}` },
      el("div", { class: "comp-principal" }, chip, marca), nota);
  }

  // Lista «En vigilancia» (solo en la proyección): respeta los filtros; el puesto es entre todas las calificaciones.
  function pintarVigilancia() {
    bloqueVigilancia.hidden = !esProyeccion();
    if (!esProyeccion()) return;
    const total = PRON.filter((x) => x.modelo === estado.modelo).length;
    const visibles = new Map(vigentes.map((f) => [`${f.ent}|${f.cla}`, f]));
    const lista = [...vigilados.entries()].filter(([k]) => visibles.has(k));
    resumenVigilancia.replaceChildren(...[el("span", { class: "punto-vigilancia", "aria-hidden": "true" }),
      el("strong", { text: `En vigilancia: las ${N_VIGILANCIA} calificaciones con mayor probabilidad de cambio` }),
      lista.length < vigilados.size ? el("span", { class: "cuenta", text: ` · ${lista.length} con los filtros actuales` }) : null].filter(Boolean));
    const masProbable = (r) => (r.p_sube >= r.p_baja ? ["▲ sube", r.p_sube, "sube"] : ["▼ baja", r.p_baja, "baja"]);
    listaVigilancia.replaceChildren(
      el("p", { class: "nota", text: `Ordenadas por P(cambio) = 1 − P(mantiene), entre las ${total} calificaciones proyectadas. En la validación histórica de XGBoost ` +
        `(${CAPTURA.reportes} reportes), las ${N_VIGILANCIA} calificaciones con mayor P(cambio) de cada reporte concentraron ${CAPTURA.top} de los ${CAPTURA.total} cambios reales ` +
        `(${pct(CAPTURA.top / CAPTURA.total, 0)}); la predicción directa del modelo, ${CAPTURA.directa} (${pct(CAPTURA.directa / CAPTURA.total, 0)}). ` +
        `Aun así, la mayoría de las calificaciones en vigilancia se mantiene: es una lista para revisar, no un pronóstico.` }),
      lista.length ? tablaDatos([{ t: "Puesto", num: true }, { t: "Entidad" }, { t: "Clasificadora" }, { t: G.reporte_previo_nombre }, { t: "Proyección" },
        { t: "Más probable" }, { t: "P(cambio)", num: true }, { t: "Modelos con cambio", num: true }, ...(comparando() ? [{ t: `Real ${etiquetaPeriodo(OBJ)}` }] : [])],
        lista.map(([k, v]) => {
          const f = visibles.get(k), [texto, p, clase] = masProbable(v.f);
          return [v.puesto, el("button", { type: "button", class: "enlace fuerte", text: f.ent, title: "Abrir la ficha", onclick: () => abrirDetalle(f) }),
            corto(f.cla), f.prev, chipCalif(f.cat, f.mov), el("span", { class: `tendencia ${clase}`, text: `${texto} (${pct(p, 0)})` }), pct(v.p, 0),
            `${v.f.modelos_que_predicen_cambio} de 4`, ...(comparando() ? [f.real ? chipCalif(f.real.cat, f.real.mov) : notaAusencia(f)] : [])];
        })) : el("p", { class: "nota", text: "Ninguna calificación en vigilancia con los filtros actuales." }));
  }

  // Llegada desde el historial de la pestaña 2: periodo elegido y la fila de la entidad resaltada en pantalla.
  ENLACES.mostrarReporte = (p, ent) => {
    ENLACES.reportePendiente = null;
    if (!periodos.includes(p)) return;
    fPeriodo.control.value = p; estado.periodo = p; marcarPasos();
    if (!ent) {
      // Solo el periodo: se respetan los filtros y la vista se ubica en «Resultado».
      consultar(true);
      requestAnimationFrame(() => scrollTo({ top: tituloResultado.getBoundingClientRect().top + scrollY - 64, behavior: MOV_REDUCIDO ? "auto" : "smooth" }));
      return;
    }
    if (!filas().some((f) => f.ent === ent)) {
      // Los filtros actuales la ocultan: se limpian para poder mostrarla.
      Object.assign(estado, { tipo: "", texto: "", elegida: null, cla: "", soloCambios: false });
      fTipo.control.value = ""; fEnt.control.value = ""; soloCambios.checked = false;
    }
    consultar(true);
    const fila = [...contTabla.querySelectorAll("tr[data-entidad]")].find((tr) => tr.dataset.entidad === ent);
    if (!fila) return;
    fila.classList.add("resaltada");
    requestAnimationFrame(() => fila.scrollIntoView({ block: "center", behavior: MOV_REDUCIDO ? "auto" : "smooth" }));
  };

  // Ficha flotante al pasar sobre una calificación
  function contenidoTip(f) {
    const nodos = [el("div", { class: "tip-kicker", text: `${corto(f.cla)} · ${etiquetaSBS(f.p)}` }), el("div", { class: "tip-titulo", text: f.ent }),
      el("div", { class: "tip-cambio" }, f.prev ? chipCalif(f.prev, "mantiene") : null, f.prev ? el("span", { class: "tip-flecha", text: "→" }) : null,
        chipCalif(f.cat, f.mov), el("span", { text: f.cat === "RET" ? "Calificación retirada" : f.mov === "sube" ? "Sube" : f.mov === "baja" ? "Baja" : "Se mantiene" }))];
    const bt = f.proy ? [null, null, null, null, f.ref.p_baja, f.ref.p_mantiene, f.ref.p_sube] : BT.get(`${f.p}|${f.ent}|${f.cla}`);
    if (bt) {
      if (!f.proy) nodos.push(el("div", { class: "tip-pie", text: "Proyección fuera de muestra de XGBoost:" }));
      nodos.push(miniBarra("Baja", bt[4], "var(--baja)"), miniBarra("Mantiene", bt[5], "var(--neutral-mark)"), miniBarra("Sube", bt[6], "var(--sube)"));
    }
    if (f.proy && f.real) nodos.push(el("div", { class: "tip-cambio tip-real" }, el("span", { class: "tip-pie", text: `Real ${etiquetaPeriodo(OBJ)}:` }),
      chipCalif(f.real.cat, f.real.mov), el("span", { text: f.real.cat === f.cat ? "✓ la proyección acertó" : `✗ la proyección daba ${f.cat}` })));
    if (f.proy && comparando() && !f.real) nodos.push(el("div", { class: "tip-pie", text: `Sin resultado en ${etiquetaPeriodo(OBJ)}: ${AUSENCIA[f.ausencia || "entidad"].largo(f)} No cuenta en los aciertos.` }));
    if (f.nueva) nodos.push(el("div", { class: "tip-pie", text: "Nueva en el reporte real: no tenía proyección." }));
    const vig = f.proy ? vigilados.get(`${f.ent}|${f.cla}`) : null;
    if (vig) nodos.push(el("div", { class: "tip-pie tip-vigilancia", text: `● En vigilancia: puesto ${vig.puesto} por probabilidad de cambio (${pct(vig.p, 0)})` }));
    nodos.push(el("div", { class: "tip-pie", text: "Clic para abrir la ficha completa" }));
    return nodos;
  }

  // ---- Detalle de una clasificación ----
  const dialogo = document.getElementById("detalle");
  function dato(et, va) { return el("div", {}, el("div", { class: "et", text: et }), el("div", { class: "va" }, va ?? "—")); }
  const grande = (cat, mov) => chipCalif(cat, mov, { class: `calif grande ${mov === "sube" || mov === "baja" ? mov : "mantiene"}` });
  let contadorBarras = 0;
  function barra(etq, v, color) {
    return el("div", { class: "prob" }, el("span", { text: etq }),
      el("div", { class: "pista" }, el("div", { class: "relleno", "data-ancho": `${Math.round(100 * v)}%`, style: `background:${color}` })),
      el("span", { class: "val" }, textoAnimado(`prob|${++contadorBarras}`, pct(v))));
  }
  // Gráfico del historial completo de la clasificación (entidad × clasificadora) dentro de la ficha. Las demás
  // clasificadoras de la entidad se dibujan tenues; al pulsar su nombre en la leyenda se resaltan (y viceversa).
  let graficoFicha = null;
  function historialFicha(f) {
    const serieDe = (c, ps) => ps.map((p) => histPorClave.get(`${f.ent}|${c}|${p}`) || null);
    // La proyección se dibuja solo con lo publicado hasta su reporte base (aunque luego se haya importado el real).
    const base = f.proy ? S.periodos.filter((p) => p <= G.reporte_previo) : S.periodos;
    const conDato = base.filter((p) => histPorClave.has(`${f.ent}|${f.cla}|${p}`));
    if (!conDato.length) return null;
    const pReales = base.slice(base.indexOf(conDato[0]));
    const ejeP = pReales.concat(f.proy ? [OBJ] : []);
    const xs = ejeP.map((p, i) => etiquetaPeriodo(p) + (i >= pReales.length ? " (proy.)" : "")), xr = xs.slice(0, pReales.length);
    // RET: sin nivel; se marca a la altura de la última categoría publicada por esa clasificadora.
    const retDe = (reales) => {
      let ultimo = null; const r = [];
      reales.forEach((h, i) => { if (h && h.niv !== null) ultimo = h.niv; else if (h && h.cat === "RET") r.push({ i, y: ultimo ?? 12 }); });
      return r;
    };
    const reales = serieDe(f.cla, pReales), ret = retDe(reales);
    const otras = CLASIFICADORAS.filter((c) => c !== f.cla).map((c) => ({ c, reales: serieDe(c, pReales) }))
      .filter((o) => o.reales.some(Boolean)).map((o) => Object.assign(o, { ret: retDe(o.reales) }));
    const proy = f.proy ? CATS.indexOf(f.cat) : -1;
    const nivelesDe = (rs, rt) => rs.filter((h) => h && h.niv !== null).map((h) => h.niv).concat(rt.map((r) => r.y));
    const niveles = nivelesDe(reales, ret).concat(proy >= 0 ? [proy] : [], ...otras.map((o) => nivelesDe(o.reales, o.ret)));
    const nMin = Math.max(0, Math.min(...niveles) - 1), nMax = Math.min(12, Math.max(...niveles) + 1);
    // El reporte de la ficha se destaca con un punto más grande y el tramo que llega a él más grueso.
    const iSel = f.proy ? ejeP.length - 1 : ejeP.indexOf(f.p);
    const AMPLIA = 1.7;
    const textoMov = (h) => (h ? h.cat + (h.mov === "sube" ? " ▲ sube" : h.mov === "baja" && h.cat !== "RET" ? " ▼ baja" : "") : "");
    const trazaRet = (t, rt, x, extra) => Object.assign({ type: "scatter", mode: "markers+text", x: rt.map((r) => x[r.i]), y: rt.map((r) => r.y),
      marker: { symbol: "triangle-up", size: 16, color: t.ret, line: { color: t.surface, width: 1.5 } }, text: rt.map(() => "!"),
      textposition: "middle center", textfont: { color: t.surface, size: 9 } }, extra);
    return (t, activas) => {
      const color = colorClasif(t, f.cla), laton = css("--laton");
      const marca = (h, col) => (h.mov === "sube" ? ["triangle-up", t.pos, 14] : h.mov === "baja" ? ["triangle-down", t.neg, 14] : ["circle", col, 7]);
      const data = [];
      // Otras clasificadoras: tenues, sin cursor y con el nombre en gris hasta que se pulsan en la leyenda.
      otras.forEach((o, j) => {
        const on = activas.has(o.c), col = colorClasif(t, o.c);
        // Desplazamiento leve (arriba/abajo alternado) para que no quede oculta bajo la línea principal si coinciden.
        const off = (j % 2 ? -1 : 1) * 0.1 * (Math.floor(j / 2) + 1);
        const m = o.reales.map((h) => (!h || h.niv === null ? ["circle", col, 0] : on ? marca(h, col) : ["circle", col, 4]));
        data.push(Object.assign({ type: "scatter", mode: "lines+markers", meta: o.c, legendrank: 10 + CLASIFICADORAS.indexOf(o.c),
          name: on ? corto(o.c) : `<span style="color:${t.muted}">${corto(o.c)}</span>`, x: xr, connectgaps: false,
          y: o.reales.map((h) => (h && h.niv !== null ? h.niv + off : null)), opacity: on ? 0.95 : 0.22, line: { shape: "hv", width: on ? 2.5 : 1.5, color: col, dash: trazoClasif(o.c) },
          marker: { symbol: m.map((v) => v[0]), color: m.map((v) => v[1]), size: m.map((v) => v[2]), line: { color: t.surface, width: 1 } } },
          on ? { customdata: o.reales.map(textoMov), hovertemplate: `${corto(o.c)} · %{x}: <b>%{customdata}</b><extra></extra>` } : { hoverinfo: "skip" }));
        if (on && o.ret.length) data.push(trazaRet(t, o.ret.map((r) => ({ i: r.i, y: r.y + off })), xr, { meta: o.c, showlegend: false,
          marker: { symbol: "triangle-up", size: 13, color: t.ret, line: { color: t.surface, width: 1.5 } },
          hovertemplate: `${corto(o.c)} · %{x}: <b>⚠ RET</b><extra></extra>` }));
      });
      // Tramo grueso desde el reporte anterior hasta el de la ficha (debajo de la línea, sin leyenda ni cursor).
      const antes = reales[iSel - 1], ahora = reales[iSel];
      const yAhora = ahora && ahora.niv !== null ? ahora.niv : (ret.find((r) => r.i === iSel) || {}).y;
      if (iSel > 0 && antes && antes.niv !== null && yAhora !== undefined) data.push({ type: "scatter", mode: "lines", showlegend: false,
        hoverinfo: "skip", x: [xr[iSel - 1], xr[iSel]], y: [antes.niv, yAhora], line: { shape: "hv", width: 7, color } });
      const vis = reales.map((h, i) => {
        const v = h && h.niv !== null ? marca(h, color) : ["circle", color, 0];
        return i === iSel ? [v[0], v[1], Math.max(v[2], 9) * AMPLIA] : v;
      });
      data.push({
        type: "scatter", mode: "lines+markers", name: corto(f.cla), meta: f.cla, legendrank: 1, x: xr, connectgaps: false,
        y: reales.map((h) => (h && h.niv !== null ? h.niv : null)), line: { shape: "hv", width: 3, color },
        marker: { symbol: vis.map((v) => v[0]), color: vis.map((v) => v[1]), size: vis.map((v) => v[2]), line: { color: t.surface, width: 1.5 } },
        customdata: reales.map(textoMov), hovertemplate: `${corto(f.cla)} · %{x}: <b>%{customdata}</b><extra></extra>`,
      });
      if (ret.length) data.push(trazaRet(t, ret, xr, { name: "RET (retirada)", legendrank: 2,
        marker: { symbol: "triangle-up", size: ret.map((r) => (r.i === iSel ? 16 * AMPLIA : 16)), color: t.ret, line: { color: t.surface, width: 1.5 } },
        textfont: { color: t.surface, size: ret.map((r) => (r.i === iSel ? 14 : 9)) },
        hovertemplate: `${corto(f.cla)} · %{x}: <b>⚠ RET</b> (calificación retirada)<extra></extra>` }));
      const previo = reales[reales.length - 1];
      if (proy >= 0 && previo && previo.niv !== null) data.push({ type: "scatter", mode: "lines+markers", name: `Proyección ${nombreModelo(estado.modelo)}`,
        legendrank: 3, x: xs.slice(-2), y: [previo.niv, proy], line: { shape: "hv", width: 5, dash: "dot", color: laton },
        marker: { symbol: ["circle", f.mov === "sube" ? "triangle-up" : f.mov === "baja" ? "triangle-down" : "circle"], size: [0, 14 * AMPLIA],
          color: [laton, f.mov === "sube" ? t.pos : f.mov === "baja" ? t.neg : laton], line: { color: t.surface, width: 1.5 } },
        customdata: ["", f.cat], hovertemplate: "%{x}: <b>%{customdata}</b> proyectada<extra></extra>" });
      return { data, layout: { height: 290, margin: { l: 44, r: 16, t: 30, b: 58 }, hovermode: "closest", showlegend: data.length > 1,
        // La fecha del reporte de la ficha también se destaca (dorada y en negrita).
        xaxis: { type: "category", categoryarray: xs, tickangle: -45, tickfont: { size: 10 }, tickmode: "array", tickvals: xs,
          ticktext: xs.map((x, i) => (i === iSel ? `<b><span style="color:${laton};font-size:12px">${x}</span></b>` : x)) },
        yaxis: { tickvals: CATS.map((_, i) => i), ticktext: CATS, range: [nMax + 0.5, nMin - 0.5] } } };
    };
  }

  function abrirDetalle(f) {
    if (graficoFicha) { Plotly.purge(graficoFicha); graficoFicha = null; }
    const cuerpo = el("div", { class: "cuerpo" });
    dialogo.replaceChildren(el("div", { class: "barra" },
      el("div", {}, el("div", { class: "kicker", text: `${f.proy ? "Ficha de proyección" : IMPORTADOS.has(f.p) ? "Ficha de clasificación publicada (importada)" : "Ficha de clasificación publicada"} · ${etiquetaSBS(f.p)}` }),
        el("h3", { text: f.ent }), el("div", { class: "nota", text: `${f.cla} · ${f.tipo}` })),
      el("button", { class: "cerrar", type: "button", "aria-label": "Cerrar", text: "×", onclick: () => cerrarFicha(dialogo) })), cuerpo);
    const anterior = etiquetaSBS(restarMeses(f.p, 6));
    cuerpo.append(el("div", { class: "fila-dato" },
      dato(f.proy ? "Clasificación proyectada" : "Clasificación publicada", grande(f.cat, f.mov)),
      dato(`Clasificación ${anterior}`, f.prev ? grande(f.prev, "mantiene") : null),
      dato("Movimiento", f.mov === "sube" ? "Sube" : f.mov === "baja" ? "Baja" : (f.prev ? "Se mantiene" : "Sin periodo anterior"))));
    if (f.proy && comparando()) cuerpo.append(el("div", { class: "fila-dato" },
      dato(`Publicada en el reporte real (${REAL.archivo})`, f.real ? grande(f.real.cat, f.real.mov) : AUSENCIA[f.ausencia || "entidad"].largo(f)),
      dato("Resultado de la proyección", !f.real ? "Sin comparación (no cuenta)" : f.real.cat === f.cat ? "✓ Acertó la categoría" : `✗ No acertó (proyectaba ${f.cat})`)));

    if (f.proy) {
      const r = f.ref;
      cuerpo.append(el("h4", { text: `Probabilidades estimadas — ${nombreModelo(estado.modelo)}` }),
        barra("Baja", r.p_baja, "var(--baja)"), barra("Mantiene", r.p_mantiene, "var(--neutral-mark)"), barra("Sube", r.p_sube, "var(--sube)"));
      const todos = PRON.filter((x) => x.entidad === f.ent && x.clasificadora === f.cla);
      cuerpo.append(el("h4", { text: "Proyección de los cuatro modelos" }), tablaDatos(
        [{ t: "Modelo" }, { t: "Clasificación" }, { t: "P(baja)", num: true }, { t: "P(mantiene)", num: true }, { t: "P(sube)", num: true }],
        todos.map((x) => [nombreModelo(x.modelo) + (x.modelo === G.modelo_seleccionado ? " ★" : ""),
          chipCalif(x.categoria_pronosticada, x.movimiento_predicho),
          pct(x.p_baja), pct(x.p_mantiene), pct(x.p_sube)])),
        el("p", { class: "nota", text: `${r.modelos_que_predicen_cambio} de los 4 modelos predicen un cambio para esta clasificación.` }));
      const loc = D.interpretabilidad.locales.find((l) => l.entidad === f.ent && l.clasificadora === f.cla);
      if (loc) {
        const top = b => b.factores.filter(x => x.aporte > 0).slice(0,3);
        const listaFactores = factores => factores.length ? el("div", {class:"ficha-factores-lista"},
          factores.map(x => el("div", {class:"ficha-factor"},
            el("span", {text:etiquetaVar(x.variable)}),
            el("b", {text:valorVariable(x.variable,x.valor)}))))
          : el("span", {class:"ficha-factor-vacio",text:"Ningún factor relevante"});
        const tablaFactores = el("table", {class:"datos ficha-factores-tabla"},
          el("thead", {},el("tr", {},el("th", {text:"Empujan hacia"}),el("th", {text:"Factor y valor observado"}))),
          el("tbody", {},
            el("tr", {},el("td", {class:"ficha-factor-direccion",text:"Una baja"}),el("td", {},listaFactores(top(loc.baja_vs_mantiene)))),
            el("tr", {},el("td", {class:"ficha-factor-direccion",text:"Una subida"}),el("td", {},listaFactores(top(loc.sube_vs_mantiene))))));
        cuerpo.append(el("h4", { text: "Por qué - factores principales según XGBoost (SHAP)" }),
          el("div", {class:"ficha-factores-contenedor"},tablaFactores),
          el("button", { class: "accion-explicacion", type: "button", "aria-label": "Ver explicación completa en Interpretabilidad",
            onclick: () => { cerrarFicha(dialogo); irAInterpretabilidad(f.ent, f.cla); } },
            el("span", { class: "accion-explicacion-textos" },
              el("strong", { text: "Ver explicación completa" }),
              el("small", { text: "Factores del modelo · Interpretabilidad" })),
            el("span", { class: "accion-explicacion-flecha", "aria-hidden": "true", text: "↗" })));
      }
    } else {
      const bt = BT.get(`${f.p}|${f.ent}|${f.cla}`);
      if (bt) {
        const movBt = ["baja", "mantiene", "sube"][bt[3]];
        const prevNiv = CATS.indexOf(f.prev);
        const catBt = prevNiv < 0 ? "—" : CATS[Math.max(0, Math.min(12, prevNiv + (movBt === "baja" ? 1 : movBt === "sube" ? -1 : 0)))];
        cuerpo.append(el("h4", { text: "Validación fuera de muestra (XGBoost entrenado solo con información previa)" }),
          el("div", { class: "fila-dato" }, dato("Proyección XGBoost", grande(catBt, movBt)), dato("Resultado", catBt === f.cat ? "Acertó" : "No acertó")),
          barra("Baja", bt[4], "var(--baja)"), barra("Mantiene", bt[5], "var(--neutral-mark)"), barra("Sube", bt[6], "var(--sube)"));
      }
    }
    const dibujoHist = historialFicha(f);
    const nodoHist = dibujoHist ? el("div", { class: "grafico-ficha" }) : null;
    if (nodoHist) cuerpo.append(el("h4", { text: "Historial de esta clasificación" }),
      el("p", { class: "nota", text: `${corto(f.cla)} para ${f.ent}. ▲ sube · ▼ baja · el punto grande es ${etiquetaSBS(f.p)}. ` +
        "Las demás clasificadoras de la entidad aparecen tenues: pulse su nombre en la leyenda para resaltarlas." }), nodoHist);
    const hist = S.periodos.filter((p) => p <= (f.proy ? G.reporte_previo : f.p)).slice(-6)
      .map((p) => histPorClave.get(`${f.ent}|${f.cla}|${p}`)).filter(Boolean);
    if (hist.length) cuerpo.append(el("h4", { text: "Historial reciente de esta clasificación" }), tablaDatos(
      [{ t: "Periodo" }, { t: "Clasificación" }], hist.map((h) => [etiquetaSBS(h.p), chipCalif(h.cat, h.mov)])));

    const apoyo = apoyoDe(f.p, f.ent);
    cuerpo.append(el("h4", { text: "Apoyo a la calificación: Boletín Informativo Mensual" }));
    if (apoyo) {
      // Hoja 3 «Indicadores Financieros por Empresa Bancaria» del boletín de corte, completa: mismas secciones, filas y
      // etiquetas que el Excel (la que se usa como referencia en la pestaña 3). ● = indicador usado por los modelos.
      const corte = APOYO.periodos[f.p].corte;
      const iCorte = B.periodos.indexOf(corte), H = B.hojas_indicadores[corte];
      const usadas = new Set(B.variables.filter((x) => x.variable_modelo).map((x) => x.codigo));
      const enMiles = (etq) => /S\/\.? ?Miles/i.test(etq);
      const valorEn = (cod, ent, i) => (i >= 0 ? serieB(cod, ent)[i] : null);
      // Como en el Excel, un 0 se muestra «-» (la SBS lo usa también para meses sin dato publicado).
      const cifra = (v, etq) => (v === null || v === undefined ? "—" : v === 0 ? "-" : fmt(v, enMiles(etq) ? 0 : 2));
      const variacion = (cod, etq) => {
        const ahora = valorEn(cod, f.ent, iCorte), antes = valorEn(cod, f.ent, iCorte - 6);
        if (ahora === null || ahora === undefined || antes === null || antes === undefined) return "—";
        if ((ahora === 0) !== (antes === 0)) return "—";      // uno de los dos meses sin dato publicado («-»)
        const d = ahora - antes;
        return (d > 0 ? "+" : "") + fmt(d, enMiles(etq) ? 0 : 2);
      };
      const punto = () => el("span", { class: "etiqueta-modelo", title: "Usado por los modelos", text: "●" });
      const tb = el("tbody");
      let seccionPrev = null;
      for (const [seccion, etiqueta, cod] of H.filas) {
        if (seccion !== seccionPrev) { tb.append(el("tr", { class: "seccion-hoja" }, el("td", { colspan: "4", text: seccion }))); seccionPrev = seccion; }
        tb.append(el("tr", {}, el("td", { class: "etq-hoja" }, etiqueta, usadas.has(cod) ? punto() : null),
          el("td", { class: "num" }, cifra(valorEn(cod, f.ent, iCorte), etiqueta)),
          el("td", { class: "num" }, cifra(valorEn(cod, B.sistema, iCorte), etiqueta)),
          el("td", { class: "num" }, variacion(cod, etiqueta))));
      }
      // La cuota de mercado no está en la hoja 3: sale del balance (hoja 1) y también la usan los modelos.
      tb.append(el("tr", { class: "seccion-hoja" }, el("td", { colspan: "4", text: "Del balance general (hoja 1)" })),
        el("tr", {}, el("td", { class: "etq-hoja" }, "Cuota de mercado (activo total / activo de la banca múltiple)", punto()),
          el("td", { class: "num" }, cifra(apoyo.cuota_mercado_activo, "")), el("td", { class: "num" }, "—"), el("td", { class: "num" }, "—")));
      cuerpo.append(el("p", { class: "nota", text: `Hoja 3 «Indicadores Financieros por Empresa Bancaria» del boletín de ${etiquetaPeriodo(corte)} (${H.archivo}), ` +
          `el último disponible antes del periodo; en porcentaje salvo indicación. Variación 6 meses = valor del mes menos el de 6 meses antes. ● = usado por los modelos.` }),
        el("div", { class: "hoja-excel" }, el("table", { class: "datos" },
          el("thead", {}, el("tr", {}, el("th", { text: "Indicador" }), el("th", { class: "num", text: f.ent }),
            el("th", { class: "num", text: B.sistema_etiqueta }), el("th", { class: "num", text: "Variación 6 meses" }))), tb)));
    } else {
      cuerpo.append(el("p", { class: "nota", text: f.tipo === "Banco"
        ? "Esta entidad no figura en el Boletín Informativo Mensual de la banca múltiple para este periodo; la proyección se basa en su historial de clasificaciones."
        : "El Boletín Informativo Mensual cubre solo la banca múltiple; esta entidad se proyecta con su historial de clasificaciones." }));
    }
    TIP.ocultar();
    abrirFicha(dialogo);
    if (nodoHist) {
      const activas = new Set();
      const pintar = (nuevo) => {
        const t = tema(), { data, layout } = dibujoHist(t, activas);
        return (nuevo ? Plotly.newPlot : Plotly.react)(nodoHist, data, layoutBase(t, layout), Object.assign({}, CONFIG, { displayModeBar: false }));
      };
      pintar(true).then(() => {
        // Clic en la leyenda: resalta o atenúa otra clasificadora en lugar de ocultarla (comportamiento por defecto).
        nodoHist.on("plotly_legendclick", (ev) => {
          const c = ev.data[ev.curveNumber].meta;
          if (c && c !== f.cla) { if (activas.has(c)) activas.delete(c); else activas.add(c); pintar(false); }
          return false;
        });
        nodoHist.on("plotly_legenddoubleclick", () => false);
      });
      graficoFicha = nodoHist;
    }
  }

  function exportar() {
    const cab = ["periodo", "tipo_entidad", "entidad", "clasificadora", "clasificacion", "clasificacion_anterior", "movimiento", "p_baja", "p_mantiene", "p_sube", ...(comparando() ? ["clasificacion_real"] : [])];
    const esc = (v) => `"${String(v ?? "").replace(/"/g, '""')}"`;
    const csv = [cab.join(","), ...vigentes.map((f) => [etiquetaSBS(f.p), f.tipo, f.ent, f.cla, f.cat, f.prev, f.mov,
      (f.ref || {}).p_baja, (f.ref || {}).p_mantiene, (f.ref || {}).p_sube, ...(comparando() ? [f.real ? f.real.cat : AUSENCIA[f.ausencia || "entidad"].corto] : [])].map(esc).join(","))].join("\n");
    const nombre = `clasificaciones_${pDe(estado.periodo)}${comparando() ? "_proyeccion_vs_real" : esProyeccion() ? "_proyeccion" : ""}.csv`;
    const a = el("a", { href: URL.createObjectURL(new Blob(["﻿" + csv], { type: "text/csv" })), download: nombre });
    document.body.append(a); a.click(); a.remove();
    aviso("CSV exportado", `${vigentes.length} filas · ${nombre}`);
  }

  consultar();
  if (ENLACES.reportePendiente) ENLACES.mostrarReporte(ENLACES.reportePendiente.periodo, ENLACES.reportePendiente.entidad);

  // Enlace directo a una clasificación: index.html?abrir=ENTIDAD|CLASIFICADORA
  const abrir = new URLSearchParams(location.search).get("abrir");
  if (abrir) {
    const [ent, cla] = abrir.split("|");
    const f = vigentes.find((x) => x.ent === ent && x.cla === cla);
    if (f) abrirDetalle(f);
  }
});
