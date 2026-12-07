"""Assemble une version autonome du tableau de bord : un seul fichier HTML, données et bibliothèque incluses.

    python modelisation/tableau/construire.py        # écrit modelisation/tableau_de_bord.html

Le tableau de bord publié sur claude.ai lit les mêmes fichiers : page/ (structure, style, scripts) et sources/ (chiffres).
Ici, un petit remplaçant de son moteur (`dash`) sert les sources depuis la page elle-même, et la bibliothèque d3 est
copiée dans le fichier. Sert à relire la page hors ligne et à l'essayer avant publication.
"""
import csv, json, os, re

ICI = os.path.dirname(os.path.abspath(__file__))
PAGE, SOURCES = os.path.join(ICI, 'page'), os.path.join(ICI, 'sources')
D3 = os.environ.get('D3_JS', '/opt/npm-tools/node_modules/d3/dist/d3.min.js')
PARAMS = dict(g='B', m='', j='test', w='tous', s='rigide', v='', m2='')

JETONS = """
:root { color-scheme: light dark;
  --color-fg:#1a1a18; --color-fg-muted:#6b6a65; --color-bg:#faf9f5; --color-panel:#ffffff; --color-border-line:#e4e2d8; --color-ok:#0a8f1f; --color-warn:#d99a00; --color-bad:#dc3c3d;
  --font-anthropic-sans: ui-sans-serif, system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; --font-anthropic-serif: "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, serif;
  --cds-font-size-caption:12.5px; --cds-font-size-body:14.5px; --cds-font-size-heading:17px; --cds-font-size-title:28px; --cds-font-weight-medium:600;
  --cds-gap-xs:4px; --cds-gap-sm:8px; --cds-gap-md:12px; --cds-gap-lg:20px; --cds-gap-xl:32px; --cds-pad-xs:4px; --cds-pad-sm:8px; --cds-pad-md:12px; --cds-pad-lg:20px; --cds-pad-xl:32px; --cds-radius:10px;
  --cds-chart-muted:#b4b2a9; --cds-chart-grid:#eceae2; --cds-chart-axis:#cfcdc3; --cds-chart-reference:#8b8a82; --cds-chart-status-critical:#dc3c3d; --cds-text-secondary:#6b6a65;
  --cds-surface-popover:#ffffff; --cds-border:#dddbd0; --cds-shadow-popover:0 6px 20px rgba(0,0,0,.14); --cds-dur-slow:300ms; --cds-ease-out:cubic-bezier(.2,.8,.2,1);
  --s1:#257de0; --s2:#f47230; --s3:#00b894; --s4:#f2a600; --s5:#ee7fac; --s6:#008a17; --s7:#6a4ce2; --s8:#ec4647; }
@media (prefers-color-scheme: dark) { :root {
  --color-fg:#efeee9; --color-fg-muted:#a3a29b; --color-bg:#1c1b1a; --color-panel:#252422; --color-border-line:#3a3936; --color-ok:#0aac23; --color-warn:#fbb315;
  --cds-chart-muted:#6f6e68; --cds-chart-grid:#302f2c; --cds-chart-axis:#4b4a46; --cds-chart-reference:#8f8e86; --cds-text-secondary:#a3a29b; --cds-surface-popover:#2c2b29; --cds-border:#45443f; --cds-shadow-popover:0 6px 20px rgba(0,0,0,.5);
  --s1:#338ced; --s2:#e76624; --s3:#00a888; --s4:#d28e05; --s5:#e24d8b; --s6:#0aac23; --s7:#9887ef; --s8:#eb6263; } }
html, body { margin: 0; background: var(--color-bg); }
#dash-root { padding: 28px clamp(14px, 3vw, 40px) 60px; }
.dash-select { font: inherit; color: var(--color-fg); background-color: var(--color-panel); border: 1px solid var(--color-border-line); border-radius: 8px; padding: 6px 10px; }
.dash-skeleton { min-height: 1em; border-radius: 6px; background: var(--cds-chart-grid); color: transparent; }
"""

MOTEUR = r"""
window.dash = (() => {
  const brut = window.__SOURCES, cache = {}, dessins = {}, suivis = [], defauts = __PARAMS__;
  let params = { ...defauts }, prevu = false, largeur = 0;
  const lignes = (id) => {
    if (cache[id]) return cache[id];
    const s = brut[id]; if (!s) return null;
    const rows = s.rows.map((r) => Object.fromEntries(s.columns.map((c, i) => [c, r[i]])));
    rows.columns = s.columns;
    return (cache[id] = rows);
  };
  const calculs = {};
  const data = (id) => {
    if (calculs[id]) { if (!calculs[id].v) calculs[id].v = calculs[id].fn(...calculs[id].inputs.map((i) => lignes(i))); return { status: 'ok', data: calculs[id].v }; }
    const rows = lignes(id); return rows ? { status: 'ok', data: rows, refreshing: false, truncated: false } : { status: 'missing', data: [] };
  };
  const un = (el) => { const f = dessins[el.dataset.draw]; if (!f || el.closest('[hidden]')) return; try { f(el); } catch (e) { console.error('dessin « ' + el.dataset.draw + ' » :', e); } };
  const tout = () => { prevu = false; suivis.forEach((f) => f()); document.querySelectorAll('#dash-root [data-draw]').forEach(un); };
  const planifier = () => { if (!prevu) { prevu = true; requestAnimationFrame(tout); } };
  return {
    data, colors: [1, 2, 3, 4, 5, 6, 7, 8].map((i) => 'var(--s' + i + ')'),
    onData: (f) => void suivis.push(f),
    draw: (nom, f) => { if (f) dessins[nom] = f; else document.querySelectorAll('#dash-root [data-draw="' + nom + '"]').forEach(un); },
    calc: (id, def) => { calculs[id] = def; }, loader() {}, refresh() {},
    params: () => ({ ...params }), setParams: (o) => { Object.assign(params, o); planifier(); }, resetParams: () => { params = { ...defauts }; planifier(); },
    setLink: (id) => history.replaceState(null, '', '#' + id),
    demarrer: () => { tout(); new ResizeObserver(() => { const w = document.getElementById('dash-root').clientWidth; if (w !== largeur) { largeur = w; planifier(); } }).observe(document.getElementById('dash-root')); },
  };
})();
"""


def lire(nom):
    return open(os.path.join(PAGE, nom), encoding='utf-8').read()


def sources():
    out = {}
    for f in sorted(os.listdir(SOURCES)):
        ident, ext = os.path.splitext(f)
        if ext == '.json':
            rows = json.load(open(os.path.join(SOURCES, f), encoding='utf-8'))['rows']
            cols = list(rows[0].keys())
            out[ident] = dict(columns=cols, rows=[[r.get(c) for c in cols] for r in rows])
        elif ext == '.csv':                                    # comme dans le tableau de bord : les cellules d'un CSV sont du texte
            with open(os.path.join(SOURCES, f), encoding='utf-8', newline='') as h:
                lignes = list(csv.reader(h))
            out[ident] = dict(columns=lignes[0], rows=lignes[1:])
    return out


def main():
    page = lire('index.html')
    scripts = re.findall(r'<script src="([^"]+)"></script>', page)
    corps = re.sub(r'<script src="[^"]+"></script>\s*', '', page)
    corps = re.sub(r'<meta[^>]*>\s*|<link[^>]*>\s*', '', corps)
    donnees = json.dumps(sources(), ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    html = ['<!DOCTYPE html>', '<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
            '<title>Puits ESP : modèles, surapprentissage et conclusion</title>', '<style>' + JETONS + lire('style.css') + '</style></head><body>',
            '<div id="dash-root">' + corps + '</div>', '<script>' + open(D3, encoding='utf-8').read() + '</script>',
            '<script>window.__SOURCES = ' + donnees + ';</script>', '<script>' + MOTEUR.replace('__PARAMS__', json.dumps(PARAMS)) + '</script>']
    html += ['<script>' + lire(s) + '</script>' for s in scripts]
    html += ['<script>dash.demarrer();</script>', '</body></html>']
    dest = os.path.join(ICI, '..', 'tableau_de_bord.html')
    open(dest, 'w', encoding='utf-8').write('\n'.join(html))
    print(f'tableau_de_bord.html : {os.path.getsize(dest) / 1e6:.1f} Mo, {len(scripts)} scripts')


if __name__ == '__main__':
    main()
