# TP 2_4_mask : les gadgets masqués

Cinquième TP de la série sur les canaux auxiliaires par la consommation. Le TP
2_3 a montré, avec le test t, que les gadgets `xor`, `and` et `or` non
protégés fuient la donnée qu'ils traitent. Ici on les **protège** par le
**masquage booléen**, et on vérifie avec le même test t que la fuite du premier
ordre disparaît.

On verra aussi qu'une **mauvaise implémentation** (sans le masque frais) laisse
une fuite : le masquage ne tolère pas l'à-peu-près.

## Théorie : masquer les gadgets

### Le masquage booléen

On scinde chaque valeur sensible `x` en deux **parts** :

```
x = x0 ^ x1,   x0 tirée au hasard,   x1 = x ^ x0
```

Chaque part, seule, est uniformément aléatoire et **indépendante** de `x` : sa
consommation ne dit rien du secret. Il faut combiner les **deux** parts pour
retrouver `x`. Un attaquant du premier ordre, qui n'observe la fuite que d'une
valeur à la fois, est donc aveugle — à condition qu'aucune valeur intermédiaire
du calcul ne dépende de `x` à elle seule.

Un gadget masqué reçoit les parts `a0`, `a1` de `a` et `b0`, `b1` de `b`, et
calcule deux parts `c0` et `c1` du résultat, telles que `c0 ^ c1` soit le
résultat de l'opération (`a ^ b`, `a & b` ou `a | b`). Il doit le faire
**sans jamais** former une valeur qui dépende de `a`, `b` ou `c` en clair : ni
dans `c0` et `c1`, ni dans aucun calcul intermédiaire.

Deux règles permettent de juger une valeur intermédiaire :

- une valeur qui ne contient qu'**une seule part** de chaque secret (par
  exemple `a0`, `b1`, ou une combinaison de `a0` et de `b1`) est indépendante
  de `a` et de `b`, car ces parts sont aléatoires et indépendantes entre elles ;
- une valeur qui combine les **deux parts** d'un même secret, ou qui peut se
  réécrire avec `a` ou `b`, en dépend : son poids de Hamming peut fuir le
  secret.

Les calculs se font avec les règles de l'algèbre booléenne, appliquées bit à
bit sur des mots de 32 bits :

| Propriété | Égalité |
|-----------|---------|
| Élément neutre et involution du `xor` | `x ^ 0 = x`, `x ^ x = 0` |
| Commutativité et associativité | `x ^ y = y ^ x`, `(x ^ y) ^ z = x ^ (y ^ z)`, de même pour `&` |
| Distributivité du `and` sur le `xor` | `x & (y ^ z) = (x & y) ^ (x & z)` |
| Complément | `~x = x ^ 0xffffffff` |

Les équations des gadgets sont à établir sur papier, avant d'écrire le code
(étapes 1 à 3) : c'est l'objet des exercices suivants.

### Exercice 0 : `xor` masqué

Exprimer `c0` et `c1` à partir de `a0`, `a1`, `b0` et `b1`. Vérifier que
`c0 ^ c1 = a ^ b`, et qu'aucune valeur calculée ne dépend de `a` ou de `b` en
clair.

*Indice :* remplacer `a` et `b` par leurs parts dans `a ^ b`, puis regrouper
les termes avec l'associativité et la commutativité du `xor`.

### Exercice 1 : `and` masqué

Développer `a & b` en fonction des parts, puis répartir les termes obtenus
entre `c0` et `c1`. Vérifier que `c0 ^ c1 = a & b`.

*Indice :* le `and` n'est pas linéaire. La distributivité du `and` sur le
`xor` fait apparaître des **termes croisés**, qui mélangent une part de `a` et
une part de `b` d'indices différents.

### Exercice 2 : `and` masqué sécurisé

Analyser la proposition précédente : chaque calcul intermédiaire est-il
réellement indépendant du poids de Hamming de `a` et `b` ? Proposer une
alternative avec une valeur aléatoire supplémentaire, le masque frais `r`, tiré
au hasard à chaque appel : exprimer `c0` et `c1`, et préciser l'ordre dans
lequel les calculs intermédiaires doivent être faits.

*Indice :* simplifier chaque part proposée à l'exercice 1 avec la
distributivité. `r` doit s'annuler dans `c0 ^ c1`. En écrivant le calcul comme
une suite d'opérations à deux opérandes, chaque terme croisé doit être déjà
masqué par `r` au moment où il est ajouté.

Ce gadget est connu sous le nom d'**ISW** (Ishai, Sahai et Wagner, *Private
Circuits: Securing Hardware against Probing Attacks*, CRYPTO 2003).

### Exercice 3 : `or` masqué

Exprimer `c0` et `c1` pour `a | b`, en réutilisant le `and` masqué de
l'exercice 2.

*Indice :* par le théorème de De Morgan ; pour complémenter une valeur
masquée, il suffit de complémenter une seule de ses parts. Une autre identité
donne aussi le `or` à partir du `and` et du `xor` : comparer `a | b` et
`a ^ b` bit à bit.

### Exercice 4 : transition

Ces calculs sont sûrs au premier ordre **en théorie**, si chaque valeur
intermédiaire est indépendante des secrets. Sur un vrai processeur, il reste
un piège : les **deux parts d'une même valeur** peuvent passer l'une après
l'autre par le **même registre**. Que se passe-t-il si, dans un registre, `c1`
est écrit à la place de `c0` ?

*Indice :* la distance de Hamming `HD(x, y)` est le nombre de bits qui changent
entre deux valeurs. Comparer `HD(c0, c1)` au poids de Hamming `HW(c)`.

C'est une **fuite en transition**. Pour l'éviter, deux parts ne doivent pas
s'écraser l'une l'autre dans un registre ou un signal. Dans `sw/main/mask.c`,
la barrière `__asm__ volatile ("" ::: "memory");`, déjà placée entre
l'écriture de `c0` et celle de `c1`, force l'écriture de la première part en
mémoire avant le calcul de la seconde : sans elle, le compilateur regrouperait
les calculs, et les deux parts se suivraient dans le registre de résultat du
cœur.

### Exercice 5 : microarchitecture

En quoi la microarchitecture d'un processeur influe-t-elle directement sur
l'apparition de fuites en transition ? Considérer deux processeurs aux
mécanismes différents (profondeur du pipeline, registres internes, etc.).

## Mise en route

Prérequis : ceux de 0_2_boot (paquet `chipwhisperer`, Husky et carte
CW312T-A35, compilateur RISC-V `riscv64-unknown-elf-gcc` dans le `PATH`), et
les paquets `numpy` et `matplotlib`. Depuis la racine du dépôt :

```
python3 xp/2_4_mask/xp.py            # les trois gadgets masqués
python3 xp/2_4_mask/xp.py --and      # un seul (--xor, --and, --or)
python3 xp/2_4_mask/xp.py --broken   # le and sans masque frais (il fuit)
```

Le script génère des **parts fraîches à chaque trace** (donc aléatoires dans
les deux classes du test t), envoie `a0 a1 b0 b1 r` au gadget, récupère `c0 c1`
et vérifie que `c0 ^ c1` vaut bien l'opération non masquée. Puis il lance le
test t fixed-vs-random sur le **secret** `(a, b)` : si le masquage est correct,
`|t|` reste sous 4,5.

## Le programme

| Commande | Gadget |
|----------|--------|
| `X` a0 a1 b0 b1 r | `xor_masked` : `xor` masqué |
| `A` a0 a1 b0 b1 r | `and_masked` : `and` masqué (ISW) |
| `O` a0 a1 b0 b1 r | `or_masked` : `or` masqué |
| `a` a0 a1 b0 b1 r | `and_broken` : `and` sans masque frais (fourni, il fuit) |

Les gadgets sont dans `sw/main/mask.c`. `and_broken` est fourni pour la
comparaison. Les barrières `asm` gardent l'ordre des opérations tel qu'écrit
(sinon le compilateur pourrait simplifier le masque frais).

## Avancement

Chaque gadget à écrire est marqué `<TODO N>` dans `sw/main/mask.c`. Une fois
fait, remplacer par `<DONE N>`. `python3 xp/2_4_mask/xp.py --progress` liste les
parties.

## Étapes

### Étape 1 : le `xor` masqué

Écrire `xor_masked()` dans `sw/main/mask.c`, à partir de l'exercice 0,
puis :

```
python3 xp/2_4_mask/xp.py --xor
```

**À valider :** le gadget est correct (`c0^c1 = a^b`) et `max |t| < 4,5` : pas
de fuite. Pourquoi le `xor` n'a-t-il pas besoin de masque frais ?

### Étape 2 : le `and` masqué (ISW) et la variante cassée

Écrire `and_masked()`, le gadget ISW de l'exercice 2, puis :

```
python3 xp/2_4_mask/xp.py --and
python3 xp/2_4_mask/xp.py --broken
```

Le `and` masqué doit passer (`|t| < 4,5`). La variante cassée `and_broken`
(fournie), sans masque frais, doit **fuir** (`|t| > 4,5`).

Dans `lst/2_4_mask.lst`, vérifier que les `xor` de `and_masked` suivent
l'ordre de l'exercice 2. Le compilateur peut calculer les produits `&` à
l'avance, l'un après l'autre : est-ce sans risque (exercice 5) ?

Un `|t|` sous 4,5 signifie seulement qu'aucune fuite n'est visible avec 2000
traces par classe : le `|t|` d'une fuite croît comme la racine carrée du
nombre de traces. Une fuite faible, par exemple due à l'ordre des instructions
choisi par le compilateur, n'apparaît qu'avec plus de traces. Pour s'en
assurer, augmenter `N`, le nombre de traces par classe, en tête de `xp.py` : à
20 000, la capture dure dix fois plus longtemps.

**À valider :** le `and` masqué ne fuit pas, le cassé fuit. Quelle valeur
intermédiaire fuit dans le cassé, et comment le masque frais `r` l'en empêche ?

### Étape 3 : le `or` masqué

Écrire `or_masked()`, à partir de l'exercice 3, puis :

```
python3 xp/2_4_mask/xp.py --or
```

**À valider :** le gadget est correct et ne fuit pas. Combien de `and` masqués
coûte un `or` masqué ? Un masquage correct supprime la fuite du **premier
ordre** ; en combinant plusieurs instants, un attaquant d'ordre supérieur peut
encore trouver une fuite (hors de ce TP).
