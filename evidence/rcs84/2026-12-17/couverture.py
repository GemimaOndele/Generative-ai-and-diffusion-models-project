"""Depuis ac98776, lancer avec PYTHONPATH=src:tests sous Python 3.12."""
import json
from unittest.mock import patch
from test_rcs_demo_api import APITests, Role
from rcs import equipment_monitor as monitor
from rcs.maintenance_assistant import QUESTIONS

def run():
    api = APITests()
    api.setUp()
    rows = []
    states = ('green','orange','red','gray','gray','red','orange','green')
    values = (39,40,75,None,None,100,74,0)
    devices = tuple((*d[:3],values) for d in monitor.DEVICES)
    with patch.object(monitor,'DEVICES',devices):
        for ident,family,_,_ in devices:
            for i,expected in enumerate(states):
                results=[]
                for q in QUESTIONS[:3]:
                    code,data=api.call('/api/assistant',Role.TECHNICIAN,dict(equipment_id=ident,step=i,question=q),QUERY_STRING='')
                    api.assertEqual(code,200)
                    api.assertEqual(data['actions'],[])
                    api.assertIsNone(data['real_failure_probability'])
                    results.append(data)
                api.assertIn(expected,results[0]['text'])
                api.assertEqual(results[1]['abstention'],i not in (2,7))
                if expected=='gray':
                    api.assertIsNone(results[1]['next_index'])
                    api.assertIn('ne pas conclure',results[2]['text'])
                if expected=='red':
                    api.assertIn('validation du responsable',results[2]['text'])
                rows.append(dict(device=ident,family=family,step=i,value=values[i],state=expected,abstain=results[1]['abstention']))
    api.assertEqual(len(rows),64)
    print(json.dumps(dict(commit="ac98776",scope="synthetic_boundary_test_only",checks_http=192,rows=rows),ensure_ascii=False,indent=2))
if __name__=='__main__':
    run()
