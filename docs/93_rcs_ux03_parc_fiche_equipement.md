# 93 — UX-03 : parc filtrable, fiche équipement et historique des anomalies

| Champ | Valeur |
|---|---|
| Lot | UX-03 (refonte UX/UI, cahier de mission Omar : équipements et monitoring) |
| Tickets Jira réutilisés | RCS-51 (vue d'inventaire des équipements médicaux), RCS-38 (volets de monitoring) |
| Branche | `feat/omar-rcs-ux03-equipment` (empilée sur UX-02, PR #77) |
| Données | Rejeu de séries **synthétiques** (8 points), aucun capteur réel |

## 1. Problèmes constatés

| Priorité | Constat |
|---|---|
| P1 | La liste du parc était repliée (« Grille des équipements ») et non triée : il fallait ouvrir la liste déroulante machine par machine pour trouver un équipement critique. |
| P1 | Aucune fiche d'identité de l'équipement (service, criticité, source des données, dernier point) au même endroit. |
| P1 | Aucun historique des anomalies : seul le dernier changement d'état déclenchait une alerte. |
| P2 | Graphique « État du parc » : les barres à zéro étaient dessinées en gris foncé pleine largeur, lisibles comme une valeur. |
| P2 | Pas de choix de fenêtre d'affichage pour les graphiques. |

## 2. Changements (interface uniquement, aucun changement d'API)

- **Tableau du parc** visible par défaut, trié par priorité (critique, vigilance, sans données, normal), avec service, criticité (« Vital · prioritaire » pour les équipements sensibles du projet), état (texte + couleur), dernier indice et point. Ligne sélectionnée `aria-current`, en-têtes `scope`, légende de tableau.
- **Filtres** : état (dont « À traiter »), service, recherche libre ; compteur annoncé (`role="status"`).
- **Fiche équipement** : identifiant, famille, service, criticité, état, dernier point (heure UTC du rejeu), source « Rejeu synthétique · aucun capteur réel raccordé ».
- **Historique des anomalies** : chaque changement d'état sur les points rejoués (point, heure, avant → après), le plus récent en premier.
- **Fenêtre des graphiques** : tous les points, 4 ou 2 derniers.
- Barres à zéro du graphique de parc en piste claire. FR/EN (libellés re-traduits à chaque rendu), mobile 360 px en cartes.
- Périmètre inchangé et toujours appliqué côté serveur (`equipment_monitor.visible`) : par exemple la sage-femme ne voit que maternité et néonatologie.
- Compatibilité conservée : liste déroulante `#equipment-monitor-select`, boutons `.fleet-device`, panneau `.fleet-panel`.

## 3. Preuves

| Vérification | Résultat (local, 10/12/2026) | Nature |
|---|---|---|
| `scripts/ux03_equipment_recipe.py` (Chromium, ordre de priorité au point 8, filtres, fiche, historique SIM-006 points 5 et 7, fenêtre 2 points, périmètre sage-femme, EN, axe-core 4.14.1, 360 px) | PASS, 0 violation axe | mesuré |
| Suite pytest complète (hors test Streamlit, dépendance absente localement) | 536 OK, 6 ignorés | mesuré |
| Non-régression `demo_platform_browser`, `professional_navigation_recipe`, recettes UX-01/02/04, `demo_platform_load` | PASS | mesuré |

Captures : `01_parc_fiche_equipement.png`, `02_sage_femme_mobile.png` (artefact CI `rcs-ux03-recipe`).

## 4. Limites

- Les états, indices et anomalies viennent d'un **rejeu de 8 points synthétiques** : ce n'est ni de la télémétrie hospitalière ni une disponibilité mesurée. Les « heures » sont celles du rejeu.
- L'historique des anomalies couvre les points rejoués, il n'est pas persisté côté serveur ; un historique durable demandera une table d'événements d'équipement (lot ultérieur, avec accord sur le schéma).
- Pas encore de fiche réglementaire complète (numéro de série, date de mise en service, maintenance préventive planifiée) : ces données n'existent pas dans le modèle actuel.
- Pas de validation par des utilisateurs réels.
