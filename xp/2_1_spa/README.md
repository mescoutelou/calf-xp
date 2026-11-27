# TP 2_1_spa : SPA sur un mot de passe

Deuxième TP de la série sur les canaux auxiliaires par la consommation. On
attaque la vérification d'un mot de passe de 8 caractères qui compare les
caractères un à un et s'arrête au premier faux. Cet arrêt anticipé est une
fuite du flot de contrôle : un essai dont le premier caractère est le bon fait
une comparaison de plus, et **sa trace de consommation s'écarte** de celle des
autres. En comparant les traces, on retrouve le mot de passe caractère par
caractère.

On n'exploite ici que la **consommation** (la forme de la trace), jamais la
durée : le temps d'exécution est l'objet d'une autre série de TP.

Le cache du cœur CALF est désactivé : la trace d'une exécution donnée est
toujours la même, au bruit de mesure près. Comme en 2_0, on moyenne quelques
traces pour réduire ce bruit.

## Mise en route

Prérequis : ceux de 0_2_boot (paquet `chipwhisperer`, Husky et carte
CW312T-A35, compilateur RISC-V `riscv64-unknown-elf-gcc` dans le `PATH`), et
les paquets `numpy` et `matplotlib`. Depuis la racine du dépôt :

```
python3 xp/2_1_spa/xp.py              # étape 1 : le premier caractère
python3 xp/2_1_spa/xp.py --recover    # étape 2 : tout le mot de passe
python3 xp/2_1_spa/xp.py --ct         # étape 3 : attaque de la version protégée
```

Le script compile le programme de `sw/`, programme le FPGA avec
`bit/2_1_spa.bit` (bootloader, RAM vide, cache désactivé), charge le programme
par le bootloader, puis capture les traces. Les courbes sont dans
`trace/*.png`.

## Le programme

Le programme reçoit une commande d'un octet, lit 8 caractères, les vérifie avec
le trigger (IO4) à 1, puis renvoie 1 octet : 1 si le mot de passe est bon, 0
sinon. Le mot de passe secret est dans le registre `KEY_0` (64 bits, lus en
deux mots `KEY_0_DATA_0` et `KEY_0_DATA_1`), fixé à la fabrication du
bitstream (un caractère par octet) : il n'apparaît dans aucun fichier source.

| Commande | Vérification |
|----------|--------------|
| `P` c0 … c7 | `password_check` : comparaison caractère par caractère, arrêt au premier faux |
| `p` c0 … c7 | `password_check_ct` : la même, à flot constant |

On suppose les caractères dans l'ensemble `a-z0-9`, soit 36 possibilités par
position.

Le coût d'une instruction dépend de sa classe (cœur multicycle, cache
désactivé) :

| Classe | Cycles | États |
|--------|--------|-------|
| ALU (`xor`, `or`, `bne`, ...) | 5 | IF0 IF1 ID ALU WB |
| `lbu` (lecture) | 7 | IF0 IF1 ID AG MA0 MA1 WB |

## Avancement

Chaque partie à compléter est marquée par un commentaire `<TODO N>`, où `N`
est le numéro de l'étape : une fois la partie terminée, le remplacer par
`<DONE N>`, en gardant le numéro. La dernière ligne affichée par le script
donne l'avancement et la prochaine partie à faire, dans l'ordre des étapes ;
`python3 xp/2_1_spa/xp.py --progress` liste toutes les parties, faites ou
non.

## Étapes

### Étape 1 : la trace qui se distingue

Pour la première position, le script capture une trace (moyennée) pour chacun
des 36 caractères possibles, le reste du mot de passe rempli d'un caractère
quelconque. Les 35 mauvais caractères arrêtent la vérification à la première
comparaison : leurs traces se ressemblent. Le bon caractère en fait une de
plus : sa trace s'écarte des autres.

Compléter `outlier()` dans `xp.py` : parmi les traces d'une position, renvoyer
celle qui s'écarte le plus des autres. Une façon simple : la trace médiane
représente le lot des mauvais caractères ; la bonne est celle dont la distance
à cette médiane (somme sur les échantillons) est la plus grande. Puis :

```
python3 xp/2_1_spa/xp.py
```

Le script affiche le premier caractère trouvé et trace les 36 traces dans
`trace/position0.png`, celle qui se distingue en évidence.

**À valider :** le premier caractère, et sur `trace/position0.png` l'endroit où
la bonne trace s'écarte des autres. À quel moment de la vérification cet écart
apparaît-il ?

### Étape 2 : retrouver tout le mot de passe

Une fois le premier caractère connu, on le fixe et on recommence sur la
position suivante, et ainsi de suite.

Compléter `recover_password()` dans `xp.py` : pour chaque position, capturer les
traces candidates (`candidate_traces`) et garder le caractère qui se distingue
(`outlier`). **Attention au dernier caractère** : il n'ajoute pas de
comparaison (il n'y a pas de position suivante à atteindre), donc aucune trace
ne se distingue. On le trouve par la réponse du programme : le caractère qui
fait accepter le mot de passe. Puis :

```
python3 xp/2_1_spa/xp.py --recover
```

Le script retrouve le mot de passe et vérifie qu'il est accepté.

**À valider :** le mot de passe, et le nombre d'essais (à comparer aux 36^8
d'une recherche exhaustive). Pourquoi le dernier caractère ne se lit-il pas
dans les traces ?

### Étape 3 : la vérification à flot constant

Écrire `password_check_ct()` dans `sw/main/pass.c` : comparer les huit
caractères sans branchement sur la saisie, en accumulant leurs différences
(par exemple un `|` de `^`), sans sortie anticipée. Le résultat
reste juste, mais le flot ne dépend plus des caractères : toutes les traces se
ressemblent. Puis :

```
python3 xp/2_1_spa/xp.py --ct
```

L'attaque de l'étape 2 est relancée sur `password_check_ct`. Elle doit
échouer : plus aucune trace ne se distingue.

**À valider :** l'attaque échoue. Le résultat de `password_check_ct` est-il
toujours correct ? Une protection du flot suffit-elle à supprimer toute fuite
de consommation (on y revient en 2_2) ?
