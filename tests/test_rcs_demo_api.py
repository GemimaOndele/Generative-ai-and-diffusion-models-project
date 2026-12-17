import io
import json
from pathlib import Path
import sys
import unittest
from wsgiref.util import setup_testing_defaults
from wsgiref.validate import validator

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.demo_api import make_app, make_credentials, digest
from rcs.access_policy import Principal, Role

class APITests(unittest.TestCase):
    def setUp(self):
        self.tokens, identities = make_credentials()
        identities[digest("wrong-service")]=Principal("DEMO-OUTSIDE","DEMO",frozenset({"OTHER"}),Role.TECHNICIAN)
        identities[digest("revoked")]=Principal("DEMO-REVOKED","DEMO",frozenset({"RAD"}),Role.TECHNICIAN,False)
        self.app=validator(make_app(identities))
    def call(self,path,role=None,body=None,token=None,**overrides):
        env={}
        setup_testing_defaults(env)
        env.update(PATH_INFO=path,HTTP_HOST="127.0.0.1:8765",REMOTE_ADDR="127.0.0.1")
        if role is not None: token=self.tokens[role.value]
        if token is not None: env["HTTP_AUTHORIZATION"]="Bearer "+token
        if body is not None:
            b=json.dumps(body).encode()
            env.update(REQUEST_METHOD="POST",CONTENT_TYPE="application/json",CONTENT_LENGTH=str(len(b)))
            env["wsgi.input"]=io.BytesIO(b)
        env.update(overrides)
        status=[]
        response=self.app(env,lambda code,headers,exc_info=None:status.append((code,dict(headers))))
        try: payload=b"".join(response)
        finally: response.close()
        code,headers=status[0]
        self.assertEqual(headers["Cache-Control"],"no-store")
        self.assertNotIn("Access-Control-Allow-Origin",headers)
        return int(code.split()[0]),json.loads(payload) if headers["Content-Type"].startswith("application/json") else payload

    def advance(self,role,action,resource="DEMO-INCIDENT"):
        return self.call("/api/advance",role,{"resource_id":resource,"action":action})

    def test_interservice_messages_follow_case_access_and_channel(self):
        code, result = self.call("/api/tickets", Role.CLINICAL, {})
        self.assertEqual(code, 201)
        resource = result["event"]["resource_id"]
        path = f"/api/dossiers/{resource}/messages"
        self.assertEqual(self.call(path, Role.CLINICAL, {"text":"Vérification biomédicale demandée."})[0], 201)
        self.assertEqual(self.call(path, Role.TECHNICIAN)[0], 403)
        self.assertEqual(self.call(path, Role.FINANCE)[0], 403)
        self.assertEqual(self.call(path, Role.ADMIN)[0], 403)
        self.assertEqual(self.advance(Role.OPERATOR, "triage", resource)[0], 200)
        code, discussion = self.call(path, Role.TECHNICIAN)
        self.assertEqual((code, discussion["channel"]), (200, "biomedical"))
        self.assertEqual(discussion["messages"][0]["role"], Role.CLINICAL.value)
        self.assertEqual(self.call(path, Role.TECHNICIAN, {"text":" ", "role":"admin"})[0], 400)
        purchase = "/api/dossiers/DEMO-REPLACEMENT/messages"
        self.assertEqual(self.call(purchase, Role.MANAGER, {"text":"Consigne interne biomédicale"})[0], 201)
        for role, action in ((Role.MANAGER, "propose"), (Role.FINANCE, "financial_approve"), (Role.PROCUREMENT, "request_quote")):
            self.assertEqual(self.advance(role, action, "DEMO-REPLACEMENT")[0], 200)
        code, discussion = self.call(purchase, Role.SUPPLIER)
        self.assertEqual((code, discussion), (200, {"channel": "achats", "messages": []}))
    def test_private_dossier_media(self):
        import base64,io,wave
        buf=io.BytesIO()
        with wave.open(buf,"wb") as w:
            w.setparams((1,2,8000,0,"NONE","not compressed"))
            w.writeframes(b"\x00\x00"*80)
        media={"mime":"audio/wav","base64":base64.b64encode(buf.getvalue()).decode()}
        code,result=self.call("/api/tickets",Role.CLINICAL,{})
        resource=result["event"]["resource_id"]
        path=f"/api/dossiers/{resource}/messages"
        code,result=self.call(path,Role.CLINICAL,{"text":"", "media":media})
        self.assertEqual(code,201)
        msg=result["messages"][0]
        self.assertNotIn("base64",msg["media"])
        url=path+"/"+msg["id"]+"/media"
        self.assertEqual(self.call(url,Role.CLINICAL)[1]["base64"],media["base64"])
        self.assertEqual(self.call(url,Role.TECHNICIAN)[0],403)
        self.assertEqual(self.advance(Role.OPERATOR,"triage",resource)[0],200)
        self.assertEqual(self.call(url,Role.TECHNICIAN)[0],200)
        self.assertEqual(self.call(url,Role.FINANCE)[0],403)
        self.assertEqual(self.call(path,Role.CLINICAL,{"text":"", "media":{"mime":"text/html","base64":media["base64"]}})[0],400)

    def test_named_password_login_and_invitation(self):
        from rcs.demo_api import DEMO_PASSWORD
        self.assertEqual(self.call("/api/login",body={"username":"admin","password":DEMO_PASSWORD})[0],403)
        self.tokens,identities=make_credentials()
        self.app=validator(make_app(identities,demo_password_login=True))
        self.assertEqual(self.call("/api/login",body={"username":"admin","password":"wrong"})[0],401)
        self.assertEqual(self.call("/api/login",body={"username":"admin","password":DEMO_PASSWORD,"role":"operator"})[0],400)
        code, result=self.call("/api/login",body={"username":"admin","password":DEMO_PASSWORD})
        self.assertEqual(code,200)
        admin=result["session_token"]
        self.assertEqual(self.call("/api/me",token=admin)[1]["role"],Role.ADMIN.value)
        code,inv=self.call("/api/invitations",token=admin,body={"role":Role.OPERATOR.value})
        self.assertEqual(code,201)
        code,new=self.call("/api/register",body={"invitation":inv["invitation"],"username":"manip-demo","password":"LocalTest2026!x"})
        self.assertEqual(code,201)
        self.assertNotIn("bootstrap_token",new)
        self.assertEqual(self.call("/api/register",body={"invitation":inv["invitation"],"username":"other-demo","password":"LocalTest2026!x"})[0],403)
        code,opened=self.call("/api/login",body={"username":"manip-demo","password":"LocalTest2026!x"})
        self.assertEqual(code,200)
        session=opened["session_token"]
        self.assertEqual(self.call("/api/me",token=session)[1]["role"],Role.OPERATOR.value)
        self.assertEqual(self.call("/api/registered-accounts",token=admin,body={"account":new["account"],"active":False})[0],200)
        self.assertEqual(self.call("/api/me",token=session)[0],401)
        self.assertEqual(self.call("/api/login",body={"username":"manip-demo","password":"LocalTest2026!x"})[0],401)
        self.assertEqual(self.call("/api/session",token=admin,REQUEST_METHOD="DELETE")[0],200)
        self.assertEqual(self.call("/api/me",token=admin)[0],401)
    def test_own_account_settings_and_session_security(self):
        from rcs.demo_api import DEMO_PASSWORD
        from rcs.profile_preferences import DEFAULT
        self.assertEqual(self.call("/api/profile/account")[0],401)
        self.assertEqual(self.call("/api/profile/account",token="wrong-service")[0],403)
        for role in Role:
            self.assertEqual(self.call("/api/profile/account",role)[1]["role"],role.value)
            self.assertEqual(self.call("/api/profile/preferences",role)[1]["preferences"],DEFAULT)
        chosen=dict(DEFAULT,avatar="◆",theme="dark",alert_volume=45,turn_pause="manual")
        self.assertEqual(self.call("/api/profile/preferences",Role.CLINICAL,chosen)[1]["preferences"],chosen)
        self.assertEqual(self.call("/api/profile/preferences",Role.FINANCE)[1]["preferences"],DEFAULT)
        self.assertEqual(self.call("/api/profile/preferences",Role.CLINICAL,dict(chosen,alert_volume=101))[0],400)
        self.tokens,identities=make_credentials()
        self.app=validator(make_app(identities,demo_password_login=True))
        def login(name,pw):
            code,result=self.call("/api/login",body={"username":name,"password":pw})
            self.assertEqual(code,200)
            return result["session_token"]
        admin=login("admin",DEMO_PASSWORD)
        invite=self.call("/api/invitations",token=admin,body={"role":Role.OPERATOR.value})[1]["invitation"]
        old="LocalTest2026!x"
        new="LocalTest2026!y"
        self.assertEqual(self.call("/api/register",body={"invitation":invite,"username":"account-test","password":old})[0],201)
        first=login("account-test",old)
        second=login("account-test",old)
        own=self.call("/api/profile/account",token=first)[1]
        self.assertEqual(own["active_sessions"],2)
        self.assertTrue(own["password_change_available"])
        self.assertEqual(own["username"],"account-test")
        self.assertEqual(self.call("/api/profile/sessions",token=first,REQUEST_METHOD="DELETE"),(200,{"revoked":1}))
        self.assertEqual(self.call("/api/me",token=second)[0],401)
        self.assertEqual(self.call("/api/me",token=admin)[0],200)
        self.assertEqual(self.call("/api/profile/password",token=admin,body={"current_password":DEMO_PASSWORD,"new_password":new})[0],403)
        self.assertEqual(self.call("/api/profile/password",token=first,body={"current_password":"wrong","new_password":new})[0],403)
        self.assertEqual(self.call("/api/profile/password",token=first,body={"current_password":old,"new_password":new})[0],200)
        self.assertEqual(self.call("/api/me",token=first)[0],401)
        self.assertEqual(self.call("/api/login",body={"username":"account-test","password":old})[0],401)
        self.assertEqual(self.call("/api/profile/account",token=login("account-test",new))[1]["username"],"account-test")

    def test_private_profile_photo(self):
        import base64,struct,zlib
        from rcs.ticket_photo import _SIGNATURE,_chunk
        png=_SIGNATURE+_chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,2,0,0,0))+_chunk(b"tEXt",b"private metadata")+_chunk(b"IDAT",zlib.compress(b"\x00\x11\x22\x33"))+_chunk(b"IEND",b"")
        photo=base64.b64encode(png).decode()
        path="/api/profile/photo"
        self.assertEqual(self.call(path)[0],401)
        self.assertEqual(self.call(path,token="wrong-service")[0],403)
        self.assertEqual(self.call(path,Role.CLINICAL,{"photo":"bad"})[0],400)
        self.assertEqual(self.call(path,Role.CLINICAL,{"photo":photo,"identity":"DEMO-finance"})[0],400)
        code,result=self.call(path,Role.CLINICAL,{"photo":photo})
        self.assertEqual(code,200)
        self.assertNotIn(b"private metadata",base64.b64decode(result["photo"]))
        self.assertEqual(self.call(path,Role.FINANCE)[1]["photo"],None)
        self.assertEqual(self.call(path,Role.CLINICAL)[1]["photo"],result["photo"])
        self.assertEqual(self.call(path,Role.CLINICAL,{"photo":None})[1]["photo"],None)

    def test_notification_center_is_scoped(self):
        path="/api/notifications"
        self.assertEqual(self.call(path)[0],401)
        self.assertEqual(self.call(path,token="wrong-service")[0],403)
        self.assertEqual(self.call(path,Role.ADMIN,{"anything":True})[0],405)
        for role in Role:
            code,result=self.call(path,role)
            self.assertEqual(code,200)
            self.assertEqual(result["scope"],"authorized_demo_snapshot")
            self.assertLessEqual(result["priority"],result["total"])
            if role in {Role.FINANCE,Role.PROCUREMENT,Role.SUPPLIER}:
                self.assertFalse(any(i["kind"]=="replay" for i in result["items"]))
            if role==Role.SUPPLIER:
                self.assertFalse(any(i["kind"]=="stock" for i in result["items"]))
        from rcs.profile_preferences import DEFAULT
        chosen=dict(DEFAULT,ui_locale="en-US",notice_level="silent",notice_filter="priority")
        self.assertEqual(self.call("/api/profile/preferences",Role.CLINICAL,chosen)[1]["preferences"],chosen)
        self.assertEqual(self.call("/api/profile/preferences",Role.FINANCE)[1]["preferences"],DEFAULT)
        self.assertEqual(self.call("/api/profile/preferences",Role.CLINICAL,dict(chosen,notice_level="invalid"))[0],400)
        v5={k:chosen[k] for k in ("avatar","language","speed","theme","alert_volume","turn_pause")}
        self.assertEqual(self.call("/api/profile/preferences",Role.CLINICAL,v5)[1]["preferences"],chosen)

    def test_agent_briefing_and_reward_readiness(self):
        body={"equipment_id":None,"step":None,"question":"Plan de travail","previous":[]}
        for role in Role:
            code,result=self.call("/api/assistant/chat",role,body)
            self.assertEqual(code,200)
            self.assertEqual(result["llm_status"],"tool_result")
            self.assertFalse(result["mutation_executed"])
            self.assertEqual(result["actions"],[])
            self.assertLessEqual(len(result["agent_plan"]),8)
            if role in {Role.FINANCE,Role.PROCUREMENT,Role.SUPPLIER}:
                self.assertFalse(any(s["source"]=="replay" for s in result["agent_plan"]))
            if role==Role.SUPPLIER:
                self.assertFalse(any(s["source"]=="stock" for s in result["agent_plan"]))
        path="/api/assistant/study/readiness"
        self.assertEqual(self.call(path)[0],401)
        self.assertEqual(self.call(path,Role.CLINICAL)[0],403)
        code,progress=self.call(path,Role.ADMIN)
        self.assertEqual(code,200)
        self.assertEqual(progress["total_votes"],0)
        self.assertFalse(progress["ready_for_offline_fit"])
        self.assertEqual(self.call("/api/assistant/study/fit",Role.ADMIN,{"confirm_offline":True})[0],409)
        self.assertEqual(self.call("/api/assistant/study/fit",Role.ADMIN,{"confirm_offline":False})[0],400)
        self.assertEqual(self.call("/api/assistant/study/fit",Role.CLINICAL,{"confirm_offline":True})[0],403)
        premium=self.call("/api/profile/premium",Role.CLINICAL)[1]
        self.assertFalse(premium["live_billing"])
        self.assertFalse(premium["premium_entitlement"])
        self.assertEqual(self.call("/api/profile/premium")[0],401)
        self.assertEqual(self.call("/api/profile/premium",Role.CLINICAL,{"confirm_test":False})[0],400)

    def test_seeded_inventory_dashboard_matches_persisted_transactions(self):
        import tempfile
        from rcs.demo_persistence import SQLiteDemoWorkflow
        from rcs.inventory_demo import seed_demo_inventory

        with tempfile.TemporaryDirectory() as root:
            workflow = SQLiteDemoWorkflow(root)
            seed_demo_inventory(workflow.path.with_name("rcs_inventory_demo.sqlite"))
            self.tokens, identities = make_credentials()
            self.app = validator(make_app(identities, workflow))
            for role in (Role.ADMIN, Role.MANAGER, Role.FINANCE, Role.PROCUREMENT):
                with self.subTest(role=role):
                    code, dashboard = self.call("/api/dashboard", role)
                    self.assertEqual(code, 200)
                    charts = {x["key"]: x for x in dashboard["decision_charts"]}
                    self.assertEqual(dict(charts["stock_orders"]["values"]),
                                     dict.fromkeys(("submitted","approved","ordered","received","rejected"), 1))
                    self.assertEqual(dict(charts["stock_amounts"]["values"]),
                                     {"Approuvées": 16500, "Commandées": 24000, "Réceptionnées": 58000})
                    self.assertEqual(charts["stock_amounts"]["source"], "inventory_demo")
                    self.assertEqual(charts["stock_amounts"]["unit"], "cents")
            for role in (Role.TECHNICIAN, Role.CLINICAL, Role.OPERATOR, Role.MIDWIFE, Role.SUPPLIER):
                code, dashboard = self.call("/api/dashboard", role)
                self.assertEqual(code, 200)
                keys = {x["key"] for x in dashboard["decision_charts"]}
                self.assertNotIn("stock_amounts", keys)
                self.assertNotIn("stock_orders", keys)
            code, inventory = self.call("/api/inventory", Role.PROCUREMENT)
            self.assertEqual(code, 200)
            self.assertEqual(len(inventory["requests"]), 5)
            self.assertEqual(next(i["quantity"] for i in inventory["items"] if i["sku"] == "P-001"), 20)

    def test_inventory_permissions_and_transaction(self):
        path = "/api/inventory"
        self.assertEqual(self.call(path)[0],401)
        self.assertEqual(self.call(path,Role.SUPPLIER)[0],403)
        self.assertEqual(self.call(path,Role.CLINICAL)[0],403)
        before=self.call(path,Role.PROCUREMENT)[1]
        qty=next(i["quantity"] for i in before["items"] if i["sku"]=="P-001")
        cart={"lines":[{"sku":"P-001","quantity":3}]}
        create=path+"/requisitions"
        self.assertEqual(self.call(create,Role.FINANCE,cart)[0],403)
        self.assertEqual(self.call(create,Role.PROCUREMENT,{"lines":[{"sku":"P-001","quantity":3,"unit_cents":1}]})[0],400)
        code, result=self.call(create,Role.PROCUREMENT,cart)
        self.assertEqual(code,201)
        self.assertEqual(result["total_cents"],10500)
        self.assertEqual(result["payment"],"not_connected")
        def act(role,action):
            return self.call(path+"/advance",role,{"id":result["id"],"action":action})
        self.assertEqual(act(Role.PROCUREMENT,"order")[0],400)
        self.assertEqual(act(Role.PROCUREMENT,"approve")[0],403)
        self.assertEqual(act(Role.FINANCE,"approve")[0],200)
        self.assertEqual(act(Role.PROCUREMENT,"order")[0],200)
        self.assertEqual(act(Role.PROCUREMENT,"receive")[0],200)
        self.assertEqual(act(Role.PROCUREMENT,"receive")[0],400)
        after=self.call(path,Role.ADMIN)[1]
        self.assertEqual(next(i["quantity"] for i in after["items"] if i["sku"]=="P-001"),qty+3)
        self.assertEqual(len(after["events"]),4)

    def test_public_vigilance_access(self):
        from unittest.mock import patch
        path="/api/equipment/vigilance/SIM-001"
        self.assertEqual(self.call(path)[0],401)
        with patch("rcs.public_vigilance.vigilance",return_value={"status":"available","counts":[{"label":"Malfunction","count":42}]}) as lookup:
            self.assertEqual(self.call(path,Role.CLINICAL)[0],403)
            self.assertEqual(self.call(path,Role.TECHNICIAN)[0],200)
            lookup.assert_called_once_with("SIM-001")

    def test_agent_search_scope(self):
        path="/api/assistant/search"
        self.assertEqual(self.call(path,body={"query":"scanner"})[0],401)
        self.assertEqual(self.call(path,token="wrong-service",body={"query":"scanner"})[0],403)
        code, result=self.call(path,Role.TECHNICIAN,{"query":"scanner"})
        self.assertEqual(code,200)
        self.assertEqual([x["id"] for x in result["results"]],["SIM-005"])
        self.assertEqual(self.call(path,Role.FINANCE,{"query":"scanner"})[1]["results"],[])
        self.assertEqual(self.call(path,Role.CLINICAL,{"query":"respirateur"})[1]["results"],[])
        self.assertEqual(self.call(path,Role.ADMIN,{"query":" "})[0],400)
        self.assertEqual(self.call(path,Role.ADMIN)[0],405)

    def test_fast_equipment_chat_uses_server_projection(self):
        from unittest.mock import patch
        body={"equipment_id":"SIM-001","step":7,"question":"Quelle est la tendance ?","previous":[]}
        with patch("rcs.demo_api.converse", side_effect=AssertionError("LLM must not run")):
            code, result=self.call("/api/assistant/chat",Role.TECHNICIAN,body)
            self.assertEqual(code,200)
            self.assertEqual(result["llm_status"],"tool_result")
            self.assertEqual(result["next_index"],92.5)
            self.assertIsNone(result["real_failure_probability"])
            self.assertEqual(result["actions"],[])
            self.assertEqual(self.call("/api/assistant/chat",Role.CLINICAL,body)[0],403)
            code, missing=self.call("/api/assistant/chat",Role.TECHNICIAN,dict(body,equipment_id="SIM-005"))
            self.assertEqual(code,200)
            self.assertTrue(missing["abstention"])
            self.assertIsNone(missing["next_index"])

    def test_assistant_identity_is_server_fact_not_generated(self):
        from unittest.mock import patch
        path = "/api/assistant/chat"
        body = {"equipment_id": None, "step": None, "previous": [], "language": "fr"}
        with patch("rcs.demo_api.configured_models", return_value=None), \
             patch("rcs.demo_api.converse", side_effect=AssertionError("LLM must not run")):
            for question in ("Bonjour, comment t'appelles-tu ?", "bonjour comment t’appelles-tu",
                             "Quel est ton nom ?", "Qui es-tu ?"):
                code, result = self.call(path, Role.ADMIN, dict(body, question=question))
                self.assertEqual((code, result["llm_status"]), (200, "tool_result"))
                self.assertEqual(result["scope"], "assistant_identity")
                self.assertIn("je suis RoboCare AI", result["text"])
                self.assertTrue(result["answer_complete"])
                self.assertFalse(result["mutation_executed"])
            code, result = self.call(path, Role.TECHNICIAN,
                                     dict(body, question="Hello, what is your name?", language="en"))
            self.assertEqual((code, result["llm_status"]), (200, "tool_result"))
            self.assertIn("I am RoboCare AI", result["text"])
            self.assertEqual(self.call(path, body=dict(body, question="Qui es-tu ?"))[0], 401)
            self.assertEqual(self.call(path, Role.ADMIN, dict(body, question="Qui es-tu ?", previous=[{}]))[0], 400)
        with patch("rcs.demo_api.converse", return_value={"llm_status": "unavailable"}) as converse:
            self.call(path, Role.ADMIN, dict(body, question="Qui es-tu et quelles sont mes priorités ?"))
            converse.assert_called_once()

    def test_natural_machine_status_bypasses_llm(self):
        from unittest.mock import patch
        path="/api/assistant/chat"
        body={"equipment_id":"SIM-001","step":7,"question":"peux-tu par exemple me donner le quel est l'état de la machine","previous":[],"voice":True}
        with patch("rcs.demo_api.converse",side_effect=AssertionError("LLM must not run")):
            code,result=self.call(path,Role.TECHNICIAN,body)
            self.assertEqual((code,result["llm_status"]),(200,"tool_result"))
            self.assertIn("SIM-001",result["text"])
            self.assertIn("point de rejeu 8/8",result["text"])
            self.assertEqual(result["actions"],[])
            self.assertEqual(self.call(path,Role.CLINICAL,body)[0],403)
            code,result=self.call(path,Role.TECHNICIAN,dict(body,equipment_id=None,step=None))
            self.assertEqual((code,result["llm_status"]),(200,"tool_result"))
            self.assertIn("De quelle machine",result["text"])
            code,result=self.call(path,Role.TECHNICIAN,dict(body,equipment_id=None,step=None,question="What is the status of SIM-001?",language="en"))
            self.assertEqual(code,200)
            self.assertIn("simulated status",result["text"])
            code,result=self.call(path,Role.CLINICAL,dict(body,equipment_id=None,step=None,question="Quel est l'état de SIM-001 ?"))
            self.assertEqual(code,200)
            self.assertIn("n’est pas disponible",result["text"])
            self.assertNotIn("SIM-001",result["text"])

    def test_project_document_retrieval(self):
        path="/api/assistant/chat"
        body={"equipment_id":None,"step":None,"question":"Quelle architecture de stockage pour le projet ?","previous":[]}
        self.assertEqual(self.call(path,body=body)[0],401)
        code, result=self.call(path,Role.TECHNICIAN,body)
        self.assertEqual(code,200)
        self.assertEqual(result["llm_status"],"tool_result")
        self.assertEqual(result["scope"],"project_documentation_only")
        self.assertIn("PostgreSQL/JSONB",result["text"])
        self.assertEqual(result["sources"][0]["document"],"docs/60_rcs43_multimodal_storage_hosting.md")
        self.assertEqual(result["actions"],[])
        from rcs.assistant_documents import retrieve
        self.assertIsNone(retrieve("Comment réparer un respirateur ?"))
        self.assertIsNone(retrieve("Quelle est la probabilité de panne de SIM-001 ?"))

    def test_agent_stock_summary(self):
        path="/api/assistant/chat"
        body={"equipment_id":None,"step":None,"question":"Quelles pièces manquent ?","previous":[]}
        self.assertEqual(self.call(path,Role.CLINICAL,body)[0],403)
        code, result=self.call(path,Role.PROCUREMENT,body)
        self.assertEqual(code,200)
        self.assertEqual(result["llm_status"],"tool_result")
        self.assertEqual(result["workspace_action"],"open_inventory")
        self.assertIn("P-001: 8 en stock",result["text"])
        self.assertIn("aucun achat exécuté",result["text"])
        self.assertEqual(self.call("/api/inventory",Role.PROCUREMENT)[1]["requests"],[])

    def test_agent_verified_counts(self):
        path = "/api/assistant/chat"
        body = {"equipment_id":None,"step":None,"question":"Combien de machines ?","previous":[]}
        self.assertEqual(self.call(path,body=body)[0],401)
        code, result = self.call(path,Role.TECHNICIAN,body)
        self.assertEqual((code,result["llm_status"]),(200,"tool_result"))
        self.assertIn("8 équipement",result["text"])
        self.assertEqual(result["workspace_action"],"open_fleet")
        code, result = self.call(path,Role.FINANCE,body)
        self.assertEqual((code,result["llm_status"]),(200,"tool_result"))
        self.assertIn("0 équipement",result["text"])
        self.assertNotEqual(result.get("workspace_action"),"open_fleet")

    def test_assistant_feedback_receipt_scope(self):
        from unittest.mock import patch
        response={"llm_status":"generated","llm_model":"test-model","text":"Réponse fictive","actions":[],"llm_latency_ms":123.0,"llm_cpu_ms":50.0}
        body={"equipment_id":None,"step":None,"question":"Bonjour","previous":[]}
        with patch("rcs.demo_api.converse",return_value=response):
            code, result=self.call("/api/assistant/chat",Role.CLINICAL,body)
        self.assertEqual(code,200)
        receipt=result["feedback_receipt"]
        data={"receipt":receipt,"rating":"helpful"}
        path="/api/assistant/feedback"
        self.assertEqual(self.call(path,body=data)[0],401)
        self.assertEqual(self.call(path,Role.FINANCE,data)[0],404)
        self.assertEqual(self.call(path,Role.CLINICAL,dict(data,comment="not allowed"))[0],400)
        self.assertEqual(self.call(path,Role.CLINICAL,data),(201,{"recorded":True,"training_approved":False}))
        self.assertEqual(self.call(path,Role.CLINICAL,data)[0],404)
        self.assertEqual(self.call("/api/dashboard",Role.ADMIN)[1]["assistant_feedback_summary"],
                         {"test-model":{"helpful":1,"unhelpful":0}})
        self.assertNotIn("assistant_feedback_summary",self.call("/api/dashboard",Role.CLINICAL)[1])
        ai=self.call("/api/monitoring",Role.ADMIN)[1]["assistant"]
        self.assertEqual(ai["measured_generations"],1)
        self.assertEqual(ai["p95_ms"],123.0)
        self.assertEqual(ai["cpu_measured_generations"],1)
        self.assertEqual(ai["cpu_p95_ms"],50.0)
        self.assertEqual(ai["cpu_total_ms"],50.0)
        self.assertIsNone(ai["energy_kwh"])
        self.assertEqual(ai["models"],{"test-model":1})
        self.assertNotIn("Réponse fictive",json.dumps(ai))
        self.assertEqual(self.call("/api/monitoring",Role.CLINICAL)[0],403)

    def test_role_dashboards_and_machine_replay(self):
        for role in Role:
            code,d=self.call("/api/dashboard",role)
            self.assertEqual(code,200)
            self.assertEqual(d["role"],role.value)
            self.assertEqual("transversal" in d,role==Role.ADMIN)
            metrics={m["key"]:m for m in d["operational_metrics"]}
            self.assertTrue(all(type(m["value"]) in (int,float) and m["source"] for m in metrics.values()))
            self.assertEqual(len(metrics),len(d["operational_metrics"]))
            charts={x["key"]:x for x in d["decision_charts"]}
            self.assertEqual(len(charts),len(d["decision_charts"]))
            self.assertTrue(all(x["source"] and all(type(v) in (int,float) and v>=0 for _,v in x["values"]) for x in charts.values()))
            if role in {Role.FINANCE,Role.PROCUREMENT,Role.SUPPLIER}:
                self.assertNotIn("fleet_states",charts)
                self.assertIn("quote_coverage",charts)
            else:
                self.assertEqual(len(charts["signal_history"]["values"]),8)
                self.assertEqual(charts["signal_history"]["values"][0][0],"0s")
                self.assertEqual(charts["signal_history"]["values"][-1][0],"14s")
                self.assertEqual(sum(v for _,v in charts["signal_coverage"]["values"]),metrics["expected"]["value"])
            if role==Role.ADMIN:self.assertIn("http_history",charts)
            else:self.assertNotIn("http_history",charts)
            if role==Role.SUPPLIER:self.assertNotIn("stock_amounts",charts)
            if role in {Role.FINANCE,Role.PROCUREMENT,Role.SUPPLIER}:
                self.assertNotIn("replay_p95",metrics)
                self.assertIn("quote_total",metrics)
            else:
                self.assertGreater(metrics["expected"]["value"],0)
                self.assertEqual(metrics["coverage"]["source"],"synthetic_replay")
                self.assertLessEqual(metrics["received"]["value"],metrics["expected"]["value"])
            if role==Role.SUPPLIER:
                self.assertNotIn("stock_units",metrics)
                self.assertNotIn("committed",metrics)
            if role in {Role.ADMIN,Role.MANAGER,Role.TECHNICIAN}:
                self.assertEqual(metrics["mttr"]["value"],2.59)
                self.assertEqual(metrics["availability"]["source"],"maintenance_scenario")
                self.assertEqual(metrics["mimii_accuracy"]["source"],"versioned_research_evidence")
                self.assertEqual(metrics["yvent_accuracy"]["value"],93.33)
            else:
                self.assertNotIn("yvent_accuracy",metrics)
            profile=d["task_profile"]
            self.assertEqual(sum(profile["kinds"].values()),profile["total"])
            self.assertTrue(0 <= profile["actionable"] <= profile["total"])
            if role!=Role.ADMIN:
                self.assertEqual(profile["total"],d["tasks_visible"])
                self.assertEqual(profile["scope"],"account_visible")
            else:
                self.assertEqual(profile["scope"],"distinct_transversal")
                self.assertEqual(profile["total"],sum(d["transversal"]["ticket_states"].values()))
            if role==Role.ADMIN:
                self.assertEqual(len(d["transversal"]["roles"]),9)
                self.assertFalse(d["transversal"]["business_approval"])
            code,r=self.call("/api/equipment/replay/7",role)
            if role in {Role.FINANCE,Role.PROCUREMENT,Role.SUPPLIER}:
                self.assertEqual(code,403)
                continue
            self.assertEqual(code,200)
            self.assertEqual(len(r["devices"]),8 if role in {Role.ADMIN,Role.TECHNICIAN,Role.MANAGER} else 2)
            self.assertIsNone(r["real_sensor_latency_ms"])
            self.assertGreaterEqual(r["server_processing_ms"],0)
            for device in r["devices"]:
                self.assertEqual(len(device["events"]),8)
                self.assertEqual([f["horizon_points"] for f in device["forecast"]],[1,2])
                self.assertTrue(all(f["clinical_failure_probability"] is None for f in device["forecast"]))
                self.assertEqual(device["real_sensor_status"],"ND")
                if device["id"]=="SIM-005":
                    self.assertEqual(device["status"],"gray")
                    self.assertIsNone(device["events"][-1]["simulated_latency_ms"])
                    self.assertIsNone(device["events"][-1]["received_utc"])
        self.assertEqual(self.call("/api/equipment/replay/0")[0],401)
        self.assertEqual(self.call("/api/equipment/replay/0",token="wrong-service")[0],403)
        self.assertEqual(self.call("/api/equipment/replay/8",Role.ADMIN)[0],400)
        self.assertEqual(self.call("/api/equipment/replay/0",Role.ADMIN,body={"role":"finance"})[0],405)
        self.assertEqual(self.advance(Role.ADMIN,"report")[0],403)
    def test_maintenance_assistant_scope_and_abstention(self):
        body={"equipment_id":"SIM-001","step":7,"question":"Quelle est la tendance ?"}
        for role in Role:
            code, result=self.call("/api/assistant",role,body)
            if role in {Role.ADMIN,Role.MANAGER,Role.TECHNICIAN}:
                self.assertEqual(code,200)
                self.assertEqual(result["next_index"],92.5)
                self.assertIsNone(result["real_failure_probability"])
                self.assertEqual(result["actions"],[])
            else:
                self.assertEqual(code,403)
        self.assertEqual(self.call("/api/assistant",body=body)[0],401)
        self.assertEqual(self.call("/api/assistant",Role.TECHNICIAN,dict(body,role="admin"))[0],400)
        self.assertEqual(self.call("/api/assistant",Role.TECHNICIAN,dict(body,step=True))[0],400)
        self.assertEqual(self.call("/api/assistant",Role.TECHNICIAN,dict(body,equipment_id="OTHER"))[0],403)
        for invalid in [dict(body,step=0),dict(body,equipment_id="SIM-005")]:
            code,r=self.call("/api/assistant",Role.TECHNICIAN,invalid)
            self.assertEqual(code,200);self.assertTrue(r["abstention"]);self.assertIsNone(r["next_index"])
        code,r=self.call("/api/assistant",Role.TECHNICIAN,dict(body,question="secret fictif hors scénario"))
        self.assertEqual(code,200);self.assertTrue(r["abstention"]);self.assertNotIn("secret fictif",json.dumps(r))
        self.assertEqual(self.call("/api/assistant",Role.TECHNICIAN)[0],405)

    def test_robo_care_chat_scope_routing_and_unavailable_model(self):
        import io
        from unittest.mock import patch
        from urllib.error import URLError

        chat = {"equipment_id": "SIM-001", "step": 7,
                "question": "Que montre le flux ?", "previous": []}
        env = {"RCS_OLLAMA_ENABLED": "yes", "RCS_OLLAMA_MODEL_A": "model-a", "RCS_OLLAMA_MODEL_B": "model-b"}
        url = "/api/assistant/chat"
        with patch.dict("os.environ", env), patch("rcs.assistant_llm.build_opener") as opener:
            self.assertEqual(self.call(url, body=chat)[0], 401)
            self.assertEqual(self.call(url, Role.FINANCE, chat)[0], 403)
            self.assertEqual(self.call(url, Role.TECHNICIAN, dict(chat, equipment_id="OTHER"))[0], 403)
            self.assertEqual(self.call(url, Role.TECHNICIAN, dict(chat, previous=[{"role":"system"}]))[0], 400)
            self.assertEqual(self.call(url, Role.TECHNICIAN, dict(chat, voice="yes"))[0], 400)
            opener.assert_not_called()
            connection = opener.return_value.open
            connection.side_effect = lambda *a, **k: io.BytesIO(
                b'{"done":true,"message":{"role":"assistant","content":"Le rejeu montre un indice simule."}}')
            code, result = self.call(url, Role.TECHNICIAN, chat)
            self.assertEqual((code, result["llm_route"]), (200, "A"))
            self.assertEqual(result["actions"], [])
            request = connection.call_args.args[0]
            self.assertEqual(request.full_url, "http://127.0.0.1:11434/api/chat")
            self.assertNotIn("tools", json.loads(request.data))
            account_chat = dict(chat, equipment_id=None, step=None)
            code, reply = self.call(url, Role.FINANCE, account_chat)
            self.assertEqual((code, reply["scope"], reply["llm_status"]), (200, "role_navigation", "generated"))
            self.assertEqual(self.call(url, Role.CLINICAL, chat)[0], 403)
            self.assertEqual(self.call(url, Role.CLINICAL, dict(chat, equipment_id="SIM-004"))[0], 200)
            previous = [{"question": chat["question"], "reply": result["text"]}]
            code, result = self.call(url, Role.TECHNICIAN, dict(chat, question="Et ensuite ?", previous=previous))
            self.assertEqual((code, result["llm_route"]), (200, "B"))
            self.assertEqual(json.loads(connection.call_args.args[0].data)["messages"][1]["content"], chat["question"])
            connection.side_effect = URLError("unavailable")
            code, result = self.call(url, Role.TECHNICIAN, chat)
            self.assertEqual((code, result["llm_status"]), (200, "unavailable"))
            self.assertNotIn("text", result)
            self.assertEqual(self.call(url, Role.TECHNICIAN, dict(chat, question="x" * 600))[0], 200)
            self.assertEqual(self.call(url, Role.TECHNICIAN, dict(chat, question="x" * 3001))[0], 400)
        with patch.dict("os.environ", {"RCS_OLLAMA_ENABLED": "no"}), patch("rcs.assistant_llm.build_opener") as opener:
            code, result = self.call(url, Role.TECHNICIAN, chat)
            self.assertEqual((code, result["llm_status"]), (200, "unavailable"))
            opener.assert_not_called()

    def test_ticket_observation_follows_triage_and_is_not_training_data(self):
        body = {"description": "Observation fictive", "log_excerpt": "REPLAY t5 signal absent"}
        code, result = self.call("/api/tickets", Role.CLINICAL, body)
        self.assertEqual(code, 201)
        ticket = result["event"]["resource_id"]
        url = f"/api/tickets/{ticket}/observation"
        self.assertEqual(self.call(url)[0], 401)
        self.assertEqual(self.call(url, Role.TECHNICIAN)[0], 403)
        self.assertEqual(self.call(url, Role.FINANCE)[0], 403)
        code, result = self.call(url, Role.OPERATOR)
        self.assertEqual((code, result), (200, {"observation": body, "training_approved": False}))
        _, admin = self.call("/api/dashboard", Role.ADMIN)
        self.assertNotIn(body["log_excerpt"], json.dumps(admin))
        self.assertEqual(self.call("/api/advance", Role.OPERATOR,
                                   {"resource_id": ticket, "action": "triage"})[0], 200)
        self.assertEqual(self.call(url, Role.TECHNICIAN)[0], 200)
        self.assertEqual(self.call("/api/tickets", Role.CLINICAL, {"log_excerpt":"x" * 2501})[0], 400)

    def test_auth_and_no_role_spoofing(self):
        self.assertEqual(self.call("/api/me")[0],401)
        self.assertEqual(self.call("/api/me",token="revoked")[0],401)
        self.assertEqual(self.call("/api/me",Role.CLINICAL)[1]["role"],"clinical_staff")
        self.assertEqual(self.call("/api/advance",Role.CLINICAL,{"resource_id":"DEMO-INCIDENT","action":"validate","role":"biomedical_manager"})[0],400)
        self.assertEqual(self.advance(Role.CLINICAL,"validate")[0],403)
    def test_session_issue_revoke_and_admin_audit(self):
        self.assertEqual(self.call("/api/session",REQUEST_METHOD="POST")[0],401)
        code, result = self.call("/api/session",Role.FINANCE,REQUEST_METHOD="POST")
        self.assertEqual(code,200)
        token = result["session_token"]
        self.assertEqual(result["expires_in"],1800)
        self.assertEqual(self.call("/api/me",token=token)[1]["role"],Role.FINANCE.value)
        self.assertEqual(self.call("/api/sessions",token=token)[0],403)
        self.assertEqual(self.call("/api/session",token=token,REQUEST_METHOD="POST")[0],403)
        code, audit = self.call("/api/sessions",Role.ADMIN)
        self.assertEqual(code,200)
        self.assertEqual(audit["active_sessions"],1)
        self.assertNotIn(token,json.dumps(audit))
        self.assertEqual(self.call("/api/session",token=token,REQUEST_METHOD="DELETE")[0],200)
        self.assertEqual(self.call("/api/me",token=token)[0],401)
        token = self.call("/api/session",Role.FINANCE,REQUEST_METHOD="POST")[1]["session_token"]
        self.call("/api/accounts",Role.ADMIN,{"role":Role.FINANCE.value,"active":False})
        self.call("/api/accounts",Role.ADMIN,{"role":Role.FINANCE.value,"active":True})
        self.assertEqual(self.call("/api/me",token=token)[0],401)
        self.assertEqual(self.call("/api/sessions",Role.ADMIN)[1]["active_sessions"],0)
    def test_invitation_registration_and_individual_revocation(self):
        for role in Role:
            if role!=Role.ADMIN:
                self.assertEqual(self.call("/api/invitations",role,{"role":Role.OPERATOR.value})[0],403)
        for role in (Role.ADMIN,Role.SUPPLIER):
            self.assertEqual(self.call("/api/invitations",Role.ADMIN,{"role":role.value})[0],403)
        self.assertEqual(self.call("/api/register",body={"invitation":"wrong"})[0],403)
        self.assertEqual(self.call("/api/invitations",Role.ADMIN,{"role":"invalid"})[0],400)
        code, invitation=self.call("/api/invitations",Role.ADMIN,{"role":Role.OPERATOR.value})
        self.assertEqual(code,201)
        self.assertEqual(invitation["expires_in"],600)
        self.assertEqual(self.call("/api/register",body={"invitation":invitation["invitation"],"role":Role.ADMIN.value})[0],400)
        code, registered=self.call("/api/register",body={"invitation":invitation["invitation"]})
        self.assertEqual(code,201)
        self.assertEqual(registered["role"],Role.OPERATOR.value)
        self.assertEqual(self.call("/api/register",body={"invitation":invitation["invitation"]})[0],403)
        account,credential=registered["account"],registered["bootstrap_token"]
        self.assertTrue(account.startswith("DEMO-NEW-"))
        self.assertEqual(self.call("/api/me",token=credential)[1]["role"],Role.OPERATOR.value)
        self.assertEqual(self.call("/api/registered-accounts",token=credential)[0],403)
        self.assertEqual(self.call("/api/advance",token=credential,body={"resource_id":"DEMO-INCIDENT","action":"validate"})[0],403)
        code, opened=self.call("/api/session",token=credential,REQUEST_METHOD="POST")
        self.assertEqual(code,200)
        session=opened["session_token"]
        code, directory=self.call("/api/registered-accounts",Role.ADMIN)
        self.assertEqual(code,200)
        self.assertEqual(directory["accounts"],[{"account":account,"role":Role.OPERATOR.value,"active":True}])
        self.assertNotIn(credential,json.dumps(directory))
        self.assertNotIn(session,json.dumps(self.call("/api/sessions",Role.ADMIN)[1]))
        self.assertEqual(self.call("/api/registered-accounts",Role.ADMIN,{"account":account,"active":False})[0],200)
        self.assertEqual(self.call("/api/me",token=session)[0],401)
        self.assertEqual(self.call("/api/me",token=credential)[0],401)
        self.assertEqual(self.call("/api/me",Role.OPERATOR)[0],200)
        self.assertEqual(self.call("/api/registered-accounts",Role.ADMIN,{"account":account,"active":True})[0],200)
        self.assertEqual(self.call("/api/me",token=session)[0],401)
        self.assertEqual(self.call("/api/me",token=credential)[0],200)
    def test_invitation_expiry_and_origin(self):
        from unittest.mock import patch
        with patch("rcs.demo_api.time.monotonic",return_value=1000):
            code, invitation=self.call("/api/invitations",Role.ADMIN,{"role":Role.CLINICAL.value})
        self.assertEqual(code,201)
        with patch("rcs.demo_api.time.monotonic",return_value=1601):
            self.assertEqual(self.call("/api/register",body={"invitation":invitation["invitation"]})[0],403)
        self.assertEqual(self.call("/api/register",body={"invitation":"x"},HTTP_ORIGIN="https://external.example")[0],403)
    def test_managed_email_requires_verified_subject_and_admin_approval(self):
        from unittest.mock import patch
        self.tokens,identities=make_credentials()
        with patch("rcs.demo_api.ManagedEmailAuth") as provider:
            client=provider.return_value
            client.configured=True
            email="test@example.invalid"
            client.call.return_value={"user":{"id":"subject-test","email":email,"emailVerified":False},"token":"provider-test"}
            self.app=validator(make_app(identities,demo_password_login=True))
            data={"email":email,"password":"test-password-1234","requested_role":Role.CLINICAL.value}
            self.assertEqual(self.call("/api/auth/email/login",body=data)[0],401)
            client.call.return_value["user"]["emailVerified"]=True
            self.assertEqual(self.call("/api/auth/email/login",body={**data,"requested_role":Role.ADMIN.value})[0],403)
            code,pending=self.call("/api/auth/email/login",body=data)
            self.assertEqual(code,202)
            self.assertNotIn("session_token",pending)
            self.assertEqual(self.call("/api/auth/email/login",body=data)[1]["request_reference"],pending["request_reference"])
            decision={"request_id":pending["request_reference"],"approve":True}
            self.assertEqual(self.call("/api/account-decisions",Role.CLINICAL,decision)[0],403)
            self.assertEqual(self.call("/api/account-decisions",Role.ADMIN,decision)[0],200)
            code,login=self.call("/api/auth/email/login",body={**data,"requested_role":Role.ADMIN.value})
            self.assertEqual(code,200)
            self.assertEqual(login["role"],Role.CLINICAL.value)
            self.assertEqual(self.call("/api/accounts",token=login["session_token"])[0],403)
            client.call.return_value={"status":True}
            self.assertEqual(self.call("/api/auth/email/reset",body={"email":email,"otp":"123456","password":"new-password-1234"})[0],200)
            self.assertEqual(self.call("/api/me",token=login["session_token"])[0],401)

    def test_public_research_requires_explicit_consent(self):
        from unittest.mock import patch
        with patch("rcs.public_research.search",return_value={"source":"Crossref","results":[]}) as search:
            body={"query":"ventilator predictive maintenance","confirm_public":True}
            self.assertEqual(self.call("/api/assistant/public-research",body=body)[0],401)
            self.assertEqual(self.call("/api/assistant/public-research",Role.CLINICAL,{**body,"confirm_public":False})[0],400)
            search.assert_not_called()
            self.assertEqual(self.call("/api/assistant/public-research",Role.CLINICAL,body)[0],200)
            search.assert_called_once_with(body["query"])

    def test_account_request_requires_admin_approval(self):
        self.tokens, identities=make_credentials()
        self.app=validator(make_app(identities,demo_password_login=True))
        payload={"username":"request-clinical","password":"unique-request-pass-2026","requested_role":Role.CLINICAL.value}
        self.assertEqual(self.call("/api/account-requests",body=payload)[0],202)
        self.assertEqual(self.call("/api/login",body={"username":payload["username"],"password":payload["password"]})[0],401)
        self.assertEqual(self.call("/api/account-requests",Role.CLINICAL)[0],403)
        code,result=self.call("/api/account-requests",Role.ADMIN)
        self.assertEqual(code,200)
        self.assertNotIn("password",json.dumps(result))
        request_id=result["requests"][0]["id"]
        decision={"request_id":request_id,"approve":True}
        self.assertEqual(self.call("/api/account-decisions",Role.FINANCE,decision)[0],403)
        self.assertEqual(self.call("/api/account-decisions",Role.ADMIN,decision)[0],200)
        code,login=self.call("/api/login",body={"username":payload["username"],"password":payload["password"]})
        self.assertEqual(code,200)
        self.assertEqual(login["role"],Role.CLINICAL.value)
        self.assertEqual(self.call("/api/accounts",token=login["session_token"])[0],403)
        self.assertEqual(self.call("/api/account-decisions",Role.ADMIN,decision)[0],404)
        self.assertEqual(self.call("/api/account-requests",body={**payload,"username":"request-admin","requested_role":Role.ADMIN.value})[0],403)
        self.assertEqual(self.call("/api/account-requests",body={**payload,"role":Role.ADMIN.value})[0],400)

    def test_admin_directory_and_revocation(self):
        self.assertEqual(self.call("/api/accounts")[0],401)
        for role in Role:
            if role != Role.ADMIN:
                self.assertEqual(self.call("/api/accounts",role)[0],403)
                self.assertEqual(self.call("/api/accounts",role,{"role":Role.FINANCE.value,"active":False})[0],403)
        code, result = self.call("/api/accounts",Role.ADMIN)
        self.assertEqual(code,200)
        self.assertEqual(len(result["accounts"]),9)
        self.assertTrue(all(set(a)=={"role","active","protected"} for a in result["accounts"]))
        self.assertEqual(self.call("/api/accounts",Role.ADMIN,{"role":Role.ADMIN.value,"active":False})[0],403)
        self.assertEqual(self.call("/api/accounts",Role.ADMIN,{"role":Role.FINANCE.value,"active":"false"})[0],400)
        self.assertEqual(self.call("/api/accounts",Role.ADMIN,{"role":"invalid","active":False})[0],403)
        self.assertEqual(self.call("/api/accounts",Role.ADMIN,{"role":Role.FINANCE.value,"active":False})[0],200)
        self.assertEqual(self.call("/api/me",Role.FINANCE)[0],401)
        self.assertEqual(self.call("/api/tasks",Role.FINANCE)[0],401)
        self.assertEqual(self.call("/api/accounts",Role.ADMIN,{"role":Role.FINANCE.value,"active":True})[0],200)
        self.assertEqual(self.call("/api/me",Role.FINANCE)[0],200)
        self.assertEqual(self.call("/api/accounts",Role.ADMIN,{"role":Role.FINANCE.value,"active":False},HTTP_ORIGIN="https://external.example")[0],403)
    def test_workflow_http_contract(self):
        for role,action in [(Role.CLINICAL,"report"),(Role.TECHNICIAN,"qualify"),(Role.MANAGER,"validate"),(Role.TECHNICIAN,"record")]:
            code,r=self.advance(role,action)
            self.assertEqual(code,200)
            self.assertTrue(r["event"]["trace_id"])
        self.assertEqual(r["event"]["after"],"recorded")
        self.assertEqual(self.advance(Role.TECHNICIAN,"record")[0],403)
    def test_financial_separation(self):
        r="DEMO-REPLACEMENT"
        self.assertEqual(self.advance(Role.FINANCE,"financial_approve",r)[0],403)
        for role,action in [(Role.MANAGER,"propose"),(Role.FINANCE,"financial_approve"),(Role.PROCUREMENT,"request_quote")]:
            self.assertEqual(self.advance(role,action,r)[0],200)
        # UX-01: a quote must carry its amount; the refusal writes nothing.
        self.assertEqual(self.advance(Role.SUPPLIER,"submit",r),(400,{"error":"quote_amount_required"}))
        self.assertEqual(self.call("/api/advance",Role.SUPPLIER,{"resource_id":r,"action":"submit","quote_cents":49950})[0],200)
    def test_eight_documentary_photos_and_provenance(self):
        import hashlib
        from rcs.equipment_monitor import PHOTOS
        expected={f"SIM-{i:03d}" for i in range(1,9)}
        self.assertEqual(set(PHOTOS),expected)
        for ident in sorted(expected):
            with self.subTest(ident=ident):
                code,raw=self.call("/media/"+ident+".jpg")
                self.assertEqual(code,200)
                self.assertEqual(hashlib.sha256(raw).hexdigest(),PHOTOS[ident]["sha256"])
                self.assertTrue(raw.startswith(b"\xff\xd8"))
        code, result=self.call("/api/equipment/replay/7",Role.ADMIN)
        self.assertEqual(code,200)
        self.assertEqual({d["id"] for d in result["devices"] if d["documentary_photo"]},expected)
        for ident in ("SIM-999",):
            self.assertNotEqual(self.call("/media/"+ident+".jpg")[0],200)

    def test_ultrasound_phantom_media(self):
        import hashlib
        path="/media/US-PHANTOM-01.webm"
        code, raw=self.call(path)
        self.assertEqual(code,200)
        self.assertEqual(len(raw),90306)
        self.assertEqual(hashlib.sha256(raw).hexdigest(),"00a0b23a7b71cfc8bdcd87b6ce5c956ca8e713be80c35c62fe39c6646ad98d34")
        self.assertEqual(self.call(path,HTTP_RANGE="bytes=0-31"),(206,raw[:32]))
        self.assertNotEqual(self.call("/media/VENT-RESEARCH-01.webm")[0],200)
        code,result=self.call("/api/equipment/replay/7",Role.ADMIN)
        self.assertEqual(code,200)
        ultrasound=next(d for d in result["devices"] if d["id"]=="SIM-003")
        self.assertEqual(ultrasound["documentary_media"][0]["id"],"US-PHANTOM-01")

    def test_bundled_video_ranges(self):
        path="/media/MRI-PHANTOM-01.webm"
        code, raw=self.call(path)
        self.assertEqual(code,200)
        self.assertEqual(len(raw),263624)
        for header, expected in [("bytes=0-63",raw[:64]),("bytes=100-",raw[100:]),("bytes=-32",raw[-32:]),("bytes=263620-999999",raw[-4:])]:
            with self.subTest(header=header):
                self.assertEqual(self.call(path,HTTP_RANGE=header),(206,expected))
        for header in ("bytes=999999-","bytes=20-10","bytes=-0","bytes=0-3,5-9","invalid"):
            with self.subTest(header=header):
                self.assertEqual(self.call(path,HTTP_RANGE=header),(416,b""))
        self.assertEqual(self.call(path,HTTP_HOST="evil.example",HTTP_RANGE="bytes=0-31")[0],403)

    def test_verified_audio_access(self):
        self.assertEqual(self.call("/api/audio")[0],401)
        self.assertEqual(self.call("/api/audio",Role.SUPPLIER)[0],403)
        self.assertEqual(self.call("/api/audio",Role.TECHNICIAN,{"x":True})[0],405)
        code, result=self.call("/api/audio",Role.TECHNICIAN)
        self.assertEqual(code,200)
        self.assertEqual(result["license"],"CC BY-SA 4.0")
        self.assertEqual({s["condition"] for s in result["samples"]},{"normal","anomaly"})
        from rcs.mimii_snapshot import read_mimii_samples
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"audio.json"
            result["samples"][0]["base64"]="AAAA"
            p.write_text(json.dumps(result))
            with self.assertRaises(ValueError):
                read_mimii_samples(p)
    def test_source_catalog_permissions(self):
        self.assertEqual(self.call("/api/sources")[0],401)
        self.assertEqual(self.call("/api/sources",Role.SUPPLIER)[0],403)
        code, result = self.call("/api/sources",Role.ADMIN)
        self.assertEqual(code,200)
        ids = {s["id"] for s in result["sources"]}
        self.assertTrue({"S04","CAND-IMG","CAND-VIDEO","CAND-LOG","CAND-SEQ","CAND-AUDIO"}.issubset(ids))
        self.assertEqual(self.call("/api/sources",Role.ADMIN,{"anything":True})[0],405)
    def test_ai4i_access_and_unapproved_source(self):
        import tempfile
        self.assertEqual(self.call("/api/ai4i")[0],401)
        self.assertEqual(self.call("/api/ai4i",Role.CLINICAL)[0],403)
        self.assertEqual(self.call("/api/ai4i",Role.TECHNICIAN)[0],503)
        self.assertEqual(self.call("/api/ai4i",Role.TECHNICIAN,{"data":"invalid"})[0],405)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"fake.csv"
            p.write_text("invalid data")
            self.tokens,identities=make_credentials()
            self.app=validator(make_app(identities,ai4i_csv=p))
            self.assertEqual(self.call("/api/ai4i",Role.ADMIN)[0],503)
        self.assertEqual(self.call("/api/ai4i",Role.SUPPLIER)[0],403)
    def test_quality_status_scope(self):
        path="/api/quality/status"
        self.assertEqual(self.call(path)[0],401)
        self.assertEqual(self.call(path,Role.CLINICAL)[0],403)
        self.assertEqual(self.call(path,Role.TECHNICIAN,{"query":"bad"})[0],405)
        code, result=self.call(path,Role.TECHNICIAN)
        self.assertEqual(code,200)
        self.assertEqual(len(result["sources"]),3)
        self.assertTrue(all(x["state"]=="not_connected" for x in result["sources"][:2]))
        self.assertEqual(result["sources"][2]["state"],"verified")
        self.assertEqual(result["sources"][2]["count"],2)
        self.assertEqual(self.call(path,Role.ADMIN)[0],200)
        evidence={r["id"]:r for r in result["research"]}
        self.assertEqual(set(evidence),{"mimii","yvent","respiraworks"})
        self.assertEqual(next(m["value"] for m in evidence["respiraworks"]["metrics"] if m["key"]=="respiraworks_rows"),2035)
        self.assertEqual(next(m["value"] for m in evidence["mimii"]["metrics"] if m["key"]=="mimii_accuracy"),85)
        self.assertEqual(next(m["value"] for m in evidence["yvent"]["metrics"] if m["key"]=="yvent_rows"),11171)
        self.assertFalse(result["live_medical_connected"])
        self.assertFalse(result["training_approved"])

    def test_scope_and_minimal_quality(self):
        self.assertEqual(self.call("/api/tasks",token="wrong-service")[1]["tasks"],[])
        self.assertEqual(self.call("/api/quality",token="wrong-service")[0],403)
        self.assertEqual(self.call("/api/quality",Role.CLINICAL)[0],403)
        self.assertEqual(self.call("/api/quality",Role.ADMIN)[0],200)
        r=self.call("/api/quality",Role.TECHNICIAN)[1]
        self.assertEqual(r["counts"],{"accepted":1,"duplicate":1,"rejected":1})
        self.assertFalse(r["ingested"])
    def test_multimodal_read_only_and_roles(self):
        import tempfile
        from rcs.multimodal_demo import run
        with tempfile.TemporaryDirectory() as td:
            expected = run(td)
            self.app = validator(make_app({digest(self.tokens[r.value]): Principal("DEMO-"+r.value,"DEMO",frozenset({"RAD"}),r) for r in Role}, lake_dir=td))
            self.assertEqual(self.call("/api/multimodal")[0],401)
            for role in Role:
                code, payload = self.call("/api/multimodal",role)
                if role in {Role.TECHNICIAN, Role.MANAGER, Role.ADMIN}:
                    self.assertEqual(code,200)
                    self.assertEqual(payload,expected)
                    self.assertEqual(payload["clinical_status"],"ND")
                    self.assertFalse(payload["model_inference"])
                else:
                    self.assertEqual(code,403)
            self.assertEqual(self.call("/api/multimodal",Role.TECHNICIAN,{"anything":"invalid"})[0],405)
            self.assertEqual(self.call("/api/multimodal",Role.MANAGER,HTTP_ORIGIN="https://external.example")[0],403)

    def test_multimodal_unavailable_and_corruption(self):
        import tempfile
        from rcs.multimodal_demo import run
        self.assertEqual(self.call("/api/multimodal",Role.TECHNICIAN)[0],503)
        tokens, identities = make_credentials()
        self.tokens = tokens
        identities[digest("wrong-service")] = Principal("DEMO-X","DEMO",frozenset({"OTHER"}),Role.MANAGER)
        identities[digest("wrong-org")] = Principal("DEMO-X","OTHER",frozenset({"RAD"}),Role.TECHNICIAN)
        with tempfile.TemporaryDirectory() as td:
            self.app = validator(make_app(identities,lake_dir=td))
            self.assertEqual(self.call("/api/multimodal",Role.MANAGER)[0],503)
            run(td)
            self.assertEqual(self.call("/api/multimodal",token="wrong-service")[0],403)
            self.assertEqual(self.call("/api/multimodal",token="wrong-org")[0],403)
            root = Path(td)
            for path in [next((root/"bronze").iterdir()),next((root/"silver").iterdir()),root/"gold"/"summary.json"]:
                original = path.read_bytes()
                path.write_bytes(b"tampered")
                code,payload = self.call("/api/multimodal",Role.MANAGER)
                self.assertEqual(code,503)
                self.assertEqual(payload,{"error":"snapshot_unavailable","status":"unknown"})
                self.assertEqual(path.read_bytes(),b"tampered")
                path.write_bytes(original)
            self.assertEqual(self.call("/api/multimodal",Role.MANAGER)[0],200)

    def test_host_origin_and_assets(self):
        self.assertEqual(self.call("/",HTTP_HOST="external.example")[0],403)
        self.assertEqual(self.call("/",REMOTE_ADDR="192.0.2.1")[0],403)
        self.assertEqual(self.call("/api/tasks",Role.ADMIN,HTTP_ORIGIN="https://external.example")[0],403)
        self.assertEqual(self.call("/api/me",Role.ADMIN,QUERY_STRING="token=anything")[0],400)
        for path in ("/","/demo.js","/demo.css"):
            self.assertEqual(self.call(path)[0],200)
    def test_no_machine_control_or_purchase(self):
        for role in Role:
            self.assertEqual(self.advance(role,"operate_machine")[0],403)
            self.assertEqual(self.advance(role,"automatic_purchase","DEMO-REPLACEMENT")[0],403)
class LoopbackSmokeTests(unittest.TestCase):
    def test_real_http_round_trip(self):
        import http.client
        import threading
        from wsgiref.simple_server import make_server
        from rcs.demo_api import QuietHandler
        tokens, identities = make_credentials()
        import tempfile
        from rcs.multimodal_demo import run
        lake = tempfile.TemporaryDirectory()
        self.addCleanup(lake.cleanup)
        expected = run(lake.name)
        with make_server("127.0.0.1", 0, make_app(identities,lake_dir=lake.name), handler_class=QuietHandler) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            try:
                def call(method, path, role=None, payload=None):
                    headers = {"Host":"127.0.0.1:8765"}
                    if role is not None:
                        headers["Authorization"] = "Bearer " + tokens[role.value]
                    if payload is not None:
                        headers["Content-Type"] = "application/json"
                        payload = json.dumps(payload)
                    connection.request(method, path, body=payload, headers=headers)
                    response = connection.getresponse()
                    return response.status, response.read()
                self.assertEqual(call("GET", "/")[0], 200)
                self.assertEqual(call("GET", "/api/tasks")[0], 401)
                self.assertEqual(call("GET", "/api/me", Role.OPERATOR)[0], 200)
                code,body = call("GET","/api/multimodal",Role.TECHNICIAN)
                self.assertEqual(code,200)
                self.assertEqual(json.loads(body),expected)
                self.assertEqual(call("GET","/api/multimodal",Role.OPERATOR)[0],403)
                for role, action in [(Role.OPERATOR,"report"),(Role.TECHNICIAN,"qualify"),(Role.MANAGER,"validate"),(Role.TECHNICIAN,"record")]:
                    code, body = call("POST","/api/advance",role,{"resource_id":"DEMO-INCIDENT","action":action})
                    self.assertEqual(code,200)
                    self.assertTrue(json.loads(body)["event"]["trace_id"])
                self.assertEqual(json.loads(body)["event"]["after"],"recorded")
                self.assertEqual(call("POST","/api/advance",Role.TECHNICIAN,{"resource_id":"DEMO-INCIDENT","action":"record"})[0],403)
            finally:
                connection.close()
                server.shutdown()
                thread.join(timeout=5)

if __name__=="__main__":
    unittest.main()
