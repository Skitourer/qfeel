# Architecture

```mermaid
flowchart LR
    MSFS[MSFS 2024] -- SimConnect.dll --> SC[simconnect.py]
    SC --> T[telemetry.py]
    T -- AircraftState --> M[model.py]
    S[settings.py<br/>config.toml] --> M
    M -- Forces --> J[joystick.py]
    J --> DI[directinput.py]
    DI -- DirectInput --> STICK[Joystick]
    CLI[cli.py] -. boucles .-> SC & M & J
    D[demo.py] -- AircraftState --> M
```

| Module | Rôle | Tests |
|---|---|---|
| `model.py` | état de l'avion → forces | unitaires (pur) |
| `settings.py` | lecture et validation de `config.toml` | unitaires (pur) |
| `telemetry.py` | variables lues et leur conversion | unitaires (pur) |
| `simconnect.py` | liaison ctypes, décodage des messages, recherche de la DLL | unitaires (décodage, recherche) |
| `demo.py` | scénario du vol de démonstration | unitaires |
| `joystick.py` | effets et surveillance | à la main (`qfeel --demo`) |
| `directinput.py` | liaison ctypes au retour de force DirectInput | unitaires (conversions, structures) ; périphérique à la main |
| `logfiles.py` | noms des journaux, rotation des journaux de debug | unitaires (pur) |
| `cli.py` | ligne de commande, boucles sur le joystick et le simulateur | à la main (vol réel) |

Les règles vivent dans les modules purs ; les adaptateurs ne font que transmettre les
données entre le simulateur, le modèle et le joystick.

## Boucle principale

1. Ouvrir le joystick, prendre la main sur son centrage, lancer les effets permanents.
2. Trouver `SimConnect.dll`, se connecter (nouvel essai toutes les 5 s), demander les
   variables.
3. À chaque mise à jour : lire les messages en attente, calculer les forces à partir du
   dernier état, envoyer ce qui a changé, vérifier que les effets tournent encore
   (surveillance).
4. Au message de fermeture du simulateur : arrêter les effets, rendre au manche son
   centrage d'origine et quitter.
