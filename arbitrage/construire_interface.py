"""Assemble l'interface d'arbitrage en un seul fichier HTML autonome.

    python arbitrage/analyse_arbitrage.py        # recalcule arbitrage_data.json (8 à 12 minutes)
    python arbitrage/construire_interface.py     # écrit arbitrage/interface_arbitrage.html
"""
import json, os

ICI = os.path.dirname(os.path.abspath(__file__))
lire = lambda *p: open(os.path.join(ICI, *p), encoding='utf-8').read()

donnees = json.dumps(json.loads(lire('arbitrage_data.json')), ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
page = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Arbitrage des modèles ESP</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Barlow+Semi+Condensed:wght@500;600;700&family=IBM+Plex+Sans:wght@400;500;600&display=swap" rel="stylesheet">
<style>
{lire('gabarit', 'style.css')}</style>
</head>
<body>
{lire('gabarit', 'corps.html')}
<script id="donnees" type="application/json">{donnees}</script>
<script>
{lire('gabarit', 'app.js')}</script>
</body>
</html>
"""
sortie = os.path.join(ICI, 'interface_arbitrage.html')
open(sortie, 'w', encoding='utf-8').write(page)
print(f'{sortie} : {os.path.getsize(sortie) / 1e3:.0f} ko')
