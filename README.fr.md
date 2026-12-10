# qfeel

*[English version](README.md)*

Retour de force dynamique pour **Microsoft Flight Simulator 2024** sur les joysticks à
retour de force : le Microsoft SideWinder Force Feedback 2 d'abord, et tout joystick à
retour de force DirectInput.

MSFS ne pilote pas les effets de retour de force. qfeel lit l'état de l'avion via
SimConnect et le transforme en forces ressenties dans le manche :

- **centrage qui durcit avec la vitesse**, comme de vraies commandes chargées par la
  pression dynamique (le « q-feel » qui donne son nom au projet) ;
- des **efforts en tangage qui augmentent avec les G** en virage serré et en ressource ;
- un **centre qui suit le compensateur (trim)** : un avion compensé ne demande aucun
  effort tenu ;
- léger **amortissement** permanent ;
- **tremblement de décrochage** quand l'alarme de décrochage sonne ;
- **vibration de roulage** qui croît avec la vitesse au sol ;
- **à-coup au toucher des roues**, proportionnel au taux de chute.

Libre et gratuit (MIT). Windows uniquement, comme MSFS.

## Démarrage rapide

Nécessite [uv](https://docs.astral.sh/uv/) et `SimConnect.dll`, fourni par le SDK MSFS
gratuit ([guide d'installation](https://skitourer.github.io/qfeel/fr/install/)).

```bash
git clone https://github.com/Skitourer/qfeel && cd qfeel
uv sync
uv run qfeel --demo          # ressentir chaque effet, MSFS fermé
uv run qfeel --init-config   # facultatif : écrire le fichier de réglages des forces
uv run qfeel                 # attend MSFS, s'arrête quand il se ferme
```

## Documentation

[skitourer.github.io/qfeel/fr](https://skitourer.github.io/qfeel/fr/) : installation,
réglages, calcul de chaque effet, architecture et décisions, contribuer.

## Licence

MIT, voir [LICENSE](LICENSE). `SimConnect.dll` appartient à Microsoft et n'est pas
distribué avec qfeel.

Développé avec l'aide de Claude (Anthropic).
