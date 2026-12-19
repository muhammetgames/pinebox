"""Posts StreamForge updates to Discord. Run by .github/workflows/discord-updates.yml.

Game update: compares catalog.json with the version before this upload and posts once for each game whose
version changed. Lines in the upload's description that start with "- " become the list of what's new.
Launcher release: posts that a new StreamForge is out.
"""
import json
import os
import subprocess
import sys
import urllib.request

SITE = 'https://playstreamforge.com'
hook = os.environ.get('DISCORD_WEBHOOK', '').strip()
if not hook:
    print('No DISCORD_WEBHOOK secret is set, so nothing was posted.')
    sys.exit(0)


LOGO = 'https://raw.githubusercontent.com/muhammetgames/pinebox/main/discord/logo.png'


def post(title, text):
    import datetime
    body = {'username': 'StreamForge', 'avatar_url': LOGO, 'allowed_mentions': {'parse': []},
            'embeds': [{'title': title[:250], 'description': text[:1800], 'color': 0xFF6B2C, 'url': SITE,
                        'thumbnail': {'url': LOGO},
                        'footer': {'text': 'StreamForge updates itself: click Update in the launcher', 'icon_url': LOGO},
                        'timestamp': datetime.datetime.now(datetime.timezone.utc).isoformat()}]}
    req = urllib.request.Request(hook, data=json.dumps(body).encode(),
                                 headers={'Content-Type': 'application/json', 'User-Agent': 'StreamForgeUpdates/1.0'})
    urllib.request.urlopen(req, timeout=20)
    print('Posted:', title)


if os.environ.get('EVENT') == 'release':
    name = os.environ.get('RELEASE_NAME') or ('StreamForge ' + os.environ.get('RELEASE_TAG', '').lstrip('v'))
    post('⬆️ ' + name + ' is out', 'A new version of the launcher. StreamForge downloads it by itself: click **Restart to update** when it shows up.')
    sys.exit(0)

new = json.load(open('catalog.json', encoding='utf-8'))
try:
    old = json.loads(subprocess.run(['git', 'show', 'HEAD~1:catalog.json'], capture_output=True, text=True, check=True).stdout)
except Exception:
    old = {'games': []}
before = {g.get('id'): g.get('version') for g in old.get('games', [])}
message = subprocess.run(['git', 'log', '-1', '--format=%b'], capture_output=True, text=True).stdout
notes = [line.strip()[2:].strip() for line in message.splitlines() if line.strip().startswith(('- ', '* '))]
posted = 0
for g in new.get('games', []):
    if before.get(g.get('id')) == g.get('version'):
        continue
    text = ''.join('• ' + n + '\n' for n in notes)
    text = text or 'A new version is ready.\n'
    post('⬆️ %s %s is out' % (g.get('name', 'A game'), g.get('version', '')), text)
    posted += 1
if not posted:
    print('No game version changed.')
