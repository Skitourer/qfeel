# Installer

qfeel fonctionne sous Windows, à côté de MSFS 2024.

## 1. Prérequis

- Un joystick à retour de force reconnu par Windows (Panneau de configuration →
  Contrôleurs de jeu).
- [uv](https://docs.astral.sh/uv/getting-started/installation/), qui installe lui-même
  la bonne version de Python.
- `SimConnect.dll`, la bibliothèque qu'utilisent les modules de MSFS pour dialoguer avec
  le simulateur. Elle appartient à Microsoft et qfeel ne peut pas la fournir
  ([ADR 0002](adr/0002-own-simconnect-binding.md)) : installez le **SDK MSFS 2024**
  gratuit. Dans MSFS, activez le *mode développeur* (Options → Général →
  Développeurs), puis utilisez *Help → SDK Installer* dans la barre de menus
  développeur.

qfeel cherche `SimConnect.dll` dans cet ordre :

1. le chemin indiqué dans le fichier de réglages (`[simulator] simconnect_dll`) ;
2. `SimConnect SDK/lib/SimConnect.dll` dans le dossier désigné par la variable
   d'environnement `MSFS2024_SDK` ou `MSFS_SDK` (définie par l'installeur du SDK) ;
3. à côté de l'interpréteur Python qui exécute qfeel, puis dans le dossier courant.

## 2. Installer qfeel

```bash
git clone https://github.com/Skitourer/qfeel
cd qfeel
uv sync
```

## 3. Vérifier le joystick

```bash
uv run qfeel --demo
```

Un vol de démonstration d'une minute joue chaque effet : roulage, décollage,
croisière, décrochage, atterrissage. `--speed 4` le joue quatre fois plus vite.

## 4. Voler

```bash
uv run qfeel
```

qfeel attend le simulateur, applique les forces pendant les vols et s'arrête quand
MSFS se ferme. Lancez-le avant ou après MSFS, au choix. `uv run qfeelw` fait la même
chose sans fenêtre de console.

Le journal est écrit dans `%LOCALAPPDATA%\qfeel\qfeel.log`, remplacé à chaque lancement.
Avec `--debug`, chaque valeur lue et envoyée est aussi journalisée, dans un fichier daté
qui lui est propre (`qfeel-debug-AAAAMMJJ-HHMMSS.log`, les 5 plus récents sont gardés) :
un lancement suivant ne l'efface pas. Joignez le journal aux signalements de bugs.

## Affectations du joystick dans MSFS

qfeel ne joue que les forces : les axes et boutons s'affectent toujours dans MSFS
(Options → Commandes), comme pour tout joystick.
