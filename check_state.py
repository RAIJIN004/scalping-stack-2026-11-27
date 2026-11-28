import json
with open('/c/Users/jhonv/AppData/Local/hermes/scripts/square_dir_state.json') as f:
    d = json.load(f)
print('last_direction:', d.get('last_direction'))
print('last_coins:', d.get('last_coins'))
print('history count:', len(d.get('history', [])))
for h in d.get('history', [])[:3]:
    print('  -', h.get('ts'), h.get('dir'), h.get('coins'), 'text_len:', len(h.get('text','')))