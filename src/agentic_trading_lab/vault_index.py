"""Read-only Markdown ingestion for an explicitly configured local vault."""
from __future__ import annotations
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re

_VAULT_ID=re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}$")
class VaultIndexError(ValueError):
    """Unsafe or unreadable vault source."""
@dataclass(frozen=True)
class VaultNote:
    vault_id:str
    note_id:str
    source_path:str
    revision_id:str
    source_sha256:str
    title:str
    content:str
@dataclass(frozen=True)
class VaultIndexResult:
    discovered:int
    inserted:int
    updated:int
    unchanged:int
    marked_absent:int

def read_vault_markdown(vault_root:Path,vault_id:str="project")->list[VaultNote]:
    """Read Markdown beneath vault_root without following symlinks or writing to source."""
    if not _VAULT_ID.fullmatch(vault_id):
        raise VaultIndexError("Vault ID must be 1–64 letters, digits, dots, underscores, or hyphens.")
    try:
        root=vault_root.expanduser().resolve(strict=True)
    except OSError as exc:
        raise VaultIndexError(f"Vault directory is not available: {vault_root}") from exc
    if not root.is_dir():
        raise VaultIndexError(f"Vault path is not a directory: {root}")
    notes=[]
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not path.is_file() or path.suffix.casefold()!=".md":
            continue
        try:
            resolved=path.resolve(strict=True)
            if not resolved.is_relative_to(root):
                continue
            raw=resolved.read_bytes()
            text=raw.decode("utf-8-sig")
        except (OSError,UnicodeDecodeError) as exc:
            raise VaultIndexError(f"Cannot safely read Markdown file: {path}") from exc
        relative=path.relative_to(root).as_posix()
        digest=sha256(raw).hexdigest()
        note_id=sha256(f"{vault_id}\0{relative}".encode()).hexdigest()
        title=next((line.lstrip()[1:].strip() for line in text.splitlines()
                    if line.lstrip().startswith("#")),path.stem)
        notes.append(VaultNote(vault_id,note_id,relative,digest,digest,title or path.stem,text.strip()))
    if not notes:
        raise VaultIndexError(f"No Markdown notes found under {root}; existing indexed notes were left unchanged.")
    return notes

def index_vault_notes(writer_dsn:str,vault_root:Path,vault_id:str="project")->VaultIndexResult:
    """Refresh the derived note index using a credential limited to that table."""
    import psycopg
    notes=read_vault_markdown(vault_root,vault_id)
    inserted=updated=unchanged=0
    active_ids=[n.note_id for n in notes]
    with psycopg.connect(writer_dsn) as conn,conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))",(f"vault-index:{vault_id}",))
        for n in notes:
            cur.execute("SELECT source_sha256,is_present FROM vault_note_index WHERE vault_id=%s AND note_id=%s",(n.vault_id,n.note_id))
            old=cur.fetchone()
            if old is not None and old[0].strip()==n.source_sha256 and old[1]:
                unchanged+=1
                continue
            cur.execute("""
                INSERT INTO vault_note_index(vault_id,note_id,source_path,revision_id,source_sha256,title,content,is_present,indexed_at)
                VALUES(%s,%s,%s,%s,%s,%s,%s,TRUE,NOW())
                ON CONFLICT(vault_id,note_id) DO UPDATE SET
                  source_path=EXCLUDED.source_path, revision_id=EXCLUDED.revision_id,
                  source_sha256=EXCLUDED.source_sha256, title=EXCLUDED.title,
                  content=EXCLUDED.content, is_present=TRUE, indexed_at=NOW()
                """,(n.vault_id,n.note_id,n.source_path,n.revision_id,n.source_sha256,n.title,n.content))
            if old is None: inserted+=1
            else: updated+=1
        cur.execute("""UPDATE vault_note_index SET is_present=FALSE,indexed_at=NOW()
                       WHERE vault_id=%s AND is_present=TRUE AND NOT(note_id=ANY(%s))""",(vault_id,active_ids))
        absent=cur.rowcount
    return VaultIndexResult(len(notes),inserted,updated,unchanged,absent)

def search_vault_notes(reader_dsn:str,query:str,*,vault_id:str="project",limit:int=10)->list[dict[str,object]]:
    """Search present local notes with PostgreSQL full-text search and provenance."""
    import psycopg
    if not query.strip(): raise ValueError("Search query cannot be empty.")
    if not 1<=limit<=100: raise ValueError("Result limit must be between 1 and 100.")
    if not _VAULT_ID.fullmatch(vault_id): raise ValueError("Invalid vault ID.")
    with psycopg.connect(reader_dsn) as conn,conn.cursor() as cur:
        cur.execute("SET TRANSACTION READ ONLY")
        cur.execute("""SELECT note_id,source_path,revision_id,source_sha256,title,content,
                       ts_rank(search_vector,plainto_tsquery('english',%s)) AS score
                       FROM vault_note_index WHERE vault_id=%s AND is_present=TRUE
                       AND search_vector @@ plainto_tsquery('english',%s)
                       ORDER BY score DESC,source_path LIMIT %s""",(query,vault_id,query,limit))
        cols=[c.name for c in cur.description]
        return [dict(zip(cols,row,strict=True)) for row in cur.fetchall()]
