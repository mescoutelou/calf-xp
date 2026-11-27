# TP 2_2_spa : SPA sur une exponentiation modulaire

Troisième TP de la série sur les canaux auxiliaires par la consommation. On
attaque une exponentiation modulaire `y = x^e mod P`, le cœur d'un
déchiffrement RSA, dont l'exposant `e` est secret. L'algorithme
« square-and-multiply » parcourt les bits de `e` : à chaque bit il élève au
carré, et multiplie par `x` seulement si le bit vaut 1. La suite d'opérations,
donc la trace de consommation, dépend des bits de l'exposant.

On retrouve `e` **bit à bit**, avec la même idée qu'au TP 2_1 (mot de passe) :
pour une base `x` fixée, deux exposants qui partagent leurs bits de poids fort
exécutent exactement les mêmes opérations sur les mêmes valeurs **jusqu'au
premier bit qui diffère**. Leurs traces sont donc identiques jusqu'à ce
point, puis divergent. En comparant la trace d'un exposant choisi à celle de
l'exposant secret (la **référence**), le point de divergence révèle le premier
bit où ils diffèrent.

On n'exploite que la **consommation** (la forme de la trace), jamais la durée.

## Mise en route

Prérequis : ceux de 0_2_boot (paquet `chipwhisperer`, Husky et carte
CW312T-A35, compilateur RISC-V `riscv64-unknown-elf-gcc` dans le `PATH`), et
les paquets `numpy` et `matplotlib`. Depuis la racine du dépôt :

```
python3 xp/2_2_spa/xp.py              # étape 1 : la divergence au bit de poids fort
python3 xp/2_2_spa/xp.py --recover    # étape 2 : tout l'exposant
python3 xp/2_2_spa/xp.py --always     # étape 3 : always-multiply ne suffit pas
```

Le script compile le programme de `sw/`, programme le FPGA avec
`bit/2_2_spa.bit` (bootloader, RAM vide, cache désactivé), charge le programme
par le bootloader, puis attaque. Les courbes sont dans `trace/*.png`.

## Le programme

Le programme reçoit une commande, calcule une exponentiation avec le trigger
(IO4) à 1, puis renvoie `y`. L'exposant secret est dans le registre `KEY_0`,
fixé à la fabrication du bitstream : il n'apparaît dans aucun fichier source.
La base `x` est toujours la même (`X` dans `xp.py`).

| Commande | Calcul |
|----------|--------|
| `E` x e | `modexp(x, e)` : exposant `e` envoyé par l'hôte (connu) |
| `K` x | `modexp(x, KEY_0)` : exposant secret (la référence) |
| `e` x e, `k` x | les mêmes avec `modexp_always` (flot constant) |

L'attaquant choisit l'exposant des commandes `E`/`e` et observe la trace. La
commande `K` calcule avec le secret sans jamais le révéler : c'est tout ce
dont l'attaque a besoin.

## Avancement

Chaque partie à compléter est marquée par un commentaire `<TODO N>`, où `N`
est le numéro de l'étape : une fois la partie terminée, le remplacer par
`<DONE N>`, en gardant le numéro. La dernière ligne affichée par le script
donne l'avancement et la prochaine partie à faire, dans l'ordre des étapes ;
`python3 xp/2_2_spa/xp.py --progress` liste toutes les parties, faites ou
non.

## Étapes

### Étape 1 : le point de divergence

Le script capture la trace de l'exposant secret (`K`), et deux traces d'essais
pour le bit de poids fort : l'un avec ce bit à 0, l'autre à 1 (le reste à 0).
L'essai dont le bit est le bon partage un préfixe plus long avec le secret,
donc sa trace **colle plus longtemps** à la référence avant de diverger.

Compléter `divergence()` dans `xp.py` : renvoyer le premier échantillon (après
le chargement de l'exposant, `SKIP`) où la trace s'écarte durablement de la
référence. Mesurer la distance moyenne sur une fenêtre `WINDOW` vers l'avant :
cela ignore les pics étroits, là où la seule **valeur** de l'exposant (dans un
registre) diffère, et ne garde que la divergence durable du calcul. Puis :

```
python3 xp/2_2_spa/xp.py
```

Le script affiche le bit de poids fort trouvé et trace les deux distances dans
`trace/bit.png`.

**À valider :** le bit de poids fort, et sur `trace/bit.png` les deux points de
divergence. Pourquoi le bon essai colle-t-il plus longtemps ? À quoi
correspondent les petits pics avant la vraie divergence ?

### Étape 2 : retrouver tout l'exposant

Une fois un bit connu, on le fixe et on attaque le suivant : le préfixe commun
s'allonge, et le point de divergence recule.

Compléter `recover_exponent()` dans `xp.py` : capturer la référence, puis pour
chaque bit du plus fort au plus faible, former les deux essais (bits déjà
trouvés, le bit courant à 0 ou 1, les bits plus faibles à 0), et garder la
valeur dont la trace diverge le plus tard. Puis :

```
python3 xp/2_2_spa/xp.py --recover
```

Le script retrouve l'exposant et vérifie qu'il redonne le résultat `y` du
secret.

**À valider :** l'exposant retrouvé, et le nombre de traces (à comparer aux
2^32 d'une recherche exhaustive sur un exposant de 32 bits).

### Étape 3 : always-multiply ne suffit pas

Au TP 2_1, un flot constant supprimait la fuite. Ici, la parade naturelle est
`modexp_always` : faire **toujours** le carré et la multiplication, et garder
le bon résultat par un masque, pour que la suite d'opérations ne dépende plus
de l'exposant. Elle arrête la SPA classique (lire les opérations sur une seule
trace). Mais :

```
python3 xp/2_2_spa/xp.py --always
```

refait l'étape 1 sur `modexp_always` (commandes `k`/`e`) et montre que la
divergence **est toujours là**.

**À valider :** la divergence persiste. Pourquoi ? (Indice : la valeur `r`
accumulée dépend encore des bits de l'exposant, même si les opérations sont
les mêmes.) Quelle parade faudrait-il alors ? La vraie défense contre cette
attaque comparative est le *blinding* : randomiser la base ou l'exposant à
chaque appel (par exemple `e' = e + k·(P−1)` avec `k` tiré au hasard, qui
donne le même résultat car `x^(P−1) = 1 mod P` ; `e'` peut dépasser 32 bits,
et `modexp` devrait alors en parcourir plus), pour que la référence ne soit jamais
deux fois la même et qu'aucune comparaison ne soit possible. Le
masquage, étudié au TP 2_4, repose sur la même idée de randomisation.
