import { useState } from "react";
import { ArrowUpRight, FileText } from "lucide-react";
import { api, type Source } from "./api";
import { AppShell } from "./components/app-shell";
import { TraceExplorer } from "./components/trace-explorer";
import { Modal } from "./components/modal";
import { SourceDrawer } from "./components/source-drawer";
import { Button } from "./components/ui/button";

export function TraceWorkspace() {
  const id = new URLSearchParams(location.search).get("session") ?? "";
  const valid =
    /^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(id);
  const [details, setDetails] = useState(false);
  const [knowledge, setKnowledge] = useState(false);
  const [source, setSource] = useState<Source | null>(null);
  const [error, setError] = useState("");
  function customer() {
    if (valid) localStorage.setItem("supportloop.session.v1", id);
    location.assign("/?mode=live");
  }
  async function openSource(sourceId: string, version?: number) {
    try {
      setSource(
        await api<Source>(
          `/api/sources/${sourceId}?session_id=${id}${version ? `&version=${version}` : ""}`,
        ),
      );
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Source unavailable.");
    }
  }
  return (
    <AppShell
      provenance="live"
      workspace="traces"
      title="Traces"
      history={[]}
      currentId={id}
      onOpen={customer}
      onNew={customer}
      onCustomer={customer}
      onTraces={() => document.getElementById("trace-heading")?.focus()}
      onKnowledge={() => setKnowledge(true)}
      onDetails={() => setDetails(true)}
      onHelp={() => setDetails(true)}
      onInspect={() => setDetails(true)}
    >
      <div className="conversation-header">
        <div>
          <div className="eyebrow">SESSION OBSERVABILITY</div>
          <h1 id="trace-heading" tabIndex={-1}>
            See what happened.
          </h1>
          <p>Recorded execution. Verified evidence. Safe to replay.</p>
        </div>
        <Button variant="outline" onClick={customer}>
          <ArrowUpRight size={16} /> Customer view
        </Button>
      </div>
      <div className="trace-workspace-body">
        {error && (
          <p role="alert" className="ticket-error">
            {error}
          </p>
        )}
        {valid ? (
          <TraceExplorer
            sessionId={id}
            onSource={(sourceId, version) => void openSource(sourceId, version)}
          />
        ) : (
          <div className="trace-empty">
            <h2>Choose an owned conversation first</h2>
            <p>
              Open Traces from the customer workspace. A URL alone grants no
              access.
            </p>
            <Button onClick={customer}>Open customer workspace</Button>
          </div>
        )}
      </div>
      {details && (
        <Modal title="Session trace scope" onClose={() => setDetails(false)}>
          <p className="modal-description">
            This view extends the conversation inspector. Every request requires
            your private owner cookie and an unexpired current session
            generation. It offers no global engineering or staff access.
            Recorded replay uses separate GET-only routes; the original SSE
            reconnect route can resume pending work and is never used here.
          </p>
          <p className="fine-print">
            Trace reference equals the recorded run UUID. Event sequence and
            timestamps are stored; new durations use a process-scoped monotonic
            clock. Missing or incompatible clock measurements stay unavailable.
            Records expire through the original session cleanup.
          </p>
        </Modal>
      )}
      {knowledge && (
        <Modal
          title="Public support guides"
          onClose={() => setKnowledge(false)}
        >
          {["BILL-1", "GUIDE-1"].map((sourceId) => (
            <button
              key={sourceId}
              className="knowledge-option"
              onClick={() => void openSource(sourceId)}
            >
              <FileText size={20} />
              {sourceId}
            </button>
          ))}
        </Modal>
      )}
      {source && (
        <SourceDrawer source={source} onClose={() => setSource(null)} />
      )}
    </AppShell>
  );
}
