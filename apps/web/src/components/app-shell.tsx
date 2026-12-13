import {
  ArrowLeftRight,
  BookOpen,
  ChevronDown,
  CircleHelp,
  Code2,
  Command,
  Layers3,
  Inbox,
  Activity,
  FlaskConical,
  Menu,
  MessageSquare,
  Monitor,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  Search,
  Settings2,
  ShieldCheck,
  Sun,
} from "lucide-react";
import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import { readSetting, writeSetting, type HistoryEntry } from "../history";
import { applyTheme, readTheme, saveTheme, type Theme } from "../theme";
import { Modal } from "./modal";
import { Button } from "./ui/button";

type Props = {
  children: ReactNode;
  provenance: "live" | "fixture" | "artifact";
  title: string;
  history: HistoryEntry[];
  currentId?: string;
  workspace?: "customer" | "agent" | "traces" | "evaluation";
  onAgent?: () => void;
  onCustomer?: () => void;
  onTraces?: () => void;
  locked?: boolean;
  onOpen: (id: string) => void;
  onNew: () => void;
  onKnowledge: () => void;
  onDetails: () => void;
  onHelp: () => void;
  onInspect: () => void;
  inspectOpen?: boolean;
  inspectRef?: React.Ref<HTMLButtonElement>;
};

export function AppShell(p: Props) {
  const [collapsed, setCollapsed] = useState(
    readSetting("supportloop.sidebar.v1") === "collapsed",
  );
  const [mobile, setMobile] = useState(false);
  const [palette, setPalette] = useState(false);
  const [settings, setSettings] = useState(false);
  const [switchMode, setSwitchMode] = useState(false);
  const [theme, setTheme] = useState<Theme>(readTheme);
  const [search, setSearch] = useState("");
  const [query, setQuery] = useState("");
  const navButton = useRef<HTMLButtonElement>(null);
  const searchId = useId();
  useEffect(() => {
    applyTheme(theme);
    const media = matchMedia("(prefers-color-scheme: dark)");
    const update = () => applyTheme(theme);
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, [theme]);
  useEffect(() => {
    const key = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
        if (document.querySelector("dialog[open]")) return;
        event.preventDefault();
        setQuery("");
        setPalette(true);
      }
    };
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, []);
  useEffect(() => {
    if (!mobile) return;
    const media = matchMedia("(min-width: 768px)");
    const update = () => {
      if (media.matches) setMobile(false);
    };
    media.addEventListener("change", update);
    return () => media.removeEventListener("change", update);
  }, [mobile]);
  const choose = (action: () => void) => {
    setMobile(false);
    action();
  };
  const items = p.history.filter((x) =>
    `${x.title} ${x.customer}`.toLowerCase().includes(search.toLowerCase()),
  );
  const commands = [
    {
      title:
        p.workspace && p.workspace !== "customer"
          ? "Return to customer"
          : "New conversation",
      detail:
        p.provenance === "fixture"
          ? "Clear your local practice conversation"
          : "Create a separate private session",
      action: p.onNew,
      disabled: p.locked,
    },
    {
      title: "Browse knowledge",
      detail: "Open public LoopDesk guides",
      action: p.onKnowledge,
    },
    {
      title:
        p.workspace === "evaluation"
          ? "Frozen experiment protocol"
          : "Inspect conversation",
      detail:
        p.provenance === "artifact"
          ? "View measured artifact provenance"
          : p.provenance === "fixture"
            ? "View fixture provenance"
            : "View scoped diagnostics",
      action: p.onInspect,
    },
    {
      title: "Session details",
      detail: "Context, privacy and retention",
      action: p.onDetails,
    },
    {
      title: "Appearance & workspace",
      detail: "Theme and demonstration mode",
      action: () => setSettings(true),
    },
    {
      title: "About this demo",
      detail: "Capabilities and limitations",
      action: p.onHelp,
    },
  ].filter((x) =>
    `${x.title} ${x.detail}`.toLowerCase().includes(query.toLowerCase()),
  );
  function navigation(compact: boolean) {
    return (
      <>
        <div className="sidebar-heading">
          <a
            className="brand"
            href={p.provenance === "fixture" ? "/?mode=fixture" : "/"}
            aria-label="SupportLoop home"
          >
            <span className="brand-mark">
              <Layers3 size={21} />
            </span>
            {!compact && <span>SupportLoop</span>}
          </a>
          {!compact && !mobile && (
            <Button
              variant="ghost"
              size="icon"
              aria-label="Collapse sidebar"
              onClick={() => {
                setCollapsed(true);
                writeSetting("supportloop.sidebar.v1", "collapsed");
              }}
            >
              <PanelLeftClose size={17} />
            </Button>
          )}
        </div>
        {compact ? (
          <Button
            variant="ghost"
            size="icon"
            aria-label="Expand sidebar"
            onClick={() => {
              setCollapsed(false);
              writeSetting("supportloop.sidebar.v1", "expanded");
            }}
          >
            <PanelLeftOpen size={18} />
          </Button>
        ) : (
          <button
            className="workspace-switch"
            onClick={() => choose(() => setSettings(true))}
          >
            <span className="workspace-avatar">L</span>
            <span>
              <strong>LoopDesk</strong>
              <small>
                {p.workspace === "agent"
                  ? "Agent workspace"
                  : p.workspace === "evaluation"
                    ? "Evaluation Lab"
                    : p.workspace === "traces"
                      ? "Session traces"
                      : "Customer workspace"}
              </small>
            </span>
            <ChevronDown size={15} />
          </button>
        )}
        <button
          className="quick-search"
          onClick={() =>
            choose(() => {
              setQuery("");
              setPalette(true);
            })
          }
          aria-label="Search commands"
        >
          <Search size={16} />
          {!compact && (
            <>
              <span>Search anything…</span>
              <kbd>⌘ K</kbd>
            </>
          )}
        </button>
        <nav aria-label="Workspace">
          <button
            className={
              p.workspace && p.workspace !== "customer"
                ? "nav-item"
                : "nav-item active"
            }
            aria-current={
              !p.workspace || p.workspace === "customer" ? "page" : undefined
            }
            aria-label="Customer conversations"
            onClick={() =>
              choose(
                p.onCustomer ??
                  (() => document.getElementById("message")?.focus()),
              )
            }
          >
            <MessageSquare size={17} />
            {!compact && <span>Customer</span>}
          </button>
          <button
            className="nav-item"
            aria-label="Knowledge"
            onClick={() => choose(p.onKnowledge)}
          >
            <BookOpen size={17} />
            {!compact && <span>Knowledge</span>}
          </button>
          {(p.onAgent || p.workspace === "agent") && (
            <button
              className={
                p.workspace === "agent" ? "nav-item active" : "nav-item"
              }
              aria-current={p.workspace === "agent" ? "page" : undefined}
              aria-label="Agent inbox"
              disabled={p.locked}
              onClick={() =>
                choose(
                  p.onAgent ??
                    (() => document.getElementById("agent-reply")?.focus()),
                )
              }
            >
              <Inbox size={17} />
              {!compact && <span>Inbox</span>}
            </button>
          )}
          {p.onTraces && (
            <button
              className={
                p.workspace === "traces" ? "nav-item active" : "nav-item"
              }
              aria-label="Recorded traces"
              aria-current={p.workspace === "traces" ? "page" : undefined}
              disabled={p.locked}
              onClick={() => choose(p.onTraces!)}
            >
              <Activity size={17} />
              {!compact && <span>Traces</span>}
            </button>
          )}
          <button
            className={
              p.workspace === "evaluation" ? "nav-item active" : "nav-item"
            }
            aria-label="Evaluation Lab"
            aria-current={p.workspace === "evaluation" ? "page" : undefined}
            disabled={p.locked}
            onClick={() =>
              choose(() =>
                p.workspace === "evaluation"
                  ? document.getElementById("main-content")?.focus()
                  : location.assign("/?workspace=evaluation"),
              )
            }
          >
            <FlaskConical size={17} />
            {!compact && <span>Evaluation</span>}
          </button>
        </nav>
        <div
          className="sidebar-history"
          hidden={!!p.workspace && p.workspace !== "customer"}
        >
          <div className="section-label">
            {!compact && <span>CONVERSATIONS</span>}
            <Button
              variant="ghost"
              size="icon"
              aria-label="New conversation"
              disabled={p.locked}
              onClick={() => choose(p.onNew)}
            >
              <Plus size={16} />
            </Button>
          </div>
          {!compact && (
            <>
              <label
                className="history-search"
                htmlFor={searchId + (mobile ? "-mobile" : "")}
              >
                <Search size={14} />
                <input
                  id={searchId + (mobile ? "-mobile" : "")}
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Filter conversations"
                />
              </label>
              <div className="history-list">
                {items.map((item) => (
                  <button
                    key={item.id}
                    className={
                      item.id === p.currentId
                        ? "history-item current"
                        : "history-item"
                    }
                    disabled={p.locked}
                    aria-current={item.id === p.currentId ? "true" : undefined}
                    onClick={() => choose(() => p.onOpen(item.id))}
                  >
                    <MessageSquare size={15} />
                    <span>
                      <strong>{item.title}</strong>
                      <small>{item.customer}</small>
                    </span>
                  </button>
                ))}
                {!items.length && (
                  <p className="empty-history">
                    {search
                      ? "No matching conversations."
                      : "Your conversations will appear here."}
                  </p>
                )}
              </div>
              <p className="history-note">
                {p.provenance === "fixture"
                  ? "Synthetic examples · read-only outcomes"
                  : "This browser only · expires with your session"}
              </p>
            </>
          )}
        </div>
        <div className="sidebar-bottom">
          <button
            className="nav-item"
            aria-label="Appearance and workspace"
            onClick={() => choose(() => setSettings(true))}
          >
            <Settings2 size={17} />
            {!compact && <span>Settings</span>}
          </button>
          <button
            className="nav-item"
            aria-label="About this demo"
            onClick={() => choose(p.onHelp)}
          >
            <CircleHelp size={17} />
            {!compact && <span>Help & limitations</span>}
          </button>
          <div className="sidebar-identity">
            <span className="profile-avatar">G</span>
            {!compact && (
              <span>
                <strong>
                  {p.provenance === "artifact"
                    ? "Research viewer"
                    : "Guest visitor"}
                </strong>
                <small>
                  {p.provenance === "fixture"
                    ? "Offline fixture"
                    : p.provenance === "artifact"
                      ? "Public evaluation artifact"
                      : "Private demo session"}
                </small>
              </span>
            )}
            <ShieldCheck size={15} />
          </div>
        </div>
      </>
    );
  }
  return (
    <div className={collapsed ? "workspace sidebar-collapsed" : "workspace"}>
      <a className="skip-link" href="#main-content">
        Skip to conversation
      </a>
      <aside className="sidebar" aria-label="Primary navigation">
        {navigation(collapsed)}
      </aside>
      <main className="main" id="main-content" tabIndex={-1}>
        <header className="topbar">
          <div className="breadcrumb">
            <Button
              ref={navButton}
              className="mobile-navigation"
              variant="ghost"
              size="icon"
              aria-label="Open navigation"
              aria-expanded={mobile}
              onClick={() => setMobile(true)}
            >
              <Menu size={20} />
            </Button>
            <span>
              {p.workspace === "agent"
                ? "Agent"
                : p.workspace === "traces" || p.workspace === "evaluation"
                  ? "Engineering"
                  : "Customer"}
            </span>
            <span className="slash">/</span>
            <strong>{p.title}</strong>
          </div>
          <div className="topbar-actions">
            <span className={"provenance " + p.provenance}>
              <span />
              {p.provenance === "fixture"
                ? "Offline fixture"
                : p.provenance === "artifact"
                  ? "Evaluation artifact"
                  : "Live workspace"}
            </span>
            <Button
              variant="ghost"
              size="icon"
              aria-label="Search commands"
              onClick={() => {
                setQuery("");
                setPalette(true);
              }}
            >
              <Command size={17} />
            </Button>
            <Button
              variant="outline"
              size="small"
              ref={p.inspectRef}
              onClick={p.onInspect}
              aria-expanded={p.inspectOpen}
              aria-controls={p.workspace ? undefined : "session-diagnostics"}
            >
              <Code2 size={16} />
              <span>
                {p.workspace === "agent"
                  ? "History"
                  : p.workspace === "evaluation"
                    ? "Protocol"
                    : p.workspace === "traces"
                      ? "Details"
                      : "Inspect"}
              </span>
            </Button>
          </div>
        </header>
        {p.children}
      </main>
      {mobile && (
        <Modal
          title="Workspace navigation"
          onClose={() => {
            setMobile(false);
            navButton.current?.focus();
          }}
        >
          <div className="mobile-nav-content">{navigation(false)}</div>
        </Modal>
      )}
      {palette && (
        <Modal title="Command menu" onClose={() => setPalette(false)}>
          <div
            className="command-menu"
            onKeyDown={(e) => {
              if (!["ArrowDown", "ArrowUp"].includes(e.key)) return;
              e.preventDefault();
              const controls = Array.from(
                e.currentTarget.querySelectorAll<HTMLElement>(
                  "input, button:not([disabled])",
                ),
              );
              const index = controls.indexOf(
                document.activeElement as HTMLElement,
              );
              controls[
                (index + (e.key === "ArrowDown" ? 1 : -1) + controls.length) %
                  controls.length
              ]?.focus();
            }}
          >
            <label className="command-search">
              <Search size={19} />
              <input
                autoFocus
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="What would you like to do?"
                aria-label="Filter commands"
              />
            </label>
            <div className="command-list">
              {commands.map((item) => (
                <button
                  key={item.title}
                  disabled={item.disabled}
                  onClick={() => {
                    setPalette(false);
                    item.action();
                  }}
                >
                  <span>
                    <strong>{item.title}</strong>
                    <small>{item.detail}</small>
                  </span>
                  <span aria-hidden="true">↵</span>
                </button>
              ))}
              {!commands.length && (
                <p className="empty-history">No matching commands.</p>
              )}
            </div>
            <p className="command-footer">
              ↑ ↓ to navigate <span>Esc to close</span>
            </p>
          </div>
        </Modal>
      )}
      {settings && (
        <Modal
          title="Appearance & workspace"
          onClose={() => setSettings(false)}
        >
          <div className="settings-content">
            <h3>Make yourself at home</h3>
            <p>Choose how SupportLoop looks on this device.</p>
            <fieldset className="theme-options">
              <legend className="sr-only">Color theme</legend>
              {(
                [
                  { value: "light", icon: Sun },
                  { value: "dark", icon: Moon },
                  { value: "system", icon: Monitor },
                ] as const
              ).map(({ value, icon: Icon }) => (
                <label
                  key={value}
                  className={theme === value ? "selected" : ""}
                >
                  <input
                    type="radio"
                    name="theme"
                    checked={theme === value}
                    onChange={() => {
                      setTheme(value);
                      saveTheme(value);
                    }}
                  />
                  <Icon size={22} />
                  <span>{value}</span>
                </label>
              ))}
            </fieldset>
            <div className="setting-divider" />
            <h3>Workspace mode</h3>
            <p>
              {p.provenance === "artifact"
                ? "You are reading imported local evaluation results. No server, model, microphone or account action is used."
                : p.provenance === "fixture"
                  ? "You are exploring synthetic examples. No server, model, microphone or account action is used."
                  : "Live sessions use the configured server and its existing free quotas. All accounts and actions are fictional."}
            </p>
            <Button
              variant="outline"
              onClick={() => {
                setSettings(false);
                setSwitchMode(true);
              }}
            >
              <ArrowLeftRight size={16} />
              {p.provenance === "fixture"
                ? "Open live workspace"
                : "Explore offline fixtures"}
            </Button>
            <p className="fine-print">
              {p.provenance === "artifact"
                ? "Evaluation reports are read-only and identify synthetic labels, unmeasured metrics and pending human review."
                : p.provenance === "fixture"
                  ? "Offline examples are read-only. Functional human handoff is available in a configured live sandbox."
                  : "Customer and simulated agent workspaces share an isolated session. Enter the agent role explicitly from Human handoff."}
            </p>
          </div>
        </Modal>
      )}
      {switchMode && (
        <Modal
          title="Switch workspace mode?"
          onClose={() => setSwitchMode(false)}
        >
          <p className="modal-description">
            {p.provenance === "artifact"
              ? "The offline customer workspace uses separate synthetic examples. Evaluation artifacts remain unchanged."
              : p.provenance === "fixture"
                ? "The live workspace contacts your configured support server. It may use existing free model quota when you send a message. Fixture data is never submitted to the server."
                : "Your live session stays on the server until expiry. The offline workspace uses separate synthetic examples and cannot execute account actions."}{" "}
            Switching leaves this view and discards unsent drafts.
          </p>
          <div className="modal-actions">
            <Button variant="outline" onClick={() => setSwitchMode(false)}>
              Stay here
            </Button>
            <Button
              onClick={() =>
                window.location.assign(
                  p.provenance === "fixture" ? "/?mode=live" : "/?mode=fixture",
                )
              }
            >
              Switch workspace
            </Button>
          </div>
        </Modal>
      )}
    </div>
  );
}
