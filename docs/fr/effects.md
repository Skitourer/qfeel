# Effets

Comment chaque force est calculée à partir de l'état de l'avion
(`src/qfeel/model.py`). Toutes les forces sont des fractions de la force maximale du
joystick, puis multipliées par le gain du périphérique.

## Variables de simulation

| Variable (SimConnect) | Unité | Sert à |
|---|---|---|
| `AIRSPEED INDICATED` | nœuds | centrage |
| `SIM ON GROUND` | booléen | roulage, décrochage, toucher |
| `GROUND VELOCITY` | nœuds | roulage |
| `STALL WARNING` | booléen | tremblement de décrochage |
| `VERTICAL SPEED` | pieds par minute | toucher |
| `ELEVATOR TRIM PCT` | −1 à 1 (positif à cabrer) | centre compensé |
| `AILERON TRIM PCT` | −1 à 1 (positif à droite) | centre compensé |
| `G FORCE` | G | durcissement sous G |

Elles sont demandées à chaque image de simulation ; qfeel met à jour les forces
`update_rate_hz` fois par seconde. Sans données depuis plus d'une seconde (menus,
écrans de chargement, pause), le manche se contente d'un centrage doux.

## Centrage (ressort)

Les efforts au manche des avions à commandes réversibles (câbles) viennent des moments
de charnière aérodynamiques, proportionnels à la pression dynamique q = ½ρV². La
vitesse indiquée est définie à partir de q, donc q est proportionnelle au carré de la
vitesse indiquée à toute altitude :

```
part    = min(1, (IAS / full_speed_kt)²)
ressort = minimum + (maximum − minimum) × part
roulis  = ressort × roll_ratio
```

À la moitié de `full_speed_kt`, le centrage a parcouru un quart de sa plage.

## Durcissement sous G

Avec des commandes manuelles, tenir un facteur de charge demande un braquage de la
profondeur, donc un effort au manche, qui grandit avec lui (« effort par g ») : tirer
fort est lourd, ce qui empêche le pilote de surcharger l'avion. Le centrage en tangage
augmente avec l'écart du facteur de charge à 1 G, en tirant comme en poussant vers
0 G :

```
ressort tangage = min(1, ressort + stiffness_per_g × |n − 1|)
```

Le facteur de charge n est filtré (constante de temps 0,3 s) : la turbulence et les
atterrissages ne font pas trembler la raideur, alors qu'un virage serré ou une
ressource se sent en moins d'une seconde. Le centrage en roulis ne change pas.

## Centre compensé

Avec des commandes réversibles, le compensateur (trim) annule le moment de charnière à
la position compensée de la gouverne de profondeur ou des ailerons : le manche y reste
au lieu de revenir au milieu, et un avion compensé ne demande aucun effort tenu. Le
centre du ressort suit le trim :

```
centre = trim × course        (course : pitch_travel ou roll_travel)
```

Le centre est une fraction de la demi-course depuis le milieu : positif vers l'arrière
en tangage (trim à cabrer), vers la droite en roulis. Il se déplace d'au plus la
moitié de la demi-course par seconde : charger un vol avec le trim déjà réglé ne secoue pas le
manche. `invert_pitch` et `invert_roll` inversent un sens ; une course de 0 garde le
centre au milieu, pour les avions dont les commandes ne bougent pas avec le trim (la
plupart des avions de ligne).

## Amortissement

Un amortisseur constant : une résistance proportionnelle à la vitesse du manche.

## Tremblement de décrochage

Une vibration sinusoïdale sur l'axe de tangage, `stall.strength` à `stall.period_ms`,
tant que l'alarme de décrochage du simulateur sonne et que l'avion vole. C'est l'avion
qui définit quand son alarme sonne : le tremblement arrive donc au bon angle
d'incidence sur chaque avion.

## Vibration de roulage

Au sol au-dessus de 2 kt, une vibration sinusoïdale plus forte et plus rapide avec la
vitesse sol, comme des roues qui passent plus vite sur les joints :

```
part   = min(1, vitesse sol / taxi.full_speed_kt)
force  = taxi.strength × (0.25 + 0.75 × part)
période = 140 ms − 100 ms × part        (≈ 7 Hz à 25 Hz)
```

## À-coup au toucher

Quand l'avion passe de « en vol » à « au sol » avec un taux de chute supérieur à
50 ft/min, une poussée vers l'avant de 120 ms. Le taux de chute est le dernier lu en
vol (au sol, le simulateur indique déjà presque zéro) :

```
force = touchdown.strength × max(0.25, min(1, taux de chute / full_rate_fpm))
```

Un contact ne compte qu'après au moins 1 s en l'air : un rebond donne un nouvel
à-coup, mais pas les contacts rapides des roues que MSFS signale toutes les 0,3 à
0,5 s après un atterrissage ferme.

## Cohabitation avec MSFS

MSFS réinitialise le retour de force du joystick à son démarrage et au chargement d'un
vol ; les effets s'arrêtent alors sans prévenir et le centrage d'origine du manche
revient. Chaque seconde, qfeel vérifie que ses effets tournent encore et les relance
sinon ([ADR 0003](adr/0003-sdl2-haptics.md),
[ADR 0007](adr/0007-own-directinput-binding.md)).
