import requests, json, sys

BASE = 'http://localhost:5000/api'

def get_token():
    for creds in [('testuser','test123'), ('testuser2','test123'), ('debuguser','debug123')]:
        r = requests.post(f'{BASE}/auth/login', json={'username': creds[0], 'password': creds[1]})
        if r.status_code == 200:
            return r.json().get('token')
    return None

token = get_token()
if not token:
    print('Failed to login')
    sys.exit(1)

h = {'x-access-token': token}

# Get subjects
r = requests.get(f'{BASE}/subjects/', headers=h)
subjects = r.json().get('subjects', [])
print(f'Subjects count: {len(subjects)}')

for s in subjects:
    print(f'Attempting to delete subject {s["id"]}: {s["title"]}')
    rd = requests.delete(f'{BASE}/subjects/{s["id"]}', headers=h)
    print(f'  Delete status: {rd.status_code} response: {rd.text}')

# Check again
r = requests.get(f'{BASE}/subjects/', headers=h)
print(f'Subjects count after deletion: {len(r.json().get("subjects", []))}')
