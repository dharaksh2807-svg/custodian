import { useState } from "react";
import { IncidentsSection } from "../features/incidents/IncidentsSection";
import { PortableCases } from "../features/incidents/PortableCases";

/**
 * Backward-compatible wrapper rendering the Incidents & Portable Snapshots view.
 */
export function Dashboard() {
  const [selectedJob, setSelectedJob] = useState<string | null>(() => {
    const value = new URLSearchParams(location.search).get("investigation");
    return value && /^[a-f0-9-]{36}$/i.test(value) ? value : null;
  });

  return (
    <div className="space-y-5">
      <IncidentsSection
        selectedJobId={selectedJob}
        onSelectJob={setSelectedJob}
      />
      <PortableCases />
    </div>
  );
}
