"""Legacy filename: LOCAL signature recovery demo. No deployment or network call."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from eth_account import Account
from eth_account.messages import encode_typed_data
from core.crypto_attestation import CryptoAttestationService, EIP712_DOMAIN, EIP712_TYPES


def simulate_onchain_verification():
    report = CryptoAttestationService.sign_alpha_report(
        report_id='local-demo', asset='BTC/USDT', action='NEUTRAL',
        current_price=100, confidence=0, winning_miner='SIMULATED',
        timestamp_unix=0, proof_hash='local-demo-only')
    message = encode_typed_data(full_message={
        'types': EIP712_TYPES, 'primaryType': 'VerifiableAlphaReport',
        'domain': EIP712_DOMAIN, 'message': report['message_payload']})
    recovered = Account.recover_message(message, signature=report['signature'])
    assert recovered == report['signer_address']
    print('LOCAL DEMO: signature recovered successfully. No contract deployed, no transaction sent, no Telegraph attestation.')


if __name__ == '__main__':
    simulate_onchain_verification()
