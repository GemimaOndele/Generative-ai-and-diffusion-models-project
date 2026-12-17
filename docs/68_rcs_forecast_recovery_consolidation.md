# Consolidation — prévisions de rejeu et reprise locale (08/12/2026)

## Prévision : baseline non entraînée, non clinique

`src/rcs/replay_forecast.py` calcule, à partir de trois points consécutifs valides seulement, la pente moyenne et les indices à +1 et +2 points. Pas de temps réel ni de conversion en jours. Les réponses API, l'assistant de maintenance et l'affichage partagent cette méthode. Données absentes ou hors contrat : gris, sans indice. Aucun contrôle de machine.

Évaluation reproductible :
```bash
PYTHONPATH=src python -c "from rcs.equipment_monitor import DEVICES; from rcs.replay_forecast import evaluate; import json; print(json.dumps(evaluate([d[3] for d in DEVICES]),indent=2))"
python -m unittest discover -s tests -p "test_rcs_replay_forecast.py" -v
```

Calcul indépendant des résultats sur les huit séquences fixes (reproduction arithmétique JavaScript, pas une exécution CI du module Python) :

| Horizon | Cibles évaluées | Cibles absentes (exclues) | MAE projection | MAE persistance | Rappel rouge |
|---|---:|---:|---:|---:|---:|
| +1 point | 36 | 4 | 2,667 | 6,083 | 2/3 |
| +2 points | 28 | 4 | 5,107 | 12,679 | 2/3 |

Aucune abstention sur les cibles évaluables de ces petites séries; l'abstention est testée séparément. Ces fixtures conçues à la main ne constituent pas une validation externe. Un rouge sur trois n'est pas anticipé : NO-GO pour une utilisation clinique. Le système d'alerte observé reste indépendant du LLM. Les modèles temporels, vision, audio et fusion doivent être évalués sur des données annotées avec séparation par machine/session, horizons définis, incertitude et latence.

## Reprise locale hors ligne

Arrêter le service de démonstration avant les opérations. Utiliser uniquement des répertoires privés hors Git, et un répertoire de destination inexistant. Ne jamais publier les snapshots ou les placer dans des artefacts CI contenant de vraies données.

```bash
PYTHONPATH=src python -m rcs.preview_recovery snapshot /chemin/prive/state /chemin/prive/backup --offline-confirmed
PYTHONPATH=src python -m rcs.preview_recovery restore /chemin/prive/backup /chemin/prive/restored --offline-confirmed
python -m unittest discover -s tests -p "test_rcs_preview_recovery.py" -v
```

Deux fichiers SQLite dédiés (workflow et inventaire), contrôles integrity_check, foreign_key_check, SHA-256, interdiction d'écraser une destination. Le test prépare un dossier et une réception de stock, vérifie la restauration et le refus d'une copie altérée. Le manifeste ne remplace ni signature ni chiffrement. Pas de transaction inter-bases : arrêt obligatoire. Les identités, sessions, secrets, préférences navigateur et médias externes ne sont pas sauvegardés par cet outil. Aucun export de l'instance Render réalisé. Persistance cloud et plan de sauvegarde distant restent à qualifier.

## Périmètres et dépendances

GenAI : ensemble du parc. Multi-LLM : machines sensibles définies par le projet. Source RWTH CC0 de banc/mannequin identifiée, téléchargement non obtenu; FDA agrégée disponible, pas d'historique de pannes longitudinal. Pas d'entraînement clinique ni RLHF revendiqué. La qualification commerciale, l'authentification professionnelle, le moteur vocal temps réel, le stockage durable distant et les paiements restent à valider. Play Store hors périmètre actuel; aucun achat ni forfait payant.
