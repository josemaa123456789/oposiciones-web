// Estado del plazo en vivo (abierta, cierra pronto, último día, cerrada), barra de plazo, cuenta atrás,
// filtros por categoría y buscador de la portada. Todo en el navegador: así no caduca aunque la web no se regenere.
{
  const hoy = new Date(); hoy.setHours(0, 0, 0, 0);
  const MES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
  const dia = s => new Date(s + 'T00:00:00');
  const fmt = c => `${c.getDate()} ${MES[c.getMonth()]}`;
  const nivel = d => d < 0 ? 'off' : d <= 3 ? 'urg' : d <= 7 ? 'soon' : '';

  document.querySelectorAll('[data-cierre]').forEach(el => {
    const c = dia(el.dataset.cierre), d = Math.round((c - hoy) / 864e5), n = nivel(d), f = fmt(c);
    if (el.classList.contains('st')) {
      el.textContent = d < 0 ? `Cerrada el ${f}` : d === 0 ? 'Último día, hoy' : d <= 7 ? `Cierra en ${d} ${d === 1 ? 'día' : 'días'} · ${f}` : `Abierta hasta el ${f}`;
      el.className = 'st' + (n ? ' ' + n : '');
    } else if (el.classList.contains('bar') && el.dataset.pub) {
      const p = dia(el.dataset.pub), tot = Math.max(1, c - p);
      el.style.setProperty('--p', Math.min(100, Math.max(3, (hoy - p) / tot * 100)).toFixed(1) + '%');
      el.className = 'bar' + (n ? ' ' + n : '');
    } else if (el.classList.contains('count')) {
      const b = el.querySelector('.big b'), s = el.querySelector('.big span');
      if (b) b.textContent = d < 0 ? 'Cerrada' : d === 0 ? 'Hoy' : d;
      if (s) s.textContent = d < 0 ? `el ${f}` : d === 0 ? 'es el último día' : `${d === 1 ? 'día' : 'días'} para el cierre`;
      el.className = 'count' + (n ? ' ' + n : '');
    }
  });

  // Filtros por categoría: los chips filtran las filas de su sección
  document.querySelectorAll('.filtros').forEach(box => {
    const scope = box.parentElement, chips = box.querySelectorAll('.chip[data-f]');
    chips.forEach(ch => ch.addEventListener('click', () => {
      chips.forEach(x => x.setAttribute('aria-pressed', x === ch ? 'true' : 'false'));
      const f = ch.dataset.f;
      scope.querySelectorAll('.cv[data-cat]').forEach(li => { li.hidden = f !== '*' && li.dataset.cat !== f; });
    }));
  });

  // Buscador
  const q = document.getElementById('q'), res = document.getElementById('res'), form = document.getElementById('buscar');
  if (q && res && form) {
    const base = (document.currentScript && document.currentScript.src || '').replace(/app\.js.*$/, '');
    const norm = s => s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
    const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
    let data = null, hits = [];
    // [título, organismo, url, provincia, cierre, tono, categoría] + texto normalizado
    const load = () => data ? Promise.resolve(data) : fetch(base + 'convocatorias.json').then(r => r.json())
      .then(d => (data = d.map(x => [...x, norm(x[0] + ' ' + x[1] + ' ' + x[3] + ' ' + x[6])])));
    const show = () => {
      const ws = norm(q.value.trim()).split(/\s+/).filter(w => w.length > 1);
      if (!ws.length) { res.hidden = true; return; }
      const iso = hoy.toISOString().slice(0, 10);
      hits = data.filter(x => ws.every(w => x[7].includes(w))).sort((a, b) => (b[4] >= iso) - (a[4] >= iso)).slice(0, 12);
      res.innerHTML = hits.length ? hits.map(x => `<li><a class="t-${esc(x[5])}" href="${esc(x[2])}"><i class="dot"></i><b>${esc(x[0])}</b><span>${esc(x[1])}${x[4] ? (x[4] >= iso ? ' · abierta' : ' · cerrada') : ''}</span></a></li>`).join('')
        : '<li class="none">No hay convocatorias que coincidan. Prueba con otra palabra.</li>';
      res.hidden = false;
    };
    q.addEventListener('input', () => { load().then(show).catch(() => {}); });
    q.addEventListener('keydown', e => { if (e.key === 'Escape') res.hidden = true; });
    document.addEventListener('click', e => { if (!form.contains(e.target)) res.hidden = true; });
    form.addEventListener('submit', e => { if (hits[0]) { e.preventDefault(); location.href = hits[0][2]; } });
  }
}
