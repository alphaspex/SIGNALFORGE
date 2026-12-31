const form = document.getElementById('crawl-form');
const input = document.getElementById('crawl-url');
const btn = document.getElementById('start-btn');
const statusEl = document.getElementById('status');
const errorBox = document.getElementById('error-box');
const errorText = document.getElementById('error-text');
const warningsWrap = document.getElementById('warnings-wrap');
const warningsList = document.getElementById('warnings-list');
const results = document.getElementById('results');
const summaryEl = document.getElementById('summary');
const pagesList = document.getElementById('pages-list');
const emptyState = document.getElementById('empty-state');

function el(tag, text, cls) { const n = document.createElement(tag); if (text != null) n.textContent = String(text); if (cls) n.className = cls; return n; }
function clear(n) { while (n.firstChild) n.removeChild(n.firstChild); }
function showWarnings(list) {
  clear(warningsList);
  const arr = Array.isArray(list) ? list : (list ? [list] : []);
  warningsWrap.hidden = !arr.length;
  arr.forEach(w => warningsList.appendChild(el('li', typeof w === 'string' ? w : JSON.stringify(w))));
}
function showError(msg, warnings) {
  errorText.textContent = msg || 'Crawl failed. Please try again.';
  errorBox.hidden = false; showWarnings(warnings); results.hidden = true;
}
function hideFeedback() { errorBox.hidden = true; results.hidden = true; clear(pagesList); clear(warningsList); }
function renderValue(parent, label, val) {
  if (val == null || val === '') return;
  const wrap = el('div');
  wrap.appendChild(el('h4', label));
  if (typeof val === 'string') { wrap.appendChild(el('p', val)); }
  else if (Array.isArray(val)) {
    if (!val.length) return;
    const ul = el('ul');
    val.forEach(v => {
      const li = el('li');
      if (v && typeof v === 'object') {
        const parts = [];
        if (v.text) parts.push(v.text);
        if (v.href) parts.push(v.href);
        if (v.src) parts.push(v.src);
        if (v.alt) parts.push(v.alt);
        li.textContent = parts.length ? parts.join(' — ') : JSON.stringify(v);
        if (v.href && !parts.length) { const a = el('a', v.href); a.href = v.href; li.appendChild(a); }
      } else li.textContent = String(v);
      ul.appendChild(li);
    });
    wrap.appendChild(ul);
  } else if (typeof val === 'object') {
    const dl = el('dl', null, 'kv');
    Object.keys(val).forEach(k => {
      const v = val[k]; if (v == null || v === '') return;
      dl.appendChild(el('dt', k));
      const dd = el('dd', typeof v === 'object' ? JSON.stringify(v) : String(v));
      dl.appendChild(dd);
    });
    if (dl.children.length) wrap.appendChild(dl); else wrap.appendChild(el('pre', JSON.stringify(val, null, 2)));
  } else wrap.appendChild(el('p', String(val)));
  parent.appendChild(wrap);
}
function renderPage(page) {
  const card = el('article', null, 'page-card');
  const url = page.url || page.href || '';
  const h = el('h3');
  if (url) { const a = el('a', url); a.href = url; a.target = '_blank'; a.rel = 'noopener noreferrer'; h.appendChild(a); } else h.textContent = 'Page';
  card.appendChild(h);
  const handled = new Set(['url', 'href']);
  const pick = (...keys) => { for (const k of keys) if (page[k] != null && page[k] !== '') { handled.add(k); return page[k]; } keys.forEach(k => handled.add(k)); return undefined; };
  renderValue(card, 'Title', pick('title'));
  renderValue(card, 'Meta Description', pick('meta_description', 'metaDescription', 'description'));
  renderValue(card, 'Meta', pick('meta', 'meta_tags', 'metaTags'));
  renderValue(card, 'Headings', pick('headings'));
  const textVal = pick('text', 'content', 'main_text', 'mainText', 'readable_text', 'body_text');
  if (textVal) {
    const s = typeof textVal === 'string' ? textVal : JSON.stringify(textVal);
    const det = el('details'); det.appendChild(el('summary', 'Main text'));
    det.appendChild(el('p', s.length > 1200 ? s.slice(0, 1200) + '…' : s));
    if (s.length > 1200) det.appendChild(el('pre', s));
    card.appendChild(det);
  }
  renderValue(card, 'Links', pick('links'));
  const imgs = pick('images');
  if (imgs) {
    const wrap = el('div'); wrap.appendChild(el('h4', 'Images'));
    const ul = el('ul');
    (Array.isArray(imgs) ? imgs : [imgs]).forEach(im => {
      const li = el('li');
      if (im && typeof im === 'object') li.textContent = [im.src || im.url || '', im.alt || ''].filter(Boolean).join(' — ') || JSON.stringify(im);
      else li.textContent = String(im);
      ul.appendChild(li);
    });
    wrap.appendChild(ul); card.appendChild(wrap);
  }
  renderValue(card, 'Structured Data', pick('structured_data', 'structuredData', 'json_ld', 'jsonLd', 'open_graph', 'openGraph', 'twitter_card', 'twitterCard'));
  Object.keys(page).forEach(k => { if (!handled.has(k)) renderValue(card, k, page[k]); });
  return card;
}
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const url = (input.value || '').trim();
  hideFeedback();
  if (!url) { showError('Please enter a URL to crawl.'); input.focus(); return; }
  btn.disabled = true; input.disabled = true; statusEl.hidden = false;
  try {
    const res = await tk.call('start_crawl', { url: url });
    const d = (res && res.data) || {};
    const warnings = d.warnings || [];
    if (!res || res.ok === false || d.success === false || d.error) {
      showError(d.error || (res && res.error) || 'Crawl failed. Please try again.', warnings);
      return;
    }
    showWarnings(warnings);
    const pages = Array.isArray(d.pages) ? d.pages : [];
    const seen = new Set(); const uniq = [];
    pages.forEach(p => { const k = p && typeof p === 'object' ? (p.url || JSON.stringify(p)) : String(p); if (!seen.has(k)) { seen.add(k); uniq.push(p); } });
    const parts = [];
    if (d.start_url) parts.push('Start URL: ' + d.start_url);
    parts.push('Pages: ' + (d.page_count != null ? d.page_count : uniq.length));
    if (warnings.length) parts.push('Warnings: ' + warnings.length);
    summaryEl.textContent = parts.join(' · ');
    clear(pagesList);
    emptyState.hidden = uniq.length !== 0;
    uniq.forEach(p => pagesList.appendChild(renderPage(p && typeof p === 'object' ? p : { url: String(p) })));
    results.hidden = false;
    if (warnings.length) { errorBox.hidden = false; errorText.textContent = ''; showWarnings(warnings); }
  } catch (err) {
    showError(err && err.message ? err.message : 'Network error. Please try again.');
  } finally {
    btn.disabled = false; input.disabled = false; statusEl.hidden = true;
  }
});
