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

/* Lectura de cada indicador: qué mide, si subir es bueno, y por qué puede tomar valores extremos.
   sube: true = subir es bueno, false = subir es malo, null = depende. */
const LECTURA = {
  ratio_de_capital_global: ["Capital propio del banco frente a lo que arriesga en préstamos e inversiones (patrimonio efectivo / activos ponderados por riesgo).", true,
    "Un banco nuevo o con poca cartera tiene mucho capital frente a lo poco que arriesga."],
  pasivo_total_capital_social_y_reservas_n_de_veces: ["Cuántas veces sus deudas superan al capital aportado y sus reservas: cuánto se apalanca el banco.", false,
    "Cambia mucho si el banco reclasifica su capital social, aunque su patrimonio no cambie."],
  creditos_atrasados_criterio_sbs_creditos_directos: ["Morosidad: qué parte de los préstamos se paga tarde.", false,
    "Un banco con muy pocos préstamos puede tener una morosidad alta con unos pocos créditos atrasados."],
  creditos_atrasados_con_mas_de_90_dias_de_atraso_creditos_directos: ["Préstamos con más de 90 días de atraso, sobre el total: la mora más grave.", false,
    "Un banco con muy pocos préstamos puede tener una mora alta con unos pocos créditos atrasados."],
  creditos_refinanciados_y_reestructurados_creditos_directos: ["Préstamos a los que se cambiaron las condiciones porque el cliente no podía pagar.", false,
    "Un banco con muy pocos préstamos puede tener un valor alto con unos pocos casos."],
  creditos_atrasados_mn_criterio_sbs_creditos_directos_mn: ["Morosidad de los préstamos en soles.", false,
    "Un banco que casi no presta en soles puede tener una morosidad alta con unos pocos créditos."],
  creditos_atrasados_me_criterio_sbs_creditos_directos_me: ["Morosidad de los préstamos en dólares.", false,
    "Un banco que casi no presta en dólares puede tener una morosidad alta con unos pocos créditos."],
  provisiones_creditos_atrasados: ["Cuánto dinero reservó el banco para cubrir los préstamos atrasados (100 % = los cubre todos).", true,
    "Si el banco casi no tiene préstamos atrasados, cualquier provisión da un porcentaje enorme."],
  cartera_atrasada_ajustada: ["Morosidad que suma también los préstamos castigados (dados por perdidos).", false,
    "Un banco con muy pocos préstamos puede tener un valor alto con unos pocos casos."],
  cartera_de_alto_riesgo_ajustada: ["Préstamos atrasados, refinanciados y castigados: toda la cartera con problemas.", false,
    "Un banco con muy pocos préstamos puede tener un valor alto con unos pocos casos."],
  gastos_de_administracion_anualizados_activo_productivo_promedio: ["Cuánto gasta el banco en operar por cada sol que tiene trabajando: su eficiencia.", false,
    "Un banco nuevo o pequeño gasta mucho en operar frente a lo poco que tiene trabajando."],
  gastos_de_operacion_margen_financiero_total: ["Qué parte de lo que gana por intereses se va en gastos de operación.", false,
    "Si el margen es casi cero o negativo, la división da valores enormes o negativos."],
  ingresos_financieros_ingresos_totales: ["Qué parte de los ingresos viene del negocio financiero (intereses), y no de comisiones u otros.", null,
    "Puede pasar de 100 % si el banco tiene otros resultados negativos."],
  ingresos_financieros_anualizados_activo_productivo_promedio: ["Cuánto rinde en intereses cada sol que el banco tiene trabajando.", true,
    "Un banco que recién empieza tiene poco activo y el cociente se dispara."],
  creditos_directos_personal_s_miles: ["Préstamos por trabajador (miles de soles): productividad del personal.", true,
    "Un banco con poco personal y préstamos grandes a empresas da valores muy altos."],
  depositos_numero_de_oficinas_s_miles: ["Depósitos por oficina (miles de soles).", true,
    "Un banco con una sola oficina y depósitos grandes da valores muy altos."],
  utilidad_neta_anualizada_patrimonio_promedio: ["ROE: cuánto gana el banco por cada sol de capital de sus dueños.", true,
    "Si el patrimonio es muy chico o el banco pierde mucho, da valores extremos o negativos."],
  utilidad_neta_anualizada_activo_promedio: ["ROA: cuánto gana el banco por cada sol de activos.", true,
    "Un banco nuevo o en pérdidas puede dar valores extremos o negativos."],
  ratio_de_liquidez_mn_promedio_de_saldos_del_mes: ["Qué parte de sus deudas de corto plazo en soles puede pagar con dinero disponible.", true,
    "Cuando un banco casi no tiene deudas de corto plazo en soles, la división entre un número muy chico da miles de por ciento."],
  ratio_de_liquidez_me_promedio_de_saldos_del_mes: ["Qué parte de sus deudas de corto plazo en dólares puede pagar con dinero disponible.", true,
    "Cuando un banco casi no tiene deudas de corto plazo en dólares, la división entre un número muy chico da miles de por ciento."],
  caja_y_bancos_mn_obligaciones_a_la_vista_mn_n_de_veces: ["Efectivo en soles frente a los depósitos en soles que se pueden retirar en cualquier momento.", true,
    "Si el banco casi no tiene depósitos a la vista en soles, el cociente se dispara."],
  caja_y_bancos_en_me_obligaciones_a_la_vista_me_n_de_veces: ["Efectivo en dólares frente a los depósitos en dólares que se pueden retirar en cualquier momento.", true,
    "Si el banco casi no tiene depósitos a la vista en dólares, el cociente se dispara."],
  posicion_global_promedio_patrimonio_efectivo: ["Cuánto está expuesto el banco a que suba o baje el dólar, frente a su capital.", null,
    "Un banco con poco capital puede mostrar una exposición grande."],
};

/* Casos que distorsionan el gráfico de evolución, detectados con reglas fijas sobre los datos del rango. */
function casosEvolucion(variable, banco, i0, i1, entidades) {
  const n = (x) => x !== null && x !== undefined;
  const todos = entidades.flatMap((e) => serieB(variable, e).slice(i0, i1 + 1).filter((x) => n(x) && x !== 0).map(Math.abs)).sort((a, b) => a - b);
  const mediana = todos.length ? todos[Math.floor(todos.length / 2)] : 0;
  const extremos = [], saltos = [], ceros = [];
  for (const e of entidades) {
    const s = serieB(variable, e);
    let max = null, iMax = -1;
    for (let i = i0; i <= i1; i++) if (n(s[i]) && (max === null || Math.abs(s[i]) > Math.abs(max))) { max = s[i]; iMax = i; }
    if (max !== null && mediana > 0 && Math.abs(max) > 10 * mediana) extremos.push({ e, v: max, p: B.periodos[iMax] });
    // Salto que va y vuelve: el valor se multiplica o divide por 3 o más y regresa a su nivel en 12 meses o menos.
    for (let i = Math.max(i0, 1); i <= i1; i++) {
      const a = s[i - 1], b = s[i];
      if (!n(a) || !n(b) || a <= 0 || b <= 0) continue;
      const r = b / a;
      if (r < 3 && r > 1 / 3) continue;
      for (let j = i + 1; j <= Math.min(i1, i + 12); j++) {
        if (n(s[j]) && s[j] > 0 && s[j] / a < 1.5 && s[j] / a > 2 / 3) { saltos.push({ e, desde: B.periodos[i], hasta: B.periodos[j - 1], a, b }); break; }
      }
    }
    // Cero aislado entre dos meses con valor: casi siempre un mes que la SBS no publicó.
    for (let i = Math.max(i0, 1); i < i1; i++) {
      if (s[i] === 0 && n(s[i - 1]) && n(s[i + 1]) && s[i - 1] !== 0 && s[i + 1] !== 0) ceros.push({ e, p: B.periodos[i] });
    }
  }
  extremos.sort((a, b) => Math.abs(b.v) - Math.abs(a.v));
  // Un banco con valores extremos ya tiene su explicación; sus saltos son el mismo efecto del denominador casi cero.
  const conExtremo = new Set(extremos.map((x) => x.e));
  saltos.splice(0, saltos.length, ...saltos.filter((x) => !conExtremo.has(x.e)));
  const primero = (lista) => lista.sort((a, b) => (b.e === banco) - (a.e === banco));
  // Bancos que se alejan del total de la banca (3 veces o más, arriba o abajo) sin ser valores extremos:
  // suelen ser reales (tipo de cliente, mala racha), no un problema de los datos. Se toma el mes más alejado.
  const sistema = serieB(variable, B.sistema), distintos = [];
  for (const e of entidades) {
    if (e === B.sistema || conExtremo.has(e)) continue;
    const s = serieB(variable, e);
    let mejor = null;
    for (let i = i0; i <= i1; i++) {
      if (!n(s[i]) || !n(sistema[i]) || s[i] <= 0 || sistema[i] <= 0) continue;
      const r = s[i] / sistema[i];
      if ((r >= 3 || r <= 1 / 3) && (!mejor || Math.abs(Math.log(r)) > Math.abs(Math.log(mejor.r)))) mejor = { e, v: s[i], r, p: B.periodos[i] };
    }
    if (mejor) distintos.push(mejor);
  }
  distintos.sort((a, b) => (b.e === banco) - (a.e === banco) || Math.abs(Math.log(b.r)) - Math.abs(Math.log(a.r)));
  return { extremos, saltos: primero(saltos), ceros: primero(ceros), distintos, mediana };
}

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
    tarjeta({ id: "b-cuota-tiempo", titulo: "Cuota de mercado del banco destacado", nota: "% del activo de la banca múltiple; el resto de bancos en gris como contexto", clase: "c6", altura: 300 }),
  );
  // Debajo del gráfico 3.1: cómo leer el indicador elegido y qué casos raros hay en el rango.
  const lectura = el("div", { class: "lectura-indicador" });
  rej.firstElementChild.append(lectura);
  // Gráfico 3.4: conmutador «Soles | Crecimiento». La nota cambia con la vista (en un span para no borrar el «Clic en un valor…»).
  estado.vistaActivo = "soles";
  const tarjetaActivo = rej.querySelector("#b-activo").closest(".tarjeta");
  const notaActivo = el("span", { text: "Millones de soles" });
  tarjetaActivo.querySelector(".nota").replaceChildren(notaActivo);
  const opcionesActivo = [["soles", "Soles"], ["crecimiento", "Crecimiento"]].map(([vista, texto]) => el("button", { type: "button", text: texto,
    "aria-pressed": String(vista === estado.vistaActivo), onclick: () => {
      estado.vistaActivo = vista;
      for (const b of opcionesActivo) b.setAttribute("aria-pressed", String(b.textContent === texto));
      actualizar();
    } }));
  const cabActivo = tarjetaActivo.querySelector("header");
  cabActivo.append(el("div", { class: "acciones-tarjeta" }, el("div", { class: "conmutador", role: "group", "aria-label": "Vista del activo" }, opcionesActivo), cabActivo.lastElementChild));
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

  // Botón «Explorar»: identificar una serie de contexto (gris) sin cambiar la selección. Se usa en 3.1 y en 3.4 (vista Crecimiento).
  function hacerExplorable(id) {
    let activo = false, fantasmaActivo = null, esperaFantasma;
    const grafico = document.getElementById(id);
    grafico.style.position = "relative";
    const boton = el("button", { type: "button", class: "explorar-compacto", "aria-pressed": "false",
      title: "Explorar otros bancos al pasar el mouse", "aria-label": "Explorar entidades", text: "Explorar" });
    grafico.parentElement.style.position = "relative";
    grafico.parentElement.append(boton);
    const colocar = () => {
      const leyenda = grafico.querySelector(".legend");
      if (!leyenda) { boton.hidden = true; return; }
      const caja = leyenda.getBoundingClientRect(), contenedor = grafico.parentElement.getBoundingClientRect();
      const izquierda = caja.right - contenedor.left + 14;
      const cabeTexto = izquierda + 80 < contenedor.width - 16;
      boton.classList.toggle("solo-icono", !cabeTexto);
      boton.style.left = `${Math.min(izquierda, contenedor.width - (cabeTexto ? 90 : 46))}px`;
      boton.style.top = `${caja.top - contenedor.top + (caja.height - 26) / 2}px`;
      boton.hidden = false;
    };
    function restaurar() {
      clearTimeout(esperaFantasma);
      const nodo = document.getElementById(id);
      if (fantasmaActivo !== null && nodo && nodo.data && nodo.data[fantasmaActivo]) {
        const anterior = fantasmaActivo; fantasmaActivo = null;
        Plotly.restyle(nodo, { "line.color": tema().deemph, "line.width": 1 }, [anterior]);
      }
    }
    boton.addEventListener("click", () => {
      restaurar(); activo = !activo;
      boton.setAttribute("aria-pressed", String(activo));
      boton.title = activo ? "Desactivar exploración de entidades" : "Explorar otros bancos al pasar el mouse";
      dibujar(id);
    });
    const eventos = GRAFICOS.get(id).eventos;
    eventos.plotly_hover = ev => {
      if (!activo) return;
      const punto = ev.points && ev.points[0];
      if (!punto) return;
      const nodo = document.getElementById(id);
      const indice = punto.curveNumber;
      const esContexto = punto.data && punto.data.showlegend === false;
      clearTimeout(esperaFantasma);
      if (fantasmaActivo === indice && esContexto) return;
      restaurar();
      if (!esContexto) return;
      esperaFantasma = setTimeout(() => {
        fantasmaActivo = indice;
        Plotly.restyle(nodo, { "line.color": tema().ink2, "line.width": 2.5 }, [indice]);
      }, 60);
    };
    eventos.plotly_afterplot = colocar;
    eventos.plotly_unhover = restaurar;
    grafico.addEventListener("pointerleave", restaurar);
    return { activo: () => activo, restaurar };
  }
  const explorarEvolucion = hacerExplorable("b-evolucion");
  const explorarActivo = hacerExplorable("b-activo");
  const restaurarFantasma = () => { explorarEvolucion.restaurar(); explorarActivo.restaurar(); };

  function indices() {
    const i0 = B.periodos.indexOf(estado.desde), i1 = B.periodos.indexOf(estado.hasta);
    return i0 <= i1 ? [i0, i1] : [i1, i0];
  }

  function pintarLectura(i0, i1, v) {
    const def = LECTURA[estado.variable];
    const c = casosEvolucion(estado.variable, estado.banco, i0, i1, [...BANCOS, B.sistema]);
    const vacio = (t) => el("span", { class: "ficha-factor-vacio", text: t });
    const lista = (items) => el("div", { class: "ficha-factores-lista" }, items.map(([a, b]) => el("div", { class: "ficha-factor" }, el("span", { text: a }), el("b", { text: b }))));
    const conNota = (nodo, nota) => el("div", {}, nodo, el("p", { class: "lectura-nota", text: nota }));
    const fila = (aspecto, contenido) => el("tr", {}, el("td", { class: "ficha-factor-direccion", text: aspecto }), el("td", {}, contenido));
    const ext = c.extremos.slice(0, 3), sal = c.saltos.slice(0, 3), cer = c.ceros.slice(0, 4), dis = c.distintos.slice(0, 4);
    const mas = (total, vistos) => (total > vistos ? ` Hay ${total - vistos} caso${total - vistos === 1 ? "" : "s"} más en el rango.` : "");
    lectura.replaceChildren(el("h4", { text: `Interpretación del indicador · ${v.corta}` }),
      el("div", { class: "ficha-factores-contenedor" }, el("table", { class: "datos ficha-factores-tabla" },
        el("thead", {}, el("tr", {}, el("th", { text: "Aspecto" }), el("th", { text: "Explicación y valor observado" }))),
        el("tbody", {},
          fila("Qué mide", def ? def[0] : vacio("Sin descripción para este indicador")),
          fila("Si sube", def ? (def[1] === true ? "Es buena señal para el banco." : def[1] === false ? "Es mala señal para el banco." : "Depende del banco: no hay un sentido bueno o malo.") : vacio("—")),
          fila("Valores extremos", ext.length ? conNota(lista(ext.map((x) => [nombreEntidad(x.e), `${fmt(x.v, 2)} · ${etiquetaPeriodo(x.p)}`])),
            `Más de 10 veces el valor típico de los bancos (${fmt(c.mediana, 2)}), por eso aplastan la escala del gráfico. ` +
            (def ? def[2] : "Suele pasar cuando el denominador del indicador es casi cero.") + " No es un error de los datos." + mas(c.extremos.length, ext.length))
            : vacio("Ninguno en este rango")),
          fila("Muy distinto al sistema", dis.length ? conNota(lista(dis.map((x) => [nombreEntidad(x.e),
            `${fmt(x.v, 2)} · ${fmt(x.r, x.r < 1 ? 2 : 1)} veces el sistema · ${etiquetaPeriodo(x.p)}`])),
            "Bancos que en algún mes del rango estuvieron 3 veces o más por encima o por debajo del total de la banca (se muestra el mes más alejado). " +
            "Este valor probablemente es real: refleja el tipo de cliente o una mala racha del banco, no un problema de los datos. Conviene revisarlo." + mas(c.distintos.length, dis.length))
            : vacio("Ninguno en este rango")),
          fila("Saltos que van y vuelven", sal.length ? conNota(lista(sal.map((x) => [nombreEntidad(x.e),
            `${fmt(x.a, 2)} → ${fmt(x.b, 2)} · ${etiquetaPeriodo(x.desde)}${x.hasta !== x.desde ? ` a ${etiquetaPeriodo(x.hasta)}` : ""}`])),
            "El valor se multiplica o divide por 3 o más y vuelve a su nivel en menos de un año. Suele ser un cambio en cómo se registró una cuenta en el boletín (por ejemplo, el capital social), no un cambio real del banco." + mas(c.saltos.length, sal.length))
            : vacio("Ninguno en este rango")),
          fila("Meses en cero", cer.length ? conNota(lista(cer.map((x) => [nombreEntidad(x.e), etiquetaPeriodo(x.p)])),
            "Aparece 0 entre dos meses con valor. Casi siempre es un mes en que la SBS no publicó el dato; la línea cae a 0 aunque el banco no cambió." + mas(c.ceros.length, cer.length))
            : vacio("Ninguno en este rango"))))));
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
        line: { color: t.deemph, width: 1 }, showlegend: false, hoverinfo: explorarEvolucion.activo() ? "all" : "skip",
        hovertemplate: explorarEvolucion.activo() ? `<b>${e}</b><br>%{x}<br>${v.corta}: <b>%{y:.2f}</b><extra></extra>` : null,
      }));
      return {
        data: [...otros,
          { type: "scatter", mode: "lines", name: B.sistema_etiqueta, customdata: periodos.map(p => [B.sistema, p, estado.variable]), x: xs, y: serieB(estado.variable, B.sistema).slice(i0, i1 + 1),
            line: { color: colorSistemaBoletin(), width: 2.5, dash: "dash" }, hovertemplate: explorarEvolucion.activo() ? `<b>${B.sistema_etiqueta}</b><br>%{x}<br>${v.corta}: <b>%{y:.2f}</b><extra></extra>` : `${B.sistema_etiqueta}: <b>%{y:.2f}</b><extra></extra>` },
          { type: "scatter", mode: "lines", name: estado.banco, customdata: periodos.map(p => [estado.banco, p, estado.variable]), x: xs, y: serieB(estado.variable, estado.banco).slice(i0, i1 + 1),
            line: { color: colorBancoBoletin(), width: 3, dash: "solid" }, hovertemplate: explorarEvolucion.activo() ? `<b>${estado.banco}</b><br>%{x}<br>${v.corta}: <b>%{y:.2f}</b><extra></extra>` : `${estado.banco}: <b>%{y:.2f}</b><extra></extra>` }],
        layout: { hovermode: explorarEvolucion.activo() ? "closest" : "x unified", hoverdistance: explorarEvolucion.activo() ? 18 : 100, xaxis: Object.assign({ nticks: 14 }, SPIKE), yaxis: { title: { text: v.corta } } },
      };
    }, () => ({ columnas: [{ t: "Mes" }, { t: estado.banco, num: true }, { t: B.sistema_etiqueta, num: true }],
      filas: periodos.map((p, k) => [etiquetaPeriodo(p), fmt(serieB(estado.variable, estado.banco)[i0 + k], 2), fmt(serieB(estado.variable, B.sistema)[i0 + k], 2)]) }));

    pintarLectura(i0, i1, v);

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
    // «Crecimiento»: cada serie en base 100 desde su primer mes con dato del rango, para comparar bancos de tamaños muy distintos.
    const base100 = (serie) => { const b = serie.find((x) => x !== null && x !== undefined && x > 0);
      return serie.map((x) => (b && x !== null && x !== undefined && x > 0 ? (100 * x) / b : null)); };
    const enCrecimiento = estado.vistaActivo === "crecimiento";
    const crecBanco = base100(activoBanco), crecSis = base100(activoSis);
    // En el tooltip, junto al índice, el crecimiento en % desde el inicio (187 → +87 %).
    const textoCrec = (serie) => serie.map((y) => (y === null ? "" : `${y >= 100 ? "+" : "−"}${fmt(Math.abs(y - 100), 0)} %`));
    registrar("b-activo", (t) => (enCrecimiento ? {
      data: [...BANCOS.filter((e) => e !== estado.banco).map((e) => { const y = base100((B.cuentas.activo[e] || []).slice(i0, i1 + 1));
        return { type: "scatter", mode: "lines", name: e, x: xs, y, text: textoCrec(y), connectgaps: false, line: { color: t.deemph, width: 1 }, showlegend: false,
          hoverinfo: explorarActivo.activo() ? "all" : "skip", hovertemplate: explorarActivo.activo() ? `<b>${e}</b><br>%{x}<br>Base 100: <b>%{y:.0f}</b> (%{text})<extra></extra>` : null }; }),
        { type: "scatter", mode: "lines", name: B.sistema_etiqueta, x: xs, y: crecSis, text: textoCrec(crecSis), line: { color: colorSistemaBoletin(), width: 2.5, dash: "dash" },
          hovertemplate: `${B.sistema_etiqueta}: <b>%{y:.0f}</b> (%{text})<extra></extra>` },
        { type: "scatter", mode: "lines", name: estado.banco, x: xs, y: crecBanco, text: textoCrec(crecBanco), customdata: periodos.map(p => [estado.banco, p, "__activo"]),
          line: { color: colorBancoBoletin(), width: 3 }, hovertemplate: `${estado.banco}: <b>%{y:.0f}</b> (%{text})<extra></extra>` }],
      layout: { showlegend: true, hovermode: explorarActivo.activo() ? "closest" : "x unified", hoverdistance: explorarActivo.activo() ? 18 : 100,
        xaxis: Object.assign({ nticks: 10 }, SPIKE),
        // La escala se ajusta al banco destacado y al sistema: un banco pequeño que se multiplicó por 20 sale por arriba
        // en vez de aplastar a todos contra el fondo.
        yaxis: { title: { text: `Base 100 = ${etiquetaPeriodo(B.periodos[i0])}` }, tickformat: ",.0f", range: (() => {
          const vis = [...crecBanco, ...crecSis].filter((x) => x !== null);
          const lo = Math.min(100, ...vis), hi = Math.max(100, ...vis);
          return [Math.max(0, lo - (hi - lo) * 0.25), hi + (hi - lo) * 0.35]; })() },
        shapes: [{ type: "line", xref: "paper", x0: 0, x1: 1, y0: 100, y1: 100, line: { color: t.ink2, width: 1, dash: "dot" } }] },
    } : {
      data: [{ type: "scatter", mode: "lines", fill: "tozeroy", x: xs, y: activoBanco, customdata: periodos.map(p => [estado.banco, p, "__activo"]), line: { color: colorBancoBoletin(), width: 3, dash: "solid" },
        fillcolor: conAlfa(colorBancoBoletin(), 0.10), hovertemplate: "%{x}<br><b>S/ %{y:,.0f}</b> millones<extra></extra>" }],
      layout: { showlegend: false, hovermode: "x unified", xaxis: Object.assign({ nticks: 10 }, SPIKE), yaxis: { title: { text: "S/ millones" }, tickformat: ",.0f" } },
    }), () => (enCrecimiento
      ? { columnas: [{ t: "Mes" }, { t: `${estado.banco} (base 100)`, num: true }, { t: `${B.sistema_etiqueta} (base 100)`, num: true }],
          filas: periodos.map((p, k) => [etiquetaPeriodo(p), fmt(crecBanco[k], 1), fmt(crecSis[k], 1)]) }
      : { columnas: [{ t: "Mes" }, { t: "Activo (S/ millones)", num: true }], filas: periodos.map((p, k) => [etiquetaPeriodo(p), fmt(activoBanco[k], 0)]) }));
    notaActivo.textContent = enCrecimiento
      ? `Base 100 = ${etiquetaPeriodo(B.periodos[i0])}: 180 es crecer 80 %. Gris: otros bancos; amarillo: total de la banca`
      : "Millones de soles";
    const cuotaT = activoBanco.map((a, k) => (a !== null && activoSis[k] ? (100 * a) / activoSis[k] : null));
    // El resto de bancos en gris como contexto, igual que en el gráfico 3.1 (sin hover para no tapar al destacado).
    const cuotaDe = (e) => (B.cuentas.activo[e] || []).slice(i0, i1 + 1).map((a, k) => (a !== null && a !== undefined && activoSis[k] ? (100 * a) / activoSis[k] : null));
    registrar("b-cuota-tiempo", (t) => ({
      data: [...BANCOS.filter((e) => e !== estado.banco).map((e) => ({ type: "scatter", mode: "lines", name: e, x: xs, y: cuotaDe(e), connectgaps: false,
        line: { color: t.deemph, width: 1 }, showlegend: false, hoverinfo: "skip" })),
        { type: "scatter", mode: "lines", x: xs, y: cuotaT, customdata: periodos.map(p => [estado.banco, p, "__cuota_activo"]), line: { color: colorBancoBoletin(), width: 3, dash: "solid" }, hovertemplate: "%{x}<br><b>%{y:.2f}%</b><extra></extra>" }],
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
