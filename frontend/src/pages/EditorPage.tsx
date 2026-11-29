import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { EditorContent, useEditor } from "@tiptap/react";
import { editorExtensions } from "../lib/editorExtensions";
import EditorFooter from "../components/EditorFooter";
import HistoryDrawer from "../components/HistoryDrawer";
import PresenceAvatars from "../components/PresenceAvatars";
import UpdatedBar from "../components/UpdatedBar";
import { usePresence } from "../hooks/usePresence";
import { History } from "lucide-react";
import AiMenu from "../components/AiMenu";
import MoreMenu from "../components/MoreMenu";
import SaveStatus, { type SaveState } from "../components/SaveStatus";
import ShareDialog from "../components/ShareDialog";
import MoveToProject from "../components/MoveToProject";
import Toolbar from "../components/Toolbar";
import { ApiError, api, friendlyError } from "../lib/api";
import type { Document } from "../lib/types";

const DEBOUNCE_MS = 1000;

export default function EditorPage() {
  const id = Number(useParams().id);
  const [doc, setDoc] = useState<Document | null>(null);
  const [error, setError] = useState<{ status: number; message: string } | null>(null);

  useEffect(() => {
    let alive = true;
    setDoc(null);
    setError(null);
    api.getDoc(id).then((d) => { if (alive) setDoc(d); }).catch((e) => {
      if (alive) setError({ status: e instanceof ApiError ? e.status : 0, message: friendlyError(e) });
    });
    return () => { alive = false; };
  }, [id]);

  if (error) {
    return (
      <main className="grid min-h-screen place-items-center px-4 text-center">
        <div>
          <h1 className="mb-2 text-xl font-semibold">{error.status === 404 ? "Document not found" : "Couldn't open document"}</h1>
          <p className="mb-4 text-sm text-muted">{error.status === 404 ? "It may have been deleted, or you don't have access." : error.message}</p>
          <Link to="/" className="text-accent underline">Back to documents</Link>
        </div>
      </main>
    );
  }
  if (!doc) return <main className="grid min-h-screen place-items-center text-sm text-muted">Loading…</main>;
  return <EditorView key={doc.id} initial={doc} />;
}

function EditorView({ initial }: { initial: Document }) {
  const canEdit = initial.my_role !== "viewer";
  const isOwner = initial.my_role === "owner";

  const [title, setTitle] = useState(initial.title);
  const [state, setState] = useState<SaveState>("saved");
  const [conflict, setConflict] = useState<Document | null>(null);
  const [shareOpen, setShareOpen] = useState(false);
  const shareBtn = useRef<HTMLButtonElement>(null);
  const historyBtn = useRef<HTMLButtonElement>(null);
  const [project, setProject] = useState(initial.project ?? null);
  const [historyOpen, setHistoryOpen] = useState(false);
  const [localVersion, setLocalVersion] = useState(initial.version);
  const [loadingChanges, setLoadingChanges] = useState(false);

  const versionRef = useRef(initial.version);
  const inFlight = useRef(false);
  const contentDirty = useRef(false);
  const titleDirty = useRef(false);
  const latestHtml = useRef(initial.content_html);
  const latestTitle = useRef(initial.title);
  const conflictRef = useRef<Document | null>(null);
  const timer = useRef<number | undefined>(undefined);
  const stateRef = useRef<SaveState>("saved");

  const setSave = (s: SaveState) => { stateRef.current = s; setState(s); };

  const flush = useCallback(async () => {
    window.clearTimeout(timer.current);
    if (inFlight.current || conflictRef.current) return;
    if (!contentDirty.current && !titleDirty.current) return;
    inFlight.current = true;
    const sendContent = contentDirty.current;
    const sendTitle = titleDirty.current;
    const html = latestHtml.current;
    const t = latestTitle.current;
    contentDirty.current = false;
    titleDirty.current = false;
    setSave("saving");
    try {
      const d = await api.patchDoc(initial.id, {
        version: versionRef.current,
        ...(sendContent ? { content_html: html } : {}),
        ...(sendTitle ? { title: t } : {}),
      });
      versionRef.current = d.version;
      setLocalVersion(d.version);
      inFlight.current = false;
      if (contentDirty.current || titleDirty.current) void flush(); // edits arrived mid-flight: send latest
      else setSave("saved");
    } catch (e) {
      inFlight.current = false;
      if (sendContent) contentDirty.current = true;
      if (sendTitle) titleDirty.current = true;
      if (e instanceof ApiError && e.code === "VERSION_CONFLICT" && e.details.current) {
        conflictRef.current = e.details.current as unknown as Document;
        setConflict(conflictRef.current);
        setSave("conflict");
      } else {
        setSave("error");
      }
    }
  }, [initial.id]);

  const schedule = useCallback(() => {
    if (!canEdit) return;
    setSave(conflictRef.current ? "conflict" : "dirty");
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => void flush(), DEBOUNCE_MS);
  }, [canEdit, flush]);

  const editor = useEditor({
    extensions: editorExtensions,
    content: initial.content_html,
    editable: canEdit,
    editorProps: { attributes: { "aria-label": "Document body", role: "textbox" } },
    onUpdate: ({ editor }) => {
      latestHtml.current = editor.getHTML();
      contentDirty.current = true;
      schedule();
    },
  });

  // Warn on unload with unsaved work; best-effort flush on leaving the page.
  useEffect(() => {
    const h = (e: BeforeUnloadEvent) => {
      if (stateRef.current !== "saved") { e.preventDefault(); e.returnValue = ""; }
    };
    window.addEventListener("beforeunload", h);
    return () => {
      window.removeEventListener("beforeunload", h);
      void flush();
      window.clearTimeout(timer.current);
    };
  }, [flush]);

  function commitTitle() {
    const t = title.trim() || "Untitled document";
    setTitle(t);
    if (t === latestTitle.current) return;
    latestTitle.current = t;
    titleDirty.current = true;
    setSave(conflictRef.current ? "conflict" : "dirty");
    void flush();
  }

  function loadLatest() {
    const c = conflictRef.current;
    if (!c || !editor) return;
    editor.commands.setContent(c.content_html, { emitUpdate: false });
    versionRef.current = c.version;
    setLocalVersion(c.version);
    latestHtml.current = c.content_html;
    latestTitle.current = c.title;
    setTitle(c.title);
    contentDirty.current = false;
    titleDirty.current = false;
    conflictRef.current = null;
    setConflict(null);
    setSave("saved");
  }
  function keepMine() {
    const c = conflictRef.current;
    if (!c) return;
    versionRef.current = c.version;
    setLocalVersion(c.version);
    conflictRef.current = null;
    setConflict(null);
    contentDirty.current = true;
    void flush();
  }

  const retry = () => void flush();

  const presence = usePresence(initial.id, state !== "saved", localVersion);

  /** Replace editor state with a server document (remote changes, restore). */
  function applyDoc(d: Document) {
    if (!editor) return;
    window.clearTimeout(timer.current);
    editor.commands.setContent(d.content_html, { emitUpdate: false });
    versionRef.current = d.version;
    setLocalVersion(d.version);
    latestHtml.current = d.content_html;
    latestTitle.current = d.title;
    setTitle(d.title);
    contentDirty.current = false;
    titleDirty.current = false;
    conflictRef.current = null;
    setConflict(null);
    setSave("saved");
    presence.clearRemote();
  }
  async function loadChanges() {
    setLoadingChanges(true);
    try { applyDoc(await api.getDoc(initial.id)); } catch { /* keep the bar; user can retry */ } finally { setLoadingChanges(false); }
  }
  function conflictFrom(c: Document) {
    conflictRef.current = c;
    setConflict(c);
    setSave("conflict");
  }

  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-10 border-b border-line bg-paper">
        <div className="mx-auto flex max-w-[1280px] flex-wrap items-center gap-x-2 gap-y-1 px-3 py-2 sm:flex-nowrap sm:gap-x-3 sm:px-4">
          <Link to="/" className="order-1 shrink-0 rounded-md px-2 py-1 text-sm text-muted hover:bg-hover" aria-label="Back to documents" title="Back to documents">
            <span aria-hidden="true">←</span><span className="hidden sm:inline"> Documents</span>
          </Link>
          <div className="order-2 flex min-w-0 flex-1 items-center sm:min-w-[240px]">
            {project && (
              <Link to={`/projects/${project.id}`} className="max-w-[7rem] shrink-0 truncate rounded-md px-1.5 py-1 text-sm text-muted hover:bg-hover hover:text-ink sm:max-w-[12rem]" title={`Project: ${project.name}`}>
                {project.name}
                <span aria-hidden="true" className="ml-1.5 text-line">/</span>
              </Link>
            )}
            <input
              aria-label="Document title"
              value={title}
              readOnly={!canEdit}
              maxLength={200}
              title={title}
              onChange={(e) => setTitle(e.target.value)}
              onBlur={() => canEdit && commitTitle()}
              onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); (e.target as HTMLInputElement).blur(); } }}
              className="min-w-0 flex-1 truncate rounded-md border border-transparent bg-transparent px-2 py-1 text-lg font-medium hover:border-line focus:border-accent focus:bg-paper"
            />
          </div>
          <div className="order-5 flex basis-full items-center justify-between gap-2 sm:order-3 sm:basis-auto sm:justify-end sm:gap-3">
            {!canEdit && <span className="shrink-0 rounded-full bg-warning-soft px-2.5 py-1 text-xs font-medium text-warning-text">View only</span>}
            {!isOwner && <span className="hidden max-w-[9rem] truncate text-sm text-muted lg:inline" title={`Shared by ${initial.owner.name}`}>Shared by {initial.owner.name}</span>}
            <PresenceAvatars others={presence.others} />
            <SaveStatus state={canEdit ? state : "saved"} onRetry={retry} />
            <span className="flex items-center gap-1">
              <button
                ref={historyBtn}
                onClick={() => setHistoryOpen(true)}
                aria-label="Version history"
                title="Version history"
                className="grid h-8 w-8 place-items-center rounded-md text-muted hover:bg-hover hover:text-ink"
              >
                <History size={17} aria-hidden="true" />
              </button>
              <AiMenu editor={editor} docId={initial.id} role={initial.my_role} />
            </span>
          </div>
          {isOwner && (
            <button ref={shareBtn} onClick={() => setShareOpen(true)} className="order-3 shrink-0 rounded-md bg-accent px-3 py-1.5 text-sm font-medium text-accent-ink hover:opacity-90 sm:order-4">
              Share
            </button>
          )}
          <div className="order-4 shrink-0 sm:order-5">
            <MoreMenu title={title} getHtml={() => editor?.getHTML() ?? latestHtml.current}>
              {isOwner && (
                <MoveToProject
                  docId={initial.id}
                  current={project}
                  onMoved={(d) => { setProject(d.project ?? null); if (!contentDirty.current && !titleDirty.current && !inFlight.current) { versionRef.current = d.version; setLocalVersion(d.version); } }}
                />
              )}
            </MoreMenu>
          </div>
        </div>
        {canEdit && editor && (
          <div className="mx-auto max-w-[1280px] px-3 pb-2 sm:px-4">
            <Toolbar editor={editor} />
          </div>
        )}
      </header>

      {conflict && (
        <div role="alert" className="banner-in border-b border-warning-text/25 bg-warning-soft">
          <div className="mx-auto flex max-w-[816px] flex-wrap items-center gap-3 px-4 py-3 text-sm text-warning-text">
            <span className="flex-1 basis-60 font-medium">This document was changed by someone else.</span>
            <button onClick={loadLatest} className="rounded-md border border-warning-text/40 bg-paper px-3 py-1.5 hover:bg-warning-soft">Load latest</button>
            <button onClick={keepMine} className="rounded-md bg-warning px-3 py-1.5 text-accent-ink hover:opacity-90">Keep mine</button>
          </div>
        </div>
      )}

      {presence.remote && !conflict && state === "saved" && (
        <UpdatedBar name={presence.remote.updatedBy?.name ?? null} busy={loadingChanges} onLoad={() => void loadChanges()} />
      )}

      <main className="px-2 py-6 sm:px-4 sm:py-8">
        <div className="paper mx-auto max-w-[816px] rounded-md border border-line bg-paper px-5 py-8 sm:px-16 sm:py-14">
          <EditorContent editor={editor} />
        </div>
        <EditorFooter editor={editor} />
      </main>

      {historyOpen && (
        <HistoryDrawer
          docId={initial.id}
          canRestore={canEdit}
          currentVersion={() => versionRef.current}
          hasUnsaved={() => stateRef.current !== "saved"}
          onClose={() => { setHistoryOpen(false); requestAnimationFrame(() => historyBtn.current?.focus()); }}
          onRestored={applyDoc}
          onConflict={conflictFrom}
        />
      )}
      {shareOpen && <ShareDialog docId={initial.id} onClose={() => { setShareOpen(false); requestAnimationFrame(() => shareBtn.current?.focus()); }} />}
    </div>
  );
}
