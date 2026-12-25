import { useEffect, useState } from "react";
import { API_BASE } from "../../api/client";
import { RemediationWorkflowPanel } from "../../components/remediation/RemediationWorkflowPanel";
import { Button, Icons, Notice, Panel, StatusMark, Tag } from "../../components/ui/primitives";

type Envelope = {
  schema_version: string;
  manifest: {
    signal: string;
    provenance: string;
    files: { path: string; kind: string }[];
  };
  files: Record<string, string>;
};
type Workspace = {
  samples: { id: string; description: string }[];
  provider_mode: string;
};
type Investigation = {
  investigation: {
    investigation_id: string;
    state: string;
    request_count: number;
    tool_count: number;
    wall_ms: number | null;
    model_id: string;
  };
  report: {
    outcome: string;
    root_cause: {
      component: string;
      check_kind: string;
      expected?: unknown;
      observed?: unknown;
    } | null;
    confidence: { score: number };
    missing_evidence: string[];
    claims: unknown[];
    impact: unknown;
    alternatives?: unknown;
    limitations?: string[];
  } | null;
  trace: unknown[];
  tools: unknown[];
  provider: unknown[];
  model_outputs: unknown[];
};
async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}/judge${path}`, {
    ...init,
    credentials: "same-origin",
  });
  const value = await response.json();
  if (!response.ok)
    throw Error(
      value.error?.message ??
        value.detail ??
        `Request unavailable (HTTP ${response.status})`,
    );
  return value as T;
}
function download(name: string, content: unknown) {
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(content, null, 2)], { type: "application/json" }),
  );
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = name;
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export function ImportIncident({
  onOpenRetainedShowcase,
}: {
  onOpenRetainedShowcase?: () => void;
} = {}) {
  const [custom, setCustom] = useState(false);
  const [workspace, setWorkspace] = useState<Workspace | null>(null);
  const [input, setInput] = useState("");
  const [capability, setCapability] = useState("");
  const [preview, setPreview] = useState<Envelope | null>(null);
  const [result, setResult] = useState<Investigation | null>(null);
  const [job, setJob] = useState("");
  const [history, setHistory] = useState<
    { investigation_id: string; state: string; admission_kind?: string }[]
  >([]);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);
  const [wsTick, setWsTick] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setError("");
    request<Workspace>("/workspace", { signal: controller.signal })
      .then(setWorkspace)
      .catch((e: Error) => {
        if (!controller.signal.aborted) setError(e.message);
      });
    return () => controller.abort();
  }, [wsTick]);
  useEffect(() => {
    if (!workspace) return;
    const controller = new AbortController();
    request<{ items: typeof history }>("/investigations", {
      signal: controller.signal,
    })
      .then((v) => setHistory(v.items))
      .catch(() => {});
    return () => controller.abort();
  }, [workspace, job, result?.investigation.state]);
  useEffect(() => {
    if (!job) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    async function poll() {
      try {
        const value = await request<Investigation>(`/investigations/${job}`, {
          signal: controller.signal,
        });
        if (controller.signal.aborted) return;
        setResult(value);
        const active = ["queued", "running"].includes(
          value.investigation.state,
        );
        setBusy(active);
        setStatus(
          active
            ? `Investigation ${value.investigation.state} · ${value.investigation.tool_count} tools · ${value.investigation.request_count} provider operations`
            : `Investigation ${value.investigation.state}`,
        );
        if (active) timer = setTimeout(() => void poll(), 2000);
      } catch (e) {
        if (!controller.signal.aborted) {
          setError(
            e instanceof Error ? e.message : "Investigation status unavailable",
          );
          setBusy(false);
        }
      }
    }
    void poll();
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, [job]);
  function edit(value: string) {
    setStatus("");
    setInput(value);
    setPreview(null);
    setError("");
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
  async function start(sampleId?: string, validateOnly = false) {
    setError("");
    setBusy(true);
    try {
      const headers: Record<string, string> = {
        "Content-Type": "application/json",
      };
      let payload: unknown = { idempotency_key: crypto.randomUUID() };
      let path = `/samples/${sampleId}`;
      if (!sampleId) {
        if (!capability)
          throw Error("Enter the dedicated import access token.");
        if (new TextEncoder().encode(input).length > 7 * 1024 * 1024)
          throw Error("Import exceeds the 7 MiB transport limit.");
        const incident = JSON.parse(input) as Envelope;
        if (
          incident.schema_version !== "custodian-import-1" ||
          !incident.manifest ||
          !incident.files
        )
          throw Error(
            "Supply a custodian-import-1 envelope with manifest and files.",
          );
        headers["X-Import-Token"] = capability;
        payload = validateOnly
          ? incident
          : { idempotency_key: crypto.randomUUID(), incident };
        path = validateOnly ? "/validate" : "/import";
        setPreview(incident);
      }
      if (validateOnly) {
        await request(path, {
          method: "POST",
          headers,
          body: JSON.stringify(payload),
        });
        setStatus(
          "Schema, hashes and snapshot structure validated. Zero provider operations.",
        );
        setBusy(false);
      } else {
        const admitted = await request<{ investigation_id: string }>(path, {
          method: "POST",
          headers,
          body: JSON.stringify(payload),
        });
        setResult(null);
        setJob(admitted.investigation_id);
        setStatus("Investigation queued");
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Investigation unavailable");
      setBusy(false);
    }
  }
  async function cancel() {
    try {
      await request(`/investigations/${job}/cancel`, { method: "POST" });
      setStatus("Cancellation requested");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Cancellation unavailable");
    }
  }
  return (
    <section className="space-y-5 min-w-0">
      <header>
        <p className="text-xs text-[#576675]">
          External snapshots · read-only investigation
        </p>
        <h1 className="text-2xl font-semibold">Investigate an incident</h1>
        <div className="mt-2 flex flex-wrap items-center gap-2">
          <Tag>Autonomous AI · independent host verification</Tag>
          <Tag>Level 2 approval workflow · not_applied</Tag>
        </div>
        <p className="mt-2 text-sm text-[#576675]">
          Start a new provider-backed investigation or inspect the retained genuine
          case through the full 7-stage workflow. Evidence provenance, causal
          support and confidence are checked by the host. Sessions retain access
          for 24 hours.
        </p>
      </header>
      {onOpenRetainedShowcase && (
        <Panel className="border-[#B4D6D8] bg-[#F2F8F8] p-4 sm:p-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="min-w-0 space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <p className="text-[14px] font-semibold text-[#141E26]">
                  Explore the complete retained Level 2 workflow (no credentials or AI quota needed)
                </p>
                <StatusMark variant="tag" tone="ok">
                  Retained genuine case
                </StatusMark>
              </div>
              <p className="text-[12.5px] text-[#3F4E5E]">
                Abnormal signal → Verified RCA → Retained recommendation → Engineering assessment → Immutable approval package → Test-only decision history &amp; exports.
              </p>
            </div>
            <Button variant="primary" size="sm" onClick={onOpenRetainedShowcase}>
              Open retained Level 2 case →
            </Button>
          </div>
        </Panel>
      )}
      <Panel className="p-5 space-y-4">
        <fieldset disabled={busy}>
          <legend className="mb-2 text-sm font-semibold">Choose an incident source</legend>
          <div className="grid gap-3 sm:grid-cols-2">
            {[
              { value: false, label: "Try Sample Incident", detail: "No upload or access token needed" },
              { value: true, label: "Use Custom Incident Data", detail: "Upload or paste your own evidence" },
            ].map((option) => (
              <label
                key={option.label}
                className={`flex cursor-pointer items-start gap-3 rounded-lg border p-4 text-sm ${
                  custom === option.value
                    ? "border-[#0F6A6E] bg-[#ECF6F6]"
                    : "border-[#DDE3EA] bg-white"
                }`}
              >
                <input
                  type="radio"
                  name="incident-source"
                  checked={custom === option.value}
                  onChange={() => {
                    setCustom(option.value);
                    setError("");
                  }}
                  className="mt-1 accent-[#0F6A6E]"
                />
                <span>
                  <span className="block font-semibold">{option.label}</span>
                  <span className="mt-1 block text-xs text-[#576675]">{option.detail}</span>
                </span>
              </label>
            ))}
          </div>
        </fieldset>
        {!custom ? (
          <div className="space-y-3">
            <p className="text-sm">
              Choose a sample. The server supplies the evidence and authorized
              provider access.
            </p>
            {workspace?.samples.map((s) => (
              <Button
                key={s.id}
                disabled={busy}
                onClick={() => void start(s.id)}
              >
                {s.description}
              </Button>
            ))}
            {workspace && workspace.provider_mode !== "live" && (
              <Notice tone="warn">
                Live provider execution is currently unavailable on this server.
              </Notice>
            )}
          </div>
        ) : (
          <>
            <a
              className="text-sm underline"
              href={`${API_BASE}/import/schema/import`}
              download="import.schema.json"
            >
              Supported import schema
            </a>
            <div
              className="rounded-lg border border-dashed border-[#AEBCC5] p-6 text-sm"
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                if (!busy) void upload(e.dataTransfer.files);
              }}
            >
              <p>
                Drop an import JSON, or bundle.json together with its evidence
                files.
              </p>
              <label>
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
              />
            </label>
            <label className="block text-sm font-medium">
              Import access token
              <input
                aria-label="Import access token"
                type="password"
                autoComplete="off"
                className="mt-2 block w-full rounded-md border border-[#DDE3EA] p-2"
                value={capability}
                onChange={(e) => setCapability(e.target.value)}
              />
            </label>
            <p className="text-xs text-[#576675]">
              Dedicated import-only authorization, held in this screen’s memory.
              Keep provider keys and owner credentials private.
            </p>
            <div className="flex flex-wrap gap-3">
              <Button
                disabled={busy || !input || !workspace}
                onClick={() => void start(undefined, true)}
              >
                Validate evidence
              </Button>
              <Button
                variant="primary"
                disabled={busy || !input || !workspace}
                onClick={() => void start()}
              >
                Start AI investigation
              </Button>
            </div>
          </>
        )}
        {status && (
          <p role="status" className="text-sm">
            {status}
          </p>
        )}
        {busy && job && (
          <Button onClick={() => void cancel()}>Cancel investigation</Button>
        )}
        {error && (
          <Notice tone="error" role="alert">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span>{error}</span>
              {!workspace && (
                <Button size="sm" onClick={() => setWsTick((n) => n + 1)}>
                  {Icons.refresh}
                  Retry workspace
                </Button>
              )}
            </div>
          </Notice>
        )}
      </Panel>
      {custom && preview && (
        <Panel className="p-5 space-y-2">
          <h2 className="font-semibold">Incident and evidence preview</h2>
          <p className="text-sm break-words">{preview.manifest.signal}</p>
          <p className="text-xs">
            Supplied provenance · {preview.manifest.provenance}
          </p>
          <ul>
            {preview.manifest.files.map((f) => (
              <li className="text-sm break-all" key={f.path}>
                {f.path} · {f.kind}
              </li>
            ))}
          </ul>
        </Panel>
      )}
      {result && (
        <Panel className="p-5 space-y-4">
          <h2 className="text-lg font-semibold">
            {result.report?.outcome === "diagnosed"
              ? "Evidence-verified diagnosis"
              : result.report
                ? result.report.outcome === "dismissed"
                  ? "No incident in the verified captured scope"
                  : "Inconclusive investigation"
                : "Investigation in progress"}
          </h2>
          <p className="text-sm">
            {result.report?.root_cause
              ? `${result.report.root_cause.component} · ${result.report.root_cause.check_kind}`
              : "A diagnosis requires sufficient independently verified causal evidence."}
          </p>
          {result.report?.root_cause && (
            <p className="text-sm">
              Expected {JSON.stringify(result.report.root_cause.expected)} ·
              observed {JSON.stringify(result.report.root_cause.observed)}
            </p>
          )}
          {result.report && (
            <p className="font-medium">
              Host confidence {result.report.confidence.score}/100 ·
              uncalibrated evidence-strength heuristic
            </p>
          )}
          <p className="text-xs">
            {result.investigation.model_id} · {result.investigation.tool_count}{" "}
            tools · {result.investigation.request_count} provider operations ·{" "}
            {result.investigation.wall_ms === null
              ? "Running"
              : `${result.investigation.wall_ms} ms`}
          </p>
          {!!result.report?.missing_evidence.length && (
            <Notice tone="warn">
              Missing evidence · {result.report.missing_evidence.join(", ")}
            </Notice>
          )}
          {(
            [
              ["Verified claims and causal operands", result.report?.claims],
              ["Impact and first observed failure", result.report?.impact],
              ["Confidence and alternatives", result.report],
              ["Retrieved evidence and provenance", result.tools],
              ["Public investigation trace", result.trace],
              ["Actual provider usage", result.provider],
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
            <Button onClick={() => download("incident-report.json", result)}>
              Download JSON
            </Button>
            <a
              className="text-sm underline"
              href={`${API_BASE}/judge/investigations/${job}/report.txt`}
              target="_blank"
              rel="noreferrer"
            >
              Readable report
            </a>
            <Button
              onClick={() =>
                download("incident-trace.json", {
                  trace: result.trace,
                  tools: result.tools,
                  provider: result.provider,
                })
              }
            >
              Download trace
            </Button>
          </nav>
        </Panel>
      )}
      {result &&
        job &&
        !["queued", "running"].includes(result.investigation.state) && (
          <RemediationWorkflowPanel
            key={job}
            scope="imported"
            investigationId={job}
            investigationOutcome={result.report?.outcome ?? null}
            investigationState={result.investigation.state}
            providerMode={workspace?.provider_mode ?? null}
          />
        )}
      <Panel className="p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-semibold">This session’s investigations</h2>
          <span className="text-xs text-[#576675]">
            Isolated to your HttpOnly judge session cookie
          </span>
        </div>
        {history.length === 0 ? (
          <p className="text-sm text-[#576675]">
            No imported or sample investigations have been run in this session yet.
          </p>
        ) : (
          <div className="flex flex-wrap gap-2">
            {history.map((h) => (
              <Button
                key={h.investigation_id}
                disabled={busy}
                variant={job === h.investigation_id ? "primary" : "default"}
                onClick={() => setJob(h.investigation_id)}
              >
                {h.investigation_id.slice(0, 8)} · {h.state}
                {h.admission_kind ? ` (${h.admission_kind})` : ""}
              </Button>
            ))}
          </div>
        )}
      </Panel>
    </section>
  );
}
