# TP09 — Instrumentation LLM / Multi-LLM

## Périmètre de cette contribution

Cette contribution instrumente les appels du parcours Multi-LLM J2 déjà présent dans
`src/orchestrator.py`. Elle ne remplace ni le monitoring applicatif transversal,
ni les vues d'administration, ni le protocole scientifique TP06/TP08.

## Événement JSONL

Le sink `src.tp09_observability.JsonlTraceSink` écrit un événement
`tp09.llm_trace.v1` par appel ou décision bloquée avant appel. Il corrèle `run_id`, `request_id` et
`trace_id`, et conserve horodatage UTC, stratégie, modèle/fournisseur/version,
statut, latence, tokens, coût connu, décision et types d'erreur. Le request_id est généré par exécution applicative (mono/routage/cascade) ; les deux appels d’une cascade partagent ce request_id, avec un trace_id distinct par appel. Les traces historiques du benchmark J2 ne changent pas de contrat. Les refus/abstentions avant appel, y compris les replis B bloqués, sont transmis au même sink avec le même request_id, un trace_id distinct et call_count=0. Les traces historiques renvoyées au benchmark restent inchangées.

Les prompts, réponses, contextes, secrets et données personnelles ne sont pas
copiés dans le journal. Les empreintes de prompt/réponse ne sont plus écrites dans ce journal opérationnel (risque de réidentification) ; les preuves historiques J2 restent distinctes. Les coûts/tokens inconnus restent `null` (ND), jamais
estimés. Le coût distant ne devient mesurable que si le fournisseur renvoie
l'usage et qu'un tarif vérifié est configuré.

## Activation

Le backend qui construit l'orchestrateur peut injecter le callback :

```python
from src.tp09_observability import JsonlTraceSink
from src.orchestrator import Orchestrator

sink = JsonlTraceSink("/chemin-prive-hors-depot/tp09_llm_traces.jsonl")
orchestrator = Orchestrator(model_a, model_b, trace_sink=sink)
```

Le callback est facultatif pour préserver la compatibilité des scripts existants.
Une erreur d'écriture de télémétrie ne doit pas transformer un résultat LLM en
échec métier ; elle est isolée de l'appel.

## Lecture et limites

`load_events(path)` relit les événements et refuse les versions de schéma
inconnues ainsi que les identifiants absents ou identiques. Les anciens journaux de brouillon avec request_id = trace_id ne doivent pas être interprétés comme des requêtes corrélées. Le fichier est une source de données pour le tableau de bord, pas un
dashboard lui-même. Les métriques p50/p95, taux de succès, fallback, alertes et
tests d'incident doivent être calculés sur un échantillon réel et daté. Aucun
seuil SLO n'est déclaré validé par cette instrumentation.

## Vérification

```bash
python -m unittest discover -s tests -p 'test_tp09_observability.py' -v
python -m unittest discover -s tests -p 'test_*.py' -v
```

Les tests du sink utilisent des traces synthétiques : ils valident le contrat et
la minimisation des données, pas une inférence LLM réelle ni des performances.


## Tableau de bord et alertes configurables

`src/tp09_dashboard.py` agrège un fichier JSONL en rapport JSON : volume, taux d'erreur, fallback explicitement identifié, latences p50/p95 sur les seuls appels réussis (nearest-rank : rang ceil(p*n)), abstentions séparées des erreurs, sommes de tokens connus et coût connu. Les valeurs absentes restent ND ; le rapport indique le nombre d'événements dont le coût est inconnu et si la couverture de coût est complète.

Aucun seuil n'est présumé validé. Les alertes ne sont émises que si un seuil est fourni explicitement :

```bash
python -m src.tp09_dashboard /chemin-prive-hors-depot/tp09_llm_traces.jsonl \
  --max-error-rate 0.05 --max-p95-latency-ms 2500 \
  --out /chemin-prive-hors-depot/tp09_dashboard.json
```

Les seuils de l'exemple sont illustratifs, pas des SLO approuvés. Le taux d’erreur rapporte les événements `error` à l’ensemble des événements ; `abstain` et `refused` sont comptés séparément et ne sont pas assimilés à une erreur. Les percentiles utilisent nearest-rank (rang ceil(p*n)). Le code de sortie vaut 1 si une alerte configurée est déclenchée, 0 sinon. Les tests utilisent des événements synthétiques et ne constituent pas une mesure de trafic réel.

## Limites de sécurité à lever avant activation hors démonstration

Le sink reste opt-in, réservé aux cas synthétiques et configurations autorisées. Le chemin est maintenant contrôlé localement, la rotation est bornée et les permissions POSIX sont vérifiées (voir ci-dessous). Les ACL de déploiement, la durée de rétention métier, la supervision et la validation des identifiants/valeurs de configuration restent à réaliser et revoir avec RCS-89/RCS-66. Ne pas utiliser de données patients ni de case_id nominatif. L'agrégat request_count compte les requêtes observées (au moins un événement journalisé, même sans appel), pas le trafic total ni les succès métier. Un total de tokens absent est null, distinct de zéro ; les valeurs fractionnaires sont ignorées et comptées inconnues. Aucun seuil SLO ni mesure live validé.

## Durcissement du contrat et santé du sink

La validation fermée s'applique à l'écriture et à la relecture JSONL : champs requis exacts, refus des clés supplémentaires/dupliquées, identifiants et libellés bornés, horodatage UTC, valeurs numériques finies/non négatives, tokens entiers et call_count égal à 0 ou 1 selon le parcours. Les labels de configuration et case_id doivent toujours être approuvés et non nominatifs ; la validation syntaxique ne détecte pas toute donnée personnelle. L'agrégateur direct reste utilisable avec les fixtures unitaires partielles ; le CLI lit les fichiers via le validateur fermé.

`orchestrator.telemetry_health()` expose les compteurs locaux des callbacks terminés (attempted, failed, written) et l'activation du sink. Un échec de télémétrie ne change pas la réponse métier ; aucun message d'exception ni contenu sensible n'est enregistré par ce compteur. `written` signifie callback terminé sans exception, pas preuve de durabilité ni exhaustivité globale. Compteurs réinitialisés au redémarrage, non agrégés entre processus ; leur raccordement à la supervision et la politique de stockage/rotation restent requis avant activation opérationnelle.

## Stockage local borné — démonstrateur à écrivain unique

Le sink refuse l'écriture dans le dépôt ou un worktree Git détecté, et les fichiers non réguliers, liens symboliques et fichiers à liens physiques multiples. Sous POSIX, le répertoire doit appartenir à l'utilisateur du processus et ne donner aucun accès groupe/autres ; un nouveau répertoire final utilise 0700, un nouveau fichier 0600. Les contrôles Windows d'ACL ne sont pas fournis : n'y traiter que des données synthétiques dans un dossier privé configuré. Le contrôle ne remplace pas l'isolation du volume par l'exploitant.

Rotation avant dépassement : max_bytes = 1 Mio par défaut, backup_count = 3 par défaut, configurables. Les archives .1 à .3 sont bornées et les anciennes sont remplacées par rotation. Un événement supérieur à la limite est refusé. Un seul sink/écrivain par chemin est requis ; le verrou du sink sérialise les écritures concurrentes entre threads d’un même processus (test de 160 événements parallèles), mais pas entre processus. Il n’existe pas de verrou inter-processus ni de garantie de durabilité après panne. Le CLI lit un fichier à la fois, donc ses résultats ne représentent pas automatiquement l'ensemble des archives. Cette politique de taille est un paramètre de démonstration, pas une durée de rétention validée. À intégrer à une politique d'exploitation explicite (ACL de service, rétention, collecte/alertes, chiffrement et supervision si requis) avant tout usage hors démonstration. Les tests de rotation et de permissions n'utilisent que des fichiers temporaires synthétiques.

## Correction de la couverture des refus — 15/12/2026

Suite aux revues Elias et Omar sur `6e458ba`, tous les chemins de blocage pré-appel mono, cascade et routage alimentent le sink best-effort ; les replis B indisponibles, interdits ou bloqués par budget sont journalisés sans modifier les traces historiques J2. Les statuts/motifs de blocage sont fermés, latence pré-appel = 0 (aucun appel), tokens et coûts = null (non mesurés), identité modèle absente uniquement pour modèle manquant. `case_id` est limité aux IDs explicites T01–T10 et M01–M05 des workloads versionnés ; aucun nouveau cas hors liste ne peut être persisté sans mise à jour et revue. Le rapport sépare nombre d'événements, d'appels, de blocages, de refus et d'abstentions ; le taux d'erreur reste par événement, pas par requête. Les tests synthétiques couvrent les blocages avant appel et les replis, la corrélation et les refus d'identifiants hors liste. Pas de raccordement HTTP, de trafic réel, de validation SLO, ni d'harmonisation ratifiée avec RCS-89.

## Consolidation RCS-92 / TP09 — 17/12/2026

Les contributions de #56 et #81 sont réunies dans un candidat unique de la
branche IA permanente. Le test
`test_http_orchestrator_tp09_integration_with_synthetic_clients` traverse
le serveur HTTP RCS-92, l'orchestrateur réel et le sink JSONL, avec deux
`DemoClient` et deux requêtes sur le cas synthétique T01. Il vérifie la
correspondance trace HTTP/JSONL, deux request_id distincts, l'absence de
contenu ou d'empreinte dans le journal et les compteurs du sink. Le mode
démo TP04 reste reproductible sur les dix fixtures et quatre stratégies.

Le test injecte le sink dans le runtime de test ; `load_runtime()` n'active
toujours pas le journal TP09 en exploitation. Aucun Ollama réel, trafic
distant, SLO ou coût live n'a été testé. RCS-89 (contrat commun), les
droits modèles, la topologie RCS-91 et les preuves live RCS-92/93/94
demeurent des portes de validation ; ce regroupement ne les ratifie pas.
