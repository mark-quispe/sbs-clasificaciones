/* Pestaña 2 — Estadísticas históricas de los Reportes Semestrales. */

pestana("semestral", "Reportes semestrales", (panel) => {
  const S = D.semestral;
  const R = S.filas.map((f) => ({ p: f[0], tipo: S.tipos[f[1]], ent: S.entidades[f[2]], cla: S.clasificadoras[f[3]], cat: f[4], niv: f[5] }));
  const nivel = new Map(R.filter((r) => r.niv !== null).map((r) => [`${r.ent}|${r.cla}|${r.p}`, r.niv]));
  for (const r of R) {
    const prev = nivel.get(`${r.ent}|${r.cla}|${restarMeses(r.p, 6)}`);
    r.delta = r.niv !== null && prev !== undefined ? r.niv - prev : null;
    r.catPrev = prev !== undefined ? CATS[prev] : null;
  }
  const estado = { tipo: "", texto: "", elegida: null, ent: "BANCO DE CREDITO", vistaCla: "cantidad", brechaMin: 2, pAlerta: S.periodos[S.periodos.length - 1] };
  const tiposDe = new Map();
  for (const r of R) { if (!tiposDe.has(r.ent)) tiposDe.set(r.ent, new Set()); tiposDe.get(r.ent).add(r.tipo); }
  const alfa = (a, b) => normalizar(a).localeCompare(normalizar(b));

  // Los totales ya están en las cifras de abajo; la introducción solo avisa de lo importado.
  panel.append(el("h2", { text: "Reportes semestrales de clasificación" }));
  if (IMPORTADOS.size) panel.append(el("p", { class: "intro", text: `Incluye ${[...IMPORTADOS.values()].map((r) => `${etiquetaPeriodo(r.periodo)} (importado de ${r.archivo})`).join(", ")}.` }));

  const fTipo = selector("Tipo de entidad", [{ valor: "", texto: "Todos" }, ...S.tipos.map((t) => ({ valor: t, texto: t }))], "", (v) => { estado.tipo = v; actualizar(); });
  // Entidad: vacía lista todas las del tipo elegido; al escribir solo las que coinciden. Elegir una filtra los
  // gráficos a esa entidad y fija la trayectoria; con texto parcial se filtra a todas las que lo contienen.
  const opcionesEntidad = () => {
    const delFiltro = (e) => !estado.tipo || tiposDe.get(e).has(estado.tipo);
    const grupoDe = (e) => [...tiposDe.get(e)][0];
    const ordenGrupo = (a, b) => (a === b ? 0 : a === "Banco" ? -1 : b === "Banco" ? 1 : alfa(a, b));
    const propias = S.entidades.filter(delFiltro).sort((a, b) => (estado.tipo ? 0 : ordenGrupo(grupoDe(a), grupoDe(b))) || alfa(a, b))
      .map((e) => ({ valor: e, grupo: grupoDe(e) }));
    // Con texto escrito también se ofrecen las de otros tipos; elegirlas cambia el tipo a «Todos».
    const otras = estado.tipo && estado.texto.trim() ? S.entidades.filter((e) => !delFiltro(e)).sort(alfa)
      .map((e) => ({ valor: e, grupo: "Otros tipos de entidad", atenuada: true })) : [];
    return propias.concat(otras);
  };
  const alCambiarEntidad = (texto, elegida) => {
    estado.texto = texto; estado.elegida = elegida;
    if (elegida) {
      estado.ent = elegida;
      if (estado.tipo && !tiposDe.get(elegida).has(estado.tipo)) { estado.tipo = ""; fTipo.control.value = ""; }
    }
    actualizar();
  };
  const fEnt = buscador({ etiqueta: "Entidad", placeholder: "Escriba o elija una entidad", opciones: opcionesEntidad, onCambio: alCambiarEntidad });
  // Elige una entidad desde fuera del buscador (lista de RET) y lleva la vista a su historial.
  const verEntidad = (ent) => {
    fEnt.control.value = ent; alCambiarEntidad(ent, ent);
    requestAnimationFrame(() => scrollTo({ top: tarjetaTray.getBoundingClientRect().top + scrollY - 64, behavior: MOV_REDUCIDO ? "auto" : "smooth" }));
  };

  // Lista de calificaciones retiradas que se abre al pulsar «⚠ n» en el indicador «Retiradas».
  let popRet = null;
  const cerrarPopRet = () => {
    if (!popRet) return;
    popRet.nodo.remove(); popRet.kpi.classList.remove("con-pop"); popRet.boton.setAttribute("aria-expanded", "false");
    document.removeEventListener("pointerdown", popRet.fuera, true); document.removeEventListener("keydown", popRet.tecla, true);
    popRet = null;
  };
  const abrirPopRet = (kpiRet, boton, lista) => {
    const ultimaAntes = (r) => R.filter((q) => q.ent === r.ent && q.cla === r.cla && q.niv !== null && q.p < r.p).sort((a, b) => b.p.localeCompare(a.p))[0];
    const filas = lista.slice().sort((a, b) => b.p.localeCompare(a.p) || alfa(a.ent, b.ent)).map((r) => {
      const previa = ultimaAntes(r);
      return el("tr", {},
        el("td", {}, el("button", { type: "button", class: "enlace", text: etiquetaPeriodo(r.p), title: `Ver ${etiquetaPeriodo(r.p)} en la pestaña 1`,
          onclick: () => { cerrarPopRet(); irAReporte(r.p, r.ent); } })),
        el("td", {}, el("button", { type: "button", class: "enlace fuerte", text: r.ent, title: "Ver su historial en esta pestaña",
          onclick: () => { cerrarPopRet(); verEntidad(r.ent); } })),
        el("td", { text: corto(r.cla) }),
        el("td", { text: previa ? `${previa.cat} (${etiquetaPeriodo(previa.p)})` : "—" }));
    });
    const nodo = el("div", { class: "pop-ret", role: "dialog", "aria-label": "Calificaciones retiradas" },
      el("div", { class: "pop-cab" }, el("strong", { text: `⚠ ${lista.length} calificaciones retiradas (RET)` }),
        el("button", { type: "button", class: "cerrar", "aria-label": "Cerrar", text: "×", onclick: cerrarPopRet })),
      el("table", { class: "datos" }, el("thead", {}, el("tr", {}, ["Reporte", "Entidad", "Clasificadora", "Última categoría antes del retiro"].map((t) => el("th", { text: t })))),
        el("tbody", {}, filas)),
      el("p", { class: "nota", text: "Pulse la entidad para ver su historial aquí, o el reporte para abrirlo en la pestaña 1 con la fila resaltada." }));
    kpiRet.classList.add("con-pop"); kpiRet.append(nodo); boton.setAttribute("aria-expanded", "true");
    const fuera = (e) => { if (!nodo.contains(e.target) && !boton.contains(e.target)) cerrarPopRet(); };
    const tecla = (e) => { if (e.key === "Escape") { cerrarPopRet(); boton.focus(); } };
    document.addEventListener("pointerdown", fuera, true); document.addEventListener("keydown", tecla, true);
    popRet = { nodo, kpi: kpiRet, boton, fuera, tecla };
  };
  const avisoTexto = el("p", { class: "nota-linea oculto" });
  panel.append(el("div", { class: "filtros" }, fTipo.nodo, fEnt.nodo), avisoTexto);

  const kpis = el("div", { class: "kpis" });
  const tarjetaTray = tarjeta({ id: "s-trayectoria", titulo: "Historial de calificaciones de la entidad",
    nota: "Clic en una fecha para abrir ese reporte en la pestaña 1.", clase: "c12", altura: 470 });
  const NOTA_CLA = "⚠ n = retiradas. Class & Asociados deja de calificar en 2023; su cartera pasa a Moody's Local";
  // Las fechas del historial son enlaces: llevan a ese reporte en la pestaña 1 con la entidad resaltada.
  let fechasTray = [];
  eventosGrafico("s-trayectoria", { plotly_clickannotation: (ev) => { const f = fechasTray[ev.index]; if (f && f.activa) irAReporte(f.p, estado.ent); } });
  const tarjetaCla = tarjeta({ id: "s-clasificadoras", titulo: "Calificaciones publicadas por clasificadora", nota: NOTA_CLA, clase: "c7", altura: 520 });
  // Las fechas del gráfico de clasificadoras también llevan a ese reporte en la pestaña 1 (sin resaltar ninguna fila).
  let fechasCla = [];
  eventosGrafico("s-clasificadoras", { plotly_clickannotation: (ev) => { const p = fechasCla[ev.index]; if (p) irAReporte(p); } });
  // Conmutador «Cantidad | %»: barras con el número de calificaciones o con la participación de cada clasificadora.
  const opcionesVista = [["cantidad", "Cantidad"], ["pct", "%"]].map(([v, texto]) => el("button", { type: "button", text: texto,
    "aria-pressed": String(v === estado.vistaCla), onclick: () => {
      estado.vistaCla = v;
      for (const b of opcionesVista) b.setAttribute("aria-pressed", String(b === opcionesVista[v === "cantidad" ? 0 : 1]));
      actualizar();
    } }));
  const cabCla = tarjetaCla.querySelector("header");
  cabCla.append(el("div", { class: "acciones-tarjeta" }, el("div", { class: "conmutador", role: "group", "aria-label": "Vista" }, opcionesVista), cabCla.lastElementChild));
  // Calificaciones incompatibles: misma entidad y reporte, clasificadoras separadas por varios escalones de la escala.
  const tarjetaInc = tarjeta({ id: "s-incompatibles", titulo: "Calificaciones incompatibles entre clasificadoras", nota: "Misma entidad y reporte, calificaciones separadas por varios escalones", clase: "c6", altura: 360 });
  const opcionesBrecha = [2, 3].map((n) => el("button", { type: "button", text: `≥ ${n} escalones`, "aria-pressed": String(n === estado.brechaMin),
    onclick: () => { estado.brechaMin = n; opcionesBrecha.forEach((b, i) => b.setAttribute("aria-pressed", String([2, 3][i] === n))); actualizar(); } }));
  const cabInc = tarjetaInc.querySelector("header");
  cabInc.append(el("div", { class: "acciones-tarjeta" }, el("div", { class: "conmutador", role: "group", "aria-label": "Brecha mínima" }, opcionesBrecha), cabInc.lastElementChild));
  const listaInc = el("div", { class: "lista-incompatibles" });
  // Sello sobre el gráfico de una tarjeta («sin zonas de riesgo», «sin incompatibilidades»…).
  const selloEn = (card) => {
    const sello = el("div", { class: "sello", hidden: true, role: "status" });
    const grafico = card.querySelector(".grafico"), envoltura = el("div", { class: "envoltura-sello" });
    grafico.replaceWith(envoltura);
    envoltura.append(grafico, sello);
    return {
      ocultar: () => { sello.hidden = true; },
      mostrar: (nombre, texto, detalle) => {
        sello.replaceChildren(el("div", { class: "sello-nombre", text: nombre }), el("div", { class: "sello-texto", text: texto }),
          el("div", { class: "sello-detalle", text: detalle }));
        sello.hidden = false;
        sello.classList.remove("estampar"); void sello.offsetWidth; sello.classList.add("estampar");
      },
    };
  };
  const nombreFiltro = () => estado.elegida || (estado.texto.trim() ? `«${estado.texto.trim()}»` : estado.tipo || "Todas las entidades");
  const rangoReportes = `${etiquetaPeriodo(S.periodos[0])} – ${etiquetaPeriodo(S.periodos[S.periodos.length - 1])}`;
  const selloInc = selloEn(tarjetaInc);
  // Alerta de deterioro: entidades del último reporte cerca de (o en) la zona D–E de la escala.
  const tarjetaAlerta = tarjeta({ id: "s-alertas", titulo: "Entidades en vigilancia", nota: " ", clase: "c5", altura: 650, tabla: false });
  const selAlerta = desplegable(null, [], estado.pAlerta, (v) => { estado.pAlerta = v; actualizar(); },
    { ariaEtiqueta: "Reporte de la alerta", claseBoton: "selector-reporte" });
  const pasoAlerta = (d, simbolo, texto) => el("button", { type: "button", class: "paso", title: texto, "aria-label": texto, text: simbolo,
    onclick: () => { const i = rangoAlerta.indexOf(estado.pAlerta) + d; if (i >= 0 && i < rangoAlerta.length) { estado.pAlerta = rangoAlerta[i]; actualizar(); } } });
  const alertaArriba = pasoAlerta(1, "▲", "Reporte siguiente"), alertaAbajo = pasoAlerta(-1, "▼", "Reporte anterior");
  const selloAlerta = selloEn(tarjetaAlerta);
  // Reportes que ofrece el selector de la alerta: del primero al último en que figuran las entidades filtradas
  // (una entidad que dejó de figurar en 2024 no se puede consultar en 2026, como en su historial).
  let rangoAlerta = S.periodos;
  const cabAlerta = tarjetaAlerta.querySelector("header");
  tarjetaAlerta.classList.add("vigilancia-card", "vista-lista");
  const contadoresAlerta = el("div", { class: "vigilancia-contadores", "aria-live": "polite" });
  cabAlerta.append(contadoresAlerta);
  const explicacion = el("details", { class: "vigilancia-explicacion" },
    el("summary", { text: "Cómo interpretar esta vista" }),
    el("p", { text: "Una fila por entidad, ordenada por su peor calificación. Observación: C+; vigilancia: C; alerta: C−; crítico: D+ o peor. Los contadores cuentan calificaciones, no entidades. Las figuras distinguen clasificadoras; las flechas indican cambios respecto del reporte anterior. Clic en una entidad o punto para consultar su historial." }));
  explicacion.append(cabAlerta.querySelector(".nota"));
  tarjetaAlerta.append(explicacion);
  const listaAlerta = el("div", { class: "vigilancia-tabla" });
  tarjetaAlerta.querySelector(".envoltura-sello").before(listaAlerta);
  let vistaAlerta = "lista";
  const elegirVista = (v) => {
    vistaAlerta = v;
    tarjetaAlerta.classList.toggle("vista-lista", v === "lista");
    botonesVista.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.vista === v)));
    if (v === "grafico") requestAnimationFrame(() => dibujar("s-alertas"));
  };
  const botonesVista = ["lista", "grafico"].map(v => el("button", { type: "button", "data-vista": v,
    "aria-pressed": String(v === "lista"), text: v === "lista" ? "Lista" : "Gráfico", onclick: () => elegirVista(v) }));
  alertaAbajo.textContent = "‹"; alertaArriba.textContent = "›";
  const botonAmpliar = el("button", { type: "button", class: "boton secundario vigilancia-ampliar", text: "Ampliar" });
  const ampliado = el("dialog", { class: "vigilancia-modal", "aria-label": "Entidades en vigilancia ampliado" });
  document.body.append(ampliado);
  let ancla;
  // Plotly conserva el ancho anterior al mover su nodo a un diálogo.
  // Observar el contenedor y pasar su ancho explícito al render evita ese caché.
  let anchoVigilancia = 0;
  const observarVigilancia = new ResizeObserver(entradas => {
    const ancho = Math.round(entradas[0].contentRect.width);
    if (ancho > 0 && ancho !== anchoVigilancia) {
      anchoVigilancia = ancho;
      if (vistaAlerta === "grafico") requestAnimationFrame(() => dibujar("s-alertas"));
    }
  });
  observarVigilancia.observe(tarjetaAlerta.querySelector(".envoltura-sello"));
  botonAmpliar.addEventListener("click", () => {
    if (ampliado.open) { ampliado.close(); return; }
    ancla = document.createComment("vigilancia"); tarjetaAlerta.before(ancla);
    ampliado.append(tarjetaAlerta); ampliado.showModal(); botonAmpliar.textContent = "Cerrar";
    if (vistaAlerta === "grafico") requestAnimationFrame(() => dibujar("s-alertas"));
  });
  ampliado.addEventListener("close", () => {
    ancla.replaceWith(tarjetaAlerta); botonAmpliar.textContent = "Ampliar";
    if (vistaAlerta === "grafico") requestAnimationFrame(() => dibujar("s-alertas"));
    botonAmpliar.focus();
  });
  cabAlerta.after(el("div", { class: "vigilancia-toolbar" },
    el("div", { class: "vigilancia-periodo" }, alertaAbajo, selAlerta.nodo, alertaArriba),
    el("div", { class: "conmutador", role: "group", "aria-label": "Vista de vigilancia" }, botonesVista), botonAmpliar));
  eventosGrafico("s-alertas", { plotly_click: (ev) => { const pt = ev.points && ev.points[0]; if (pt && pt.customdata) verEntidad(pt.customdata[0]); } });
  const resumenCasos = el("summary", {text:"Ver detalle de los casos"});
  const detalleCasos = el("details", {class:"detalle-casos-compacto"}, resumenCasos, listaInc);
  tarjetaInc.append(detalleCasos);
  tarjetaInc.classList.add("estadistica-pareja");
  const tarjetaCat = tarjeta({ id: "s-categorias", titulo: "Distribución por categoría", nota: " ", clase: "c12", altura: 360 });
  const rej = el("div", { class: "rejilla" },
    tarjetaTray,
    tarjetaCla,
    tarjetaAlerta,
    tarjetaCat,
    tarjetaInc,
    tarjeta({ id: "s-movimientos", titulo: "Cambios por Semestre", nota: "Subidas hacia arriba; bajadas y retiros hacia abajo. Un retiro no implica una baja de calificación.", clase: "c6", altura: 360 }),

    tarjeta({ id: "s-aporte", titulo: "Quién aporta los cambios", nota: "Subidas, bajadas y retiros de cada reporte, apilados por tipo de entidad. Cada capa vale lo que mide su grosor, no la altura a la que llega.", clase: "c12", altura: 360 }),
  );
  panel.append(kpis, rej);
  document.getElementById("s-movimientos").closest(".tarjeta").classList.add("estadistica-pareja");

  // Botón ↺ en cada tarjeta (menos el historial, que siempre muestra una entidad): quita los filtros de la pestaña
  // (tipo de entidad «Todos» y entidad vacía). Los selectores propios de cada tarjeta se mantienen.
  const limpiarFiltros = () => {
    estado.tipo = ""; fTipo.control.value = "";
    estado.texto = ""; estado.elegida = null; fEnt.control.value = "";
    estado.pAlerta = S.periodos[S.periodos.length - 1];      // sin filtros, la alerta vuelve al último reporte
    actualizar();
  };
  const botonesReinicio = [...rej.querySelectorAll(".tarjeta")].filter((c) => c !== tarjetaTray).map((card) => {
    const cab = card.querySelector("header");
    let acciones = cab.querySelector(".acciones-tarjeta");
    if (!acciones) { acciones = el("div", { class: "acciones-tarjeta" }, cab.lastElementChild); cab.append(acciones); }
    const boton = el("button", { type: "button", class: "reiniciar", title: "Quitar filtros: tipo de entidad «Todos» y entidad vacía",
      "aria-label": "Quitar filtros de tipo de entidad y entidad", onclick: limpiarFiltros }, el("span", { class: "icono", "aria-hidden": "true", text: "↺" }));
    acciones.prepend(boton);
    return boton;
  });

  const coincide = (r) => (estado.elegida ? r.ent === estado.elegida : !estado.texto.trim() || normalizar(r.ent).includes(normalizar(estado.texto.trim())));
  function filtradas() {
    return R.filter((r) => (!estado.tipo || r.tipo === estado.tipo) && coincide(r));
  }

  // Franja inferior de las cifras: qué parte de los pares cambia en cada grupo (bancos y el resto), con los mismos filtros.
  // Las retiradas se cuentan sobre los mismos pares para que los tres segmentos compartan escala.
  function franjaCambio(F) {
    const grupos = estado.elegida || estado.tipo ? [[estado.elegida || estado.tipo, F]]
      : [["Bancos", F.filter((r) => r.tipo === "Banco")], ["Otras entidades", F.filter((r) => r.tipo !== "Banco")]];
    const filas = grupos.map(([nombre, lista]) => {
      const t = lista.filter((r) => r.delta !== null);
      const n = t.length;
      return { nombre, n, sube: t.filter((r) => r.delta < 0).length, baja: t.filter((r) => r.delta > 0).length,
        ret: lista.filter((r) => r.cat === "RET").length };
    }).filter((f) => f.n);
    if (!filas.length) return el("div", { class: "kpi-franja oculto" });
    const tasa = (f) => (f.sube + f.baja + f.ret) / f.n;
    const tope = Math.max(0.04, Math.ceil(Math.max(...filas.map(tasa)) * 100 / 4) * 4 / 100);
    const seg = (clase, k, f, nombre) => (k ? el("span", { class: `seg ${clase}`, style: `width:${(100 * k / f.n / tope).toFixed(2)}%`,
      title: `${f.nombre}: ${k} ${nombre} de ${fmt(f.n, 0)} pares (${pct(k / f.n)})` }) : null);
    return el("div", { class: "kpi-franja" },
      el("div", { class: "franja-titulo" }, "Cuánto cambia, por grupo", el("small", { text: `escala 0–${Math.round(tope * 100)} % de los pares` })),
      el("div", { class: "franja-filas" }, ...filas.map((f) => el("div", { class: "franja-fila" },
        el("span", { class: "franja-nombre", text: f.nombre, title: f.nombre }),
        el("div", { class: "franja-barra", role: "img", "aria-label": `${f.nombre}: ${f.sube} suben, ${f.baja} bajan, ${f.ret} retiradas de ${f.n} pares` },
          ...[seg("sube", f.sube, f, "suben"), seg("baja", f.baja, f, "bajan"), seg("ret", f.ret, f, "retiradas")].filter(Boolean)),
        el("span", { class: "franja-valor", text: `${pct(tasa(f))} cambia` })))));
  }

  function actualizar() {
    const F = filtradas();
    const periodos = S.periodos;
    // La trayectoria muestra la entidad elegida; si la actual queda fuera de los filtros, la primera que sí está.
    const entsF = [...new Set(F.map((r) => r.ent))].sort(alfa);
    if (entsF.length && !entsF.includes(estado.ent)) estado.ent = entsF[0];
    tarjetaTray.querySelector("h3").textContent = `Historial de calificaciones · ${estado.ent}`;
    const fueraTipo = estado.texto.trim() && !F.length ? [...new Set(R.filter((r) => coincide(r)).map((r) => `${r.ent} (${r.tipo})`))] : [];
    avisoTexto.textContent = !estado.texto.trim() || F.length ? ""
      : fueraTipo.length ? `«${estado.texto.trim()}» no aparece con estos filtros. Coincide con: ${fueraTipo.slice(0, 4).join(", ")}${fueraTipo.length > 4 ? "…" : ""}. Elija «Todos» en Tipo de entidad.`
      : `Ninguna entidad coincide con «${estado.texto.trim()}».`;
    avisoTexto.classList.toggle("oculto", !avisoTexto.textContent);
    const hayFiltro = Boolean(estado.tipo || estado.texto.trim());
    for (const b of botonesReinicio) b.disabled = !hayFiltro;
    const trans = F.filter((r) => r.delta !== null);
    const suben = trans.filter((r) => r.delta < 0).length, bajan = trans.filter((r) => r.delta > 0).length;
    const RETF = F.filter((r) => r.cat === "RET");
    const RETtot = R.filter((r) => r.cat === "RET" && coincide(r));
    const kpiRet = kpi("Retiradas", `⚠ ${fmt(RETF.length, 0)}`, `${new Set(RETF.map((r) => r.ent)).size} entidades` +
        (RETtot.length > RETF.length ? ` · ${RETtot.length} en todos los tipos` : "") + (RETF.length ? " · pulse ⚠ para verlas" : ""));
    kpis.replaceChildren(
      kpi("Calificaciones", fmt(F.length, 0), `${periodos.length} reportes`),
      kpi("Entidades", fmt(new Set(F.map((r) => r.ent)).size, 0), `${new Set(F.map((r) => r.cla)).size} clasificadoras`),
      kpi("Persistencia", trans.length ? pct(1 - (suben + bajan) / trans.length) : "—", "repiten la calificación anterior"),
      kpi("Subidas", fmt(suben, 0), trans.length ? pct(suben / trans.length) + " de los pares" : ""),
      kpi("Bajadas", fmt(bajan, 0), trans.length ? pct(bajan / trans.length) + " de los pares" : ""),
      kpiRet,
      franjaCambio(F),
    );
    // «⚠ n» pulsable (se agranda al pasar el mouse): abre la lista de esas calificaciones retiradas.
    cerrarPopRet();
    const vRet = kpiRet.querySelector(".valor");
    vRet.classList.add("ret");
    if (RETF.length) {
      const lista = RETF.slice();
      vRet.classList.add("pulsable");
      Object.entries({ role: "button", tabindex: "0", "aria-expanded": "false", title: "Ver las calificaciones retiradas" }).forEach(([k, v]) => vRet.setAttribute(k, v));
      const alternar = () => (popRet ? cerrarPopRet() : abrirPopRet(kpiRet, vRet, lista));
      vRet.addEventListener("click", alternar);
      vRet.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); alternar(); } });
    }
    const xs = periodos.map(etiquetaPeriodo);

    const conteo = (lista, clave) => { const m = new Map(); for (const r of lista) m.set(clave(r), (m.get(clave(r)) || 0) + 1); return m; };
    const retP = conteo(RETF, (r) => r.p);

    // Distribución por categoría: cuántas veces se publicó cada categoría (una por clasificadora en cada reporte),
    // apilada por clasificadora para ver quién la otorgó; el globo dice en cuántos reportes y entre qué fechas.
    const catsVis = [...CATS, "RET"];
    const etiquetaCat = (c) => (c === "RET" ? "⚠ RET" : c);
    const porCat = conteo(F, (r) => r.cat);
    const porCatCla = new Map();          // categoria|clasificadora -> { n, desde, hasta }
    for (const r of F) {
      const k = `${r.cat}|${r.cla}`, v = porCatCla.get(k) || { n: 0, desde: r.p, hasta: r.p };
      v.n += 1; if (r.p < v.desde) v.desde = r.p; if (r.p > v.hasta) v.hasta = r.p;
      porCatCla.set(k, v);
    }
    const clasCat = CLASIFICADORAS.filter((c) => catsVis.some((k) => porCatCla.has(`${k}|${c}`)));
    const repsF = [...new Set(F.map((r) => r.p))].sort();
    const tramo = repsF.length ? `${etiquetaPeriodo(repsF[0])} – ${etiquetaPeriodo(repsF[repsF.length - 1])}` : "";
    const cuantos = (n, uno, varios) => `${n} ${n === 1 ? uno : varios}`;
    // El título dice qué se está mirando: la entidad elegida, el texto buscado, el tipo de entidad o todas.
    tarjetaCat.querySelector("h3").textContent = `Distribución por categoría · ${nombreFiltro()}`;
    tarjetaCat.querySelector(".nota").textContent = !F.length ? "Sin calificaciones con estos filtros."
      : `${F.length} calificaciones en ${cuantos(repsF.length, "reporte", "reportes")} (${tramo}); arriba, el total de cada categoría.`;
    registrar("s-categorias", (t) => {
      // Colores categóricos: identifican clasificadoras, no niveles de riesgo.
      const oscuro = document.documentElement.dataset.theme === "dark";
      const paleta = oscuro
        ? ["#e6e6e6", "#e5b84b", "#4bbcab", "#dc869c", "#e59857", "#8d9d73"]
        : ["#50545a", "#9b740e", "#197e72", "#ac4565", "#b85e22", "#526c32"];
      const tramas = ["", "/", "x", ".", "-", "|"];
      const data = clasCat.map((c) => {
        const vals = catsVis.map((k) => porCatCla.get(`${k}|${c}`) || null);
        return { type: "bar", name: corto(c), x: catsVis.map(etiquetaCat), y: vals.map((v) => (v ? v.n : 0)),
          marker: { color: paleta[CLASIFICADORAS.indexOf(c) % paleta.length],
            line: { color: t.surface, width: 1.5 },
            pattern: { shape: tramas[CLASIFICADORAS.indexOf(c) % tramas.length], fillmode: "overlay", solidity: 0.12,
              size: 8, fgcolor: oscuro ? "rgba(0,0,0,.45)" : "rgba(255,255,255,.55)" } },
          customdata: vals.map((v) => (v ? [cuantos(v.n, "reporte", "reportes"), v.desde === v.hasta ? `en ${etiquetaPeriodo(v.desde)}`
            : `de ${etiquetaPeriodo(v.desde)} a ${etiquetaPeriodo(v.hasta)}`] : ["", ""])),
          hovertemplate: `<b>${corto(c)}</b> · %{x}<br><b>%{y}</b> calificaciones<br>%{customdata[0]} %{customdata[1]}<extra></extra>` };
      });
      // Total de cada categoría encima de la barra (ámbar con ⚠ en RET, que suele ser mínima).
      data.push({ type: "scatter", mode: "text", x: catsVis.map(etiquetaCat), y: catsVis.map((k) => porCat.get(k) || 0),
        text: catsVis.map((k) => (porCat.get(k) ? (k === "RET" ? `⚠ ${porCat.get(k)}` : String(porCat.get(k))) : "")),
        textposition: "top center", cliponaxis: false, showlegend: false, hoverinfo: "skip",
        textfont: { size: 13, color: catsVis.map((k) => (k === "RET" ? t.ret : t.ink)) } });
      return { data, layout: { barmode: "stack", showlegend: clasCat.length > 0, legend: { traceorder: "normal" }, xaxis: { type: "category" },
        yaxis: { title: { text: "Calificaciones" }, rangemode: "tozero" }, margin: { t: 40 } } };
    }, () => ({
      columnas: [{ t: "Categoría" }, ...clasCat.map((c) => ({ t: corto(c), num: true })), { t: "Total", num: true }],
      filas: catsVis.filter((k) => porCat.get(k)).map((k) => [etiquetaCat(k), ...clasCat.map((c) => (porCatCla.get(`${k}|${c}`) || {}).n || 0), porCat.get(k)]),
    }));

    // Subidas y bajadas
    const sub = conteo(trans.filter((r) => r.delta < 0), (r) => r.p), baj = conteo(trans.filter((r) => r.delta > 0), (r) => r.p);
    // Columnas divergentes: subidas hacia arriba; bajadas y retiradas hacia abajo, apiladas. El eje muestra valores absolutos.
    const arriba = Math.max(1, ...periodos.map((p) => sub.get(p) || 0));
    const abajo = Math.max(1, ...periodos.map((p) => (baj.get(p) || 0) + (retP.get(p) || 0)));
    const paso = Math.max(arriba, abajo) > 12 ? 5 : 2;
    const marcas = [];
    for (let v = -Math.ceil(abajo / paso) * paso; v <= Math.ceil(arriba / paso) * paso; v += paso) marcas.push(v);
    registrar("s-movimientos", (t) => ({
      data: [
        { type: "bar", name: "Suben", x: xs, y: periodos.map((p) => sub.get(p) || 0), marker: { color: t.pos }, hovertemplate: "%{x}<br><b>%{y}</b> suben<extra></extra>" },
        { type: "bar", name: "Bajan", x: xs, y: periodos.map((p) => -(baj.get(p) || 0)), customdata: periodos.map((p) => baj.get(p) || 0),
          marker: { color: t.neg }, hovertemplate: "%{x}<br><b>%{customdata}</b> bajan<extra></extra>" },
        { type: "bar", name: "RET · retiradas", x: xs, y: periodos.map((p) => -(retP.get(p) || 0)), customdata: periodos.map((p) => retP.get(p) || 0),
          marker: { color: document.documentElement.dataset.theme === "dark" ? "#e5b84b" : "#947015" }, hovertemplate: "%{x}<br><b>%{customdata}</b> calificaciones retiradas<extra></extra>" },
      ],
      layout: { barmode: "relative", bargap: 0.35, margin: { l: 55, r: 20, t: 45, b: 65 },
        yaxis: { title: { text: "▼ bajan · suben ▲" }, tickvals: marcas, ticktext: marcas.map((v) => String(Math.abs(v))),
          range: [marcas[0] - paso * 0.2, marcas[marcas.length - 1] + paso * 0.2], zeroline: true, zerolinewidth: 1.5 },
        xaxis: { type: "category", tickangle: 0, tickvals: xs.filter((_, i) => i % 6 === 0), automargin: true } },
    }), () => ({ columnas: [{ t: "Reporte" }, { t: "Suben", num: true }, { t: "Bajan", num: true }, { t: "RET · retiradas", num: true }],
      filas: periodos.map((p) => [etiquetaPeriodo(p), sub.get(p) || 0, baj.get(p) || 0, retP.get(p) || 0]) }));

    // Aporte por tipo de entidad: capas apiladas; la de más cambios abajo para que su grosor se lea contra el eje.
    // Color fijo por tipo (no por rango, para que no cambie al filtrar); los tipos menores van juntos en «Otros».
    const COLOR_TIPO = { "Banco": "#257de0", "Financiera": "#f47230", "Caja Municipal de Ahorro y Crédito": "#00b894",
      "Caja Rural de Ahorro y Crédito": "#f2a600", "Seguros": "#ee7fac" };
    const grupoTipo = (tp) => (COLOR_TIPO[tp] ? tp : "Otros");
    const colorTipo = (tp) => COLOR_TIPO[tp] || "#888780";
    const cambiaTipo = conteo(F.filter((r) => (r.delta !== null && r.delta !== 0) || r.cat === "RET"), (r) => `${r.p}|${grupoTipo(r.tipo)}`);
    const tiposAp = [...new Set(F.map((r) => grupoTipo(r.tipo)))]
      .map((tp) => [tp, periodos.reduce((a, p) => a + (cambiaTipo.get(`${p}|${tp}`) || 0), 0)])
      .filter(([, n]) => n).sort((x, y) => (x[0] === "Otros") - (y[0] === "Otros") || y[1] - x[1]).map(([tp]) => tp);
    registrar("s-aporte", () => ({
      data: tiposAp.map((tp) => {
        const y = periodos.map((p) => cambiaTipo.get(`${p}|${tp}`) || 0);
        return { type: "scatter", mode: "lines", name: tp, x: xs, y, stackgroup: "uno", line: { color: colorTipo(tp), width: 1.5 },
          fillcolor: conAlfa(colorTipo(tp), 0.35), hovertemplate: `${tp}: <b>%{y}</b><extra></extra>` };
      }),
      layout: { hovermode: "x unified", legend: { traceorder: "reversed" }, margin: { l: 55, r: 20, t: 45, b: 65 }, yaxis: { title: { text: "Calificaciones que cambian" }, rangemode: "tozero" },
        xaxis: { type: "category", tickangle: 0, tickvals: xs.filter((_, i) => i % 4 === 0), automargin: true } },
    }), () => ({ columnas: [{ t: "Reporte" }, ...tiposAp.map((tp) => ({ t: tp, num: true }))],
      filas: periodos.map((p) => [etiquetaPeriodo(p), ...tiposAp.map((tp) => cambiaTipo.get(`${p}|${tp}`) || 0)]) }));

    // Por clasificadora
    const porPC = conteo(F, (r) => `${r.p}|${r.cla}`);
    const retPC = conteo(F.filter((r) => r.cat === "RET"), (r) => `${r.p}|${r.cla}`);
    // RET que existen en el rango pero quedan fuera por el filtro de tipo de entidad (p. ej. con «Banco»).
    const retFuera = R.filter((r) => r.cat === "RET" && coincide(r) && estado.tipo && r.tipo !== estado.tipo);
    tarjetaCla.querySelector(".nota").textContent = NOTA_CLA + (retFuera.length
      ? `. ⚠ ${retFuera.length} RET fuera del filtro (${[...new Set(retFuera.map((r) => etiquetaPeriodo(r.p)))].join(", ")}): elija «Todos» en Tipo de entidad` : "");
    // Mini gráficos: una franja por clasificadora con el mismo eje de tiempo y la misma escala vertical.
    // En «%», cada punto es la participación de la clasificadora en las calificaciones del reporte.
    const totalP = new Map(periodos.map((p) => [p, CLASIFICADORAS.reduce((a, c) => a + (porPC.get(`${p}|${c}`) || 0), 0)]));
    const retTotP = new Map(periodos.map((p) => [p, CLASIFICADORAS.reduce((a, c) => a + (retPC.get(`${p}|${c}`) || 0), 0)]));
    const enPct = estado.vistaCla === "pct";
    const cuenta = (p, c) => porPC.get(`${p}|${c}`) || 0;
    const parte = (p, c) => (totalP.get(p) ? (100 * cuenta(p, c)) / totalP.get(p) : 0);
    const valor = (p, c) => (enPct ? parte(p, c) : cuenta(p, c));
    const clasVis = CLASIFICADORAS.filter((c) => periodos.some((p) => cuenta(p, c)));
    const tope = Math.max(1, ...clasVis.flatMap((c) => periodos.map((p) => valor(p, c))));
    const HUECO = 0.05, alto = (1 - HUECO * Math.max(0, clasVis.length - 1)) / Math.max(1, clasVis.length);
    const dominio = (i) => [1 - i * (alto + HUECO) - alto, 1 - i * (alto + HUECO)];
    const ejeY = (i) => (i ? `y${i + 1}` : "y");
    const ultimo = periodos[periodos.length - 1];
    const fmtValor = (v) => (enPct ? `${fmt(v, 0)}%` : fmt(v, 0));
    registrar("s-clasificadoras", (t) => {
      const layout = { hovermode: "x unified", hoversubplots: "axis", showlegend: false, margin: { l: 56, r: 20, t: 24, b: 70 },
        xaxis: Object.assign({ tickangle: -45, anchor: ejeY(clasVis.length - 1), showticklabels: false, ticks: "outside", ticklen: 4 }, SPIKE), annotations: [] };
      const data = [];
      clasVis.forEach((c, i) => {
        const color = colorClasif(t, c);
        layout[i ? `yaxis${i + 1}` : "yaxis"] = { domain: dominio(i), range: [0, tope * 1.18], tickvals: [0, Math.round(tope)],
          ticktext: ["0", fmtValor(Math.round(tope))], showgrid: true, zeroline: false };
        data.push({ type: "scatter", mode: "lines", name: corto(c), x: xs, y: periodos.map((p) => valor(p, c)), yaxis: ejeY(i),
          line: { color, width: 2.5, shape: "linear" }, fill: "tozeroy", fillcolor: conAlfa(color, 0.18),
          customdata: periodos.map((p) => [cuenta(p, c), parte(p, c)]),
          hovertemplate: `${corto(c)}: <b>%{customdata[0]}</b> (%{customdata[1]:.0f}%)<extra></extra>` });
        const conRet = periodos.filter((p) => retPC.get(`${p}|${c}`));
        if (conRet.length) data.push({ type: "scatter", mode: "markers+text", name: `⚠ RET ${corto(c)}`, yaxis: ejeY(i),
          x: conRet.map(etiquetaPeriodo), y: conRet.map((p) => valor(p, c)),
          marker: { symbol: "triangle-up", size: 12, color: t.ret, line: { color: t.surface, width: 1.5 } },
          text: conRet.map((p) => `⚠ ${retPC.get(`${p}|${c}`)}`), textposition: "top center", textfont: { color: t.ret, size: 11 }, cliponaxis: false,
          customdata: conRet.map((p) => retPC.get(`${p}|${c}`)), hovertemplate: `⚠ ${corto(c)}: <b>%{customdata}</b> RET<extra></extra>` });
        // Nombre de la clasificadora y su último valor sobre cada franja.
        layout.annotations.push({ xref: "paper", yref: "paper", x: 0, y: dominio(i)[1], xanchor: "left", yanchor: "bottom", showarrow: false,
          text: `<b>${corto(c)}</b>  ${fmtValor(valor(ultimo, c))} en ${etiquetaPeriodo(ultimo)}`,
          font: { size: 11.5, color: t.ink2 } });
      });
      // Fechas propias bajo el eje (anotaciones con clic); las etiquetas de cada franja no son enlaces.
      fechasCla = layout.annotations.map(() => null);
      for (const p of periodos) {
        fechasCla.push(p);
        layout.annotations.push({ x: etiquetaPeriodo(p), xref: "x", y: 0, yref: "paper", yshift: -8, xanchor: "right", yanchor: "top", textangle: -45,
          showarrow: false, text: etiquetaPeriodo(p), font: { size: 11, color: t.muted }, captureevents: true, hovertext: `Ver ${etiquetaPeriodo(p)} en la pestaña 1` });
      }
      return { data, layout };
    }, () => ({ columnas: [{ t: "Reporte" }, { t: "Total", num: true }, ...clasVis.flatMap((c) => [{ t: corto(c), num: true }, { t: `% ${corto(c)}`, num: true }]), { t: "⚠ RET", num: true }],
      filas: periodos.map((p) => [etiquetaPeriodo(p), totalP.get(p), ...clasVis.flatMap((c) => [cuenta(p, c),
        totalP.get(p) ? fmt(parte(p, c), 0) + "%" : "—"]), retTotP.get(p)]) }));

    // Historial de calificaciones de una entidad
    const E = R.filter((r) => r.ent === estado.ent);
    const clasE = CLASIFICADORAS.filter((c) => E.some((r) => r.cla === c));
    const nivelesE = E.filter((r) => r.niv !== null).map((r) => r.niv);
    const nMin = Math.max(0, Math.min(...nivelesE, 12) - 1), nMax = Math.min(12, Math.max(...nivelesE, 0) + 1);
    // Las calificaciones retiradas se marcan con un triángulo de alerta en el último nivel publicado por esa clasificadora.
    const retE = E.filter((r) => r.cat === "RET").map((r) => {
      const previas = R.filter((q) => q.ent === r.ent && q.cla === r.cla && q.niv !== null && q.p < r.p).sort((a, b) => b.p.localeCompare(a.p));
      return { p: r.p, cla: r.cla, y: previas.length ? previas[0].niv : nMax };
    });
    // Marca de cada punto: ▲ sube / ▼ baja respecto del reporte anterior de la misma clasificadora; punto pequeño si se mantiene.
    const movE = E.filter((r) => r.delta);
    // Fechas propias bajo el eje (anotaciones con clic) en lugar de las etiquetas del eje, que Plotly no deja pulsar.
    const iniE = S.periodos.indexOf(E.reduce((m, r) => (r.p < m ? r.p : m), S.periodos[S.periodos.length - 1]));
    const finE = S.periodos.indexOf(E.reduce((m, r) => (r.p > m ? r.p : m), S.periodos[0]));
    const conDato = new Set(E.map((r) => r.p));
    fechasTray = S.periodos.slice(iniE, finE + 1).map((p) => ({ p, activa: conDato.has(p) }));
    const marcaMov = (t, r, c) => (r.delta < 0 ? ["triangle-up", t.pos, 15] : r.delta > 0 ? ["triangle-down", t.neg, 15] : ["circle", colorClasif(t, c), 7]);
    registrar("s-trayectoria", (t) => ({
      data: clasE.map((c, j) => {
        // Un punto por reporte del tramo: sin calificación (o RET) queda en null y la línea se corta (connectgaps: false),
        // para no aparentar que la categoría se mantuvo en reportes donde esa clasificadora no calificó a la entidad.
        const porP = new Map(E.filter((r) => r.cla === c).map((r) => [r.p, r]));
        const serie = fechasTray.map((f) => { const r = porP.get(f.p); return r && r.niv !== null ? r : null; });
        // Desplazamiento vertical mínimo para que las clasificadoras con la misma categoría no se oculten entre sí.
        const off = (j - (clasE.length - 1) / 2) * 0.12;
        const marcas = serie.map((r) => (r ? marcaMov(t, r, c) : ["circle", colorClasif(t, c), 0]));
        return { type: "scatter", mode: "lines+markers", name: corto(c), line: { shape: "hv", width: 3, color: colorClasif(t, c), dash: trazoClasif(c) }, connectgaps: false,
          marker: { symbol: marcas.map((m) => m[0]), color: marcas.map((m) => m[1]), size: marcas.map((m) => m[2]), line: { color: t.surface, width: 1.5 } },
          x: fechasTray.map((f) => etiquetaPeriodo(f.p)), y: serie.map((r) => (r ? r.niv + off : null)),
          customdata: serie.map((r) => (r ? [r.cat, r.delta < 0 ? ` ▲ sube (antes ${r.catPrev})` : r.delta > 0 ? ` ▼ baja (antes ${r.catPrev})` : ""] : ["", ""])),
          hovertemplate: `${corto(c)}: <b>%{customdata[0]}</b>%{customdata[1]}<extra></extra>` };
      }).concat(
        // Entradas de leyenda para las marcas de movimiento (sin datos propios).
        movE.some((r) => r.delta < 0) ? [{ type: "scatter", mode: "markers", name: "Sube", x: [null], y: [null], hoverinfo: "skip",
          marker: { symbol: "triangle-up", size: 13, color: t.pos } }] : [],
        movE.some((r) => r.delta > 0) ? [{ type: "scatter", mode: "markers", name: "Baja", x: [null], y: [null], hoverinfo: "skip",
          marker: { symbol: "triangle-down", size: 13, color: t.neg } }] : [],
        retE.length ? [{
        type: "scatter", mode: "markers+text", name: "RET (retirada)", x: retE.map((r) => etiquetaPeriodo(r.p)), y: retE.map((r) => r.y),
        marker: { symbol: "triangle-up", size: 16, color: t.ret, line: { color: t.surface, width: 1.5 } },
        text: retE.map(() => "!"), textposition: "middle center", textfont: { color: t.surface, size: 9 },
        customdata: retE.map((r) => corto(r.cla)), hovertemplate: "%{customdata}: <b>⚠ RET</b> (calificación retirada)<extra></extra>",
      }] : []),
      layout: { hovermode: "x unified", margin: { l: 56, r: 20, t: 10, b: 70 },
        xaxis: Object.assign({ type: "category", categoryarray: xs, range: [iniE - 0.6, finE + 0.6], showticklabels: false, ticks: "outside", ticklen: 4 }, SPIKE),
        yaxis: { tickvals: CATS.map((_, i) => i), ticktext: CATS, range: [nMax + 0.5, nMin - 0.5], title: { text: "Categoría" } },
        annotations: fechasTray.map((f) => ({ x: etiquetaPeriodo(f.p), xref: "x", y: 0, yref: "paper", yshift: -8, xanchor: "right", yanchor: "top",
          textangle: -45, showarrow: false, text: etiquetaPeriodo(f.p), font: { size: 11, color: t.muted }, opacity: f.activa ? 1 : 0.45,
          captureevents: f.activa, hovertext: f.activa ? `Ver ${etiquetaPeriodo(f.p)} en la pestaña 1` : undefined })) },
    }), () => ({ columnas: [{ t: "Reporte" }, ...clasE.map((c) => ({ t: corto(c) }))],
      filas: [...new Set(E.map((r) => r.p))].sort().map((p) => [etiquetaPeriodo(p), ...clasE.map((c) => etiquetaCat((E.find((r) => r.p === p && r.cla === c) || {}).cat || ""))]) }));

    // Calificaciones incompatibles: para cada entidad y reporte con dos o más clasificadoras, la brecha es la distancia en
    // escalones (A+ … E, 13 niveles) entre la mejor y la peor calificación; RET no tiene nivel y no cuenta.
    const porEP = new Map();
    for (const r of F) if (r.niv !== null) { const k = `${r.p}|${r.ent}`; if (!porEP.has(k)) porEP.set(k, []); porEP.get(k).push(r); }
    const pares = [...porEP.values()].filter((g) => g.length >= 2).map((g) => {
      const niv = g.map((r) => r.niv), mejor = Math.min(...niv), peor = Math.max(...niv);
      return { p: g[0].p, ent: g[0].ent, tipo: g[0].tipo, filas: g, brecha: peor - mejor, mejor: CATS[mejor], peor: CATS[peor] };
    });
    const casos = pares.filter((c) => c.brecha >= estado.brechaMin).sort((a, b) => b.p.localeCompare(a.p) || b.brecha - a.brecha || alfa(a.ent, b.ent));
    const unEscalon = pares.filter((c) => c.brecha === 1).length;
    tarjetaInc.querySelector(".nota").textContent =
      `Misma entidad y reporte, ${estado.brechaMin} o más escalones de diferencia: ${casos.length} casos en ` +
      `${new Set(casos.map((c) => c.ent)).size} entidades (con 1 escalón, ${fmt(unEscalon, 0)}).`;
    resumenCasos.textContent = `Ver detalle · ${casos.length} casos`;
    const casosP = new Map(periodos.map((p) => [p, casos.filter((c) => c.p === p)]));
    const conVarias = new Map(periodos.map((p) => [p, pares.filter((c) => c.p === p).length]));
    registrar("s-incompatibles", (t) => ({
      data: [{ type: "bar", x: xs, y: periodos.map((p) => casosP.get(p).length), marker: { color: t.serie(1) },   // no es una bajada: tinta, no rojo
        customdata: periodos.map((p) => casosP.get(p).map((c) => `${c.ent}: ${c.mejor} ↔ ${c.peor}`).join("<br>") || "ninguna"),
        hovertemplate: "%{x}: <b>%{y}</b> entidades incompatibles<br>%{customdata}<extra></extra>" }],
      layout: { showlegend: false, bargap: 0.35, margin: { l: 45, r: 15, t: 40, b: 65 }, xaxis: { type: "category", nticks: 9, tickangle: -35 }, yaxis: { title: { text: "Entidades" }, rangemode: "tozero", dtick: 1 } },
    }), () => ({ columnas: [{ t: "Reporte" }, { t: "Entidades con 2+ clasificadoras", num: true }, { t: `Incompatibles (≥ ${estado.brechaMin})`, num: true }],
      filas: periodos.map((p) => [etiquetaPeriodo(p), conVarias.get(p), casosP.get(p).length]) }));
    // Lista de casos: la entidad abre su historial aquí; el reporte, la pestaña 1 con la fila resaltada.
    listaInc.replaceChildren(casos.length ? el("table", { class: "datos" },
      el("thead", {}, el("tr", {}, ["Reporte", "Entidad", "Tipo", "Calificaciones", "Brecha"].map((x) => el("th", { text: x })))),
      el("tbody", {}, casos.map((c) => el("tr", {},
        el("td", {}, el("button", { type: "button", class: "enlace", text: etiquetaPeriodo(c.p), title: `Ver ${etiquetaPeriodo(c.p)} en la pestaña 1`, onclick: () => irAReporte(c.p, c.ent) })),
        el("td", {}, el("button", { type: "button", class: "enlace fuerte", text: c.ent, title: "Ver su historial en esta pestaña", onclick: () => verEntidad(c.ent) })),
        el("td", { class: "tipo", text: c.tipo }),
        el("td", {}, el("div", { class: "cals" }, c.filas.slice().sort((a, b) => a.niv - b.niv).map((r) =>
          el("span", { class: "cal" }, corto(r.cla), chipCalif(r.cat, "mantiene"))))),
        el("td", { class: "brecha", text: `${c.mejor} ↔ ${c.peor} · ${c.brecha} escalones` })))))
      : F.length ? "" : el("p", { class: "nota", text: "No hay calificaciones con estos filtros." }));
    if (!casos.length && F.length) {
      const mayor = pares.length ? Math.max(...pares.map((c) => c.brecha)) : 0;
      if (!pares.length) selloInc.mostrar(nombreFiltro(), "Sin con quién comparar", "nunca tuvo dos clasificadoras en un mismo reporte");
      else selloInc.mostrar(nombreFiltro(), "Sin incompatibilidades", `ninguna brecha de ${estado.brechaMin} o más escalones (${rangoReportes}) · ` +
        (mayor === 0 ? "las clasificadoras siempre coincidieron" : `la mayor fue de ${mayor} ${mayor === 1 ? "escalón" : "escalones"}`));
    } else selloInc.ocultar();

    // Alerta de deterioro (reporte elegido). Niveles según la peor calificación de la entidad entre sus clasificadoras:
    //   crítico = D+ o peor · alerta = C- (un escalón antes de D) · vigilancia = C · observación = C+.
    // El respaldo histórico se calcula con todo el histórico (sin filtros): qué pasó con las que llegaron a esas zonas.
    const N_D = CATS.indexOf("D+"), N_CM = CATS.indexOf("C-"), N_C = CATS.indexOf("C"), N_CP = CATS.indexOf("C+");
    const conDatos = periodos.filter((p) => F.some((r) => r.p === p));
    rangoAlerta = conDatos.length ? periodos.slice(periodos.indexOf(conDatos[0]), periodos.indexOf(conDatos[conDatos.length - 1]) + 1) : periodos;
    // Si el reporte elegido queda fuera del rango de los filtros, se pasa al último en que figuran.
    if (!rangoAlerta.includes(estado.pAlerta)) estado.pAlerta = rangoAlerta[rangoAlerta.length - 1];
    const pUlt = periodos[periodos.length - 1], pSel = estado.pAlerta;
    const peorPor = new Map();          // entidad|reporte -> peor nivel
    for (const r of R) if (r.niv !== null) { const k = `${r.ent}|${r.p}`; peorPor.set(k, Math.max(peorPor.get(k) ?? -1, r.niv)); }
    const ultimoDe = new Map();
    for (const r of R) if (!ultimoDe.has(r.ent) || r.p > ultimoDe.get(r.ent)) ultimoDe.set(r.ent, r.p);
    const primeraVez = (umbral, exacto) => {
      const m = new Map();
      for (const [k, n] of peorPor) { const [e, p] = k.split("|"); if ((exacto ? n === umbral : n >= umbral) && (!m.has(e) || p < m.get(e))) m.set(e, p); }
      return m;
    };
    const llegaronD = primeraVez(N_D, false), pasaronCM = primeraVez(N_CM, true), pasaronC = primeraVez(N_C, true), pasaronCP = primeraVez(N_CP, true);
    const salieronD = [...llegaronD.keys()].filter((e) => ultimoDe.get(e) < pUlt).length;
    const luegoD = (pasaron) => [...pasaron].filter(([e, p]) => [...peorPor].some(([k, n]) => k.startsWith(e + "|") && k.split("|")[1] > p && n >= N_D)).length;
    const cmLuegoD = luegoD(pasaronCM), cLuegoD = luegoD(pasaronC), cpLuegoD = luegoD(pasaronCP);
    const NIVEL = { critico: "Crítico", alerta: "Alerta", vigilancia: "Vigilancia", observacion: "Observación" };
    const filasPorP = new Map(periodos.map((p) => [p, new Map()]));
    for (const r of F) { const m = filasPorP.get(r.p); if (!m.has(r.ent)) m.set(r.ent, []); m.get(r.ent).push(r); }
    const ordenNivel = { critico: 0, alerta: 1, vigilancia: 2, observacion: 3 };
    const alertasDe = (p) => {
      const lista = [];
      for (const [ent, filas] of filasPorP.get(p)) {
        const conNivel = filas.filter((r) => r.niv !== null);
        if (!conNivel.length) continue;
        const peor = Math.max(...conNivel.map((r) => r.niv));
        const nivel = peor >= N_D ? "critico" : peor === N_CM ? "alerta" : peor === N_C ? "vigilancia" : peor === N_CP ? "observacion" : null;
        const ret = filas.filter((r) => r.cat === "RET").map((r) => {
          const previa = R.filter((q) => q.ent === ent && q.cla === r.cla && q.niv !== null && q.p < r.p).sort((a, b) => b.p.localeCompare(a.p))[0];
          return { r, x: previa ? previa.niv : peor, antes: previa ? previa.cat : null };
        });
        if (nivel) lista.push({ ent, tipo: filas[0].tipo, filas: conNivel, ret, peor, nivel });
      }
      return lista.sort((a, b) => ordenNivel[a.nivel] - ordenNivel[b.nivel] || b.peor - a.peor || alfa(a.ent, b.ent));
    };
    const enAlerta = alertasDe(pSel);
    const puntosActuales = enAlerta.flatMap(a => a.filas);
    const nAlerta = puntosActuales.filter(r => r.niv === N_CM).length;
    const nCritico = puntosActuales.filter(r => r.niv >= N_D).length;
    contadoresAlerta.replaceChildren(
      el("span", { class: "estado-vigilancia alerta", text: `${nAlerta} en alerta` }),
      el("span", { class: "estado-vigilancia critico", text: `${nCritico} críticas` }));
    const cuerpoLista = el("tbody");
    for (const a of enAlerta) {
      const peores = a.filas.filter(r => r.niv === a.peor);
      const abrirEntidad = () => verEntidad(a.ent);
      cuerpoLista.append(el("tr", { class: `nivel-${a.nivel}` },
        el("td", {}, el("button", { type: "button", class: "vigilancia-entidad", onclick: abrirEntidad },
          el("span", { class: `estado-punto ${a.nivel}`, "aria-hidden": "true" }), a.ent)),
        el("td", {}, el("span", { class: `vigilancia-cal ${a.nivel}`, text: CATS[a.peor] }),
          el("small", { class: "nivel-texto", text: NIVEL[a.nivel] })),
        el("td", {}, peores.map(r => el("div", { class: "vigilancia-clasificadora" }, corto(r.cla),
          el("span", { class: r.delta > 0 ? "mov-baja" : r.delta < 0 ? "mov-sube" : "mov-estable",
            text: r.delta > 0 ? ` ↓ antes ${r.catPrev}` : r.delta < 0 ? ` ↑ antes ${r.catPrev}` : " · sin cambio" })))),
        el("td", {}, el("button", { type: "button", class: "boton discreto", text: "Ver historial →", onclick: abrirEntidad }))));
    }
    listaAlerta.replaceChildren(enAlerta.length ? el("table", { class: "datos vigilancia-listado" },
      el("thead", {}, el("tr", {}, ["Entidad", "Peor calificación", "Clasificadora y cambio", "Detalle"].map(t => el("th", { text: t })))), cuerpoLista)
      : el("p", { class: "vigilancia-vacio", role: "status", text: `Sin entidades entre C+ y E en ${etiquetaPeriodo(pSel)} con estos filtros.` }));
    const alturaAlerta = Math.max(400, enAlerta.length * 25 + 145);
    GRAFICOS.get("s-alertas").altura = alturaAlerta;
    document.getElementById("s-alertas").style.height = `${alturaAlerta}px`;

    // Selector de reporte (el más reciente arriba). Cuenta calificaciones (puntos del gráfico), no entidades, y solo las de
    // las zonas Alerta (C-) y Crítico (D+ o peor); Observación y Vigilancia no suman. Las retiradas (RET) tampoco.
    const porP = new Map(rangoAlerta.map((p) => [p, p === pSel ? enAlerta : alertasDe(p)]));
    const nPorP = new Map([...porP].map(([p, l]) => [p, l.length]));
    const etiquetaZona = (n, clase, texto) => (n ? el("span", { class: `etiqueta-zona ${clase}`, text: `${n} ${texto}` }) : null);
    selAlerta.control.opciones(rangoAlerta.slice().reverse().map((p) => {
      const puntos = porP.get(p).flatMap((a) => a.filas.map((r) => r.niv));
      const alerta = puntos.filter((n) => n === N_CM).length, critico = puntos.filter((n) => n >= N_D).length;
      return { valor: p, texto: etiquetaPeriodo(p), contenido: () => [el("span", { class: "fecha-reporte", text: etiquetaPeriodo(p) }),
        etiquetaZona(alerta, "alerta", "alerta"), etiquetaZona(critico, "critico", "crítico"),
        alerta || critico ? null : el("span", { class: "etiqueta-zona ninguna", text: "sin alertas" })] };
    }));
    // Sello «sin zonas de riesgo» cuando nadie del filtro está en alerta en el reporte elegido.
    const reportesConRiesgo = rangoAlerta.filter((p) => nPorP.get(p) > 0).length;
    if (!enAlerta.length && F.some((r) => r.p === pSel)) {
      const nunca = reportesConRiesgo === 0;
      selloAlerta.mostrar(nombreFiltro(), nunca ? "Sin zonas de riesgo" : `Sin riesgo en ${etiquetaPeriodo(pSel)}`, nunca
        ? `en ningún reporte (${etiquetaPeriodo(rangoAlerta[0])} – ${etiquetaPeriodo(rangoAlerta[rangoAlerta.length - 1])})`
        : `estuvo en zona de riesgo en ${reportesConRiesgo} ${reportesConRiesgo === 1 ? "reporte" : "reportes"}: búsquelos en la lista`);
    } else selloAlerta.ocultar();
    selAlerta.control.value = pSel;
    alertaArriba.disabled = pSel === rangoAlerta[rangoAlerta.length - 1];
    alertaAbajo.disabled = pSel === rangoAlerta[0];
    // En un reporte pasado: qué pasó después con cada entidad (si dejó de figurar en los reportes o sigue).
    // Situación actual (último reporte disponible) de la misma clasificadora, para ver si la alerta anticipó una salida.
    const actualPor = new Map(R.filter((r) => r.p === pUlt).map((r) => [`${r.ent}|${r.cla}`, r.cat]));
    const despues = (ent, cla) => {
      if (pSel === pUlt) return "";
      const cab = `<br><b>Actualidad, ${etiquetaPeriodo(pUlt)}:</b> `;
      if (ultimoDe.get(ent) < pUlt) return `${cab}ya no figura en los reportes (último: ${etiquetaPeriodo(ultimoDe.get(ent))})`;
      const cat = actualPor.get(`${ent}|${cla}`);
      return cab + (cat ? (cat === "RET" ? "⚠ RET" : cat) : `sin calificación de ${corto(cla)}`);
    };
    tarjetaAlerta.querySelector(".nota").textContent =
      `${etiquetaPeriodo(pSel)}, peor calificación de cada entidad. Luego cayeron a D o E: desde C+ ${cpLuegoD} de ${pasaronCP.size}, ` +
      `desde C ${cLuegoD} de ${pasaronC.size}, desde C- ${cmLuegoD} de ${pasaronCM.size}. Desde D+ o peor, ${salieronD} de ${llegaronD.size} dejaron de figurar.`;
    const filasY = enAlerta.map((a) => a.ent);
    // El eje empieza en C+ (primera zona): las calificaciones mejores de otras clasificadoras no se dibujan.
    const xMin = N_CP;
    // Eje vertical numérico (una fila por entidad) para separar levemente las clasificadoras que coinciden en categoría.
    const desplaz = new Map();
    for (const a of enAlerta) {
      const mismas = new Map();
      for (const r of a.filas) { if (!mismas.has(r.niv)) mismas.set(r.niv, []); mismas.get(r.niv).push(r); }
      for (const q of a.ret) { if (!mismas.has(q.x)) mismas.set(q.x, []); mismas.get(q.x).push(q); }
      for (const g of mismas.values()) g.forEach((r, k) => desplaz.set(r, (k - (g.length - 1) / 2) * 0.24));
    }
    registrar("s-alertas", (t) => {
      const data = [];
      // Tramo de la mejor a la peor calificación de cada entidad (se ve cuánto discrepan).
      enAlerta.forEach((a, i) => {
        const niv = a.filas.map((r) => r.niv);
        data.push({ type: "scatter", mode: "lines", x: [Math.max(xMin, Math.min(...niv)), Math.max(...niv)], y: [i, i], showlegend: false, hoverinfo: "skip",
          line: { color: t.axis, width: 1.5 } });
      });
      for (const c of CLASIFICADORAS) {
        const pts = enAlerta.flatMap((a, i) => a.filas.filter((r) => r.cla === c && r.niv >= xMin).map((r) => ({ a, r, i })));
        if (!pts.length) continue;
        data.push({ type: "scatter", mode: "markers+text", name: corto(c), legendgroup: c, showlegend: false,
          x: pts.map((p) => p.r.niv), y: pts.map((p) => p.i + desplaz.get(p.r)),
          marker: { size: 15, color: colorClasif(t, c), line: { color: t.surface, width: 1.5 }, symbol: ["circle", "square", "diamond", "triangle-up", "hexagon", "cross"][CLASIFICADORAS.indexOf(c) % 6] },
          texttemplate: pts.map((p) => (p.r.delta > 0 ? "▼" : p.r.delta < 0 ? "▲" : "")), textposition: "middle right", cliponaxis: false,
          textfont: { size: 12, color: pts.map((p) => (p.r.delta > 0 ? t.neg : t.pos)) },
          customdata: pts.map((p) => [p.a.ent, NIVEL[p.a.nivel], p.r.delta > 0 ? ` ▼ bajó (antes ${p.r.catPrev})` : p.r.delta < 0 ? ` ▲ subió (antes ${p.r.catPrev})` : "",
            despues(p.a.ent, c)]),
          text: pts.map((p) => p.r.cat),
          hovertemplate: `<b>%{customdata[0]}</b> · %{customdata[1]}<br>${corto(c)}: <b>%{text}</b>%{customdata[2]}%{customdata[3]}<extra></extra>` });
        // Entrada de leyenda con el símbolo base (las marcas pueden ser ▲/▼ según el movimiento).
        data.push({ type: "scatter", mode: "markers", name: corto(c), legendgroup: c, x: [null], y: [null], hoverinfo: "skip",
          marker: { size: 11, color: colorClasif(t, c), symbol: ["circle", "square", "diamond", "triangle-up", "hexagon", "cross"][CLASIFICADORAS.indexOf(c) % 6] } });
      }
      // Calificaciones retiradas (RET): ⚠ ámbar con «!», como en los historiales.
      const retPts = enAlerta.flatMap((a, i) => a.ret.filter((q) => q.x >= xMin).map((q) => ({ a, q, i })));
      if (retPts.length) data.push({ type: "scatter", mode: "markers+text", name: "RET (retirada)",
        x: retPts.map((p) => p.q.x), y: retPts.map((p) => p.i + desplaz.get(p.q)),
        marker: { symbol: "triangle-up", size: 18, color: t.ret, line: { color: t.surface, width: 1.5 } },
        text: retPts.map(() => "!"), textposition: "middle center", textfont: { color: t.surface, size: 10 },
        customdata: retPts.map((p) => [p.a.ent, NIVEL[p.a.nivel], corto(p.q.r.cla), p.q.antes ? `; antes ${p.q.antes}` : "", despues(p.a.ent, p.q.r.cla)]),
        hovertemplate: "<b>%{customdata[0]}</b> · %{customdata[1]}<br>%{customdata[2]}: <b>⚠ RET</b> (calificación retirada%{customdata[3]})%{customdata[4]}<extra></extra>" });
      if (enAlerta.some((a) => a.filas.some((r) => r.delta > 0))) data.push({ type: "scatter", mode: "markers", name: "bajó en el reporte",
        x: [null], y: [null], hoverinfo: "skip", marker: { size: 10, color: t.neg, symbol: "triangle-down" } });
      if (enAlerta.some((a) => a.filas.some((r) => r.delta < 0))) data.push({ type: "scatter", mode: "markers", name: "subió en el reporte",
        x: [null], y: [null], hoverinfo: "skip", marker: { size: 10, color: t.pos, symbol: "triangle-up" } });
      // Rótulos de zona sobre el gráfico; «VIGILANCIA» va una línea más arriba para no pisarse con «OBSERVACIÓN» ni «ALERTA».
      const zona = (x0, x1, color, texto, yshift = 0) => [{ type: "rect", xref: "x", x0, x1, yref: "paper", y0: 0, y1: 1, fillcolor: color, line: { width: 0 }, layer: "below" },
        { text: texto, xref: "x", x: (x0 + x1) / 2, yref: "paper", y: 1, yanchor: "bottom", yshift: yshift + 30, showarrow: false, font: { size: 10.5, color: t.muted } }];
      const zonas = [zona(N_CP - 0.5, N_CP + 0.5, conAlfa(t.muted, 0.025), "Obs."), zona(N_C - 0.5, N_C + 0.5, conAlfa(t.muted, 0.04), "Vig.", 0), zona(N_CM - 0.5, N_CM + 0.5, conAlfa(t.ret, 0.08), "Alerta"),
        zona(N_D - 0.5, 12.5, conAlfa(t.neg, 0.065), "Crítico")];
      const anchoDisponible = Math.max(300, Math.floor(document.getElementById("s-alertas").getBoundingClientRect().width));
      const esAmpliado = tarjetaAlerta.closest("dialog") !== null;
      const layout = {
        autosize: true, width: anchoDisponible,
        // Margen fijo para los nombres y sin animación: al pasar de reporte en reporte el gráfico no cambia de tamaño
        // (con margen automático, las franjas se redibujaban antes que el eje y quedaban descuadradas).
        hovermode: "closest", margin: { l: esAmpliado ? 195 : 154, r: 18, t: 62, b: 105, autoexpand: false }, transition: { duration: 0 },
        legend: { orientation: "h", x: 0, y: -0.06, yanchor: "top", font: { size: 11 }, entrywidth: 130, entrywidthmode: "pixels" },
        shapes: zonas.map((z) => z[0]), annotations: zonas.map((z) => z[1]),
        xaxis: { side: "top", tickfont: { size: 13 }, range: [xMin - 0.5, 12.6], tickvals: CATS.map((_, i) => i), ticktext: CATS, showgrid: false, zeroline: false },
        yaxis: { tickvals: filasY.map((_, i) => i), ticktext: filasY, automargin: false, showgrid: true, zeroline: false, tickfont: { size: esAmpliado ? 12 : 10.5 },
          range: [Math.max(filasY.length, 1) - 0.5 + Math.max(0, (4 - filasY.length) / 2), -0.5 - Math.max(0, (4 - filasY.length) / 2)] },
      };
      if (!enAlerta.length && !F.some((r) => r.p === pSel)) layout.annotations.push({ text: `Sin calificaciones en ${etiquetaPeriodo(pSel)} con estos filtros`,
        xref: "paper", yref: "paper", x: 0.5, y: 0.5, showarrow: false, font: { size: 13, color: t.muted } });
      return { data, layout };
    });
  }

  // Fechas del eje: enlaces al reporte exacto, sin depender de pulsar una barra.
  function enlazarFechasEje(id) {
    const nodo = document.getElementById(id);
    if (!nodo) return;
    nodo.querySelectorAll('.xtick text').forEach(texto => {
      const periodo = S.periodos.find(p => etiquetaPeriodo(p) === texto.textContent.trim());
      if (!periodo) return;
      texto.style.cursor = 'pointer';
      texto.style.pointerEvents = 'all';
      texto.setAttribute('tabindex','0');
      texto.setAttribute('role','link');
      texto.setAttribute('aria-label', `Abrir reporte ${etiquetaPeriodo(periodo)} en la primera pestaña`);
      const abrir = () => irAReporte(periodo, estado.elegida || undefined);
      texto.onclick = ev => { ev.stopPropagation(); abrir(); };
      texto.onkeydown = ev => { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); abrir(); } };
    });
  }
  for (const id of ['s-movimientos','s-incompatibles']) {
    eventosGrafico(id, { plotly_afterplot: () => enlazarFechasEje(id) });
  }

  actualizar();
});
