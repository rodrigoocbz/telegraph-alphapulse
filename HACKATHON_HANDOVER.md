# AlphaPulse handover — 26 November 2026

See README.md for current setup, limitations and submission checklist.

## Verified in this work session

- Public node discovery serves `CRYPTO_PRICE_USD` with active providers.
- An unsigned canonical BTC request returns the real 402 payment challenge,
  quoting 0.01 USDC and the Ethereum Sepolia escrow rail.
- A valid Anjoman key was supplied privately. Two paid BTC audits completed,
  at 0.01 test USDC each; the second was recorded in the dashboard.
- The final 130-second demo is `demo_alphapulse_submission.mp4`.
- Real response/receipt and earlier balance failure are in `submission/`.
- 20 local tests pass. The CI template remains inactive in `ci/ci.yml` because
  the publishing OAuth credential lacks GitHub's `workflow` scope.

## Implemented and exercised end to end

- API-key integration through Anjoman `/engine/ask` with escrow payment.
- Independent Binance comparison and review threshold; no trading execution.
- Persistent live attempt/result/receipt evidence separate from the demo vault.
- Missing data and service failures do not turn into fabricated successful results.
- Explicit purchase action in UI and LIVE CLI; simulation remains separate.

## Remaining before delivery

Participant-account checks, final submission and (when available) independent
epoch-settlement verification. A signal lookup returned the node's own verified
flag; that alone is not independent settlement verification.
The old video and synthetic benchmark are not evidence of paid protocol usage.
Earlier notes about accepted evaluator contributions have not been independently
verified and must not be presented as confirmed current H2 eligibility.

Deadline: 1 December 2026 23:59 UTC. Aim to deliver on 30 November.
Code and demo are published to the GitHub repository. No final hackathon portal
submission or social-network posting has been performed in this session.
