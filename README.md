# orange-ai-cockpit

Démo de jumeau numérique d'un réseau mobile : antennes télécom du Cameroun, en carte 3D interactive avec visite guidée.

**Toutes les données sont synthétiques.** Elles ne décrivent aucun réseau réel.

- `docs/` : la page web (MapLibre GL + deck.gl), servie par GitHub Pages.
- `scripts/generate.py` : génère `docs/data.json` (sites, hubs, backbone, topologie en arbres).

## Régénérer les données

```
python3 -I scripts/generate.py docs/regions.geo.json docs/data.json
```

## Lancer en local

```
cd docs && python3 -m http.server 8765
```

Puis ouvrir http://127.0.0.1:8765. Ajouter `?speed=10` joue la visite dix fois plus vite.

## Sources

- Frontières des régions : geoBoundaries, licence CC BY 3.0.
- Bibliothèques : MapLibre GL, deck.gl.
