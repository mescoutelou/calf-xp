# TP 2_0_trace : première trace de consommation

Premier TP de la série sur les canaux auxiliaires par la consommation. Le
Husky mesure la consommation du FPGA pendant que CALF exécute des blocs
d'instructions connus. L'ADC du Husky est cadencé par la même horloge que le
cœur (HS2), à 4 échantillons par cycle (`sca.ADC_MUL`) : un échantillon de la
trace correspond à un instant précis d'un cycle du cœur.

Le but est de savoir lire une trace avant de l'attaquer :

1. régler la fenêtre d'acquisition à partir du programme ;
2. retrouver les blocs d'instructions dans la trace, au cycle près ;
3. ajouter son propre bloc et le retrouver ;
4. mesurer le bruit et son effet sur une moyenne ;
5. voir où la trace dépend de la donnée traitée.

## Mise en route

Prérequis : ceux de 0_2_boot (paquet `chipwhisperer`, Husky et carte
CW312T-A35, compilateur RISC-V `riscv64-unknown-elf-gcc` dans le `PATH`), et
les paquets `numpy` et `matplotlib`. Depuis la racine du dépôt :

```
python3 xp/2_0_trace/xp.py
```

Le script compile le programme de `sw/`, programme le FPGA avec
`bit/2_0_trace.bit` (bootloader, RAM vide, cache désactivé), charge le
programme par le bootloader, puis capture les traces. Les courbes sont dans
`trace/*.png`, les traces dans `trace/*.npz`. L'option `--reuse` relit les
traces de la dernière capture au lieu d'en capturer de nouvelles : utile pour
mettre au point l'analyse (étapes 4 et 5) sans la carte.

## Le programme

Pour chaque mot `x` de 32 bits reçu (little-endian, 9600 bauds), le programme
appelle `blocks(x)` (`sw/main/blocks.S`) et renvoie `x`, relu en mémoire.
`blocks` met le trigger (bit 3 du GPIO, IO4) à 1, exécute les blocs, puis le
remet à 0 :

| Bloc | Instructions | Dépend de `x` |
|------|--------------|---------------|
| A | 8 `nop` | non |
| B | 8 `add a1, a1, a0` | oui |
| C | 4 fois `sw a0, 12(sp)` puis `lw a2, 12(sp)` | oui |
| D | le vôtre (étape 3) | à vous de voir |
| fin | 4 `nop`, puis le `sw` qui remet le trigger à 0 | non |

Les blocs sont écrits en assembleur pour que le compilateur les garde tels
quels. Le cœur n'a pas de pipeline : une instruction se termine avant que la
suivante commence. Son coût dépend de sa classe :

| Classe | Cycles | États |
|--------|--------|-------|
| ALU (`add`, `xor`, `nop`, ...) | 5 | IF0 IF1 ID ALU WB |
| `lw`, `sw` | 7 | IF0 IF1 ID AG MA0 MA1 WB |

Le Husky commence la capture sur le front montant du trigger, pendant le `sw`
qui le met à 1 : l'échantillon `s` est dans le cycle `s / 4` après ce front.

## Avancement

Chaque partie à compléter est marquée par un commentaire `<TODO N>`, où `N`
est le numéro de l'étape : une fois la partie terminée, le remplacer par
`<DONE N>`, en gardant le numéro. La dernière ligne affichée par le script
donne l'avancement et la prochaine partie à faire, dans l'ordre des étapes ;
`python3 xp/2_0_trace/xp.py --progress` liste toutes les parties, faites ou
non.

## Étapes

### Étape 1 : la fenêtre d'acquisition

Le Husky capture `SAMPLES` échantillons à partir du front montant du trigger.
Trop court, la fin des blocs manque ; trop long, la capture et l'analyse sont
plus lentes.

- Dans `sw/main/blocks.S`, compter les instructions exécutées trigger à 1, et
  en déduire le nombre de cycles avec le tableau des coûts.
- Écrire `SAMPLES` dans `xp.py` : ce nombre de cycles, fois `sca.ADC_MUL`,
  avec une marge de quelques dizaines d'échantillons.
- Lancer le script. Il affiche la durée réelle du trigger à 1, mesurée par le
  Husky (`Trigger high: ... samples`), et l'indique si la fenêtre est trop
  courte. Il trace une trace seule dans `trace/single.png`.

**À valider :** le nombre de cycles calculé, comparé à la durée mesurée par le
Husky, et la valeur de `SAMPLES`.

### Étape 2 : retrouver les blocs

`trace/mean.png` est la moyenne de 50 traces du même `x` : le bruit y est
plus faible que sur `trace/single.png`.

- Repérer sur la moyenne le motif qui se répète à chaque instruction, et sa
  période en cycles pour chaque bloc.
- En déduire le cycle de début de chaque bloc et l'écrire dans `BLOCK_START`
  (`xp.py`). Le script les trace en pointillés sur les courbes : vérifier
  qu'ils tombent aux changements de motif.

**À valider :** les cycles de `BLOCK_START`, la période du motif dans chaque
bloc et son lien avec le coût des instructions. Les écarts entre les blocs
sont-ils ceux que donne le tableau des coûts ?

### Étape 3 : votre bloc

Écrire un bloc D dans `sw/main/blocks.S`, après `block_d:` : au moins deux
classes d'instructions, par exemple quelques `lw` puis quelques `xor`. Les
registres `a3` à `a5` sont libres ; `x` est dans `a0`, `8 * x` dans `a1` et
en mémoire à `12(sp)`.

- Prévoir son nombre de cycles, puis mettre à jour `SAMPLES` et
  `BLOCK_START` (`"D"` et `"end"`).
- Relancer le script et vérifier sur `trace/mean.png` que le bloc est là où
  vous l'attendiez.

**À valider :** le bloc, sa durée prévue et sa durée mesurée.

### Étape 4 : le bruit et la moyenne

Deux traces de la même opération ne sont pas identiques : le bruit de mesure
s'y ajoute. Une moyenne de `n` traces le réduit, d'un facteur `√n` si le bruit
est indépendant d'une trace à l'autre.

Compléter `noise_of_mean()` dans `xp.py` : découper les traces en groupes de
`n`, moyenner chaque groupe, puis calculer l'écart type entre les moyennes à
chaque échantillon, et le moyenner sur les échantillons. Puis :

```
python3 xp/2_0_trace/xp.py --noise
```

Le script capture 1000 traces du même `x`, affiche le bruit d'une moyenne
pour `n` de 1 à 100, comparé à `σ / √n` (`σ` : bruit d'une trace seule), et
le trace dans `trace/noise.png`.

**À valider :** le bruit d'une trace seule, et la courbe mesurée comparée à
`σ / √n`. Combien de traces faut-il moyenner pour diviser le bruit par 10 ?

### Étape 5 : la trace dépend de la donnée

On compare deux valeurs de `x` de poids de Hamming extrêmes : `0x00000000` et
`0xffffffff`, 500 traces chacune, capturées dans un ordre aléatoire.

Compléter `diff()` dans `xp.py` : la différence des moyennes des deux jeux de
traces, à chaque échantillon, et le seuil au-dessus duquel le bruit ne
l'explique pas, 3 écarts types de cette différence. Si les deux jeux ont `N0`
et `N1` traces, de variances `σ0²` et `σ1²` à cet échantillon, l'écart type de
la différence des moyennes est `√(σ0² / N0 + σ1² / N1)`. Puis :

```
python3 xp/2_0_trace/xp.py --diff
```

Le script affiche, bloc par bloc, le nombre d'échantillons au-dessus du seuil
et la plus grande différence, puis trace la différence et le seuil dans
`trace/diff.png`.

**À valider :** les blocs où la différence dépasse le seuil, et ceux où elle
ne le dépasse pas. Pourquoi le bloc A ne dépend-il pas de `x` ? À quels états
des instructions (tableau des coûts) se trouvent les plus grandes
différences ? Le signe de la différence : la consommation augmente-t-elle ou
diminue-t-elle avec le nombre de bits à 1 ?
