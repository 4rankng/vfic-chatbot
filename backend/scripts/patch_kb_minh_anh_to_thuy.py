#!/usr/bin/env python3
"""One-off: replace the Minh Anh KB contact with Thúy on every project.

Operator decision (2026-12-14): a candidate is given the VFIC hotline
1800 7228 or chị Thúy 0362248159, never Ms. Minh Anh 0372294135. The production
KB still carries the old contact, so for EVERY project this script:

* rewrites the matching ``contacts`` row (name, phone, and the old name or
  number inside ``zalo``/``email``/``notes``) and activates a new category
  revision through the same service path ``patch_vfic_office_kb.py`` uses
  (validated payload, embedded, caches bumped);
* string-replaces the old name and number in the raw KB text of those projects,
  which the lanes read verbatim: ``KnowledgeDocument.raw_text``,
  ``KBTextFile.raw_text``/``normalized_text`` and
  ``KnowledgeBaseDirectFile.raw_text``/``normalized_text`` (the direct-context
  lane's source).

Idempotent: a project with nothing to patch prints ``nothing to patch`` and no
revision is created, so a second full run prints it for every project and exits
0. Projects whose text still carries the old contact without a matching
``contacts`` row are listed at the end and left untouched.

``content_sha256`` of the patched text rows is deliberately left alone: the
direct-context chunks are rebuilt from the text by
``scripts/backfill_direct_context_chunks.py``. Run it after this script; the
reminder is printed at the end.

Run from ``backend/`` with the target environment's settings::

    .venv/bin/python scripts/patch_kb_minh_anh_to_thuy.py
"""

from __future__ import annotations

import asyncio
import json
import re
import sys

from sqlalchemy import func, or_, select

from app.core.cache import bump_kb_caches
from app.core.db import async_session
from app.models.company import Project
from app.models.knowledge import (
    KBTextFile,
    KnowledgeBaseDirectFile,
    KnowledgeCategory,
    KnowledgeCategoryRevision,
    KnowledgeCategoryRevisionStatus,
    KnowledgeDocument,
)
from app.models.user import Role, User
from app.schemas.knowledge_categories import KnowledgeCategoryKey
from app.services.audit_service import record_audit
from app.services.integration_settings import IntegrationSettingsService
from app.services.knowledge.category_contracts import CATEGORY_DOCUMENT_MODELS, category_checksum
from app.services.knowledge.category_markdown import build_source_markdown
from app.services.knowledge.category_service import KnowledgeCategoryService
from app.shared.domain.text import normalize_vietnamese_text

SOURCE_FILENAME = "manual-minh-anh-to-thuy-20261214"
CATEGORY_KEY = "contacts"
AUDIT_ACTION = "patch_kb_minh_anh_to_thuy"

OLD_NAME_RE = re.compile(r"minh\s+anh", re.IGNORECASE)
OLD_PHONE_DIGITS = "0372294135"
NEW_CONTACT_NAME = "Ms. Thúy"
NEW_TEXT_NAME = "Thúy"
NEW_PHONE = "0362248159"
NEW_PHONE_SPLIT = "0362.248.159"
# The old number as KB text spells it: plain, or split by a separator, with or
# without the leading 0 and with an optional +84 country code
# ("0372294135", "0372.294.135", "+84 372 294 135").
_OLD_PHONE_SPLIT_RE = re.compile(r"(?<!\d)(?:\+?84[ .\-]?)?0?372[ .\-]294[ .\-]135(?!\d)")
_OLD_PHONE_PLAIN_RE = re.compile(r"(?<!\d)(?:\+?84)?0?372294135(?!\d)")


def _digits(value: str | None) -> str:
    return re.sub(r"\D", "", normalize_vietnamese_text(value or ""))


def _replace_text(text: str, *, normalized: bool) -> str:
    """The old name and number replaced; ``normalized`` text gets the folded name."""
    out = _OLD_PHONE_SPLIT_RE.sub(NEW_PHONE_SPLIT, text)
    out = _OLD_PHONE_PLAIN_RE.sub(NEW_PHONE, out)
    name = normalize_vietnamese_text(NEW_TEXT_NAME) if normalized else NEW_TEXT_NAME
    return OLD_NAME_RE.sub(name, out)


def _patched_text(text: str | None, *, normalized: bool) -> str | None:
    """The replaced text, or None when it carries neither the old name nor number."""
    if not text:
        return None
    out = _replace_text(text, normalized=normalized)
    return None if out == text else out


def _patch_contacts(payload: dict) -> bool:
    """Rewrite every Minh Anh row; False when the payload has none (idempotent)."""
    changed = False
    for row in payload["contacts"]:
        named = bool(OLD_NAME_RE.search(str(row.get("name") or "")))
        if not named and _digits(row.get("phone")) != OLD_PHONE_DIGITS:
            continue
        row["name"] = NEW_CONTACT_NAME
        row["phone"] = NEW_PHONE
        for field in ("zalo", "email", "notes"):
            if isinstance(row.get(field), str):
                row[field] = _replace_text(row[field], normalized=False)
        changed = True
    return changed


async def _patch_category(db, service, embedder, admin_id, project) -> bool:
    """Stage + activate a contacts revision for ``project``; False when nothing matched."""
    category = await db.scalar(
        select(KnowledgeCategory).where(
            KnowledgeCategory.project_id == project.id,
            KnowledgeCategory.category_key == CATEGORY_KEY,
        )
    )
    if category is None or category.active_revision_id is None:
        print(f"{project.slug}: no active {CATEGORY_KEY} category, nothing to patch")
        return False
    active = await db.get(KnowledgeCategoryRevision, category.active_revision_id)
    payload = json.loads(json.dumps(active.normalized_payload))  # deep copy
    if not _patch_contacts(payload):
        print(f"{project.slug}: nothing to patch")
        return False

    model = CATEGORY_DOCUMENT_MODELS[KnowledgeCategoryKey(CATEGORY_KEY)]
    document = model.model_validate(payload)
    latest = await db.scalar(
        select(func.max(KnowledgeCategoryRevision.revision_no)).where(
            KnowledgeCategoryRevision.category_id == category.id
        )
    )
    revision = KnowledgeCategoryRevision(
        category_id=category.id,
        revision_no=int(latest or 0) + 1,
        status=KnowledgeCategoryRevisionStatus.STAGED,
        source_filename=SOURCE_FILENAME,
        source_markdown=build_source_markdown(document.model_dump(mode="json", exclude_none=True)),
        normalized_payload=document.model_dump(mode="json"),
        content_sha256=category_checksum(document),
        created_by=admin_id,
    )
    db.add(revision)
    await db.flush()
    await record_audit(
        db,
        action=AUDIT_ACTION,
        actor_id=admin_id,
        target_type="knowledge_category_revision",
        target_id=str(revision.id),
        payload={"project_id": str(project.id), "category": CATEGORY_KEY},
    )
    await db.commit()
    await service.activate_revision(revision.id, embedder, start_category_authority=False)
    print(f"{project.slug}: patched+activated {CATEGORY_KEY} rev {revision.revision_no}")
    return True


def _patch_text_row(row) -> bool:
    raw = _patched_text(row.raw_text, normalized=False)
    normalized = _patched_text(row.normalized_text, normalized=True)
    if raw is not None:
        row.raw_text = raw
    if normalized is not None:
        row.normalized_text = normalized
    return raw is not None or normalized is not None


async def _patch_text(db, admin_id, project) -> int:
    """Replace the old contact in the project's raw KB text; returns rows changed."""
    changed = 0
    documents = (
        await db.execute(select(KnowledgeDocument).where(KnowledgeDocument.project_id == project.id))
    ).scalars()
    for document in documents:
        patched = _patched_text(document.raw_text, normalized=False)
        if patched is not None:
            document.raw_text = patched
            changed += 1
    files = (await db.execute(select(KBTextFile).where(KBTextFile.project_id == project.id))).scalars()
    for row in files:
        changed += int(_patch_text_row(row))
    if project.knowledge_base_id is not None:
        direct = await db.scalar(
            select(KnowledgeBaseDirectFile).where(
                KnowledgeBaseDirectFile.knowledge_base_id == project.knowledge_base_id
            )
        )
        if direct is not None:
            changed += int(_patch_text_row(direct))
    if changed:
        await record_audit(
            db,
            action=f"{AUDIT_ACTION}_text",
            actor_id=admin_id,
            target_type="project",
            target_id=str(project.id),
            payload={"rows": changed},
        )
    print(f"{project.slug}: text rows rewritten {changed}")
    return changed


def _stale(column):
    return or_(
        column.ilike("%0372294135%"),
        column.ilike("%0372.294.135%"),
        column.ilike("%minh anh%"),
    )


async def _projects_still_carrying_the_old_contact(db) -> list[str]:
    direct_files = select(KnowledgeBaseDirectFile.knowledge_base_id).where(
        _stale(KnowledgeBaseDirectFile.raw_text)
    )
    conditions = (
        Project.id.in_(
            select(KnowledgeDocument.project_id).where(_stale(KnowledgeDocument.raw_text))
        ),
        Project.id.in_(select(KBTextFile.project_id).where(_stale(KBTextFile.raw_text))),
        Project.knowledge_base_id.in_(direct_files),
    )
    slugs = await db.scalars(select(Project.slug).where(or_(*conditions)).order_by(Project.slug))
    return list(slugs)


async def main() -> int:
    async with async_session() as db:
        projects = (await db.execute(select(Project).order_by(Project.slug))).scalars().all()
        if not projects:
            print("no projects", file=sys.stderr)
            return 2
        admin = await db.scalar(
            select(User)
            .where(User.role == Role.admin, User.disabled.is_(False))
            .order_by(User.created_at, User.id)
            .limit(1)
        )
        if admin is None:
            print("no active admin", file=sys.stderr)
            return 2
        openrouter = await IntegrationSettingsService(db).resolve_openrouter()
        from app.graph.clients import build_embedder

        embedder = build_embedder(openrouter_api_key=openrouter.api_key)
        service = KnowledgeCategoryService(db)
        patched = []
        for project in projects:
            if await _patch_category(db, service, embedder, admin.id, project):
                patched.append(project)
        text_rows = 0
        for project in patched:
            text_rows += await _patch_text(db, admin.id, project)
        if patched:
            await db.commit()
            await bump_kb_caches()
        print(
            f"projects patched: {len(patched)} of {len(projects)}; "
            f"text rows rewritten: {text_rows}"
        )
        stale = await _projects_still_carrying_the_old_contact(db)
        if stale:
            print("WARNING: KB text still carries the old contact: " + ", ".join(stale))
    print(
        "done — now rebuild direct-context chunks: "
        "python -m scripts.backfill_direct_context_chunks"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
