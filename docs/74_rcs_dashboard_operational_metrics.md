# Tableau de bord — provenance des indicateurs

Les neuf métiers utilisent leurs projections autorisées. Les cartes sans mesure ne sont plus préinstanciées. Les compteurs à zéro correspondent à des événements absents dans les registres de démonstration, et non à des valeurs inconnues.

- Dossiers et achats : calculs sur le registre métier et le catalogue/stock persistants, sans facturation ni transaction réelle.
- Rejeu : huit points par machine visible, état final, couverture des points reçus et P95 des délais synthétiques. Aucune disponibilité clinique ni télémétrie hospitalière.
- Scénario de maintenance : fichier Python dashboard_metrics.py, deux réparations fictives par équipement, période de référence de 720 h par machine. MTTR = somme des durées / nombre de réparations. MTBF estimé = temps de fonctionnement / nombre de pannes. Disponibilité fictive = temps de fonctionnement / durée de scénario. Coûts fictifs explicitement identifiés. Le budget de scénario de 15 000 euros n'est pas le budget d'un établissement ni le solde de la base transactionnelle.
- HTTP et IA : fenêtres instrumentées sur l'instance, percentiles affichés uniquement si une mesure existe. Estimation énergétique seulement avec CPU effectivement mesuré, hypothèses de puissance 15 W et PUE 1,2 ; pas de compteur électrique.
- Fournisseur : aucun accès au stock général ni aux devis hors périmètre. Aucun accès de finance au flux des machines.

Les mesures non observables dans le périmètre actuel ne doivent pas être inventées. Les tests de droits, l'origine des données et la recette distante constituent les preuves; ce dossier ne vaut ni validation clinique ni autorisation de vente.
