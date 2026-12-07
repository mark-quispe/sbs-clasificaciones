/* Núcleo del dashboard: datos, tema, tarjetas, tablas, registro de gráficos y pestañas.
   Todo texto proveniente de los datos se inserta con textContent (nunca innerHTML). */
"use strict";

// Copia del HTML tal como se abrió (antes de dibujar nada): base del archivo que descarga la importación.
const HTML_ORIGINAL = "<!doctype html>\n" + document.documentElement.outerHTML;
const D = JSON.parse(document.getElementById("datos").textContent);
const G = D.general;
const CATS = G.categorias;
const LETRAS = ["A", "B", "C", "D", "E"];
const MESES_CORTOS = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];

/* ---------- Formatos ---------- */
const _nf = {};
function nf(d) { return (_nf[d] ||= new Intl.NumberFormat("es-PE", { minimumFractionDigits: d, maximumFractionDigits: d })); }
function fmt(v, d = 1) { return v === null || v === undefined || Number.isNaN(v) ? "—" : nf(d).format(v); }
function pct(v, d = 1) { return v === null || v === undefined || Number.isNaN(v) ? "—" : nf(d).format(100 * v) + "%"; }
function etiquetaPeriodo(p) { const [y, m] = p.split("-"); return `${MESES_CORTOS[+m - 1]} ${y}`; }
function restarMeses(p, n) {
  let [y, m] = p.split("-").map(Number); m -= n;
  while (m <= 0) { m += 12; y -= 1; }
  return `${y}-${String(m).padStart(2, "0")}`;
}
function normalizar(s) { return String(s).normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase(); }
function cuantil(ordenados, q) {
  if (!ordenados.length) return NaN;
  const pos = (ordenados.length - 1) * q, b = Math.floor(pos), r = pos - b;
  return ordenados[b + 1] !== undefined ? ordenados[b] + r * (ordenados[b + 1] - ordenados[b]) : ordenados[b];
}

/* ---------- DOM ---------- */
function el(tag, props, ...hijos) {
  const n = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue;
    if (k === "class") n.className = v;
    else if (k === "text") n.textContent = v;
    else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v === true ? "" : v);
  }
  for (const h of hijos.flat()) {
    if (h === null || h === undefined || h === false) continue;
    n.append(h instanceof Node ? h : document.createTextNode(String(h)));
  }
  return n;
}
function selector(etiqueta, opciones, valor, onChange) {
  return desplegable(etiqueta, opciones, valor, onChange);
}
/* Casilla con lista desplegable propia: vacía muestra todas las opciones y, al escribir, solo las que
   contienen el texto (sin distinguir tildes ni mayúsculas). opciones() → [{ valor, grupo?, atenuada? }].
   onCambio(texto, elegida): elegida es el valor exacto cuando se toma de la lista; si solo se escribe, null. */
function buscador({ etiqueta, placeholder, opciones, onCambio }) {
  const id = `buscador-${(buscador.n = (buscador.n || 0) + 1)}`;
  const input = el("input", { type: "search", placeholder, role: "combobox", autocomplete: "off", spellcheck: "false",
    "aria-autocomplete": "list", "aria-expanded": "false", "aria-controls": id });
  const lista = el("ul", { class: "lista-buscador", role: "listbox", id, hidden: true });
  let items = [], activa = -1;
  const resaltar = (texto, q) => {
    const i = q ? normalizar(texto).indexOf(q) : -1;
    if (i < 0 || normalizar(texto).length !== texto.length) return texto;
    return [texto.slice(0, i), el("b", { text: texto.slice(i, i + q.length) }), texto.slice(i + q.length)];
  };
  const marcar = (i) => {
    if (items[activa]) items[activa].li.removeAttribute("aria-selected");
    activa = i;
    if (items[i]) { items[i].li.setAttribute("aria-selected", "true"); items[i].li.scrollIntoView({ block: "nearest" }); input.setAttribute("aria-activedescendant", items[i].li.id); }
    else input.removeAttribute("aria-activedescendant");
  };
  const pintar = () => {
    const q = normalizar(input.value.trim());
    lista.replaceChildren(); items = []; activa = -1;
    let grupo = null;
    for (const o of opciones().filter((o) => !q || normalizar(o.valor).includes(q))) {
      if (o.grupo && o.grupo !== grupo) { grupo = o.grupo; lista.append(el("li", { class: "grupo", role: "presentation", text: grupo })); }
      const li = el("li", { role: "option", id: `${id}-${items.length}`, class: o.atenuada ? "atenuada" : null,
        onpointerdown: (e) => { e.preventDefault(); elegir(o.valor); } }, resaltar(o.valor, q));
      items.push({ li, o });
      lista.append(li);
    }
    if (!items.length) lista.append(el("li", { class: "vacia", role: "presentation", text: "Sin coincidencias" }));
  };
  const abrir = () => { pintar(); lista.hidden = false; input.setAttribute("aria-expanded", "true"); lista.scrollTop = 0; };
  const cerrar = () => { lista.hidden = true; input.setAttribute("aria-expanded", "false"); input.removeAttribute("aria-activedescendant"); };
  const elegir = (v) => { input.value = v; cerrar(); onCambio(v, v); };
  input.addEventListener("focus", abrir);
  input.addEventListener("click", () => { if (lista.hidden) abrir(); });
  input.addEventListener("blur", cerrar);
  input.addEventListener("input", () => { onCambio(input.value, null); abrir(); });
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault(); if (lista.hidden) abrir();
      if (items.length) marcar(e.key === "ArrowDown" ? Math.min(activa + 1, items.length - 1) : Math.max(activa - 1, 0));
    } else if (e.key === "Enter" && !lista.hidden && items[activa]) { e.preventDefault(); elegir(items[activa].o.valor); }
    else if (e.key === "Escape" && !lista.hidden) { e.preventDefault(); cerrar(); }
  });
  return { nodo: el("div", { class: "buscador" }, el("label", {}, etiqueta, input), lista), control: input };
}
/* Desplegable con la misma lista que el buscador (grupos con encabezado latón) en lugar de un <select> nativo,
   cuyos grupos y textos no admiten estilo. opciones: [{ valor, texto, contenido? }] o [{ grupo, opciones: [...] }];
   contenido() devuelve nodos con formato (p. ej. etiquetas de color) y reemplaza a texto en la lista y en el campo.
   control.value lee o fija el valor elegido sin disparar onChange, como en un <select>; control.opciones(nuevas)
   cambia la lista. Sin etiqueta, ariaEtiqueta nombra el campo y claseBoton le da el estilo de su contexto. */
function desplegable(etiqueta, opciones, valor, onChange, { ariaEtiqueta, claseBoton } = {}) {
  const id = `desplegable-${(desplegable.n = (desplegable.n || 0) + 1)}`;
  const texto = el("span", { class: "desplegable-texto" });
  const boton = el("button", { type: "button", class: `desplegable-boton ${claseBoton || ""}`.trim(), "aria-haspopup": "listbox", "aria-expanded": "false",
    "aria-controls": id, "aria-label": etiqueta ? null : ariaEtiqueta }, texto, el("span", { class: "desplegable-flecha", "aria-hidden": "true", text: "▾" }));
  const lista = el("ul", { class: "lista-buscador", role: "listbox", id, hidden: true, tabindex: "-1" });
  let actual = valor, activa = -1, items = [];
  const nodosDe = (x) => (x.contenido ? x.contenido() : [x.texto]).filter((n) => n !== null && n !== undefined);
  const construir = (ops) => {
    lista.replaceChildren(); items = []; activa = -1;
    for (const o of ops) {
      for (const x of o.grupo ? [{ grupo: o.grupo }, ...o.opciones] : [o]) {
        if (x.grupo) { lista.append(el("li", { class: "grupo", role: "presentation", text: x.grupo })); continue; }
        const li = el("li", { role: "option", id: `${id}-${items.length}`, onpointerdown: (e) => { e.preventDefault(); elegir(x.valor); } }, nodosDe(x));
        items.push({ li, x });
        lista.append(li);
      }
    }
    pintarActual();
  };
  const pintarActual = () => {
    const x = (items.find((it) => it.x.valor === actual) || {}).x;
    texto.replaceChildren(...(x ? nodosDe(x) : []));
    for (const { li, x: y } of items) li.classList.toggle("actual", y.valor === actual);
  };
  const marcar = (i) => {
    if (items[activa]) items[activa].li.removeAttribute("aria-selected");
    activa = i;
    if (items[i]) { items[i].li.setAttribute("aria-selected", "true"); items[i].li.scrollIntoView({ block: "nearest" }); boton.setAttribute("aria-activedescendant", items[i].li.id); }
  };
  const abrir = () => {
    lista.hidden = false; boton.setAttribute("aria-expanded", "true");
    marcar(Math.max(0, items.findIndex((it) => it.x.valor === actual)));
  };
  const cerrar = () => { lista.hidden = true; boton.setAttribute("aria-expanded", "false"); boton.removeAttribute("aria-activedescendant"); };
  const elegir = (v) => { cerrar(); if (v === actual) return; actual = v; pintarActual(); onChange(v); };
  boton.addEventListener("click", () => (lista.hidden ? abrir() : cerrar()));
  boton.addEventListener("blur", cerrar);
  boton.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (lista.hidden) abrir(); else marcar(e.key === "ArrowDown" ? Math.min(activa + 1, items.length - 1) : Math.max(activa - 1, 0));
    } else if ((e.key === "Enter" || e.key === " ") && !lista.hidden && items[activa]) { e.preventDefault(); elegir(items[activa].x.valor); }
    else if (e.key === "Escape" && !lista.hidden) { e.preventDefault(); cerrar(); }
  });
  construir(opciones);
  const control = { get value() { return actual; }, set value(v) { actual = v; pintarActual(); }, opciones: construir };
  return { nodo: el("div", { class: "buscador desplegable" }, etiqueta ? el("label", {}, etiqueta, boton) : boton, lista), control };
}
function kpi(etiqueta, valor, detalle, claseDetalle) {
  const esTexto = /[A-Za-zÁÉÍÓÚáéíóúñ]{3,}/.test(String(valor));
  return el("div", { class: "kpi" }, el("div", { class: "etiqueta", text: etiqueta }),
    el("div", { class: esTexto ? "valor texto-valor" : "valor" }, esTexto ? valor : textoAnimado(`kpi|${etiqueta}`, valor)),
    detalle ? el("div", { class: "detalle " + (claseDetalle || ""), text: detalle }) : null);
}
function tablaDatos(columnas, filas) {
  const t = el("table", { class: "datos" });
  const tr = el("tr");
  for (const c of columnas) tr.append(el("th", { class: c.num ? "num" : null }, c.t, c.etiqueta ? el("span", { class: "etiqueta-modelo", text: c.etiqueta }) : null));
  t.append(el("thead", {}, tr));
  const tb = el("tbody");
  filas.forEach((f, n) => {
    const fila = el("tr", { style: `--i:${Math.min(n, 30)}` });
    f.forEach((v, i) => fila.append(el("td", { class: columnas[i].num ? "num" : null }, v instanceof Node ? v : (v === null || v === undefined ? "—" : String(v)))));
    tb.append(fila);
  });
  t.append(tb);
  return t;
}

/* ---------- Tema ---------- */
function css(nombre) { return getComputedStyle(document.documentElement).getPropertyValue(nombre).trim(); }
function tema() {
  return {
    surface: css("--surface-1"), ink: css("--text-primary"), ink2: css("--text-secondary"), muted: css("--text-muted"),
    grid: css("--grid"), axis: css("--axis"), accent: css("--accent"), font: css("--font"),
    serie: (i) => css(`--series-${i}`), ord: [1, 2, 3, 4, 5].map((i) => css(`--ord-${i}`)),
    neg: css("--baja"), pos: css("--sube"), ret: css("--ret"), mid: css("--div-mid"), neutro: css("--neutral-mark"), deemph: css("--deemph"),
  };
}
function conAlfa(hex, a) {
  const h = hex.replace("#", "");
  const n = parseInt(h.length === 3 ? h.split("").map((c) => c + c).join("") : h, 16);
  return `rgba(${(n >> 16) & 255},${(n >> 8) & 255},${n & 255},${a})`;
}
function eje(t, extra) {
  return Object.assign({
    gridcolor: t.grid, linecolor: t.axis, showline: true, zeroline: false, automargin: true,
    tickfont: { color: t.muted, size: 12 }, title: { font: { color: t.ink2, size: 13 } },
  }, extra || {});
}
function layoutBase(t, extra) {
  extra = extra || {};
  const leyenda = { orientation: "h", x: 0, y: 1.02, yanchor: "bottom", font: { color: t.ink2, size: 13 }, bgcolor: "rgba(0,0,0,0)" };
  const out = Object.assign({
    paper_bgcolor: t.surface, plot_bgcolor: t.surface,
    font: { family: t.font, color: t.ink2, size: 12 },
    margin: { l: 56, r: 20, t: 10, b: 44 },
    hoverlabel: { bgcolor: t.surface, bordercolor: t.axis, font: { color: t.ink, family: t.font } },
    barcornerradius: 4, bargap: 0.4,
    transition: { duration: 0 },   // los datos no se animan al filtrar
  }, extra);
  out.legend = Object.assign(leyenda, extra.legend || {});
  for (const k of Object.keys(out)) if (/^[xy]axis\d*$/.test(k)) out[k] = eje(t, out[k]);
  if (!out.xaxis) out.xaxis = eje(t); if (!out.yaxis) out.yaxis = eje(t);
  return out;
}
const CONFIG = {
  displaylogo: false, responsive: true,
  modeBarButtonsToRemove: ["lasso2d", "select2d", "autoScale2d", "toggleSpikelines", "hoverCompareCartesian", "hoverClosestCartesian"],
};
const SPIKE = { showspikes: true, spikemode: "across", spikethickness: 1, spikedash: "solid", spikesnap: "cursor" };

/* ---------- Clasificadoras, modelos y categorías ---------- */
const CLASIFICADORAS = D.semestral.clasificadoras;                 // orden del reporte SBS
const CLASIF_CORTO = {
  "Apoyo y Asociados Internacionales": "Apoyo & Asociados", "Class y Asociados S.A.": "Class & Asociados",
  "JCR Latino America": "JCR LatAm", "Microrate": "MicroRate",
  "Moodys Local PE Clasificadora de Riesgo": "Moody's Local", "PCR (Pacific Credit Rating)": "PCR",
};
function corto(c) { return CLASIF_CORTO[c] || c; }
function colorClasif(t, c) { return t.serie(CLASIFICADORAS.indexOf(c) + 1); }
// En escala de grises el tono no basta para separar series: cada clasificadora (y cada modelo) lleva además su trazo.
const TRAZOS = ["solid", "dash", "dot", "dashdot", "longdash", "longdashdot"];
function trazoClasif(c) { return TRAZOS[Math.max(0, CLASIFICADORAS.indexOf(c)) % TRAZOS.length]; }
const MODELOS = Object.keys(G.modelos);
const SLOT_MODELO = { xgboost: 1, logit_ordinal: 2, random_forest: 3, hist_gradient_boosting: 4 };
function nombreModelo(k) { return G.modelos[k] || G.baselines[k] || k; }
function colorModelo(t, k) { return SLOT_MODELO[k] ? t.serie(SLOT_MODELO[k]) : t.muted; }
function trazoModelo(k) { return SLOT_MODELO[k] ? TRAZOS[SLOT_MODELO[k] - 1] : "dot"; }
function letra(cat) { return cat && LETRAS.includes(cat[0]) ? cat[0] : null; }
const MOV = { baja: "Baja", mantiene: "Mantiene", sube: "Sube" };
function colorMov(t, m) { return m === "baja" ? t.neg : m === "sube" ? t.pos : t.neutro; }
const ETQ = D.variables_modelo.etiquetas;
const DESC = D.variables_modelo.descripcion;
function etiquetaVar(v) { return ETQ[v] || v; }
/* Valor de una variable del modelo en lenguaje legible (niveles como categoría, proporciones en %). */
function valorVariable(variable, valor) {
  if (valor === null || valor === undefined) return "sin dato";
  if (typeof valor === "string") return variable === "clasificadora" ? corto(valor) : valor;
  if (variable === "nivel_previo" || variable === "nivel_otras") return `${fmt(valor, variable === "nivel_otras" ? 2 : 0)} ≈ ${CATS[Math.max(0, Math.min(12, Math.round(valor)))]}`;
  if (variable.startsWith("pct_") || variable === "tasa_cambio_clasificadora") return pct(valor);
  return fmt(valor, 2);
}

/* ---------- Tarjetas y registro de gráficos ---------- */
const GRAFICOS = new Map();

function tarjeta({ id, titulo, nota, clase = "c6", altura = 340, tabla = true }) {
  const cuerpo = el("div", { class: "grafico", id, style: `height:${altura}px` });
  const vista = el("div", { class: "vista-tabla" });
  const card = el("section", { class: `tarjeta ${clase}` });
  const boton = tabla ? el("button", {
    class: "boton discreto", type: "button", "aria-pressed": "false", text: "Ver tabla",
    onclick: () => {
      const on = !card.classList.contains("con-tabla");
      card.classList.toggle("con-tabla", on);
      boton.textContent = on ? "Ver gráfico" : "Ver tabla";
      boton.setAttribute("aria-pressed", String(on));
      const g = GRAFICOS.get(id); if (g) g.tablaVisible = on;
      if (on) pintarTabla(id); else dibujar(id);
    },
  }) : null;
  card.append(el("header", {}, el("div", {}, el("h3", { text: titulo }), nota ? el("p", { class: "nota", text: nota }) : null), boton), cuerpo, vista);
  GRAFICOS.set(id, { altura, render: null, tabla: null, tablaVisible: false, vista });
  revelar(card);
  return card;
}

/* Eventos de Plotly de un gráfico; se vuelven a enlazar en cada dibujo (un dibujo desde cero los borra). */
function eventosGrafico(id, eventos) { GRAFICOS.get(id).eventos = eventos; }

function registrar(id, render, tabla) {
  const g = GRAFICOS.get(id);
  g.render = render; g.tabla = tabla || null;
  if (g.tablaVisible) pintarTabla(id); else dibujar(id);
}

function dibujar(id) {
  const g = GRAFICOS.get(id);
  if (!g || !g.render) return;
  const nodo = document.getElementById(id);
  if (!nodo || nodo.offsetParent === null) { g.pendiente = true; return; }
  // Una actualización a la vez por gráfico: si llega otra durante la animación (p. ej. al escribir en un buscador),
  // Plotly ajusta los ejes con los datos anteriores. Se espera a que termine y se dibuja el estado más reciente.
  if (g.enCurso) { g.otraVez = true; return; }
  g.enCurso = true;
  const t = tema();
  const { data, layout } = g.render(t);
  const completo = layoutBase(t, Object.assign({ height: g.altura }, layout));
  // Si cambia el juego de ejes (p. ej. menos franjas en un gráfico de mini gráficos), Plotly.react falla al
  // reutilizar los ejes que ya no existen: en ese caso, y ante cualquier error, se dibuja desde cero.
  const ejes = Object.keys(completo).filter((k) => /^[xy]axis\d*$/.test(k)).sort().join();
  const desdeCero = () => { Plotly.purge(nodo); return Plotly.newPlot(nodo, data, completo, CONFIG); };
  let promesa;
  try { promesa = g.ejes !== undefined && g.ejes !== ejes ? desdeCero() : Plotly.react(nodo, data, completo, CONFIG); }
  catch (e) { promesa = desdeCero(); }
  g.ejes = ejes;
  Promise.resolve(promesa)
    .then(() => {
      marcarAnimables(nodo, data, layout);
      for (const [ev, fn] of Object.entries(g.eventos || {})) { nodo.removeListener(ev, fn); nodo.on(ev, fn); }
      if (g.eventos && g.eventos.plotly_afterplot) g.eventos.plotly_afterplot();
    })
    .finally(() => { g.enCurso = false; if (g.otraVez) { g.otraVez = false; dibujar(id); } });
  g.pendiente = false;
}

function pintarTabla(id) {
  const g = GRAFICOS.get(id);
  g.vista.replaceChildren();
  if (!g.tabla) { g.vista.append(el("p", { class: "nota", text: "Sin vista de tabla." })); return; }
  const { columnas, filas } = g.tabla();
  g.vista.append(tablaDatos(columnas, filas));
}

function redibujarVisibles() {
  for (const [id, g] of GRAFICOS) {
    const nodo = document.getElementById(id);
    if (nodo && nodo.offsetParent !== null && !g.tablaVisible) dibujar(id); else g.pendiente = true;
  }
}

/* Enlace entre pestañas: el detalle de la pestaña 1 abre la explicación del par en la pestaña Interpretabilidad. */
const ENLACES = { parPendiente: null, seleccionarPar: null, reportePendiente: null, mostrarReporte: null };
/* Enlace desde las fechas de la pestaña 2: abre ese reporte en la pestaña 1; con entidad, además la resalta. */
function irAReporte(periodo, entidad) {
  document.dispatchEvent(new Event("suspender-hover-navegacion"));
  ENLACES.reportePendiente = { periodo, entidad };
  activar("pronostico");      // si la pestaña 1 aún no existía, su inicio atiende el pendiente
  if (ENLACES.reportePendiente && ENLACES.mostrarReporte) ENLACES.mostrarReporte(periodo, entidad);
}
function irAInterpretabilidad(entidad, clasificadora) {
  ENLACES.parPendiente = { entidad, clasificadora };
  activar("interpretabilidad");
  if (ENLACES.seleccionarPar) ENLACES.seleccionarPar(entidad, clasificadora);
}

/* ---------- Pestañas ---------- */
const PESTANAS = [];   // {id, titulo, init, extra}
function pestana(id, titulo, init, extra) { PESTANAS.push({ id, titulo, init, extra, lista: false }); }

/* Calificación en recuadro: marco verde ▲ si sube, rojo ▼ si baja, ámbar ⚠ si fue retirada (color + símbolo + texto oculto). */
const MARCAS = { sube: ["▲", " sube"], baja: ["▼", " baja"], ret: ["⚠", " calificación retirada"] };
function chipCalif(categoria, movimiento, props) {
  const mov = categoria === "RET" ? "ret" : movimiento === "sube" || movimiento === "baja" ? movimiento : "mantiene";
  const marca = MARCAS[mov];
  return el(props && props.onclick ? "button" : "span", Object.assign({ class: `calif ${mov}`, type: props && props.onclick ? "button" : null }, props || {}),
    categoria ?? "—",
    marca ? el("span", { class: "marca", "aria-hidden": "true", text: marca[0] }) : null,
    marca ? el("span", { class: "sr", text: marca[1] }) : null);
}


function activar(id) {
  const anterior = PESTANAS.find(p => document.getElementById(`panel-${p.id}`)?.classList.contains("activo"));
  if (anterior && anterior.id === id) return;
  const sentido = anterior && PESTANAS.findIndex(p => p.id === id) < PESTANAS.indexOf(anterior) ? -1 : 1;
  for (const p of PESTANAS) {
    const sel = p.id === id;
    document.getElementById(`tab-${p.id}`).setAttribute("aria-selected", String(sel));
    document.getElementById(`panel-${p.id}`).classList.toggle("activo", sel);
    if (sel && !p.lista) { p.init(document.getElementById(`panel-${p.id}`)); p.lista = true; }
    if (sel && anterior) animarPanel(document.getElementById(`panel-${p.id}`), sentido);
  }
  moverIndicador();
  try { localStorage.setItem("pestana", id); } catch (e) { /* almacenamiento no disponible */ }
  requestAnimationFrame(() => {
    for (const [gid, g] of GRAFICOS) {
      const nodo = document.getElementById(gid);
      if (nodo && nodo.offsetParent !== null) { if (g.pendiente) dibujar(gid); else if (nodo.data) Plotly.Plots.resize(nodo); }
    }
  });
}

/* Vuelve a construir pestañas cuyos datos cambiaron (p. ej. al importar un reporte): se descartan sus gráficos
   y su contenido, y se inician de nuevo al mostrarse (la activa, en el acto). */
function reconstruirPestanas(ids) {
  for (const p of PESTANAS.filter((x) => ids.includes(x.id))) {
    const panel = document.getElementById(`panel-${p.id}`);
    for (const [gid] of GRAFICOS) {
      const nodo = document.getElementById(gid);
      if (nodo && panel.contains(nodo)) { Plotly.purge(nodo); GRAFICOS.delete(gid); }
    }
    panel.replaceChildren();
    p.lista = false;
    if (p.id === "pronostico") ENLACES.mostrarReporte = null;
    if (panel.classList.contains("activo")) { p.init(panel); p.lista = true; animarPanel(panel); }
  }
}

function iniciar() {
  const barra = document.getElementById("barra-pestanas");
  const main = document.getElementById("principal");
  PESTANAS.forEach((p, i) => {
    barra.append(el("button", { id: `tab-${p.id}`, role: "tab", type: "button", "aria-selected": "false", onclick: () => activar(p.id) },
      el("span", { class: "num", text: String(i + 1) }), p.titulo, p.extra ? el("span", { class: "extra", text: p.extra }) : null));
    // --pestana numera las figuras del panel («Gráfico 2.3», «Cuadro 4.1»; ver estilos.css).
    main.append(el("div", { class: "panel", id: `panel-${p.id}`, role: "tabpanel", style: `--pestana: "${i + 1}"` }));
  });
  barra.append(el("span", { class: "indicador-pestana", "aria-hidden": "true" }));
  barra.parentElement.insertBefore(el("span", { class: "atajos", "aria-hidden": "true" }, "Atajos ", el("kbd", { text: "1" }), "–",
    el("kbd", { text: String(PESTANAS.length) }), " ", el("kbd", { text: "←" }), el("kbd", { text: "→" })), document.getElementById("boton-tema"));
  // Alto de la barra de pestañas (fija arriba): los encabezados fijos de las tablas se ubican justo debajo.
  const altoPestanas = () => document.documentElement.style.setProperty("--alto-pestanas", `${document.querySelector(".pestanas").offsetHeight}px`);
  altoPestanas(); addEventListener("resize", altoPestanas);
  instalarOndas(); instalarProgreso(); instalarAtajos(); instalarFicha(document.getElementById("detalle")); animarContadores();
  let inicial = PESTANAS[0].id;
  try { const g = localStorage.getItem("pestana"); if (g && PESTANAS.some((p) => p.id === g)) inicial = g; } catch (e) { /* sin almacenamiento */ }
  const hash = location.hash.replace("#", "");
  if (PESTANAS.some((p) => p.id === hash)) inicial = hash;
  activar(inicial);
  window.addEventListener("hashchange", () => { const h = location.hash.replace("#", ""); if (PESTANAS.some((p) => p.id === h)) activar(h); });

  // Tema: papel por defecto y nocturno; el cambio usa un barrido circular.
  const boton = document.getElementById("boton-tema");
  let actual = "dark";
  try { const g = localStorage.getItem("tema3"); if (g === "light" || g === "dark") actual = g; } catch (e) { /* sin almacenamiento */ }
  const temaUrl = new URLSearchParams(location.search).get("tema");
  if (temaUrl === "claro") actual = "light"; else if (temaUrl === "oscuro") actual = "dark";
  const aplicar = () => {
    document.documentElement.setAttribute("data-theme", actual);
    boton.textContent = actual === "dark" ? "Papel" : "Nocturno";
    redibujarVisibles();
  };
  boton.addEventListener("click", (e) => {
    actual = actual === "dark" ? "light" : "dark";
    try { localStorage.setItem("tema3", actual); } catch (err) { /* sin almacenamiento */ }
    transicionTema(e, aplicar);
  });
  aplicar();
  if (new URLSearchParams(location.search).has("autoprueba")) autoprueba();
}

/* Verificación automática (?autoprueba=1): recorre pestañas, gráficos y vistas de tabla
   y deja el resultado en <body data-autoprueba="...">. */
function autoprueba() {
  const errores = [];
  window.addEventListener("error", (e) => errores.push(`error: ${e.message}`));
  let graficos = 0, tablas = 0;
  for (const p of PESTANAS) {
    try { activar(p.id); } catch (e) { errores.push(`${p.id}: ${e.message}`); }
    for (const [id, g] of GRAFICOS) {
      if (!document.getElementById(`panel-${p.id}`).contains(document.getElementById(id))) continue;
      try { dibujar(id); graficos += 1; } catch (e) { errores.push(`${id} gráfico: ${e.message}`); }
      try { pintarTabla(id); tablas += 1; if (!g.vista.querySelector("table")) errores.push(`${id}: tabla vacía`); }
      catch (e) { errores.push(`${id} tabla: ${e.message}`); }
    }
  }
  document.body.dataset.autoprueba = JSON.stringify({ pestanas: PESTANAS.length, graficos, tablas, errores });
}
