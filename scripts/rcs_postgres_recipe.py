"""Integration recipe against a fresh loopback-only CI PostgreSQL instance.

Never point this test at the hosted preview database. It mutates test fixtures.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import unittest
from urllib.parse import urlsplit
from wsgiref.util import setup_testing_defaults

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from rcs.access_policy import Role, Principal
from rcs.demo_api import make_app, make_credentials
from rcs.postgres_demo import PostgresStore, PostgresDemoWorkflow, PostgresInventory

def principal(role):
    return Principal("DEMO-"+role.value,"DEMO",frozenset({"RAD"}),role)

class CloudPersistenceRecipe(unittest.TestCase):
    def test_complete_reopen_and_roles(self):
        dsn=os.environ["RCS_TEST_POSTGRES_URL"]
        if urlsplit(dsn).hostname not in {"127.0.0.1","localhost"}:
            self.fail("recipe requires isolated local PostgreSQL")
        store=PostgresStore(dsn,allow_loopback=True)
        workflow=PostgresDemoWorkflow(store)
        stock=PostgresInventory(store)
        self.assertEqual(workflow.event_count(),0)
        def advance(_):
            try:
                PostgresDemoWorkflow(store).advance(principal(Role.OPERATOR),"DEMO-INCIDENT","report")
                return True
            except PermissionError:
                return False
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(advance,range(2))),[False,True])
        self.assertEqual(PostgresDemoWorkflow(store).event_count(),1)
        ticket=workflow.create_ticket(principal(Role.CLINICAL),b"synthetic-photo",{"note":"synthetic"}).resource_id
        self.assertEqual(PostgresDemoWorkflow(store).ticket_photo(principal(Role.OPERATOR),ticket),b"synthetic-photo")
        with self.assertRaises(PermissionError):
            workflow.ticket_photo(principal(Role.TECHNICIAN),ticket)
        workflow.advance(principal(Role.OPERATOR),ticket,"triage")
        self.assertEqual(PostgresDemoWorkflow(store).ticket_observation(principal(Role.TECHNICIAN),ticket),{"note":"synthetic"})
        workflow.record_assistant_feedback("test-receipt",Role.TECHNICIAN.value,"test-model","helpful","2026-01-01T00:00:00+00:00")
        self.assertEqual(PostgresDemoWorkflow(store).assistant_feedback_summary(),{"test-model":{"helpful":1,"unhelpful":0}})
        with self.assertRaises(PermissionError):
            stock.snapshot(principal(Role.CLINICAL))
        with self.assertRaises(PermissionError):
            stock.submit(principal(Role.FINANCE),[{"sku":"P-001","quantity":3}])
        req=stock.submit(principal(Role.PROCUREMENT),[{"sku":"P-001","quantity":3}])
        self.assertEqual(req["total_cents"],10500)
        with self.assertRaises(ValueError):
            stock.advance(principal(Role.PROCUREMENT),req["id"],"order")
        stock.advance(principal(Role.FINANCE),req["id"],"approve")
        stock.advance(principal(Role.PROCUREMENT),req["id"],"order")
        def receive(_):
            try:
                PostgresInventory(store).advance(principal(Role.PROCUREMENT),req["id"],"receive")
                return True
            except ValueError:
                return False
        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(receive,range(2))),[False,True])
        result=PostgresInventory(store).snapshot(principal(Role.ADMIN))
        self.assertEqual(result["persistence"],"cloud_postgresql")
        self.assertEqual(next(x for x in result["items"] if x["sku"]=="P-001")["quantity"],11)
        self.assertEqual(result["requests"][0]["state"],"received")
        self.assertEqual(len(result["events"]),4)
        # Permission failures must not alter an audit or a price.
        for statement in ["UPDATE demo_event SET role='admin'","DELETE FROM stock_event","UPDATE stock_item SET unit_cents=1"]:
            with self.assertRaises(sqlite3.Error):
                with store.connection() as db:
                    db.execute(statement)
        self.assertEqual(PostgresDemoWorkflow(store).event_count(),3)
        self.assertEqual(PostgresInventory(store).snapshot(principal(Role.ADMIN))["items"],result["items"])
        tokens, identities=make_credentials()
        app=make_app(identities,PostgresDemoWorkflow(store),inventory=PostgresInventory(store))
        def get(path,role=None):
            env={}
            setup_testing_defaults(env)
            env.update(PATH_INFO=path,REQUEST_METHOD="GET",HTTP_HOST="127.0.0.1:8765",REMOTE_ADDR="127.0.0.1")
            if role:
                env["HTTP_AUTHORIZATION"]="Bearer "+tokens[role.value]
            response=[]
            raw=b"".join(app(env,lambda status,headers:response.append(status)))
            return int(response[0].split()[0]),json.loads(raw)
        self.assertEqual(get("/readyz"),(200,{"status":"ready","scope":"workflow_only_not_llm","persistence":"cloud_postgresql"}))
        self.assertEqual(get("/api/inventory")[0],401)
        self.assertEqual(get("/api/inventory",Role.CLINICAL)[0],403)
        self.assertEqual(get("/api/inventory",Role.ADMIN)[1]["persistence"],"cloud_postgresql")
        from rcs.profile_preferences import Preferences, DEFAULT
        prefs=Preferences(workflow)
        self.assertEqual(prefs.get(principal(Role.ADMIN).identity,True)["preferences"],DEFAULT)
        chosen=dict(DEFAULT,avatar="◆",language="en-US",speed=125,theme="dark",alert_volume=65,turn_pause="manual",ui_locale="en-US",notice_level="silent",notice_filter="priority")
        prefs.save(principal(Role.ADMIN).identity,True,chosen)
        self.assertEqual(Preferences(PostgresDemoWorkflow(store)).get(principal(Role.ADMIN).identity,True)["preferences"],chosen)
        self.assertEqual(get("/api/profile/preferences",Role.ADMIN)[1]["preferences"],chosen)
        self.assertEqual(get("/api/profile/preferences",Role.CLINICAL)[1]["preferences"],DEFAULT)
        self.assertEqual(get("/api/profile/preferences")[0],401)
        self.assertEqual(prefs.save(principal(Role.ADMIN).identity,True,{k:chosen[k] for k in ("avatar","language","speed","theme")})["preferences"],chosen)
        with self.assertRaises(ValueError):
            prefs.save(principal(Role.ADMIN).identity,True,dict(chosen,alert_volume=101))
        with self.assertRaises(ValueError):
            prefs.save(principal(Role.ADMIN).identity,True,dict(chosen,speed=999))
        import base64,struct,zlib
        from rcs.ticket_photo import _SIGNATURE,_chunk
        photo=base64.b64encode(_SIGNATURE+_chunk(b"IHDR",struct.pack(">IIBBBBB",1,1,8,2,0,0,0))+_chunk(b"IDAT",zlib.compress(bytes([0,5,10,15])))+_chunk(b"IEND",b"")).decode()
        saved=prefs.save_photo(principal(Role.ADMIN).identity,True,photo)
        self.assertEqual(Preferences(PostgresDemoWorkflow(store)).get_photo(principal(Role.ADMIN).identity,True),saved)
        self.assertIsNone(prefs.get_photo(principal(Role.CLINICAL).identity,True)["photo"])
        self.assertEqual(prefs.get(principal(Role.ADMIN).identity,True)["preferences"],chosen)
        self.assertIsNone(prefs.save_photo(principal(Role.ADMIN).identity,True,None)["photo"])
        from rcs.preference_study import Study
        from rcs_hosted_chat_recipe import request
        study=Study(workflow)
        self.assertEqual(study.export()["reviewer_accounts"],0)
        code, result=request(app,"/api/assistant/study",tokens[Role.CLINICAL.value],{"case_id":"missing","choice":"A"})
        self.assertEqual(code,201)
        self.assertEqual(Study(PostgresDemoWorkflow(store)).votes(principal(Role.CLINICAL).identity),{"missing":"A"})
        self.assertEqual(request(app,"/api/assistant/study",tokens[Role.CLINICAL.value],{"case_id":"missing","choice":"B"})[0],409)
        self.assertEqual(get("/api/assistant/study/export",Role.CLINICAL)[0],403)
        self.assertEqual(get("/api/assistant/study/export",Role.ADMIN)[1]["cases"][0]["counts"],{"A":1,"B":0,"tie":0})
        self.assertNotIn(principal(Role.CLINICAL).identity,json.dumps(get("/api/assistant/study/export",Role.ADMIN)[1]))
        self.assertEqual(Study(workflow).votes(principal(Role.ADMIN).identity),{})
        # Independent recreation of the API, with new bootstrap tokens.
        import secrets
        from rcs.demo_api import DEMO_USERNAMES
        pw={name:secrets.token_urlsafe(36) for name in DEMO_USERNAMES.values()}
        def reopen():
            _,ids=make_credentials()
            return make_app(ids,PostgresDemoWorkflow(store),inventory=PostgresInventory(store),private_preview_passwords=pw)
        private=reopen()
        def login(application,name,password):
            code,result=request(application,"/api/login",None,{"username":name,"password":password})
            self.assertEqual(code,200)
            return result["session_token"]
        admin=login(private,"admin",pw["admin"])
        for role,name in DEMO_USERNAMES.items():
            token=login(private,name,pw[name])
            self.assertEqual(request(private,"/api/me",token)[1]["role"],role)
        new_password=secrets.token_urlsafe(36)
        self.assertEqual(request(private,"/api/account-requests",None,{"username":"ci-reviewer","password":new_password,"requested_role":Role.TECHNICIAN.value})[0],202)
        private=reopen()
        self.assertEqual(request(private,"/api/me",admin)[0],200)
        code,waiting=request(private,"/api/account-requests",admin)
        self.assertEqual(code,200)
        self.assertEqual(waiting["persistence"],"cloud_postgresql")
        self.assertEqual(request(private,"/api/account-decisions",admin,{"request_id":waiting["requests"][0]["id"],"approve":True})[0],200)
        private=reopen()
        user=login(private,"ci-reviewer",new_password)
        self.assertEqual(request(private,"/api/me",user)[1]["role"],Role.TECHNICIAN.value)
        self.assertEqual(request(private,"/api/accounts",user)[0],403)
        self.assertEqual(request(private,"/api/profile/preferences",user,chosen)[1]["persistence"],"cloud_postgresql")
        code,accounts=request(private,"/api/registered-accounts",admin)
        account=accounts["accounts"][0]["account"]
        self.assertEqual(request(private,"/api/registered-accounts",admin,{"account":account,"active":False})[0],200)
        private=reopen()
        self.assertEqual(request(private,"/api/me",user)[0],401)
        self.assertEqual(request(private,"/api/login",None,{"username":"ci-reviewer","password":new_password})[0],401)
        self.assertEqual(request(private,"/api/registered-accounts",admin,{"account":account,"active":True})[0],200)
        user=login(reopen(),"ci-reviewer",new_password)
        self.assertEqual(request(reopen(),"/api/profile/preferences",user)[1]["preferences"],chosen)
        code,inv=request(private,"/api/invitations",admin,{"role":Role.OPERATOR.value})
        self.assertEqual(code,201)
        registration={"invitation":inv["invitation"],"username":"ci-invited","password":secrets.token_urlsafe(36)}
        self.assertEqual(request(reopen(),"/api/register",None,registration)[0],201)
        self.assertIn(request(reopen(),"/api/register",None,registration)[0],(400,403))
        from rcs.identity_state import IdentityState
        identity=IdentityState(store)
        revision,state=identity.load()
        saved=json.dumps(state)
        self.assertNotIn(new_password,saved)
        self.assertNotIn(admin,saved)
        self.assertNotIn(user,saved)
        self.assertNotIn(inv["invitation"],saved)
        identity.save(revision,state)
        with self.assertRaises(sqlite3.Error):
            identity.save(revision,state)
        from rcs.demo_api import digest
        import time
        revision,state=identity.load()
        state["sessions"][digest(user)][1]=time.time()-1
        identity.save(revision,state)
        self.assertEqual(request(reopen(),"/api/me",user)[0],401)




if __name__=="__main__":
    unittest.main(verbosity=2)
