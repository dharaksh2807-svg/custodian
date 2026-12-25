-- Inert review material and append-only decisions. Metadata privileges only.
CREATE TABLE app.approval_packages (
 package_id uuid PRIMARY KEY,
 investigation_id uuid NOT NULL REFERENCES app.investigations,
 origin text NOT NULL CHECK(origin IN ('native','imported')),
 principal text NOT NULL,
 assessment_id uuid NOT NULL REFERENCES app.remediation_assessments,
 policy_version text NOT NULL,
 revision int NOT NULL CHECK(revision>0),
 supersedes_package_id uuid UNIQUE,
 result jsonb NOT NULL CHECK(octet_length(result::text)<=2097152),
 result_sha256 char(64) NOT NULL CHECK(result_sha256 ~ '^[a-f0-9]{64}$'),
 created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(assessment_id,policy_version),
 UNIQUE(investigation_id,principal,revision),
 UNIQUE(package_id,investigation_id,principal),
 FOREIGN KEY(supersedes_package_id,investigation_id,principal)
  REFERENCES app.approval_packages(package_id,investigation_id,principal),
 CHECK((revision=1 AND supersedes_package_id IS NULL) OR
       (revision>1 AND supersedes_package_id IS NOT NULL)),
 CHECK((origin='native' AND principal='operator') OR (origin='imported' AND principal<>'operator')),
 CHECK(result->>'schema_version'='approval-package-1'),
 CHECK(result->>'package_id'=package_id::text),
 CHECK(result->>'revision'=revision::text),
 CHECK(result->'source'->>'assessment_id'=assessment_id::text),
 CHECK(result->'source'->>'investigation_id'=investigation_id::text),
 CHECK(result->'source'->>'origin'=origin),
 CHECK(result->'source'->>'policy_version'=policy_version),
 CHECK(result->>'status'='not_applied')
);
CREATE TABLE app.approval_decisions (
 decision_id uuid PRIMARY KEY,
 package_id uuid NOT NULL REFERENCES app.approval_packages,
 principal text NOT NULL,
 idempotency_key uuid NOT NULL,
 sequence int NOT NULL CHECK(sequence>0),
 previous_decision_id uuid UNIQUE,
 result jsonb NOT NULL CHECK(octet_length(result::text)<=2097152),
 result_sha256 char(64) NOT NULL CHECK(result_sha256 ~ '^[a-f0-9]{64}$'),
 decided_at timestamptz NOT NULL DEFAULT clock_timestamp(),
 UNIQUE(principal,idempotency_key),
 UNIQUE(package_id,sequence),
 UNIQUE(decision_id,package_id),
 FOREIGN KEY(previous_decision_id,package_id)
  REFERENCES app.approval_decisions(decision_id,package_id),
 CHECK((sequence=1 AND previous_decision_id IS NULL) OR
       (sequence>1 AND previous_decision_id IS NOT NULL)),
 CHECK(result->>'schema_version'='approval-decision-1'),
 CHECK(result->>'decision_id'=decision_id::text),
 CHECK(result->>'package_id'=package_id::text),
 CHECK(result->>'sequence'=sequence::text),
 CHECK(result->>'idempotency_key'=idempotency_key::text),
 CHECK(result->>'status'='not_applied')
);
GRANT SELECT,INSERT ON app.approval_packages,app.approval_decisions TO custodian_meta;
