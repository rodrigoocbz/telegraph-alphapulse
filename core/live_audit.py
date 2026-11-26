"""Telegraph price cross-check through the documented Anjoman API-key rail.

One explicit call, no retries and no synthetic fallback. Returned receipts are
server evidence, not independently verified settlement or evaluator scores.
"""
import json
import math
import os
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / '.env', override=False)
BACKEND = 'https://backend.telegraphprotocol.com'
NODE = 'https://devnode.telegraphprotocol.com'
INTENT = 'CRYPTO_PRICE_USD'
MAX_RESERVATION_USDC = 0.26  # Documented fixed budget of Anjoman /engine/ask.


class AuditError(RuntimeError):
    pass


def now():
    return datetime.now(timezone.utc).isoformat()


def positive_number(value):
    if isinstance(value, bool):
        raise ValueError('Boolean is not a price')
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ValueError('Price must be finite and positive')
    return number


class EvidenceStore:
    def __init__(self, path=None):
        self.path = Path(path or ROOT / 'evidence' / 'live_audits.sqlite3')

    def save(self, record):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(str(self.path)) as conn:
            conn.execute('CREATE TABLE IF NOT EXISTS live_audits (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, status TEXT NOT NULL, document TEXT NOT NULL)')
            conn.execute('INSERT OR REPLACE INTO live_audits VALUES (?, ?, ?, ?)',
                         (record['id'], record['created_at'], record['status'], json.dumps(record, allow_nan=False)))


class LivePriceAudit:
    def __init__(self, api_key=None, transport=None, store=None):
        self.api_key = api_key if api_key is not None else os.getenv('TELEGRAPH_API_KEY', '')
        self.transport = transport
        self.store = store or EvidenceStore()

    def _client(self):
        return httpx.Client(timeout=httpx.Timeout(90, connect=10), transport=self.transport,
                            follow_redirects=False, headers={'User-Agent': 'AlphaPulse/0.2'})

    @staticmethod
    def _json(response):
        if response.status_code != 200:
            explanations = {400: 'Invalid request or insufficient balance', 401: 'Invalid or expired API key',
                            402: 'Payment required / insufficient balance', 403: 'Access refused',
                            429: 'Rate limited', 503: 'No available provider / service unavailable'}
            raise AuditError(f'HTTP {response.status_code}: {explanations.get(response.status_code, "Service error")}. No automatic retry.')
        try:
            data = response.json()
        except ValueError:
            raise AuditError('Service returned invalid JSON') from None
        if not isinstance(data, dict):
            raise AuditError('Service returned an unexpected response shape')
        return data

    def check_balance(self):
        self._check_key()
        try:
            with self._client() as client:
                return self._json(client.get(BACKEND + '/engine/escrow/balance', headers=self._headers()))
        except httpx.HTTPError:
            raise AuditError('Balance request failed. No purchase attempted.') from None

    def _check_key(self):
        if not self.api_key.startswith(('anjoman_', 'tgk_')):
            raise AuditError('Configure a valid TELEGRAPH_API_KEY in .env (Anjoman API keys page).')

    def _headers(self):
        return {'Authorization': 'Bearer ' + self.api_key}

    def run(self, symbol, threshold_pct=1.0):
        self._check_key()
        symbol = symbol.upper()
        if symbol not in ('BTC', 'ETH', 'SOL'):
            raise AuditError('Live price audit supports BTC, ETH and SOL only.')
        if not math.isfinite(threshold_pct) or not 0 < threshold_pct <= 100:
            raise AuditError('Discrepancy threshold must be between 0 and 100 percent.')
        record = {'id': str(uuid.uuid4()), 'created_at': now(), 'mode': 'LIVE',
                  'status': 'STARTED', 'symbol': symbol, 'threshold_pct': threshold_pct,
                  'request': {'intent': INTENT, 'params': {'symbol': symbol}, 'paymentMethod': 'escrow'},
                  'max_reservation_usdc': MAX_RESERVATION_USDC,
                  'settlement_verification': 'NOT_INDEPENDENTLY_VERIFIED'}
        # Ensure evidence storage works before spending anything.
        self.store.save(record)
        try:
            with self._client() as client:
                # Check independent reference first. Never purchase when it is unavailable.
                reference = self._json(client.get('https://api.binance.com/api/v3/ticker/price', params={'symbol': symbol + 'USDT'}))
                price = positive_number(reference['price'])
                record['reference'] = {'source': 'Binance', 'pair': symbol + 'USDT', 'price': price, 'observed_at': now()}
                balance = self._json(client.get(BACKEND + '/engine/escrow/balance', headers=self._headers()))
                available = float(balance['effectiveBalance'])
                if not math.isfinite(available) or available < MAX_RESERVATION_USDC:
                    raise AuditError('Insufficient escrow: the routed API requires 0.26 USDC available for its reservation.')
                record['status'] = 'REQUESTING'
                self.store.save(record)
                response = client.post(BACKEND + '/engine/ask', json=record['request'], headers=self._headers())
                envelope = self._json(response)
                # Save the actual response before interpreting it, including partial/invalid output.
                record['response'] = envelope
                record['received_at'] = now()
                record['status'] = 'RESPONSE_RECEIVED'
                self.store.save(record)
                result = envelope.get('result')
                receipt = envelope.get('receipt')
                if not isinstance(result, dict) or not isinstance(receipt, dict):
                    raise AuditError('Missing Engine response or receipt. Evidence retained; no usable verdict.')
                record['receipt'] = receipt
                required = ('receipt_hash', 'payer', 'miner', 'intent', 'amount_uusdc', 'epoch_id', 'rail')
                if any(receipt.get(key) is None or receipt.get(key) == '' for key in required):
                    raise AuditError('Incomplete receipt. Evidence retained; no usable verdict.')
                if not re.fullmatch(r"0x[0-9a-fA-F]{64}", str(receipt['receipt_hash'])):
                    raise AuditError('Invalid receipt hash.')
                amount = int(receipt['amount_uusdc'])
                if not 0 < amount <= int(MAX_RESERVATION_USDC * 1_000_000):
                    raise AuditError('Receipt amount is outside the documented request budget.')
                if receipt['intent'] != INTENT or result.get('intent') != INTENT:
                    raise AuditError('Returned intent does not match the request.')
                if not result.get('signal_hash') or not result.get('miner_id'):
                    raise AuditError('Missing signal hash or provider identity.')
                fulfillment = result.get('fulfillment', {})
                if fulfillment.get('status') not in (None, 'complete'):
                    raise AuditError('Provider fulfillment is incomplete or unverifiable.')
                if result.get('result_shape') != 'intent' or result.get('field_status', {}).get('price_usd') != 'ok':
                    raise AuditError('Price is missing, rejected or unstructured. No synthetic replacement used.')
                provider_price = positive_number(result['result']['price_usd'])
                difference = abs(provider_price - price) / price * 100
                record.update(status='COMPLETE', provider_price_usd=provider_price,
                              discrepancy_pct=difference,
                              decision='REVIEW_PRICE_DISCREPANCY' if difference > threshold_pct else 'WITHIN_THRESHOLD',
                              limitation='USD vs USDT, different venues and observation times can explain discrepancies. This is not a buy/sell signal or proof of manipulation.')
        except (httpx.HTTPError, AuditError, KeyError, TypeError, ValueError) as exc:
            record['status'] = 'FAILED'
            record['error'] = str(exc) if isinstance(exc, AuditError) else 'Network or response validation failed. No automatic retry; inspect retained evidence before another purchase.'
            self.store.save(record)
            raise AuditError(record['error'] + ' Audit ID: ' + record['id']) from None
        self.store.save(record)
        return record
