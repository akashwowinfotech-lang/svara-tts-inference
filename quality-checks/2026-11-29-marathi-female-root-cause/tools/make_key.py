import sys; sys.path.insert(0, '/home/wowbharat/WOWBHARAT/TTS/upstream-svara')
from pathlib import Path
from api.access import AccessStore
R = Path('/home/wowbharat/WOWBHARAT/TTS/upstream-svara')
s = AccessStore(str(R/'.data/access.sqlite3'), (R/'.secrets/admin.key').read_text().strip())
if sys.argv[1] == 'create':
    k = s.create_key('tmp-marathi-root-cause', ['127.0.0.1/32'], 1, 1, 120, priority=3)
    print(k['id'], k['key'])
else:
    print(s.revoke_key(sys.argv[2]))
