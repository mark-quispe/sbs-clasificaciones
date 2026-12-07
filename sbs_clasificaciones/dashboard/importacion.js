/* Importación de reportes semestrales nuevos desde el propio HTML (sin Python ni modelos).
   El archivo importado (mismo formato que Data/reportes_semestrales: tabla HTML con extensión .xls) se agrega
   como un periodo publicado más: aparece en las pestañas 1 y 2 tal como viene, sin reentrenar ni volver a
   proyectar. Lo importado vive en la sesión; para conservarlo se descarga una copia de este HTML que lo
   lleva incrustado en el bloque <script id="importados">, separado de los datos originales. */

const PERIODOS_IMPORTABLES = { marzo: "03", septiembre: "09" };
// Copia de la semestral original: lo importado se vuelve a aplicar sobre ella cada vez que cambia.
const SEMESTRAL_BASE = JSON.parse(JSON.stringify(D.semestral));
const IMPORTACION = {
  incrustados: leerIncrustados(),   // ya guardados en este archivo
  sesion: [],                       // importados ahora, aún sin descargar
  descargado: null,                 // nombre del último HTML descargado con lo de la sesión
};
const IMPORTADOS = new Map();       // periodo → registro importado (incrustado o de la sesión)

function leerIncrustados() {
  const nodo = document.getElementById("importados");
  try { return nodo ? JSON.parse(nodo.textContent) : []; } catch (e) { return []; }
}

/* ---------- Lectura del reporte (misma regla que sbs_clasificaciones/fuentes/semestral.py) ---------- */
// Texto de una celda como BeautifulSoup get_text(" ", strip=True): cada trozo recortado y unido con un espacio.
function textoCelda(nodo) {
  if (!nodo) return "";
  const trozos = [];
  const recorrer = document.createTreeWalker(nodo, NodeFilter.SHOW_TEXT);
  while (recorrer.nextNode()) { const t = recorrer.currentNode.nodeValue.trim(); if (t) trozos.push(t); }
  return trozos.join(" ").replace(/ /g, " ").trim();
}

function periodoDesdeNombre(nombre) {
  const m = /^(marzo|septiembre)(\d{4})$/i.exec(nombre.replace(/\.[^.]*$/, "").trim());
  return m ? `${m[2]}-${PERIODOS_IMPORTABLES[m[1].toLowerCase()]}` : null;
}

function leerReporteSemestral(texto, nombre) {
  const periodo = periodoDesdeNombre(nombre);
  if (!periodo) throw new Error(`El nombre «${nombre}» no indica el periodo. Use el nombre de la SBS, p. ej. septiembre2026.xls o marzo2027.xls.`);
  const doc = new DOMParser().parseFromString(texto, "text/html");
  const tabla = doc.querySelector("table.gridStyle");
  if (!tabla) throw new Error(`«${nombre}» no tiene la tabla del reporte semestral de la SBS (gridStyle).`);
  const directas = (sel) => tabla.querySelectorAll(`:scope > tbody > ${sel}, :scope > ${sel}`);
  const cabecera = directas("tr.gridHeader")[0];
  if (!cabecera) throw new Error(`«${nombre}» no tiene la fila de cabecera del reporte semestral.`);
  const columnas = [...cabecera.querySelectorAll(":scope > th")].map(textoCelda);
  const clasificadoras = columnas.slice(2);
  if (!clasificadoras.length) throw new Error(`«${nombre}» no trae columnas de clasificadoras.`);
  const filas = [];
  let entidades = 0;
  for (const tr of directas("tr.data")) {
    const celdas = tr.querySelectorAll(":scope > td");
    const tipo = textoCelda(celdas[0]), entidad = textoCelda(celdas[1]);
    if (!entidad) continue;
    entidades += 1;
    clasificadoras.forEach((c, j) => {
      const celda = celdas[j + 2];
      const categoria = celda ? textoCelda(celda.querySelector("td.categoria")) : "";
      if (categoria) filas.push([tipo, entidad, c, categoria, textoCelda(celda.querySelector("td.cambio"))]);
    });
  }
  if (!filas.length) throw new Error(`«${nombre}» no contiene clasificaciones.`);
  return { periodo, archivo: nombre, importado: new Date().toISOString().slice(0, 16).replace("T", " "),
    columnas, entidades, filas };
}

/* ---------- Incorporación a los datos que leen las pestañas ---------- */
// Se modifica D.semestral en el mismo objeto (CLASIFICADORAS y las pestañas apuntan a sus listas).
function aplicarImportados() {
  const S = D.semestral, base = SEMESTRAL_BASE;
  for (const k of Object.keys(base)) {
    if (!Array.isArray(base[k])) continue;
    S[k].length = 0;
    for (const v of base[k]) S[k].push(Array.isArray(v) ? v.slice() : v);
  }
  IMPORTADOS.clear();
  const CAMBIO = { "↑": 1, "↓": 2 };
  const indice = (lista, v) => { let i = lista.indexOf(v); if (i < 0) { lista.push(v); i = lista.length - 1; } return i; };
  for (const r of IMPORTACION.incrustados.concat(IMPORTACION.sesion)) {
    if (S.periodos.includes(r.periodo)) continue;           // nunca reemplaza un periodo publicado original
    IMPORTADOS.set(r.periodo, r);
    for (const [tipo, ent, cla, cat, flecha] of r.filas) {
      const nivel = CATS.indexOf(cat);
      S.filas.push([r.periodo, indice(S.tipos, tipo), indice(S.entidades, ent), indice(S.clasificadoras, cla), cat,
        nivel < 0 ? null : nivel, CAMBIO[flecha] || 0]);
    }
    S.periodos.push(r.periodo);
  }
  S.periodos.sort();
}

function importarArchivo() {
  const entrada = el("input", { type: "file", accept: ".xls,.htm,.html", style: "display:none" });
  entrada.addEventListener("change", async () => {
    const archivo = entrada.files[0];
    entrada.remove();
    if (!archivo) return;
    let r;
    try { r = leerReporteSemestral(await archivo.text(), archivo.name); }
    catch (e) { aviso("No se pudo importar", e.message, "baja"); return; }
    if (SEMESTRAL_BASE.periodos.includes(r.periodo)) {
      aviso("Periodo ya publicado", `${etiquetaPeriodo(r.periodo)} ya está en el dashboard con los datos originales; no se importa de nuevo.`, "baja");
      return;
    }
    if (IMPORTADOS.has(r.periodo) && !confirm(`${etiquetaPeriodo(r.periodo)} ya fue importado (${IMPORTADOS.get(r.periodo).archivo}). ¿Reemplazarlo por ${r.archivo}?`)) return;
    IMPORTACION.incrustados = IMPORTACION.incrustados.filter((x) => x.periodo !== r.periodo);
    IMPORTACION.sesion = IMPORTACION.sesion.filter((x) => x.periodo !== r.periodo).concat([r]);
    IMPORTACION.descargado = null;
    actualizarTodo(r.periodo);
    const sinEscala = r.filas.filter((f) => f[3] !== "RET" && !CATS.includes(f[3])).length;
    aviso(`Importado ${etiquetaPeriodo(r.periodo)}`, `${r.archivo} · ${r.entidades} entidades · ${r.filas.length} clasificaciones` +
      (sinEscala ? ` · ${sinEscala} con categoría fuera de la escala` : "") +
      (r.periodo === G.objetivo ? ". Se muestra comparado con la proyección" : "") + ". Descárguelo para conservarlo.", "sube");
  });
  document.body.append(entrada);
  entrada.click();
}

function descartarSesion() {
  if (!confirm("¿Quitar los periodos importados en esta sesión? Lo que ya estaba guardado en este archivo se conserva.")) return;
  IMPORTACION.sesion = [];
  IMPORTACION.descargado = null;
  actualizarTodo(null);
}

function actualizarTodo(periodo) {
  aplicarImportados();
  // El real del periodo proyectado abre directamente la comparación con la proyección.
  if (periodo) ENLACES.reportePendiente = { periodo: periodo === G.objetivo ? "comparacion" : periodo, entidad: null };
  reconstruirPestanas(["pronostico", "semestral", "modelos"]);
  pintarBarraImportacion();
}

/* ---------- Copia del HTML con lo importado ---------- */
// Las marcas se arman por partes para que este mismo código (incrustado en el HTML) no las contenga literalmente.
const ETIQ_IMPORTADOS = "<scr" + "ipt type=\"application/json\" id=\"importados\">";
const ETIQ_DATOS = "<scr" + "ipt type=\"application/json\" id=\"datos\">";
const CIERRE_SCRIPT = "</scr" + "ipt>";

function htmlConImportados() {
  const todos = [...IMPORTADOS.values()].sort((a, b) => a.periodo.localeCompare(b.periodo));
  const bloque = ETIQ_IMPORTADOS + JSON.stringify(todos).replace(/</g, "\\u003c") + CIERRE_SCRIPT;
  const i = HTML_ORIGINAL.indexOf(ETIQ_IMPORTADOS);
  if (i >= 0) return HTML_ORIGINAL.slice(0, i) + bloque + HTML_ORIGINAL.slice(HTML_ORIGINAL.indexOf(CIERRE_SCRIPT, i) + CIERRE_SCRIPT.length);
  const j = HTML_ORIGINAL.indexOf(ETIQ_DATOS);      // HTML generado antes de existir el bloque
  return HTML_ORIGINAL.slice(0, j) + bloque + "\n" + HTML_ORIGINAL.slice(j);
}

function nombreDescarga() {
  let base = decodeURIComponent(location.pathname.split("/").pop() || "index.html").replace(/\.html?$/i, "");
  base = base.replace(/_con_[\d_-]+$/, "") || "dashboard";
  return `${base}_con_${[...IMPORTADOS.keys()].sort().join("_")}.html`;
}

function descargarHtml() {
  const nombre = nombreDescarga();
  const a = el("a", { href: URL.createObjectURL(new Blob([htmlConImportados()], { type: "text/html" })), download: nombre });
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 60000);
  IMPORTACION.descargado = nombre;
  pintarBarraImportacion();
  aviso("HTML descargado", `${nombre}: ábralo para seguir con lo importado ya incluido.`, "sube");
}

/* ---------- Barra fija de importación ---------- */
let barraImportacion = null;
function pintarBarraImportacion() {
  if (!IMPORTACION.sesion.length) {
    if (barraImportacion) { barraImportacion.remove(); barraImportacion = null; }
    document.body.classList.remove("con-barra-importacion");
    return;
  }
  const guardado = Boolean(IMPORTACION.descargado);
  const periodos = IMPORTACION.sesion.map((r) => `${etiquetaPeriodo(r.periodo)} (${r.archivo})`).join(" · ");
  const nodo = el("aside", { class: `barra-importacion${guardado ? " guardada" : ""}`, role: "region", "aria-label": "Importación" },
    el("div", { class: "bi-texto" },
      el("strong", { text: guardado ? "Importación descargada" : "Importación sin guardar" }),
      el("span", { text: guardado
        ? `${periodos}. Se guardó en ${IMPORTACION.descargado}; abra ese archivo para conservarla. Este HTML no cambia.`
        : `${periodos}. Solo existe en esta pestaña del navegador: descargue el HTML para conservarla.` })),
    el("div", { class: "bi-acciones" },
      el("button", { class: "boton bi-descargar", type: "button", onclick: descargarHtml },
        el("span", { class: "bi-icono", "aria-hidden": "true", text: "⬇" }), guardado ? "Descargar de nuevo" : "Descargar HTML con la importación"),
      el("button", { class: "boton discreto bi-descartar", type: "button", text: "Quitar importación", onclick: descartarSesion })));
  if (barraImportacion) barraImportacion.replaceWith(nodo); else document.body.append(nodo);
  barraImportacion = nodo;
  document.body.classList.add("con-barra-importacion");
}

window.addEventListener("beforeunload", (e) => {
  if (IMPORTACION.sesion.length && !IMPORTACION.descargado) { e.preventDefault(); e.returnValue = ""; }
});

aplicarImportados();
