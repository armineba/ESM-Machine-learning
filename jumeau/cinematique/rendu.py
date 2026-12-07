"""Rend le film plan par plan : python rendu.py [plan ...]. Un fichier mp4 par plan dans plans/, puis montage sans réencodage."""
import sys, os, subprocess, time
from playwright.sync_api import sync_playwright
ICI = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(ICI, 'plans'); os.makedirs(OUT, exist_ok=True); FPS = 30
ARGS = ['--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl', '--allow-file-access-from-files']
with sync_playwright() as p:
    b = p.chromium.launch(args=ARGS); pg = b.new_page(viewport={'width': 1920, 'height': 1080}); pg.goto('file://' + ICI + '/film.html'); pg.wait_for_function('window.pret===true', timeout=240000)
    plans = pg.evaluate('window.PLANS'); debut = 0; voulus = sys.argv[1:]
    for nom, dur in plans:
        t0 = debut; debut += dur; cible = os.path.join(OUT, nom + '.mp4')
        if (voulus and nom not in voulus) or os.path.exists(cible): continue
        tmp = os.path.join(OUT, nom + '.tmp.mp4'); n = round(dur * FPS); d0 = time.time()
        ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'image2pipe', '-framerate', str(FPS), '-c:v', 'mjpeg', '-i', '-', '-c:v', 'libx264', '-crf', '17', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp], stdin=subprocess.PIPE)
        for k in range(n):
            pg.evaluate(f'window.frame({t0 + k / FPS})'); ff.stdin.write(pg.screenshot(type='jpeg', quality=92))
            if k % 30 == 29: print(f'{nom} {k + 1}/{n} {(time.time() - d0) / (k + 1):.2f} s/image', flush=True)
        ff.stdin.close()
        if ff.wait() == 0: os.replace(tmp, cible); print(f'{nom} fini en {time.time() - d0:.0f} s', flush=True)
        else: print(nom, 'ECHEC ffmpeg', flush=True)
    b.close()
