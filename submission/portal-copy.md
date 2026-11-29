# Telegraph Season II submission copy

## Project details

- Project: AlphaPulse
- Track: Apps & Agents
- Missions: 03 Institutional Markets; 13 Asset Management; 14 Web3 Native & DeFi
- Intent consumed: CRYPTO_PRICE_USD
- GitHub: https://github.com/rodrigoocbz/telegraph-alphapulse
- Demo: https://github.com/rodrigoocbz/telegraph-alphapulse/blob/main/demo_alphapulse_submission.mp4
- Maintainer / GitHub username: rodrigoocbz

## Short public summary

AlphaPulse is a testnet financial-data audit tool. It purchases a fresh
CRYPTO_PRICE_USD result through Telegraph, compares the provider's USD price
with a contemporaneous Binance USDT reference, applies a user-selected
discrepancy threshold, and retains the returned provider response and payment
receipt for review. It executes no trades. A separate MOCK screen remains an
explicitly labelled educational swarm simulation.

## What works today

The recorded BTC run routed to CoinGecko Crypto Price, returned 60,614 USD and
cost 0.01 test USDC through Telegraph escrow. The Binance reference was
60,685.26 USDT, a 0.117% difference, so the result was WITHIN_THRESHOLD at 1%.
The repository contains the exact returned response, receipt and an earlier
insufficient-balance failure. Twenty automated tests cover response validation,
missing receipts, partial fulfillment, insufficient balance and timeouts.

## Who is it for?

Analysts and automated financial workflows that need a simple second-source
check before relying on a crypto quote. The problem occurs whenever a fresh
price feeds a report, alert or downstream decision.

## What does it improve?

It combines provider discovery, paid intelligence consumption, a separate
reference observation, a configurable discrepancy check and retained evidence
in one reproducible workflow. The observed Telegraph provider call cost 0.01
test USDC and completed in 151 ms according to the returned response.

## Why would someone adopt it?

The result is small, explainable and auditable. Applications can inspect the
provider, price, signal hash, cost and receipt instead of treating an API quote
as an untraceable value. Before production it needs authenticated deployment,
an explicit spend policy, more reference sources and independent settlement
monitoring.

## How can someone try it?

Clone the repository, use Python 3.12, install requirements, create a dedicated
Anjoman testnet API key, configure TELEGRAPH_API_KEY in .env, and run:

    streamlit run dashboard/app.py

Select LIVE_SEASON_II_API, check the available balance, choose BTC, ETH or SOL,
then purchase one audit. Each click makes at most one paid request and never
retries automatically. The routed endpoint requires 0.26 test USDC available
for its reservation; used calls are billed and unused escrow is released.

## Evidence

- Recorded purchase and receipt:
  https://github.com/rodrigoocbz/telegraph-alphapulse/blob/main/submission/live-audit.json
- Observed insufficient-balance failure:
  https://github.com/rodrigoocbz/telegraph-alphapulse/blob/main/submission/insufficient-balance.json
- Final 2:10 demo:
  https://github.com/rodrigoocbz/telegraph-alphapulse/blob/main/demo_alphapulse_submission.mp4
- Reproduction instructions and limitations:
  https://github.com/rodrigoocbz/telegraph-alphapulse#readme
- Test suite:
  https://github.com/rodrigoocbz/telegraph-alphapulse/tree/main/tests

## Network, spending and limitations

This is testnet usage through Anjoman's Telegraph escrow route. The receipt is
service-returned evidence. Final epoch settlement has not been independently
verified and no production or customer adoption is claimed. USD and USDT,
venue differences and observation timing can explain discrepancies. A result
within the threshold is not trading advice or proof that the price is correct.
The included simulation, benchmark and local EIP-712 signatures are not live
Telegraph evaluation, historical performance or on-chain execution.

## Failure case

With less than 0.26 test USDC available, AlphaPulse stopped before the paid
request, stored a FAILED audit and produced no price or receipt. After funding,
the next explicitly initiated audit completed. After a timeout the client does
not retry automatically; the operator must inspect spend before trying again.

## Showcase permission

Permission is granted to review the private submission. Public reuse of the
repository README, final demo and project summary is allowed with attribution.
No permission is granted to publish API keys, private account data or other
credentials. Buyer introductions are welcome.

## Honest remaining gaps

- The application is reproducible locally; no public hosted dashboard is supplied.
- Final epoch settlement is not independently verified.
- No independent third-party adoption or retention is claimed.
- Public progress/tutorial links should only be added if they actually exist.
