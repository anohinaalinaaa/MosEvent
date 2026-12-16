from http.server import BaseHTTPRequestHandler,HTTPServer
import json,os
from urllib.parse import unquote
from pathlib import Path
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        data=json.loads(Path(os.getenv('MOCK_DATA','/data/statistics.json')).read_text())
        key=unquote(self.path.removeprefix('/statistics/'))
        result=data.get(key)
        self.send_response(200 if result else 404);self.send_header('Content-Type','application/json');self.end_headers()
        self.wfile.write(json.dumps(result or {'error':'not found'}).encode())
if __name__=='__main__':HTTPServer((os.getenv('MOCK_HOST','0.0.0.0'),int(os.getenv('MOCK_PORT','8090'))),Handler).serve_forever()
