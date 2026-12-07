/* Capa de interacción: mira de fila/columna, ficha flotante, avisos, atajos de teclado y ficha (diálogo).
   Criterio (Emil Kowalski): lo que se ve muchas veces al día no se anima. Las cifras cambian sin conteo,
   las tablas y paneles aparecen sin cascada y el tema cambia al instante; solo quedan respuestas breves
   (presión de botones, ficha y avisos). Respeta prefers-reduced-motion. */

const MOV_REDUCIDO = matchMedia("(prefers-reduced-motion: reduce)").matches;
const facilidad = (t) => 1 - Math.pow(1 - t, 3);

/* ---------- Conteo animado de cifras ---------- */
const CIFRAS_PREVIAS = new Map();
function animarCifra(nodo, clave, final, formatear, duracion = 1300) {
  const inicio = CIFRAS_PREVIAS.has(clave) ? CIFRAS_PREVIAS.get(clave) : 0;
  CIFRAS_PREVIAS.set(clave, final);
  if (!duracion || MOV_REDUCIDO || !Number.isFinite(final) || inicio === final) { nodo.textContent = formatear(final); return; }
  const t0 = performance.now();
  const paso = (ahora) => {
    const t = Math.min(1, (ahora - t0) / duracion);
    nodo.textContent = formatear(inicio + (final - inicio) * facilidad(t));
    if (t < 1) requestAnimationFrame(paso);
  };
  nodo.textContent = formatear(inicio);
  requestAnimationFrame(paso);
}

/* Texto con un número dentro ("94.0%", "1,339", "▲ 8"): anima el número y conserva prefijo y sufijo. */
function textoAnimado(clave, texto) {
  const span = document.createElement("span");
  const m = String(texto).match(/^(\D*?)(-?\d[\d,]*(?:\.\d+)?)(.*)$/);
  if (!m) { span.textContent = texto; return span; }
  const [, pre, num, suf] = m;
  const decimales = (num.split(".")[1] || "").length;
  const agrupa = num.includes(",");
  const valor = parseFloat(num.replace(/,/g, ""));
  animarCifra(span, clave, valor, (v) => pre + (agrupa ? nf(decimales).format(v) : v.toFixed(decimales)) + suf, 0);   // dato: sin conteo
  return span;
}

/* ---------- Aparición escalonada y revelado al hacer scroll ---------- */
function aparecer(nodos, clase = "aparece", maximo = 40) {
  return;   // sin cascada: las filas y bloques aparecen de una vez
  [...nodos].forEach((n, i) => { n.style.setProperty("--i", String(Math.min(i, maximo))); n.classList.add(clase); });
}

const OBSERVADOR = !MOV_REDUCIDO && "IntersectionObserver" in window
  ? new IntersectionObserver((entradas) => {
    for (const e of entradas) if (e.isIntersecting) { e.target.classList.add("visible"); OBSERVADOR.unobserve(e.target); }
  }, { rootMargin: "0px 0px -6% 0px", threshold: 0.04 })
  : null;
function revelar(nodo) {
  return;   // sin fundidos al hacer scroll
  nodo.classList.add("revelar");
  OBSERVADOR.observe(nodo);
}

/* Entrada en cascada del contenido de un panel al activarlo. */
function animarPanel(panel, sentido = 1) {
  if (matchMedia("(prefers-reduced-motion: reduce)").matches || !panel.animate) return;
  for (const animacion of panel.getAnimations()) {
    if (animacion.effect && animacion.effect.target === panel) animacion.cancel();
  }
  panel.animate([
    { opacity: 0, transform: `translateX(${sentido * 8}px)` },
    { opacity: 1, transform: "translateX(0)" }
  ], { duration: 360, easing: "cubic-bezier(0.4, 0, 0.2, 1)" });
}

/* Indicador dorado que se desliza bajo la pestaña activa. */
function moverIndicador() {
  const barra = document.getElementById("barra-pestanas");
  const activo = barra && barra.querySelector('button[aria-selected="true"]');
  const ind = barra && barra.querySelector(".indicador-pestana");
  if (!activo || !ind) return;
  ind.style.left = `${activo.offsetLeft}px`;
  ind.style.width = `${activo.offsetWidth}px`;
}

/* ---------- Mira de fila y columna en una tabla ---------- */
function instalarMira(tabla) {
  const limpiar = () => tabla.querySelectorAll(".mira, .mira-fila").forEach((n) => n.classList.remove("mira", "mira-fila"));
  tabla.addEventListener("pointermove", (e) => {
    if (document.documentElement.classList.contains("hover-en-pausa")) return;
    const celda = e.target.closest("td[data-col]");
    limpiar();
    if (!celda) return;
    const col = celda.dataset.col;
    tabla.querySelectorAll(`[data-col="${col}"]`).forEach((n) => n.classList.add("mira"));
    celda.parentElement.classList.add("mira-fila");
  });
  tabla.addEventListener("pointerleave", limpiar);
}

/* ---------- Ficha flotante que sigue al cursor ---------- */
const TIP = (() => {
  let nodo = null, x = 0, y = 0, cuadro = 0;
  const posicionar = () => {
    cuadro = 0;
    if (!nodo) return;
    const ancho = nodo.offsetWidth, alto = nodo.offsetHeight;
    const px = x + 18 + ancho > innerWidth ? x - ancho - 14 : x + 18;
    const py = y + 18 + alto > innerHeight ? y - alto - 12 : y + 18;
    nodo.style.transform = `translate(${Math.round(px)}px, ${Math.round(py)}px)`;
  };
  return {
    mostrar(contenido, e) {
      if (!nodo) { nodo = el("div", { id: "tip", role: "tooltip" }); document.body.append(nodo); }
      nodo.replaceChildren(...contenido);
      x = e.clientX; y = e.clientY; posicionar();
      nodo.classList.add("visible");
    },
    mover(e) { x = e.clientX; y = e.clientY; if (!cuadro) cuadro = requestAnimationFrame(posicionar); },
    ocultar() { if (nodo) nodo.classList.remove("visible"); },
  };
})();
function miniBarra(etiqueta, v, color) {
  return el("div", { class: "mini" }, el("span", { text: etiqueta }),
    el("div", { class: "pista" }, el("div", { class: "relleno", style: `width:${Math.round(100 * v)}%;background:${color}` })),
    el("span", { class: "v", text: pct(v, 0) }));
}

/* ---------- Avisos ---------- */
function aviso(titulo, detalle, tipo) {
  let cont = document.getElementById("avisos");
  if (!cont) { cont = el("div", { id: "avisos", "aria-live": "polite" }); document.body.append(cont); }
  while (cont.children.length >= 3) cont.firstChild.remove();
  const n = el("div", { class: `aviso-juego ${tipo || ""}` }, el("strong", { text: titulo }), detalle ? el("span", { text: detalle }) : null,
    el("i", { class: "barra-tiempo" }));
  cont.append(n);
  requestAnimationFrame(() => requestAnimationFrame(() => n.classList.add("dentro")));
  setTimeout(() => { n.classList.add("fuera"); setTimeout(() => n.remove(), 600); }, 3800);
}

/* ---------- Ficha (diálogo) con salida animada ---------- */
function abrirFicha(dialogo) {
  dialogo.classList.remove("cerrando");
  dialogo.showModal();
  aparecer(dialogo.querySelectorAll(".cuerpo > *"), "aparece-suave", 12);
  requestAnimationFrame(() => requestAnimationFrame(() =>
    dialogo.querySelectorAll(".relleno[data-ancho]").forEach((r) => { r.style.width = r.dataset.ancho; })));
}
function cerrarFicha(dialogo) {
  if (!dialogo.open) return;
  if (MOV_REDUCIDO) { dialogo.close(); return; }
  dialogo.classList.add("cerrando");
  setTimeout(() => { dialogo.close(); dialogo.classList.remove("cerrando"); }, 150);
}
function instalarFicha(dialogo) {
  dialogo.addEventListener("cancel", (e) => { e.preventDefault(); cerrarFicha(dialogo); });
  dialogo.addEventListener("click", (e) => { if (e.target === dialogo) cerrarFicha(dialogo); });   // clic en el fondo
}

/* ---------- Respuesta táctil global ---------- */
function instalarOndas() {
  document.addEventListener("pointerdown", (e) => {
    const b = null;   // sin ondas: la presión del botón (scale 0.97) basta
    if (!b || MOV_REDUCIDO) return;
    const r = b.getBoundingClientRect();
    const o = el("span", { class: "onda", style: `left:${e.clientX - r.left}px;top:${e.clientY - r.top}px` });
    b.append(o);
    setTimeout(() => o.remove(), 600);
  });
  document.addEventListener("change", (e) => {
    const etiqueta = null;   // sin rebote al cambiar un filtro
    if (!etiqueta || MOV_REDUCIDO) return;
    etiqueta.classList.remove("cambiado"); void etiqueta.offsetWidth; etiqueta.classList.add("cambiado");
  });
}

/* Barra de progreso de lectura en la banda de pestañas. */
function instalarProgreso() {
  const nav = document.querySelector(".pestanas");
  let pendiente = false;
  const actualizar = () => {
    pendiente = false;
    const max = document.documentElement.scrollHeight - innerHeight;
    nav.style.setProperty("--progreso", `${max > 0 ? (100 * scrollY) / max : 0}%`);
  };
  addEventListener("scroll", () => { TIP.ocultar(); if (!pendiente) { pendiente = true; requestAnimationFrame(actualizar); } }, { passive: true });
  addEventListener("resize", () => { moverIndicador(); actualizar(); });
}

/* Atajos: 1–9 o ←/→ cambian de pestaña (fuera de campos de texto). */
function instalarAtajos() {
  document.addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.target.closest("input, select, textarea") || document.querySelector("dialog[open]")) return;
    const ids = PESTANAS.map((p) => p.id);
    const actual = ids.findIndex((id) => document.getElementById(`tab-${id}`).getAttribute("aria-selected") === "true");
    let destino = null;
    if (/^[1-9]$/.test(e.key) && +e.key <= ids.length) destino = +e.key - 1;
    else if (e.key === "ArrowRight") destino = (actual + 1) % ids.length;
    else if (e.key === "ArrowLeft") destino = (actual - 1 + ids.length) % ids.length;
    if (destino === null || destino === actual) return;
    e.preventDefault();
    activar(ids[destino]);
    document.getElementById(`tab-${ids[destino]}`).focus({ preventScroll: true });
  });
}

/* Cambio de tema con barrido circular desde el punto de clic. */
function transicionTema(e, aplicar) {
  aplicar(); return;   // cambio de tema instantáneo
  const x = e.clientX, y = e.clientY;
  const radio = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
  const vt = document.startViewTransition(aplicar);
  vt.ready.then(() => document.documentElement.animate(
    { clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${radio}px at ${x}px ${y}px)`] },
    { duration: 950, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)", pseudoElement: "::view-transition-new(root)" })).catch(() => {});
}

/* Prepara cada gráfico recién dibujado para su animación de construcción (ver estilos.css):
   orientación de las barras, orden de aparición y longitud normalizada de las líneas. */
function marcarAnimables(nodo, data, layout) {
  if (MOV_REDUCIDO) return;
  const horizontal = data.some((t) => t.type === "bar" && t.orientation === "h");
  nodo.dataset.barras = layout && layout.barmode === "relative" ? "c" : horizontal ? "h" : "v";
  nodo.querySelectorAll(".bars .point").forEach((p, i) => p.style.setProperty("--b", String(i % 48)));
  nodo.querySelectorAll("path.js-line").forEach((p) => { if (!p.hasAttribute("pathLength")) p.setAttribute("pathLength", "1"); });
}

/* Cifras de la portada que cuentan al cargar (atributo data-contar). */
function animarContadores() {
  document.querySelectorAll("[data-contar]").forEach((n, i) => {
    const final = Number(n.dataset.contar);
    setTimeout(() => animarCifra(n, `contar${i}`, final, (v) => String(Math.round(v)), 1600), 500 + i * 150);
  });
}
