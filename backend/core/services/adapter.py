import json, os
from urllib.request import urlopen
from urllib.parse import quote

class MockWebinarAdapter:
    def __init__(self, base=None):
        self.base=base or os.environ.get('MOCK_API_URL','http://mock-api:8090')

    def fetch(self, external_id):
        with urlopen(self.base+'/statistics/'+quote(external_id,safe=''),timeout=5) as r:
            return json.load(r)

