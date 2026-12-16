import json,os,subprocess,sys,time,unittest,socket
from pathlib import Path
from core.services.adapter import MockWebinarAdapter
from core.services.metrics import normalize
class MockHTTPTests(unittest.TestCase):
    def test_fixture_over_http(self):
        root=Path(__file__).resolve().parents[3]
        with socket.socket() as s:
            s.bind(('127.0.0.1',0));port=s.getsockname()[1]
        proc=subprocess.Popen([sys.executable,str(root/'mock_api/server.py')],env={**os.environ,'MOCK_HOST':'127.0.0.1','MOCK_PORT':str(port),'MOCK_DATA':str(root/'mock_api/statistics.json')},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            for _ in range(50):
                try:
                    payload=MockWebinarAdapter(f'http://127.0.0.1:{port}').fetch('demo-webinar')
                    break
                except OSError:time.sleep(.05)
            else:self.fail('Mock server unavailable')
            data=normalize(payload,'2026-12-10T09:00:00Z','2026-12-10T10:00:00Z')
            self.assertEqual([data[x]['seconds'] for x in ('employee','employee2','employee3')],[2700,240,3600])
        finally:proc.terminate();proc.wait(timeout=5)
