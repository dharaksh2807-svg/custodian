# Phase 06 acceptance report — Incident Intelligence Dashboard

22 December 2026. Phase 06 technical qualification: **PASS**. Formal G06 gate: **PARTIAL**
(named Member 2 readability/usability review and upstream Phase 04–07 gates remain open).
Overall Phase 04–07 status remains **PARTIAL**; this release does not claim main project
completion, Level 2 capability, or independent human acceptance.

## Scope implemented

Starting from verified `main` commit `c9706f2` (`phase-04-07-acceptance-partial`), Phase 06
replaces the single-page prototype dashboard with a cohesive five-section, read-only
enterprise observability interface tailored for live demonstration against **LogiFlow**
(zero new npm/Python dependencies, zero external AI calls, zero write paths):

1. **Overview** (`frontend/src/features/overview/OverviewSection.tsx`)
   - Identifies the monitored platform (`LogiFlow`, synthetic logistics telemetry) and
     Custodian's four-stage workflow (`Observe → Detect → Investigate → Verify`).
   - Separates **current active-run health** from **historical retained incidents** (showing
     run IDs, counts, and 1-click inspection links to accepted T01 and latest T02).
   - Renders an interactive **LogiFlow pipeline topology** (`PipelineTopology.tsx`) driven
     by real component-level observations (`source_api → raw_ingest → contract_validate →
     normalize_transform → tracking_mart`) and active `observe.edges`.
   - Surfaces real `Backend Connectivity` readiness checks (`metadata_db`, `source_db`,
     `source_freshness`, `provider_config`, `simulator`), provider mode notice (`mock` vs
     `live`), storage/row headroom bars, and collapsible implemented/pending feature lists.
2. **Live Monitoring** (`frontend/src/features/monitoring/LiveMonitoringSection.tsx`)
   - Displays real ingestion, output, rejection, duplicate, backlog, and event-lag KPIs with
     contextual keyboard-accessible tooltips (`InfoTooltip`).
   - Renders four pure-SVG interactive time-series charts (`TimeSeriesChart.tsx`) over real
     `GET /api/v1/platform/history` observations (24 / 48 / 96 window ranges, 15s polling):
     throughput reconciliation, rejections/duplicates/backlog, quality/throttling ratios,
     and processing duration/source API latency.
   - Explicitly distinguishes live synthetic source telemetry from mocked AI outputs, shows
     the last finalized observation timestamp and wall-clock age, renders capacity/retention
     headroom bars (4 GB / 64 MiB reserve, 2M rows, 168 logical hours), and provides a
     readable recent-windows table with raw JSON tucked in a collapsible inspector.
3. **Incidents** (`frontend/src/features/incidents/IncidentsSection.tsx`, `IncidentDetail.tsx`, `PortableCases.tsx`)
   - Searchable and filterable incident history (search query, severity, outcome, component,
     run scope `all`/`active`/`historical`) with quick jumps for accepted T01 and latest T02.
   - Displays **latest verified assessment** (e.g., `Diagnosed · 100/100` for retained T01)
     separately from **original execution state** (e.g., `inconclusive` preserved intact) and
     explicitly shows `Business impact / SLA: Unknown` where policy evidence is absent.
   - Provides a one-screen RCA summary (what happened & why, root-cause component, host
     confidence heuristic bar, execution usage, read-only advisory banner, and real exports:
     Permalink, JSON package, Readable report `.txt`, Trace export `.json`).
   - Organizes deep inspection into clean tabs: `Summary` (causal chain, observed populations,
     missing evidence, decoded confidence breakdown, immutable verification history),
     `Claims & Rivals`, `Evidence` (deep-linked cards with collapsible JSON), `Trace`
     (chronological 31/30-event timelines), and `JSON` (copyable identifiers, SHA-256
     digests, full export).
   - Preserves truthful `inconclusive`, unverified-proposal exclusion, and `Provider unavailable`
     (HTTP 503) states, plus a dedicated `Offline Snapshots` sub-view for portable cases.
4. **Data Sources** (`frontend/src/features/sources/DataSourcesSection.tsx`)
   - Displays the connected `LogiFlow` PostgreSQL environment (verified `current_user`,
     `transaction_read_only = on`, last observation, storage/rows/logical age) and separate
     `Custodian Metadata Store` (`custodian_meta`).
   - Lists all 15 dynamically queried `observe.*` views with verified `SELECT` grants, all
     11 read-only registered investigation tools, latest component artifacts, and recent
     sanitized `observe.changes`.
   - Explicitly lists unimplemented/disabled integrations (`Direct GCP Cloud Connector`,
     `Live Git Repository Connector`, `Alerting / Ticketing Webhooks`, `DuckDB Time Machine
     Replay`) as `Not Implemented` or `Disabled`.
5. **Demo Lab** (`frontend/src/features/demo/DemoLabSection.tsx`)
   - Visually separates external operator simulator CLI controls (`logiflow_writer` role,
     zero API/UI write endpoints) from the read-only investigator (`custodian_reader`).
   - Displays live runtime dispatch safeguards (`Auto Monitoring: ON (5s)`,
     `Auto AI Dispatch: OFF`, `Continuation PAUSED`, caps, reserves, timeouts, retries) and
     evidence provenance legend.
   - Guides judges through healthy baseline → accepted T01 (`8e91a12e...`) → truthful T02 503
     abstention (`27123048...`) → read-only proof, plus copyable CLI commands for all
     supported mechanisms (`v2`, `contract 2`, `--capacity 2`, `--duplicates --transform v3`,
     `v4`, `--volume 2`, and recovery).

## Additive read-only backend projections

Modified `backend/custodian/api/dashboard.py` only (zero migrations, zero write routes,
zero changes to detector/agent/verifier/simulator logic; `docs/openapi_v1.json` updated):

- `GET /api/v1/platform` (backward-compatible additive fields): `run_id`, `run_first_bucket`,
  `total_windows`, `processed_row_count`, `row_ceiling`, `event_freshness_seconds`,
  `components` (stage-level metrics & status), `storage_ceiling_bytes`, `storage_reserve_bytes`,
  `retention_hours_limit`, and read-only `monitor` counts.
- `GET /api/v1/platform/history?limit=48` (new read-only projection, `limit` 1–120, optional
  `run_id`): returns chronological finalized 30s windows with counts, backlog breakdown,
  ratios, latency, duration, freshness, storage, and retention headroom (~18 ms live).
- `GET /api/v1/incidents` (backward-compatible additive filters & fields): optional `severity`,
  `component_id`, `outcome`, `run_scope`, `q`; adds `domain`, `reason_code`, latest
  verification outcome/score/band/root component/mechanism/retrospective flag, verification
  count, correlated signal count, token/wall metrics, `is_active_run`, `active_run_id`, and
  `total_matching`.
- `GET /api/v1/data-sources` (new read-only projection): connected source/metadata status,
  verified read-only role, `information_schema.role_table_grants` view list, 11 tool
  summaries, artifacts, recent changes, non-secret runtime policy, and unimplemented
  integrations list. Reports `unconfigured`/`unavailable` honestly without credentials or
  passwords.

## Defects caught and resolved during verification

1. **PostgreSQL array literal in `/api/v1/data-sources`:** `information_schema.role_table_grants`
   returned `privilege_type` as `information_schema.character_data`, causing psycopg to emit
   `"{SELECT}"` instead of `["SELECT"]` and crashing `DataSourcesSection` on `.join()`.
   Fixed in SQL via `table_name::text` and `privilege_type::text`, plus a defensive array
   check in the frontend.
2. **RCA card overflow & tab wrapping at 1280px:** `normalize_transform` collided with the
   adjacent `100/100 · heuristic` card in the 4-column grid, model/prompt values truncated,
   and tabs wrapped to two lines. Re-laid out into full-width narrative + 2-column
   component/confidence row, 3-column usage strip, and compact single-row tabs.
3. **Topology domain/kind collision & SVG chart focus ring:** Removed redundant inline `kind`
   label from narrow 5-across desktop stage nodes (kept in detail strip) and removed the
   default boxy SVG focus outline where the crosshair/dot/readout bar indicates focus.
4. **Tool description key mismatch:** Renamed `TOOL_SUMMARIES` key `get_samples` to
   `get_event_samples` so all 11 registered tools show specific descriptions.
5. **Demo Lab command clipping & mobile wrapping:** Wrapped operator CLI commands with
   `whitespace-pre-wrap break-words`, spanned the recovery card across both columns, added
   `flex-wrap` to incident causal-chain pills on 390px viewports, and prevented orphan arrow
   wrapping on Overview's `Browse all` button.
6. **Redundant incidents refetch on selection:** Removed `selectedJobId` from the incidents
   fetch effect dependency list using a ref so switching between incidents triggers no extra
   list query.

## Verification results (fresh local execution)

- `make check`: **PASS**
  - `ruff check custodian logiflow tests`: passed
  - `mypy custodian logiflow`: 0 issues in 51 source files
  - `pytest tests/unit tests/security -q`: **318 passed** (includes new `test_dashboard.py` coverage for 405/422/503 and honest unconfigured `/api/v1/data-sources` without secrets)
  - `npm --prefix frontend run typecheck`: passed
  - `npm --prefix frontend run test`: **8 passed** (loading, degraded 503 readiness, 5-section navigation, API unreachable, HTTP 500, empty incidents/portable state, unverified proposal exclusion, provider-503 abstention + evidence link expansion)
  - `npm --prefix frontend run build`: passed (`dist/assets/index-C8AD5EYN.js`, 363.01 kB / 105.27 kB gzip)
  - `scripts/export_openapi.py --check`: matched
  - `scripts/secret_scan.py`: passed
- `scripts/test_postgres.sh` (isolated disposable PostgreSQL 18 tmpfs project): **213 passed**, 0 failed (360.27s); disposable project removed cleanly.
- API container rebuild (`docker compose up -d --build --no-deps api`): healthy; `db` and
  `simulator` containers and persistent volumes preserved untouched.
- Live read-only endpoint timings & checks:
  - `/api/v1/platform`: 97.2 ms (`healthy`, reconciled, 5 components)
  - `/api/v1/platform/history?limit=48`: 18.1 ms (48 windows)
  - `/api/v1/incidents` filters (`all`, `outcome=diagnosed`, `run_scope=active`, `q=27123048`): 13.2–21.4 ms
  - `/api/v1/data-sources`: 23.5 ms (`custodian_reader`, `read_only_enforced=true`, 15 `SELECT` views, 11 read-only tools, `auto_investigation_enabled=false`)
- `E2E_JOB_ID=8e91a12e-0989-4966-a939-47800d20dad2 npm --prefix e2e run test:e2e`:
  **2 passed, 1 skipped** (absent portable snapshot record explicitly skipped) in 939 ms.
- Live Playwright visual & functional verification across 1280×800 desktop and 390×844 mobile:
  - All 5 sections, interactive topology node selection, chart focus readout, window range
    switching (24w/48w), T01 RCA + immutable verification history + claims → evidence
    deep-link + trace timeline + all 5 T01 export endpoints (HTTP 200), T02 provider-503
    abstention, search empty state + clear filters, portable empty state, and CLI scenarios
    verified.
  - `consoleErrors: []`, `failedRequests: []`, zero horizontal overflow on desktop and mobile.
  - Screenshots visually inspected for Overview, Live Monitoring, Incidents (T01 summary,
    claims, evidence, trace; T02 503), Data Sources, Demo Lab, and mobile Overview / T01 /
    Monitoring.

## Preservation & outstanding limitations

- **Preserved unchanged:** existing backend detection/agent/verification/simulator logic,
  accepted T01 (`8e91a12e-0989-4966-a939-47800d20dad2` & verification `d9ec3da9...`), T02
  (`27123048...` & `ab83f490...`), historical records/exports, `.env`, credentials, quotas,
  three protected demo reserves, paused continuation `ffc025b0-a0bd-48e4-bb83-5cea2e6c5553`,
  all nine historical release tags, the five original Phase 05 files, and untracked
  `docs/POST_G05_GAP_CLOSURE_PLAN.md`.
- **Zero Gemini requests consumed.** No T02 execution, no Level 2 implementation, no DB reset,
  no permission widening.
- **Open acceptance gates (unchanged):** Member 2 independent readability/usability review
  (formal G06), genuine host-verified T02 diagnosis (blocked by prior HTTP 503 and admission
  floor), Member 3 independent grading, second-machine T11 setup, and organizer confirmations
  documented in `docs/PHASE_04_07_CONSOLIDATED_ACCEPTANCE.md`.

## Commercial UI/UX redesign pass (22 December 2026)

Following initial Phase 06 release `9810c5194d60ae4cd9610c554d3adefb6253e62c`, the
frontend was redesigned into a cohesive light-surface enterprise observability system
(zero backend changes, zero new dependencies, zero external font/CDN fetches, zero Gemini
calls):

- **Design system:** Neutral architectural white/off-white planes (`#FFFFFF` / `#F7F8F9`),
  hairline dividers (`#E3E6EA`), deep ink typography (`#111318`, `#434B56`, `#5D6673` for
  AA contrast), one restrained Mineral Teal brand accent (`#0F6A6E`), geometric non-color
  severity/status markers, tabular numerals, and `prefers-reduced-motion` support.
- **Shell & navigation:** Compact 220px sidebar (`Workspace` / `Environment` groups), slim
  48px top bar with breadcrumb and live status, full browser Back/Forward history (`pushState`
  + `popstate`), `/` search shortcut, arrow-key incident list and tab navigation.
- **Five tailored workspaces:** Command-centre Overview (no marketing hero, unified 5-metric
  strip, flat pipeline schematic, live 12m dual sparklines, recent incidents table),
  unsmoothed linear Live Monitoring charts with 90% threshold reference and dual logical/wall
  timestamps, master-detail Incidents workspace with 7 tabs (`Summary`, `Causal chain`,
  `Evidence`, `Hypotheses`, `Impact`, `Trace`, `Technical`) plus truthful 3-step HTTP 503
  abstention strip and smart evidence fact previews, dense Data Sources connection inventory,
  and table-driven Demo Lab separating `logiflow_writer` CLI from `custodian_reader` access.
- **Measured deltas vs `9810c51`:** CSS reduced `44.83 kB` → `33.14 kB` (`8.24 kB` → `6.90 kB`
  gzip, -26%); JS `363.01 kB` → `378.19 kB` (`105.27 kB` → `107.86 kB` gzip); Overview
  1440px live load `56 ms` FCP, `27 ms` DOMContentLoaded, `552` DOM nodes.
- **Verification:** `make check` passed (Ruff, mypy 51 files, 318 backend unit/security tests,
  TypeScript, 8 Vitest tests, Vite build, OpenAPI check, secret scan); `e2e/foundation.spec.ts`
  passed (2 passed, 1 skipped absent portable snapshot); Playwright visual QA verified zero
  console/page/request errors, zero unnamed buttons/inputs, zero overflow across 7 viewports
  (`1920`, `1440`, `1280`, `1024`, `768`, `390`, `360`), and second-pass visual inspection
  after fixing `observe.*` view truncation, safeguard grid lines, tab underline transition,
  and narrow mobile verification-history table columns.

Formal G06 remains **PARTIAL** pending independent Member 2 human usability review.
Phases 04, 05, and 07 remain **PARTIAL**; no commercial production readiness is claimed.
