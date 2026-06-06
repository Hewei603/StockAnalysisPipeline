# Evidence Chain

Every piece of data in the pipeline is linked to an evidence ID.

## How it works

1. Data providers fetch market data, news, filings, etc.
2. The `EvidenceStore` registers each data item and assigns an `evidence_id`
3. `evidence_ids` are attached to `MarketSnapshot`, `NewsEvent`, `FilingEvent`, etc.
4. The `TickerResearchPacket` aggregates all `evidence_ids`
5. The debate adapter must cite evidence IDs in its reasoning
6. The risk engine blocks aggressive actions if no evidence chain exists

## Evidence ID format

`EVD-{ticker}-{source_type}-{short_hash}`

Example: `EVD-TSLA-PRICE-a1b2c3d4`

## Evidence manifest

An `evidence_manifest.json` is written to each run's output directory.
It contains all `EvidenceItem` records for the run.

## EvidenceBoundAdapter

`src/reasoning_layer/evidence_bound_adapter.py` wraps any debate adapter and:
- Validates that signal evidence_ids are from the packet
- Forces NO_TRADE if no evidence_ids exist
