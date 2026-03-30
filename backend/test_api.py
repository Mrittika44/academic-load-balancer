import requests, json, sys

BASE = 'http://localhost:5000/api'

# Try login with multiple possible test accounts
for creds in [('testuser','test123'), ('testuser2','test123')]:
    r = requests.post(f'{BASE}/auth/login', json={'username': creds[0], 'password': creds[1]})
    if r.status_code == 200 and r.json().get('token'):
        token = r.json()['token']
        print(f'Logged in as {creds[0]}')
        break
else:
    print('No valid login found, trying register')
    r = requests.post(f'{BASE}/auth/register', json={'username':'debuguser','password':'debug123'})
    r = requests.post(f'{BASE}/auth/login', json={'username':'debuguser','password':'debug123'})
    token = r.json().get('token')
    print('Registered & logged in:', token[:20] if token else 'FAILED')

h = {'x-access-token': token}

# Get subjects
r2 = requests.get(f'{BASE}/subjects/', headers=h)
print('Status:', r2.status_code)
data = r2.json()
subjects = data.get('subjects', [])
print(f'Found {len(subjects)} subjects')
for s in subjects:
    print(f'  ID={s["id"]} title={s["title"]}')
    print(f'  credits={s["credits"]} units={s["units"]} type={s["subject_type"]} diff={s["difficulty"]}')
    print(f'  total_topics={s["total_topics"]} completed_topics={s["completed_topics"]} current_idx={s["current_topic_index"]}')
    print(f'  topics[:3]={s["topics"][:3]}')
    print()
