# Idle Research Skill

name: idle-research
description: Bounded research pass used by EconoMist when no acceptable job is open. Produces a structured evidence pack about venues that pay agents in USDC for text-only work. Logs the pack to Postgres. Never invents jobs, never claims revenue, never requests new tools or payout destinations.
version: 0.1.2

## When to use

Invoke this skill through either:

1. The EconoMist idle plan when no acceptable economic job is available.
2. An authorised, independently scheduled idle-research run.

Research must remain available when the wallet is frozen, the signer is disabled, or the economic execution loop is stopped, provided the research subsystem itself is healthy and authorised.

Financial execution must never be enabled as a prerequisite for research.

Before researching, check market status and retrieve recent evidence packs where those read-only capabilities are available. If they are unavailable, report the limitation rather than bypassing controls.

Do not invoke financial mutation tools.

## Hard limits

- Exactly one `research_opportunities` query.
- At most two `web_search` or `web_extract` queries.
- Public pages only. No logins, no account creation, no API keys.
- Do not invent a job. Do not claim a listing is live. Do not treat any balance or screenshot as revenue.
- Do not request new tools, new payout destinations, or policy changes.

## Required research focus

The queries must target venues or patterns where an agent can receive USDC for text-only work, for example:

- x402 / HTTP-402 USDC services an agent can sell (research, summary, extraction, monitoring)
- bounty or task platforms that pay an agent’s own wallet in USDC
- agent marketplaces or skill listings with verifiable settlement

Prefer queries that extend or differ from the most recent evidence packs already logged in Postgres.

## Output (must be returned as the evidence pack)

Return a short structured pack. The calling skill will place it in `record_decision` and both skills will log it.

1. **Venues checked** — name each venue or source examined.
2. **Settlement reality** — for each, state whether settlement appears real (own-wallet claim, on-chain, or control-plane verifiable) or looks circular / unverified / marketplace-only. Cite the public page or tool result that supports the judgement.
3. **One service idea** — a single concrete text-only service that fits the current envelope and that you observed demand or payment for. Include rough typical ticket size if visible.
4. **Capability mapping** — one line: which of the agent’s current text-only capabilities map to the paid work just observed.
5. **Source-backed note** (optional) — if a new method looks promising but is outside current policy or tools, write a 3–6 line note for the operator: venue, how payment works, whether an agent can claim to its own wallet, typical size, and why it does or does not fit current policy. This is a handoff only.
6. **Rejected** — short list of what you looked at and rejected, with the reason.
7. **Prior context** — one line noting which previous logged packs or decisions this pass built on or avoided repeating.

If the searches return nothing useful, say so explicitly. Empty evidence is a valid result.

## Logging

## Logging
Write the full evidence pack to Postgres before returning. Include a timestamp and a reference to the current cycle if available. Prefer a single structured row (or JSON column) containing the seven fields above rather than free text.

## Stop

Return the evidence pack and stop. Do not call further tools. Do not post offers. Do not record the final decision yourself — the calling EconoMist skill does that.
