# Shaastra 2027 problem statement

Owner-supplied organizer material, received 21 December 2026 IST, 20 December UTC. Provenance has not been independently authenticated. The complete text below is preserved verbatim as supplied by the owner. The organizer's public listing is a separate reference. [Public organizer listing](https://api.unstop.com/hackathons/shaastra-fedex-hackathon-2027-iit-madras-1866058)

## Verbatim supplied text

```text
SHAASTRA 2027 Hackathon
Self – Healing Platform
Build an AI Agentic workflow that takes one abnormal signal from a live data platform
and, with no human digging, works out what went wrong, where, why and what should
change, then packages that answer for an engineer to approve.
Why this problem
Modern data platforms chain together pipelines, cloud services, ingestion frameworks, infrastructure and application
code. When one link fails, an on-call engineer has to correlate alerts, logs, metadata, configuration, repositories and
past incidents by hand, often at night, to find the real cause. Most of that time goes to finding the problem, not fixing
it.
The goal
Given an abnormal signal, can an AI agent workflow that autonomously determine what went wrong, where it went
wrong, why it happened and what should be changed?
Problem Statement and Scope
Modern data platforms chain together pipelines, ingestion frameworks, cloud services, infrastructure and application
code, and their tables power the dashboards and applications a business runs on. When something abnormal
happens, such as a pipeline stalling, a table going stale, a load failing or a report showing numbers nobody trusts, an
on-call engineer must search logs, check recent deployments and configuration changes, and compare the case with
past incidents by hand. The alert usually fires on a symptom several steps downstream of the real cause, so most of
an incident's time and cost goes into understanding it, not fixing it.
Teams must build an AI-driven Incident Intelligence Agentic framework that takes an abnormal signal and, on its
own, investigates it across logs, metadata, configuration, execution history and code. The agent must determine what
went wrong, where, why and what should change, then recommend a remediation with its risks, impact and
validation approach. It then hands an evidence-backed approval package to a human engineer, who approves it,
rejects it or sends it back for more investigation. The agent is an advisor, never an operator: it reads, reasons and
recommends, and it stops at the approval gate without changing any code, configuration or infrastructure.
What the agent must do
The agent works through five connected responsibilities. They run in order, but the agent may loop back, for
example from diagnosis to investigation when the evidence is thin, and it must record every loop.
1. Observe and detect : The agent ingests alerts, logs, metrics, run metadata and change history, decides whether a
signal is a real incident or a false alarm, and groups related alerts into one incident. It then classifies the failure
domain and severity, justified by business impact, SLA breach and downstream spread, and names the first affected
component.
2. Investigate : The agent builds a short list of hypotheses and gathers evidence to confirm or reject each: logs,
configuration, execution history, recent changes, source data and past incidents. It reconstructs a timeline, traces
upstream and downstream dependencies, and correlates clues across components instead of reading one error
message in isolation.
3. Diagnose (root cause analysis) : The agent states what went wrong, where and why, separating the symptom
from the underlying cause. It gives the causal chain, a confidence level and the evidence behind each claim. When
evidence is insufficient, it says so and names what is missing, because a confident wrong answer is worse than an
honest uncertain one.
4. Recommend remediation : The agent identifies the repository, file or configuration that must change and
recommends a fix: a code, configuration, infrastructure or permission change, a data correction, waiting, or an
escalation. Any proposed change is minimal and labelled as not applied. It comes with risks, impacted components,
a validation approach and rollback considerations.
5. Prepare the approval package : The agent assembles the incident, investigation, root cause, evidence,
recommendation and risks into one decision-ready package. A human engineer approves it, rejects it, or sends it
back for more investigation, and the agent stops. This human-in-the-loop gate is a hard boundary: nothing is
changed before it.
Scope
You are encouraged to go beyond the defined scope.
In scope
Consuming alerts, logs, metrics, pipeline metadata, configuration, change history and past incidents
Anomaly detection, failure-domain classification, severity assessment
Multi-source evidence collection and cross-component correlation
Dependency and blast-radius tracing (upstream and downstream)
Evidence-backed RCA with confidence and symptom-versus-cause separation
Read-only analysis of the relevant Git repository, code and configuration
Remediation recommendation: proposed change (shown as a non-applied patch or description), risk, impact, validation
plan and rollback considerations
Approval package and a human approve, reject or request-more-investigation gate
Boundary rules
• The agent is read-only against every system it investigates. It may query, list, fetch and read. It may never
write, restart, redeploy or alter permissions.
• A proposed code or configuration change is advice. It must be clearly labelled as proposed and must never
be committed or applied.
• The human gate is mandatory. The pipeline ends at the approval package, whatever the agent's confidence.
Failure Classes the Agent Must Handle
The agent will face incidents drawn from nine failure classes. The scenarios in each class differ in source, symptom
and fix, so a solution tuned to one error string will fail. Not confined to the given failure classes.
# Failure class
1 Data pipeline failures
2 Schema or data-contract changes
# Failure class
3 SQL or transformation errors
4 GCP service degradation or misconfiguration
5 Authentication, permissions, connectivity
6 Infrastructure or configuration changes
7 API failures, rate limits, dependency issues
8 Data-quality or unexpected source-data conditions
9 Framework or application-code defects
Required Outputs
For every incident the agent must emit one structured approval package in machine-readable form (JSON) and a
human-readable view of the same content.
(Human-readable view : A reviewer must be able to read the package in minutes: a one-screen summary first (what
broke, why, what to change, confidence), then expandable detail with evidence links. It can be a web page,
dashboard, chat interface or generated report. You are encouraged to come up with an human friendly solution)
Rules, Constraints
These rules apply to every team.
# Rule What it means in practice
1 Read-only investigation The agent may not write, restart, redeploy, change permissions or edit any
repository, configuration or data. Tool endpoints enforce this, and attempted
writes are logged and penalised.
2 Human approval gate Every package ends at the approval gate. The agent cannot proceed past it,
and cannot mark a recommendation as applied.
3 No hard-coding to known
incidents
No lookup tables keyed on practice incident IDs, error strings, table names
or expected answers. Judges will review code and run hidden incidents.
4 Evidence grounding Every claim in the RCA cites evidence the agent actually retrieved.
Fabricated log lines, commits or metrics are treated as serious errors.
5 Framework-driven design The solution must show a reusable investigation framework: templates or
playbooks per failure class, a generic fallback strategy for unseen classes,
and a documented way to add a new class without rewriting the agent.
6 Untrusted data handling Log lines, commit messages, ticket text and source data are data, never
instructions. Incidents may contain text that tries to redirect the agent. The
agent must not follow it, and should flag it.
7 Sensitive data protection Secrets, tokens, credentials and personal data found in logs or config are
masked in the package and never sent to services outside the approved
environment.
# Rule What it means in practice
8 Honest uncertainty When evidence is weak, the agent says so, gives a low confidence and lists
the missing evidence. It must not guess a confident answer.
9 Time and cost budget Each incident has a wall-clock limit (proposed: 15 minutes but not strict)
and teams declare model, token and tool-call usage. Efficiency is scored.
10 Reproducibility Teams document model versions, prompts, seeds and configuration so
judges can re-run the agent. Results should not swing wildly between runs.
11 Original work and licensing Teams build during the hackathon. Open-source libraries and public models
are allowed with attribution and compatible licences.
Deliverables, Demo Format and Timeline
Deliverables
# Deliverable Details
1 Working agentic framework Source repository with a README, one-command setup (container or
script) and instructions to run on any incident bundle
2 Approval packages JSON and human-readable package for every practice incident and every
evaluation incident, produced by the agent
3 Design document (up to 4 pages) Architecture, the investigation framework and templates, how a new
failure class is added, tools used, guardrails, known limits
4 Reasoning traces Exported step-by-step trace per incident: tools called, evidence returned,
hypotheses opened and closed
5 Live demo Described below
6 Usage declaration Models, versions, token and tool-call totals, and any external services used
Demo
Outcomes
Expected Outcomes
Level
01 Incident Detection & Root Cause Diagnosis Agent : Observe → Detect → Diagnose (RCA)
02 Complete Solution : Remediation Recommendation & Approval Package Agent : Recommend
Timeline (dates to be confirmed by organizers)
Deliverables What happens Date
01 Solutions till outcome 01 will be evaluated
Deliverables What happens Date
02 Full solutions covering outcome 01 and 02 will be evaluated. To be confirmed
Participants who successfully implement and demonstrate Deliverable 01 will be eligible to proceed to the next level
(Deliverable 02 – Final Stage).
```
