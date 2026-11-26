import tempfile
import unittest
from pathlib import Path
import httpx
from core.live_audit import LivePriceAudit, EvidenceStore, AuditError


def reply():
    return {
        'result': {'intent': 'CRYPTO_PRICE_USD', 'miner_id': 'example-provider',
                   'signal_hash': '0x' + 'a' * 64, 'result_shape': 'intent',
                   'field_status': {'price_usd': 'ok'}, 'result': {'price_usd': 101.5}},
        'receipt': {'receipt_hash': '0x' + 'b' * 64, 'payer': 'test-payer', 'miner': '123',
                    'intent': 'CRYPTO_PRICE_USD', 'amount_uusdc': '10000', 'epoch_id': 12, 'rail': 'escrow'}}


class TestLiveAudit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = EvidenceStore(Path(self.tmp.name) / 'evidence.db')
        self.posts = []
        self.body = reply()
        self.balance = '1'
        self.status = 200
        self.reference_status = 200
        self.timeout = False

    def handler(self, request):
        if request.url.host == 'api.binance.com':
            self.assertNotIn('authorization', request.headers)
            return httpx.Response(self.reference_status, json={'price': '100'})
        self.assertEqual(request.headers['authorization'], 'Bearer anjoman_fixture_only')
        if request.method == 'GET':
            return httpx.Response(200, json={'effectiveBalance': self.balance})
        self.posts.append(request)
        if self.timeout:
            raise httpx.ReadTimeout('timeout', request=request)
        return httpx.Response(self.status, json=self.body)

    def audit(self):
        return LivePriceAudit('anjoman_fixture_only', transport=httpx.MockTransport(self.handler), store=self.store)

    def test_real_shape_produces_discrepancy_and_receipt(self):
        record = self.audit().run('BTC')
        self.assertEqual(record['decision'], 'REVIEW_PRICE_DISCREPANCY')
        self.assertEqual(record['discrepancy_pct'], 1.5)
        self.assertEqual(record['receipt'], self.body['receipt'])
        self.assertEqual(len(self.posts), 1)
        self.assertNotIn('anjoman_fixture_only', self.store.path.read_bytes().decode(errors='ignore'))

    def test_price_within_threshold_is_not_buy_signal(self):
        self.body['result']['result']['price_usd'] = 100.5
        self.assertEqual(self.audit().run('ETH')['decision'], 'WITHIN_THRESHOLD')

    def test_missing_key_never_calls_network(self):
        with self.assertRaises(AuditError):
            LivePriceAudit('', transport=httpx.MockTransport(self.handler), store=self.store).run('BTC')
        self.assertEqual(self.posts, [])

    def test_insufficient_balance_never_purchases(self):
        self.balance = '0.1'
        with self.assertRaisesRegex(AuditError, 'Insufficient escrow'):
            self.audit().run('BTC')
        self.assertEqual(self.posts, [])

    def test_reference_failure_never_purchases(self):
        self.reference_status = 503
        with self.assertRaises(AuditError):
            self.audit().run('BTC')
        self.assertEqual(self.posts, [])

    def test_no_receipt_is_not_success(self):
        del self.body['receipt']
        with self.assertRaisesRegex(AuditError, 'receipt'):
            self.audit().run('BTC')

    def test_missing_or_raw_price_is_not_synthesized(self):
        for status in ['missing', 'rejected', 'unavailable']:
            self.body['result']['field_status']['price_usd'] = status
            with self.subTest(status=status), self.assertRaises(AuditError):
                self.audit().run('BTC')

    def test_wrong_intent_rejected(self):
        self.body['receipt']['intent'] = 'OTHER'
        with self.assertRaises(AuditError):
            self.audit().run('BTC')

    def test_partial_fulfillment_rejected(self):
        self.body['result']['fulfillment'] = {'status': 'partial'}
        with self.assertRaises(AuditError):
            self.audit().run('BTC')

    def test_timeout_does_not_repeat_purchase(self):
        self.timeout = True
        with self.assertRaises(AuditError):
            self.audit().run('BTC')
        self.assertEqual(len(self.posts), 1)

    def test_refused_purchase_is_not_success(self):
        for status in [400, 401, 402, 403, 429, 500, 503]:
            self.status = status
            with self.subTest(status=status), self.assertRaises(AuditError):
                self.audit().run('BTC')

    def test_unsupported_asset_never_purchases(self):
        with self.assertRaises(AuditError):
            self.audit().run('NVDA')
        self.assertEqual(self.posts, [])

    def test_malformed_receipt_hash_rejected(self):
        self.body['receipt']['receipt_hash'] = 'invented'
        with self.assertRaises(AuditError):
            self.audit().run('BTC')

    def test_nonfinite_balance_never_purchases(self):
        self.balance = 'nan'
        with self.assertRaises(AuditError):
            self.audit().run('BTC')
        self.assertEqual(self.posts, [])
