# RCS-43 / RCS-51 — Identification des équipements, supervision et achats

**Proposition pour la soutenance du 18/12/2026 — démonstration synthétique, pas de raccordement hospitalier.** Le QR identifie un équipement ; il ne transmet pas les mesures et ne donne aucun droit d'accès.

## 1. Parcours métier et preuve logicielle

- Le technicien réalise sa ronde, scanne une étiquette associée au registre du parc, s'authentifie, ouvre la fiche autorisée et vérifie l'identifiant sur l'équipement.
- Le responsable organise les interventions, valide les propositions et réassigne les techniciens ; le technicien consigne le travail effectué et les observations. Aucun ordre envoyé à une machine.
- La finance valide le budget ; achats prépare les commandes, la réception et les stocks. Les montants dérivent des lignes enregistrées, pas de chiffres ajoutés au graphique.
- Le démonstrateur accepte un lien interne au format `/#asset=SIM-006` (ou `/connexion#asset=SIM-006` pour la future version hébergée). Après authentification, le serveur fournit le périmètre autorisé ; le lien ne peut ouvrir que la machine présente dans ce périmètre. Une référence inconnue ou interdite produit un message générique sans redirection automatique vers une autre machine. Le fragment est consommé après connexion. Aucun secret, patient ou URL externe dans le code.
- La recette Chromium UX-03 vérifie l'ouverture du lien par le responsable et les refus pour la sage-femme et une référence inconnue. Ce test n'est pas une preuve de scan physique. La génération/impression des étiquettes et l'essai caméra d'un téléphone restent à effectuer.

## 2. Cible : deux chemins distincts

```mermaid
flowchart LR
  QR["QR interne / identifiant opaque"] --> MOB["Smartphone authentifié"]
  MOB --> API["API métier / contrôle établissement et rôle"]
  API --> REG["Registre équipements / fiches / rondes"]
  MACH["Équipement autorisé"] --> EDGE["Passerelle réseau hospitalière en lecture seule"]
  EDGE --> ING["Ingestion authentifiée et chiffrée"]
  ING --> BR["Bronze / provenance"]
  BR --> SIL["Silver / validation, doublons, unités, quarantaine"]
  SIL --> GOLD["Gold / séries temporelles"]
  GOLD --> AI["Analyse / anomalies / prédiction validée"]
  AI --> HUMAN["Alerte / responsable / planning"]
  HUMAN --> REG
  REG --> BUY["Stock / devis / validation financière / achats"]
  BUY --> PAY["Stripe Checkout test uniquement"]
```

Le QR est une clé de consultation : en cible, identifiant opaque aléatoire lié à un asset_id interne, établissement, service, constructeur/modèle et référence UDI si disponible, emplacement, statut d'intégration et cycle de vie de l'étiquette. Un QR copié ou perdu ne vaut ni authentification ni preuve de présence ni appairage de la machine. Enrôlement de la passerelle distinct, approuvé par le responsable et l'IT, avec inventaire des interfaces autorisées, certificat par passerelle, révocation, réseau segmenté, flux sortant uniquement, aucune ouverture directe de port sur les appareils.

Trois niveaux : (1) appareil non connecté = ronde, observation manuelle et fiche QR ; (2) appareil avec interface constructeur autorisée = données techniques exportées en lecture seule via connecteur documenté ; (3) si adapté et autorisé = télémétrie continue via passerelle, HTTPS ou MQTT sur TLS avec authentification, collecte locale tamponnée. Pas de capteur ajouté ni de modification électrique sans validation constructeur/biomédicale. Le protocole dépend de chaque appareil ; aucune compatibilité universelle présumée. ISO/IEEE 11073 ou DICOM uniquement lorsque les interfaces autorisées sont effectivement compatibles, pas de collecte d'images patient.

Contrat candidat : asset_id, gateway_id, event_id, observed_at_utc, received_at_utc, metric, value, unit, quality, provenance, source_mode. Source_mode distingue synthetic_replay, manual et authorized_sensor. Contrôler identité, unité, fraîcheur, doublons et désordre temporel ; anomalie de données en quarantaine. Gris = absence/obsolescence de signal, jamais « panne certaine ». Les seuils restent spécifiques au constructeur et à l'usage, la maintenance prédictive exige validation scientifique et revue humaine. Pas de commande distante, changement de réglage, arrêt/démarrage d'appareil ni diagnostic. Aucun patient dans le démonstrateur.

## 3. Stripe — situation et recette de clôture

Le code existant Sandbox/PremiumSandbox est présent dans le socle convergé : clés sk_test_/rk_test_ uniquement, montant en centimes déterminé côté serveur, commande approuvée et rôle achats exigés, idempotence par commande, lecture du statut auprès de Stripe, validation livemode=false, devise, montant, référence et URL. Un paiement de test ne change pas la commande ni les droits Premium ; le workflow de réception reste humain. L'interface offre un bouton Checkout test si configuré, sinon affiche l'indisponibilité.

Contrôle du 14/12 : le connecteur Stripe retourne un compte RoboCare en mode live uniquement ; aucun compte sandbox accessible via cette session. Les noms de variables Render listés ne contiennent ni RCS_STRIPE_TEST_KEY ni RCS_STRIPE_TEST_PRICE (les groupes d'environnement liés ne sont pas inclus dans ce relevé). Donc connexion sandbox hébergée non démontrée. Ne jamais utiliser la clé live, créer de produit payant, débiter ni exposer de clé. 

Recette conditionnelle : (1) disposer d'un sandbox autorisé et renseigner le secret test uniquement côté serveur ; (2) achats soumet une demande fictive, finance approuve, achats ouvre Checkout test ; (3) utiliser exclusivement les moyens de paiement de test Stripe ; (4) vérifier côté serveur montant, statut, devise, référence et mode test ; (5) contrôler refus/annulation, double clic, absence de débit et absence de transition automatique de commande ; (6) consigner uniquement preuve minimale sans secret ni numéro de carte. L'abonnement Premium test est séparé et facultatif ; aucun droit payant actif. En production future, confirmation serveur et webhooks signés/idempotents, rapprochement commande/facture et circuit d'achat institutionnel restent à concevoir et autoriser. Pas de paiement réel pendant le projet.

## 4. Critères avant raccordement réel (hors preuve actuelle)

Inventaire d'interfaces par fabricant, autorisation hôpital/IT/biomédical, revue sécurité et confidentialité, banc d'essai hors soins, validation du mapping, déconnexion/reconnexion, événements dupliqués, état gris, mesures de latence/fraîcheur, contrôles d'accès, sauvegarde/rollback et validation humaine des alertes. Aucun déploiement, nouvelle dépense, certificat, raccordement ou conformité clinique revendiqués.

Références : FDA, Medical Device Interoperability (https://www.fda.gov/medical-devices/digital-health-center-excellence/medical-device-interoperability) ; OASIS MQTT 5.0 (https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html) ; Stripe Testing (https://docs.stripe.com/testing). Références techniques de conception, non preuve de conformité réglementaire française/européenne.


## 5. Recette des graphiques et confirmation Stripe — 14/12

La base de stock démarre normalement avec le catalogue mais sans commande : les zéros sont alors exacts. Pour la soutenance, initialisation **facultative et exclusivement locale** d'une nouvelle base de stock avec cinq demandes fictives, via le même workflow que l'interface : soumise (70 €), approuvée (165 €), commandée (240 €), réceptionnée (580 €), refusée (2 500 €). La réception modifie effectivement les stocks concernés. Les montants ne sont pas injectés dans les graphiques. Le jeu ne crée pas de devis du module dossiers ; ces KPI peuvent rester à zéro jusqu'à la recette de leur parcours distinct.

```powershell
python scripts/run_rcs_mvp.py --seed-inventory-demo --state-dir "$env:LOCALAPPDATA\RoboCare-Soutenance-20261218"
```

Utiliser un dossier neuf ; si la base de stock existe, le lanceur refuse de la remplacer. Pour redémarrer ensuite, retirer `--seed-inventory-demo` et conserver le même dossier. Le serveur hébergé et son inventaire ne sont pas modifiés. Le script ne contacte pas Stripe.

Confirmation Checkout renforcée : réponse `livemode=false`, mode payment, montant entier en centimes, référence/devise/métadonnées et statut attendus. Seule une relecture serveur d'une session `complete` et `paid` confirme le paiement de test ; `no_payment_required`, session ouverte ou création de lien ne suffisent pas. Aucun changement de commande, livraison ou droit payant. Tests avec transport simulé, pas de transaction Stripe. Le sandbox réel reste à configurer séparément.

## 6. Recette API des tableaux de bord — 15/12

Le graphique des demandes de stock inclut désormais également les demandes refusées, auparavant omises du décompte. Les montants restent limités aux états approuvé, commandé et réceptionné, sans assimiler un refus à une dépense. Un test de bout en bout de l'API crée une base SQLite fictive neuve et vérifie les cinq états, les trois montants exacts, la provenance, le stock réceptionné et l'absence des graphiques financiers pour les cinq profils non autorisés. Ce test ne constitue pas une recette humaine de l'interface ni une preuve Stripe réelle.
