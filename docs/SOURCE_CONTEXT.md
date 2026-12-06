# Source identity context

Backup-enabled Enhanced v7 attaches source identity evidence after the document
gate and before tool selection. The model input includes source metadata next
to the original text. Argument grounding uses that same text and the verified
identity quotes.

## Versioned metadata

[source_metadata_v1.json](../data/corpus/source_metadata_v1.json) currently
annotates the expanded Atlas backup policy with its declared backup job ID.
Each annotation pins the source ID, exact snapshot ID, source SHA-256,
supporting chunk ID, supporting text SHA-256 and a quote containing the value.
These are document facts. Backup observations remain in their separate fixture.

The [context helper](../src/rag_workflow_lab/source_context.py) attaches an
annotation only to accepted chunks from its exact snapshot. It verifies the
supporting text through a parameterized SQL lookup within the selected document
index. Hash, source, quote and value must agree. Missing support or mismatches
raise an error before model calls. Rejected document context receives no
identities.

## Model inputs and traces

Selected chunk text, IDs, order, scores and count remain the retrieval result.
Each matching document source receives a `source_context` field containing the
verified identities and their provenance. Both the selector and answer inputs
retain this field. Grounding accepts values present in the original document
text or identity quotes.

A citation label represents the document source with its attached metadata.
Its `chunk_id` identifies the retrieved body. The nested `evidence_chunk_id`
identifies the source chunk that supports the identity. The backup run itself
is still cited through its separate tool source.

The `source_context` span records metadata version/hash, selected chunk IDs
and attached context. The runner records the helper and metadata file hashes.
`retrieved_chunks` preserves the original results and `context` contains the
enriched accepted sources. Existing source, chunk and vector records are used
through read-only lookups.

The current metadata file covers one source snapshot. Additional source
identities require their own pinned annotations and verification.

## Verification — 2026-12-06

415 unit and 83 PostgreSQL integration tests passed. New checks cover exact
snapshot/index isolation, changed or missing support, quote/value consistency,
gate rejection, missing dates, model inputs and trace provenance.

An offline replay used the exact five accepted chunks from the original failed
BK02 run. Adding the verified identity made the original proposed call valid.
The two earlier successful backup selections and SQL results also matched.
Audit `outputs/validation/source-context-20261206/offline_replay.json`.

The original question was then run with real `gpt-6-luna`. The five retrieved
chunks, texts, order, scores, document gate, model files, prompt versions, indexes and
backup state matched the failed baseline. Two document sources gained the
source metadata. Luna called `get_backup_run` for `ATLAS-BACKUP-DAILY` and
`2026-11-29`, then correctly reported completion at 02:12 UTC against the 02:00
UTC target, citing `[S1]` and `[S6]`. The question itself supplied no job ID.

Run `enhanced-tools-20261205T210301004138Z`, trace
`f28eeda7-ac08-4d33-ac0a-faac129d3e20`. The UTC run ID falls on 5 December,
while the local verification date is 6 December. All eleven spans completed.
Two hosted calls used 5,839 input and 119 output tokens. The question took
24.62 seconds excluding model loading. The metadata step took about 0.004
seconds.

Read-back verified both model inputs, metadata hashes and supporting chunk,
tool arguments and result, citations and the original baseline report hash.
Raw report `outputs/answers/enhanced-tools-20261205T210301004138Z.json`.
Audit `outputs/validation/source-context-20261206/live_verification.json`.
This is one matched development case for the pinned backup source.
