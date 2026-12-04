"""Optional NextNotify source contract. No raw ticket text leaves NextSupport."""
import base64
import hashlib
import hmac
import json
import os
import time
import uuid


def receipt(user, ticket_no, notification_id):
    key = os.getenv('NEXTNOTIFY_SUPPORT_RECEIPT_KEY', '')
    tenant = user.get('tenant_id')
    if len(key) < 32 or not tenant or tenant != os.getenv('NEXTSUPPORT_TENANT_ID') or not notification_id:
        return None
    claims = dict(sub=user['sub'], tenant=tenant, source='nextsupport', target=ticket_no,
                  notification=notification_id, exp=int(time.time()) + 120)
    payload = base64.urlsafe_b64encode(json.dumps(claims, separators=(',', ':')).encode()).rstrip(b'=')
    signature = base64.urlsafe_b64encode(hmac.new(key.encode(), payload, hashlib.sha256).digest()).rstrip(b'=')
    return (payload + b'.' + signature).decode()


def enqueue(cur, ticket, tenant):
    if not os.getenv('NEXTNOTIFY_ENABLED', '').lower() == 'true':
        return
    # Existing NextSupport is a per-institution deployment. Do not invent tenant scope.
    if not tenant or tenant != os.getenv('NEXTSUPPORT_TENANT_ID'):
        return
    event = dict(version=1, source='nextsupport', eventId=str(uuid.uuid4()),
                 target=ticket['ticket_no'], recipients=[ticket['requester_sub']],
                 title='NextSupport', preview='A support record has been updated.',
                 category='status', priority='action')
    cur.execute("""INSERT INTO support_outbox_event(event_type,aggregate_type,aggregate_id,payload)
                   VALUES ('NEXTNOTIFY_EVENT','support_ticket',%s,%s)""",
                (ticket['ticket_no'], json.dumps(event)))
