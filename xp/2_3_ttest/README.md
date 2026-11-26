# TP 2_3_ttest : le test t (TVLA)

Quatrième TP de la série sur les canaux auxiliaires par la consommation. Les TP
2_1 et 2_2 exploitaient une fuite connue pour retrouver un secret. Ici on
change de point de vue : comment **détecter** qu'un circuit fuit, sans supposer
d'attaque particulière ? C'est le rôle du test t (TVLA, *Test Vector Leakage
Assessment*), l'outil standard pour valider une protection comme le masquage
(TP 2_4).

Les cibles sont trois *gadgets* non protégés, un par opération standard : `xor`,
`and` et `or` de deux opérandes (même découpage qu'au TP 2_4, qui les
masquera). On veut détecter que leur consommation dépend des données traitées.

Le principe du test t **fixed-vs-random** : on capture deux classes de traces,
l'une pour une entrée **fixe**, l'autre pour des entrées **aléatoires**. Si la
consommation ne dépendait pas de la donnée, les deux classes seraient
statistiquement identiques. On mesure l'écart avec le **t de Welch** à chaque
instant : `|t| > 4,5` signale que les deux classes diffèrent, donc une fuite.

Détecter n'est pas exploiter : le test t dit *où* et *si* ça fuit, pas
comment en tirer une clé. C'est une mesure de présence de fuite.

## Mise en route

Prérequis : ceux de 0_2_boot (paquet `chipwhisperer`, Husky et carte
CW312T-A35, compilateur RISC-V `riscv64-unknown-elf-gcc` dans le `PATH`), et
les paquets `numpy` et `matplotlib`. Depuis la racine du dépôt :

```
python3 xp/2_3_ttest/xp.py              # étapes 1 et 2 : les trois gadgets
python3 xp/2_3_ttest/xp.py --and        # un seul gadget (--xor, --and, --or)
python3 xp/2_3_ttest/xp.py --control    # étape 2 : le contrôle random-vs-random
python3 xp/2_3_ttest/xp.py --specific   # étape 3 : un test t spécifique
```

Le script compile le programme de `sw/`, programme le FPGA avec
`bit/2_3_ttest.bit` (bootloader, RAM vide, cache désactivé), charge le
programme par le bootloader, puis capture les traces. Les courbes sont dans
`trace/*.png`.

## Le programme

Le programme reçoit deux opérandes, calcule le gadget de la commande avec le
trigger (IO4) à 1, puis renvoie le résultat (`sw/main/ops.c`).

| Commande | Gadget |
|----------|--------|
| `X` a b | `xor_plain` : `a ^ b` |
| `A` a b | `and_plain` : `a & b` |
| `O` a b | `or_plain` : `a \| b` |

Les opérandes et le résultat passent par les registres du cœur : leur poids de
Hamming influe sur la consommation (on l'a vu en 2_0). C'est cette dépendance
que le test t détecte. Il n'y a pas de secret ici : le test t mesure la
**présence** d'une fuite, ce qui servira ensuite à vérifier les versions
masquées (TP 2_4).

## Avancement

Chaque partie à compléter est marquée par un commentaire `<TODO N>`, où `N`
est le numéro de l'étape : une fois la partie terminée, le remplacer par
`<DONE N>`, en gardant le numéro. La dernière ligne affichée par le script
donne l'avancement et la prochaine partie à faire, dans l'ordre des étapes ;
`python3 xp/2_3_ttest/xp.py --progress` liste toutes les parties, faites ou
non.

## Étapes

### Étape 1 : acquérir les deux classes

Compléter `acquire()` dans `xp.py` : pour un gadget donné, capturer `N` traces
de la classe fixe (l'entrée `(A_FIX, B_FIX)`) et `N` de la classe aléatoire,
**dans un ordre aléatoire entrelacé**. L'entrelacement est important : si l'on
capturait toute une classe puis toute l'autre, une lente dérive du banc
(température, etc.) entre les deux blocs ressemblerait à une différence entre
les classes et donnerait un faux positif. En entrelaçant, la dérive touche les
deux classes de la même façon. Puis :

```
python3 xp/2_3_ttest/xp.py
```

Le script traite les trois gadgets et affiche, pour chacun, de combien les
moyennes des deux classes diffèrent (comme la différence de moyennes de 2_0).

**À valider :** l'acquisition est entrelacée, et les deux classes ont des
moyennes différentes. Pourquoi l'entrelacement évite-t-il des faux positifs ?

### Étape 2 : le test t

La différence des moyennes ne dit pas si l'écart est significatif ou s'il tient
au bruit. Le t de Welch le normalise par le bruit des deux classes.

Compléter `t_test()` dans `xp.py` : à chaque instant, la différence des deux
moyennes divisée par l'erreur type combinée `√(var0/n0 + var1/n1)` (variances
avec `ddof=1`). Puis relancer `python3 xp/2_3_ttest/xp.py`. Pour chaque gadget,
le script affiche le `max |t|`, l'évolution avec le nombre de traces, et trace
la courbe dans `trace/<gadget>.png`. Les trois gadgets doivent fuir.

Le **contrôle** confirme la méthode : deux jeux **aléatoires** ne devraient pas
différer, donc `|t|` doit rester sous 4,5.

```
python3 xp/2_3_ttest/xp.py --control
```

**À valider :** `max |t|` de chaque gadget (fuite détectée), le contrôle sous
4,5, et combien de traces suffisent à dépasser 4,5. Pourquoi le `and` fuit-il
moins que le `xor` ? Le test t vous donne-t-il une valeur secrète, ou
seulement la présence d'une fuite ?

### Étape 3 : le test t spécifique

Le test fixed-vs-random est **non spécifique** : il détecte une fuite sans dire
de quelle valeur. Un test t **spécifique** cible une valeur intermédiaire
précise : on regroupe des traces aléatoires selon **un bit** d'un intermédiaire
que l'on calcule (ici un bit de `a ^ b`), et on compare les deux groupes.

Compléter `partition()` dans `xp.py` : séparer les traces selon le bit choisi
de `a ^ b`. Puis :

```
python3 xp/2_3_ttest/xp.py --specific
```

**À valider :** le `max |t|` du test spécifique (la fuite de ce bit est-elle
détectée ?), et pourquoi il est plus faible que le test non spécifique.
