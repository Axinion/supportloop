import { BookOpen, CalendarDays, FileCheck2 } from "lucide-react";
import type { Source } from "../api";
import { Modal } from "./modal";

export function SourceDrawer({
  source,
  fixture,
  onClose,
}: {
  source: Source;
  fixture?: boolean;
  onClose: () => void;
}) {
  return (
    <Modal title="Source evidence" drawer onClose={onClose}>
      <div className="source-content">
        <div className="source-icon">
          <BookOpen size={25} />
        </div>
        <span className="eyebrow">
          {fixture ? "PUBLIC FIXTURE SOURCE" : "AUTHORIZED SOURCE"}
        </span>
        <h3>{source.title}</h3>
        <div className="source-meta">
          <span>{source.id}</span>
          <span>Version {source.version}</span>
          <span>{source.tier === "public" ? "Public" : source.tier}</span>
        </div>
        <div className="source-divider" />
        <h4>{source.section}</h4>
        <blockquote>{source.text}</blockquote>
        <div className="source-facts">
          <p>
            <CalendarDays size={16} />
            Effective {source.effective_from}
            {source.effective_to
              ? ` through ${source.effective_to} (exclusive)`
              : " · current in fixture"}
          </p>
          <p>
            <FileCheck2 size={16} />
            {fixture
              ? "Bundled canonical excerpt · no live retrieval"
              : "Server-authorized source and version"}
          </p>
        </div>
        <p className="source-note">
          Fictional LoopDesk policy. Decisions use the fixture date November 28,
          2026. Session expiry uses the real clock.
        </p>
      </div>
    </Modal>
  );
}
