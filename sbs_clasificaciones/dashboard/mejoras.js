
(() => {
 const panel = document.querySelector('.acerca-proyecto');
 if (!panel) return;
 const mouse = matchMedia('(hover: hover) and (pointer: fine)');
 let cierre;
 panel.addEventListener('pointerenter', () => {
  if (!mouse.matches) return;
  clearTimeout(cierre); panel.open = true;
 });
 panel.addEventListener('pointerleave', () => {
  if (!mouse.matches) return;
  clearTimeout(cierre);
  cierre = setTimeout(() => { if (!panel.matches(':hover') && !panel.contains(document.activeElement)) panel.open = false; }, 500);
 });
 panel.addEventListener('focusin', () => clearTimeout(cierre));
 panel.addEventListener('focusout', () => {
  clearTimeout(cierre);
  cierre = setTimeout(() => { if (!panel.matches(':hover') && !panel.contains(document.activeElement)) panel.open = false; }, 500);
 });
 panel.addEventListener('keydown', e => {
  if (e.key === 'Escape') { clearTimeout(cierre); panel.open = false; panel.querySelector('summary').focus(); }
 });
})();


(() => {
 const raiz = document.documentElement;
 let x = null, y = null;
 const suspender = () => {
   raiz.classList.add('hover-en-pausa');
   document.querySelectorAll('.mira,.mira-fila').forEach(n => n.classList.remove('mira','mira-fila'));
 };
 document.addEventListener('suspender-hover-navegacion', suspender);
 document.addEventListener('pointerdown', e => { if(e.pointerType === 'mouse'){x=e.clientX;y=e.clientY;} }, {capture:true,passive:true});
 document.addEventListener('scroll', suspender, {capture:true,passive:true});
 document.addEventListener('wheel', suspender, {capture:true,passive:true});
 document.addEventListener('pointermove', e => {
   if(e.pointerType !== 'mouse') return;
   const cambio = x !== null && (e.clientX !== x || e.clientY !== y);
   x=e.clientX; y=e.clientY;
   if(cambio) raiz.classList.remove('hover-en-pausa');
 }, {capture:true,passive:true});
 document.addEventListener('keydown', e => {
   if(['Tab','ArrowDown','ArrowUp','ArrowLeft','ArrowRight'].includes(e.key)) raiz.classList.remove('hover-en-pausa');
 },true);
})();


(() => {
 let ultimoX = null, ultimoY = null, origenX = null, origenY = null, activo = false;
 const restaurar = () => {
   document.getElementById('panel-interpretabilidad')?.classList.remove('destino-explicacion-activo');
   activo = false;
 };
 document.addEventListener('iniciar-enfasis-explicacion', () => {
   activo = true; origenX = ultimoX; origenY = ultimoY;
 });
 document.addEventListener('pointermove', e => {
   if(e.pointerType !== 'mouse') return;
   ultimoX = e.clientX; ultimoY = e.clientY;
   if(!activo) return;
   if(origenX === null) {origenX = e.clientX; origenY = e.clientY; return;}
   if(e.clientX !== origenX || e.clientY !== origenY) restaurar();
 }, {capture:true,passive:true});
 document.addEventListener('pointerdown', e => {ultimoX=e.clientX;ultimoY=e.clientY;}, {capture:true,passive:true});
 document.addEventListener('keydown', e => {if(e.key === 'Tab' || e.key === 'Escape') restaurar();}, true);
})();
