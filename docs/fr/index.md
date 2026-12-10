# qfeel

Retour de force dynamique pour **Microsoft Flight Simulator 2024** sur les joysticks à
retour de force : le Microsoft SideWinder Force Feedback 2 d'abord, et tout joystick à
retour de force DirectInput.

MSFS reconnaît les joysticks à retour de force comme de simples joysticks et n'y joue
aucun effet. qfeel tourne à côté du simulateur, lit l'état de votre avion via
SimConnect et joue des forces dans le manche :

| Effet | Quand | Croît avec |
|---|---|---|
| Centrage (ressort) | toujours | carré de la vitesse indiquée (pression dynamique) |
| Durcissement sous G | en vol | facteur de charge |
| Centre compensé | toujours | trim de profondeur et d'ailerons |
| Amortissement | toujours | constant |
| Tremblement de décrochage | alarme de décrochage, en vol | constant |
| Vibration de roulage | au sol, en mouvement | vitesse sol |
| À-coup au toucher | au toucher des roues | taux de chute |

- [Installer](install.md), puis ressentir chaque effet avec `qfeel --demo`.
- [Réglages](configuration.md) : régler chaque force dans un fichier texte.
- [Effets](effects.md) : comment chaque force est calculée.
- [Architecture](architecture.md) et [décisions](adr/index.md) pour contribuer.

qfeel est libre et gratuit (MIT) et développé avec l'aide de Claude (Anthropic).
