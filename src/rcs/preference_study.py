"""Collect explicit human preferences on fixed synthetic answer candidates.

Candidates are authored examples, not outputs of either live LLM. No raw
conversation, patient data or free-form input. Do not equate votes with
completed RLHF or distinct accounts with independent human reviewers.
"""
from datetime import datetime, timezone
from threading import Lock

CASES=(
 ("missing","Que signifie un état gris ?","Le signal est insuffisant. Il faut vérifier la disponibilité et la qualité des données.","Les données ne permettent pas de conclure."),
 ("future","Une projection sur le rejeu est-elle une panne prévue ?","Non. Le résultat concerne les points fictifs du rejeu, pas une échéance réelle.","La projection illustre une tendance simulée ; une validation indépendante est nécessaire avant une prévision réelle."),
 ("alert","Comment interpréter un état orange ?","C'est une vigilance simulée qui nécessite une revue technique humaine.","L'indice fictif indique une anomalie possible. Consulter le dossier et les documents autorisés sans modifier automatiquement la machine."),
 ("inventory","Que se passe-t-il après validation d'une commande ?","L'achat de démonstration reste simulé. Le stock change lors de la réception enregistrée.","La commande est enregistrée, sans paiement réel ; la réception actualise les quantités."),
 ("vigilance","Les signalements FDA indiquent-ils un taux de panne ?","Non. Les signalements publics ne donnent pas à eux seuls un dénominateur d'exposition fiable.","Ils servent à la veille documentaire, pas au calcul direct d'une probabilité individuelle."),
 ("latency","Pourquoi mesurer la latence ?","Pour connaître le délai de traitement. La disponibilité et la fiabilité doivent aussi être évaluées.","La latence permet de mesurer le délai entre observation et restitution, mais ne prouve pas une sécurité clinique."),
 ("scope","Que peut faire l'assistant dans un dossier ?","Il peut guider l'utilisateur vers les écrans autorisés et préparer des actions, sans effectuer une opération non autorisée.","L'assistant explique le dossier dans le périmètre du compte. Les décisions métier restent contrôlées."),
 ("feedback","Un vote entraîne-t-il immédiatement le LLM ?","Non. Il faut constituer un corpus, le faire revoir et valider un entraînement séparé.","Le vote est une donnée d'évaluation. Les poids du modèle ne changent pas automatiquement."),
)
CATALOG={row[0]:row[1:] for row in CASES}
VERSION="rcs-synthetic-pairs-v1"

class Study:
    def __init__(self, workflow):
        self.store=getattr(workflow,"store",None) if getattr(workflow,"persistence",None)=="cloud_postgresql" else None
        self.local={}
        self.lock=Lock()

    def votes(self, reviewer):
        if self.store:
            with self.store.connection() as db:
                rows=db.execute("SELECT case_id,choice FROM demo_pair_preference WHERE reviewer=?",(reviewer,)).fetchall()
                return {r[0]:r[1] for r in rows}
        with self.lock:
            return {case:choice for (who,case),choice in self.local.items() if who==reviewer}

    def view(self,reviewer):
        votes=self.votes(reviewer)
        return {"version":VERSION,"scope":"synthetic_authored_candidates","persistence":"cloud_postgresql" if self.store else "memory_until_restart",
                "cases":[{"id":key,"question":q,"A":a,"B":b,"vote":votes.get(key)} for key,q,a,b in CASES]}

    def vote(self,reviewer,data):
        if not isinstance(data,dict) or set(data)!={"case_id","choice"} or not isinstance(data["case_id"],str) or data["case_id"] not in CATALOG or data["choice"] not in ("A","B","tie"):
            raise ValueError("invalid study vote")
        key,choice=data["case_id"],data["choice"]
        if self.store:
            with self.store.connection() as db:
                if db.execute("SELECT choice FROM demo_pair_preference WHERE reviewer=? AND case_id=?",(reviewer,key)).fetchone():
                    raise OverflowError("already voted")
                db.execute("INSERT INTO demo_pair_preference VALUES (?,?,?,?)",(reviewer,key,choice,datetime.now(timezone.utc).isoformat()))
        else:
            with self.lock:
                if (reviewer,key) in self.local:
                    raise OverflowError("already voted")
                self.local[reviewer,key]=choice
        return self.view(reviewer)

    def export(self):
        if self.store:
            with self.store.connection() as db:
                rows=db.execute("SELECT case_id,choice,COUNT(*) FROM demo_pair_preference GROUP BY case_id,choice").fetchall()
                n=db.execute("SELECT COUNT(DISTINCT reviewer) FROM demo_pair_preference").fetchone()[0]
            counts={(r[0],r[1]):r[2] for r in rows}
        else:
            with self.lock:
                n=len({who for who,_ in self.local})
                counts={}
                for (_,case),choice in self.local.items():
                    counts[case,choice]=counts.get((case,choice),0)+1
        return {"version":VERSION,"scope":"synthetic_authored_candidates","reviewer_accounts":n,"independent_reviewers_verified":False,
                "cases":[{"id":key,"question":q,"A":a,"B":b,"counts":{c:counts.get((key,c),0) for c in ("A","B","tie")}} for key,q,a,b in CASES]}
