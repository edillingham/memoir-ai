#!/usr/bin/env python3
"""Versioned, local, read-only Open WebUI conversation archiver."""
import hashlib
import json
import os
import re
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / 'data/open-webui/webui.db'
DEST = ROOT / 'archive/interviews'

def timestamp(value):
    if value is None:
        return 'unknown'
    try:
        n = float(value)
        if n > 1e12:
            n /= 1000
        return datetime.fromtimestamp(n, tz=timezone.utc).isoformat()
    except (ValueError, TypeError, OverflowError, OSError):
        return str(value)

def parsed(value):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except (ValueError, TypeError):
            pass
    return value

def stringify(value):
    value = parsed(value)
    if value is None:
        return ''
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        parts = [stringify(item) for item in value]
        return '\n\n'.join(part for part in parts if part)
    if isinstance(value, dict):
        if value.get('type') in ('text', 'input_text', 'output_text') and isinstance(value.get('text'), str):
            return value['text']
        if 'content' in value:
            return stringify(value['content'])
        return '[Structured content preserved in JSON export]'
    return str(value)

def read_rows(conn, table, where=None, args=()):
    sql = f'SELECT * FROM "{table}"'
    if where:
        sql += ' WHERE ' + where
    return [dict(row) for row in conn.execute(sql, args)]

def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'), default=str).encode('utf-8')

def conversation_order(chat, messages):
    """Use Open WebUI's history graph as the canonical display order."""
    raw = parsed(chat.get('chat')) or {}
    history = raw.get('history', {}) if isinstance(raw, dict) else {}
    nodes = history.get('messages', {}) if isinstance(history, dict) else {}
    if not isinstance(nodes, dict):
        nodes = {}
    by_id = {str(m['id']): m for m in messages if m.get('id') is not None}
    leaf = (history.get('currentId') if isinstance(history, dict) else None) or chat.get('current_message_id')
    active, seen = [], set()
    mid = str(leaf) if leaf else None
    while mid and mid not in seen:
        seen.add(mid)
        node = nodes.get(mid, {})
        row = by_id.get(mid)
        if isinstance(node, dict) and node:
            # The history graph is what the UI displays. Prefer its content
            # and role, falling back to the database row when missing.
            active.append({
                'id': mid,
                'role': node.get('role') or (row or {}).get('role'),
                'content': node.get('content') if 'content' in node else (row or {}).get('content'),
                'created_at': node.get('timestamp') or (row or {}).get('created_at'),
            })
            parent = node.get('parentId') or node.get('parent_id')
        elif row:
            active.append(row)
            parent = row.get('parent_id')
        else:
            raise RuntimeError(f'Cannot resolve active message {mid} in chat {chat.get("id")}')
        mid = str(parent) if parent else None
    if mid in seen:
        raise RuntimeError(f'Cycle in conversation graph for chat {chat.get("id")}')
    active.reverse()
    if not active and messages:
        raise RuntimeError(f'No verified active message path for chat {chat.get("id")}')
    active_ids = {str(m['id']) for m in active}
    other = [m for m in messages if str(m.get('id')) not in active_ids]
    other.sort(key=lambda m: (m.get('created_at') or 0, str(m.get('id') or '')))
    return active, other

def main():
    if not DB.is_file():
        raise SystemExit(f'Database not found: {DB}')
    DEST.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(DEST, 0o700)
    # SQLite's online backup includes committed WAL transactions.
    with tempfile.TemporaryDirectory(prefix='memoir-snapshot-') as temp:
        snap = Path(temp) / 'webui.db'
        source = sqlite3.connect(f'{DB.as_uri()}?mode=ro', uri=True, timeout=30)
        try:
            target = sqlite3.connect(str(snap))
            try:
                source.backup(target)
            finally:
                target.close()
        finally:
            source.close()
        conn = sqlite3.connect(str(snap))
        conn.row_factory = sqlite3.Row
        try:
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if not {'chat', 'chat_message'}.issubset(tables):
                raise RuntimeError('Expected chat and chat_message tables are missing')
            chats = [
                chat for chat in read_rows(conn, 'chat')
                if (parsed(chat.get('chat')) or {}).get('models')
                == ['memoir-interviewer']
            ]
            exported = unchanged = 0
            for chat in chats:
                chat_id = str(chat['id'])
                messages = read_rows(conn, 'chat_message', 'chat_id = ?', (chat_id,))
                messages.sort(key=lambda r: (r.get('created_at') or 0, str(r.get('id') or '')))
                attachments = read_rows(conn, 'chat_file', 'chat_id = ?', (chat_id,)) if 'chat_file' in tables else []
                package = {
                    'archive_format': 'memoir-open-webui-v3',
                    'source': 'Open WebUI SQLite online backup',
                    'chat_row': {k: parsed(v) if k in ('chat', 'meta', 'tasks', 'variables') else v for k,v in chat.items()},
                    'chat_messages': [{k: parsed(v) if k in ('content','output','files','sources','embeds','status_history','error','usage','meta') else v for k,v in msg.items()} for msg in messages],
                    'chat_files': attachments,
                }
                active, other = conversation_order(chat, messages)
                package['active_message_ids'] = [m['id'] for m in active]
                package['active_messages_rendered'] = active
                package['non_active_message_ids'] = [m['id'] for m in other]
                digest = hashlib.sha256(canonical(package)).hexdigest()
                folder = DEST / hashlib.sha256(chat_id.encode('utf-8')).hexdigest()[:20]
                folder.mkdir(parents=True, exist_ok=True, mode=0o700)
                os.chmod(folder, 0o700)
                json_file = folder / f'{digest}.json'
                md_file = folder / f'{digest}.md'
                if json_file.exists() and md_file.exists():
                    unchanged += 1
                    continue
                title = str(chat.get('title') or 'Untitled conversation').replace('\n', ' ').strip()
                lines = [f'# {title}', '', f'- Chat ID: `{chat_id}`', f'- Created (UTC): {timestamp(chat.get("created_at"))}', f'- Updated (UTC): {timestamp(chat.get("updated_at"))}', f'- Version SHA-256: `{digest}`', '', '---', '']
                if active:
                    lines += ['## Active conversation (parent-chain order)', '']
                    for msg in active:
                        role = str(msg.get('role') or 'unknown').title()
                        lines += [f'### {role} — {timestamp(msg.get("created_at"))}', '', stringify(msg.get('content')) or '[No plain-text content; see JSON export]', '']
                else:
                    lines += ['_Active conversation order could not be established from message links; see JSON export._', '']
                if other:
                    lines += ['---', '', '## Other messages (not on verified active path)', '', '_These may be alternate branches or messages without a resolvable parent chain. Order below is not guaranteed._', '']
                    for msg in other:
                        role = str(msg.get('role') or 'unknown').title()
                        lines += [f'### {role} — {timestamp(msg.get("created_at"))}', '', stringify(msg.get('content')) or '[No plain-text content; see JSON export]', '']
                data = json.dumps(package, ensure_ascii=False, indent=2, default=str) + '\n'
                for path, contents in ((json_file, data), (md_file, '\n'.join(lines))):
                    # Exclusive create: never overwrite an existing archive version.
                    try:
                        with path.open('x', encoding='utf-8') as out:
                            os.chmod(path, 0o600)
                            out.write(contents)
                    except FileExistsError:
                        pass
                exported += 1
                print(f'Archived: {title} ({len(messages)} message rows) -> {folder.name}/{digest[:12]}...')
            print(f'Done: {exported} new/changed conversation(s), {unchanged} unchanged, {len(chats)} total.')
            print(f'Archive: {DEST}')
        finally:
            conn.close()

if __name__ == '__main__':
    main()
