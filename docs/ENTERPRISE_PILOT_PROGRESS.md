# Enterprise pilot progress

Baseline: `main` at `dd9f588`. Upload, Ask, and review were exercised through the current Vision API, including the aliases used by the React client. The legacy demo needs `backend/conftest.py` and the dataset root `dataset/documind_ai_synthetic_dataset`; it remains off by default outside tests.

## Completed increment

- Reproduced two false abstentions and a full-document answer to a delivery location question after uploading a synthetic agreement. Added scoped field resolution for ordinary payment-duration and shipping-destination phrasing. The original question remains available to callers.
- Added regression coverage for a second supplier and document type, selected-document scope, an accented location, unknown VAT and penalty evidence, and the zero/one/two overlap edge case. Dense score alone does not satisfy the coverage gate for a query with distinctive words.
- Restricted generated numeric claims to the generator's selected citations. This check establishes numeric presence, and broader claim entailment remains open.
- Verified all six expected scan fields, date correction, and geometry with host Tesseract 5.5.3. No scan extractor or count changes were needed to pass these host checks. Container OCR parity remains open.
- Added a browser journey from normal UI upload through a paraphrased Ask question, citation navigation, and a reviewer decision checked after reload.

## Verification

- In a disposable Git checkout, `cd backend && python -m pytest -q -rs -p no:cacheprovider --tb=short` gave 596 passed and 1 skipped on the final code. The optional BGE-M3 activation test skipped because FlagEmbedding was absent.
- The latest targeted backend run gave 39 passed across procurement Ask, absent-answer abstention, GraphRAG, generation grounding/degradation, and legacy search/workflow. The separate extraction and generalization run gave 19 passed.
- In `frontend/`, `npm test` gave 84 passed, and `npm run lint` and `npm run build` passed. Playwright 1.62.1 ran against isolated localhost servers using synthetic data. All three journeys passed, including the new UI upload and persisted review decision.
- Test runtimes were Python 3.14.0, Node 22.19.0, and Tesseract 5.5.3. The isolated run used local hashing and hybrid retrieval, file state, and FastAPI background processing. Reranking, the external vector and graph stores, and LLM generation were disabled in that profile. It did not send requests to an external model or customer service. Workspace settings indicate Neo4j and PostgreSQL are configured, which does not establish service reachability.

## Prior handoff

Implement a versioned procurement case and evidence-row contract in the active Vision API. Start with explicit line identifiers and Decimal arithmetic on the 100 ordered, 80 documented received, and 100 billed fixture. Preserve the earlier finding when a third receipt changes the outcome. Then connect the case to the review and graph entry points. The existing Graph Explorer defaults to the first listed document and uses a network layout. It needs explicit case selection, scoped deep links, and a distinct procurement case projection. Password recovery, SSO, revocation coverage, connector ingestion, policy history, retention, and full infrastructure verification remain open.

## Reproduce on a clean local checkout

Use a disposable checkout and an empty browser profile. Install Node 22, a Python version supported by `backend/pyproject.toml`, and Tesseract 5.5.3 with English language data to match the scan verification.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r backend/requirements/base.txt -r backend/requirements/dev.txt
(cd frontend && npm ci && npx playwright install chromium)
(cd backend && python -m pytest -q -rs -p no:cacheprovider)
(cd frontend && npm test && npm run lint && npm run build)
```

With no generated `.env` in the disposable checkout, the host defaults use file persistence and FastAPI background processing. Start the backend with `cd backend && ../.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000` and the frontend with `cd frontend && npm run dev -- --host 127.0.0.1` in separate terminals. Use the local bootstrap script to create an admin. Supply a synthetic password from a private environment variable and suppress bootstrap output when running automated checks.

```sh
# From the checkout root, with DOCUMIND_E2E_EMAIL and
# DOCUMIND_E2E_PASSWORD already set to synthetic test values.
DOCUMIND_BOOTSTRAP_PASSWORD="$DOCUMIND_E2E_PASSWORD" \
  .venv/bin/python scripts/bootstrap_auth_users.py \
  --role ADMIN --email "$DOCUMIND_E2E_EMAIL" >/dev/null
(cd frontend && npm run test:e2e)
```

Sign in and open **Admin settings → Models** to inspect requested state and runtime evidence. Use `/health/ready` on the local backend to distinguish configured persistence from available persistence. Run model smoke checks only for the approved profile and review their evidence before treating a model as active.

For the full profile, use the Compose and migration instructions in `README.md` against disposable infrastructure. Compose configuration validation passed. Docker's daemon was unavailable, so the full Compose stack and worker restart remain unverified.

A disposable PostgreSQL 17.10 server was started separately. Running `python scripts/migrate_postgres.py --execute` twice yielded four tracked migrations. A real upload and six Ask requests wrote one Vision document completeness record and six conversation records. A `pg_dump -Fc` and `pg_restore` into a second database recovered all three counts. This verified only the PostgreSQL metadata restore, including the migration log. The application still uses file storage for originals and primary document state in the tested profile. Optional model or customer integrations still need separately approved configuration and synthetic live checks.

## Procurement Case View

The local Case View uses the uploaded documents' OCR line records and the existing Vision review service. It matches an explicit supplier ID and purchase order number, then requires one unique matching item and unit on each source. For this milestone, use the labeled single-line text format in `demo_data/procurement/`. A missing receipt leaves the received quantity unknown. Conflicting references, ambiguous matches, incompatible units or prices, and missing evidence require review. The engine calculates only billed quantity above documented receipts at the matching pre-tax unit price.

The API materializes a new SQLite finding version on the next current-case read after evidence changes. Source row text, page, bounding box, content hash, document version, and arithmetic inputs are stored in that version. Identical evidence uploads do not create another finding. Review decisions use the existing audit history and record the finding version that was reviewed. An explicit historical link stays pinned. The original document preview uses the existing tenant-checked source route. Case reads check access to every contributing document.

### Local demo

1. Start the disposable host profile described above and sign in as a reviewer or admin.
2. In **Upload**, select the first four files in `demo_data/procurement/` and start processing. Wait for the job to finish.
3. In **Ask documents**, set **Scope → Current document**, choose **02-invoice.txt**, and ask **Why was this invoice flagged?** Select **View evidence path**.
4. Select the orange discrepancy to see the formula. Select a source row, inspect the saved row and version, and choose **Open source page** to see the region on the page. The relationship buttons explain the identifiers used to match each source.
5. Select **Back to Review**. **Open case graph** returns to the same version. Back in Review, enter a reason, select **Reject**, and select **Record decision**.
6. Upload **05-late-receipt.txt**. Reopen the case and choose **Latest finding**. It shows 100 documented received and a cleared discrepancy. Select **Version 1** to see the original four rows, the INR 20,000 exposure, and the review decision. Re-upload the late receipt and confirm the current version does not increment.
7. **Explore View** opens the existing broader graph explorer.

The browser run uses synthetic tenants and the local file and SQLite profile. Neo4j is outside this verification. Full procurement matching across arbitrary layouts, multiple invoice lines, unit conversion, durable customer storage, password recovery, SSO, connectors, retention, and broader model benchmarking remain subsequent work.

### Procurement milestone verification

- From `backend/`, `python -m pytest -q -rs -p no:cacheprovider --tb=short app/tests/test_procurement_case.py app/tests/test_procurement_ask.py` passed 13 tests. The full command without file arguments passed 597 tests and skipped the optional FlagEmbedding activation check. Both ran in a disposable checkout.
- From `frontend/`, `npm test` passed 84 tests. `npm run lint` and `npm run build` passed.
- From `frontend/`, `node node_modules/@playwright/test/cli.js test` passed all four journeys against isolated localhost servers. The procurement journey asserted the four source highlights, matching rationale, the same version from Ask and Review, the prior reviewer decision, and the late receipt without double counting. A second case displayed 60 ordered, 50 billed, 35 documented received, and INR 3,750 pre-tax exposure. Cross-tenant API checks covered the case, historical version, and source preview.
- Before and after captures are in [screenshots/procurement-case](screenshots/procurement-case/). The before images show the existing Explore View for the same invoice. The after images show Case View at 1440×960 and 390×844, plus the evidence drawer.

## Entity-first Explore

Open **Knowledge graph** without choosing a document. Search an observed supplier name or its explicit ID, select the supplier, and then open a PO branch. The supplier result lists the authorized order count and observed names. Each open branch has its own paginated document list. **Inspect … relationship** exposes the exact supplier ID and order reference, with a source button for each OCR line. The previous document graph and its query tools remain under **Document graph**.

**Open … case** resolves the invoice to a persisted finding version and includes the current Explore selection in its link. **Explore View** in Case View restores the supplier, order, and open relationship, including after reload.

Explore derives its projection from the same tenant-scoped Vision document service used by the existing collection entity endpoint. It links on explicit supplier IDs and PO numbers. Names are search aliases, and records with a similar name and no supplier ID remain unresolved. The projection scans the authorized collection on each request. It paginates returned results and is verified on the local backend. Live Neo4j and within-tenant document ACLs remain unverified and are not part of this implementation. A document uploaded in a separate tenant provides the restricted case in the acceptance test. Multi-line OCR reconciliation remains separate.

### Reproduce the Explore browser test

Start the disposable host profile above. In addition to the existing admin credentials for the other browser journeys, provision a reviewer and a restricted uploader under **different organizations**, using synthetic credentials from the private environment.

```sh
DOCUMIND_BOOTSTRAP_PASSWORD="$DOCUMIND_E2E_EXPLORE_REVIEWER_PASSWORD" \
  .venv/bin/python scripts/bootstrap_auth_users.py --role REVIEWER \
  --email "$DOCUMIND_E2E_EXPLORE_REVIEWER_EMAIL" --organisation "Explore reviewer tenant" >/dev/null
DOCUMIND_BOOTSTRAP_PASSWORD="$DOCUMIND_E2E_RESTRICTED_PASSWORD" \
  .venv/bin/python scripts/bootstrap_auth_users.py --role PROCESSOR \
  --email "$DOCUMIND_E2E_RESTRICTED_EMAIL" --organisation "Explore restricted tenant" >/dev/null
(cd frontend && node node_modules/@playwright/test/cli.js test e2e/supplier-explore.spec.ts)
```

The browser test uploads all visible documents through the Upload UI and the restricted source through the normal upload API under its separate tenant. In the seeded browser run, the click path is **Knowledge graph → search Asterr Forge → Aster Forge Limited · SUP-974 → PO-7220 → Inspect INV-7220 relationship → Open Purchase Order Number source**. From the order, **Open INV-7220 case → Explore View** returns to the same Explore selection. The test data is generated from the existing procurement fixtures in `frontend/e2e/supplier-explore.spec.ts`.

The focused backend procurement regression run passed 13 tests. The full backend run passed 597 tests with one optional FlagEmbedding skip. Frontend lint and build passed, and all 84 unit tests passed. Playwright passed all five journeys on isolated localhost servers. After adjusting the selected branch contrast, the focused supplier journey passed again. The graph reported `local-vision-identifier-projection`; the invoice Case View continued to use the persisted SQLite finding history. [Both PO branches](screenshots/supplier-explore/supplier-two-orders.png) and [expanded order evidence](screenshots/supplier-explore/supplier-expanded-order.png) were captured in Chromium.
