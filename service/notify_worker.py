"""Run as a separate process alongside NextSupport, using its transactional outbox."""
import json
import os
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from server import db


def publish_once():
    token_request = Request(os.environ['NEXTNOTIFY_TOKEN_URL'], data=urlencode(dict(
        grant_type='client_credentials', client_id=os.environ['NEXTNOTIFY_CLIENT_ID'],
        client_secret=os.environ['NEXTNOTIFY_CLIENT_SECRET'])).encode())
    with urlopen(token_request, timeout=10) as response:
        token = json.load(response)['access_token']
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("""SELECT id,payload FROM support_outbox_event
                           WHERE event_type='NEXTNOTIFY_EVENT' AND status='NEW'
                           ORDER BY created_at FOR UPDATE SKIP LOCKED LIMIT 20""")
            for row in cur.fetchall():
                request = Request(os.environ['NEXTNOTIFY_API_URL'].rstrip('/') + '/api/nextnotify/events',
                                  data=json.dumps(row['payload']).encode(),
                                  headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
                with urlopen(request, timeout=10) as response:
                    if response.status != 202:
                        raise RuntimeError('Delivery not accepted')
                cur.execute("UPDATE support_outbox_event SET status='PUBLISHED',published_at=now() WHERE id=%s", (row['id'],))


if __name__ == '__main__':
    if os.getenv('NEXTNOTIFY_ENABLED', '').lower() != 'true':
        raise SystemExit('NextNotify is not enabled')
    delay = 2
    while True:
        try:
            publish_once()
            delay = 2
        except Exception:
            # Never log tokens, ticket contents or private recipient identifiers.
            print('NextNotify delivery unavailable; outbox retained for retry.', flush=True)
            delay = min(delay * 2, 60)
        time.sleep(delay)
