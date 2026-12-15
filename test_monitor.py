import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from monitor import check, summarize

class Handler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        if self.path == '/redirect':
            self.send_response(302)
            self.send_header('Location', '/ok')
        else:
            self.send_response(200 if self.path == '/ok' else 503)
        self.end_headers()
    def log_message(self, *args):
        pass

class MonitorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = 'http://127.0.0.1:' + str(cls.server.server_port)
    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()
    def test_success(self):
        self.assertTrue(check(self.base+'/ok')['healthy'])
    def test_failure(self):
        self.assertEqual(check(self.base+'/fail')['status'], 503)
    def test_no_redirect(self):
        self.assertEqual(check(self.base+'/redirect')['status'], 302)
    def test_invalid_url(self):
        with self.assertRaises(ValueError):
            check('https://user:pass@example.com')
    def test_summary(self):
        self.assertEqual(summarize([{'healthy': True,'latency_ms': 10},
            {'healthy': False,'latency_ms': 90}]), {'checks':2,'success_rate':0.5,'median_success_ms':10.0})
    def test_empty(self):
        self.assertIsNone(summarize([])['success_rate'])

if __name__ == '__main__':
    unittest.main()
