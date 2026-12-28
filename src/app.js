// Estado del plazo en vivo (abierta, cierra pronto, último día, cerrada), barra de plazo, cuenta atrás,
// filtros por categoría, buscador, convocatorias guardadas (localStorage) y copiar/compartir. Todo en el navegador: así no caduca aunque la web no se regenere.
{
  const hoy = new Date(); hoy.setHours(0, 0, 0, 0);
  const MES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
  const dia = s => new Date(s + 'T00:00:00');
  const fmt = c => `${c.getDate()} ${MES[c.getMonth()]}`;
  const nivel = d => d < 0 ? 'off' : d <= 3 ? 'urg' : d <= 7 ? 'soon' : '';

  const vivos = root => root.querySelectorAll('[data-cierre]').forEach(el => {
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
  vivos(document);

  // Aviso breve en pantalla
  const toast = msg => {
    let t = document.querySelector('.toast');
    if (!t) { t = document.createElement('div'); t.className = 'toast'; t.setAttribute('role', 'status'); document.body.appendChild(t); }
    t.textContent = msg; t.classList.add('on'); clearTimeout(t._h); t._h = setTimeout(() => t.classList.remove('on'), 2200);
  };

  // Convocatorias guardadas: solo en este navegador (localStorage), sin cuentas ni envío de datos
  const KEY = 'oad-favs';
  const leer = () => { try { const v = JSON.parse(localStorage.getItem(KEY) || '[]'); return Array.isArray(v) ? v : []; } catch (e) { return []; } };
  const guardar = v => { try { localStorage.setItem(KEY, JSON.stringify(v)); return true; } catch (e) { return false; } };
  const escH = s => String(s || '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const pintar = () => {
    const favs = leer(), ids = new Set(favs.map(f => f.id));
    document.querySelectorAll('.fav[data-id]').forEach(b => {
      const on = ids.has(b.dataset.id);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
      b.title = on ? 'Quitar de guardadas' : 'Guardar';
      const s = b.querySelector('span'); if (s) s.textContent = on ? 'Guardada · quitar' : 'Guardar convocatoria';
    });
    const n = document.getElementById('favn');
    if (n) { n.hidden = !favs.length; n.textContent = favs.length; }
    const box = document.getElementById('favs');
    if (box && favs.length) {
      const iso = hoy.toISOString().slice(0, 10);
      const orden = favs.slice().sort((a, b) => ((a.c && a.c >= iso) ? a.c : '9') < ((b.c && b.c >= iso) ? b.c : '9') ? -1 : 1);
      box.innerHTML = '<ul class="cvs">' + orden.map(f => `<li class="cv t-${escH(f.k)}"><a class="cv-main" href="${escH(f.u)}"><span class="cv-t">${escH(f.t)}</span><span class="cv-org">${escH(f.o)}</span></a>`
        + `<div class="cv-side"><div class="cv-top">${f.c ? `<span class="st" data-cierre="${escH(f.c)}"></span>` : '<span class="st sd">Plazo en las bases</span>'}`
        + `<button type="button" class="fav" aria-pressed="true" data-id="${escH(f.id)}" title="Quitar de guardadas" aria-label="Quitar: ${escH(f.t)}"><svg class="i" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8-4.3-4.1 5.9-.9z"/></svg></button></div></div></li>`).join('') + '</ul>';
      vivos(box);
    } else if (box && box.dataset.vacio) box.innerHTML = box.dataset.vacio;
  };
  const favBox = document.getElementById('favs'); if (favBox) favBox.dataset.vacio = favBox.innerHTML;
  document.addEventListener('click', e => {
    const b = e.target.closest('.fav[data-id]'); if (!b) return;
    e.preventDefault();
    let favs = leer(); const i = favs.findIndex(f => f.id === b.dataset.id);
    if (i >= 0) { favs.splice(i, 1); toast('Quitada de tus guardadas'); }
    else { const d = b.dataset; favs.unshift({ id: d.id, u: d.u, t: d.t, o: d.o, c: d.c, k: d.k }); toast('Guardada en este navegador'); }
    if (!guardar(favs)) toast('Este navegador no permite guardar');
    pintar();
  });
  window.addEventListener('storage', e => { if (e.key === KEY) pintar(); });
  pintar();

  // Copiar enlace (y compartir nativo en móvil)
  document.querySelectorAll('.sh-cp[data-copy]').forEach(b => {
    if (navigator.share && matchMedia('(pointer:coarse)').matches) {
      const s = b.querySelector('span'); if (s) s.textContent = 'Compartir…';
      b.addEventListener('click', () => navigator.share({ title: document.title, url: b.dataset.copy }).catch(() => {}));
      return;
    }
    b.addEventListener('click', () => {
      const ok = () => { b.classList.add('ok'); toast('Enlace copiado'); setTimeout(() => b.classList.remove('ok'), 1800); };
      if (navigator.clipboard) navigator.clipboard.writeText(b.dataset.copy).then(ok, () => toast('No se pudo copiar'));
      else { const t = document.createElement('textarea'); t.value = b.dataset.copy; document.body.appendChild(t); t.select(); try { document.execCommand('copy'); ok(); } catch (e) { toast('No se pudo copiar'); } t.remove(); }
    });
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

  // Oferta de empleo público: filtra los cuerpos de todas las tablas y abre los grupos con resultados
  const oq = document.getElementById('oepq'), on = document.getElementById('oepn');
  if (oq && on) {
    const plano = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
    const gr = [...document.querySelectorAll('details.oep')].map(d => ({ d, abierto: d.open, f: [...d.querySelectorAll('tbody tr')].map(tr => [tr, plano(tr.cells[0].firstChild.textContent)]) }));
    oq.addEventListener('input', () => {
      const ws = plano(oq.value.trim()).split(/\s+/).filter(Boolean); let n = 0;
      gr.forEach(g => {
        let k = 0;
        g.f.forEach(([tr, t]) => { const ok = ws.every(w => t.includes(w)); tr.hidden = !ok; if (ok) k++; });
        n += k; g.d.hidden = !k; g.d.open = ws.length ? k > 0 : g.abierto;
      });
      on.textContent = !ws.length ? '' : n ? `${n} ${n === 1 ? 'resultado' : 'resultados'}` : 'Ningún cuerpo coincide. Prueba con otra palabra.';
    });
  }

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
    // Búsqueda desde la URL (?q=…), la que anuncia la SearchAction de la portada
    const q0 = new URLSearchParams(location.search).get('q');
    if (q0) { q.value = q0; load().then(show).catch(() => {}); }
  }
}
