"use strict";
let token = "";
let generation = 0;
let stopEquipment=null;
let assistant=null;
let currentRole=null;
let focusedEquipment=null;
let audioUrls=[];
let metricsRequest=0,metricsBusy=false;
function clearAudio(){for(const url of audioUrls)URL.revokeObjectURL(url);audioUrls=[];el("audio-list").replaceChildren();}
const el = id => document.getElementById(id);
const uiTranslations=Object.freeze({"Dossiers":"Cases","Parc":"Fleet","Stock":"Stock","Données":"Data","Supervision":"Monitoring","Admin":"Admin","Session":"Session","Assistant":"Assistant","Fonctionnalités principales":"Key features","Tout ce dont un service biomédical a besoin au quotidien, sur un seul outil.":"Everything a biomedical department needs day to day, in one tool.","Vert, orange, rouge ou gris, toujours avec un libellé. Le gris indique une absence de mesure.":"Green, orange, red or grey, always with a label. Grey means no reading.","Qui sommes-nous":"About us","Sécurité et confidentialité":"Security and privacy","Chaque action est vérifiée côté serveur selon le rôle de l’utilisateur.":"Every action is checked on the server against the user’s role.","Données de démonstration":"Demo data","Les scénarios de démonstration sont identifiés comme tels et ne sont jamais présentés comme des mesures hospitalières.":"Demo scenarios are labelled as such and never presented as hospital measurements.","Une démonstration gratuite":"A free demonstration","Mis à jour à ":"Updated at ","Vidéo d’accueil montée à partir de photographies Wikimedia Commons : échographie, RG72 (CC BY-SA 4.0, vidéo dérivée sous la même licence) ; auscultation, National Cancer Institute ; mammographie, U.S. Navy ; bloc opératoire, John Crawford (domaine public). Connexion : moniteur patient, 副局長 (CC BY-SA 4.0). Police Inter, SIL Open Font License 1.1. Logo et icônes : création originale RoboCare Sentinel.":"Home video edited from Wikimedia Commons photographs: ultrasound, RG72 (CC BY-SA 4.0, derived video under the same licence); auscultation, National Cancer Institute; mammography, U.S. Navy; operating room, John Crawford (public domain). Sign-in: patient monitor, 副局長 (CC BY-SA 4.0). Inter font, SIL Open Font License 1.1. Logo and icons: original RoboCare Sentinel design.","Photos : Wikimedia Commons · crédits":"Photos: Wikimedia Commons · credits","Vidéo muette en boucle, sans son : une médecin réalise une échographie, un médecin ausculte une patiente avec un stéthoscope, une manipulatrice accompagne une patiente au mammographe, une équipe opère au bloc.":"Silent looping video: a doctor performs an ultrasound scan, a doctor listens to a patient with a stethoscope, a radiographer guides a patient to the mammography unit, a team operates in the operating room.","Voici les actions qui nécessitent votre attention.":"Here are the actions that need your attention.","Interventions à traiter":"Work orders to handle","Dossiers ouverts dans votre périmètre":"Open cases in your scope","Voir toutes les interventions":"See all work orders","Planning du jour":"Today’s schedule","Ouvrir le planning":"Open the schedule","Aucun dossier à traiter dans votre périmètre.":"No case to handle in your scope.","Aucun créneau prévu aujourd’hui.":"No slot planned today.","Accueil":"Home","Les atouts":"Key strengths","Tarifs":"Pricing","Une plateforme intelligente pour superviser vos équipements, anticiper les pannes et optimiser la maintenance dans vos établissements de santé.":"An intelligent platform to supervise your equipment, anticipate failures and optimize maintenance across your healthcare facilities.","Supervision en temps réel":"Real-time supervision","État et disponibilité de vos équipements":"Status and availability of your equipment","Maintenance prédictive":"Predictive maintenance","Anticipez les pannes grâce à l’IA":"Anticipate failures with AI","Planification optimisée":"Optimized planning","Interventions et ressources au bon moment":"Work orders and resources at the right time","Gestion intégrée":"Integrated management","Stocks, achats, contrats et traçabilité":"Stock, purchasing, contracts and traceability","Photo : Hanno H. Endres, Wikimedia Commons, CC BY-SA 3.0":"Photo: Hanno H. Endres, Wikimedia Commons, CC BY-SA 3.0","Photo : 副局長, Wikimedia Commons, CC BY-SA 4.0":"Photo: 副局長, Wikimedia Commons, CC BY-SA 4.0","Une démonstration ouverte, sans engagement":"An open demonstration, no commitment","Projet académique : aucune offre commerciale n’est proposée et aucun paiement réel n’est possible.":"Academic project: no commercial offer is made and no real payment is possible.","Démonstration":"Demonstration","Gratuit":"Free","Les 9 espaces métiers, le parc fictif, les interventions, le planning, les stocks, les achats et RoboCare AI.":"The 9 professional workspaces, the fictitious fleet, work orders, planning, stock, purchasing and RoboCare AI.","Premium · parcours de test":"Premium · test flow","Mode test":"Test mode","Parcours d’abonnement Stripe en mode test uniquement, pour démontrer le flux : aucun débit bancaire, aucun droit payant actif.":"Stripe subscription flow in test mode only, to demonstrate the journey: no card is charged, no paid entitlement is active.","Sécurisez la disponibilité de vos équipements":"Secure the availability of your equipment","Planifiez et suivez les interventions":"Plan and track work orders","Centralisez vos stocks et vos achats":"Centralize your stock and purchasing","Vous n’avez pas de compte ?":"Don’t have an account?","RoboCare Sentinel réunit le suivi du parc, les interventions, le planning de maintenance, les stocks et les achats dans un seul espace, avec des droits adaptés à chaque métier de l’hôpital.": "RoboCare Sentinel brings equipment monitoring, work orders, maintenance planning, stock and purchasing into one workspace, with permissions suited to each hospital role.", "Préproduction académique · données fictives, aucune donnée patient.": "Academic pre-production · fictitious data, no patient data.", "Photo : Shixart1985, Wikimedia Commons, CC BY 2.0": "Photo: Shixart1985, Wikimedia Commons, CC BY 2.0", "La solution": "The solution", "L’état de chaque équipement de votre périmètre, avec la source et la date de la dernière mesure.": "The status of every device in your scope, with the source and date of the latest reading.", "Du signalement à la clôture validée : assignation nominative, compte rendu et historique complet.": "From report to validated closure: named assignment, work report and full history.", "Contrôles, préventif et correctif sur un même calendrier, avec propositions à valider par le responsable.": "Inspections, preventive and corrective work on one calendar, with proposals for the manager to approve.", "Seuils de réapprovisionnement, demandes, validation financière, commandes et réceptions.": "Reorder thresholds, requests, financial approval, orders and deliveries.", "Un outil de travail, pas un tableau de chiffres": "A work tool, not a wall of numbers", "Chaque écran répond à une question métier et propose l’action suivante.": "Every screen answers a business question and suggests the next action.", "Le QR code d’un équipement ouvre sa fiche, son historique d’anomalies et ses interventions.": "A device’s QR code opens its sheet, anomaly history and work orders.", "Alertes lisibles": "Readable alerts", "Vert, orange, rouge ou gris, toujours accompagnés d’un libellé. Gris signifie « pas de mesure », jamais « normal ».": "Green, orange, red or grey, always with a label. Grey means “no reading”, never “normal”.", "Validation humaine": "Human approval", "Aucune action automatique sur un équipement : chaque décision est prise et tracée par une personne habilitée.": "No automatic action on a device: every decision is made and logged by an authorised person.", "Historique confidentiel": "Confidential history", "Le journal d’audit reste complet ; chaque intervenant ne voit que les événements de son périmètre.": "The audit log stays complete; each person only sees events within their scope.", "Un assistant discret pour retrouver une procédure, préparer un signalement ou lire un document, sur l’appareil quand c’est possible.": "A discreet assistant to find a procedure, prepare a report or read a document, on the device when possible.", "Ordinateur, tablette, smartphone": "Desktop, tablet, smartphone", "Les mêmes parcours sur poste fixe et en mobilité, au pied de l’équipement.": "The same journeys at a desk and on the move, right next to the device.", "Un espace pour chaque professionnel": "A workspace for every professional", "Le rôle est attribué par l’administration et déterminé automatiquement à la connexion.": "Roles are assigned by administrators and determined automatically at sign-in.", "Soins": "Care", "disponibilité des équipements, signalements": "equipment availability, incident reports", "parc du service et demandes": "department fleet and requests", "équipements de maternité et néonatalogie": "maternity and neonatal equipment", "priorités, assignations, planning": "priorities, assignments, planning", "interventions assignées, rondes, QR": "assigned work orders, rounds, QR", "comptes, sessions, observabilité": "accounts, sessions, observability", "Gestion": "Management", "budgets et validations": "budgets and approvals", "commandes, stock, réceptions": "orders, stock, deliveries", "devis et livraisons attribués": "assigned quotes and deliveries", "Un projet académique, mené comme un logiciel professionnel": "An academic project, built like professional software", "Qui sommes-nous ?": "Who are we?", "RoboCare Sentinel est conçu par une équipe de cinq étudiants du MSc Intelligence artificielle de l’ECE Paris : données, interface, IA générative, plateforme et coordination.": "RoboCare Sentinel is designed by a team of five students from the ECE Paris MSc in Artificial Intelligence: data, interface, generative AI, platform and coordination.", "À propos des données": "About the data", "Les données actuellement présentées sont des scénarios simulés. L’application n’est raccordée à aucun hôpital et ne revendique aucune qualification clinique.": "The data currently shown are simulated scenarios. The application is not connected to any hospital and makes no claim of clinical qualification.", "Ouvert et traçable": "Open and traceable", "Le code, les tests et les décisions sont publiés sur le dépôt du projet ; chaque modification est relue et vérifiée avant intégration.": "Code, tests and decisions are published in the project repository; every change is reviewed and checked before integration.", "Confiance et assistance": "Trust and support", "Sécurité et transparence par défaut": "Security and transparency by default", "Droits contrôlés par le serveur": "Server-enforced permissions", "Masquer un bouton ne protège rien : chaque action est vérifiée côté serveur selon le rôle.": "Hiding a button protects nothing: every action is checked on the server against the role.", "Sessions limitées": "Time-limited sessions", "Sessions de 30 minutes prolongeables, avertissement avant expiration, déconnexion des autres appareils.": "Renewable 30-minute sessions, a warning before expiry, sign-out of other devices.", "Données honnêtes": "Honest data", "Les scénarios de démonstration sont signalés comme tels et ne sont jamais présentés comme des mesures hospitalières.": "Demo scenarios are labelled as such and never presented as hospital measurements.", "Besoin d’un accès ? Votre administrateur crée votre compte ou valide votre demande d’inscription.": "Need access? Your administrator creates your account or approves your sign-up request.", "Gestion et maintenance biomédicale": "Biomedical management and maintenance", "Suivez la disponibilité de vos équipements": "Track your equipment availability", "Planifiez et tracez les interventions": "Plan and trace work orders", "Centralisez stocks et achats": "Centralise stock and purchasing", "Photo : Sergei.Verzilin, Wikimedia Commons, CC BY-SA 4.0": "Photo: Sergei.Verzilin, Wikimedia Commons, CC BY-SA 4.0", "Inscription par e-mail non configurée sur ce serveur : envoyez une demande de compte ci-dessous.": "Email sign-up is not configured on this server: send an account request below.", "Créez votre compte avec une adresse vérifiable. Votre métier est validé par un administrateur avant le premier accès.": "Create your account with a verifiable address. An administrator approves your role before first access.", "Adresse e-mail professionnelle": "Work email address", "Mot de passe (12 caractères minimum)": "Password (12 characters minimum)", "Confirmer le mot de passe": "Confirm password", "J’ai déjà reçu un code de vérification": "I already received a verification code", "ou": "or", "Continuer avec Google": "Continue with Google", "Continuer avec Microsoft": "Continue with Microsoft", "Connexion externe non configurée dans ce mode.": "External sign-in is not configured in this mode.", "Saisissez le code envoyé à votre adresse.": "Enter the code sent to your address.", "Adresse à vérifier": "Address to verify", "Code reçu par e-mail": "Code received by email", "Vérifier le code": "Verify code", "Renvoyer le code": "Resend code", "Revenir à l’inscription": "Back to sign-up", "Recevez un code pour réinitialiser votre mot de passe.": "Receive a code to reset your password.", "Adresse e-mail": "Email address", "Recevoir un code": "Get a code", "J’ai déjà reçu un code de réinitialisation": "I already received a reset code", "Code reçu": "Code received", "Nouveau mot de passe": "New password", "Réinitialiser": "Reset", "Demander un nouveau code": "Request a new code", "L’administrateur valide le métier et les droits. Une invitation fixe directement le métier.": "The administrator approves the role and permissions. An invitation sets the role directly.", "Code d’invitation (facultatif pour une demande)": "Invitation code (optional for a request)", "Confidentialité · Ne transmettez aucune donnée patient.": "Privacy · Do not share any patient data.", "Accès et comptes : l’administrateur de votre espace. Questions sur le projet : ouvrez un ticket sur le": "Access and accounts: your workspace administrator. Questions about the project: open an issue on the", "dépôt GitHub du projet": "project’s GitHub repository", ". Aucune adresse e-mail publique n’est publiée.": ". No public email address is published.", "Connexion et invitations : contactez l’administrateur de votre espace.": "Sign-in and invitations: contact your workspace administrator.", "Les dossiers, alertes et demandes d’achat sont accessibles selon le rôle indiqué dans votre profil.": "Cases, alerts and purchase requests are available according to the role in your profile.", "Ne transmettez aucune donnée patient. Les sessions expirent après 30 minutes. Le stockage cloud conserve les comptes, les dossiers et les stocks ; sans stockage cloud, les comptes restent temporaires.": "Do not share any patient data. Sessions expire after 30 minutes. Cloud storage keeps accounts, cases and stock; without cloud storage, accounts are temporary.", "Application développée par l’équipe RoboCare Sentinel (ECE Paris, MSc IA). Aucun service commercial, aucun paiement réel, aucune qualification clinique. Code source :": "Application developed by the RoboCare Sentinel team (ECE Paris, MSc AI). No commercial service, no real payment, no clinical qualification. Source code:", "Photographies Wikimedia Commons : échographe, Shixart1985 (CC BY 2.0) ; IRM 1,5 T, Sergei.Verzilin (CC BY-SA 4.0). Police Inter, SIL Open Font License 1.1. Logo et icônes : création originale RoboCare Sentinel.": "Wikimedia Commons photographs: ultrasound scanner, Shixart1985 (CC BY 2.0); 1.5 T MRI, Sergei.Verzilin (CC BY-SA 4.0). Inter font, SIL Open Font License 1.1. Logo and icons: original RoboCare Sentinel design.", "© 2026 RoboCare Sentinel · Données simulées identifiées": "© 2026 RoboCare Sentinel · Simulated data labelled", "Mon espace": "My workspace", "Fil d’Ariane": "Breadcrumb", "À propos": "About", "Contact": "Contact", "Actions principales": "Primary actions", "Priorités": "Priorities", "Tous les indicateurs": "All indicators", "Mon activité": "My work", "Espace technique": "Technical area", "Ma session": "My session", "Équipements": "Equipment", "Données & modèles": "Data & models", "Observabilité": "Observability", "Adresse e-mail ou nom d’utilisateur": "Email address or username", "Mot de passe oublié ?": "Forgot password?", "Pas encore de compte ?": "No account yet?", "Accédez à votre espace professionnel.": "Access your professional workspace.", "← Retour à la connexion": "← Back to sign in", "Accès technique par jeton": "Technical token access", "Identité du compte": "Account identity", "Prénom": "First name", "Nom": "Last name", "Enregistrer mon nom": "Save my name", "Identifiant : ": "Username: ", "Adresse de connexion : ": "Sign-in address: ", "Nom enregistré.": "Name saved.", "Enregistrement impossible : 1 à 80 caractères par champ.": "Could not save: 1 to 80 characters per field.", "Votre métier est attribué par l’administration.": "Your role is assigned by the administration.", "Dernière étape avant validation.": "Last step before approval.", "Nous vous envoyons un code de réinitialisation.": "We send you a reset code.", "Choisissez un nouveau mot de passe.": "Choose a new password.", "Vérifier mon adresse": "Verify my address", "Mot de passe oublié": "Forgot password", "Réinitialiser le mot de passe": "Reset password", "Envoyer ma demande": "Send my request", "Sans adresse e-mail : demande de compte ou invitation": "Without email: account request or invitation", "Métier demandé": "Requested role", "Nom d’utilisateur": "Username", "Créer mon compte": "Create my account", "Solution": "Solution", "Fonctionnalités": "Features", "Métiers": "Roles", "Assistance": "Support", "Menu": "Menu", "Découvrir la solution": "Discover the solution", "La gestion biomédicale, simplifiée.": "Biomedical management, simplified.", "Maintenance biomédicale hospitalière": "Hospital biomedical maintenance", "Supervision du parc": "Fleet supervision", "Interventions tracées": "Traceable interventions", "Planning de maintenance": "Maintenance planning", "Stocks et achats": "Stock and purchasing", "Mentions légales": "Legal notice", "Crédits médias": "Media credits", "Aller au contenu": "Skip to content", "Assigner et valider les interventions": "Assign and review interventions", "Dossiers sans technicien, travaux à valider pour clôture": "Unassigned cases, work awaiting closure review", "Planifier la maintenance": "Plan maintenance", "Semaine en cours, propositions à valider, absences": "Current week, proposals to review, absences", "Surveiller le parc": "Monitor the fleet", "Équipements critiques ou sans mesure récente": "Critical equipment or no recent measurement", "Stock et achats": "Stock and purchasing", "Références sous le seuil, demandes en cours": "Items below threshold, open requests", "Mes interventions": "My interventions", "Démarrer, consigner et terminer les interventions assignées": "Start, record and complete assigned interventions", "Mon planning": "My schedule", "Contrôles et rondes prévus": "Planned inspections and rounds", "Fiche équipement et QR code": "Equipment sheet and QR code", "Rechercher un équipement, consulter son historique": "Find equipment, view its history", "Pièces détachées": "Spare parts", "Disponibilité et demandes de pièces": "Availability and part requests", "Signaler un incident": "Report an incident", "Décrire l’anomalie, joindre une photo, suivre le dossier": "Describe the issue, attach a photo, follow the case", "Disponibilité des équipements": "Equipment availability", "État des équipements de votre service": "State of your department’s equipment", "Maintenances prévues": "Planned maintenance", "Créneaux où un équipement sera indisponible": "Slots when equipment will be unavailable", "Budgets à valider": "Budgets to approve", "Demandes en attente de décision financière": "Requests awaiting a financial decision", "Engagements et commandes": "Commitments and orders", "Montants approuvés, commandés et reçus": "Approved, ordered and received amounts", "Commandes et stock": "Orders and stock", "Préparer, commander et réceptionner": "Prepare, order and receive", "Devis et dossiers d’achat": "Quotes and purchase cases", "Demandes de devis et suivi fournisseurs": "Quote requests and supplier follow-up", "Livraisons planifiées": "Planned deliveries", "Réceptions prévues au planning": "Receipts scheduled in the planner", "Devis et commandes attribués": "Assigned quotes and orders", "Soumettre un devis, traiter une expédition": "Submit a quote, handle a shipment", "Comptes et accès": "Accounts and access", "Demandes de comptes, invitations, sessions": "Account requests, invitations, sessions", "Santé du service": "Service health", "Disponibilité, latences et journal technique": "Availability, latency and technical log", "Qualité des données, modèles et expérimentations": "Data quality, models and experiments", "Dossiers transverses": "Cross-role cases", "Consultation des dossiers de tous les métiers": "View cases across all roles", "Saisissez votre adresse e-mail ou nom d’utilisateur et votre mot de passe.": "Enter your email address or username and your password.","Intervention planifiée en retard":"Scheduled intervention overdue","Intervention planifiée non démarrée":"Scheduled intervention not started","Rappel : intervention planifiée":"Reminder: scheduled intervention","Planning":"Schedule","Planning de maintenance":"Maintenance schedule","Contrôles, préventif, prédictif, correctif et stock — exemple fictif":"Inspections, preventive, predictive, corrective and stock — fictional example","moteur local non installé sur ce serveur":"on-device engine not installed on this server","Analyse de 3 images de la vidéo sur l’appareil…":"Analysing 3 video frames on this device…","Analyse de l’image sur l’appareil (premier usage : chargement du modèle de vision)…":"Analysing the image on this device (first use: loading the vision model)…","Analyse d’image locale indisponible sur ce navigateur. Aucune image n’a été envoyée.":"On-device image analysis unavailable in this browser. No image was sent.","Analyse en direct (IA locale)":"Live analysis (on-device AI)","Analyse en direct de la caméra":"Live camera analysis","Analyse locale indisponible sur ce navigateur. Aucune image n’a été envoyée.":"On-device analysis unavailable in this browser. No image was sent.","Analyse vidéo locale indisponible sur ce navigateur. Aucune vidéo n’a été envoyée.":"On-device video analysis unavailable in this browser. No video was sent.","Analyser le document (OCR + IA locale)":"Analyse the document (OCR + on-device AI)","Chargement du modèle de vision sur l’appareil…":"Loading the vision model on this device…","Conversation · Lia vous écoute (sur l’appareil)":"Conversation · Lia is listening (on this device)","Dernier tour local":"Last on-device turn","Description (IA locale SmolVLM, en anglais, à vérifier)":"Description (on-device SmolVLM, to be checked)","Description d’image par IA locale (non fiable, à vérifier) :":"Image description by on-device AI (unreliable, to be checked):","Description par l’IA locale":"On-device AI description","Dictée sur l’appareil · terminez quand vous le souhaitez":"On-device dictation · finish whenever you like","Décrire la vidéo (3 images, IA locale)":"Describe the video (3 frames, on-device AI)","Décrire l’image (IA locale)":"Describe the image (on-device AI)","Effacer les modèles locaux":"Delete on-device models","Expressivité de la voix locale":"On-device voice expressiveness","Expressivité":"Expressiveness","IA locale, en anglais, à vérifier":"on-device AI, to be checked","Insérer la description générée localement dans le message ? Elle peut être inexacte ; vérifiez qu’aucune donnée confidentielle n’y figure.":"Insert the locally generated description into the message? It may be inaccurate; check that it contains no confidential data.","Insérer la description":"Insert the description","Interruption : Lia se tait, je vous écoute.":"Interrupted: Lia stops talking, I am listening.","Je vous écoute…":"Listening…","Lecture de la réponse (voix sur l’appareil)…":"Reading the answer (on-device voice)…","Lia sur l’appareil indisponible":"On-device Lia unavailable","Lia sur l’appareil prête":"On-device Lia ready","Lia sur l’appareil télécharge une seule fois environ":"On-device Lia downloads, once, about","L’analyse d’image locale télécharge une seule fois environ":"On-device image analysis downloads, once, about","Mesures de Lia sur l’appareil":"On-device Lia measurements","Mo (modèle de vision SmolVLM, version figée) depuis Hugging Face. Les images restent sur cet appareil. Continuer ?":"MB (SmolVLM vision model, pinned version) from Hugging Face. Images stay on this device. Continue?","Mo de modèles depuis Hugging Face (versions figées), puis les garde dans ce navigateur. Seuls les fichiers de modèles sont demandés : votre voix, vos images et vos textes restent sur cet appareil. Continuer ?":"MB of models from Hugging Face (pinned versions), then keeps them in this browser. Only model files are requested: your voice, images and texts stay on this device. Continue?","Modèles locaux effacés de ce navigateur. Ils seront retéléchargés à la prochaine utilisation.":"On-device models deleted from this browser. They will be downloaded again on next use.","Moteur vocal":"Voice engine","Naturelle · 0,7 s (Lia sur l’appareil)":"Natural · 0.7 s (on-device Lia)","Premier mot après":"First word after","Préparation de Lia sur l’appareil…":"Preparing on-device Lia…","Retour à la voix du navigateur ; toutes les fonctions restent disponibles.":"Back to the browser voice; every feature remains available.","Synthèse locale : première phrase audible après":"On-device synthesis: first sentence audible after","Transcription locale impossible pour ce tour. Le texte reste modifiable.":"On-device transcription failed for this turn. The text remains editable.","Transcription sur l’appareil…":"Transcribing on this device…","Téléchargement des modèles":"Downloading models","annulation d’écho indisponible : utilisez un casque":"echo cancellation unavailable: use a headset","chargement":"loading","d’audio":"of audio","fin de parole détectée en":"end of speech detected in","fin de parole → texte":"end of speech → text","image analysée en":"frame analysed in","modèles en cache":"cached models","mémoire JS de la page":"page JS memory","navigateur non compatible":"browser not supported","pour":"for","profil":"profile","total":"total","transcription":"transcription","téléchargement refusé":"download declined","Écho ignoré. À vous de parler.":"Echo ignored. Your turn to speak.","État de Lia sur l’appareil":"On-device Lia status","Voix du navigateur":"Browser voice","Lia sur l’appareil (local)":"Lia on this device (local)","voix masculine":"male voice","voix féminine":"female voice","Chargement du moteur de lecture local (une seule fois, environ 7 Mo)…":"Loading the local reading engine (once, about 7 MB)…","Lecture du texte…":"Reading text…","Lecture locale indisponible sur ce navigateur. Aucune image n’a été envoyée.":"Local reading unavailable in this browser. No image was sent.","Texte lu dans l’image":"Text read from the image","Texte lu (OCR local, à vérifier)":"Text read (local OCR, to be checked)","Aucun texte lisible détecté.":"No readable text detected.","Confiance moyenne":"Average confidence","calcul sur cet appareil":"computed on this device","Insérer le texte lu":"Insert the text read","Insérer jusqu’à 1 800 caractères lus dans l’image ? Vérifiez qu’aucune donnée patient, personnelle ou confidentielle n’y figure.":"Insert up to 1,800 characters read from the image? Check that it contains no patient, personal or confidential data.","Texte lu par OCR local (contenu non fiable, à vérifier) :":"Text read by local OCR (untrusted content, to be checked):","Lecture du texte disponible : « Lire le texte (OCR local) ». Aucun diagnostic visuel automatique.":"Text reading available: “Read text (local OCR)”. No automatic visual diagnosis.","Lire le texte (OCR local)":"Read text (local OCR)","À traiter (critique, vigilance, sans données)":"Needs attention (critical, watch, no data)","Sans données":"No data","État":"State","Service":"Department","Rechercher un équipement":"Search equipment","Parc du périmètre — état au dernier point rejoué, priorités en premier":"Fleet in scope — state at the last replayed point, priorities first","Équipement":"Equipment","Criticité":"Criticality","Indice":"Index","Point":"Point","Parc du périmètre · tableau filtrable":"Fleet in scope · filterable table","Tous les services":"All departments","Ouvrir la fiche":"Open the sheet for","Vital · prioritaire":"Vital · priority","Standard":"Standard","Aucun équipement ne correspond aux filtres.":"No equipment matches the filters.","équipements affichés":"equipment shown","Tous les points rejoués":"All replayed points","4 derniers points":"Last 4 points","2 derniers points":"Last 2 points","Fiche équipement":"Equipment sheet","Famille":"Family","État au dernier point":"State at last point","Dernier point":"Last point","Source":"Source","signal absent":"no signal","Rejeu synthétique · aucun capteur réel raccordé":"Synthetic replay · no real sensor connected","Historique des anomalies · rejeu":"Anomaly history · replay","Aucun changement d’état sur les points rejoués.":"No state change over the replayed points.","Fenêtre des graphiques":"Chart window","Clôturer l'intervention":"Close the intervention","Renvoyer au technicien":"Send back to technician","Intervention clôturée":"Intervention closed","Technicien assigné":"Assigned technician","Non assigné":"Not assigned","vous":"you","Assigner":"Assign","Réassigner":"Reassign","Choisir un technicien":"Choose a technician","Assignation":"Assignment","Réassignation":"Reassignment","Toutes":"All","Assignées à moi":"Assigned to me","Filtrer les dossiers":"Filter cases","Aucun dossier ne vous est assigné.":"No case is assigned to you.","Interventions qui me sont assignées":"Interventions assigned to me","Dossiers sans technicien assigné":"Cases without an assigned technician","Interventions à valider pour clôture":"Interventions awaiting closure review","Dossiers ouverts assignés nominativement à votre compte.":"Open cases assigned by name to your account.","Incidents et interventions ouverts à assigner.":"Open incidents and interventions to assign.","Travaux consignés par un technicien, en attente de votre validation.":"Work recorded by a technician, awaiting your review.","Clôturer après contrôle de premier niveau":"Close after first-level check","Transmettre au technicien":"Forward to technician","Recommander le remplacement":"Recommend replacement","Expédier (simulation)":"Ship (simulation)","Signaler":"Report","Qualifier":"Qualify","Valider techniquement":"Technically validate","Enregistrer l'intervention":"Record the intervention","Approuver la proposition technique":"Approve technical proposal","Demander un devis":"Request a quote","Soumettre le devis":"Submit the quote","Incident biomédical":"Biomedical incident","Signalement d’équipement":"Equipment report","Intervention":"Intervention","Dossier de remplacement":"Replacement case","Devis fournisseur":"Supplier quote","Commande":"Order","Dossier":"Case","Messages du dossier":"Case messages","Montant du devis (€)":"Quote amount (€)","Aucun dossier accessible pour ce rôle à cette étape.":"No case available for this role at this stage.","Maintenance":"Maintenance","Remplacement et achat":"Replacement and purchasing","Création":"Creation","Observation et journal":"Observation and log","Voir la photo du signalement":"View report photo","Activité IA observée":"Observed AI activity","Approuvées":"Approved","Au seuil ou en dessous":"At or below threshold","Au-dessus du seuil":"Above threshold","Chiffrés":"Priced","Commandées":"Ordered","Couverture des seuils de stock":"Stock threshold coverage","Couverture des signaux":"Signal coverage","Critique":"Critical","Demandes de stock par étape":"Stock requests by stage","Dossiers d’achat avec devis chiffré":"Purchase cases with priced quote","Durées de réparation par équipement · scénario":"Repair time by equipment · scenario","Enregistrements de banc":"Bench recordings","IRM":"MRI","Incubateur":"Incubator","Latence HTTP observée · dernières requêtes":"Observed HTTP latency · latest requests","MAE après correction de biais (kPa)":"MAE after bias correction (kPa)","MAE capteurs sans correction (kPa)":"Sensor MAE without correction (kPa)","Moniteur multiparamétrique":"Multiparameter monitor","Montants par état de commande":"Amounts by order state","Non reçus":"Not received","Normal":"Normal","Observations RespiraWorks":"RespiraWorks observations","Pompe à perfusion":"Infusion pump","Respirateur":"Ventilator","Reçus":"Received","Réception des signaux au fil du rejeu":"Signal reception over the replay","Réceptionnées":"Received","Sans devis chiffré":"Without priced quote","Sans mesure":"No measurement","Scanner":"CT scanner","Signaux non reçus · rejeu":"Signals not received · replay","Vigilance":"Watch","approved":"approved","ordered":"ordered","received":"received","submitted":"submitted","Échographe":"Ultrasound","Équipement de laboratoire":"Laboratory equipment","Équipements sans mesure au dernier point":"Equipment without measurement at last point","État des équipements au dernier point":"Equipment state at last point","Dossiers de démonstration":"Demo cases","Stock et transactions de démonstration":"Demo stock and transactions","Scénario de maintenance fictif":"Fictional maintenance scenario","Hypothèse de planification fictive":"Fictional planning assumption","Mesure HTTP":"HTTP measurement","Mesure IA":"AI measurement","Estimation énergétique":"Energy estimate","Résultat expérimental versionné":"Versioned experimental result","Stock de démonstration":"Demo stock","Maintenance fictive":"Fictional maintenance","Mesures HTTP":"HTTP measurements","Mesures IA":"AI measurements","Absence d'action autorisée pour ce métier, pas une preuve de clôture.":"No authorised action for this role; not proof of closure.","Absence réelle dans le rejeu : ne pas assimiler à un équipement normal.":"Actually missing in the replay: do not treat as normal equipment.","Banc de caractérisation d'un prototype de respirateur ; trois vitesses, sans labels de panne ni patient.":"Characterisation bench of a ventilator prototype; three speeds, no failure labels, no patient.","Chronologie du scénario, pas la télémétrie hospitalière. Un point toutes les deux secondes.":"Scenario timeline, not hospital telemetry. One point every two seconds.","Classification des configurations du banc d'essai, pas prédiction de panne.":"Test-bench configuration classification, not failure prediction.","Codes HTTP 5xx observés.":"Observed HTTP 5xx codes.","Commandes simulées, sans achat réel.":"Simulated orders, no real purchase.","Demandes de stock non clôturées.":"Open stock requests.","Dernier point du rejeu ; sans mesure ne signifie pas normal.":"Last replay point; no measurement does not mean normal.","Dernier point du scénario synthétique.":"Last point of the synthetic scenario.","Disponibilité calculée à partir des durées de réparation fictives.":"Availability computed from fictional repair times.","Dossiers autorisés, comptés côté serveur.":"Authorised cases, counted server-side.","Dossiers chiffrés visibles par ce métier.":"Priced cases visible to this role.","Durée moyenne de réparation des interventions fictives.":"Mean repair time of fictional interventions.","Délais synthétiques, distincts des mesures réseau réelles.":"Synthetic delays, distinct from real network measurements.","Enregistrements d'un ventilateur industriel ; aucune panne médicale validée.":"Industrial fan recordings; no validated medical failure.","Estimateur de MTBF sur 720 h fictives par machine.":"MTBF estimator over 720 fictional hours per machine.","Fenêtre bornée de l'instance.":"Bounded window of this instance.","Huit points par équipement visible.":"Eight points per visible equipment.","Hypothèse pédagogique fixe, indépendante des commandes et factures.":"Fixed teaching assumption, independent of orders and invoices.","Nombre de mesures de latence IA.":"Number of AI latency measurements.","Nombre de points avec réception dans le scénario.":"Number of received points in the scenario.","Ordre réel des requêtes de cette instance ; fenêtre bornée, remise à zéro au redémarrage.":"Actual request order on this instance; bounded window, reset on restart.","Points attendus moins points reçus ; mesure de couverture du scénario.":"Expected minus received points; scenario coverage measure.","Points reçus / points attendus, pas disponibilité clinique.":"Received / expected points, not clinical availability.","Quantités du catalogue de démonstration persistant.":"Quantities from the persistent demo catalogue.","Réception des points attendus sur les équipements visibles.":"Reception of expected points on visible equipment.","Références avec quantité enregistrée, seuils du catalogue de démonstration.":"Items with recorded quantity, demo catalogue thresholds.","Réponses et états réellement comptabilisés, pas un score de qualité.":"Responses and states actually counted, not a quality score.","Réponses générées dans la fenêtre instrumentée.":"Responses generated in the instrumented window.","Seuils enregistrés du catalogue fictif.":"Recorded thresholds of the fictional catalogue.","Somme des coûts des réparations fictives, hors transactions.":"Sum of fictional repair costs, excluding transactions.","Somme des demandes approuvées, commandées ou reçues.":"Sum of approved, ordered or received requests.","Somme des devis autorisés, hors paiements.":"Sum of authorised quotes, excluding payments.","Somme des heures fictives de réparation, fenêtre pédagogique de 720 h par équipement.":"Sum of fictional repair hours, 720 h teaching window per equipment.","Temps HTTP mesuré, distinct du rejeu.":"Measured HTTP time, distinct from the replay.","Transactions de démonstration enregistrées, sans achat réel.":"Recorded demo transactions, no real purchase.","Uniquement les dossiers d'achat autorisés.":"Authorised purchase cases only.","Valeur catalogue des réceptions; pas de paiement.":"Catalogue value of receipts; no payment.","Valeur catalogue par état exclusif ; ni facture ni paiement.":"Catalogue value by exclusive state; no invoice, no payment.","Décisions et signaux qui demandent une action humaine. Aucune action automatique.":"Decisions and signals that need a human action. No automatic action.","Dossiers de démonstration comptés côté serveur pour votre rôle.":"Demo cases counted server-side for your role.","Dernier point d’un rejeu synthétique. Gris = pas de mesure, jamais « normal » par défaut.":"Last point of a synthetic replay. Grey = no measurement, never “normal” by default.","Hypothèses de démonstration, pas des performances mesurées.":"Demo assumptions, not measured performance.","Articles, prix et commandes fictifs. Aucun paiement réel.":"Fictional items, prices and orders. No real payment.","Mesures observées sur ce serveur et avis humains enregistrés.":"Measurements observed on this server and recorded human feedback.","Résultats expérimentaux sur jeux publics ou industriels : pas une performance clinique.":"Experimental results on public or industrial datasets: not clinical performance.","Estimation":"Estimate","Rejeu synthétique":"Synthetic replay","Scénario fictif":"Fictional scenario","À traiter maintenant":"Needs attention now","Dossiers et décisions":"Cases and decisions","Parc · rejeu synthétique":"Fleet · synthetic replay","Maintenance · scénario fictif":"Maintenance · fictional scenario","Stock et achats · démonstration":"Stock and purchasing · demo","Plateforme et assistant · mesures":"Platform and assistant · measurements","Recherche · résultats versionnés":"Research · versioned results","Afficher":"Show","Masquer":"Hide","Données de démonstration":"Demo data","Démo":"Demo","Mesuré":"Measured","Résultat versionné":"Versioned result","Résultat expérimental versionné":"Versioned experimental result","Rejeu synthétique":"Synthetic replay","Scénario fictif":"Fictional scenario","Mesuré sur ce serveur":"Measured on this server","Estimation":"Estimate","Résultat expérimental":"Experimental result","Historique du dossier":"Case history","Aucune transition enregistrée.":"No transition recorded yet.","Confirmer":"Confirm","Annuler":"Cancel","Étape":"Step","Dossier clôturé":"Case closed","Toutes les valeurs sont à zéro sur ce périmètre.":"All values are zero in this scope.","GESTION BIOMÉDICALE":"BIOMEDICAL MANAGEMENT","SERVEUR LOCAL":"LOCAL SERVER","TEST PRIVE":"PRIVATE PREVIEW","⚙ Paramètres":"⚙ Settings","Compte":"Account","Préférences de l’application":"Application preferences","Apparence":"Appearance","Claire":"Light","Sombre":"Dark","☾ Sombre":"☾ Dark","☀ Clair":"☀ Light","Langue de l’interface":"Interface language","Langue de RoboCare AI":"RoboCare AI language","Vitesse de lecture":"Speech rate","Fin de tour vocal":"Voice turn ending","Manuelle":"Manual","Rapide · 1,2 s":"Fast · 1.2 s","Équilibrée · 2 s":"Balanced · 2 s","Longue · 3,5 s":"Long · 3.5 s","Volume des alertes de démonstration":"Demo alert volume","Notifications sonores":"Sound notifications","Tous les états":"All states","Prioritaires uniquement":"Priority only","Silencieux":"Silent","Centre de notifications":"Notification center","Toutes les notifications":"All notifications","Les réglages sonores ne modifient pas les alertes visuelles. Les documents conservent leur langue d’origine.":"Sound settings do not change visual alerts. Documents retain their original language.","Préférences du compte.":"Account preferences.","Enregistrer mes paramètres":"Save my settings","Rétablir les réglages par défaut":"Restore defaults","Avatar":"Avatar","Initiales":"Initials","Santé":"Health","Technique":"Technical","Enregistrer mon avatar":"Save avatar","Image de profil":"Profile image","Pour protéger la vie privée, utilisez une image fictive ou un avatar non identifiable. Aucun patient ni document confidentiel.":"To protect privacy, use a fictional image or non-identifiable avatar. No patients or confidential documents.","Image PNG, JPEG ou WebP":"PNG, JPEG or WebP image","Enregistrer l’image":"Save image","Retirer mon image":"Remove image","Offre et abonnement":"Plan and subscription","Démonstration — aucun abonnement payant actif.":"Demo — no active paid subscription.","Premium : aucun achat ni changement d’offre disponible dans cet environnement.":"Premium: purchases and plan changes are unavailable in this environment.","Sécurité de mon compte":"Account security","Déconnecter les autres sessions":"Sign out other sessions","Mot de passe actuel":"Current password","Nouveau mot de passe (12 caractères minimum)":"New password (at least 12 characters)","Confirmer le nouveau mot de passe":"Confirm new password","Modifier mon mot de passe":"Change password","Identifiants initiaux administrés séparément.":"Initial credentials are managed separately.","Ma session":"My session","Se déconnecter":"Sign out","ESPACE DE TRAVAIL BIOMÉDICAL":"BIOMEDICAL WORKSPACE","Votre parc. Vos équipes.":"Your equipment. Your teams.","Une plateforme.":"One platform.","Interventions, achats, données de recherche et supervision.":"Maintenance, purchasing, research data and supervision.","9 profils initiaux":"9 initial roles","Sessions contrôlées par le serveur":"Server-controlled sessions","Préproduction · parc de test. Connectez uniquement des données autorisées, sans données patient.":"Preview · test equipment. Use authorized data only, without patient information.","Connexion":"Sign in","Bienvenue dans votre espace de travail biomédical.":"Welcome to your biomedical workspace.","Identifiant":"Username","Mot de passe":"Password","Se connecter":"Sign in","Créer un compte":"Create account","Rôle demandé":"Requested role","Nouvel identifiant":"New username","Demander un compte — validation administrateur":"Request account — administrator approval","Créer avec une invitation":"Create with invitation","Non connecté":"Not signed in","Tableau de bord":"Dashboard","Dossiers & interventions":"Cases & maintenance","Stock & achats":"Inventory & purchasing","Parc & flux":"Equipment & signals","Données & qualité":"Data & quality","ⓘ À propos":"ⓘ About","Démonstration académique. Droits contrôlés côté serveur.":"Academic demo. Server-enforced permissions.","← Précédent":"← Back","Suivant →":"Forward →","Mon tableau de bord":"My dashboard","Messages des dossiers":"Case messages","Dossier":"Case","Votre message":"Your message","Envoyer le message":"Send message","Administration des utilisateurs":"User administration","Actualiser les comptes":"Refresh accounts","Activité des sessions":"Session activity","Annuaire des accès":"Access directory","Demandes de comptes à valider":"Account requests awaiting approval","Actualiser les demandes":"Refresh requests","Créer une invitation":"Create invitation","Métier autorisé":"Authorized role","Générer une invitation":"Generate invitation","Effacer le code":"Clear code","Comptes inscrits par invitation":"Accounts registered by invitation","Mes dossiers et actions autorisées":"My cases and authorized actions","Signaler une anomalie":"Report anomaly","Observation":"Observation","Extrait de journal de test":"Test log excerpt","Ou charger un fichier texte":"Or upload a text file","Photo de l’équipement":"Equipment photo","Retirer la photo":"Remove photo","Envoyer le signalement":"Submit report","Catalogue et commandes de démonstration":"Demo catalog and orders","Actualiser":"Refresh","Demandes et commandes":"Requests and orders","Journal des achats":"Purchasing log","Centre de qualité des données":"Data quality center","Vérifier les sources":"Verify sources","Contrôle à lancer.":"Verification not started.","Tester le lot fictif":"Test fictional batch","Données multimodales — SIM-001":"Multimodal data — SIM-001","Consulter les données traitées":"View processed data","Provenance et intégrité (SHA-256)":"Provenance and integrity (SHA-256)","Catalogue des données multimodales":"Multimodal data catalog","Consulter le catalogue":"View catalog","Inspection audiovisuelle — vidéo et son synchronisés":"Audiovisual inspection — synchronized video and audio","Vidéos biomédicales intégrées":"Embedded biomedical videos","Importer un média local":"Import local media","Choisir une vidéo autorisée":"Choose authorized video","Monitoring acoustique — MIMII":"Acoustic monitoring — MIMII","Charger les deux enregistrements vérifiés":"Load both verified recordings","Exploration des données — AI4I S04":"Data exploration — AI4I S04","Consulter le jeu vérifié":"View verified dataset","Provenance et statistiques":"Provenance and statistics","Observabilité technique — accès autorisé":"Technical observability — authorized access","Actualiser les indicateurs":"Refresh metrics","Tester la disponibilité":"Check availability","Journal des requêtes et alertes":"Request and alert log","Centre d’aide":"Help center","Confidentialité et données":"Privacy and data","État actuel des dossiers, stocks et alertes de démonstration autorisés.":"Current authorized demo cases, stock and alerts.","Dossier à traiter":"Case requiring action","Stock sous le seuil":"Stock below threshold","Alerte critique simulée":"Simulated critical alert","Vigilance simulée":"Simulated warning","Contrôle de réception du signal":"Signal reception check","Alerte de disponibilité API":"API availability alert","Ouvrir":"Open","Aucune notification dans cette vue.":"No notifications in this view.","Notifications temporairement indisponibles.":"Notifications temporarily unavailable.","Médecin":"Physician","Manipulateur":"Radiologic technologist","Sage-femme":"Midwife","Technicien biomédical":"Biomedical technician","Responsable biomédical":"Biomedical manager","Achats":"Purchasing","Fournisseur":"Supplier","Administrateur IT":"IT administrator","Console administrateur — supervision globale":"Administrator console — global supervision","Pilotage du parc biomédical":"Biomedical equipment management","Atelier de maintenance biomédicale":"Biomedical maintenance workshop","Espace médecin — radiologie":"Physician workspace — radiology","Espace manipulateur — équipements et signalements":"Technologist workspace — equipment and reports","Espace maternité et néonatologie":"Maternity and neonatal workspace","Pilotage financier — budgets":"Financial management — budgets","Gestion des achats et devis":"Purchasing and quotes","Espace fournisseur — devis attribués":"Supplier workspace — assigned quotes","Dossiers transverses":"Cross-role cases","Dossiers visibles":"Visible cases","Périmètre du compte":"Account scope","Actions autorisées":"Authorized actions","Droits serveur":"Server permissions","Métiers supervisés":"Supervised roles","Consultation transverse":"Cross-role viewing","Événements métier":"Business events","Journal serveur":"Server log","Parc visible":"Visible equipment","Équipements du périmètre":"Equipment in scope","Dossiers avec action":"Cases requiring action","Part avec action":"Share requiring action","Signalements":"Reports","Interventions":"Maintenance","Remplacements":"Replacements","Devis":"Quotes","Commandes":"Orders","Dossiers du métier":"Role cases","Dossiers sans action en attente":"Cases with no available action","Équipements normaux · rejeu":"Normal equipment · replay","Équipements en vigilance · rejeu":"Warning equipment · replay","Équipements critiques · rejeu":"Critical equipment · replay","Réception des signaux · rejeu":"Signal reception · replay","Signaux reçus · rejeu":"Received signals · replay","Signaux attendus · rejeu":"Expected signals · replay","Délai de réception P95 · rejeu":"Reception latency P95 · replay","MTTR · scénario":"MTTR · scenario","Temps de fonctionnement / panne · scénario":"Operating time / failure · scenario","Disponibilité · scénario":"Availability · scenario","Coût de maintenance · scénario":"Maintenance cost · scenario","Unités en stock":"Units in stock","Références à réapprovisionner":"Items to replenish","Commandes enregistrées":"Recorded orders","Demandes ouvertes":"Open requests","Engagements simulés":"Simulated commitments","Valeur des réceptions simulées":"Simulated receipt value","Budget mensuel · scénario":"Monthly budget · scenario","Devis chiffrés":"Priced quotes","Montant des devis visibles":"Visible quote value","Requêtes HTTP observées":"Observed HTTP requests","Erreurs serveur":"Server errors","Latence HTTP P95":"HTTP latency P95","Générations IA observées":"Observed AI generations","Générations chronométrées":"Timed generations","Latence IA P95":"AI latency P95","CPU cumulé des générations":"Cumulative generation CPU","Énergie CPU · estimation":"Estimated CPU energy","Enregistrements de test MIMII":"MIMII test recordings","Accuracy MIMII · test":"MIMII test accuracy","Accuracy baseline MIMII":"MIMII baseline accuracy","AUROC MIMII · test":"MIMII test AUROC","Observations yVent retenues":"Retained yVent observations","Enregistrements yVent évalués":"Evaluated yVent recordings","Accuracy yVent · configurations":"yVent configuration accuracy","Réception des alertes · P95":"Alert reception · P95","Origine et périmètre des indicateurs":"Metric provenance and scope","Avis sur l’IA":"AI feedback","Avis utiles":"Helpful feedback","Avis à améliorer":"Feedback needing improvement","ⓘ Détails":"ⓘ Details","ⓘ Périmètre et méthode":"ⓘ Scope and method","Répartition des dossiers":"Case distribution","Avancement des achats":"Purchasing progress","Charge de travail par état":"Workload by status","Dossiers visibles par métier":"Visible cases by role","Types de dossiers":"Case types","Aucun dossier":"No cases","0 dossier":"0 cases","Profil d’activité — radar":"Activity profile — radar","Profil métier — triangle":"Role profile — triangle","Montants de devis suivis":"Tracked quote values","Vue d’ensemble":"Overview","Indicateurs":"Metrics","Analyses graphiques":"Charts","Machines : images, vidéos, sons et flux":"Equipment: images, video, audio and signals","Assistant maintenance":"Maintenance assistant","Budgets et validations":"Budgets and approvals","Achats et devis":"Purchasing and quotes","Dossiers et interventions":"Cases and maintenance","Stock et achats":"Stock and purchasing","Comptes et sessions":"Accounts and sessions","Bibliothèque multimodale":"Multimodal library","Latences et traces":"Latency and traces","Votre session":"Your session","Maintenance et interventions":"Maintenance and work orders","Validation technique et remplacements":"Technical approval and replacements","Validations budgétaires":"Budget approvals","Achats et réceptions":"Purchasing and receipts","Devis et expéditions":"Quotes and shipments","Signalements à trier et dossiers":"Reports awaiting triage and cases","Signalements et dossiers":"Reports and cases","Préférences du compte synchronisées.":"Account preferences synchronized.","Enregistré et synchronisé dans le cloud.":"Saved and synchronized in the cloud.","Enregistré pour cette instance.":"Saved for this instance.","Enregistrement impossible. Réessayez.":"Could not save. Try again.","Réglages rétablis à l’écran. Enregistrez pour synchroniser.":"Defaults restored. Save to synchronize.","Activer le thème clair":"Enable light theme","Activer le thème sombre":"Enable dark theme","Références":"Items","Stock bas":"Low stock","Demandes en cours":"Open requests","Unités disponibles":"Available units","Panier de demande":"Request cart","Retirer":"Remove","Panier vide":"Empty cart","Soumettre pour validation":"Submit for approval","Ajouter au panier":"Add to cart","À valider":"Awaiting approval","Budget approuvé":"Budget approved","Refusée":"Rejected","Commandée":"Ordered","Réceptionnée":"Received","Refuser":"Reject","Valider le budget":"Approve budget","Commander (simulation)":"Order (simulation)","Confirmer la réception":"Confirm receipt","Nouveau":"New","Transmis au technicien":"Sent to technician","À trier":"Awaiting triage","Qualifié":"Qualified","Validé techniquement":"Technically approved","Intervention consignée":"Maintenance logged","Contrôle terminé":"Check completed","Revue technique":"Technical review","Remplacement validé":"Replacement approved","Budget validé":"Budget approved","Devis demandé":"Quote requested","Devis reçu":"Quote received","Commandé":"Ordered","Expédié":"Shipped","Réceptionné":"Received","Intégrité vérifiée":"Integrity verified","Source refusée":"Source rejected","Hors périmètre de démonstration":"Outside demo scope","Couverture des sources":"Source coverage","Provenance du rapport":"Report provenance","Requêtes observées":"Observed requests","Alerte readiness":"Readiness alert","Aucune":"None","Latences HTTP p50 / p95 / p99":"HTTP latency p50 / p95 / p99","Latence des dernières requêtes":"Recent request latency","Répartition des statuts HTTP":"HTTP status distribution","Distribution des latences":"Latency distribution","Générations IA":"AI generations","Réponses outils":"Tool responses","Réponses indisponibles":"Unavailable responses","P95 génération (ms)":"Generation P95 (ms)","Moteur occupé":"Engine busy","Parcours Premium de test uniquement. Aucun débit bancaire ni droit payant actif.":"Premium test flow only. No bank charge or paid entitlement.","Essayer le parcours Stripe test":"Try Stripe test checkout","Stripe test disponible.":"Stripe test available.","Mode démonstration gratuit.":"Free demo mode.","Ouvrir un abonnement de test Stripe sans paiement réel ?":"Open a Stripe test subscription without real payment?","Ouvrir Stripe test":"Open Stripe test","Vérifier le parcours test":"Verify test checkout","Parcours test confirmé. Aucun droit payant activé.":"Test checkout confirmed. No paid entitlement activated.","Parcours test non terminé.":"Test checkout incomplete.","Vérification indisponible.":"Verification unavailable.","Parcours test indisponible.":"Test checkout unavailable.","Visite guidée de l’atelier biomédical":"Guided biomedical workshop visit","Vidéo documentaire intégrée · atelier, pas une chambre hospitalière. Les étapes décrivent le parcours logiciel, pas une procédure de réparation.":"Embedded documentary video · workshop, not a hospital room. Steps describe the software workflow, not a repair procedure.","1 · Observer":"1 · Observe","2 · Signaler":"2 · Report","3 · Contrôler":"3 · Check","4 · Suivre":"4 · Track","Observer le contexte documentaire sans interpréter une panne.":"Observe the documentary context without interpreting a fault.","Consulter les dossiers et les signalements autorisés.":"Review authorized cases and reports.","Consulter la qualité et la provenance des données.":"Review data quality and provenance.","Consulter les indicateurs calculés dans le tableau de bord.":"Review calculated dashboard metrics.","Sélectionnez une étape ou lancez la vidéo.":"Select a step or play the video.","Image retirée.":"Image removed.","Image enregistrée dans le cloud.":"Image saved in the cloud.","Image enregistrée pour cette instance.":"Image saved for this instance.","Image momentanément indisponible.":"Image temporarily unavailable.","Image non enregistrée. Vérifiez le format et la taille.":"Image not saved. Check format and size.","Informations momentanément indisponibles.":"Information temporarily unavailable.","Compte technique":"Technical account","Révocation impossible.":"Could not revoke sessions.","Les deux nouveaux mots de passe doivent correspondre.":"The new passwords must match.","Mot de passe modifié. Reconnectez-vous.":"Password changed. Sign in again.","Modification refusée. Vérifiez le mot de passe actuel et réessayez.":"Change refused. Check your current password and try again.","Synchronisation indisponible.":"Synchronization unavailable.","Préférences de cette instance.":"Preferences for this instance.","Aucune observation disponible dans ce périmètre.":"No observations available in this scope.","Aucun dossier disponible.":"No cases available.","Aucune demande de démonstration.":"No demo requests.","Action enregistrée.":"Action recorded.","Prestation sur demande":"Service on request","ⓘ Articles commandés":"ⓘ Ordered items","Heure":"Time","Demande":"Request","Métier":"Role","Aucun volume accepté":"No accepted records","Contrôle temporairement indisponible.":"Verification temporarily unavailable.","Gris — données non consultées":"Gray — data not viewed","ⓘ Green AI · estimation paramétrable":"ⓘ Green AI · configurable estimate","Puissance attribuée (W)":"Attributed power (W)","Tarif électrique (€/kWh)":"Electricity price (€/kWh)","Estimer":"Estimate","Couper le son":"Mute sound","Rétablir le son":"Unmute sound","Acquitter":"Acknowledge","Alertes automatiques":"Automatic alerts","ⓘ Son et volume":"ⓘ Sound and volume","Volume des alertes":"Alert volume","Médias documentaires":"Documentary media","Veille biomédicale":"Biomedical vigilance","Message à RoboCare AI":"Message to RoboCare AI","Écrivez votre message":"Write your message","Dicter":"Dictate","Lire la réponse":"Read response","Voix automatique":"Automatic voice","Terminer le tour":"End turn","Conversation vocale":"Voice conversation","◉ Conversation vocale":"◉ Voice conversation","◼ Arrêter la conversation":"◼ Stop conversation","🎙 Dicter":"🎙 Dictate","Terminer la dictée":"Finish dictation","Langue":"Language","Voix":"Voice","Vitesse":"Rate","Fin de tour":"End of turn","Pause avant réponse automatique":"Pause before automatic reply","Voix de lecture":"Reading voice","ⓘ Langue, voix et vitesse":"ⓘ Language, voice and rate","Fermer":"Close","Plan de travail à vérifier":"Review plan","Ouvrir l’espace":"Open workspace","Exporter les votes anonymisés":"Export anonymized votes","Apprentissage de préférences · hors ligne":"Preference learning · offline","Entraîner le prototype de récompense":"Train reward prototype","Préférer A":"Prefer A","Préférer B":"Prefer B","Équivalentes":"Equivalent","Sessions actives":"Active sessions","Expiration":"Expiration","Répartition cumulée des dossiers":"Cumulative case distribution","Dossiers avec et sans action":"Cases with and without action","Avec action":"With action","Sans action":"Without action"});
let uiLocale="fr-FR",lastDashboard=null,planning=null,profileFirstName="";
const T=value=>uiLocale==="en-US"&&typeof value==="string"&&Object.hasOwn(uiTranslations,value)?uiTranslations[value]:value;
const L=(fr,en)=>uiLocale==="en-US"?en:fr;
function trNote(note){if(typeof note!=="string")return note;return note.split(" · ").map(part=>{const m=part.match(/^(.*) SHA-256 du rapport : ([0-9a-f]{64})$/);return m?T(m[1])+L(" SHA-256 du rapport : "," Report SHA-256: ")+m[2]:T(part);}).join(" · ");}
window.RCSLocale={translate:T,get language(){return uiLocale;}};
const staticUI=[],walker=document.createTreeWalker(document.documentElement,NodeFilter.SHOW_TEXT);
for(let node=walker.nextNode();node;node=walker.nextNode()){
 const fr=node.nodeValue.trim();
 if(Object.hasOwn(uiTranslations,fr)&&!node.parentElement.closest("script,style,pre,code,textarea")){
  const raw=node.nodeValue;staticUI.push({node,fr,leading:raw.match(/^\s*/)[0],trailing:raw.match(/\s*$/)[0]});
 }
}
function translatedMap(values){const map={};for(const [key,value] of Object.entries(values))Object.defineProperty(map,key,{enumerable:true,get:()=>T(value)});return map;}
function applyLocale(value){
 uiLocale=value==="en-US"?"en-US":"fr-FR";document.documentElement.lang=uiLocale;
 if(typeof syncPublicLocale==="function")syncPublicLocale();
 document.querySelectorAll(".password-toggle").forEach(b=>b.dispatchEvent(new Event("rcs-locale")));
 for(const {node,fr,leading,trailing} of staticUI)if(node.isConnected&&[fr,uiTranslations[fr]].includes(node.nodeValue.trim()))node.nodeValue=leading+T(fr)+trailing;
 if(currentRole){
  el("identity").textContent=roleNames[currentRole]||currentRole;el("profile-role").textContent=roleNames[currentRole]||currentRole;
  el("session-title").textContent=T("Votre session");
  for(const node of el("dashboard-views")?.querySelectorAll("button")||[])node.textContent=T({overview:"Priorités",kpis:"Tous les indicateurs",charts:"Analyses graphiques"}[node.dataset.view]||"");
  if(lastDashboard)showDashboard(lastDashboard,currentRole);renderRoleActions(currentRole);
  syncNavigation();renderNotifications();planning?.render();
  if(token)refresh(generation).catch(()=>{});
 }
}

let profileInitials="RC";
let profilePhotoUrl=null;
function clearProfilePhoto(){if(profilePhotoUrl)URL.revokeObjectURL(profilePhotoUrl);profilePhotoUrl=null;}
function renderProfileAvatar(){const icon=el("profile-avatar-choice").value||profileInitials;for(const id of ["profile-avatar","profile-avatar-badge"]){const target=el(id);target.replaceChildren();if(profilePhotoUrl){const img=document.createElement("img");img.src=profilePhotoUrl;img.alt="";target.append(img);}else target.textContent=icon;}}
function applyProfilePhoto(encoded){clearProfilePhoto();if(encoded){const bytes=Uint8Array.from(atob(encoded),c=>c.charCodeAt(0));profilePhotoUrl=URL.createObjectURL(new Blob([bytes],{type:"image/png"}));}renderProfileAvatar();el("profile-photo-remove").disabled=!profilePhotoUrl;}
async function loadProfilePhoto(g){try{const r=await request("/api/profile/photo");if(g!==generation)return;applyProfilePhoto(r.photo);}catch{if(g===generation)el("profile-photo-status").textContent=T("Image momentanément indisponible.");}}
async function saveProfilePhoto(remove=false){if(!token)return;const g=generation;const file=el("profile-photo-file").files[0];const buttons=[el("profile-photo-upload"),el("profile-photo-remove")];for(const b of buttons)b.disabled=true;try{let photo=null;if(!remove){if(!file||!["image/png","image/jpeg","image/webp"].includes(file.type)||file.size>5000000)throw Error("Choisissez une image de moins de 5 Mo.");const bitmap=await createImageBitmap(file);try{const canvas=document.createElement("canvas");canvas.width=canvas.height=192;const side=Math.min(bitmap.width,bitmap.height);canvas.getContext("2d",{alpha:false}).drawImage(bitmap,(bitmap.width-side)/2,(bitmap.height-side)/2,side,side,0,0,192,192);photo=canvas.toDataURL("image/png").split(",")[1];}finally{bitmap.close();}}if(g!==generation)return;const r=await request("/api/profile/photo",{photo});if(g!==generation)return;applyProfilePhoto(r.photo);el("profile-photo-file").value="";el("profile-photo-status").textContent=remove?"Image retirée.":r.persistence==="cloud_postgresql"?"Image enregistrée dans le cloud.":"Image enregistrée pour cette instance.";}catch(err){if(g===generation)el("profile-photo-status").textContent=T("Image non enregistrée. Vérifiez le format et la taille.");}finally{if(g===generation){buttons[0].disabled=false;buttons[1].disabled=!profilePhotoUrl;}}}
el("profile-photo-upload").addEventListener("click",()=>saveProfilePhoto());
el("profile-photo-remove").addEventListener("click",()=>{if(window.confirm("Retirer votre image de profil ?"))saveProfilePhoto(true);});

const defaultAccountPreferences={avatar:"",language:"fr-FR",speed:110,theme:"light",alert_volume:80,turn_pause:"2000",ui_locale:"fr-FR",notice_level:"all",notice_filter:"all"};
let accountPreferences={...defaultAccountPreferences};
function readPreference(key,fallback){try{return localStorage.getItem(key)??fallback;}catch{return fallback;}}
function storePreference(key,value){try{localStorage.setItem(key,value);}catch{}}
function refreshProfilePreferences(){
 const avatar=readPreference("rcs-avatar","");el("profile-avatar-choice").value=["✚","⚙","◆"].includes(avatar)?avatar:"";renderProfileAvatar();
 el("profile-language").value=readPreference("rcs-ai-language","fr-FR")==="en-US"?"en-US":"fr-FR";el("profile-ui-locale").value=uiLocale;const level=readPreference("rcs-notice-level","all"),filter=readPreference("rcs-notice-filter","all");el("profile-notice-level").value=["all","priority","silent"].includes(level)?level:"all";el("profile-notice-filter").value=filter==="priority"?"priority":"all";
 const speed=Number(readPreference("rcs-ai-rate","1.1"));el("profile-speed").value=String(Number.isFinite(speed)?Math.min(1.35,Math.max(.85,speed)):1.1);el("profile-speed-value").textContent=Number(el("profile-speed").value).toFixed(2).replace(".",",")+"×";
 el("profile-theme").value=document.documentElement.dataset.theme==="dark"?"dark":"light";
 const turn=readPreference("rcs-turn-pause","2000");el("profile-turn").value=["manual","1200","2000","3500"].includes(turn)?turn:"2000";
 const volume=Number(readPreference("rcs-alert-volume","80"));el("profile-volume").value=String(Number.isFinite(volume)?Math.min(100,Math.max(0,volume)):80);el("profile-volume-value").textContent=el("profile-volume").value+" %";
}
function applyVoiceSettings(){assistant?.setPreferences(el("profile-language").value,Number(el("profile-speed").value),el("profile-turn").value);}
el("profile-avatar-choice").addEventListener("change",()=>{storePreference("rcs-avatar",el("profile-avatar-choice").value);refreshProfilePreferences();});
el("profile-language").addEventListener("change",()=>{storePreference("rcs-ai-language",el("profile-language").value);applyVoiceSettings();});
el("profile-speed").addEventListener("input",()=>{storePreference("rcs-ai-rate",el("profile-speed").value);el("profile-speed-value").textContent=Number(el("profile-speed").value).toFixed(2).replace(".",",")+"×";applyVoiceSettings();});
el("profile-turn").addEventListener("change",()=>{storePreference("rcs-turn-pause",el("profile-turn").value);applyVoiceSettings();});
el("profile-ui-locale").addEventListener("change",()=>{applyLocale(el("profile-ui-locale").value);applyTheme(document.documentElement.dataset.theme);});
el("profile-notice-level").addEventListener("change",()=>{storePreference("rcs-notice-level",el("profile-notice-level").value);});
el("profile-notice-filter").addEventListener("change",()=>{storePreference("rcs-notice-filter",el("profile-notice-filter").value);renderNotifications();});
el("profile-volume").addEventListener("input",()=>{storePreference("rcs-alert-volume",el("profile-volume").value);el("profile-volume-value").textContent=el("profile-volume").value+" %";const v=el("replay-alert-volume");if(v)v.value=el("profile-volume").value;});
for(const id of ["profile-menu","settings-menu","notifications-menu"])el(id).addEventListener("toggle",()=>{if(el(id).open){for(const other of ["profile-menu","settings-menu","notifications-menu"])if(other!==id)el(other).open=false;if(id==="notifications-menu")loadNotifications(generation);else refreshProfilePreferences();if(id==="profile-menu")loadOwnAccount(generation);}});
function applyAccountPreferences(p){accountPreferences={...defaultAccountPreferences,...p};const v=accountPreferences;storePreference("rcs-avatar",v.avatar);storePreference("rcs-ai-language",v.language);storePreference("rcs-ai-rate",String(v.speed/100));storePreference("rcs-theme",v.theme);storePreference("rcs-alert-volume",String(v.alert_volume));storePreference("rcs-turn-pause",v.turn_pause);storePreference("rcs-notice-level",v.notice_level);storePreference("rcs-notice-filter",v.notice_filter);applyLocale(v.ui_locale);applyTheme(v.theme);refreshProfilePreferences();applyVoiceSettings();const volume=el("replay-alert-volume");if(volume)volume.value=String(v.alert_volume);}
let notificationSnapshot=null,notificationSequence=0;
function renderNotifications(){
 const data=notificationSnapshot,root=el("notification-list");root.replaceChildren();
 const filter=readPreference("rcs-notice-filter","all");
 el("notification-count").textContent=String(data?(filter==="priority"?data.priority:data.total):0);
 if(!data)return;
 const items=(data.items||[]).filter(i=>filter!=="priority"||i.severity!=="info");
 if(!items.length){const p=document.createElement("p");p.textContent=T("Aucune notification dans cette vue.");root.append(p);}
 for(const item of items){const row=document.createElement("article");row.dataset.severity=item.severity;const label=document.createElement("strong"),detail=document.createElement("small"),button=document.createElement("button");label.textContent=T(item.label);detail.textContent=item.detail;button.type="button";button.className="secondary";button.textContent=T("Ouvrir");button.disabled=!navAllowed(item.destination);button.addEventListener("click",()=>{if(navAllowed(item.destination)){el("notifications-menu").open=false;navigateWorkspace(item.destination);}});row.append(label,detail,button);root.append(row);}
}
async function loadNotifications(g){
 if(g!==generation||!token)return;
 const seq=++notificationSequence;
 try{const data=await request("/api/notifications");if(g!==generation||seq!==notificationSequence)return;notificationSnapshot=data;el("notification-status").textContent="";renderNotifications();}
 catch{if(g===generation&&seq===notificationSequence)el("notification-status").textContent=T("Notifications temporairement indisponibles.");}
}
el("notification-refresh").addEventListener("click",()=>loadNotifications(generation));
setInterval(()=>{if(token&&document.visibilityState==="visible")loadNotifications(generation);},45000);
let preferenceSaving=false;
async function saveProfile(avatarOnly=false){if(!token||preferenceSaving)return;const g=generation;preferenceSaving=true;const buttons=[el("profile-save"),el("profile-avatar-save")];for(const b of buttons)b.disabled=true;const status=el(avatarOnly?"profile-account-sync":"profile-sync");try{
 const avatar=el("profile-avatar-choice").value;
 const changes=avatarOnly?{...accountPreferences,avatar}:{...accountPreferences,avatar,language:el("profile-language").value,speed:Math.round(Number(el("profile-speed").value)*100),theme:document.documentElement.dataset.theme,alert_volume:Number(el("profile-volume").value),turn_pause:el("profile-turn").value,ui_locale:el("profile-ui-locale").value,notice_level:el("profile-notice-level").value,notice_filter:el("profile-notice-filter").value};
 const r=await request("/api/profile/preferences",changes);if(g!==generation)return;applyAccountPreferences(r.preferences);status.textContent=r.persistence==="cloud_postgresql"?"Enregistré et synchronisé dans le cloud.":"Enregistré pour cette instance.";
 }catch(error){if(g===generation){status.textContent=error.message+(error.status===401?" Reconnectez-vous pour synchroniser.":"")+(error.requestId?" Référence : "+error.requestId:"");}}finally{if(g===generation){preferenceSaving=false;for(const b of buttons)b.disabled=false;}}}
el("profile-save").addEventListener("click",()=>saveProfile(false));
el("profile-avatar-save").addEventListener("click",()=>saveProfile(true));
el("profile-reset").addEventListener("click",()=>{if(!window.confirm("Rétablir les réglages par défaut ? Puis enregistrez pour les synchroniser."))return;const keep=accountPreferences.avatar;applyAccountPreferences({...defaultAccountPreferences,avatar:keep});el("profile-sync").textContent=T("Réglages rétablis à l’écran. Enregistrez pour synchroniser.");});
async function loadPremium(g){
 try{const r=await request("/api/profile/premium");if(g!==generation)return;el("premium-start").hidden=!r.checkout_configured;el("premium-status").textContent=r.checkout_configured?T("Stripe test disponible.") : T("Mode démonstration gratuit.");}catch{if(g===generation)el("premium-status").textContent=T("Mode démonstration gratuit.");}
}
el("premium-start").addEventListener("click",async()=>{
 const g=generation;if(!token||!window.confirm(T("Ouvrir un abonnement de test Stripe sans paiement réel ?")))return;
 const button=el("premium-start"),root=el("premium-checkout");button.disabled=true;root.replaceChildren();
 try{const r=await request("/api/profile/premium",{confirm_test:true});if(g!==generation)return;
  const a=document.createElement("a");a.href=r.checkout_url;a.target="_blank";a.rel="noopener noreferrer";a.textContent=T("Ouvrir Stripe test");root.append(a);
  const check=document.createElement("button");check.type="button";check.textContent=T("Vérifier le parcours test");
  check.addEventListener("click",async()=>{try{const s=await request("/api/profile/premium",{session_id:r.session_id});if(g===generation)el("premium-status").textContent=T(s.test_checkout_complete?"Parcours test confirmé. Aucun droit payant activé.":"Parcours test non terminé.");}catch{if(g===generation)el("premium-status").textContent=T("Vérification indisponible.");}});root.append(check);
 }catch{if(g===generation)el("premium-status").textContent=T("Parcours test indisponible.");}finally{if(g===generation)button.disabled=false;}
});
async function loadOwnAccount(g){if(!token)return;loadPremium(g);try{const r=await request("/api/profile/account");if(g!==generation)return;const fullName=[r.first_name,r.last_name].filter(Boolean).join(" ");el("profile-account-name").textContent=r.username?(fullName?fullName+" · ":"")+T("Identifiant : ")+r.username:"Compte technique";el("profile-first").value=r.first_name||"";profileFirstName=String(r.first_name||"").trim();if(lastDashboard&&profileFirstName)el("dashboard-greeting").textContent=L("Bonjour, ","Hello, ")+profileFirstName;el("profile-last").value=r.last_name||"";el("profile-email").textContent=r.email?T("Adresse de connexion : ")+r.email:"";el("profile-identity-form").hidden=!r.username||r.username.startsWith("email-");if(fullName){profileInitials=((r.first_name||"")[0]||"")+((r.last_name||"")[0]||"");profileInitials=profileInitials.toUpperCase()||profileInitials;renderProfileAvatar();}el("account-display-name").textContent=fullName;el("account-display-name").hidden=!fullName;el("profile-sessions").textContent=r.active_sessions+" session(s) active(s) · "+(r.session_expires_in===null?"accès technique":Math.ceil(r.session_expires_in/60)+" min restantes");el("profile-revoke").disabled=r.active_sessions<2||r.session_expires_in===null;el("profile-password-form").hidden=!r.password_change_available;el("profile-password-note").hidden=r.password_change_available;el("profile-password-note").textContent=r.username?.startsWith("email-")?"Mot de passe géré par Neon Auth : utilisez « Mot de passe oublié » à la connexion.":"Identifiants initiaux administrés séparément.";}catch{if(g===generation){el("profile-account-name").textContent=T("Informations momentanément indisponibles.");el("profile-revoke").disabled=true;el("profile-password-form").hidden=true;}}}
el("profile-identity-form").addEventListener("submit",async event=>{event.preventDefault();const g=generation;const button=el("profile-identity-form").querySelector("button");button.disabled=true;try{await request("/api/profile/identity",{first_name:el("profile-first").value.trim(),last_name:el("profile-last").value.trim()});if(g!==generation)return;el("profile-identity-status").textContent=T("Nom enregistré.");await loadOwnAccount(g);}catch{if(g===generation)el("profile-identity-status").textContent=T("Enregistrement impossible : 1 à 80 caractères par champ.");}finally{button.disabled=false;}});
el("profile-revoke").addEventListener("click",async()=>{if(!window.confirm("Déconnecter les autres sessions de votre compte ?"))return;const g=generation;try{const r=await request("/api/profile/sessions",null,token,"DELETE");if(g!==generation)return;el("profile-security-status").textContent=r.revoked+" autre(s) session(s) révoquée(s).";await loadOwnAccount(g);}catch{if(g===generation)el("profile-security-status").textContent=T("Révocation impossible.");}});
el("profile-password-form").addEventListener("submit",async event=>{event.preventDefault();const g=generation;const form=el("profile-password-form");const current=el("profile-current-password").value,password=el("profile-new-password").value;if(password!==el("profile-confirm-password").value){el("profile-security-status").textContent=T("Les deux nouveaux mots de passe doivent correspondre.");return;}if(!window.confirm("Modifier le mot de passe et fermer toutes vos sessions ?"))return;form.querySelector("button").disabled=true;try{await request("/api/profile/password",{current_password:current,new_password:password});if(g!==generation)return;clearSession();el("status").textContent=T("Mot de passe modifié. Reconnectez-vous.");}catch{if(g===generation)el("profile-security-status").textContent=T("Modification refusée. Vérifiez le mot de passe actuel et réessayez.");}finally{form.reset();form.querySelector("button").disabled=false;}});
el("profile-session").addEventListener("click",()=>{el("profile-menu").open=false;navigateWorkspace("session-overview");});
el("profile-logout").addEventListener("click",()=>el("logout").click());
document.addEventListener("keydown",event=>{if(event.key==="Escape"){for(const id of ["profile-menu","settings-menu","notifications-menu"]){const menu=el(id);if(menu.open){menu.open=false;menu.querySelector("summary").focus();}}}});
document.addEventListener("pointerdown",event=>{for(const id of ["profile-menu","settings-menu","notifications-menu"]){const menu=el(id);if(menu.open&&!menu.contains(event.target))menu.open=false;}});
function applyTheme(theme){document.documentElement.dataset.theme=theme;const dark=theme==="dark";const b=el("theme-toggle");b.textContent=T(dark?"☀ Clair":"☾ Sombre");b.setAttribute("aria-label",T(dark?"Activer le thème clair":"Activer le thème sombre"));b.setAttribute("aria-pressed",String(dark));document.querySelector('meta[name="theme-color"]').content=dark?"#111d29":"#f3f6fa";el("profile-theme").value=theme;}
let savedTheme="light";try{savedTheme=localStorage.getItem("rcs-theme")==="dark"?"dark":"light";}catch{}
applyTheme(savedTheme);el("theme-toggle").addEventListener("click",()=>{const theme=document.documentElement.dataset.theme==="dark"?"light":"dark";applyTheme(theme);storePreference("rcs-theme",theme);});
el("profile-theme").addEventListener("change",()=>{applyTheme(el("profile-theme").value);storePreference("rcs-theme",el("profile-theme").value);});

const roleNames=translatedMap({clinical_staff:"Médecin",operator:"Manipulateur",midwife:"Sage-femme",biomedical_technician:"Technicien biomédical",biomedical_manager:"Responsable biomédical",finance:"Finance",procurement:"Achats",supplier:"Fournisseur",it_admin:"Administrateur IT"});
const roleDescriptions={clinical_staff:'Consulte les équipements et signale les incidents.',operator:'Signale les anomalies observées.',midwife:'Signale les incidents de son périmètre.',biomedical_technician:'Qualifie les incidents et consigne les interventions.',biomedical_manager:'Supervise le parc et valide techniquement les dossiers.',finance:'Valide les propositions financières.',procurement:'Gère les demandes de devis.',supplier:'Répond aux devis attribués.',it_admin:'Administre les comptes, sessions et paramètres, sans validation métier.'};
const actions = {close_first_level:"Clôturer après contrôle de premier niveau",triage:"Transmettre au technicien",recommend_replacement:"Recommander le remplacement",order:"Commander (simulation)",ship:"Expédier (simulation)",receive:"Confirmer la réception",report:"Signaler",qualify:"Qualifier",validate:"Valider techniquement",record:"Enregistrer l'intervention",propose:"Approuver la proposition technique",financial_approve:"Valider le budget",request_quote:"Demander un devis",submit:"Soumettre le devis",close:"Clôturer l'intervention",reopen:"Renvoyer au technicien"};
// Page servie par la route de connexion de la passerelle (Render, Azure, quelle que soit l’URL) : ses scripts sont sous /connexion/.
const servedViaConnexion=!!document.querySelector('script[src^="/connexion/"]');
async function request(path, data, session=token, method=null) {
  const options={headers:{Authorization:"Bearer "+session},cache:"no-store"};
  if(method)options.method=method;
  if(data){options.method="POST";options.headers["Content-Type"]="application/json";options.body=JSON.stringify(data);}
  if ((location.pathname === "/connexion"||location.hostname==="robotcare-sentinel.onrender.com"||servedViaConnexion) && data &&
      (["/api/login", "/api/account-requests", "/api/register"].includes(path)||path.startsWith("/api/auth/email/"))) path = "/connexion" + path;
  const controller=new AbortController();options.signal=controller.signal;
  const timeout=setTimeout(()=>controller.abort(),path.includes("/api/lab/fleet/")?120000:60000);
  try{
    const response=await fetch(path,options);
    if(!response.ok){
      let payload={};try{payload=await response.json();}catch{}
      const code=typeof payload.error==="string"?payload.error:"";
      const messages={invalid_preferences:"Réglages invalides : vérifiez les valeurs.",preferences_unavailable:"Stockage des réglages momentanément inaccessible.",identity_state_unavailable:"Le service de session est momentanément inaccessible.",invalid_profile_photo:"Format ou taille d’image non accepté.",managed_auth_refused:"Adresse, mot de passe ou code non validé.",managed_auth_unavailable:"Le service d’authentification est momentanément inaccessible.",stale_state:L("Ce dossier a été modifié par un autre intervenant. Rien n’a été enregistré : vérifiez son nouvel état.","This case was changed by someone else. Nothing was saved: check its new state."),workflow_unavailable:L("Service des dossiers indisponible. Aucune modification n’a été enregistrée.","Case service unavailable. No change was saved."),operation_denied:L("Action non autorisée pour votre rôle ou à cette étape du dossier.","Action not allowed for your role or at this stage of the case."),invalid_quote:L("Montant du devis refusé : saisissez un montant entre 0,01 € et 1 000 000 €.","Quote amount refused: enter an amount between €0.01 and €1,000,000."),quote_amount_required:L("Un devis doit indiquer un montant.","A quote must include an amount.")};
      const err=new Error(messages[code]||(response.status===429?"Trop de tentatives. Réessayez dans une minute.":response.status===409?L("Conflit : les données ont changé. Actualisez puis réessayez.","Conflict: the data changed. Refresh and try again."):response.status===401?"Session refusée":response.status===403?"Action non autorisée":"Requête impossible (HTTP "+response.status+")."));
      err.status=response.status;err.code=code;err.payload=payload;err.requestId=response.headers.get("X-Request-ID");
      if(response.status===401&&code==="authentication_required"&&session&&session===token)setTimeout(()=>sessionExpired(session),0);
      throw err;
    }
    return await response.json();
  }catch(error){if(error.name==="AbortError")throw new Error("Le serveur n’a pas confirmé l’opération dans le délai prévu. Actualisez pour vérifier son résultat.");throw error;}
  finally{clearTimeout(timeout);}
}
const roleDashboardTitles=translatedMap({it_admin:"Console administrateur — supervision globale",biomedical_manager:"Pilotage du parc biomédical",biomedical_technician:"Atelier de maintenance biomédicale",clinical_staff:"Espace médecin — radiologie",operator:"Espace manipulateur — équipements et signalements",midwife:"Espace maternité et néonatologie",finance:"Pilotage financier — budgets",procurement:"Gestion des achats et devis",supplier:"Espace fournisseur — devis attribués"});
let navTrail=[],navPosition=-1;
function navAllowed(id){const link=Array.from(el("workspace").querySelectorAll("nav a")).find(a=>a.getAttribute("href")==="#"+id);const target=el(id);return !!token&&!!link&&!link.hidden&&!!target&&!target.closest("[hidden]");}
function setDetailCrumb(label){const d=el("crumb-detail"),sep=el("crumb-detail-sep");if(!d||!sep)return;d.textContent=label||"";d.hidden=sep.hidden=!label;}
function syncNavigation(){el("nav-back").disabled=navPosition<=0;el("nav-forward").disabled=navPosition>=navTrail.length-1;const id=navTrail[navPosition];const links=Array.from(el("workspace").querySelectorAll("nav a"));for(const a of links){if(a.getAttribute("href")==="#"+id)a.setAttribute("aria-current","location");else a.removeAttribute("aria-current");}{const cur=links.find(a=>a.getAttribute("href")==="#"+id);el("nav-current").textContent=(cur?.querySelector(".nav-label")||cur)?.textContent||"Tableau de bord";}setDetailCrumb("");if(window.matchMedia?.("(max-width: 600px)").matches)links.find(a=>a.getAttribute("aria-current"))?.scrollIntoView({block:"nearest",inline:"center"});}
function guidedMediaPath(){return location.pathname==="/connexion"||location.hostname==="robotcare-sentinel.onrender.com"?"/connexion/media/PORTAL-BIOMED-01.webm":"/media/PORTAL-BIOMED-01.webm";}
function loadGuidedVideo(force=false){
 const video=el("guided-video"),status=el("guided-media-status"),retry=el("guided-video-retry"),src=guidedMediaPath();
 if(!force&&video.getAttribute("src")===src&&!video.error){if(video.readyState>=1&&Number.isFinite(video.duration))status.textContent=T("Vidéo prête")+" · "+Math.ceil(video.duration)+" s";return;}
 video.pause();retry.hidden=true;status.textContent=T("Chargement de la vidéo…");video.src=src;video.load();
}
const guidedPlayer=el("guided-video");
guidedPlayer.addEventListener("loadedmetadata",()=>{if(!token||!guidedPlayer.getAttribute("src"))return;el("guided-media-status").textContent=T("Vidéo prête")+" · "+Math.ceil(guidedPlayer.duration)+" s";el("guided-video-retry").hidden=true;});
guidedPlayer.addEventListener("error",()=>{if(!token||!guidedPlayer.getAttribute("src"))return;el("guided-media-status").textContent=T("La vidéo n’a pas pu être chargée. Réessayez ou contactez le support.");el("guided-video-retry").hidden=false;});
el("guided-video-retry").addEventListener("click",()=>{if(token)loadGuidedVideo(true);});
function setupGuidedVisit(){
 const video=el("guided-video"),root=el("guided-steps"),caption=el("guided-caption");
 loadGuidedVideo();
 root.replaceChildren();
 for(const [label,detail,dest] of [
 ["1 · Observer","Observer le contexte documentaire sans interpréter une panne.","equipment-monitor"],
 ["2 · Signaler","Consulter les dossiers et les signalements autorisés.","business-panel"],
 ["3 · Contrôler","Consulter la qualité et la provenance des données.","data-panel"],
 ["4 · Suivre","Consulter les indicateurs calculés dans le tableau de bord.","role-dashboard"]]){
  const b=document.createElement("button");b.type="button";b.textContent=T(label);b.addEventListener("click",()=>{caption.textContent=T(detail);if(navAllowed(dest)){video.pause();navigateWorkspace(dest);}});b.disabled=!navAllowed(dest);root.append(b);
 }
 caption.textContent=T("Sélectionnez une étape ou lancez la vidéo.");
}
async function loadSessionOverview(g){
 const status=el("session-overview-status"),root=el("session-overview-kpis");
 if(!token||g!==generation)return;
 try{const a=await request("/api/profile/account");if(g!==generation)return;
  root.replaceChildren(dashboardCard("Identifiant",a.username||T("Compte technique"),"Compte authentifié"),dashboardCard("Métier",roleNames[a.role]||a.role,"Droits du serveur"),dashboardCard("Sessions actives",a.active_sessions,"Sessions du compte uniquement"),dashboardCard("Expiration",a.session_expires_in===null?"Accès technique":Math.ceil(a.session_expires_in/60)+" min","Durée restante de la session"),dashboardCard("Offre et abonnement","Démonstration","Aucun paiement réel"),dashboardCard("Langue de l’interface",uiLocale==="en-US"?"English":"Français","Préférence du compte"));
  status.textContent="";
 }catch{if(g===generation)status.textContent=T("Informations momentanément indisponibles.");}
}
el("session-refresh").addEventListener("click",()=>loadSessionOverview(generation));
el("session-open-account").addEventListener("click",()=>{el("profile-menu").open=true;el("profile-menu").scrollIntoView({block:"nearest"});});
el("session-open-settings").addEventListener("click",()=>{el("settings-menu").open=true;el("settings-menu").scrollIntoView({block:"nearest"});});
el("session-signout").addEventListener("click",()=>el("logout").click());
function navigateWorkspace(id,record=true){if(!navAllowed(id))return;if(id==="maintenance-assistant"){assistant?.open();return;}if(record&&navTrail[navPosition]!==id){navTrail=navTrail.slice(0,navPosition+1);navTrail.push(id);if(navTrail.length>40)navTrail.shift();navPosition=navTrail.length-1;}syncNavigation();
assistant?.setEquipment(id==="equipment-monitor"?focusedEquipment:null);
for(const page of el("workspace").querySelectorAll(".workspace-content > section, .workspace-content > #data-panel"))page.classList.toggle("page-inactive",page.id!==id);
el("session-panel").classList.remove("page-inactive");
if(id==="session-overview")loadSessionOverview(generation);
if(id==="messages-panel")loadDiscussion();else if(discussionRecorder)resetDiscussionMedia();
if(id==="monitor-panel")showMetrics(generation);
if(id==="inventory-panel")showInventory(generation);
if(id==="planning-panel")showPlanning();
if(id==="data-panel"){showSourceQuality(generation);setupGuidedVisit();loadLab(generation);loadFleetLab(generation);}else{el("guided-video").pause();labSeq++;clearLabSample();clearFleetLab();}
window.scrollTo({top:0,behavior:"instant"});}
el("workspace").querySelector("nav").addEventListener("click",e=>{const a=e.target.closest("a");if(!a)return;e.preventDefault();navigateWorkspace(a.getAttribute("href").slice(1));});
document.querySelector(".header-help").addEventListener("click",()=>{el("help-center").open=true;});
for(const [id,direction] of [["nav-back",-1],["nav-forward",1]])el(id).addEventListener("click",()=>{const next=navPosition+direction;if(next<0||next>=navTrail.length||!navAllowed(navTrail[next]))return;navPosition=next;navigateWorkspace(navTrail[next],false);});
function dashboardCard(label,value,note){const a=document.createElement("article"),h=document.createElement("span"),v=document.createElement("strong"),info=document.createElement("details"),trigger=document.createElement("summary"),n=document.createElement("small");const absent=value==null||value==="ND";h.textContent=T(label);if(absent)return document.createDocumentFragment();v.textContent=T(String(value));info.className="kpi-info";trigger.textContent=T("ⓘ Détails");trigger.setAttribute("aria-label",T("ⓘ Détails")+" : "+T(label));n.textContent=trNote(note);info.append(trigger,n);a.append(h,v,info);return a;}
// Compact navigation icons, no external assets or tracking.
const navPaths={"planning-panel":"M4 5h16v15H4z M4 10h16 M8 3v4 M16 3v4 M8 14h.01 M12 14h.01 M16 14h.01 M8 17h.01 M12 17h.01","inventory-panel":"M12 3l4 2.2v4.4L12 12 8 9.6V5.2z M8 12l4 2.2v4.4L8 21l-4-2.4v-4.4z M16 12l4 2.2v4.4L16 21l-4-2.4v-4.4z","session-overview":"M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8 M4 21v-2a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v2","role-dashboard":"M3.5 17.5a8.5 8.5 0 1 1 17 0 M12 16l3.5-4.5 M6.5 14.5h1 M16.5 14.5h1 M12 8v1 M12 16h.01","business-panel":"M14.7 6.3a4 4 0 0 0-5.4 5.4L3.5 17.5l3 3 5.8-5.8a4 4 0 0 0 5.4-5.4l-2.5 2.5-2.4-.6-.6-2.4z M14.5 14.5l5 5 M17 21l4-4","messages-panel":"M3 4h18v13H9l-6 4z M7 9h10 M7 13h7","equipment-monitor":"M4 4h16v13H4z M9 21h6 M12 17v4 M6.5 11h3l1.5-3 2.5 6 1.5-3h2.5","maintenance-assistant":"M5 5h14v14H5z M12 1v4 M9 10h.1 M15 10h.1 M9 15h6","data-panel":"M4 20h16 M7 17v-4 M11 17V8 M15 17v-6 M19 17V5","monitor-panel":"M3 12h4l3-7 4 14 3-7h4","account-panel":"M12 3l8 3v6c0 5-4 8-8 10-4-2-8-5-8-10V6z M9 12l2 2 4-5"};
for(const link of el("workspace").querySelectorAll("aside nav a")){const path=navPaths[link.getAttribute("href").slice(1)];if(!path)continue;const svg=document.createElementNS("http://www.w3.org/2000/svg","svg");svg.setAttribute("viewBox","0 0 24 24");svg.setAttribute("aria-hidden","true");svg.setAttribute("class","nav-symbol");const p=document.createElementNS(svg.namespaceURI,"path");p.setAttribute("d",path);svg.append(p);link.prepend(svg);}
const stateLabels=translatedMap({
  new:"Nouveau", reported:"Transmis au technicien", awaiting_triage:"À trier",
  qualified:"Qualifié", technically_validated:"Validé techniquement",
  recorded:"Intervention consignée", first_level_closed:"Contrôle terminé",
  technical_review:"Revue technique", technical_approved:"Remplacement validé",
  financial_approved:"Budget validé", requested:"Devis demandé", submitted:"Devis reçu",
  ordered:"Commandé", shipped:"Expédié", received:"Réceptionné", closed:"Intervention clôturée"
});
const chartColors = ["#65c5bc", "#849de7", "#e9b86a", "#d686a7", "#9ace82", "#ad9bde", "#75bce0", "#e4a087"];
const euro = {format(value){return new Intl.NumberFormat(uiLocale,{style:"currency",currency:"EUR"}).format(value);}};
function dashboardChart(title, values, type, note, format=String) {
  const figure = document.createElement("figure");
  figure.className = "operation-chart";
  figure.dataset.chartType=type;
  const heading = document.createElement("figcaption");
  heading.textContent = T(title);
  const caption = document.createElement("p");
  caption.textContent = trNote(note);
  const info=document.createElement("details"),infoLabel=document.createElement("summary");info.className="chart-info";infoLabel.textContent=T("ⓘ Périmètre et méthode");info.append(infoLabel,caption);
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", type === "ring" ? "0 0 240 155" : "0 0 320 155");
  svg.setAttribute("aria-hidden", "true");
  const shape = (tag, properties, label) => {
    const node = document.createElementNS(svg.namespaceURI, tag);
    for (const [key, value] of Object.entries(properties)) node.setAttribute(key, value);
    if (label != null) node.textContent = label;
    svg.append(node);
  };
  values = values.filter(([, value]) => typeof value === "number" && Number.isFinite(value) && value >= 0);
  if (values.length && ["ring","bars","line","pie"].includes(type) && values.every(([, value]) => value === 0)) {
    const empty = document.createElement("p");
    empty.className = "chart-empty";
    empty.textContent = T("Toutes les valeurs sont à zéro sur ce périmètre.")+" "+values.map(([label]) => T(String(label))).join(" · ")+" : 0.";
    figure.append(heading, empty, info);
    return figure;
  }
  if (!values.length) {
    const empty = document.createElement("p");
    empty.textContent = T("Aucune observation disponible dans ce périmètre.");
    figure.append(heading, empty, info);
    return figure;
  }
  const total = values.reduce((sum, [, value]) => sum + value, 0);
  const colorAt = index => chartColors[index % chartColors.length];
  if (type === "ring" || type === "pie") {
    const pie=type==="pie";
    const circle = {cx:120, cy:76, r:pie?28:52, fill:"none", "stroke-width":pie?56:16, pathLength:100};
    if(pie)svg.setAttribute("viewBox","0 0 240 155");
    shape("circle", {...circle, stroke:"#dce6ed"});
    let offset = 0;
    values.forEach(([, count], index) => {
      if (!count) return;
      const segment = count * 100 / total;
      shape("circle", {...circle, stroke:colorAt(index), "stroke-dasharray":`${segment} ${100-segment}`,
        "stroke-dashoffset":-offset, transform:"rotate(-90 120 76)"});
      offset += segment;
    });
    if(!pie||total===0)shape("text", {x:120, y:84, "text-anchor":"middle", "font-size":28, fill:"currentColor"}, total);
  } else if(type==="radar" || type==="triangle") {
    const center=[160,77],radius=59;
    const pos=(i,v)=>{const a=-Math.PI/2+2*Math.PI*i/values.length;return [center[0]+radius*v*Math.cos(a),center[1]+radius*v*Math.sin(a)];};
    for(const level of [.25,.5,.75,1])shape("polygon",{points:values.map((_,i)=>pos(i,level).join(",")).join(" "),fill:"none",stroke:"#b7c8d4","stroke-width":1});
    values.forEach(([,v],i)=>{
      const outer=pos(i,1),label=pos(i,1.17);
      shape("line",{x1:center[0],y1:center[1],x2:outer[0],y2:outer[1],stroke:"#b7c8d4"});
      shape("text",{x:label[0],y:label[1]+3,"text-anchor":"middle","font-size":10,fill:"currentColor"},String(i+1));
    });
    shape("polygon",{points:values.map(([,v],i)=>pos(i,Math.min(v,100)/100).join(",")).join(" "),fill:colorAt(0),"fill-opacity":.23,stroke:colorAt(0),"stroke-width":2});
    values.forEach(([,v],i)=>{const [cx,cy]=pos(i,Math.min(v,100)/100);shape("circle",{cx,cy,r:3,fill:colorAt(i)});});
  } else if (type === "line") {
    const scale = Math.max(1, ...values.map(([, value]) => value));
    const x = i => 24 + i * 270 / Math.max(1, values.length - 1);
    const y = v => 124 - v / scale * 100;
    for (const fraction of [0, .5, 1]) {
      const level = y(scale*fraction);
      shape("line",{x1:24,x2:300,y1:level,y2:level,stroke:"#dce6ed"});
      shape("text",{x:22,y:level-3,"font-size":9,fill:"currentColor"},format(scale*fraction));
    }
    if(values.length>1)shape("polyline",{points:values.map(([,v],i)=>`${x(i)},${y(v)}`).join(" "),fill:"none",stroke:colorAt(0),"stroke-width":2.5,"stroke-linejoin":"round"});
    values.forEach(([,v],i)=>shape("circle",{cx:x(i),cy:y(v),r:3,fill:colorAt(0)}));
    shape("text",{x:24,y:146,"font-size":10,fill:"currentColor"},String(values[0][0]).slice(0,20));
    if(values.length>1)shape("text",{x:294,y:146,"text-anchor":"end","font-size":10,fill:"currentColor"},String(values.at(-1)[0]).slice(0,20));
  } else {
    const scale = Math.max(1, ...values.map(([, value]) => value));
    const step = 284 / Math.max(1, values.length);
    for (const y of [28, 62, 96, 130]) shape("line", {x1:14,x2:306,y1:y,y2:y,stroke:"#dce6ed"});
    values.forEach(([, count], index) => {
      const x = 20 + step * index, height = count / scale * 100, width = Math.max(1,Math.min(step - 10, 48));
      if (count) shape("rect", {x,y:130-height,width,height,rx:4,fill:colorAt(index)});
      if (format === String) shape("text", {x:x+width/2,y:122-height,"text-anchor":"middle","font-size":12,fill:"currentColor"}, count);
    });
  }
  const legend = document.createElement("ul");
  legend.className = "chart-legend";
  values.forEach(([label, count], index) => {
    const item = document.createElement("li");
    const dot = document.createElementNS(svg.namespaceURI, "svg");
    dot.setAttribute("viewBox", "0 0 12 12");
    dot.setAttribute("aria-hidden", "true");
    const circle = document.createElementNS(svg.namespaceURI, "circle");
    Object.entries({cx:6,cy:6,r:5,fill:colorAt(index)}).forEach(([key,value]) => circle.setAttribute(key,value));
    dot.append(circle);
    const value = document.createElement("strong");
    value.textContent = format(count);
    item.append(dot, document.createTextNode(T(label)), value);
    legend.append(item);
  });
  if(type === "line") {
    const details=document.createElement("details"), summary=document.createElement("summary");
    summary.textContent="Valeurs observées ("+values.length+")";
    details.append(summary,legend);figure.append(heading,svg,details,info);
  } else figure.append(heading, svg, legend,info);
  return figure;
}
function stateSeries(counts) {
  return Object.entries(counts).filter(([, count]) => Number.isSafeInteger(count) && count >= 0)
    .map(([state, count]) => [stateLabels[state] || state, count]);
}
function renderDistribution(dash, role) {
  const states = dash.transversal?.ticket_states ?? dash.ticket_states ?? {};
  const entries = stateSeries(Object.keys(states).length ? states : {awaiting_triage:0, qualified:0, recorded:0});
  const panel = el("dash-distribution");
  panel.replaceChildren(dashboardChart("Répartition des dossiers", entries, "ring",
    dash.transversal ? "Vue transverse · dossiers distincts" : "Dossiers accessibles à votre compte"));
  const stages = ["technical_review","technical_approved","financial_approved","requested","submitted","ordered","shipped","received"];
  if (["it_admin","biomedical_manager","finance","procurement","supplier"].includes(role)) {
    panel.append(dashboardChart("Avancement des achats", stateSeries(Object.fromEntries(stages.map(state =>
      [state, dash.purchase_states?.[state] ?? 0]))), "bars", "Dossiers par étape · quantités enregistrées"));
  } else {
    panel.append(dashboardChart("Charge de travail par état", entries, "bars", "Nombre de dossiers dans votre périmètre"));
  }
  if (role === "it_admin" && Array.isArray(dash.transversal?.roles)) {
    panel.append(dashboardChart("Dossiers visibles par métier", dash.transversal.roles.map(item => [roleNames[item.role]||item.role, Array.isArray(item.tasks)?item.tasks.length:null]), "bars", "Périmètres pouvant se recouper · ne pas additionner"));
  }
  const receipts=dash.team_alert_latency;
  if (["it_admin","biomedical_manager"].includes(role) && receipts?.scope==="operator_supplied_receipts" && Number.isSafeInteger(receipts.events) && receipts.events>=0 && Number.isSafeInteger(receipts.received) && receipts.received>=0 && receipts.received<=receipts.events) {
    panel.append(dashboardChart("Réception des alertes", [["Reçues",receipts.received],["Sans réception",receipts.events-receipts.received]], "ring", "Export autorisé · couverture, pas disponibilité du parc"));
  }
  // Common profile; the API supplies only authorized counts.
  const profile=dash.task_profile;
  const n=profile?.total;
  const valid=Number.isSafeInteger(n)&&n>=0&&Number.isSafeInteger(profile.actionable)&&profile.actionable>=0&&profile.actionable<=n&&profile.kinds&&Object.values(profile.kinds).every(v=>Number.isSafeInteger(v)&&v>=0)&&Object.values(profile.kinds).reduce((a,b)=>a+b,0)===n;
  const kindLabels={incoming:"Signalements",incident:"Incidents",intervention:"Interventions",replacement:"Remplacements",budget:"Budgets",quote:"Devis",purchase:"Commandes"};
  const k=valid?profile.kinds:{};
  const kinds=valid?Object.entries(k).map(([name,value])=>[kindLabels[name]||name,value]):[];
  panel.append(dashboardChart("Types de dossiers",valid&&n===0?[["Aucun dossier",0]]:kinds,"pie","Répartition de votre périmètre · dossiers distincts"));
  const pct=v=>Math.round(v/n*1000)/10;
  const purchases=(k.replacement||0)+(k.budget||0)+(k.quote||0)+(k.purchase||0);
  const scope=role==="it_admin"?"Vue transverse · action possible dans au moins un métier":"Périmètre du compte · action permise";
  const percent=v=>v.toLocaleString(uiLocale)+" %";
  const axes=valid&&n>0?[["1 · Avec action",pct(profile.actionable)],["2 · Signalements",pct(k.incoming||0)],["3 · Incidents",pct(k.incident||0)],["4 · Interventions",pct(k.intervention||0)],["5 · Achats et devis",pct(purchases)]]:valid?[["1 · Dossiers avec action",0],["2 · Signalements",0],["3 · Incidents",0],["4 · Interventions",0],["5 · Achats et devis",0]]:[];
  panel.append(dashboardChart("Profil d’activité — radar",axes,"radar",scope+(n===0?" · aucun dossier, convention graphique à zéro":" · part des dossiers, pas une note de qualité"),percent));
  const triangle=valid&&n>0?[["1 · Avec action",pct(profile.actionable)],["2 · Maintenance",pct((k.incoming||0)+(k.incident||0)+(k.intervention||0))],["3 · Achats et devis",pct(purchases)]]:valid?[["1 · Dossiers avec action",0],["2 · Maintenance",0],["3 · Achats et devis",0]]:[];
  panel.append(dashboardChart("Profil métier — triangle",triangle,"triangle",n===0?"Aucun dossier · convention graphique à zéro":"Axes indépendants de 0 à 100 % · pas un score clinique",percent));
  if(valid){
    let cumulative=0;
    panel.append(dashboardChart("Répartition cumulée des dossiers",Object.entries(kindLabels).map(([key,label])=>[label,cumulative+=(k[key]||0)]),"line","Cumul par catégorie dans l'ordre affiché ; ce n'est pas une série chronologique."));
    panel.append(dashboardChart("Dossiers avec et sans action",[["Avec action",profile.actionable],["Sans action",n-profile.actionable]],"bars","Nombre de dossiers autorisés, pas de mesure clinique."));
  }
  if (Object.keys(dash.purchase_amounts || {}).length) {
    panel.append(dashboardChart("Montants de devis suivis", stateSeries(dash.purchase_amounts), "bars",
      "Montants saisis dans les dossiers · hors paiements", cents=>euro.format(cents/100)));
  }
}
function dashboardFreshness(dash){const at=typeof dash?.generated_at_utc==="string"?new Date(dash.generated_at_utc):null;const when=at&&!Number.isNaN(at.getTime())?at:new Date();return L("Mis à jour à ","Updated at ")+when.toLocaleTimeString(uiLocale,{hour:"2-digit",minute:"2-digit"});}
// UX-01: group indicators by provenance, surface what needs a human decision,
// and label every figure (demo, synthetic replay, scenario, measured, research).
// Cards stay direct children of #role-kpis so existing recipes keep working.
const kpiGroups=[
 ["priority","À traiter maintenant","Décisions et signaux qui demandent une action humaine. Aucune action automatique.",true],
 ["cases","Dossiers et décisions","Dossiers de démonstration comptés côté serveur pour votre rôle.",true],
 ["fleet","Parc · rejeu synthétique","Dernier point d’un rejeu synthétique. Gris = pas de mesure, jamais « normal » par défaut.",true],
 ["maintenance","Maintenance · scénario fictif","Hypothèses de démonstration, pas des performances mesurées.",true],
 ["stock","Stock et achats · démonstration","Articles, prix et commandes fictifs. Aucun paiement réel.",true],
 ["platform","Plateforme et assistant · mesures","Mesures observées sur ce serveur et avis humains enregistrés.",false],
 ["research","Recherche · résultats versionnés","Résultats expérimentaux sur jeux publics ou industriels : pas une performance clinique.",false]
];
const sourceGroup={workflow_demo:"cases",synthetic_replay:"fleet",maintenance_scenario:"maintenance",planning_scenario:"maintenance",inventory_demo:"stock",observed_http:"platform",observed_ai:"platform",energy_estimate:"platform",versioned_research_evidence:"research"};
const provenanceBadge={cases:["demo","Démo"],fleet:["synthetic","Rejeu synthétique"],maintenance:["scenario","Scénario fictif"],stock:["demo","Démo"],platform:["measured","Mesuré"],research:["research","Résultat versionné"]};
const provenanceTitle={demo:"Données de démonstration",synthetic:"Rejeu synthétique",scenario:"Scénario fictif",measured:"Mesuré sur ce serveur",estimate:"Estimation",research:"Résultat expérimental versionné"};
const priorityKeys={critical:"critical",unobserved:"unobserved",low_stock:"warning",pending_orders:"warning",http_errors:"critical",missing_signals:"unobserved"};
function readKpiGroups(){try{const v=JSON.parse(sessionStorage.getItem("rcs-kpi-groups")||"{}");return v&&typeof v==="object"&&!Array.isArray(v)?v:{};}catch{return {};}}
function kpiNumber(card){const raw=card.querySelector("strong")?.textContent||"";const n=Number(raw.replace(/[^\d,.-]/g,"").replace(",","."));return Number.isFinite(n)?n:0;}
function organizeDashboard(role){
 const root=el("role-kpis");const coverage=root.querySelector(".dashboard-coverage");
 const cards=[...root.children].filter(node=>node.tagName==="ARTICLE");
 for(const card of cards){
  const label=card.querySelector("span")?.textContent||"";
  let group=sourceGroup[card.dataset.source]||(/Avis/.test(label)?"platform":/Parc visible|Visible equipment/.test(label)?"fleet":"cases");
  if(card.dataset.source==="energy_estimate")card.dataset.provenance="estimate";
  const key=card.dataset.key;
  if(!card.dataset.key&&/^(Actions autorisées|Authorised actions|Authorized actions)$/.test(label))card.dataset.key="actions_available";
  const tone=priorityKeys[key]||(card.dataset.key==="actions_available"?"action":null);
  if(tone&&kpiNumber(card)>0){group="priority";card.dataset.tone=tone;}
  card.dataset.group=group;
  if(!card.querySelector(".provenance-badge")){const [kind,text]=group==="priority"?(provenanceBadge[sourceGroup[card.dataset.source]]||provenanceBadge.cases):(card.dataset.provenance==="estimate"?["estimate","Estimation"]:provenanceBadge[group]);const badge=document.createElement("em");badge.className="provenance-badge";badge.dataset.kind=kind;badge.textContent=T(text);badge.title=T(provenanceTitle[kind]||text);card.querySelector("strong")?.after(badge);}
 }
 root.querySelectorAll(".kpi-group-title").forEach(node=>node.remove());
 const open=readKpiGroups();
 for(const [id,title,description,defaultOpen] of kpiGroups){
  const members=cards.filter(card=>card.dataset.group===id);if(!members.length)continue;
  const expanded=Object.hasOwn(open,id)?open[id]:(defaultOpen||(id==="platform"&&role==="it_admin"));
  const header=document.createElement("div");header.className="kpi-group-title";header.dataset.group=id;
  const h=document.createElement("h3");h.textContent=T(title);const count=document.createElement("span");count.className="kpi-group-count";count.textContent=String(members.length);h.append(" ",count);
  const p=document.createElement("p");p.textContent=T(description);
  const toggle=document.createElement("button");toggle.type="button";toggle.className="kpi-group-toggle secondary";
  const apply=state=>{toggle.setAttribute("aria-expanded",String(state));toggle.textContent=T(state?"Masquer":"Afficher");toggle.setAttribute("aria-label",T(state?"Masquer":"Afficher")+" : "+T(title));for(const card of members)card.hidden=!state;};
  toggle.addEventListener("click",()=>{const state=toggle.getAttribute("aria-expanded")!=="true";apply(state);const saved=readKpiGroups();saved[id]=state;try{sessionStorage.setItem("rcs-kpi-groups",JSON.stringify(saved));}catch{}});
  header.append(h,p);if(id!=="priority")header.append(toggle);apply(expanded);
  root.insertBefore(header,coverage);for(const card of members)root.insertBefore(card,coverage);
 }
 const priorityCount=cards.filter(card=>card.dataset.group==="priority").length;const rank={cases:0,maintenance:1,fleet:2,stock:3,platform:4};
 const essentials=cards.filter(card=>card.dataset.group!=="priority"&&card.dataset.provenance!=="estimate").sort((a,b)=>(rank[a.dataset.group]??9)-(rank[b.dataset.group]??9)).slice(0,Math.max(0,3-priorityCount));
 for(const card of cards)delete card.dataset.overview;for(const card of essentials)card.dataset.overview="essential";
}
function showDashboard(dash,role){lastDashboard=dash;{const name=String(roleNames[role]||"");el("dashboard-greeting").textContent=L("Bonjour, ","Hello, ")+(profileFirstName||name);{const care=["clinical_staff","operator","midwife"].includes(role);const c={it_admin:["Dossiers récents","Recent cases","Voir tous les dossiers","See all cases","Planning du jour","Today’s schedule"],biomedical_manager:["Interventions à traiter","Work orders to handle","Voir toutes les interventions","See all work orders","Planning du jour","Today’s schedule"],biomedical_technician:["Mes interventions","My work orders","Voir toutes mes interventions","See all my work orders","Mon planning du jour","My schedule today"],finance:["Dossiers à valider","Cases to approve","Voir tous les dossiers","See all cases","Échéances du jour","Today’s deadlines"],procurement:["Dossiers d’achat","Purchase cases","Voir tous les dossiers d’achat","See all purchase cases","Réceptions du jour","Today’s deliveries"],supplier:["Devis et commandes","Quotes and orders","Voir tous mes dossiers","See all my cases","Livraisons du jour","Today’s deliveries"]}[role]||(care?["Mes signalements en cours","My open reports","Voir tous mes signalements","See all my reports","Maintenances prévues aujourd’hui","Maintenance planned today"]:null);if(c){el("today-cases-title").textContent=L(c[0],c[1]);el("today-cases-all").textContent=L(c[2],c[3]);el("today-plan-title").textContent=L(c[4],c[5]);}}}el("dashboard-freshness").textContent=dashboardFreshness(dash);el("dashboard-freshness").classList.remove("is-stale");el("role-dashboard-title").textContent=roleDashboardTitles[role]||"Mon tableau de bord";el("role-kpis").replaceChildren(dashboardCard(dash.transversal?"Dossiers transverses":"Dossiers visibles",dash.transversal?Object.values(dash.transversal.ticket_states).reduce((sum,n)=>sum+n,0):dash.tasks_visible,"Périmètre du compte"),dashboardCard("Actions autorisées",dash.actions_available,"Droits serveur"));if(dash.transversal)el("role-kpis").append(dashboardCard("Métiers supervisés",dash.transversal.roles.length,"Consultation transverse"),dashboardCard("Événements métier",dash.transversal.workflow_events,"Journal serveur"));
 if (Number.isSafeInteger(dash.equipment_count)) el("role-kpis").append(dashboardCard("Parc visible",dash.equipment_count,"Équipements du périmètre"));
 const profile=dash.task_profile;
 if(Number.isSafeInteger(profile?.total)&&Number.isSafeInteger(profile?.actionable)){
  el("role-kpis").append(dashboardCard("Dossiers avec action",profile.actionable,"Dossiers distincts dans votre périmètre"),dashboardCard("Part avec action",profile.total?Math.round(profile.actionable/profile.total*100)+" %":"0 dossier","Calcul sur les dossiers visibles"));
  const kindLabels={incoming:"Signalements",incident:"Incidents",intervention:"Interventions",replacement:"Remplacements",budget:"Budgets",quote:"Devis",purchase:"Commandes"};
  for(const [kind,count] of Object.entries(profile.kinds||{}))if(Number.isSafeInteger(count)&&count>=0)el("role-kpis").append(dashboardCard(kindLabels[kind]||kind,count,"Dossiers distincts enregistrés"));
 }
 const receipts=dash.team_alert_latency;
 if(receipts?.p95_ms!=null)el("role-kpis").prepend(dashboardCard("Réception des alertes · P95",receipts.p95_ms.toLocaleString(uiLocale)+" ms",receipts.received+" / "+receipts.events+" réceptions"));
 const units={count:"",percent:" %",ms:" ms",h:" h",s:" s",wh:" Wh"};
 const provenance={workflow_demo:"Dossiers de démonstration",inventory_demo:"Stock et transactions de démonstration",synthetic_replay:"Rejeu synthétique",maintenance_scenario:"Scénario de maintenance fictif",planning_scenario:"Hypothèse de planification fictive",observed_http:"Mesure HTTP",observed_ai:"Mesure IA",energy_estimate:"Estimation énergétique",versioned_research_evidence:"Résultat expérimental versionné"};
 for(const metric of dash.operational_metrics||[]){
  if(typeof metric.value!=="number"||!Number.isFinite(metric.value)||!Object.hasOwn(provenance,metric.source))continue;
  const value=metric.unit==="cents"?euro.format(metric.value/100):metric.value.toLocaleString(uiLocale,{maximumFractionDigits:6})+(units[metric.unit]||"");
  const card=dashboardCard(metric.label,value,provenance[metric.source]+" · "+metric.note);card.dataset.source=metric.source;card.dataset.key=metric.key;el("role-kpis").append(card);
 }
 const coverage=document.createElement("details");coverage.className="dashboard-coverage";const summary=document.createElement("summary");summary.textContent=T("Origine et périmètre des indicateurs");const explanation=document.createElement("p");explanation.textContent="Les dossiers et stocks sont des transactions de démonstration. Les indicateurs de rejeu et les scénarios de maintenance sont synthétiques. Les mesures HTTP et IA sont observées sur le serveur. Les résultats hospitaliers, factures et consommations électriques réelles ne sont pas déduits de ces chiffres.";coverage.append(summary,explanation);el("role-kpis").append(coverage);
 if(role==="it_admin"&&dash.assistant_feedback_summary){
  const models=Object.values(dash.assistant_feedback_summary);
  const helpful=models.reduce((sum,m)=>sum+(Number.isSafeInteger(m.helpful)?m.helpful:0),0);
  const unhelpful=models.reduce((sum,m)=>sum+(Number.isSafeInteger(m.unhelpful)?m.unhelpful:0),0);
  el("role-kpis").insertBefore(dashboardCard("Avis sur l’IA",helpful+unhelpful,"Feedbacks enregistrés sur cette instance"),coverage);
  el("role-kpis").insertBefore(dashboardCard("Avis utiles",helpful,"Évaluation humaine, pas un score clinique"),coverage);
  el("role-kpis").insertBefore(dashboardCard("Avis à améliorer",unhelpful,"Candidats à la revue"),coverage);
 }
 organizeDashboard(role);
 renderDistribution(dash,role);
 const grid=el("dash-distribution");
 const chartSources={workflow_demo:"Dossiers de démonstration",inventory_demo:"Stock de démonstration",synthetic_replay:"Rejeu synthétique",maintenance_scenario:"Maintenance fictive",observed_http:"Mesures HTTP",observed_ai:"Mesures IA"};
 for(const series of dash.decision_charts||[]){if(!Object.hasOwn(chartSources,series.source)||!["ring","bars","line"].includes(series.type)||!Array.isArray(series.values))continue;const format=series.unit==="cents"?v=>euro.format(v/100):series.unit==="count"?String:v=>v.toLocaleString(uiLocale,{maximumFractionDigits:2})+" "+series.unit;const fig=dashboardChart(series.title,series.values,series.type,chartSources[series.source]+" · "+series.note,format);fig.dataset.decisionChart=series.key;const origin=document.createElement("small");origin.className="chart-provenance";origin.textContent=chartSources[series.source];fig.querySelector("figcaption").after(origin);grid.append(fig);}
}
el("dashboard-refresh").addEventListener("click",async()=>{if(!currentRole||!token)return;const g=generation,role=currentRole,button=el("dashboard-refresh");button.disabled=true;try{const dash=await request("/api/dashboard");if(g===generation&&role===currentRole)showDashboard(dash,role);}catch(error){if(g===generation){const at=lastDashboard?.generated_at_utc?new Date(lastDashboard.generated_at_utc):null;el("dashboard-freshness").textContent=L("Derniers indicateurs conservés","Last indicators kept")+(at&&!Number.isNaN(at.getTime())?L(" (calculés à "," (computed at ")+at.toLocaleTimeString(uiLocale)+")":"")+" : "+error.message;el("dashboard-freshness").classList.add("is-stale");}}finally{button.disabled=false;}});
// Primary actions per profession, ordered by business importance. Each entry only
// links to a module the server already authorised (navAllowed); it grants nothing.
const careActions=[["business-panel","Signaler un incident","Décrire l’anomalie, joindre une photo, suivre le dossier"],["equipment-monitor","Disponibilité des équipements","État des équipements de votre service"],["planning-panel","Maintenances prévues","Créneaux où un équipement sera indisponible"]];
const roleActions={
 biomedical_manager:[["business-panel","Assigner et valider les interventions","Dossiers sans technicien, travaux à valider pour clôture"],["planning-panel","Planifier la maintenance","Semaine en cours, propositions à valider, absences"],["equipment-monitor","Surveiller le parc","Équipements critiques ou sans mesure récente"],["inventory-panel","Stock et achats","Références sous le seuil, demandes en cours"]],
 biomedical_technician:[["business-panel","Mes interventions","Démarrer, consigner et terminer les interventions assignées"],["planning-panel","Mon planning","Contrôles et rondes prévus"],["equipment-monitor","Fiche équipement et QR code","Rechercher un équipement, consulter son historique"],["inventory-panel","Pièces détachées","Disponibilité et demandes de pièces"]],
 clinical_staff:careActions,operator:careActions,midwife:careActions,
 finance:[["business-panel","Budgets à valider","Demandes en attente de décision financière"],["inventory-panel","Engagements et commandes","Montants approuvés, commandés et reçus"]],
 procurement:[["inventory-panel","Commandes et stock","Préparer, commander et réceptionner"],["business-panel","Devis et dossiers d’achat","Demandes de devis et suivi fournisseurs"],["planning-panel","Livraisons planifiées","Réceptions prévues au planning"]],
 supplier:[["business-panel","Devis et commandes attribués","Soumettre un devis, traiter une expédition"]],
 it_admin:[["account-panel","Comptes et accès","Demandes de comptes, invitations, sessions"],["monitor-panel","Santé du service","Disponibilité, latences et journal technique"],["data-panel","Espace technique","Qualité des données, modèles et expérimentations"],["business-panel","Dossiers transverses","Consultation des dossiers de tous les métiers"]]
};
function renderRoleActions(role){
 const root=el("role-shortcuts");root.replaceChildren();
 const heading=document.createElement("h3");heading.className="role-actions-title";heading.textContent=T("Actions principales");root.append(heading);
 const list=document.createElement("div");list.className="role-actions";
 for(const [id,label,hint] of roleActions[role]||[]){if(!navAllowed(id))continue;const b=document.createElement("button");b.type="button";b.className="role-action";b.dataset.target=id;const t=document.createElement("strong");t.textContent=T(label);const d=document.createElement("span");d.textContent=T(hint);b.append(t,d);b.addEventListener("click",()=>navigateWorkspace(id));list.append(b);}
 root.append(list);
}
function initDashboard(dash,role){showDashboard(dash,role);
 let tabs=el("dashboard-views");if(!tabs){tabs=document.createElement("nav");tabs.id="dashboard-views";tabs.className="dashboard-views";tabs.setAttribute("aria-label","Vues du tableau de bord");el("role-dashboard-title").closest(".dashboard-heading").after(tabs);}
 tabs.replaceChildren();const setView=(view)=>{el("role-dashboard").dataset.view=view;el("role-kpis").hidden=view==="charts";el("dash-distribution").hidden=view==="overview";el("role-shortcuts").hidden=view!=="overview";for(const b of tabs.querySelectorAll("button"))b.setAttribute("aria-pressed",String(b.dataset.view===view));};
 for(const [view,label] of [["overview","Priorités"],["kpis","Tous les indicateurs"],["charts","Analyses graphiques"]]){const b=document.createElement("button");b.type="button";b.dataset.view=view;b.textContent=T(label);b.addEventListener("click",()=>setView(view));tabs.append(b);}setView("overview");
 renderRoleActions(role);el("role-kpis").before(el("role-shortcuts"));navTrail=["role-dashboard"];navPosition=0;navigateWorkspace("role-dashboard",false);}
function clearSession(){
 el("asset-link-notice")?.remove();
 stopSessionClock();
 assistant?.dispose(); assistant=null; currentRole=null; focusedEquipment=null;lastDashboard=null;notificationSequence++;notificationSnapshot=null;el("notifications-menu").open=false;el("notifications-menu").hidden=true;el("notification-count").textContent="0";el("notification-status").textContent="";el("notification-list").replaceChildren();
 resetDiscussionMedia();clearDiscussionPlayers();updateDiscussions([]);
 clearTicketPhoto();
 clearTicketText();
 clearAttachmentUrls();
 el("dash-distribution").replaceChildren();el("session-overview-kpis").replaceChildren();el("session-overview-status").textContent="";
 navTrail=[];navPosition=-1;document.querySelectorAll(".page-inactive").forEach(page=>page.classList.remove("page-inactive"));syncNavigation();el("role-kpis").replaceChildren();el("role-shortcuts").replaceChildren();document.body.removeAttribute("data-role");
 el("profile-menu").open=false;el("profile-menu").hidden=true;el("settings-menu").open=false;el("settings-menu").hidden=true;el("profile-role").textContent="";el("profile-account-name").textContent="";clearProfilePhoto();el("premium-checkout").replaceChildren();el("premium-status").textContent="";el("premium-start").hidden=true;el("premium-start").disabled=false;el("profile-photo-file").value="";el("profile-photo-status").textContent="";el("profile-photo-upload").disabled=false;el("profile-photo-remove").disabled=true;el("profile-avatar-badge").textContent="RC";el("profile-account-sync").textContent="";el("profile-security-status").textContent="";el("profile-sessions").textContent="";el("profile-password-form").reset();el("profile-password-form").hidden=true;el("profile-revoke").disabled=true;preferenceSaving=false;el("profile-avatar-save").disabled=false;accountPreferences={...defaultAccountPreferences};profileInitials="RC";el("profile-avatar").hidden=true;el("profile-avatar").textContent="";el("nav-assistant").hidden=true;
 metricsRequest++;metricsBusy=false;el("monitor-status").textContent="";el("metrics").replaceChildren();el("traces").replaceChildren();
 if(stopEquipment){stopEquipment();stopEquipment=null;}el("equipment-monitor").replaceChildren();el("equipment-monitor").hidden=true;el("nav-equipment").hidden=true;
  document.body.classList.remove("signed-in");el("login-fields").hidden=false;el("logout").hidden=true;showAuthMode("login");document.body.classList.add("auth-open");el("password").value="";el("register-password").value="";el("register-confirm-password").value="";el("register-username").value="";
  el("biomedical-library").replaceChildren();clearFleetLab();el("fleet-lab-device").replaceChildren();el("fleet-lab-counts").replaceChildren();labSeq++;clearLabSample();el("lab-metrics").replaceChildren();el("lab-charts").replaceChildren();el("guided-video").pause();el("guided-video").removeAttribute("src");el("guided-video").load();el("guided-steps").replaceChildren();el("guided-caption").textContent="";el("guided-media-status").textContent="";el("guided-video-retry").hidden=true;clearVideo();clearAudio();el("real-audio").disabled=true;
  generation++;el("account-display-name").textContent="";el("account-display-name").hidden=true;el("workspace").hidden=true;el("role-description").textContent="";el("registered-list").replaceChildren();el("account-requests").replaceChildren();el("invite-code").value="";el("invite-output").hidden=true;el("invite-status").textContent="";el("invitation").value="";el("new-credential").value="";el("credential-panel").hidden=true;el("registration-status").textContent="";el("account-panel").hidden=true;el("account-list").replaceChildren();el("account-status").textContent="";el("session-metrics").textContent="";el("session-log").textContent="";token="";el("token").value="";el("identity").textContent=T("Non connecté");
  planning?.dispose();planning=null;el("planning-panel").hidden=true;el("nav-planning").hidden=true;inventoryRequest++;inventoryCart.clear();el("inventory-panel").hidden=true;el("nav-inventory").hidden=true;for(const id of ["inventory-kpis","inventory-catalog","inventory-cart","inventory-orders","inventory-log","inventory-status"])el(id).replaceChildren();
  el("tasks").replaceChildren();el("status").textContent="";el("result").textContent="";el("quality").disabled=true;sourceQualityRequest++;el("source-quality-status").replaceChildren();el("source-quality-chart").replaceChildren();el("source-research-evidence").replaceChildren();el("source-quality-time").textContent=T("Contrôle à lancer.");el("monitor").disabled=true;el("probe").disabled=true;el("metrics").replaceChildren();el("traces").textContent="";el("multimodal").disabled=true;el("lake-status").textContent=T("Gris — données non consultées");el("lake-metrics").replaceChildren();el("lake-proof").textContent="";el("sources").disabled=true;el("sources-table").replaceChildren();el("ai4i").disabled=true;el("ai4i-metrics").textContent="";el("ai4i-table").replaceChildren();el("ai4i-proof").textContent="";
}
let ticketPhotoUrl;
let ticketPhotoFile;
const attachmentUrls = new Set();

function clearAttachmentUrls() {
  for (const url of attachmentUrls) URL.revokeObjectURL(url);
  attachmentUrls.clear();
}

async function encodeTicketPhoto(file) {
  const bitmap = await createImageBitmap(file);
  try {
    const scale = Math.min(1, 480 / Math.max(bitmap.width, bitmap.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.round(bitmap.width * scale));
    canvas.height = Math.max(1, Math.round(bitmap.height * scale));
    canvas.getContext("2d", {alpha: false}).drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    return canvas.toDataURL("image/png").split(",")[1];
  } finally {
    bitmap.close();
  }
}
function clearTicketPhoto() {
  if (ticketPhotoUrl) URL.revokeObjectURL(ticketPhotoUrl);
  ticketPhotoUrl = undefined;
  ticketPhotoFile = undefined;
  el("ticket-photo").value = "";
  el("ticket-photo-preview").removeAttribute("src");
  el("ticket-photo-preview").hidden = true;
  el("clear-ticket-photo").hidden = true;
}
el("ticket-photo").addEventListener("change", () => {
  const file = el("ticket-photo").files[0];
  clearTicketPhoto();
  if (!file) return;
  if (!["image/jpeg", "image/png", "image/webp"].includes(file.type) || file.size > 10 * 1024 * 1024) {
    el("status").textContent = "Choisissez une image JPEG, PNG ou WebP de 10 Mo maximum.";
    return;
  }
  ticketPhotoFile = file;
  ticketPhotoUrl = URL.createObjectURL(file);
  el("ticket-photo-preview").src = ticketPhotoUrl;
  el("ticket-photo-preview").hidden = false;
  el("clear-ticket-photo").hidden = false;
});
el("clear-ticket-photo").addEventListener("click", clearTicketPhoto);
function clearTicketText() {
  for (const id of ["ticket-description", "ticket-log", "ticket-log-file"]) el(id).value = "";
}
el("ticket-log-file").addEventListener("change", async () => {
  const file = el("ticket-log-file").files[0];
  const g = generation;
  if (!file) return;
  if (!/\.(?:txt|log)$/i.test(file.name) || file.size > 10000) {
    el("status").textContent = "Chargez un journal TXT ou LOG de 10 Ko maximum.";
    return;
  }
  try {
    const content = new TextDecoder("utf-8", {fatal:true}).decode(await file.arrayBuffer());
    if (g !== generation || el("ticket-log-file").files[0] !== file) return;
    if (content.length > 2500 || /[\x00-\x08\x0b\x0c\x0e-\x1f]/.test(content))
      throw new Error();
    el("ticket-log").value = content;
  } catch {
    if (g === generation) el("status").textContent = "Journal attendu en UTF-8, avec 2 500 caractères maximum.";
  }
});
el("new-ticket").addEventListener("click", async () => {
  const g = generation;
  const button = el("new-ticket");
  button.disabled = true;
  try {
    const photo = ticketPhotoFile ? await encodeTicketPhoto(ticketPhotoFile) : null;
    if (g !== generation) return;
    const data = {
      description: el("ticket-description").value.trim(),
      log_excerpt: el("ticket-log").value.trim()
    };
    if (photo) data.photo_png = photo;
    await request("/api/tickets", data);
    if (g === generation) {
      clearTicketPhoto();
      clearTicketText();
      el("status").textContent = "Ticket créé, en attente du tri manipulateur.";
      await refresh(g);
    }
  } catch (error) {
    if (g === generation) el("status").textContent = error.message;
  } finally {
    button.disabled = false;
  }
});
let discussionEpoch=0;
let discussionMedia=null,discussionRecorder=null,discussionStream=null,discussionRecordTimer=null;
const discussionUrls=new Set();
function showDiscussionFor(task){
  if(["finance","procurement","supplier"].includes(currentRole))return ["replacement","quote","purchase"].includes(task.kind);
  return Boolean(currentRole)&&currentRole!=="it_admin";
}
function stopDiscussionRecording(){
 clearTimeout(discussionRecordTimer);discussionRecordTimer=null;
 if(discussionRecorder&&discussionRecorder.state!=="inactive")discussionRecorder.stop();
 discussionStream?.getTracks().forEach(track=>track.stop());discussionStream=null;
}
function resetDiscussionMedia(){
 if(discussionRecorder)discussionRecorder.onstop=null;
 stopDiscussionRecording();discussionRecorder=null;discussionMedia=null;
 el("discussion-media").value="";el("discussion-media-status").textContent="";el("discussion-record").textContent="Enregistrer un message vocal";
}
function clearDiscussionPlayers(){for(const url of discussionUrls)URL.revokeObjectURL(url);discussionUrls.clear();}
el("discussion-remove").addEventListener("click",resetDiscussionMedia);
el("discussion-media").addEventListener("change",()=>{const file=el("discussion-media").files[0];discussionMedia=file||null;el("discussion-media-status").textContent=file?file.name:"";});
el("discussion-record").addEventListener("click",async()=>{
 if(discussionRecorder&&discussionRecorder.state!=="inactive"){stopDiscussionRecording();return;}
 const g=generation,dossier=el("discussion-dossier").value;
 try{
  if(!navigator.mediaDevices?.getUserMedia||!window.MediaRecorder)throw Error("recording unsupported");
  const stream=await navigator.mediaDevices.getUserMedia({audio:true});
  if(g!==generation||dossier!==el("discussion-dossier").value){stream.getTracks().forEach(track=>track.stop());return;}
  discussionStream=stream;const recorder=new MediaRecorder(stream);discussionRecorder=recorder;const parts=[];
  recorder.ondataavailable=event=>{if(event.data.size)parts.push(event.data);};
  recorder.onstop=()=>{if(g!==generation||dossier!==el("discussion-dossier").value||discussionRecorder!==recorder)return;const type=recorder.mimeType.split(";")[0];discussionMedia=new Blob(parts,{type});el("discussion-media-status").textContent="Message vocal · "+Math.round(discussionMedia.size/1024)+" Ko";el("discussion-record").textContent="Enregistrer un message vocal";discussionRecorder=null;};
  recorder.start();el("discussion-record").textContent="Arrêter l’enregistrement";el("discussion-media-status").textContent="Enregistrement en cours (60 secondes maximum).";
  discussionRecordTimer=setTimeout(stopDiscussionRecording,60000);
 }catch{stopDiscussionRecording();el("discussion-media-status").textContent="Microphone indisponible ou refusé.";}
});
async function encodeDiscussionMedia(file){
 if(!file)return null;
 if(file.size>2000000)throw Error("Le média dépasse 2 Mo.");
 if(file.type.startsWith("image/"))return {mime:"image/png",base64:await encodeTicketPhoto(file)};
 const mime=file.type.split(";")[0];if(!["audio/wav","audio/webm","audio/ogg","audio/mp4","video/webm","video/mp4"].includes(mime))throw Error("Format média non pris en charge.");
 const bytes=new Uint8Array(await file.arrayBuffer());let binary="";for(let i=0;i<bytes.length;i+=8192)binary+=String.fromCharCode(...bytes.subarray(i,i+8192));return {mime,base64:btoa(binary)};
}
function updateDiscussions(tasks){
  const picker=el("discussion-dossier"),current=picker.value;
  const available=tasks.filter(showDiscussionFor);
  picker.replaceChildren(...available.map(task=>{
    const option=document.createElement("option");option.value=task.resource_id;
    option.textContent=(stateLabels[task.state]||task.state)+" · "+task.resource_id;
    return option;
  }));
  if(available.some(task=>task.resource_id===current))picker.value=current;
  el("nav-messages").hidden=el("messages-panel").hidden=!available.length;
  if(!available.length){
    discussionEpoch++;
    el("discussion-log").replaceChildren();el("discussion-form").hidden=true;
    el("discussion-text").value="";el("discussion-status").textContent="";
  }
}
async function loadDiscussion(text,media=null){
  const dossier=el("discussion-dossier").value,g=generation;
  if(!dossier||!token)return;
  const turn=++discussionEpoch, status=el("discussion-status"),log=el("discussion-log"),form=el("discussion-form");
  const submit=form.querySelector("button[type=submit]");
  submit.disabled=true;
  if(text===undefined&&!log.childElementCount){status.textContent="Chargement…";}
  try{
    const result=await request("/api/dossiers/"+dossier+"/messages",text===undefined?null:media?{text,media}:{text});
    if(g!==generation||turn!==discussionEpoch)return;
    const nodes=result.messages.map(message=>{
      const item=document.createElement("li"),meta=document.createElement("strong"),time=document.createElement("time"),body=document.createElement("p");
      meta.textContent=roleNames[message.role]||message.role;
      time.dateTime=message.timestamp_utc;time.textContent=new Date(message.timestamp_utc).toLocaleString(uiLocale);
      body.textContent=message.text;item.append(meta,time,body);
      if(message.media){
       const button=document.createElement("button");button.type="button";button.textContent="Lire le média · "+Math.round(message.media.bytes/1024)+" Ko";
       button.addEventListener("click",async()=>{button.disabled=true;try{
        const r=await request("/api/dossiers/"+dossier+"/messages/"+message.id+"/media");
        if(g!==generation||turn!==discussionEpoch||!item.isConnected)return;
        if(r.sha256!==message.media.sha256||r.mime!==message.media.mime)throw Error("intégrité");
        const bytes=Uint8Array.from(atob(r.base64),c=>c.charCodeAt(0));
        const digest=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),v=>v.toString(16).padStart(2,"0")).join("");
        if(digest!==r.sha256||g!==generation||turn!==discussionEpoch)throw Error("intégrité");
        const url=URL.createObjectURL(new Blob([bytes],{type:r.mime}));discussionUrls.add(url);
        const player=document.createElement(r.kind==="image"?"img":r.kind);player.src=url;if(r.kind!=="image"){player.controls=true;player.preload="metadata";}else player.alt="Pièce jointe du dossier";item.append(player);button.remove();
       }catch{if(g===generation){button.disabled=false;button.textContent="Média indisponible · réessayer";}}});item.append(button);
      }
      return item;
    });
    clearDiscussionPlayers();log.replaceChildren(...nodes);
    status.textContent=(result.channel==="achats"?"Échanges achats":"Échanges biomédicaux")+(nodes.length?"":" · aucun message");
    if(text!==undefined){el("discussion-text").value="";resetDiscussionMedia();}
    form.hidden=false;
  }catch(error){if(g===generation&&turn===discussionEpoch)status.textContent=error.message;}
  finally{if(g===generation&&turn===discussionEpoch)submit.disabled=false;}
}
el("discussion-refresh").addEventListener("click",()=>loadDiscussion());
el("discussion-dossier").addEventListener("change",()=>{resetDiscussionMedia();clearDiscussionPlayers();el("discussion-log").replaceChildren();el("discussion-text").value="";loadDiscussion();});
setInterval(()=>{if(token&&document.visibilityState==="visible"&&navTrail[navPosition]==="messages-panel"&&!el("discussion-form").querySelector("button[type=submit]").disabled&&!el("discussion-log").querySelector("audio,video,img")&&!discussionMedia&&!discussionRecorder)loadDiscussion();},30000);
el("discussion-form").addEventListener("submit",async event=>{
  event.preventDefault();const g=generation,dossier=el("discussion-dossier").value;
  const text=el("discussion-text").value.trim(),button=event.target.querySelector("button[type=submit]");
  if(discussionRecorder)return;
  button.disabled=true;
  try{const media=await encodeDiscussionMedia(discussionMedia);if(g!==generation||dossier!==el("discussion-dossier").value)return;if(text||media)await loadDiscussion(text,media);}
  catch(error){if(g===generation)el("discussion-media-status").textContent=error.message;}finally{if(g===generation)button.disabled=false;}
});

let inventoryRequest=0;
const inventoryCart=new Map();
const stockMoney=cents=>new Intl.NumberFormat("fr-FR",{style:"currency",currency:"EUR"}).format(cents/100);
function showPlanning(){if(!token||el("planning-panel").hidden||typeof window.mountRoboCarePlanning!=="function")return;if(planning){planning.refresh();return;}planning=window.mountRoboCarePlanning(el("planning-root"),{request:(path,data)=>request(path,data)});}
async function showInventory(g){
 if(g!==generation||!token||el("inventory-panel").hidden)return;
 const stamp=++inventoryRequest;
 const live=()=>g===generation&&stamp===inventoryRequest&&!!token;
 const status=el("inventory-status");
 const make=(tag,txt,cls)=>{const n=document.createElement(tag);if(txt!==undefined)n.textContent=txt;if(cls)n.className=cls;return n;};
 const btn=(txt,fn)=>{const b=make("button",txt);b.type="button";b.addEventListener("click",fn);return b;};
 try{
  const data=await request("/api/inventory");if(!live())return;
  const stock=data.items.filter(x=>x.quantity!==null),low=stock.filter(x=>x.quantity<=x.minimum);
  el("inventory-kpis").replaceChildren(dashboardCard("Références",data.items.length,"Catalogue fictif"),dashboardCard("Stock bas",low.length,"Quantités sous le seuil"),dashboardCard("Demandes en cours",data.requests.filter(x=>!["received","rejected"].includes(x.state)).length,"Commandes simulées"),dashboardCard("Unités disponibles",stock.reduce((n,x)=>n+x.quantity,0),"Stock fictif"));
  const catalog=el("inventory-catalog");catalog.replaceChildren();const cart=el("inventory-cart");
  function renderCart(){
   cart.replaceChildren();if(currentRole!=="procurement")return;
   const heading=make("h4","Panier de demande");cart.append(heading);
   let total=0;const lines=[];
   for(const [sku,qty] of inventoryCart){const item=data.items.find(x=>x.sku===sku);if(!item)continue;total+=item.unit_cents*qty;lines.push({sku,quantity:qty});const row=make("div",undefined,"inventory-cart-row");row.append(make("span",item.label+" × "+qty),make("strong",stockMoney(item.unit_cents*qty)),btn("Retirer",()=>{inventoryCart.delete(sku);renderCart();}));cart.append(row);}
   cart.append(make("p",lines.length?"Total estimé · "+stockMoney(total):"Panier vide"));
   const submit=btn("Soumettre pour validation",async()=>{if(!live())return;submit.disabled=true;try{const result=await request("/api/inventory/requisitions",{lines});if(!live())return;inventoryCart.clear();status.textContent="Demande "+result.id+" transmise pour validation.";await showInventory(g);}catch(e){if(live()){status.textContent=e.message;submit.disabled=false;}}});submit.disabled=!lines.length;cart.append(submit);
  }
  for(const item of data.items){
   const card=make("article",undefined,"inventory-item");
   card.append(make("span",item.sku+" · "+item.family,"muted"),make("h4",item.label),make("strong",stockMoney(item.unit_cents)));
   if(item.quantity!==null){card.dataset.stock=item.quantity<=item.minimum?"low":"ok";card.append(make("span","Disponible : "+item.quantity+" · seuil "+item.minimum,"stock-state"));if(item.reorder_quantity>0)card.append(make("span","Besoin estimé : "+item.reorder_quantity+" unité(s)"));if(item.estimated_days!==null)card.append(make("span","Autonomie estimée : "+item.estimated_days+" j","muted"));}
   else card.append(make("span","Prestation sur demande","muted"));
   if(currentRole==="procurement"){const qty=make("input");qty.type="number";qty.min="1";qty.max="100";qty.step="1";qty.value=String(item.reorder_quantity||1);qty.setAttribute("aria-label","Quantité "+item.sku);const add=btn("Ajouter au panier",()=>{if(!live()||!qty.reportValidity()||!Number.isInteger(qty.valueAsNumber))return;inventoryCart.set(item.sku,qty.valueAsNumber);renderCart();});const controls=make("div",undefined,"inventory-item-controls");controls.append(qty,add);card.append(controls);}
   catalog.append(card);
  }
  renderCart();
  const states={submitted:"À valider",approved:"Budget approuvé",rejected:"Refusée",ordered:"Commandée",received:"Réceptionnée"};
  const orders=el("inventory-orders");orders.replaceChildren();if(!data.requests.length)orders.append(make("p","Aucune demande de démonstration.","muted"));
  for(const item of data.requests){const card=make("article",undefined,"inventory-order");const head=make("div",undefined,"module-heading");head.append(make("strong",item.id),make("span",states[item.state]||item.state,"stock-state"),make("strong",stockMoney(item.total_cents)));card.append(head);
   const detail=make("details");detail.append(make("summary","ⓘ Articles commandés"));for(const line of item.lines){const info=data.items.find(x=>x.sku===line.sku);detail.append(make("p",(info?.label||line.sku)+" × "+line.quantity));}card.append(detail);
   const permitted=currentRole==="finance"&&item.state==="submitted"?[["approve","Valider le budget"],["reject","Refuser"]]:currentRole==="procurement"&&item.state==="approved"?[["order","Commander (simulation)"]]:currentRole==="procurement"&&item.state==="ordered"?[["receive","Confirmer la réception"]]:[];
   for(const [action,label] of permitted){const b=btn(label,async()=>{if(!live()||!window.confirm(label+" pour "+item.id+" ? Aucun paiement réel."))return;b.disabled=true;try{await request("/api/inventory/advance",{id:item.id,action});if(live()){status.textContent=T("Action enregistrée.");await showInventory(g);}}catch(e){if(live()){status.textContent=e.message;b.disabled=false;}}});card.append(b);}
   if(currentRole==="procurement"&&item.state==="approved"){const sandboxNote=make("p",data.sandbox_checkout_configured?"Stripe · environnement de test uniquement":"Paiement Stripe test non connecté","muted");card.append(sandboxNote);if(data.sandbox_checkout_configured){const controls=make("div",undefined,"inventory-item-controls");const start=btn("Ouvrir Stripe test",async()=>{if(!live()||!window.confirm("Ouvrir un paiement fictif Stripe ? Aucun achat réel."))return;start.disabled=true;try{const p=await request("/api/inventory/sandbox-checkout",{id:item.id});if(!live())return;const link=make("a","Ouvrir le formulaire sécurisé Stripe test");link.href=p.checkout_url;link.target="_blank";link.rel="noopener noreferrer";const verify=btn("Vérifier le paiement de test",async()=>{if(!live())return;try{const r=await request("/api/inventory/sandbox-checkout",{id:item.id,session_id:p.session_id});if(live())sandboxNote.textContent=r.test_checkout_complete===true?"Paiement de test confirmé par Stripe · aucune commande réelle.":"Paiement de test non confirmé.";}catch{if(live())sandboxNote.textContent=T("Vérification indisponible.");}});controls.append(link,verify);}catch(e){if(live())sandboxNote.textContent=e.message;}finally{if(live())start.disabled=false;}});controls.append(start);card.append(controls);}}
   orders.append(card);
  }
  const log=el("inventory-log"),table=make("table"),head=table.createTHead().insertRow();for(const t of ["Heure","Demande","Action","Métier"])head.append(make("th",t));const body=table.createTBody();for(const row of data.events){const tr=body.insertRow();for(const val of [new Date(row.utc).toLocaleString(uiLocale),row.request_id,row.action,roleNames[row.role]||row.role])tr.insertCell().textContent=val;}log.replaceChildren(table);
 }catch(e){if(live())status.textContent="Stock indisponible : "+e.message;}
}
el("inventory-refresh").addEventListener("click",()=>showInventory(generation));

// UX-01: dossier lifecycle and audit trail rendered from server data only.
const dossierTracks=[
 ["Maintenance",["new|awaiting_triage","reported","qualified","technically_validated","recorded","closed"]],
 ["Remplacement et achat",["technical_review","technical_approved","financial_approved","requested","submitted","ordered","shipped","received"]]
];
const terminalStates=new Set(["closed","first_level_closed","received"]);
let taskFilter="all";
function applyTaskFilter(){const root=el("tasks");const cards=[...root.querySelectorAll(".dossier-card")];let shown=0;for(const card of cards){const hide=taskFilter==="mine"&&card.dataset.mine!=="true";card.hidden=hide;if(!hide)shown++;}
 root.querySelector(".dossier-filter-empty")?.remove();if(cards.length&&!shown){const p=document.createElement("p");p.className="dossier-filter-empty muted";p.textContent=T("Aucun dossier ne vous est assigné.");root.append(p);}}
function assignControl(task,card,cardStatus,technicians,g){
 const wrap=document.createElement("div");wrap.className="assign-control";
 const id="assign-"+task.resource_id;const label=document.createElement("label");label.htmlFor=id;label.textContent=T(task.assignee?"Réassigner":"Assigner");
 const select=document.createElement("select");select.id=id;
 const first=document.createElement("option");first.value="";first.textContent=T("Choisir un technicien");select.append(first);
 for(const t of technicians||[]){if(task.assignee&&t.name===task.assignee.name)continue;const o=document.createElement("option");o.value=t.id;o.textContent=t.name;select.append(o);}
 const go=document.createElement("button");go.type="button";go.textContent=T(task.assignee?"Réassigner":"Assigner");
 if(technicians===null){select.disabled=go.disabled=true;cardStatus.textContent=L("Annuaire des techniciens indisponible.","Technician directory unavailable.");cardStatus.dataset.tone="error";}
 go.addEventListener("click",()=>{
  if(g!==generation)return;
  if(!select.value){select.focus();cardStatus.textContent=L("Choisissez un technicien.","Choose a technician.");cardStatus.dataset.tone="error";return;}
  const name=select.selectedOptions[0].textContent;
  card.querySelector(".action-confirm")?.remove();
  const panel=document.createElement("div");panel.className="action-confirm";panel.setAttribute("role","group");panel.setAttribute("aria-label",T("Confirmer")+" : "+go.textContent);
  const text=document.createElement("p");
  text.textContent=task.assignee?L("Décision humaine : réassigner le dossier "+task.resource_id+" de "+task.assignee.name+" à "+name+". Seul le technicien assigné pourra agir ; la réassignation est tracée.","Human decision: reassign case "+task.resource_id+" from "+task.assignee.name+" to "+name+". Only the assigned technician can act; the reassignment is recorded.")
   :L("Décision humaine : assigner le dossier "+task.resource_id+" à "+name+". Seul ce technicien pourra qualifier ou consigner l'intervention ; l'assignation est tracée.","Human decision: assign case "+task.resource_id+" to "+name+". Only this technician can qualify or record the intervention; the assignment is recorded.");
  const ok=document.createElement("button");ok.type="button";ok.className="confirm-primary";ok.textContent=T("Confirmer");
  const cancel=document.createElement("button");cancel.type="button";cancel.className="secondary";cancel.textContent=T("Annuler");
  const close=()=>{panel.remove();select.disabled=false;go.focus();};
  cancel.addEventListener("click",close);panel.addEventListener("keydown",e=>{if(e.key==="Escape"&&!ok.disabled){e.stopPropagation();close();}});
  ok.addEventListener("click",async()=>{
   if(g!==generation)return;ok.disabled=cancel.disabled=go.disabled=true;cardStatus.textContent=L("Enregistrement en cours…","Saving…");cardStatus.dataset.tone="pending";
   try{const r=await request("/api/assign",{resource_id:task.resource_id,technician:select.value,expected_state:task.state});if(g!==generation)return;
    el("status").textContent=L("Assignation tracée : ","Assignment recorded: ")+r.assignee+" · trace "+r.event.trace_id;await refresh(g);}
   catch(e){if(g!==generation)return;cardStatus.textContent=e.message;cardStatus.dataset.tone="error";el("status").textContent=e.message;panel.remove();go.disabled=false;select.disabled=false;if(e.status===409){try{await refresh(g);}catch{}}}
  });
  select.disabled=true;panel.append(text,ok,cancel);wrap.after(panel);ok.focus();
 });
 wrap.append(label,select,go);return wrap;
}

function quoteToCents(raw){const text=String(raw).trim().replace(",",".");if(!/^\d{1,7}(\.\d{1,2})?$/.test(text))return null;const [units,dec=""]=text.split(".");const cents=Number(units)*100+Number((dec+"00").slice(0,2));return cents>=1&&cents<=100000000?cents:null;}
function dossierProgress(task){
 const wrap=document.createElement("div");wrap.className="dossier-progress";
 const badge=document.createElement("span");badge.className="state-badge";badge.dataset.state=task.state;badge.textContent=stateLabels[task.state]||task.state;
 wrap.append(badge);
 const stepOf=states=>states.findIndex(step=>step.split("|").includes(task.state));
 const track=dossierTracks.find(([,states])=>stepOf(states)>=0);
 if(task.state==="first_level_closed"){const s=document.createElement("small");s.textContent=T("Dossier clôturé")+L(" · contrôle de premier niveau"," · first-level check");wrap.append(s);return wrap;}
 if(!track)return wrap;
 const states=track[1];
 const index=stepOf(states);
 const meter=document.createElement("div");meter.className="dossier-steps";meter.setAttribute("role","img");
 meter.setAttribute("aria-label",T("Étape")+" "+(index+1)+" / "+states.length+" · "+T(track[0]));
 states.forEach((state,i)=>{const dot=document.createElement("span");dot.className=i<index?"done":i===index?"current":"todo";dot.title=state.split("|").map(x=>stateLabels[x]||x).join(" / ");meter.append(dot);});
 const caption=document.createElement("small");caption.textContent=T(track[0])+" · "+T("Étape")+" "+(index+1)+" / "+states.length+(terminalStates.has(task.state)?" · "+T("Dossier clôturé"):"");
 wrap.append(meter,caption);return wrap;
}
function dossierHistory(task){
 const details=document.createElement("details");details.className="dossier-history";
 const rows=Array.isArray(task.history)?task.history:[];
 const summary=document.createElement("summary");summary.textContent=T("Historique du dossier")+" ("+rows.length+")";details.append(summary);
 if(!rows.length){const none=document.createElement("p");none.className="muted";none.textContent=T("Aucune transition enregistrée.");details.append(none);return details;}
 const list=document.createElement("ol");
 for(const row of [...rows].reverse()){
  const item=document.createElement("li");const time=document.createElement("time");time.dateTime=row.timestamp_utc;
  const at=new Date(row.timestamp_utc);time.textContent=Number.isNaN(at.getTime())?row.timestamp_utc:at.toLocaleString(uiLocale);
  const what=document.createElement("span");const verb={create:"Création",assign:"Assignation",reassign:"Réassignation"}[row.action]||actions[row.action]||row.action;what.textContent=T(verb)+(row.assignee?" → "+row.assignee:"")+" · "+(roleNames[row.role]||row.role);
  const change=document.createElement("small");change.textContent=(stateLabels[row.before]||row.before)+" → "+(stateLabels[row.after]||row.after);
  item.append(time,what,change);list.append(item);
 }
 details.append(list);return details;
}

// Fig. 4 of the redesign brief: cases to handle and today's schedule, from the same
// server responses as the rest of the workspace (no extra rights, no invented values).
const taskKinds={incoming:"Signalement d’équipement",incident:"Incident biomédical",intervention:"Intervention",replacement:"Dossier de remplacement",quote:"Devis fournisseur",purchase:"Commande"};
function localDay(){const d=new Date();return d.getFullYear()+"-"+String(d.getMonth()+1).padStart(2,"0")+"-"+String(d.getDate()).padStart(2,"0");}
async function renderToday(tasks,g){
 const box=el("dash-today"),body=el("today-cases-body");if(!box||!body)return;
 body.replaceChildren();
 for(const task of (tasks||[]).slice(0,5)){
  const tr=document.createElement("tr");const name=document.createElement("td");name.textContent=T(taskKinds[task.kind]||"Dossier")+" ";const ref=document.createElement("small");ref.textContent=task.resource_id;name.append(ref);
  const state=document.createElement("td");state.textContent=stateLabels[task.state]||task.state;state.dataset.state=task.state;
  const act=document.createElement("td");const open=document.createElement("button");open.type="button";open.className="today-link";open.textContent=T("Ouvrir");open.setAttribute("aria-label",T("Ouvrir")+" "+task.resource_id);open.addEventListener("click",()=>navigateWorkspace("business-panel"));act.append(open);
  tr.append(name,state,act);body.append(tr);
 }
 if(!body.children.length){const tr=document.createElement("tr");const td=document.createElement("td");td.colSpan=3;td.className="muted";td.textContent=T("Aucun dossier à traiter dans votre périmètre.");tr.append(td);body.append(tr);}
 box.hidden=!navAllowed("business-panel");
 const plan=el("today-plan"),list=el("today-plan-list");plan.hidden=true;list.replaceChildren();
 if(!navAllowed("planning-panel"))return;
 let data=null;try{data=await request("/api/planning/"+localDay()+"/1");}catch{return;}
 if(g!==generation)return;
 const slots=(data.slots||[]).filter(s=>s.state!=="cancelled").sort((a,b)=>a.start.localeCompare(b.start)).slice(0,4);
 for(const slot of slots){const li=document.createElement("li");const time=document.createElement("strong");time.textContent=slot.start.slice(11,16);const what=document.createElement("span");what.textContent=slot.equipment_id?slot.title+" · "+slot.equipment_id:slot.title;li.append(time,what);list.append(li);}
 if(!slots.length){const li=document.createElement("li");li.className="muted";li.textContent=T("Aucun créneau prévu aujourd’hui.");list.append(li);}
 plan.hidden=false;box.hidden=false;
}
el("today-cases-all")?.addEventListener("click",()=>navigateWorkspace("business-panel"));
el("today-plan-all")?.addEventListener("click",()=>navigateWorkspace("planning-panel"));
async function refresh(g){
  const [payload,dash]=await Promise.all([request("/api/tasks"),request("/api/dashboard")]);
  if(g!==generation)return;
  renderToday(payload.tasks,g);
  clearAttachmentUrls();
  if(currentRole)showDashboard(dash,currentRole);
  updateDiscussions(payload.tasks);
  const root=el("tasks");root.replaceChildren();
  // UX-04: technicians can focus on their named assignments; managers get the directory.
  let technicians=[];
  if(currentRole==="biomedical_manager"&&payload.tasks.some(t=>t.actions.includes("assign"))){try{technicians=(await request("/api/technicians")).technicians;}catch{technicians=null;}if(g!==generation)return;}
  if(currentRole==="biomedical_technician"&&payload.tasks.length){
    const bar=document.createElement("div");bar.className="dossier-filter";bar.setAttribute("role","group");bar.setAttribute("aria-label",T("Filtrer les dossiers"));
    for(const [mode,label] of [["all","Toutes"],["mine","Assignées à moi"]]){const f=document.createElement("button");f.type="button";f.className="secondary";f.dataset.mode=mode;f.textContent=T(label);f.setAttribute("aria-pressed",String(taskFilter===mode));
      f.addEventListener("click",()=>{taskFilter=mode;for(const x of bar.querySelectorAll("button"))x.setAttribute("aria-pressed",String(x.dataset.mode===mode));applyTaskFilter();});bar.append(f);}
    root.append(bar);
  }
  if(!payload.tasks.length) root.textContent=T("Aucun dossier accessible pour ce rôle à cette étape.");
  for(const task of payload.tasks){
    const card=document.createElement("article");
    const kinds={incoming:"Signalement d’équipement",incident:"Incident biomédical",intervention:"Intervention",replacement:"Dossier de remplacement",quote:"Devis fournisseur",purchase:"Commande"};
    const title=document.createElement("h3");title.textContent=T(kinds[task.kind]||"Dossier");
    const reference=document.createElement("small");reference.textContent=L("Réf. ","Ref. ")+task.resource_id;card.append(title,reference);
    card.className="dossier-card";card.dataset.state=task.state;
    card.append(dossierProgress(task));
    const cardStatus=document.createElement("p");cardStatus.className="card-status";cardStatus.setAttribute("role","status");cardStatus.setAttribute("aria-live","polite");
    if(showDiscussionFor(task)){
      const messages=document.createElement("button");messages.type="button";messages.className="secondary";
      messages.textContent=T("Messages du dossier");
      messages.addEventListener("click",()=>{
        if(g!==generation)return;
        el("discussion-dossier").value=task.resource_id;el("discussion-text").value="";
        navigateWorkspace("messages-panel");
      });
      card.append(messages);
    }
    if(Number.isSafeInteger(task.quote_cents)){
      const amount=document.createElement("strong");amount.textContent="Devis · "+euro.format(task.quote_cents/100);card.append(amount);
    }
    if (task.has_observation) {
      const details = document.createElement("details");
      const summary = document.createElement("summary");
      summary.textContent = T("Observation et journal");
      details.append(summary);
      details.addEventListener("toggle", async () => {
        if (!details.open || details.dataset.loaded) return;
        details.dataset.loaded = "pending";
        try {
          const result = await request("/api/tickets/" + task.resource_id + "/observation");
          if (g !== generation || !card.isConnected) return;
          const note = document.createElement("p");
          note.textContent = result.observation.description || "Aucune observation saisie.";
          details.append(note);
          if (result.observation.log_excerpt) {
            const log = document.createElement("pre");
            log.className = "ticket-log-excerpt";
            log.textContent = result.observation.log_excerpt;
            details.append(log);
          }
          details.dataset.loaded = "yes";
        } catch {
          delete details.dataset.loaded;
          if (g === generation) el("status").textContent = "Observation indisponible.";
        }
      });
      card.append(details);
    }
    if (task.has_photo) {
      const show = document.createElement("button");
      show.type = "button";
      show.textContent = T("Voir la photo du signalement");
      show.addEventListener("click", async () => {
        show.disabled = true;
        try {
          const response = await fetch("/api/tickets/" + task.resource_id + "/photo", {
            headers: {Authorization: "Bearer " + token}, cache: "no-store"
          });
          if (!response.ok || response.headers.get("Content-Type") !== "image/png") throw new Error();
          const photo = await response.blob();
          if (g !== generation || !card.isConnected) return;
          const image = document.createElement("img");
          image.alt = "Photo jointe au signalement";
          image.className = "ticket-attachment";
          image.src = URL.createObjectURL(photo);
          attachmentUrls.add(image.src);
          show.replaceWith(image);
        } catch {
          if (g !== generation || !card.isConnected) return;
          el("status").textContent = "Photo indisponible.";
          show.disabled = false;
        }
      });
      card.append(show);
    }
    const actionBar=document.createElement("div");actionBar.className="dossier-actions";
    card.dataset.mine=String(Boolean(task.assignee?.is_me));
    if(task.kind==="incident"||task.kind==="intervention"){
      const who=document.createElement("p");who.className="dossier-assignee";
      who.textContent=T("Technicien assigné")+" : "+(task.assignee?task.assignee.name+(task.assignee.is_me?" ("+T("vous")+")":""):T("Non assigné"));
      card.append(who);
    }
    if(task.actions.includes("assign"))card.append(assignControl(task,card,cardStatus,technicians,g));
    for(const action of task.actions.filter(a=>a!=="assign")){
      const b=document.createElement("button");b.textContent=T(actions[action]||action);
      let quote;
      if(action==="submit"){
        const label=document.createElement("label");label.textContent=T("Montant du devis (€)");
        quote=document.createElement("input");quote.type="number";quote.min="0.01";quote.max="1000000";quote.step="0.01";quote.required=true;quote.inputMode="decimal";
        quote.id="quote-"+task.resource_id;label.htmlFor=quote.id;
        label.append(quote);card.append(label);
      }
      b.addEventListener("click",()=>{
        if(g!==generation)return;
        // Quote amount: validated, frozen and shown before the human confirms.
        let quoteCents=null;
        if(quote){
          if(!quote.reportValidity())return;
          quoteCents=quoteToCents(quote.value);
          if(quoteCents===null){quote.setCustomValidity(L("Montant entre 0,01 € et 1 000 000 €, deux décimales au plus.","Amount between €0.01 and €1,000,000, at most two decimals."));quote.reportValidity();quote.setCustomValidity("");return;}
          quote.readOnly=true;
        }
        // Human-in-the-loop: every state change needs an explicit second step.
        card.querySelector(".action-confirm")?.remove();
        const panel=document.createElement("div");panel.className="action-confirm";panel.setAttribute("role","group");panel.setAttribute("aria-label",T("Confirmer")+" : "+b.textContent);
        const text=document.createElement("p");
        const stateText=stateLabels[task.state]||task.state;
        text.textContent=(action==="close_first_level"?L("Clôture après contrôle selon le protocole de votre établissement. ","Closure after a check following your facility's protocol. "):"")+
          L("Décision humaine : « "+b.textContent+" » pour le dossier "+task.resource_id+" (état actuel : "+stateText+"). Elle sera tracée dans l’historique et ne commande aucun équipement.",
            "Human decision: “"+b.textContent+"” for case "+task.resource_id+" (current state: "+stateText+"). It will be recorded in the history and does not control any equipment.");
        if(quoteCents!==null){const amount=document.createElement("strong");amount.className="confirm-amount";amount.textContent=L("Montant soumis : ","Amount submitted: ")+euro.format(quoteCents/100);text.append(document.createElement("br"),amount);}
        const ok=document.createElement("button");ok.type="button";ok.textContent=T("Confirmer");ok.className="confirm-primary";
        const cancel=document.createElement("button");cancel.type="button";cancel.className="secondary";cancel.textContent=T("Annuler");
        const close=()=>{panel.remove();if(quote)quote.readOnly=false;b.focus();};
        cancel.addEventListener("click",close);
        panel.addEventListener("keydown",event=>{if(event.key==="Escape"&&!ok.disabled){event.stopPropagation();close();}});
        ok.addEventListener("click",async()=>{
          if(g!==generation)return;
          ok.disabled=cancel.disabled=b.disabled=true;cardStatus.textContent=L("Enregistrement en cours…","Saving…");cardStatus.dataset.tone="pending";
          try{
            const data={resource_id:task.resource_id,action,expected_state:task.state};
            if(quoteCents!==null)data.quote_cents=quoteCents;
            const r=await request("/api/advance",data);
            if(g!==generation)return;
            el("status").textContent=L("Action tracée : ","Action recorded: ")+r.event.after+" · "+(stateLabels[r.event.after]||r.event.after)+" · trace "+r.event.trace_id;
            await refresh(g);
          }catch(e){
            if(g!==generation)return;
            cardStatus.textContent=e.message+(e.requestId?" (réf. "+e.requestId+")":"");cardStatus.dataset.tone="error";el("status").textContent=e.message;
            panel.remove();b.disabled=false;if(quote)quote.readOnly=false;
            if(e.status===409){try{await refresh(g);}catch{}}
          }
        });
        panel.append(text,ok,cancel);actionBar.after(panel);ok.focus();
      });actionBar.append(b);
    }
    card.append(actionBar,cardStatus,dossierHistory(task));root.append(card);
  }
  applyTaskFilter();
}
async function openSession(candidate,username,password,openedOverride=null){
  const old=token;clearSession();if(old)request("/api/session",null,old,"DELETE").catch(()=>{});const g=generation;
  try{
    const opened=openedOverride||(username!==null?await request("/api/login",{username,password},""):await request("/api/session",null,candidate,"POST"));
    if(g!==generation){await request("/api/session",null,opened.session_token,"DELETE").catch(()=>{});return;}
    token=opened.session_token;startSessionClock(opened.expires_in);
    const me=await request("/api/me");
    if(g!==generation)return;
    let prefs;try{prefs=await request("/api/profile/preferences");}catch{prefs={preferences:{...defaultAccountPreferences},persistence:"unavailable"};}if(g!==generation)return;applyAccountPreferences(prefs.preferences);el("profile-save").disabled=false;el("profile-sync").textContent=prefs.persistence==="cloud_postgresql"?"Préférences du compte synchronisées.":prefs.persistence==="unavailable"?"Synchronisation indisponible.":"Préférences de cette instance.";
    el("identity").textContent=roleNames[me.role]||me.role;profileInitials=(username||roleNames[me.role]||"RC").slice(0,2).toUpperCase();el("profile-role").textContent=roleNames[me.role]||me.role;refreshProfilePreferences();el("profile-menu").hidden=false;el("settings-menu").hidden=false;el("notifications-menu").hidden=false;el("profile-avatar").hidden=false;loadProfilePhoto(g);
    el("role-description").textContent=roleDescriptions[me.role]||"";
    const taskTitles = {
      biomedical_technician: "Maintenance et interventions",
      biomedical_manager: "Validation technique et remplacements",
      finance: "Validations budgétaires",
      procurement: "Achats et réceptions",
      supplier: "Devis et expéditions",
      operator: "Signalements à trier et dossiers"
    };
    el("business-panel").querySelector("h2").textContent = T(taskTitles[me.role] || "Signalements et dossiers");
    el("ticket-report").hidden=!["clinical_staff","operator","midwife"].includes(me.role);
    el("workspace").hidden=false;document.body.classList.add("signed-in");el("login-fields").hidden=true;el("logout").hidden=false;el("session-title").textContent=T("Votre session");
    el("quality").disabled=!["biomedical_technician","biomedical_manager","it_admin"].includes(me.role);
    el("monitor").disabled=!["it_admin","biomedical_manager"].includes(me.role);
    el("probe").disabled=el("monitor").disabled;
    el("multimodal").disabled=el("quality").disabled;
    el("real-audio").disabled=el("sources").disabled=el("ai4i").disabled=![ "biomedical_technician","biomedical_manager","it_admin"].includes(me.role);
    el("account-panel").hidden=me.role!=="it_admin";
    el("nav-admin").hidden=el("account-panel").hidden;
    el("data-panel").hidden=el("sources").disabled;
    el("nav-data").hidden=el("data-panel").hidden;
    if(!el("data-panel").hidden)buildVideoLibrary(el("biomedical-library"));
    el("quality-panel").hidden=el("sources").disabled;el("quality").hidden=el("quality").disabled;
    el("lake-panel").hidden=el("multimodal").disabled;
    el("monitor-panel").hidden=el("monitor").disabled;
    el("nav-monitor").hidden=el("monitor-panel").hidden;
    const dash=await request("/api/dashboard");if(g!==generation)return;
    currentRole=me.role;
    el("inventory-panel").hidden=!["it_admin","biomedical_manager","biomedical_technician","finance","procurement"].includes(me.role);el("nav-inventory").hidden=el("inventory-panel").hidden;el("planning-panel").hidden=!["it_admin","biomedical_manager","biomedical_technician","clinical_staff","operator","midwife","procurement"].includes(me.role);el("nav-planning").hidden=el("planning-panel").hidden;
    const destinations={open_planning:"planning-panel",open_inventory:"inventory-panel",open_cases:"business-panel",open_fleet:"equipment-monitor",open_dashboard:"role-dashboard",open_messages:"messages-panel",open_data:"data-panel",open_monitor:"monitor-panel",open_accounts:"account-panel",draft_incident:"business-panel"};
    const tourSteps=[
      ["open_dashboard","Tableau de bord : retrouvez vos indicateurs et analyses."],
      ["open_fleet","Parc biomédical : suivez les signaux, les alertes et les documents des équipements accessibles."],
      ["open_cases","Dossiers : signalements et interventions selon votre métier."],["open_inventory","Stock et achats : disponibilité, panier, validation financière, commande et réception."],
      ["open_messages","Messagerie : échanges rattachés aux dossiers autorisés."],
      ["open_data","Données : qualité, provenance et jeux de recherche."],
      ["open_monitor","Observabilité : latences et journal technique."],
      ["open_accounts","Administration : comptes, invitations et sessions."]
    ];
    assistant=mountRoboCareChat({configured:dash.assistant_chat_configured, initialState:dash.assistant_state,
      roleLabel:roleNames[me.role],
      chat:(equipment_id,step,question,previous,language,voice=false)=>request("/api/assistant/chat",{equipment_id,step,question,previous,language,voice}),
      poll:id=>request("/api/assistant/jobs/"+id),
      search:query=>request("/api/assistant/search",{query}),
      publicResearch:query=>request("/api/assistant/public-research",{query,confirm_public:true}),
      createIncident:["clinical_staff","operator","midwife"].includes(me.role)?async description=>{
        if(g!==generation||!token)throw Error("Session expirée");
        const result=await request("/api/tickets",{description});
        if(g===generation)await refresh(g);
        return result.event;
      }:null,
      feedback:(receipt,rating)=>request("/api/assistant/feedback",{receipt,rating}),
      study:()=>request("/api/assistant/study"),
      vote:(case_id,choice)=>request("/api/assistant/study",{case_id,choice}),
      exportStudy:me.role==="it_admin"?()=>request("/api/assistant/study/export"):null,
      rewardReadiness:me.role==="it_admin"?()=>request("/api/assistant/study/readiness"):null,
      fitReward:me.role==="it_admin"?()=>request("/api/assistant/study/fit",{confirm_offline:true}):null,
      draftIncident:["clinical_staff","operator","midwife"].includes(me.role)?description=>{
        if(g!==generation||!navAllowed("business-panel")||el("ticket-report").hidden)return;
        navigateWorkspace("business-panel");
        if(!el("ticket-description").value.trim())el("ticket-description").value=description;
        else el("status").textContent="Un brouillon existe déjà. Il a été conservé.";
        el("ticket-description").focus();
      }:null,
      resolveAction:name=>{const n=name.replace(/[’']/g," ").trim();if(/^(?:tableau de bord|dashboard)$/.test(n))return "open_dashboard";if(/^(?:parc|machines|equipements|supervision)$/.test(n))return "open_fleet";if(/^(?:achats|commandes|stock)$/.test(n))return "open_inventory";if(/^(?:planning|planification|agenda|calendrier)$/.test(n))return "open_planning";if(/^(?:dossiers|interventions)$/.test(n))return "open_cases";if(/^(?:messagerie|messages)$/.test(n))return "open_messages";if(/^(?:donnees|catalogue|datasets)$/.test(n))return "open_data";if(/^(?:monitoring|journal|observabilite)$/.test(n))return "open_monitor";if(/^(?:comptes|utilisateurs|administration)$/.test(n))return "open_accounts";return null;},
      tour:()=>tourSteps.filter(([action])=>navAllowed(destinations[action])).map(([action,text])=>({action,text})),
      canAct:action=>Object.hasOwn(destinations,action)&&navAllowed(destinations[action]),
      act:action=>{
        if(g!==generation||!Object.hasOwn(destinations,action)||!navAllowed(destinations[action]))return false;
        if(action==="draft_incident"&&el("ticket-report").hidden)return false;
        navigateWorkspace(destinations[action]);
        if(action==="draft_incident")el("ticket-description").focus();
        return true;
      }});
    el("nav-assistant").hidden=false;
    const equipAllowed=!!dash.equipment_count;
    el("equipment-monitor").hidden=!equipAllowed;el("nav-equipment").hidden=!equipAllowed;
    const technical=["it_admin","biomedical_manager","biomedical_technician"].includes(me.role);
    // Demo asset labels contain only a fragment identifier; authorization is the server replay scope.
    const assetLink=location.hash.startsWith("#asset=");
    const requestedAsset=/^#asset=(SIM-\d{3})$/.exec(location.hash)?.[1]||null;
    let assetSnapshot=null, assetId=null;
    if(assetLink&&requestedAsset&&equipAllowed){
      try{
        const snap=await request("/api/equipment/replay/0");
        if(g!==generation)return;
        if(snap.devices.some(d=>d.id===requestedAsset)){assetId=requestedAsset;assetSnapshot=snap;}
      }catch{if(g!==generation)return;}
    }
    if(equipAllowed)stopEquipment=mountEquipmentMonitor(el("equipment-monitor"),step=>{
      if(step===0&&assetSnapshot){const snap=assetSnapshot;assetSnapshot=null;return Promise.resolve(snap);}
      return request("/api/equipment/replay/"+step);
    },{
      deviceId:assetId,
      vigilance:ident=>request("/api/equipment/vigilance/"+ident),
      onDevice:device=>{focusedEquipment=device;if(navTrail[navPosition]==="equipment-monitor")assistant?.setEquipment(device);},
      openAudioLibrary:technical?()=>{
        navigateWorkspace("data-panel");
        el("real-audio").scrollIntoView({block:"start"});
        el("real-audio").focus({preventScroll:true});
        if (!el("audio-list").hasChildNodes()) el("real-audio").click();
      }:null
    });
    document.body.dataset.role=me.role;initDashboard(dash,me.role);
    if(assetLink){
      history.replaceState(null,"",location.pathname+location.search);
      if(assetId&&navAllowed("equipment-monitor"))navigateWorkspace("equipment-monitor");
      else{
        const notice=document.createElement("p");notice.id="asset-link-notice";notice.setAttribute("role","status");
        notice.textContent=L("Équipement introuvable ou non accessible dans votre périmètre.","Equipment not found or not accessible in your scope.");
        el("role-dashboard").append(notice);
      }
    }
    if(me.role==="it_admin")await showAccounts(g);
    await refresh(g);if(g===generation)loadNotifications(g);
  }catch(e){if(g===generation){const failed=token;clearSession();if(failed)request("/api/session",null,failed,"DELETE").catch(()=>{});const named=username!==null&&!failed;el("status").textContent=named?"":e.message;if(named)showLoginAlert(e.status===401?L("Identifiant ou mot de passe incorrect.","Incorrect username or password."):e.status===400?L("Identifiant ou mot de passe incorrect.","Incorrect username or password."):e.message,true);}}
}
function managedEmailAction(op,data){return request("/api/auth/email/"+op,data,"");}
const authStatus=el("email-auth-status");
function emailForm(id,action){
  el(id).addEventListener("submit",async e=>{
    e.preventDefault();const button=el(id).querySelector('button[type="submit"]');button.disabled=true;
    authStatus.textContent="Vérification en cours…";
    try{await action();}catch(err){authStatus.textContent=err.message==="Session refusée"?"Identifiants ou code refusés, ou adresse non vérifiée.":err.message;}finally{button.disabled=false;}
  });
}
for(const [role,label] of Object.entries(roleNames)){if(!["it_admin","supplier"].includes(role)){const o=document.createElement("option");o.value=role;o.textContent=label;el("email-role").append(o);}}
const providerStatus=el("email-provider-status");
const authPanels={login:"auth-demo-section",signup:"email-signup-section",verify:"email-verify-section",recover:"email-recover-section",reset:"email-reset-section"};
let authMode="login",emailAuthConfigured=false;
function showAuthMode(mode,{keepStatus=false}={}){
 if(mode==="demo")mode="login";
 if(!Object.hasOwn(authPanels,mode))return;
 authMode=mode;
 const local=mode==="login";
 el("auth-demo-section").hidden=!local;
 el("email-auth").hidden=local;
 for(const [name,id] of Object.entries(authPanels))if(name!=="login")el(id).hidden=name!==mode;
 el("registration").hidden=mode!=="signup";
 if(mode==="signup"&&!emailAuthConfigured)el("registration").open=true;
 const titles={login:"Connexion",signup:"Créer un compte",verify:"Vérifier mon adresse",recover:"Mot de passe oublié",reset:"Réinitialiser le mot de passe"};
 const intros={login:"Accédez à votre espace professionnel.",signup:"Votre métier est attribué par l’administration.",verify:"Dernière étape avant validation.",recover:"Nous vous envoyons un code de réinitialisation.",reset:"Choisissez un nouveau mot de passe."};
 if(!document.body.classList.contains("signed-in")){el("session-title").textContent=T(titles[mode]);el("login-intro").textContent=T(intros[mode]);}
 if(!keepStatus){authStatus.textContent="";el("status").textContent="";}
}
function showAuthView(mode="login"){document.body.classList.add("auth-open");showAuthMode(mode);window.scrollTo({top:0,behavior:"instant"});const first=mode==="login"?el("username"):null;if(first)first.focus({preventScroll:true});}
function showPublicHome(target){document.body.classList.remove("auth-open");if(target){const node=document.getElementById(target);if(node)node.scrollIntoView({block:"start"});}else window.scrollTo({top:0,behavior:"instant"});}
showAuthMode(authMode);
for(const id of ["open-login","hero-login"])el(id).addEventListener("click",()=>showAuthView("login"));el("open-signup")?.addEventListener("click",()=>showAuthView("signup"));
el("brand-home").addEventListener("click",event=>{if(document.body.classList.contains("signed-in")){event.preventDefault();navigateWorkspace("role-dashboard");return;}event.preventDefault();showPublicHome();});
for(const link of document.querySelectorAll('.public-nav a,#public-menu a,.footer-public,.home-cta a')){link.addEventListener("click",event=>{const id=link.getAttribute("href").slice(1);if(document.body.classList.contains("signed-in"))return;event.preventDefault();el("public-menu").open=false;showPublicHome(id);});}
window.addEventListener("hashchange",()=>{if(location.hash==="#connexion"&&!document.body.classList.contains("signed-in"))showAuthView("login");});
if(location.pathname==="/connexion"||location.hash==="#connexion"||location.hash.startsWith("#asset="))showAuthView("login");
for(const [id,mode] of [["auth-show-login","login"],["email-show-signup","signup"],["email-show-recover","recover"],["auth-show-verify","verify"],["auth-back-signup","signup"],["auth-show-reset","reset"],["auth-back-recover","recover"]])el(id).addEventListener("click",()=>showAuthMode(mode));
function setEmailAvailability(configured,message,providers=[]){emailAuthConfigured=!!configured;el("email-auth").classList.toggle("email-off",!configured);if(!configured)el("registration").open=true;providerStatus.textContent=message;el("social-auth").hidden=!configured;for(const control of el("email-auth").querySelectorAll("form button,form input,form select"))control.disabled=!configured;for(const name of ["google","microsoft"])el("social-"+name).disabled=!configured||!providers.includes(name);el("social-auth-status").textContent=configured?(providers.includes("microsoft")?"Fournisseurs configurés.":"Microsoft : connexion à configurer avec les identifiants de l’application."):"Connexion externe non configurée dans ce mode.";}

async function checkEmailProvider(){try{const r=await managedEmailAction("status",{});setEmailAvailability(r.configured,r.configured?"Inscription et connexion par adresse vérifiée.":"Inscription par e-mail non configurée sur ce serveur : envoyez une demande de compte ci-dessous.",r.social_providers||[]);}catch(error){setEmailAvailability(false,"Vérification du service e-mail non confirmée. "+error.message);}}
checkEmailProvider();
for(const provider of ["google","microsoft"]){const button=el("social-"+provider);button.addEventListener("click",async()=>{button.disabled=true;authStatus.textContent="Ouverture du fournisseur de connexion…";try{const r=await managedEmailAction("social-start",{provider,requested_role:el("email-role").value});const url=new URL(r.url);if(url.protocol!=="https:")throw Error("Adresse de connexion non valide.");location.assign(url.href);}catch(error){authStatus.textContent=error.message;button.disabled=false;}});}
async function completeSocialLogin(){const params=new URLSearchParams(location.search),state=params.get("rcs_oauth_state"),verifier=params.get("neon_auth_session_verifier");if(!state||!verifier||location.pathname!=="/connexion")return;history.replaceState(null,"","/connexion");showAuthMode("login",{keepStatus:true});authStatus.textContent="Vérification du compte externe…";try{const r=await managedEmailAction("social-finish",{state,verifier});if(r.session_token){await openSession(null,"Compte e-mail",null,r);authStatus.textContent="";}else authStatus.textContent="Identité vérifiée. Demande métier en attente de validation administrative. Référence : "+r.request_reference;}catch(error){authStatus.textContent=error.message+" Recommencez depuis le bouton du fournisseur.";}}
completeSocialLogin();
emailForm("email-signup-form",async()=>{const password=el("email-signup-password").value;if(password!==el("email-signup-confirm").value)throw Error("Les mots de passe doivent correspondre.");
 const email=el("email-signup").value.trim();const payload={email,first_name:el("email-first").value,last_name:el("email-last").value,password};storePreference("rcs-requested-role",el("email-role").value);
 el("email-signup-password").value="";el("email-signup-confirm").value="";
 await managedEmailAction("signup",payload);el("email-verify-address").value=email;showAuthMode("verify",{keepStatus:true});el("email-otp").focus();authStatus.textContent="Demande reçue. Consultez votre messagerie pour vérifier votre adresse.";
});
emailForm("email-verify-form",async()=>{const email=el("email-verify-address").value.trim(),otp=el("email-otp").value;el("email-otp").value="";await managedEmailAction("verify",{email,otp});el("username").value=email;showAuthMode("login",{keepStatus:true});el("status").textContent=T("Adresse vérifiée. Connectez-vous pour transmettre votre demande métier.");});
el("email-resend").addEventListener("click",async()=>{try{await managedEmailAction("resend",{email:el("email-verify-address").value.trim()});authStatus.textContent="Demande de code reçue.";}catch(e){authStatus.textContent=e.message;}});
emailForm("email-recover-form",async()=>{const email=el("email-recover-address").value.trim();await managedEmailAction("recover",{email});el("email-reset-address").value=email;showAuthMode("reset",{keepStatus:true});authStatus.textContent="Si ce compte existe, un code de réinitialisation est envoyé.";});
emailForm("email-reset-form",async()=>{const password=el("email-reset-password").value;if(password!==el("email-reset-confirm").value)throw Error("Les mots de passe doivent correspondre.");const payload={email:el("email-reset-address").value.trim(),otp:el("email-reset-otp").value,password};el("email-reset-otp").value="";el("email-reset-password").value="";el("email-reset-confirm").value="";await managedEmailAction("reset",payload);el("username").value=el("email-reset-address").value.trim();showAuthMode("login",{keepStatus:true});el("status").textContent=T("Mot de passe réinitialisé. Reconnectez-vous.");});
el("login").addEventListener("click",()=>openSession(el("token").value.trim(),null,null));
async function managedPasswordLogin(email,password){const r=await managedEmailAction("login",{email,password,requested_role:readPreference("rcs-requested-role","clinical_staff")});if(r.session_token){await openSession(null,email,null,r);}else showLoginAlert(L("Adresse vérifiée. Votre demande d’accès attend la validation de l’administrateur. Référence : ","Address verified. Your access request awaits administrator approval. Reference: ")+r.request_reference,false);}
el("password-form").addEventListener("submit",async e=>{e.preventDefault();const button=el("password-login");if(button.disabled)return;hideLoginAlert();const identifier=el("username").value.trim(),password=el("password").value;if(!identifier||!password){showLoginAlert(L("Saisissez votre adresse e-mail ou nom d’utilisateur et votre mot de passe.","Enter your email address or username and your password."),!!identifier);return;}button.disabled=true;button.setAttribute("aria-busy","true");button.textContent=L("Connexion…","Signing in…");try{if(identifier.includes("@")&&emailAuthConfigured){try{await managedPasswordLogin(identifier,password);return;}catch(error){if(error.status&&error.status!==401)throw error;}}await openSession(null,identifier.toLowerCase(),password);}catch(error){showLoginAlert(error.status===401?L("Identifiant ou mot de passe incorrect.","Incorrect username or password."):error.message,true);}finally{button.disabled=false;button.removeAttribute("aria-busy");button.textContent=T("Se connecter");}});
el("logout").addEventListener("click",()=>{const old=token;clearSession();if(old)request("/api/session",null,old,"DELETE").catch(()=>{});});
let fleetLabSeq=0,fleetLabUrls=[],fleetLabTimers=[];
function clearFleetLab(){
 fleetLabSeq++;for(const url of fleetLabUrls)URL.revokeObjectURL(url);fleetLabUrls=[];
 for(const timer of fleetLabTimers)clearInterval(timer);fleetLabTimers=[];
 for(const id of ["fleet-lab-status","fleet-lab-results","fleet-lab-samples"])el(id).replaceChildren();
}
function fleetUrl(bytes,type){const url=URL.createObjectURL(new Blob([bytes],{type}));fleetLabUrls.push(url);return url;}
async function loadFleetLab(g){
 try{const r=await request("/api/lab/fleet");if(g!==generation)return;
 const picker=el("fleet-lab-device");const prev=picker.value;
 picker.replaceChildren(...r.devices.map(d=>{const o=document.createElement("option");o.value=d.id;o.textContent=d.family+" · "+d.id+(d.priority?" · priorité du projet":"");return o;}));
 if(r.devices.some(d=>d.id===prev))picker.value=prev;
 el("fleet-lab-counts").replaceChildren(dashboardCard("Scénarios alignés",r.scenarios,"Synthétiques"),dashboardCard("Objets multimodaux",r.objects,"Sept observations par scénario"),dashboardCard("Test indépendant",r.test_scenarios,"Variantes non entraînées"));
 }catch{if(g===generation)el("fleet-lab-status").textContent="Catalogue momentanément indisponible.";}
}
el("fleet-lab-load").addEventListener("click",async()=>{
 clearFleetLab();const seq=fleetLabSeq,g=generation,root=el("fleet-lab-samples"),status=el("fleet-lab-status");
 const button=el("fleet-lab-load");button.disabled=true;status.textContent="Calcul des résultats…";
 try{
 const r=await request("/api/lab/fleet/"+[el("fleet-lab-device").value,el("fleet-lab-label").value,el("fleet-lab-variant").value].join("/"));
 if(seq!==fleetLabSeq||g!==generation)return;
 status.textContent=r.scenario.id+" · "+r.scenario.family+" · "+(r.evaluation_status==="held_out_test"?"Test indépendant":"Exemple d’entraînement, pas une évaluation");
 el("fleet-lab-results").replaceChildren(dashboardCard("Fusion centroïdes",r.fusion.centroid,"Vote multimodal"),dashboardCard("Fusion Bayes",r.fusion.gaussian_nb,"Gris en cas de désaccord"),dashboardCard("Étiquette synthétique",r.scenario.label,"Pas un diagnostic"));
 for(const row of r.forecast.horizons){const labels={6:"6 h",24:"24 h",168:"7 jours",720:"30 jours"};el("fleet-lab-results").append(dashboardCard("Risque simulé · "+labels[row.hours],row.probability===null?"Déjà critique":(100*row.probability).toFixed(1)+" %","Trajectoire horaire générée distincte du rejeu ; pas une probabilité hospitalière"));}
 el("fleet-lab-results").append(dashboardCard("Planification",r.forecast.priority?"Revue prioritaire":"Revue planifiée","Proposition de démonstration ; décision du responsable habilité"));
 for(const row of r.modalities){
  const bytes=Uint8Array.from(atob(row.base64),c=>c.charCodeAt(0));
  const digest=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");
  if(seq!==fleetLabSeq||g!==generation)return;
  if(digest!==row.sha256)throw Error("integrity");
  const section=document.createElement("article"),title=document.createElement("h3");title.textContent=row.modality;section.append(title);
  const pred=document.createElement("p");pred.textContent="Centroïdes : "+row.predictions.centroid+" · Bayes : "+row.predictions.gaussian_nb;section.append(pred);
  if(row.mime==="image/png"||row.mime==="audio/wav"){
   const player=document.createElement(row.mime==="image/png"?"img":"audio");player.src=fleetUrl(bytes,row.mime);if(player.tagName==="AUDIO"){player.controls=true;section.append(player);}else{
    player.alt="Schéma synthétique générique, pas une photographie de la machine";section.append(player);
    if(row.localization){const b=row.localization;const canvas=document.createElement("canvas");canvas.width=240;canvas.height=240;canvas.setAttribute("role","img");canvas.setAttribute("aria-label","Zone rouge détectée sur le schéma synthétique");const draw=()=>{const ctx=canvas.getContext("2d");if(!ctx)return;ctx.imageSmoothingEnabled=false;ctx.drawImage(player,0,0,240,240);const scale=240/b.image_size;ctx.strokeStyle="#f2bc35";ctx.lineWidth=3;ctx.strokeRect(b.x*scale,b.y*scale,b.width*scale,b.height*scale);};player.addEventListener("load",draw,{once:true});if(player.complete&&player.naturalWidth)draw();section.append(canvas);const note=document.createElement("p");note.textContent="Zone localisée par segmentation des pixels rouges du schéma généré. Ce n’est pas une détection de rouille réelle.";section.append(note);}
   }
  }else if(row.modality==="video_frames"){
   const data=JSON.parse(new TextDecoder().decode(bytes));const frames=data.frames.map(f=>fleetUrl(Uint8Array.from(atob(f),c=>c.charCodeAt(0)),"image/png"));const image=document.createElement("img");image.src=frames[0];image.alt="Séquence de schémas synthétiques";const play=document.createElement("button");play.type="button";play.textContent="Lire l’animation";let timer=null,frame=0;play.addEventListener("click",()=>{if(timer!==null){clearInterval(timer);timer=null;play.textContent="Lire l’animation";}else{timer=setInterval(()=>{frame=(frame+1)%frames.length;image.src=frames[frame];},1000/data.fps);fleetLabTimers.push(timer);play.textContent="Pause";}});section.append(image,play);
  }else if(row.modality==="series"){
   const values=new TextDecoder().decode(bytes).trim().split("\n").slice(1).map(x=>x.split(",")).map(([k,v])=>[k,Number(v)]);section.append(dashboardChart("Signal synthétique",values,"line","Indice normalisé"));
  }else{const pre=document.createElement("pre");pre.textContent=new TextDecoder().decode(bytes);section.append(pre);}
  const proof=document.createElement("small");proof.textContent="Bronze SHA-256 : "+row.sha256+" · Silver : "+row.features.map(v=>v.toFixed(3)).join(", ")+" · Gold : prédictions";section.append(proof);root.append(section);
 }
 }catch{if(seq===fleetLabSeq&&g===generation)status.textContent="Scénario indisponible ou contrôle d’intégrité refusé.";}
 finally{if(g===generation)button.disabled=false;}
});
el("fleet-lab-eval").addEventListener("click",async()=>{
 clearFleetLab();const g=generation,seq=fleetLabSeq,button=el("fleet-lab-eval");button.disabled=true;el("fleet-lab-status").textContent="Évaluation indépendante des classifieurs…";
 try{const r=await request("/api/lab/fleet/evaluation");if(g!==generation||seq!==fleetLabSeq)return;
 el("fleet-lab-status").textContent=r.test_scenarios+" scénarios test · résultats synthétiques.";
 const root=el("fleet-lab-results");root.replaceChildren(...Object.entries(r.fusion).map(([m,v])=>dashboardCard(m,(100*v.accuracy).toFixed(1)+" %","Abstentions : "+v.abstentions)));
 for(const m of ["centroid","gaussian_nb"])el("fleet-lab-samples").append(dashboardChart(m,Object.entries(r.modality_accuracy).map(([mod,v])=>[mod,100*v[m]]),"bars","Accuracy sur scénarios de test",v=>v.toFixed(1)+" %"));
 const hr=r.horizon_evaluation;el("fleet-lab-samples").append(dashboardChart("Brier · risque synthétique",hr.horizons.map(x=>[x.hours+" h",x.brier]),"bars","Évaluation indépendante sur "+hr.test+" trajectoires générées",v=>v.toFixed(3)));
 }catch{if(g===generation&&seq===fleetLabSeq)el("fleet-lab-status").textContent="Évaluation momentanément indisponible.";}finally{if(g===generation)button.disabled=false;}
});

let labSeq=0,labUrl=null,labTimer=null,labFrames=[];
function clearLabSample(){if(labUrl)URL.revokeObjectURL(labUrl);labUrl=null;clearInterval(labTimer);labTimer=null;for(const url of labFrames)URL.revokeObjectURL(url);labFrames=[];el("lab-sample-output").replaceChildren();}
async function loadLab(g){
 if(g!==generation||!token||el("data-panel").hidden)return;
 try{const r=await request("/api/lab/multimodal");if(g!==generation)return;
  el("lab-metrics").replaceChildren(dashboardCard("Exemples entraînement",r.train_total,"Corpus synthétique reproductible"),dashboardCard("Exemples test",r.test_total,"Graines indépendantes"),dashboardCard("Modalités",r.modalities.length,"Classifieurs spécialisés"));
  const charts=el("lab-charts");charts.replaceChildren();
  for(const method of ["centroid","gaussian_nb"]){charts.append(dashboardChart(method==="centroid"?"Accuracy · centroïdes":"Accuracy · Bayes gaussien",r.modalities.map(m=>[m.modality,100*m.models.find(x=>x.method===method).accuracy]),"bars","Évaluation synthétique, pas de validation biomédicale",v=>v.toFixed(1)+" %"));}
 }catch{if(g===generation)el("lab-metrics").textContent="Laboratoire temporairement indisponible.";}
}
el("lab-sample").addEventListener("click",async()=>{
 const g=generation,seq=++labSeq,root=el("lab-sample-output");clearLabSample();
 try{
  const path="/api/lab/multimodal/"+[el("lab-modality").value,el("lab-label").value,el("lab-index").value].join("/");
  const r=await request(path);if(g!==generation||seq!==labSeq)return;
  const bytes=Uint8Array.from(atob(r.base64),c=>c.charCodeAt(0));
  const digest=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",bytes)),x=>x.toString(16).padStart(2,"0")).join("");
  if(g!==generation||seq!==labSeq)return;
  if(digest!==r.sha256)throw Error("integrity");
  root.append(dashboardCard("Étiquette synthétique",r.label,"Étiquette du scénario généré"),dashboardCard("Modèle centroïdes",r.predictions.centroid,"Prédiction sur test"),dashboardCard("Modèle Bayes gaussien",r.predictions.gaussian_nb,"Prédiction sur test"));
  if(r.mime==="audio/wav"||r.mime==="image/png"){labUrl=URL.createObjectURL(new Blob([bytes],{type:r.mime}));const player=document.createElement(r.mime==="audio/wav"?"audio":"img");player.src=labUrl;if(player.tagName==="AUDIO")player.controls=true;else player.alt="Schéma de machine synthétique";root.append(player);}
  else if(r.modality==="video_frames"){
   const data=JSON.parse(new TextDecoder().decode(bytes));labFrames=data.frames.map(f=>URL.createObjectURL(new Blob([Uint8Array.from(atob(f),c=>c.charCodeAt(0))],{type:"image/png"})));
   const image=document.createElement("img");image.alt="Animation de machine synthétique";image.src=labFrames[0];root.append(image);let frame=0;const b=document.createElement("button");b.type="button";b.textContent="Lire / mettre en pause l’animation";b.addEventListener("click",()=>{if(labTimer){clearInterval(labTimer);labTimer=null;}else labTimer=setInterval(()=>{frame=(frame+1)%labFrames.length;image.src=labFrames[frame];},1000/data.fps);});root.append(b);
  }else if(r.modality==="series"){
   const rows=new TextDecoder().decode(bytes).trim().split("\n").slice(1).map(x=>x.split(",")).map(([k,v])=>[k,Number(v)]);root.append(dashboardChart("Signal synthétique",rows,"line","Indice abstrait, pas de seuil fabricant"));
  }else{const pre=document.createElement("pre");pre.textContent=new TextDecoder().decode(bytes);root.append(pre);}
  const proof=document.createElement("small");proof.textContent="SHA-256 : "+r.sha256+" · "+r.id;root.append(proof);
 }catch{if(g===generation&&seq===labSeq)root.textContent="Exemple indisponible ou intégrité non vérifiée.";}
});
let sourceQualityRequest=0;
async function showSourceQuality(g){
 if(g!==generation||!token||el("sources").disabled)return;
 const seq=++sourceQualityRequest;
 try{
  const result=await request("/api/quality/status");
  if(g!==generation||seq!==sourceQualityRequest)return;
  const root=el("source-quality-status");
  root.replaceChildren();
  const states={verified:"Intégrité vérifiée",rejected:"Source refusée",not_connected:"Hors périmètre de démonstration"};
  const counts={verified:0,rejected:0,not_connected:0};
  for(const item of result.sources||[]){
   if(!Object.hasOwn(states,item.state))continue;
   counts[item.state]++;
   const card=dashboardCard(item.source,states[item.state],item.count==null?"Aucun volume accepté":item.count.toLocaleString(uiLocale)+" objets ou lignes vérifiés");
   if(item.state!=="verified")card.dataset.coverage="missing";
   root.append(card);
  }
  el("source-quality-chart").replaceChildren(dashboardChart("Couverture des sources",Object.entries(counts).map(([k,v])=>[states[k],v]),"ring","Contrôle des sources de démonstration configurées"));
  const research=el("source-research-evidence");research.replaceChildren();
  for(const report of result.research||[]){
   const heading=document.createElement("h3");heading.textContent=report.title;const note=document.createElement("p");note.className="muted";note.textContent=report.scope+" · "+report.license;
   const metrics=document.createElement("div");metrics.className="role-kpis";
   for(const m of report.metrics||[]){if(typeof m.value!=="number"||!Number.isFinite(m.value))continue;metrics.append(dashboardCard(m.label,m.value.toLocaleString(uiLocale,{maximumFractionDigits:2})+(m.unit==="percent"?" %":""),"Rapport expérimental versionné · "+report.scope));}
   const details=document.createElement("details"),summary=document.createElement("summary"),proof=document.createElement("p");summary.textContent=T("Provenance du rapport");proof.textContent="Révision : "+report.revision+" · SHA-256 : "+report.sha256;details.append(summary,proof);research.append(heading,note,metrics,details);
  }
  el("source-quality-time").textContent="Dernier contrôle : "+new Date(result.checked_utc).toLocaleString(uiLocale)+" · Périmètre académique." ;
 }catch{
  if(g===generation&&seq===sourceQualityRequest){
   el("source-quality-status").replaceChildren();
   el("source-quality-chart").replaceChildren();el("source-research-evidence").replaceChildren();
   el("source-quality-time").textContent=T("Contrôle temporairement indisponible.");
  }
 }
}
el("source-quality-refresh").addEventListener("click",()=>showSourceQuality(generation));
setInterval(()=>{if(token&&document.visibilityState==="visible"&&navTrail[navPosition]==="data-panel")showSourceQuality(generation);},60000);
el("quality").addEventListener("click",async()=>{
  const g=generation;
  try{const r=await request("/api/quality");if(g===generation)el("result").textContent=JSON.stringify(r,null,2);}
  catch(e){if(g===generation)el("result").textContent=e.message;}
});

async function showMetrics(g){
  if(g!==generation||!token||metricsBusy||!["it_admin","biomedical_manager"].includes(currentRole))return;
  metricsBusy=true;const ticket=++metricsRequest;const monitorStatus=el("monitor-status");
  const existingInputs=Array.from(el("metrics").querySelectorAll(".energy-hypotheses input")).map(n=>n.value);
  monitorStatus.textContent=el("metrics").hasChildNodes()?"Actualisation des dernières mesures…":"Chargement des mesures…";
  try{
    const r=await request("/api/monitoring");
    if(g!==generation||ticket!==metricsRequest)return;
    const root=document.createDocumentFragment();const boundary=document.createElement("details"),boundaryTitle=document.createElement("summary"),boundaryNote=document.createElement("p");boundaryTitle.textContent="ⓘ Fenêtre de mesure";boundaryNote.textContent="Maximum "+r.window_max_requests+" requêtes ; remise à zéro au redémarrage. Disponibilité historique non mesurée.";boundary.append(boundaryTitle,boundaryNote);
    for(const [label,value] of [["Requêtes observées",r.n],["P50 API (ms)",r.p50_ms],["P95 API (ms)",r.p95_ms],["P99 API (ms)",r.p99_ms],["Erreurs serveur",r.server_errors],["Alerte readiness",r.readiness_alert_active?"ACTIVE":"Aucune"]]){
      root.append(dashboardCard(label,value,"Fenêtre HTTP mesurée sur cette instance"));
    }
    const charts=document.createElement("div");charts.className="dash-distribution telemetry-charts";
    const ms=value=>new Intl.NumberFormat("fr-FR",{maximumFractionDigits:3}).format(value)+" ms";
    const recent=Array.isArray(r.recent_requests)?r.recent_requests.slice(-20):[];
    const valid=recent.filter(row=>typeof row.duration_ms==="number"&&Number.isFinite(row.duration_ms)&&row.duration_ms>=0);
    charts.append(
      dashboardChart("Latences HTTP p50 / p95 / p99",[["P50",r.p50_ms],["P95",r.p95_ms],["P99",r.p99_ms]],"bars","Fenêtre serveur · API métier, hors inférence",ms),
      dashboardChart("Latence des dernières requêtes",valid.map((row,i)=>["Requête "+(i+1),row.duration_ms]),"line","Jusqu’à 20 mesures HTTP observées, ordre de réception",ms),
      dashboardChart("Répartition des statuts HTTP",Object.entries(r.statuses||{}),"ring","Codes de réponse · ne mesure pas la qualité métier")
    );
    const buckets=[["< 10 ms",0],["10–49,999 ms",0],["50–99,999 ms",0],["≥ 100 ms",0]];
    valid.forEach(row=>buckets[row.duration_ms<10?0:row.duration_ms<50?1:row.duration_ms<100?2:3][1]++);
    charts.append(dashboardChart("Distribution des latences",valid.length?buckets:[],"bars","Histogramme des dernières requêtes observées"));
    const ai=r.assistant;
    if(ai){charts.append(dashboardChart("Répartition des réponses IA",Object.entries(ai.statuses||{}),"pie","Générations et réponses outil réellement observées"),dashboardChart("Latence IA et temps CPU",[["P95 génération",ai.p95_ms],["P95 CPU",ai.cpu_p95_ms]],"bars","Mesures disponibles sur cette instance",ms));for(const [label,value] of [["Générations IA",ai.statuses.generated||0],["Réponses outils",ai.statuses.tool_result||0],["Réponses indisponibles",ai.statuses.unavailable||0],["P95 génération (ms)",ai.p95_ms],["Moteur occupé",ai.statuses.busy||0],["P95 CPU (ms)",ai.cpu_p95_ms]])root.append(dashboardCard(label,value,"Fenêtre de 100 réponses observées ; CPU du processus, pas de mesure en kWh."));}
    const energy=document.createElement("details"),energyTitle=document.createElement("summary");energyTitle.textContent=T("ⓘ Green AI · estimation paramétrable");energy.append(energyTitle);
    const explanation=document.createElement("p");explanation.textContent="Hypothèses utilisateur : puissance moyenne attribuée à une seconde CPU, PUE et tarif électrique. Ce n’est ni une mesure physique, ni une facture réelle de l’hébergement cloud.";energy.append(explanation);
    const controls=document.createElement("div");controls.className="inventory-item-controls energy-hypotheses";const inputs=[];
    for(const [label,min,max,step] of [["Puissance attribuée (W)",0,10000,.1],["PUE",1,5,.01],["Tarif électrique (€/kWh)",0,100,.001]]){const wrap=document.createElement("label");wrap.textContent=label;const n=document.createElement("input");n.type="number";n.min=String(min);n.max=String(max);n.step=String(step);n.required=true;n.value=existingInputs[inputs.length]??"";wrap.append(n);controls.append(wrap);inputs.push(n);}
    const out=document.createElement("p");out.setAttribute("role","status");out.textContent="Renseignez les trois hypothèses. Temps CPU cumulé : "+(ai?.cpu_total_ms==null?"non mesuré":String(ai.cpu_total_ms)+" ms")+".";
    const calc=document.createElement("button");calc.type="button";calc.textContent=T("Estimer");calc.addEventListener("click",()=>{if(inputs.some(n=>!n.reportValidity())||ai?.cpu_total_ms==null){out.textContent="Mesure CPU et hypothèses nécessaires.";return;}const [w,pue,tariff]=inputs.map(n=>n.valueAsNumber);const kwh=ai.cpu_total_ms*w*pue/3600000000;out.textContent="Estimation CPU uniquement : "+kwh.toPrecision(4)+" kWh · "+(kwh*tariff).toPrecision(4)+" € (hors autres coûts).";});controls.append(calc);energy.append(controls,out);
    root.append(charts,boundary,energy);
    const table=document.createElement("table"),head=table.createTHead().insertRow();
    for(const label of ["Heure","Route","HTTP","Durée"]){const th=document.createElement("th");th.textContent=label;head.append(th);}
    const tbody=table.createTBody();for(const row of [...recent].reverse()){const tr=tbody.insertRow();for(const val of [new Date(row.utc).toLocaleTimeString(uiLocale),row.path,row.status,ms(row.duration_ms)])tr.insertCell().textContent=String(val);}
    const alerts=document.createElement("div");for(const item of r.alerts||[]){const p=document.createElement("p");p.textContent=new Date(item.utc).toLocaleTimeString(uiLocale)+" · "+item.state+" · "+item.rule;alerts.append(p);}
    el("metrics").replaceChildren(root);el("traces").replaceChildren(table,alerts);monitorStatus.textContent="Dernières mesures vérifiées : "+new Date().toLocaleString(uiLocale);
  }catch(error){if(g===generation&&ticket===metricsRequest){if([401,403].includes(error.status)){el("metrics").replaceChildren();el("traces").replaceChildren();monitorStatus.textContent=error.status===401?"Session expirée ou révoquée : reconnectez-vous.":"Ce compte ne dispose pas de ce droit.";}else monitorStatus.textContent=(el("metrics").hasChildNodes()?"Dernières mesures conservées ; actualisation non confirmée. ":"")+error.message;}}
  finally{if(g===generation&&ticket===metricsRequest)metricsBusy=false;}
}
el("monitor").addEventListener("click",()=>showMetrics(generation));
el("monitor-open-fleet").addEventListener("click",()=>navigateWorkspace("equipment-monitor"));
el("monitor-open-data").addEventListener("click",()=>navigateWorkspace("data-panel"));
// Read-only polling, scoped to the visible authorized page; stops on logout or navigation.
setInterval(()=>{if(token&&document.visibilityState==="visible"&&navTrail[navPosition]==="monitor-panel"&&!el("monitor").disabled)showMetrics(generation);},15000);
el("probe").addEventListener("click",async()=>{
  const g=generation;
  try{await request("/readyz");}catch(e){/* failure is recorded server-side */}
  if(g===generation)await showMetrics(g);
});

el("multimodal").addEventListener("click",async()=>{
  const g=generation;
  el("lake-metrics").replaceChildren();el("lake-proof").textContent="";
  el("lake-status").textContent="Lecture en cours";
  try{
    const r=await request("/api/multimodal");
    if(g!==generation)return;
    const rows=[["Objets vérifiés",r.objects],["Série : points",r.modalities.series.samples],["Série : moyenne synthétique",r.modalities.series.mean],["Audio : fréquence (Hz)",r.modalities.audio.sample_rate_hz],["Audio : durée (s)",r.modalities.audio.duration_s],["Capture : dimensions",r.modalities.image.width_px+" × "+r.modalities.image.height_px],["Texte : lignes",r.modalities.text.lines]];
    for(const [label,value] of rows){
      const p=document.createElement("p");p.textContent=label+" : "+value;el("lake-metrics").append(p);
    }
    el("lake-proof").textContent=JSON.stringify({scope:r.scope,source_sha256:r.source_sha256,clinical_status:r.clinical_status,model_inference:r.model_inference},null,2);
    el("lake-status").textContent="Intégrité vérifiée — état machine gris (non évalué)";
  }catch(e){if(g===generation)el("lake-status").textContent="Gris — données indisponibles ou accès refusé";}
});

async function showAccounts(g){
  try{
    const [r,s,registered]=await Promise.all([request("/api/accounts"),request("/api/sessions"),request("/api/registered-accounts")]);if(g!==generation)return;
    const sessionCounts=Object.entries(s.by_role).map(([role,count])=>[roleNames[role],count]);
    const accountCount=[...r.accounts,...registered.accounts];
    const active=accountCount.filter(account=>account.active).length;
    const adminCharts=el("session-metrics");
    adminCharts.replaceChildren(dashboardChart("État des comptes",[["Actifs",active],["Suspendus",accountCount.length-active]],"ring","Annuaire des accès"),
      dashboardChart("Sessions actives par métier",sessionCounts,"bars","État observé à l’actualisation"));
    const sessionEvents={login:"Connexion",logout:"Déconnexion",registration:"Inscription",suspend:"Suspension",reactivate:"Réactivation"};
    const table=document.createElement("table"),head=table.createTHead().insertRow();
    for(const text of ["Date et heure","Métier","Événement"]){ const th=document.createElement("th"); th.scope="col"; th.textContent=text; head.append(th); }
    const sessionBody=table.createTBody();
    for(const event of [...s.events].reverse()){
      const row=sessionBody.insertRow();
      const timestamp=event.timestamp_utc;
      for(const value of [timestamp?new Date(timestamp).toLocaleString(uiLocale):"Heure non enregistrée",roleNames[event.role]||"—",sessionEvents[event.action]||event.action||"—"])row.insertCell().textContent=value;
    }
    el("session-log").replaceChildren(table);
    const root=el("account-list");root.replaceChildren();
    for(const a of r.accounts){
      const row=document.createElement("article");
      const title=document.createElement("strong");title.textContent=roleNames[a.role]||a.role;
      const status=document.createElement("span");status.textContent=a.active?"Actif":"Suspendu";
      const b=document.createElement("button");b.textContent=a.active?"Suspendre":"Réactiver";b.disabled=a.protected;
      b.setAttribute("aria-label",b.textContent+" "+title.textContent);
      b.addEventListener("click",async()=>{
        if(g!==generation)return;b.disabled=true;
        try{await request("/api/accounts",{role:a.role,active:!a.active});if(g!==generation)return;el("account-status").textContent="Modification appliquée côté serveur.";await showAccounts(g);}
        catch(e){if(g===generation){el("account-status").textContent=e.message;b.disabled=false;}}
      });
      row.append(title,status,b);root.append(row);
    }
    const invitedRoot=el("registered-list");invitedRoot.replaceChildren();
    if(!registered.accounts.length)invitedRoot.textContent="Aucun compte invité.";
    for(const a of registered.accounts){
      const row=document.createElement("article"),title=document.createElement("strong"),status=document.createElement("span"),b=document.createElement("button");
      title.textContent=a.account+" · "+roleNames[a.role];status.textContent=a.active?"Actif":"Suspendu";b.textContent=a.active?"Suspendre":"Réactiver";
      b.setAttribute("aria-label",b.textContent+" "+a.account);
      b.addEventListener("click",async()=>{if(g!==generation)return;b.disabled=true;try{await request("/api/registered-accounts",{account:a.account,active:!a.active});if(g===generation)await showAccounts(g);}catch(e){if(g===generation){el("account-status").textContent=e.message;b.disabled=false;}}});
      row.append(title,status,b);invitedRoot.append(row);
    }
  }catch(e){if(g===generation){el("account-list").replaceChildren();el("account-status").textContent=e.message;}}
}
el("account-refresh").addEventListener("click",()=>showAccounts(generation));

el("ai4i").addEventListener("click",async()=>{
 const g=generation;el("ai4i-table").replaceChildren();el("ai4i-proof").textContent="";el("ai4i-metrics").textContent="Lecture vérifiée…";
 try{
  const r=await request("/api/ai4i");if(g!==generation)return;
  el("ai4i-metrics").textContent=r.rows.toLocaleString(uiLocale)+" observations · "+r.failure_labels+" labels de panne · proxy industriel non médical";
  const table=document.createElement("table"),head=document.createElement("tr"),keys=Object.keys(r.statistics);
  for(const name of ["Observation","Type",...keys]){const cell=document.createElement("th");cell.textContent=name;head.append(cell)}table.append(head);
  for(const row of r.samples){const tr=document.createElement("tr");for(const value of [row.record_id,row.type,...keys.map(k=>row.measurements[k])]){const td=document.createElement("td");td.textContent=value;tr.append(td)}table.append(tr)}
  el("ai4i-table").append(table);
  el("ai4i-proof").textContent=JSON.stringify({source:r.source,source_url:r.source_url,attribution:r.attribution,license:r.license,sha256:r.sha256,temporal:r.temporal,statistics:r.statistics},null,2);
 }catch(e){if(g===generation)el("ai4i-metrics").textContent="Gris — source approuvée indisponible ou accès refusé."}
});

el("sources").addEventListener("click",async()=>{
 const g=generation,root=el("sources-table");root.replaceChildren();
 try{const r=await request("/api/sources");if(g!==generation)return;
  const groups=[["integrated","Données et médias intégrés"],["evidence","Rapports et résultats documentaires"],["reference","Bibliothèque de références externes"]];
  for(const [key,label] of groups){
   const section=document.createElement("section"),title=document.createElement("h3");title.textContent=label;section.append(title);
   if(key==="reference"){const note=document.createElement("p");note.className="muted";note.textContent="Références conservées pour la recherche et la provenance ; elles ne sont pas présentées comme des données disponibles dans le logiciel.";section.append(note);}
   for(const s of r.sources.filter(row=>(row.catalog_group||"reference")===key)){const row=document.createElement("article"),h=document.createElement("h4"),p=document.createElement("p");h.textContent=s.name+" · "+s.modality;p.textContent=s.status+" — "+s.volume+" — "+s.rights;row.append(h,p);if(s.url){const a=document.createElement("a");a.href=s.url;a.target="_blank";a.rel="noopener noreferrer";a.textContent="Consulter la source";row.append(a)}section.append(row);}
   root.append(section);
  }
 }catch(e){if(g===generation)root.textContent="Catalogue indisponible ou accès refusé."}
});

for(const [role,label] of Object.entries(roleNames)){if(["it_admin","supplier"].includes(role))continue;const o=document.createElement("option");o.value=role;o.textContent=label;el("invite-role").append(o);}
el("create-invite").addEventListener("click",async()=>{
 const g=generation;el("invite-code").value="";el("invite-output").hidden=true;el("invite-status").textContent="";
 try{const r=await request("/api/invitations",{role:el("invite-role").value});if(g!==generation)return;el("invite-code").value=r.invitation;el("invite-output").hidden=false;el("invite-status").textContent="Invitation créée pour "+roleNames[r.role]+".";}catch(e){if(g===generation)el("invite-status").textContent=e.message;}
});
el("clear-invite").addEventListener("click",()=>{el("invite-code").value="";el("invite-output").hidden=true;});
el("register").addEventListener("click",async()=>{
 const g=generation,invitation=el("invitation").value.trim(),username=el("register-username").value.trim(),password=el("register-password").value;if(password!==el("register-confirm-password").value){el("registration-status").textContent="Les deux mots de passe doivent correspondre.";return;}el("register-password").value="";el("register-confirm-password").value="";el("invitation").value="";el("new-credential").value="";el("credential-panel").hidden=true;el("registration-status").textContent="Création en cours…";el("register").disabled=true;
 try{const r=await request("/api/register",username||password?{invitation,username,password}:{invitation},"");if(g!==generation)return;if(r.username){el("username").value=r.username;el("registration-status").textContent="Compte "+r.username+" créé · "+roleNames[r.role]+". Connectez-vous avec votre mot de passe.";showAuthMode("login",{keepStatus:true});el("status").textContent=el("registration-status").textContent;el("password").focus();}else{el("new-credential").value=r.bootstrap_token;el("credential-panel").hidden=false;el("registration-status").textContent="Compte "+r.account+" créé · "+roleNames[r.role]+". Conservez le jeton localement.";}}catch(e){if(g===generation)el("registration-status").textContent=e.message;}finally{el("register").disabled=false;}
});
el("use-credential").addEventListener("click",()=>{el("token").value=el("new-credential").value;el("new-credential").value="";el("credential-panel").hidden=true;el("legacy-login").open=true;el("token").focus();});
el("clear-credential").addEventListener("click",()=>{el("new-credential").value="";el("credential-panel").hidden=true;});

el("real-audio").addEventListener("click",async()=>{
 const g=generation;clearAudio();const root=el("audio-list");root.textContent="Vérification des fichiers…";
 try{
  const r=await request("/api/audio");if(g!==generation)return;
  root.replaceChildren();
  for(const s of r.samples){
   const item=document.createElement("article"),h=document.createElement("h3"),p=document.createElement("p"),player=document.createElement("audio"),details=document.createElement("details"),summary=document.createElement("summary"),proof=document.createElement("pre");
   h.textContent=s.condition==="normal"?"Normal — label source":"Anormal — label source";
   p.textContent=s.duration_seconds+" s · "+s.sample_rate+" Hz · RMS "+s.rms.toFixed(6);
   const bytes=Uint8Array.from(atob(s.base64),c=>c.charCodeAt(0));
   player.controls=true;player.preload="metadata";const gain=audiblePlayer(player,bytes,audioUrls);
   summary.textContent="Provenance";proof.textContent=JSON.stringify({sha256:s.sha256,source:s.original,scope:r.scope},null,2);details.append(summary,proof);item.append(h,p,gain,player,details);root.append(item);
  }
  const p=document.createElement("p");p.textContent=r.authors+" · "+r.license+" · "+r.changes+" · Deux extraits ne valident pas un détecteur.";root.append(p);
  for(const [label,url] of [["Source MIMII",r.source_url],["Sous-ensemble audio",r.derived_source],["Licence",r.license_url]]){const a=document.createElement("a");a.textContent=label;a.href=url;a.target="_blank";a.rel="noopener noreferrer";root.append(a,document.createTextNode(" · "));}
 }catch(e){if(g===generation){clearAudio();root.textContent="Gris — enregistrements indisponibles ou non autorisés.";}}
});

let videoUrl=null;
function clearVideo(){
 const p=el("av-player");p.pause();p.removeAttribute("src");p.load();p.hidden=true;
 if(videoUrl){URL.revokeObjectURL(videoUrl);videoUrl=null}
 el("av-file").value="";for(const id of ["av-brand","av-model","av-observation"])el(id).value="";
 el("av-status").textContent="Aucun média sélectionné.";
}
el("av-file").addEventListener("change",()=>{
 const file=el("av-file").files[0],p=el("av-player");
 if(videoUrl){p.pause();p.removeAttribute("src");URL.revokeObjectURL(videoUrl);videoUrl=null}p.hidden=true;
 if(!token||el("data-panel").hidden||!file)return;
 if(!["video/mp4","video/webm","video/ogg"].includes(file.type)||file.size>50*1024*1024){el("av-status").textContent="Format ou taille non autorisés (50 Mo maximum).";return;}
 videoUrl=URL.createObjectURL(file);p.src=videoUrl;p.hidden=false;el("av-status").textContent="Lecture locale — contenu non certifié.";
});
el("av-player").addEventListener("loadedmetadata",()=>{const p=el("av-player");el("av-status").textContent="Durée : "+p.duration.toFixed(1)+" s · "+p.videoWidth+" × "+p.videoHeight+" px · piste audio originale si présente.";});
el("av-player").addEventListener("error",()=>{el("av-status").textContent="Vidéo illisible dans ce navigateur.";});
el("av-clear").addEventListener("click",clearVideo);
window.addEventListener("pagehide",clearVideo);

for(const [role,label] of Object.entries(roleNames)){if(["it_admin","supplier"].includes(role))continue;const option=document.createElement("option");option.value=role;option.textContent=label;el("requested-role").append(option);}
el("request-account").addEventListener("click",async()=>{const g=generation;const password=el("register-password").value;if(password!==el("register-confirm-password").value){el("registration-status").textContent="Les deux mots de passe doivent correspondre.";return;}el("register-password").value="";el("register-confirm-password").value="";try{const result=await request("/api/account-requests",{username:el("register-username").value.trim().toLowerCase(),password,requested_role:el("requested-role").value,...(el("register-first").value.trim()&&el("register-last").value.trim()?{first_name:el("register-first").value.trim(),last_name:el("register-last").value.trim()}:{})},"");if(g===generation)el("registration-status").textContent="Demande reçue. Connexion possible après validation administrative. "+(result.persistence==="cloud_postgresql"?"Demande conservée dans le cloud.":"Demande temporaire : perdue au redémarrage.");}catch(e){if(g===generation)el("registration-status").textContent=e.message;}});
async function showAccountRequests(){const g=generation;try{const result=await request("/api/account-requests");if(g!==generation)return;el("account-requests").replaceChildren();for(const item of result.requests){const row=document.createElement("article"),label=document.createElement("p");label.textContent=item.username+" · rôle demandé : "+roleNames[item.requested_role];row.append(label);for(const [approve,text] of [[true,"Approuver"],[false,"Refuser"]]){const button=document.createElement("button");button.textContent=text;button.addEventListener("click",async()=>{try{await request("/api/account-decisions",{request_id:item.id,approve});if(g===generation){await showAccountRequests();await showAccounts(g);}}catch(e){if(g===generation)el("account-status").textContent=e.message;}});row.append(button);}el("account-requests").append(row);}if(!result.requests.length)el("account-requests").textContent="Aucune demande en attente.";}catch(e){if(g===generation)el("account-status").textContent=e.message;}}
el("requests-refresh").addEventListener("click",showAccountRequests);

// UX-02: session lifetime, expiry warning and clearer sign-in feedback.
// The bearer token stays in memory only (never in web storage); the server
// stays the authority on expiry (401 authentication_required ends the session).
var sessionDeadline=0,sessionTicker=null,sessionWarning=null,sessionRenewing=false;
const SESSION_WARN_MS=120000;
function startSessionClock(expiresIn){
  stopSessionClock();hideLoginAlert();
  if(!Number.isFinite(expiresIn)||expiresIn<=0)return;
  sessionDeadline=Date.now()+expiresIn*1000;
  sessionTicker=setInterval(sessionTick,1000);
}
function stopSessionClock(){
  if(sessionTicker)clearInterval(sessionTicker);
  sessionTicker=null;sessionDeadline=0;sessionWarning?.remove();sessionWarning=null;
}
function formatRemaining(ms){const s=Math.max(0,Math.ceil(ms/1000));return Math.floor(s/60)+":"+String(s%60).padStart(2,"0");}
function sessionTick(){
  if(!token||!sessionDeadline)return;
  const left=sessionDeadline-Date.now();
  if(left<=0){sessionExpired(token);return;}
  if(left>SESSION_WARN_MS){sessionWarning?.remove();sessionWarning=null;return;}
  if(!sessionWarning)showSessionWarning();
  sessionWarning.querySelector(".session-countdown").textContent=formatRemaining(left);
}
function showSessionWarning(){
  const box=document.createElement("div");box.id="session-expiry";box.className="session-expiry";
  box.setAttribute("role","region");box.setAttribute("aria-label",L("Expiration de la session","Session expiry"));
  const text=document.createElement("p");text.setAttribute("role","alert");
  text.textContent=L("Votre session expire bientôt. Temps restant : ","Your session expires soon. Time left: ");
  const count=document.createElement("span");count.className="session-countdown";text.append(count);
  const stay=document.createElement("button");stay.type="button";stay.textContent=L("Rester connecté","Stay signed in");
  const leave=document.createElement("button");leave.type="button";leave.className="secondary";leave.textContent=L("Se déconnecter","Sign out");
  const note=document.createElement("small");note.setAttribute("role","status");
  stay.addEventListener("click",()=>renewSession(note,stay));
  leave.addEventListener("click",()=>el("logout").click());
  box.append(text,stay,leave,note);document.body.append(box);sessionWarning=box;
}
async function renewSession(note,button){
  if(sessionRenewing||!token)return;sessionRenewing=true;if(button)button.disabled=true;
  const session=token;
  try{
    const r=await request("/api/session/renew",{},session);
    if(session!==token)return;
    startSessionClock(r.expires_in);
    el("status").textContent=L("Session prolongée.","Session extended.");
  }catch(e){
    if(note&&session===token)note.textContent=e.code==="session_max_lifetime"?L("Durée maximale de session atteinte : enregistrez votre travail puis reconnectez-vous.","Maximum session length reached: save your work, then sign in again."):e.message;
  }finally{sessionRenewing=false;if(button)button.disabled=false;}
}
function sessionExpired(session){
  if(!token||session!==token)return;
  clearSession();
  showLoginAlert(L("Votre session a expiré. Reconnectez-vous pour continuer : les actions non confirmées n’ont pas été enregistrées.","Your session expired. Sign in again to continue: unconfirmed actions were not saved."),false);
}
function showLoginAlert(message,onPassword){
  let box=el("login-alert");
  if(!box){box=document.createElement("p");box.id="login-alert";box.className="login-alert";box.setAttribute("role","alert");el("login-fields").before(box);}
  box.textContent=message;box.hidden=false;
  const field=onPassword?el("password"):el("username");
  if(onPassword){el("password").setAttribute("aria-invalid","true");el("password").setAttribute("aria-describedby","login-alert");el("password").value="";}
  if(field&&!field.closest("[hidden]"))field.focus();
}
function hideLoginAlert(){const box=el("login-alert");if(box){box.hidden=true;box.textContent="";}el("password").removeAttribute("aria-invalid");el("password").removeAttribute("aria-describedby");}
(function enhancePasswordFields(){
  for(const id of ["password","email-login-password"]){
    const input=el(id);if(!input)continue;
    const wrap=document.createElement("div");wrap.className="password-field";input.before(wrap);wrap.append(input);
    const toggle=document.createElement("button");toggle.type="button";toggle.className="password-toggle";
    toggle.setAttribute("aria-controls",id);toggle.setAttribute("aria-pressed","false");
    const NS="http://www.w3.org/2000/svg",eye=document.createElementNS(NS,"svg");eye.setAttribute("viewBox","0 0 24 24");eye.setAttribute("aria-hidden","true");eye.setAttribute("class","eye-symbol");const eyePath=document.createElementNS(NS,"path");eye.append(eyePath);const eyeText=document.createElement("span");eyeText.className="visually-hidden";toggle.append(eye,eyeText);
    const sync=()=>{const shown=input.type==="text";toggle.setAttribute("aria-pressed",String(shown));eyeText.textContent=shown?L("Masquer","Hide"):L("Afficher","Show");eyePath.setAttribute("d",shown?"M3 3l18 18M10.6 6.1A9.8 9.8 0 0 1 12 6c5 0 9 6 9 6a15 15 0 0 1-2.7 3.2M6.6 7.6C4.3 9.2 3 12 3 12s4 6 9 6c1.6 0 3-.4 4.3-1.1M9.9 9.9a3 3 0 0 0 4.2 4.2":"M3 12s4-6 9-6 9 6 9 6-4 6-9 6-9-6-9-6zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6");toggle.setAttribute("aria-label",(shown?L("Masquer le mot de passe","Hide password"):L("Afficher le mot de passe","Show password")));};
    toggle.addEventListener("click",()=>{input.type=input.type==="password"?"text":"password";sync();input.focus();});
    toggle.addEventListener("rcs-locale",sync);
    wrap.append(toggle);sync();
    const caps=document.createElement("small");caps.className="caps-hint";caps.setAttribute("role","status");wrap.after(caps);
    const check=e=>{caps.textContent=e.getModifierState&&e.getModifierState("CapsLock")?L("Verrouillage majuscules activé.","Caps Lock is on."):"";};
    input.addEventListener("keydown",check);input.addEventListener("keyup",check);input.addEventListener("blur",()=>{caps.textContent="";});
    input.form?.addEventListener("submit",()=>{input.type="password";sync();});
  }
})();

el("crumb-root")?.addEventListener("click",()=>navigateWorkspace("role-dashboard"));
document.addEventListener("rcs:detail",event=>{const node=event.detail?.node;if(node&&!node.offsetParent)return;setDetailCrumb(event.detail?.label||"");});
// Héros public : vidéo muette en boucle de scènes hospitalières. Lecture seulement sans
// préférence « mouvement réduit » ni économiseur de données ; bouton pause toujours disponible.
const heroVideo=el("home-hero-video"),heroToggle=el("home-hero-toggle");let heroUserPaused=false;
function syncHeroLocale(){const heroVideo=document.getElementById("home-hero-video"),heroToggle=document.getElementById("home-hero-toggle");if(!heroVideo)return;const en=uiLocale==="en-US";heroVideo.setAttribute("aria-label",en?"Hospital scenes: ultrasound, auscultation, mammography, operating room":"Scènes hospitalières : échographie, auscultation, mammographie, bloc opératoire");const img=heroVideo.querySelector("img");if(img)img.alt=en?"A doctor performs an ultrasound scan on a patient lying down":"Une médecin réalise une échographie à une patiente allongée";if(!heroToggle)return;const paused=heroVideo.paused;heroToggle.textContent=paused?(en?"▶ Play":"▶ Lecture"):"❚❚ Pause";heroToggle.setAttribute("aria-label",paused?(en?"Play the hospital scenes video":"Lire la vidéo des scènes hospitalières"):(en?"Pause the hospital scenes video":"Mettre en pause la vidéo des scènes hospitalières"));heroToggle.setAttribute("aria-pressed",String(paused));}
if(heroVideo){const calm=window.matchMedia?.("(prefers-reduced-motion: reduce)");const saveData=navigator.connection?.saveData===true;
 const heroApply=()=>{if(calm?.matches||saveData||heroUserPaused)heroVideo.pause();else heroVideo.play()?.catch(()=>{});syncHeroLocale();};
 heroVideo.addEventListener("play",syncHeroLocale);heroVideo.addEventListener("pause",syncHeroLocale);calm?.addEventListener?.("change",heroApply);
 if(heroToggle){heroToggle.hidden=false;heroToggle.addEventListener("click",()=>{if(heroVideo.paused){heroUserPaused=false;heroVideo.play()?.catch(()=>{});}else{heroUserPaused=true;heroVideo.pause();}});}
 heroApply();}
el("home-hero-credits")?.addEventListener("click",e=>{const credits=el("media-credits");if(!credits)return;e.preventDefault();credits.open=true;credits.scrollIntoView({block:"center"});credits.querySelector("summary")?.focus({preventScroll:true});});
function syncPublicLocale(){const en=uiLocale==="en-US";if(el("username"))el("username").placeholder=en?"Your username":"Votre identifiant";if(el("password"))el("password").placeholder=en?"Your password":"Votre mot de passe";if(el("theme-toggle")&&typeof applyTheme==="function"&&document.documentElement.dataset.theme)applyTheme(document.documentElement.dataset.theme);if(typeof syncHeroLocale==="function")syncHeroLocale();const b=el("public-locale");if(!b)return;b.textContent=en?"FR":"EN";b.lang=en?"fr":"en";b.setAttribute("aria-label",en?"FR, passer en français":"EN, switch to English");}
el("public-locale")?.addEventListener("click",()=>{const next=uiLocale==="en-US"?"fr-FR":"en-US";try{localStorage.setItem("rcs-public-locale",next);}catch{}applyLocale(next);if(el("profile-ui-locale"))el("profile-ui-locale").value=next;syncPublicLocale();});
if(!document.body.classList.contains("signed-in")&&readPreference("rcs-public-locale","fr-FR")==="en-US"){applyLocale("en-US");}
syncPublicLocale();
