import { API_BASE, ApiClientError } from "./client";
import type {
  ApprovalExportRecord,
  ApprovalPackageRecord,
  AssessmentRecord,
  CreatePackagePayload,
  HumanDecisionRecord,
  PackageVersionSummary,
  RecommendationRecord,
  RemediationScope,
  ReviewStateRecord,
  SubmitDecisionPayload,
} from "../types/remediation";

export interface RemediationRequestOptions {
  /** Held strictly in React memory for native operator-authenticated requests. */
  operatorToken?: string;
  signal?: AbortSignal;
}

function basePath(scope: RemediationScope, investigationId: string): string {
  const id = encodeURIComponent(investigationId);
  return scope === "imported"
    ? `${API_BASE}/judge/investigations/${id}`
    : `${API_BASE}/investigations/${id}`;
}

function buildHeaders(
  scope: RemediationScope,
  options?: RemediationRequestOptions,
  hasJsonBody = false,
): Record<string, string> {
  const headers: Record<string, string> = {};
  if (hasJsonBody) headers["Content-Type"] = "application/json";
  if (scope === "native" && options?.operatorToken?.trim()) {
    headers["X-Operator-Token"] = options.operatorToken.trim();
  }
  return headers;
}

async function parseError(response: Response): Promise<ApiClientError> {
  const requestId = response.headers.get("X-Request-ID");
  let message = `Request unavailable (HTTP ${response.status})`;
  let code: string | null = null;
  try {
    const body = (await response.json()) as {
      error?: { message?: string; code?: string };
      detail?: string;
    };
    if (body?.error?.message) message = body.error.message;
    else if (typeof body?.detail === "string") message = body.detail;
    if (body?.error?.code) code = body.error.code;
  } catch {
    /* keep fallback HTTP message */
  }
  return new ApiClientError(message, response.status, requestId, code);
}

async function requestJson<T>(
  url: string,
  scope: RemediationScope,
  init: { method?: "GET" | "POST"; body?: unknown },
  options?: RemediationRequestOptions,
): Promise<{ data: T; packageSha256: string | null }> {
  const hasBody = init.body !== undefined;
  const response = await fetch(url, {
    method: init.method ?? "GET",
    credentials: "same-origin",
    headers: {
      Accept: "application/json",
      ...buildHeaders(scope, options, hasBody),
    },
    body: hasBody ? JSON.stringify(init.body) : undefined,
    signal: options?.signal,
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  const packageSha256 = response.headers.get("X-Package-SHA256");
  const data = (await response.json()) as T;
  return { data, packageSha256 };
}

function asArray<T>(value: unknown): T[] {
  return Array.isArray(value) ? (value as T[]) : [];
}

export async function listRecommendations(
  scope: RemediationScope,
  investigationId: string,
  options?: RemediationRequestOptions,
): Promise<RecommendationRecord[]> {
  const { data } = await requestJson<unknown>(
    `${basePath(scope, investigationId)}/recommendations`,
    scope,
    {},
    options,
  );
  return asArray<RecommendationRecord>(data);
}

export async function generateRecommendation(
  scope: RemediationScope,
  investigationId: string,
  idempotencyKey: string,
  verificationId: string | null,
  options?: RemediationRequestOptions,
): Promise<RecommendationRecord> {
  const payload =
    scope === "imported" || !verificationId
      ? { idempotency_key: idempotencyKey }
      : { idempotency_key: idempotencyKey, verification_id: verificationId };
  const { data } = await requestJson<RecommendationRecord>(
    `${basePath(scope, investigationId)}/recommendations`,
    scope,
    { method: "POST", body: payload },
    options,
  );
  return data;
}

export async function listAssessments(
  scope: RemediationScope,
  investigationId: string,
  recommendationId: string,
  options?: RemediationRequestOptions,
): Promise<AssessmentRecord[]> {
  const { data } = await requestJson<unknown>(
    `${basePath(scope, investigationId)}/recommendations/${encodeURIComponent(recommendationId)}/assessments`,
    scope,
    {},
    options,
  );
  return asArray<AssessmentRecord>(data);
}

export async function generateAssessment(
  scope: RemediationScope,
  investigationId: string,
  recommendationId: string,
  options?: RemediationRequestOptions,
): Promise<AssessmentRecord> {
  const { data } = await requestJson<AssessmentRecord>(
    `${basePath(scope, investigationId)}/recommendations/${encodeURIComponent(recommendationId)}/assessments`,
    scope,
    { method: "POST" },
    options,
  );
  return data;
}

export async function listPackageVersions(
  scope: RemediationScope,
  investigationId: string,
  options?: RemediationRequestOptions,
): Promise<PackageVersionSummary[]> {
  const { data } = await requestJson<unknown>(
    `${basePath(scope, investigationId)}/approval-packages`,
    scope,
    {},
    options,
  );
  return asArray<PackageVersionSummary>(data);
}

export async function createApprovalPackage(
  scope: RemediationScope,
  investigationId: string,
  payload: CreatePackagePayload,
  options?: RemediationRequestOptions,
): Promise<{ pkg: ApprovalPackageRecord; sha256: string | null }> {
  const { data, packageSha256 } = await requestJson<ApprovalPackageRecord>(
    `${basePath(scope, investigationId)}/approval-packages`,
    scope,
    { method: "POST", body: payload },
    options,
  );
  return { pkg: data, sha256: packageSha256 };
}

export async function getApprovalPackage(
  scope: RemediationScope,
  investigationId: string,
  packageId: string,
  options?: RemediationRequestOptions,
): Promise<{ pkg: ApprovalPackageRecord; sha256: string | null }> {
  const { data, packageSha256 } = await requestJson<ApprovalPackageRecord>(
    `${basePath(scope, investigationId)}/approval-packages/${encodeURIComponent(packageId)}`,
    scope,
    {},
    options,
  );
  return { pkg: data, sha256: packageSha256 };
}

export async function getReviewState(
  scope: RemediationScope,
  investigationId: string,
  packageId: string,
  options?: RemediationRequestOptions,
): Promise<ReviewStateRecord> {
  const { data } = await requestJson<ReviewStateRecord>(
    `${basePath(scope, investigationId)}/approval-packages/${encodeURIComponent(packageId)}/review`,
    scope,
    {},
    options,
  );
  return data;
}

export async function getDecisionHistory(
  scope: RemediationScope,
  investigationId: string,
  packageId: string,
  options?: RemediationRequestOptions,
): Promise<HumanDecisionRecord[]> {
  const { data } = await requestJson<unknown>(
    `${basePath(scope, investigationId)}/approval-packages/${encodeURIComponent(packageId)}/decisions`,
    scope,
    {},
    options,
  );
  return asArray<HumanDecisionRecord>(data);
}

export async function getApprovalExport(
  scope: RemediationScope,
  investigationId: string,
  packageId: string,
  options?: RemediationRequestOptions,
): Promise<{ exportData: ApprovalExportRecord; sha256: string }> {
  const { data, packageSha256 } = await requestJson<ApprovalExportRecord>(
    `${basePath(scope, investigationId)}/approval-packages/${encodeURIComponent(packageId)}/export.json`,
    scope,
    {},
    options,
  );
  return { exportData: data, sha256: packageSha256 ?? data.package_sha256 };
}

export async function submitHumanDecision(
  scope: RemediationScope,
  investigationId: string,
  packageId: string,
  payload: SubmitDecisionPayload,
  options?: RemediationRequestOptions,
): Promise<HumanDecisionRecord> {
  const { data } = await requestJson<HumanDecisionRecord>(
    `${basePath(scope, investigationId)}/approval-packages/${encodeURIComponent(packageId)}/decisions`,
    scope,
    { method: "POST", body: payload },
    options,
  );
  return data;
}

export async function downloadPackageExport(
  scope: RemediationScope,
  investigationId: string,
  packageId: string,
  format: "json" | "md",
  options?: RemediationRequestOptions,
): Promise<{ filename: string; sha256: string | null }> {
  const ext = format === "json" ? "json" : "md";
  const url = `${basePath(scope, investigationId)}/approval-packages/${encodeURIComponent(packageId)}/export.${ext}`;
  const response = await fetch(url, {
    method: "GET",
    credentials: "same-origin",
    headers: {
      Accept: format === "json" ? "application/json" : "text/markdown",
      ...buildHeaders(scope, options, false),
    },
    signal: options?.signal,
  });
  if (!response.ok) {
    throw await parseError(response);
  }
  const sha256 = response.headers.get("X-Package-SHA256");
  const blob = await response.blob();
  const filename = `custodian-package-${packageId}.${ext}`;
  const objectUrl = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = objectUrl;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
  return { filename, sha256 };
}
