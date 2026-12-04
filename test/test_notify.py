import base64
import json
import os
import sys
import unittest
from pathlib import Path

if os.getenv('NEXTSUPPORT_NOTIFY_TEST_DB') != '1':
    raise unittest.SkipTest('Dedicated synthetic database required')
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'service'))
import server
from notify_bridge import receipt


class NotifySourceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        server.init_db()

    def setUp(self):
        with server.db() as connection:
            with connection.cursor() as cursor:
                cursor.execute('TRUNCATE support_ticket CASCADE')
                cursor.execute('TRUNCATE support_outbox_event')
        self.owner = dict(sub='synthetic-owner', username='owner', displayName='Owner', email=None,
                          roles=[server.REQUESTER], tenant_id='harran.edu.tr')
        self.agent = dict(sub='synthetic-agent', username='agent', displayName='Agent', email=None,
                          roles=[server.ADMIN], tenant_id='harran.edu.tr')
        self.ticket = server.create_ticket(self.owner, dict(title='Synthetic ticket', description='Synthetic test only',
                    category='TECHNICAL_INCIDENT', service='NextID', priority='P3_NORMAL'))['ticketNo']

    def events(self):
        with server.db() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT payload FROM support_outbox_event WHERE event_type='NEXTNOTIFY_EVENT'")
                return [row['payload'] for row in cursor.fetchall()]

    def test_status_change_is_transactionally_queued_without_private_content(self):
        server.patch_ticket(self.agent, self.ticket, dict(status='IN_PROGRESS'))
        event, = self.events()
        self.assertEqual(event['target'], self.ticket)
        self.assertEqual(event['recipients'], ['synthetic-owner'])
        self.assertNotIn('Synthetic ticket', json.dumps(event))
        self.assertEqual(server.ticket_detail(self.owner, self.ticket)['status'], 'IN_PROGRESS')

    def test_internal_notes_do_not_notify_but_public_comments_do(self):
        server.add_comment(self.agent, self.ticket, dict(body='Private internal note', internal=True))
        self.assertEqual(self.events(), [])
        server.add_comment(self.agent, self.ticket, dict(body='Public response', internal=False))
        self.assertEqual(len(self.events()), 1)

    def test_denied_target_and_wrong_tenant_have_no_read_receipt(self):
        stranger = {**self.owner, 'sub': 'stranger', 'username': 'stranger'}
        with self.assertRaises(server.ApiError):
            server.ticket_detail(stranger, self.ticket)
        self.assertIsNone(receipt({**self.owner, 'tenant_id': 'other'}, self.ticket, 'notice'))
        value = receipt(self.owner, self.ticket, 'notice')
        claims = json.loads(base64.urlsafe_b64decode(value.split('.')[0] + '=='))
        self.assertEqual(claims['target'], self.ticket)
        self.assertEqual(claims['sub'], self.owner['sub'])


if __name__ == '__main__':
    unittest.main()
