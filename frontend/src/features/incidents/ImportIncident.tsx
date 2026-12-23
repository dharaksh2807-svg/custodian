import { useState } from "react";
import { API_BASE } from "../../api/client";
import { Button, Notice, Panel, Tag } from "../../components/ui/primitives";
import { PortableCases } from "./PortableCases";

type Envelope = {
  schema_version: string;
  manifest: {
    signal: string;
    provenance: string;
    files: { path: string; kind: string }[];
  };
  files: Record<string, string>;
};
type Assessment = {
  case_id: string;
  outcome: string;
  root_cause: { component: string; check_kind: string } | null;
  confidence: {
    selection: string;
    candidates: {
      score: number;
      contributions: unknown;
      blocking_gates: string[];
    }[];
  };
  claims: unknown[];
  missing_evidence: string[];
  evidence: { observations: unknown[] };
  impact: unknown;
  hypotheses: unknown[];
  limitations: string[];
  trace: unknown[];
};
function download(name: string, content: string, type = "application/json") {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export function ImportIncident() {
  const [input, setInput] = useState("");
  const [capability, setCapability] = useState("");
  const [preview, setPreview] = useState<Envelope | null>(null);
  const [result, setResult] = useState<Assessment | null>(null);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const [historyKey, setHistoryKey] = useState(0);
  function edit(value: string) {
    setStatus("");
    setInput(value);
    setPreview(null);
    setResult(null);
    setError("");
  }
  async function sample(name: string) {
    try {
      const response = await fetch(`${API_BASE}/import/sample/${name}`);
      if (!response.ok) throw Error("Sample unavailable");
      const value = (await response.json()) as Envelope;
      edit(JSON.stringify(value, null, 2));
      setPreview(value);
    } catch {
      setError(
        "Sample unavailable. Retry or use the repository example files.",
      );
    }
  }
  async function upload(files: FileList | File[]) {
    try {
      const list = Array.from(files);
      if (!list.length) return;
      if (list.length > 11 || list.some((f) => f.size > 7 * 1024 * 1024))
        throw Error(
          "Select one import JSON, or bundle.json plus up to ten evidence files.",
        );
      if (list.length === 1) {
        edit(await list[0]!.text());
        return;
      }
      const manifest = list.find((f) => f.name === "bundle.json");
      if (!manifest)
        throw Error(
          "Multi-file upload requires bundle.json and every referenced evidence file.",
        );
      if (new Set(list.map((f) => f.name)).size !== list.length)
        throw Error("Duplicate file names are not allowed.");
      const evidence: Record<string, string> = {};
      for (const file of list.filter((f) => f !== manifest)) {
        if (file.size > 65536)
          throw Error("Each evidence file must be at most 64 KiB.");
        evidence[file.name] = await file.text();
      }
      edit(
        JSON.stringify(
          {
            schema_version: "custodian-import-1",
            manifest: JSON.parse(await manifest.text()),
            files: evidence,
          },
          null,
          2,
        ),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Invalid upload");
    }
  }
  async function investigate(save: boolean) {
    setError("");
    setResult(null);
    try {
      if (!capability)
        throw Error(
          "Enter the dedicated import capability. The owner provisions it with scripts/authorize_import.py.",
        );
      if (new TextEncoder().encode(input).length > 7 * 1024 * 1024)
        throw Error("Import exceeds the 7 MiB transport limit.");
      const parsed = JSON.parse(input) as Envelope;
      if (
        !parsed.manifest ||
        !parsed.files ||
        parsed.schema_version !== "custodian-import-1"
      )
        throw Error(
          "Supply a custodian-import-1 envelope with manifest and files. A manifest alone contains no evidence.",
        );
      setBusy(true);
      setStatus(
        save
          ? "Validating hashes, collecting snapshots and verifying causal evidence…"
          : "Validating schema, hashes and evidence bindings…",
      );
      const response = await fetch(
        `${API_BASE}/import/investigate?save=${save}`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-Import-Token": capability,
          },
          body: input,
        },
      );
      const value = await response.json();
      if (!response.ok)
        throw Error(
          typeof value.detail === "string"
            ? value.detail
            : "Import failed. Check the schema and required evidence files.",
        );
      setPreview(parsed);
      setResult(value as Assessment);
      setStatus(
        save
          ? "Investigation completed and appended to history."
          : "Validation completed. Preview result has not been saved.",
      );
      if (save) setHistoryKey((k) => k + 1);
    } catch (e) {
      setError(
        e instanceof SyntaxError
          ? "Malformed JSON. Check quoting, commas and braces."
          : e instanceof Error
            ? e.message
            : "Import unavailable",
      );
      setStatus("");
    } finally {
      setBusy(false);
    }
  }
  const score = result?.confidence.candidates[0]?.score ?? 0;
  return (
    <section className="space-y-5 min-w-0">
      <header>
        <p className="text-xs text-[#576675]">
          External snapshots · read-only analysis
        </p>
        <h1 className="text-2xl font-semibold">Import Incident</h1>
        <div className="mt-2">
          <Tag>Deterministic Evidence Verification</Tag>
        </div>
        <p className="mt-2 text-sm text-[#576675]">
          Supply an approved snapshot bundle. The existing host verifier checks
          evidence and abstains when support is insufficient. Zero provider
          requests.
        </p>
      </header>
      <Panel className="p-5 space-y-4">
        <div className="flex flex-wrap gap-3">
          <Button
            disabled={busy}
            onClick={() => void sample("warehouse-quorum")}
          >
            Load sample incident
          </Button>
          <Button
            disabled={busy}
            onClick={() => void sample("unfamiliar-cache")}
          >
            Load unfamiliar cache
          </Button>
          <a
            className="text-sm text-[#0F6A6E] underline"
            href={`${API_BASE}/import/sample/warehouse-quorum`}
            download="warehouse-quorum.import.json"
          >
            Download sample bundle
          </a>
          <a
            className="text-sm text-[#0F6A6E] underline"
            href={`${API_BASE}/import/schema/import`}
            download="import.schema.json"
          >
            Download schema
          </a>
          <a
            className="text-sm text-[#0F6A6E] underline"
            href={`${API_BASE}/import/schema/telemetry`}
            download="telemetry.schema.json"
          >
            Telemetry schema
          </a>
        </div>
        <div
          className="rounded-lg border border-dashed border-[#AEBCC5] p-6 text-sm"
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            if (!busy) void upload(e.dataTransfer.files);
          }}
        >
          <p>
            Drop import JSON here, or select bundle.json together with all
            evidence files.
          </p>
          <label className="mt-3 inline-block text-[#0F6A6E] font-medium">
            Browse files
            <input
              disabled={busy}
              className="block mt-2 max-w-full text-xs"
              type="file"
              multiple
              onChange={(e) => {
                if (e.target.files) void upload(e.target.files);
                e.target.value = "";
              }}
            />
          </label>
        </div>
        <label className="block text-sm font-medium">
          Paste JSON
          <textarea
            aria-label="Paste JSON"
            disabled={busy}
            className="mt-2 w-full rounded-md border border-[#DDE3EA] p-3 font-mono text-xs"
            rows={10}
            value={input}
            onChange={(e) => edit(e.target.value)}
            placeholder='{"schema_version":"custodian-import-1","manifest":{…},"files":{"telemetry.json":"…"}}'
          />
        </label>
        <label className="block text-sm font-medium">
          Import capability
          <input
            aria-label="Import capability"
            type="password"
            autoComplete="off"
            className="mt-2 block w-full rounded-md border border-[#DDE3EA] p-2"
            value={capability}
            onChange={(e) => {
              setCapability(e.target.value);
              setError("");
            }}
          />
        </label>
        <p className="text-xs text-[#576675]">
          Dedicated import-only authorization. Kept in this screen's memory.
          Never enter provider keys or owner credentials.
        </p>
        <div className="flex flex-wrap gap-3">
          <Button
            disabled={busy || !input}
            onClick={() => void investigate(false)}
          >
            Validate & Preview
          </Button>
          <Button
            variant="primary"
            disabled={busy || !input}
            onClick={() => void investigate(true)}
          >
            Validate & Investigate
          </Button>
        </div>
        {status && (
          <p role="status" className="text-sm">
            {status}
          </p>
        )}
        {error && (
          <Notice tone="error" role="alert">
            {error}
          </Notice>
        )}
      </Panel>
      {preview && (
        <Panel className="p-5 space-y-2">
          <h2 className="font-semibold">Incident and evidence preview</h2>
          <p className="text-sm break-words">{preview.manifest.signal}</p>
          <p className="text-xs">
            Supplied provenance · {preview.manifest.provenance} · Original
            hashes checked before masking
          </p>
          <ul className="text-sm">
            {preview.manifest.files.map((f) => (
              <li className="break-all" key={f.path}>
                {f.path} · {f.kind}
              </li>
            ))}
          </ul>
        </Panel>
      )}
      {result && (
        <Panel className="p-5 space-y-4">
          <h2 className="text-lg font-semibold">
            {result.outcome === "diagnosed"
              ? "Verified bound precondition failure"
              : "Inconclusive — no verified root cause"}
          </h2>
          <p className="text-sm">
            {result.root_cause
              ? `${result.root_cause.component} · ${result.root_cause.check_kind}`
              : "Evidence does not support a selected cause."}
          </p>
          <p className="font-medium">
            Host confidence {score}/100 · evidence-strength heuristic
          </p>
          <p className="text-sm">
            {result.confidence.selection}. Mechanism, temporal ordering,
            dependencies, controls and rivals govern selection.
          </p>
          {result.missing_evidence.length > 0 && (
            <Notice tone="warn">
              Missing evidence · {result.missing_evidence.join(", ")}
            </Notice>
          )}
          {(
            [
              ["Supporting evidence and claim operands", result.claims],
              [
                "Confidence explanation, contradictions and gates",
                result.confidence,
              ],
              ["Affected components and impact", result.impact],
              ["Hypotheses", result.hypotheses],
              ["Captured evidence and provenance", result.evidence],
              ["Trace", result.trace],
              ["Limitations", result.limitations],
            ] as [string, unknown][]
          ).map(([label, value]) => (
            <details key={label}>
              <summary className="cursor-pointer text-sm font-medium">
                {label}
              </summary>
              <pre className="mt-2 max-h-80 overflow-auto whitespace-pre-wrap break-all text-xs">
                {JSON.stringify(value, null, 2)}
              </pre>
            </details>
          ))}
          <nav className="flex flex-wrap gap-3">
            <Button
              onClick={() =>
                download(
                  "incident-report.json",
                  JSON.stringify(result, null, 2),
                )
              }
            >
              Download JSON
            </Button>
            <Button
              onClick={() =>
                download(
                  "incident-report.txt",
                  "CUSTODIAN — Deterministic Evidence Verification\n\n" +
                    JSON.stringify(result, null, 2),
                  "text/plain",
                )
              }
            >
              Readable report
            </Button>
            <Button
              onClick={() =>
                download(
                  "incident-trace.json",
                  JSON.stringify(result.trace, null, 2),
                )
              }
            >
              Download trace
            </Button>
          </nav>
        </Panel>
      )}
      <div>
        <h2 className="mb-3 font-semibold">Imported incident history</h2>
        <PortableCases key={historyKey} />
      </div>
    </section>
  );
}
