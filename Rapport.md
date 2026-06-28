# Projet de Rattrapage : Moteur de Recommandation d'Offres d'Emploi

Cours : CSC 4538 - Introduction à la science des données 

AMDOUNI Firiel

---

## Exercice 1 - Collecte des données (Web Scraping)

**1. Méthodologie de ciblage**  
Pour le scraping, je n’ai pas pris les classes CSS comme repère principal, parce qu’elles peuvent changer d’une session à l’autre et devenir instables. J’ai donc préféré m’appuyer sur la structure HTML la plus fiable, en particulier le bloc `div` qui porte l’attribut `data-ref`. Cet attribut me sert d’identifiant d’offre. À l’intérieur de ce bloc, je récupère le titre via la balise `h2`, la description à partir du contenu visible de la carte, et le salaire à partir du bloc de rémunération. Ce choix est plus robuste que de dépendre uniquement des noms de classes CSS.

**2. Gestion de la pagination**  
Le paramètre de pagination à utiliser est `p` et non `page`. Je commence à `p = 1`, puis j’incrémente le numéro de page jusqu’à ce qu’aucune offre ne soit trouvée. Le script s’arrête donc automatiquement à la dernière page disponible. Pour mon identifiant, l’extraction couvre 8 pages.

**3. Volumétrie**  
J’ai extrait au total 150 offres pour l’identifiant `famdouni`.

**4. Extrait des données**  
Les deux premières offres extraites dans `outputs/raw_jobs.json` sont :

```json
[
  {
    "id_offre": "famdouni_1",
    "titre": "Ingénieur Big Data",
    "description": "Rejoignez notre pôle R&D pour concevoir les architectures logicielles de demain. Votre mission principale sera d'analyser nos données et de développer des solutions basées sur regex, git, nosql. La connaissance de les expressions régulières fera la différence lors des entretiens.",
    "salaire_brut": "Rémunération : Rémunération : 38600 EUR"
  },
  {
    "id_offre": "famdouni_2",
    "titre": "Spécialiste Traitement du Langage",
    "description": "Rejoignez notre pôle R&D pour concevoir les architectures logicielles de demain. Vous participerez à la refonte de notre système central. Stack technique exigée : numpy, git, transformers. La connaissance de le scraping web fera la différence lors des entretiens.",
    "salaire_brut": "Rémunération : 61k€"
  }
]
```

---

## Exercice 2 - Nettoyage et Normalisation (NLP)

**1. Expression régulière**  
J’ai utilisé l’expression régulière suivante pour extraire les montants dans les différents formats de salaire :

```python
SALARY_REGEX = re.compile(r"(\d+(?:[.,]\d+)?)\s*([kK])?")
```

Le premier groupe (\d+(?:[.,]\d+)?) capture la partie numérique du salaire, avec ou sans décimales.
Le second groupe ([kK])? capture éventuellement un k ou K, qui signifie “milliers”.
Ensuite, si ce k est présent, je multiplie la valeur par 1000.
Cette logique permet de traiter plusieurs formats rencontrés dans les annonces, par exemple 61k€, 37 K euros, 71300 euros ou Package : 46900 €/an.

**2. Choix des outils NLP**
J’ai utilisé la bibliothèque NLTK pour récupérer la liste des stopwords français avec `stopwords.words("french")`.
Pour la tokenisation, j’ai gardé une méthode simple et contrôlée, car les descriptions sont assez courtes et répétitives. Le pipeline suit donc les étapes suivantes : mise en minuscules, suppression de la ponctuation, découpage en tokens avec `split()`, retrait des stopwords, puis filtrage des mots trop génériques.

J’ai choisi NLTK parce que c’est léger, suffisant pour ce type de nettoyage lexical, et plus simple qu’un modèle spaCy pour ce projet. Pour ce contexte, je voulais surtout une tokenisation propre et lisible avant le calcul TF-IDF.

**3. Analyse d’erreur**
Description originale de l’offre famdouni_1 :

```
Rejoignez notre pôle R&D pour concevoir les architectures logicielles de demain. Votre mission principale sera d'analyser nos données et de développer des solutions basées sur regex, git, nosql. La connaissance de les expressions régulières fera la différence lors des entretiens.
```

Tokens obtenus après nettoyage :

```json
[
  "rejoignez",
  "pôle",
  "concevoir",
  "architectures",
  "logicielles",
  "demain",
  "mission",
  "principale",
  "analyser",
  "données",
  "développer",
  "solutions",
  "basées",
  "regex",
  "git",
  "nosql",
  "connaissance",
  "expressions",
  "régulières",
  "fera",
  "différence",
  "lors",
  "entretiens"
]
```

Le nettoyage est globalement bon. Les mots de liaison et les formes trop générales ont bien été retirés, tandis que les mots techniques utiles restent conservés.
On remarque quand même qu’il reste quelques termes assez génériques comme mission, principale, connaissance ou différence, qui ne sont pas vraiment des compétences métier.
À l’inverse, le traitement ne supprime pas de mot important ici : regex, git, nosql et architectures sont bien conservés, ce qui est utile pour la suite du projet.

**4. Résultat obtenu**
Le fichier `outputs/cleaned_jobs.json` contient pour chaque offre :

- `id_offre`
- `titre`
- `salaire_num`
- `tokens_description`

Exemple :

```json
{
  "id_offre": "famdouni_1",
  "titre": "Ingénieur Big Data",
  "salaire_num": 38600,
  "tokens_description": [
    "rejoignez",
    "pôle",
    "concevoir",
    "architectures",
    "logicielles",
    "demain",
    "mission",
    "principale",
    "analyser",
    "données"
  ]
}
```

---

## Exercice 3 - Indexation TF-IDF et Recommandation

**1. Construction de l’index TF-IDF**  
À partir du fichier `outputs/cleaned_jobs.json`, chaque offre est représentée comme un document de tokens. J’ai ensuite construit un index TF-IDF pour mesurer l’importance de chaque mot dans chaque offre.

Les formules utilisées sont :

$$
idf(t) = \ln\left(\frac{N}{df(t)}\right)
$$

$$
tfidf(t,d) = \log(1 + tf(t,d)) \times idf(t)
$$

où :
- $N$ est le nombre total d’offres,
- $df(t)$ est le nombre d’offres dans lesquelles le token $t$ apparaît,
- $tf(t,d)$ est le nombre d’occurrences du token $t$ dans le document $d$.

Cette approche permet de donner plus de poids aux mots spécifiques d’une offre, et moins de poids aux mots trop fréquents dans tout le corpus.

**Détail d'un calcul : le mot "python"**

Pour illustrer le calcul du TF-IDF avec des chiffres réels, prenons le mot `python` dans l'offre `famdouni_4`.

- **TF (Term Frequency)** : dans `famdouni_4`, le mot `python` apparaît 1 fois.  
  $$tf = 1$$
  Avec la pondération logarithmique utilisée dans le script :  
  $$\log(1 + tf) = \log(2) \approx 0.6931$$

- **DF (Document Frequency)** : d'après l'index `tfidf_index.json`, le mot `python` apparaît dans 23 offres sur 150.  
  $$df(python) = 23$$

- **IDF (Inverse Document Frequency)** :  
  $$idf(python) = \ln\left(\frac{N}{df(python)}\right) = \ln\left(\frac{150}{23}\right) = \ln(6.5217) \approx 1.8749$$

- **TF-IDF final** :  
  $$tfidf(python, famdouni\_4) = \log(1 + tf) \times idf = 0.6931 \times 1.8749 \approx 1.2997$$

On retrouve bien cette valeur dans `outputs/tfidf_index.json` :

```json
"python": {
  "famdouni_4": 1.299749
}
```

**2. Principe de la recommandation**  
Une fois les documents vectorisés, j’ai défini trois profils cibles :
- un profil orienté data,
- un profil orienté NLP,
- un profil orienté backend Python.

Chaque profil est représenté par un petit ensemble de compétences, puis transformé en vecteur avec les mêmes poids IDF que les offres.  
La similarité entre un profil et une offre est ensuite calculée avec la similarité cosinus :

$$
\cos(\theta) = \frac{u \cdot v}{\|u\|\|v\|}
$$

Plus le score est élevé, plus l’offre est proche du profil. Le système retourne ensuite les 3 offres les plus proches pour chaque profil.

**3. Résultats obtenus**  

Pour le profil data, les trois meilleures recommandations sont :
- `famdouni_59` avec un score de `0.3322`
- `famdouni_94` avec un score de `0.311`
- `famdouni_142` avec un score de `0.23`

Ces résultats sont cohérents avec un profil data, car ils correspondent à des offres qui contiennent plusieurs mots-clés liés à la data, au cloud ou à l’analyse de données.

Pour le profil NLP, les trois meilleures recommandations sont :
- `famdouni_37` avec un score de `0.3426`
- `famdouni_146` avec un score de `0.2939`
- `famdouni_111` avec un score de `0.2844`

Ce classement est pertinent car ces offres contiennent des termes proches du profil, comme `python`, `regex`, `nlp`, `transformers` ou `pytorch`.  
Le meilleur score revient ici à `famdouni_37`, ce qui montre que l’offre partage plusieurs mots-clés forts avec le profil.

Pour le profil backend, les trois meilleures recommandations sont :
- `famdouni_131` avec un score de `0.3901`
- `famdouni_31` avec un score de `0.3364`
- `famdouni_32` avec un score de `0.3315`

Ce résultat est également cohérent, car ces offres sont proches d’un profil technique orienté Python, API, script et automatisation.


**Analyse détaillée du Top 3 - Profil NLP**

Le profil NLP est défini par les compétences suivantes : `python`, `transformers`, `nlp`, `pytorch`, `regex`.

| Rang | Offre | Score | Titre |
|------|-------|-------|-------|
| 1 | `famdouni_37` | 0.3426 | Développeur Python |
| 2 | `famdouni_146` | 0.2939 | Développeur Backend |
| 3 | `famdouni_111` | 0.2844 | Consultant BI |

**Offre `famdouni_37` (score : 0.3426)**

Description brute :
> "Envie d'un nouveau défi ? Venez apporter votre expertise technique au sein de notre DSI. Au quotidien, vous manipulerez transformers, fastapi, spacy, regex, pytorch pour extraire de la valeur de nos corpus textuels massifs. Vous serez également amené à monter en compétence sur les expressions régulières."

→ **Analyse** : Cette offre est très pertinente pour le profil NLP. Elle contient 4 des 5 mots-clés du profil : `transformers`, `regex`, `pytorch`, et mentionne "expressions régulières" (lié à `regex`). Le score élevé de 0.3426 reflète cette forte correspondance. Seul le mot `nlp` n'apparaît pas explicitement, mais `transformers` et `pytorch` sont des outils typiquement utilisés en NLP.

**Offre `famdouni_146` (score : 0.2939)**

Description brute :
> "Startup innovante, nous avons besoin de vos compétences pour disrupter notre secteur. Votre mission principale sera d'analyser nos données et de développer des solutions basées sur regex, numpy, nlp, java, transformers, scala. Vous serez également amené à monter en compétence sur l'analyse de réseau."

→ **Analyse** : Cette offre contient 3 des 5 mots-clés : `regex`, `nlp` et `transformers`. Le score de 0.2939 est cohérent, bien qu'un peu inférieur à la première offre qui en contenait 4. La présence de `numpy` et `java` n'est pas directement liée au profil NLP mais n'affecte pas négativement le score.

**Offre `famdouni_111` (score : 0.2844)**

Description brute :
> "Nous recherchons un profil talentueux pour rejoindre notre équipe en pleine croissance. Vous participerez à la refonte de notre système central. Stack technique exigée : aws, nlp, transformers, mongodb, regex, django. Vous serez également amené à monter en compétence sur le scraping web."

→ **Analyse** : Cette offre contient également 3 des 5 mots-clés : `nlp`, `transformers` et `regex`. Le score de 0.2844 est légèrement inférieur à `famdouni_146`, ce qui s'explique par le fait que les mots-clés sont présents mais avec moins de poids relatif dans le document (le texte est plus long, donc les termes sont moins concentrés).

**Avis critique global** : Les trois recommandations sont pertinentes car elles partagent toutes au moins 3 mots-clés avec le profil NLP. La première offre (`famdouni_37`) est la plus cohérente avec 4 mots-clés sur 5. La limite principale du TF-IDF est qu'il reste une approche lexicale, une offre qui parlerait de "deep learning" ou "LLM" sans mentionner `pytorch` ou `transformers` ne serait pas détectée, même si le contenu est sémantiquement très proche du profil NLP.

**4. Analyse des résultats**  
L’approche TF-IDF fonctionne bien pour ce projet parce qu’elle repère les offres qui partagent explicitement des mots importants avec un profil donné.  
Elle est simple à expliquer, facile à reproduire et adaptée à des descriptions d’offres courtes.  
Sa limite principale est qu’elle reste lexicale, elle ne comprend pas les synonymes ni les équivalences sémantiques. Par exemple, une offre qui parle de `deep learning` sans mentionner `pytorch` ne sera pas forcément bien rapprochée d’un profil NLP.

**5. Fichiers produits**  
Le script génère :
- `outputs/tfidf_index.json` pour l’index TF-IDF,
- `outputs/recommendations.json` pour les recommandations finales.

**6. Conclusion**  
Ce moteur de recommandation permet d’ordonner les offres selon leur proximité avec un profil de compétences. Sur mes données, les résultats obtenus sont cohérents et montrent que le classement repose bien sur les mots-clés réellement présents dans les annonces.

---