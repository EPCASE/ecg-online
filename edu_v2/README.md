# Edu-ECG V2 expérimentale

Ce module exécute une comparaison hors ligne. Il laisse intacts le serveur, les données
de référence, l’interface des parcours et les notes attribuées. Aucun appel de modèle,
aucune mise à jour des résultats et aucun envoi de copie. L’implémentation est distincte
des prototypes locaux évoqués pendant la conception.

## Exécution

À la racine du dépôt, utiliser Python 3.11 ou 3.12 dans l’environnement de l’application.

```sh
python -m unittest discover -s tests -p 'test_v2_*.py'
python -m edu_v2.replay --out ../relecture-archives
python -m edu_v2.replay --input ../export-prive.jsonl --out ../relecture-copies
```

Sans export, la commande rejoue uniquement les extractions du fichier d’évaluation
déjà présent dans le dépôt. Elle n’utilise aucune correction experte comme entrée.
Le dossier de sortie doit être nouveau et extérieur au dépôt. Le HTML autonome
et le JSON détaillé contiennent du texte libre. Les garder dans un espace privé.
Ne jamais ajouter les entrées, les sorties ou des identifiants réels au dépôt.

L’export est un fichier JSONL UTF-8. Chaque ligne est un objet. Exemple synthétique

```json
{"line":1,"session":"s1","horodatage":"2026-01-01T10:00:00","cas":28,"reponse":"BAV complet avec échappement.","score":100,"resolution_status":"SUCCESS","pipeline_version":"neuro-v1.3","mode":"parcours","parcours":"bav-foundations","phase":"mastery","indices_utilises":0}
```

Employer une clé de session pseudonyme stable, une ligne entière unique, des horaires
ISO triables dans le même fuseau et un score entier sur 100 ou null. Les champs de
parcours et d’aide sont facultatifs. Une valeur d’aide absente reste inconnue.

## Lire les différentes notes

- **Historique** reprend la note enregistrée quand elle est exploitable.
- **V1 rejouée** interroge dans un processus isolé le moteur du dépôt, en partant de la
  version p4-dev 43dc8af. Les identifiants et les polarités sont injectés dans leur ordre
  d’apparition. Le modèle d’extraction, la recherche, l’inférence, le rattrapage lexical
  et la génération de texte sont neutralisés pour cette comparaison.
- **V2** reçoit les mêmes assertions avec les extraits vérifiables. Elle applique ses
  propres règles de preuve, de révision, de crédit et d’exclusion. Le commentaire et la
  décision de parcours sont calculés à partir du résultat final.

La différence V2 moins V1 rejouée mesure l’effet de ces règles à concepts et polarités
communs. L’écart V1 rejouée moins V1 historique reste non attribuable sans l’état
complet du moteur historique. Une égalité entre ces deux notes ne prouve pas l’identité
des extractions. Le rejeu par archives complète la comparaison sur des extractions figées.

La série principale prend la première réponse non vide de chaque couple session et
cas sous neuro-v1.3, puis exige SUCCESS et écarte les sondes marquées et les textes
d’un caractère. Les autres saisies restent consultables. Un échec technique ou une
abstention ne devient jamais un zéro dans la comparaison.

## Paramètres à soumettre aux enseignants

Les critères positifs sont équipondérés après retrait des descriptifs neutres.
Le diagnostic explicite et ses sous-types valent 100 % du critère. Un parent
diagnostique proche vaut 50 %, une description plus générale 25 % et un diagnostic
voisin de certaines familles 30 %. Une hypothèse conserve 70 % du crédit.
Les équivalences et exceptions sont limitées dans rules.py et grader.py.

Pour les ECG 24, 25, 26, 28, 37 et 48, le diagnostic vaut 70 points et les arguments
30, répartis entre les groupes propres au cas. Pour les ECG 3, 8, 38 et 39,
une description sans crédit diagnostique peut rapporter jusqu’à 40 points.
Une contradiction pertinente plafonne à 40. Une exclusion A, B ou C plafonne
respectivement à 40, 70 ou 85. Seul le plafond le plus bas s’applique. Si aucun
critère diagnostique n’atteint 50 %, le plafond est de 40. Sans concept reconnu,
la V2 s’abstient. Une extraction partielle peut néanmoins produire un zéro erroné.

Le moteur reconnaît des formulations françaises explicites. Les fautes, dictées,
négations complexes et descriptions temporelles restent à contrôler. Les extraits
archivés ne sont surlignés que si le terme est retrouvé dans la réponse.
La validation de parcours simulée porte sur un essai sans aide. Elle ne modifie
aucun statut d’acquisition.

## Limites avant publication

```sh
python -m edu_v2.replay --check-required
```

Le contrôle échoue si un critère obligatoire reste sans correspondance. Au lancement
de cette expérience le cas 41 demande un arbitrage. Le cas 50 demande de vérifier la
séquence d’images présentée. Le rejeu exploratoire reste accessible indépendamment
de ce contrôle. Un contrôle réussi ne dispense pas de la revue enseignante.

Le JSON trace les empreintes des fichiers utilisés. Le calcul est déterministe.
Le jeu de développement a servi à ajuster le lexique. Pour évaluer la justesse
des changements, figer le barème et lire de nouvelles copies en aveugle avec
une référence indépendante avant toute intégration.
