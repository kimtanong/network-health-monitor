import sqlite3
import unittest
from dashboard import config, initialize, record, history, incidents, render

def sample(n,good):
    return {'timestamp':f'2026-01-01T00:00:{n:02d}+00:00','status':200 if good else 503,'healthy':good,'latency_ms':20.0,'error':None}

class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:'); initialize(self.db)
    def tearDown(self): self.db.close()
    def test_config(self):
        self.assertEqual(config([{'name':'Local','url':'http://127.0.0.1:8000/'}]),{'Local':'http://127.0.0.1:8000/'})
        for url in ('file:///etc/passwd','http://user:pass@example.com','https://example.com/?token=x'):
            with self.assertRaises(ValueError): config([{'name':'Local','url':url}])
    def test_history_retention_and_isolation(self):
        for i in range(4): record(self.db,'A',sample(i,True),2)
        record(self.db,'B',sample(0,False),2)
        self.assertEqual(len(history(self.db,'A')),2)
        self.assertEqual(len(history(self.db,'B')),1)
        self.assertEqual(history(self.db,'A')[0]['timestamp'],sample(2,True)['timestamp'])
    def test_incident_recovery(self):
        groups=incidents([sample(0,True),sample(1,False),sample(2,False),sample(3,True),sample(4,False)])
        self.assertEqual(len(groups),2)
        self.assertEqual(groups[0]['failed_checks'],2)
        self.assertEqual(groups[0]['recovered'],sample(3,True)['timestamp'])
        self.assertIsNone(groups[1]['recovered'])
    def test_escaped_report(self):
        name='<script>alert(1)</script>'
        record(self.db,name,sample(0,True))
        page=render(self.db,[name])
        self.assertNotIn(name,page)
        self.assertIn('&lt;script&gt;',page)
        self.assertIn('100.0%',page)
    def test_empty(self):
        self.assertIn('Unknown',render(self.db,['A']))
