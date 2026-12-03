from notify_bridge import receipt as notify_receipt, enqueue as enqueue_notify
import json
import os
import re
import time
import uuid
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import jwt
import psycopg
from jwt import PyJWKClient
from psycopg.rows import dict_row


HOST = "0.0.0.0"
PORT = int(os.getenv("PORT", "8097"))
DATABASE_URL = os.getenv(
    "NEXTSUPPORT_DATABASE_URL",
    "postgresql://nextsupport:change_me@nextsupport-db:5432/nextsupport",
)
ISSUER = os.environ["NEXTSUPPORT_ISSUER_URI"].rstrip("/")
NEXTID_INTERNAL_ISSUER_URI = os.getenv(
    "NEXTSUPPORT_INTERNAL_ISSUER_URI",
    os.environ["NEXTSUPPORT_ISSUER_URI"],
).rstrip("/")
AUTH_DISABLED = os.getenv("NEXTSUPPORT_AUTH_DISABLED", "false").lower() == "true"
ATTACHMENTS_ENABLED = os.getenv("NEXTSUPPORT_ATTACHMENTS_ENABLED", "false").lower() == "true"
MAX_ATTACHMENT_BYTES = int(os.getenv("NEXTSUPPORT_MAX_ATTACHMENT_BYTES", "10485760"))
ALLOWED_EXTENSIONS = {
    item.strip().lower()
    for item in os.getenv("NEXTSUPPORT_ALLOWED_EXTENSIONS", "pdf,png,jpg,jpeg,txt,log,doc,docx,xls,xlsx").split(",")
    if item.strip()
}
JWKS_CLIENT = PyJWKClient(f"{NEXTID_INTERNAL_ISSUER_URI}/protocol/openid-connect/certs", cache_keys=True)

REQUESTER = "NEXTSUPPORT_REQUESTER"
AGENT = "NEXTSUPPORT_AGENT"
LEAD = "NEXTSUPPORT_TEAM_LEAD"
MANAGER = "NEXTSUPPORT_MANAGER"
DEVELOPER = "NEXTSUPPORT_DEVELOPER"
SECURITY = "NEXTSUPPORT_SECURITY_OFFICER"
ADMIN = "NEXTSUPPORT_ADMIN"
AUDITOR = "NEXTSUPPORT_AUDITOR"
NEXTLOG_SERVICE = "NEXTLOG_SERVICE"
WRITE_ROLES = {AGENT, LEAD, MANAGER, DEVELOPER, SECURITY, ADMIN}
READ_ALL_ROLES = {MANAGER, ADMIN, AUDITOR}
PRIORITY_SLA = {
    "P1_CRITICAL": (15, 4 * 60),
    "P2_HIGH": (60, 8 * 60),
    "P3_NORMAL": (4 * 60, 2 * 24 * 60),
    "P4_LOW": (24 * 60, None),
}
CATEGORIES = [
    "TECHNICAL_INCIDENT",
    "LOGIN_ACCOUNT",
    "ACCESS_REQUEST",
    "SOFTWARE_REQUEST",
    "HARDWARE_NETWORK",
    "SECURITY_INCIDENT",
    "DATA_REQUEST",
    "TRAINING_INFORMATION",
]
SERVICES = [
    "NextID",
    "NextRole",
    "NextLog",
    "NextForm",
    "NextDocs",
    "NextApproval",
    "NextFlow",
    "NextSearch",
    "NextStorage",
    "NextMessage",
    "NextAI",
    "Other",
]
# Product-neutral seed contract: institution definitions are supplied by NextConfig.
SEED = {
    "categories": [{"code": code, "name": code.replace("_", " ").title(), "active": True} for code in CATEGORIES],
    "services": [{"code": code, "name": code, "active": True} for code in SERVICES],
    "teams": [{"code": code, "name": name} for code, name in [
        ("IT_SUPPORT", "Bilgi Islem Destek"), ("SOFTWARE", "Yazilim Ekibi"), ("SECURITY", "Bilgi Guvenligi")
    ]],
}
if os.getenv("NEXTSUPPORT_SEED_CONFIG"):
    with open(os.environ["NEXTSUPPORT_SEED_CONFIG"], encoding="utf-8") as source:
        SEED = json.load(source)
    for kind in ["categories", "services", "teams"]:
        rows = SEED[kind]
        if not rows or len({row["code"] for row in rows}) != len(rows):
            raise ValueError("Institution seed codes must be nonempty and unique: " + kind)
        if any(not row.get("code") or not row.get("name") for row in rows):
            raise ValueError("Institution seed requires code and name: " + kind)
    CATEGORIES = [row["code"] for row in SEED["categories"]]
    SERVICES = [row["code"] for row in SEED["services"]]

STATUSES = {
    "NEW",
    "TRIAGE",
    "ASSIGNED",
    "IN_PROGRESS",
    "WAITING_FOR_REQUESTER",
    "WAITING_FOR_EXTERNAL",
    "RESOLVED",
    "VERIFIED",
    "CLOSED",
    "REOPENED",
    "CANCELLED",
}
PRIORITIES = set(PRIORITY_SLA)


class ApiError(Exception):
    def __init__(self, status, title, detail=None):
        super().__init__(detail or title)
        self.status = status
        self.title = title
        self.detail = detail or title


def utcnow():
    return datetime.now(timezone.utc)


def json_bytes(payload):
    return json.dumps(payload, ensure_ascii=False, default=str).encode()


def parse_json(handler):
    length = int(handler.headers.get("Content-Length", "0"))
    if length <= 0:
        return {}
    try:
        return json.loads(handler.rfile.read(length).decode())
    except json.JSONDecodeError as error:
        raise ApiError(400, "Invalid JSON", "Request body must be valid JSON.") from error


def db():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def init_db():
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE EXTENSION IF NOT EXISTS pgcrypto;
                CREATE TABLE IF NOT EXISTS support_ticket_sequence (
                    ticket_date date PRIMARY KEY,
                    last_value integer NOT NULL
                );
                CREATE TABLE IF NOT EXISTS support_team (
                    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                    code text UNIQUE NOT NULL,
                    name text NOT NULL,
                    created_at timestamptz NOT NULL DEFAULT now()
                );
                CREATE TABLE IF NOT EXISTS support_team_member (
                    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                    team_id uuid NOT NULL REFERENCES support_team(id),
                    username text NOT NULL,
                    role_code text NOT NULL,
                    UNIQUE(team_id, username)
                );
                CREATE TABLE IF NOT EXISTS support_ticket_category (
                    code text PRIMARY KEY,
                    name text NOT NULL,
                    active boolean NOT NULL DEFAULT true
                );
                CREATE TABLE IF NOT EXISTS support_ticket_service (
                    code text PRIMARY KEY,
                    name text NOT NULL,
                    active boolean NOT NULL DEFAULT true
                );
                CREATE TABLE IF NOT EXISTS support_ticket (
                    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                    ticket_no text UNIQUE NOT NULL,
                    title text NOT NULL,
                    description text NOT NULL,
                    category_code text NOT NULL REFERENCES support_ticket_category(code),
                    service_code text NOT NULL REFERENCES support_ticket_service(code),
                    priority text NOT NULL,
                    status text NOT NULL,
                    requester_sub text NOT NULL,
                    requester_username text NOT NULL,
                    requester_email text,
                    requester_display_name text,
                    assigned_team_id uuid REFERENCES support_team(id),
                    assigned_username text,
                    source_log_fingerprint text UNIQUE,
                    created_at timestamptz NOT NULL DEFAULT now(),
                    updated_at timestamptz NOT NULL DEFAULT now(),
                    closed_at timestamptz
                );
                CREATE TABLE IF NOT EXISTS support_ticket_sla (
                    ticket_id uuid PRIMARY KEY REFERENCES support_ticket(id) ON DELETE CASCADE,
                    first_response_due_at timestamptz NOT NULL,
                    resolution_due_at timestamptz,
                    first_responded_at timestamptz,
                    resolved_at timestamptz
                );
                CREATE TABLE IF NOT EXISTS support_ticket_comment (
                    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                    ticket_id uuid NOT NULL REFERENCES support_ticket(id) ON DELETE CASCADE,
                    author_sub text NOT NULL,
                    author_username text NOT NULL,
                    body text NOT NULL,
                    internal boolean NOT NULL DEFAULT false,
                    created_at timestamptz NOT NULL DEFAULT now()
                );
                CREATE TABLE IF NOT EXISTS support_ticket_attachment (
                    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                    ticket_id uuid NOT NULL REFERENCES support_ticket(id) ON DELETE CASCADE,
                    original_filename text NOT NULL,
                    safe_filename text NOT NULL,
                    content_type text NOT NULL,
                    size_bytes bigint NOT NULL,
                    storage_bucket text NOT NULL,
                    storage_object_key text NOT NULL,
                    uploaded_by text NOT NULL,
                    created_at timestamptz NOT NULL DEFAULT now()
                );
                CREATE TABLE IF NOT EXISTS support_ticket_assignment (
                    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                    ticket_id uuid NOT NULL REFERENCES support_ticket(id) ON DELETE CASCADE,
                    team_id uuid REFERENCES support_team(id),
                    assigned_username text,
                    assigned_by text NOT NULL,
                    reason text,
                    created_at timestamptz NOT NULL DEFAULT now()
                );
                CREATE TABLE IF NOT EXISTS support_ticket_status_history (
                    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                    ticket_id uuid NOT NULL REFERENCES support_ticket(id) ON DELETE CASCADE,
                    from_status text,
                    to_status text NOT NULL,
                    changed_by text NOT NULL,
                    note text,
                    created_at timestamptz NOT NULL DEFAULT now()
                );
                CREATE TABLE IF NOT EXISTS support_ticket_audit (
                    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                    ticket_id uuid REFERENCES support_ticket(id) ON DELETE CASCADE,
                    action text NOT NULL,
                    actor text NOT NULL,
                    details jsonb NOT NULL DEFAULT '{}'::jsonb,
                    created_at timestamptz NOT NULL DEFAULT now()
                );
                CREATE TABLE IF NOT EXISTS support_ticket_log_link (
                    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                    ticket_id uuid NOT NULL REFERENCES support_ticket(id) ON DELETE CASCADE,
                    fingerprint text UNIQUE NOT NULL,
                    application_name text NOT NULL,
                    environment text NOT NULL,
                    severity text NOT NULL,
                    correlation_id text,
                    trace_id text,
                    first_seen_at timestamptz,
                    last_seen_at timestamptz,
                    occurrence_count integer NOT NULL DEFAULT 1,
                    created_at timestamptz NOT NULL DEFAULT now()
                );
                CREATE TABLE IF NOT EXISTS support_outbox_event (
                    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
                    event_type text NOT NULL,
                    aggregate_type text NOT NULL,
                    aggregate_id text NOT NULL,
                    payload jsonb NOT NULL,
                    status text NOT NULL DEFAULT 'NEW',
                    created_at timestamptz NOT NULL DEFAULT now(),
                    published_at timestamptz
                );
                CREATE INDEX IF NOT EXISTS idx_support_ticket_requester ON support_ticket(requester_sub);
                CREATE INDEX IF NOT EXISTS idx_support_ticket_status ON support_ticket(status);
                CREATE INDEX IF NOT EXISTS idx_support_ticket_priority ON support_ticket(priority);
                CREATE INDEX IF NOT EXISTS idx_support_ticket_assignee ON support_ticket(assigned_username);
                """
            )
            # Insert missing definitions only; preserve subsequent operator edits.
            for row in SEED["categories"]:
                cur.execute(
                    "INSERT INTO support_ticket_category(code, name, active) VALUES (%s, %s, %s) ON CONFLICT (code) DO NOTHING",
                    (row["code"], row["name"], row.get("active", True)),
                )
            for row in SEED["services"]:
                cur.execute(
                    "INSERT INTO support_ticket_service(code, name, active) VALUES (%s, %s, %s) ON CONFLICT (code) DO NOTHING",
                    (row["code"], row["name"], row.get("active", True)),
                )
            for row in SEED["teams"]:
                cur.execute(
                    "INSERT INTO support_team(code, name) VALUES (%s, %s) ON CONFLICT (code) DO NOTHING",
                    (row["code"], row["name"]),
                )


def roles_from_token(token):
    realm_roles = token.get("realm_access", {}).get("roles", [])
    client_roles = []
    for client, access in token.get("resource_access", {}).items():
        for role in access.get("roles", []):
            client_roles.extend([role, f"{client}.{role}", f"{client}.{role.lower()}"])
    return sorted(set(realm_roles + client_roles))


def authenticate(headers):
    if AUTH_DISABLED:
        return {
            "sub": "local-nextsupport-user",
            "username": "local",
            "displayName": "Local NextSupport User",
            "email": "local@nextlife.local",
            "roles": [ADMIN, REQUESTER],
        }
    header = headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise ApiError(401, "Unauthorized", "Bearer token is required.")
    token_value = header.removeprefix("Bearer ").strip()
    try:
        signing_key = JWKS_CLIENT.get_signing_key_from_jwt(token_value)
        token = jwt.decode(
            token_value,
            signing_key.key,
            algorithms=["RS256"],
            issuer=ISSUER,
            options={"verify_aud": False},
        )
    except jwt.ExpiredSignatureError as error:
        raise ApiError(401, "Unauthorized", "Bearer token has expired.") from error
    except jwt.InvalidTokenError as error:
        raise ApiError(401, "Unauthorized", "Bearer token is invalid.") from error
    username = token.get("preferred_username") or token.get("username") or token.get("sub")
    return {
        "sub": token.get("sub") or username,
        "username": username,
        "displayName": token.get("name") or username,
        "email": token.get("email"),
        "roles": roles_from_token(token),
        "tenant_id": token.get("tenant_id"),
    }


def has(user, role):
    return role in user["roles"]


def can_read(user, ticket):
    if has(user, ADMIN) or has(user, MANAGER) or has(user, AUDITOR):
        return True
    if ticket["category_code"] == "SECURITY_INCIDENT" and not (has(user, SECURITY) or has(user, ADMIN)):
        return False
    if ticket["requester_sub"] == user["sub"]:
        return True
    if ticket.get("assigned_username") == user["username"] and (has(user, AGENT) or has(user, DEVELOPER) or has(user, LEAD)):
        return True
    if has(user, AGENT) or has(user, LEAD):
        return True
    return False


def require_write(user):
    if has(user, AUDITOR) and not any(has(user, role) for role in WRITE_ROLES):
        raise ApiError(403, "Forbidden", "Auditor role is read-only.")
    if not any(has(user, role) for role in WRITE_ROLES):
        raise ApiError(403, "Forbidden", "Support write role is required.")


def get_ticket(cur, ticket_no):
    cur.execute("SELECT * FROM support_ticket WHERE ticket_no = %s", (ticket_no,))
    ticket = cur.fetchone()
    if not ticket:
        raise ApiError(404, "Not found", "Ticket was not found.")
    return ticket


def next_ticket_no(cur, now):
    ticket_date = now.date()
    cur.execute("SELECT pg_advisory_xact_lock(%s)", (int(ticket_date.strftime("%Y%m%d")),))
    cur.execute(
        """
        INSERT INTO support_ticket_sequence(ticket_date, last_value)
        VALUES (%s, 1)
        ON CONFLICT (ticket_date) DO UPDATE SET last_value = support_ticket_sequence.last_value + 1
        RETURNING last_value
        """,
        (ticket_date,),
    )
    return f"SUP-{ticket_date.strftime('%Y%m%d')}-{cur.fetchone()['last_value']:04d}"


def add_audit(cur, ticket_id, action, actor, details=None):
    cur.execute(
        "INSERT INTO support_ticket_audit(ticket_id, action, actor, details) VALUES (%s, %s, %s, %s)",
        (ticket_id, action, actor, json.dumps(details or {})),
    )


def add_outbox(cur, event_type, ticket, payload):
    cur.execute(
        """
        INSERT INTO support_outbox_event(event_type, aggregate_type, aggregate_id, payload)
        VALUES (%s, 'support_ticket', %s, %s)
        """,
        (event_type, ticket["ticket_no"], json.dumps({"ticketNo": ticket["ticket_no"], **payload})),
    )


def ticket_public(ticket):
    return {
        "ticketNo": ticket["ticket_no"],
        "title": ticket["title"],
        "description": ticket["description"],
        "category": ticket["category_code"],
        "service": ticket["service_code"],
        "priority": ticket["priority"],
        "status": ticket["status"],
        "requesterUsername": ticket["requester_username"],
        "requesterDisplayName": ticket["requester_display_name"],
        "assignedUsername": ticket["assigned_username"],
        "createdAt": ticket["created_at"],
        "updatedAt": ticket["updated_at"],
    }


def create_ticket(user, payload):
    title = (payload.get("title") or "").strip()
    description = (payload.get("description") or "").strip()
    category = payload.get("category") or payload.get("categoryCode")
    service = payload.get("service") or payload.get("serviceCode") or "Other"
    priority = payload.get("priority") or "P3_NORMAL"
    if not title or not description:
        raise ApiError(400, "Validation failed", "title and description are required.")
    if category not in CATEGORIES or service not in SERVICES or priority not in PRIORITIES:
        raise ApiError(400, "Validation failed", "Invalid category, service or priority.")
    now = utcnow()
    response_minutes, resolution_minutes = PRIORITY_SLA[priority]
    with db() as conn:
        with conn.cursor() as cur:
            ticket_no = next_ticket_no(cur, now)
            cur.execute(
                """
                INSERT INTO support_ticket(
                    ticket_no, title, description, category_code, service_code, priority, status,
                    requester_sub, requester_username, requester_email, requester_display_name
                )
                VALUES (%s, %s, %s, %s, %s, %s, 'NEW', %s, %s, %s, %s)
                RETURNING *
                """,
                (ticket_no, title, description, category, service, priority, user["sub"], user["username"], user.get("email"), user.get("displayName")),
            )
            ticket = cur.fetchone()
            cur.execute(
                """
                INSERT INTO support_ticket_sla(ticket_id, first_response_due_at, resolution_due_at)
                VALUES (%s, %s, %s)
                """,
                (
                    ticket["id"],
                    now + timedelta(minutes=response_minutes),
                    now + timedelta(minutes=resolution_minutes) if resolution_minutes else None,
                ),
            )
            add_audit(cur, ticket["id"], "TICKET_CREATED", user["username"], {"priority": priority, "category": category})
            if priority in {"P1_CRITICAL", "P2_HIGH"}:
                add_outbox(cur, "NEXTSUPPORT_PRIORITY_ALERT", ticket, {"priority": priority, "title": title})
            return ticket_public(ticket)


def list_tickets(user, query):
    page = max(int(query.get("page", ["0"])[0]), 0)
    size = min(max(int(query.get("size", ["20"])[0]), 1), 100)
    search = (query.get("search", [""])[0]).strip()
    status = query.get("status", [None])[0]
    params = []
    clauses = []
    if not any(has(user, role) for role in READ_ALL_ROLES):
        if has(user, AGENT) or has(user, LEAD):
            clauses.append("(category_code <> 'SECURITY_INCIDENT' OR %s)")
            params.append(has(user, SECURITY) or has(user, ADMIN))
        elif has(user, DEVELOPER):
            clauses.append("assigned_username = %s")
            params.append(user["username"])
        else:
            clauses.append("requester_sub = %s")
            params.append(user["sub"])
    if not (has(user, SECURITY) or has(user, ADMIN)):
        clauses.append("category_code <> 'SECURITY_INCIDENT'")
    if status:
        clauses.append("status = %s")
        params.append(status)
    if search:
        clauses.append("(ticket_no ILIKE %s OR title ILIKE %s OR description ILIKE %s)")
        params.extend([f"%{search}%"] * 3)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(f"SELECT count(*) AS total FROM support_ticket {where}", params)
            total = cur.fetchone()["total"]
            cur.execute(
                f"SELECT * FROM support_ticket {where} ORDER BY created_at DESC LIMIT %s OFFSET %s",
                [*params, size, page * size],
            )
            items = [ticket_public(item) for item in cur.fetchall()]
    return {"items": items, "page": page, "size": size, "totalItems": total, "totalPages": (total + size - 1) // size}


def ticket_detail(user, ticket_no):
    with db() as conn:
        with conn.cursor() as cur:
            ticket = get_ticket(cur, ticket_no)
            if not can_read(user, ticket):
                raise ApiError(403, "Forbidden", "You cannot read this ticket.")
            cur.execute(
                """
                SELECT author_username, body, internal, created_at
                FROM support_ticket_comment
                WHERE ticket_id = %s AND (%s OR internal = false)
                ORDER BY created_at
                """,
                (ticket["id"], any(has(user, role) for role in WRITE_ROLES | {AUDITOR})),
            )
            comments = cur.fetchall()
            cur.execute("SELECT * FROM support_ticket_sla WHERE ticket_id = %s", (ticket["id"],))
            sla = cur.fetchone()
            return {**ticket_public(ticket), "comments": comments, "sla": sla}


def patch_ticket(user, ticket_no, payload):
    require_write(user)
    allowed = {}
    if "status" in payload:
        if payload["status"] not in STATUSES:
            raise ApiError(400, "Validation failed", "Invalid status.")
        allowed["status"] = payload["status"]
    if "priority" in payload:
        if payload["priority"] not in PRIORITIES:
            raise ApiError(400, "Validation failed", "Invalid priority.")
        allowed["priority"] = payload["priority"]
    if not allowed:
        raise ApiError(400, "Validation failed", "No supported patch fields were supplied.")
    with db() as conn:
        with conn.cursor() as cur:
            ticket = get_ticket(cur, ticket_no)
            if not can_read(user, ticket):
                raise ApiError(403, "Forbidden", "You cannot update this ticket.")
            set_sql = ", ".join(f"{key} = %s" for key in allowed)
            values = list(allowed.values())
            cur.execute(f"UPDATE support_ticket SET {set_sql}, updated_at = now() WHERE id = %s RETURNING *", [*values, ticket["id"]])
            updated = cur.fetchone()
            if "status" in allowed:
                cur.execute(
                    "INSERT INTO support_ticket_status_history(ticket_id, from_status, to_status, changed_by, note) VALUES (%s, %s, %s, %s, %s)",
                    (ticket["id"], ticket["status"], allowed["status"], user["username"], payload.get("note")),
                )
            add_audit(cur, ticket["id"], "TICKET_UPDATED", user["username"], allowed)
            if allowed.get("priority") in {"P1_CRITICAL", "P2_HIGH"}:
                add_outbox(cur, "NEXTSUPPORT_PRIORITY_ALERT", updated, {"priority": allowed["priority"], "title": updated["title"]})
            enqueue_notify(cur, updated, user.get("tenant_id"))
            return ticket_public(updated)


def add_comment(user, ticket_no, payload):
    body = (payload.get("body") or "").strip()
    internal = bool(payload.get("internal", False))
    if not body:
        raise ApiError(400, "Validation failed", "body is required.")
    if internal:
        require_write(user)
    with db() as conn:
        with conn.cursor() as cur:
            ticket = get_ticket(cur, ticket_no)
            if not can_read(user, ticket):
                raise ApiError(403, "Forbidden", "You cannot comment on this ticket.")
            cur.execute(
                """
                INSERT INTO support_ticket_comment(ticket_id, author_sub, author_username, body, internal)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING author_username, body, internal, created_at
                """,
                (ticket["id"], user["sub"], user["username"], body, internal),
            )
            comment = cur.fetchone()
            add_audit(cur, ticket["id"], "COMMENT_ADDED", user["username"], {"internal": internal})
            if not internal:
                enqueue_notify(cur, ticket, user.get("tenant_id"))
            return comment


def assign_ticket(user, ticket_no, payload):
    require_write(user)
    team_code = payload.get("teamCode")
    assigned_username = payload.get("assignedUsername")
    with db() as conn:
        with conn.cursor() as cur:
            ticket = get_ticket(cur, ticket_no)
            if not can_read(user, ticket):
                raise ApiError(403, "Forbidden", "You cannot assign this ticket.")
            team_id = None
            if team_code:
                cur.execute("SELECT id FROM support_team WHERE code = %s", (team_code,))
                team = cur.fetchone()
                if not team:
                    raise ApiError(400, "Validation failed", "Unknown support team.")
                team_id = team["id"]
            cur.execute(
                """
                UPDATE support_ticket
                SET assigned_team_id = %s, assigned_username = %s, status = CASE WHEN status = 'NEW' THEN 'ASSIGNED' ELSE status END, updated_at = now()
                WHERE id = %s
                RETURNING *
                """,
                (team_id, assigned_username, ticket["id"]),
            )
            updated = cur.fetchone()
            cur.execute(
                "INSERT INTO support_ticket_assignment(ticket_id, team_id, assigned_username, assigned_by, reason) VALUES (%s, %s, %s, %s, %s)",
                (ticket["id"], team_id, assigned_username, user["username"], payload.get("reason")),
            )
            add_audit(cur, ticket["id"], "TICKET_ASSIGNED", user["username"], {"teamCode": team_code, "assignedUsername": assigned_username})
            add_outbox(cur, "NEXTSUPPORT_ASSIGNMENT_CHANGED", updated, {"assignedUsername": assigned_username, "teamCode": team_code})
            enqueue_notify(cur, updated, user.get("tenant_id"))
            return ticket_public(updated)


def history(user, ticket_no):
    with db() as conn:
        with conn.cursor() as cur:
            ticket = get_ticket(cur, ticket_no)
            if not can_read(user, ticket):
                raise ApiError(403, "Forbidden", "You cannot read this ticket.")
            cur.execute("SELECT action, actor, details, created_at FROM support_ticket_audit WHERE ticket_id = %s ORDER BY created_at", (ticket["id"],))
            return cur.fetchall()


def dashboard(user):
    if not any(has(user, role) for role in {MANAGER, ADMIN, LEAD, AUDITOR}):
        raise ApiError(403, "Forbidden", "Dashboard requires manager, lead, admin or auditor role.")
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT status, count(*) AS count FROM support_ticket GROUP BY status ORDER BY status")
            by_status = cur.fetchall()
            cur.execute("SELECT priority, count(*) AS count FROM support_ticket GROUP BY priority ORDER BY priority")
            by_priority = cur.fetchall()
            cur.execute("SELECT count(*) AS open_count FROM support_ticket WHERE status NOT IN ('CLOSED','CANCELLED')")
            open_count = cur.fetchone()["open_count"]
            return {"openCount": open_count, "byStatus": by_status, "byPriority": by_priority}


def log_event(user, payload):
    if not has(user, NEXTLOG_SERVICE):
        raise ApiError(403, "Forbidden", "NEXTLOG_SERVICE role is required.")
    fingerprint = (payload.get("fingerprint") or "").strip()
    if not fingerprint:
        raise ApiError(400, "Validation failed", "fingerprint is required.")
    with db() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT t.* FROM support_ticket_log_link l JOIN support_ticket t ON t.id = l.ticket_id WHERE l.fingerprint = %s",
                (fingerprint,),
            )
            existing = cur.fetchone()
            if existing:
                cur.execute(
                    "UPDATE support_ticket_log_link SET occurrence_count = occurrence_count + %s, last_seen_at = %s WHERE fingerprint = %s",
                    (int(payload.get("occurrenceCount") or 1), payload.get("lastSeenAt"), fingerprint),
                )
                return {"ticketNo": existing["ticket_no"], "deduplicated": True}
            system_user = {"sub": "nextlog", "username": "nextlog", "displayName": "NextLog", "email": None, "roles": [ADMIN, REQUESTER]}
            ticket = create_ticket(system_user, {
                "title": f"{payload.get('severity', 'ERROR')} {payload.get('applicationName', 'Application')} {payload.get('errorCode', '')}".strip(),
                "description": f"NextLog event fingerprint: {fingerprint}",
                "category": "TECHNICAL_INCIDENT" if payload.get("severity") != "SECURITY" else "SECURITY_INCIDENT",
                "service": payload.get("applicationName") if payload.get("applicationName") in SERVICES else "NextLog",
                "priority": "P1_CRITICAL" if payload.get("severity") in {"CRITICAL", "SECURITY"} else "P2_HIGH",
            })
            cur.execute("SELECT id FROM support_ticket WHERE ticket_no = %s", (ticket["ticketNo"],))
            ticket_id = cur.fetchone()["id"]
            cur.execute(
                """
                INSERT INTO support_ticket_log_link(
                    ticket_id, fingerprint, application_name, environment, severity, correlation_id,
                    trace_id, first_seen_at, last_seen_at, occurrence_count
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    ticket_id,
                    fingerprint,
                    payload.get("applicationName", "unknown"),
                    payload.get("environment", "unknown"),
                    payload.get("severity", "ERROR"),
                    payload.get("correlationId"),
                    payload.get("traceId"),
                    payload.get("firstSeenAt"),
                    payload.get("lastSeenAt"),
                    int(payload.get("occurrenceCount") or 1),
                ),
            )
            return {"ticketNo": ticket["ticketNo"], "deduplicated": False}


def attachment_response(user, ticket_no, payload):
    require_write(user)
    if not ATTACHMENTS_ENABLED:
        raise ApiError(503, "Attachments disabled", "NextStorage attachment upload is not configured.")
    filename = (payload.get("filename") or "").strip()
    size = int(payload.get("sizeBytes") or 0)
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if not filename or size <= 0 or size > MAX_ATTACHMENT_BYTES or extension not in ALLOWED_EXTENSIONS:
        raise ApiError(400, "Validation failed", "Attachment name, size or extension is not allowed.")
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", filename)[:180]
    object_key = f"tickets/{ticket_no}/{uuid.uuid4()}-{safe}"
    return {"uploadEnabled": True, "objectKey": object_key, "safeFilename": safe}


def openapi():
    paths = [
        "/api/nextsupport/tickets",
        "/api/nextsupport/tickets/{ticketNo}",
        "/api/nextsupport/tickets/{ticketNo}/comments",
        "/api/nextsupport/tickets/{ticketNo}/assignments",
        "/api/nextsupport/tickets/{ticketNo}/attachments",
        "/api/nextsupport/tickets/{ticketNo}/history",
        "/api/nextsupport/categories",
        "/api/nextsupport/services",
        "/api/nextsupport/dashboard",
        "/api/nextsupport/internal/log-events",
        "/api/nextsupport/health",
    ]
    return {
        "openapi": "3.0.3",
        "info": {"title": "NextSupport API", "version": "0.1.0"},
        "paths": {path: {"get": {"summary": path}, "post": {"summary": path}} for path in paths},
    }


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json_bytes(payload)
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def dispatch(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)
        if path == "/api/nextsupport/health":
            self.send_json(200, {"status": "ok", "service": "nextsupport-core", "checkedAt": utcnow().isoformat()})
            return
        if path == "/api/nextsupport/openapi.json":
            self.send_json(200, openapi())
            return
        user = authenticate(self.headers)
        body = parse_json(self) if self.command in {"POST", "PATCH", "PUT"} else {}
        if path == "/api/nextsupport/tickets" and self.command == "POST":
            self.send_json(201, create_ticket(user, body))
        elif path == "/api/nextsupport/tickets" and self.command == "GET":
            self.send_json(200, list_tickets(user, query))
        elif re.fullmatch(r"/api/nextsupport/tickets/[^/]+", path):
            ticket_no = path.rsplit("/", 1)[1]
            if self.command == "GET":
                detail = ticket_detail(user, ticket_no)
                confirmation = notify_receipt(user, ticket_no, query.get("notification", [None])[0])
                if confirmation:
                    detail["notificationReceipt"] = confirmation
                self.send_json(200, detail)
            elif self.command == "PATCH":
                self.send_json(200, patch_ticket(user, ticket_no, body))
            else:
                raise ApiError(405, "Method not allowed")
        elif re.fullmatch(r"/api/nextsupport/tickets/[^/]+/comments", path) and self.command == "POST":
            self.send_json(201, add_comment(user, path.split("/")[-2], body))
        elif re.fullmatch(r"/api/nextsupport/tickets/[^/]+/assignments", path) and self.command == "POST":
            self.send_json(201, assign_ticket(user, path.split("/")[-2], body))
        elif re.fullmatch(r"/api/nextsupport/tickets/[^/]+/attachments", path) and self.command == "POST":
            self.send_json(202, attachment_response(user, path.split("/")[-2], body))
        elif re.fullmatch(r"/api/nextsupport/tickets/[^/]+/history", path) and self.command == "GET":
            self.send_json(200, history(user, path.split("/")[-2]))
        elif path == "/api/nextsupport/categories" and self.command == "GET":
            self.send_json(200, [{"code": item, "name": item.replace("_", " ").title()} for item in CATEGORIES])
        elif path == "/api/nextsupport/services" and self.command == "GET":
            self.send_json(200, [{"code": item, "name": item} for item in SERVICES])
        elif path == "/api/nextsupport/dashboard" and self.command == "GET":
            self.send_json(200, dashboard(user))
        elif path == "/api/nextsupport/internal/log-events" and self.command == "POST":
            self.send_json(202, log_event(user, body))
        else:
            raise ApiError(404, "Not found", "Endpoint was not found.")

    def do_GET(self):
        self.handle_request()

    def do_POST(self):
        self.handle_request()

    def do_PATCH(self):
        self.handle_request()

    def handle_request(self):
        try:
            self.dispatch()
        except ApiError as error:
            self.send_json(error.status, {"status": error.status, "title": error.title, "detail": error.detail})
        except Exception:
            self.send_json(500, {"status": 500, "title": "Internal server error", "detail": "Unexpected server error."})

    def log_message(self, message, *args):
        print(f"{self.address_string()} - {message % args}", flush=True)


if __name__ == "__main__":
    for attempt in range(20):
        try:
            init_db()
            break
        except Exception as error:
            if attempt == 19:
                raise
            print(f"Waiting for NextSupport database: {error}", flush=True)
            time.sleep(2)
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"NextSupport core listening on {HOST}:{PORT}", flush=True)
    server.serve_forever()
