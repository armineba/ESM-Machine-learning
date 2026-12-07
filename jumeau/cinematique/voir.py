"""Rend quelques vues ou instants pour les regarder : python voir.py nom '{"pos":[...],"cible":[...]}' ...   ou   python voir.py t 12.5 40"""
import sys, json, os
from playwright.sync_api import sync_playwright
ICI = os.path.dirname(os.path.abspath(__file__))
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl', '--allow-file-access-from-files']
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS); pg = b.new_page(viewport={'width': 1920, 'height': 1080}); errs = []
    pg.on('console', lambda m: errs.append(m.text) if m.type in ('error', 'warning') else None); pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto('file://' + ICI + '/film.html' + os.environ.get('Q', '')); 
    try: pg.wait_for_function('window.pret===true', timeout=240000)
    except Exception as e: print('ECHEC', e, errs[:6]); sys.exit(1)
    print(pg.evaluate('JSON.stringify(window.infos)'))
    a = sys.argv[1:]
    if a and a[0] == 't':
        for t in a[1:]: ms = pg.evaluate(f'window.frame({t})'); pg.screenshot(path=f'{ICI}/vues/t{float(t):06.2f}.jpg', type='jpeg', quality=90); print(t, ms, 'ms')
    else:
        for i in range(0, len(a), 2):
            if a[i].startswith('dbg'): pg.evaluate(f'window.DBG={a[i+1]}'); continue
            ms = pg.evaluate(f'window.vue({a[i+1]})'); pg.screenshot(path=f'{ICI}/vues/{a[i]}.jpg', type='jpeg', quality=90); print(a[i], ms, 'ms')
    if errs: print('CONSOLE', errs[:8])
    b.close()
