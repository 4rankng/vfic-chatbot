"""Cloudfone settings group: resolve / admin view / update behavior.

Follows the typed-double convention of ``test_email_digest_settings.py`` —
the stubs implement only the narrow duck-typed surface the mixin exercises.
"""

# pyright: reportArgumentType=false

import pytest

from app.services.integration_settings import (
    CLOUDFONE_API_KEY,
    CLOUDFONE_AUTH_KEY,
    CLOUDFONE_AUTH_USER,
    CLOUDFONE_ENABLED,
    CLOUDFONE_IGNORE_PHONES,
    CLOUDFONE_RECIPIENTS,
    CLOUDFONE_SERVICE_NAME,
    IntegrationSettingsService,
    CloudfoneRuntimeConfig,
)
from app.shared.domain.errors import ValidationError


class _Settings:
    integration_settings_encryption_key = "test-integration-key"
    jwt_secret = "test-jwt-secret"
    resend_api_key = "env-resend-key"


class _Row:
    def __init__(self, key: str, encrypted_value: str, is_secret: bool = False) -> None:
        self.key = key
        self.encrypted_value = encrypted_value
        self.is_secret = is_secret
        self.updated_by = None


class _ScalarResult:
    def __init__(self, rows) -> None:
        self._rows = rows

    def all(self):
        return self._rows


class _MutableDb:
    def __init__(self, rows=None) -> None:
        self.rows = {row.key: row for row in (rows or [])}
        self.added: list = []
        self.commit_count = 0

    async def scalars(self, _query):
        return _ScalarResult(list(self.rows.values()))

    async def get(self, _model, key):
        return self.rows.get(key)

    def add(self, row) -> None:
        # Settings rows are keyed; audit events are not — keep both visible.
        key = getattr(row, "key", None)
        if key is not None:
            self.rows[key] = row
        self.added.append(row)

    async def flush(self) -> None:
        return None

    async def commit(self) -> None:
        self.commit_count += 1


def _service(db: _MutableDb) -> IntegrationSettingsService:
    return IntegrationSettingsService(db, settings=_Settings())


def _encrypted_row(plain: str) -> str:
    from app.services.integration_settings import IntegrationSettingsCipher

    cipher = IntegrationSettingsCipher(_Settings())
    return cipher.encrypt(plain)


async def test_resolve_defaults_to_off_and_empty():
    service = _service(_MutableDb())
    config = await service.resolve_cloudfone()
    assert config == CloudfoneRuntimeConfig(
        service_name="", auth_user="", auth_key="", recipients=(), enabled=False
    )


async def test_resolve_stored_first_and_parses_rows():
    db = _MutableDb(
        [
            _Row(CLOUDFONE_SERVICE_NAME, "CloudFone"),
            _Row(CLOUDFONE_AUTH_USER, "cloudfone-user"),
            _Row(CLOUDFONE_AUTH_KEY, _encrypted_row("cf-key-123"), True),
            _Row(CLOUDFONE_RECIPIENTS, "ops@vp.vn, hr@vp.vn, ops@vp.vn"),
            _Row(CLOUDFONE_ENABLED, "1"),
        ]
    )
    config = await _service(db).resolve_cloudfone()
    assert config.service_name == "CloudFone"
    assert config.auth_user == "cloudfone-user"
    assert config.auth_key == "cf-key-123"
    assert config.recipients == ("ops@vp.vn", "hr@vp.vn")
    assert config.enabled is True


async def test_resolve_parses_the_ignore_list_typed_and_deduped():
    """Typed entries survive round-trip (canonicalization happens at match
    time); duplicates collapse order-preserving."""
    db = _MutableDb(
        [_Row(CLOUDFONE_IGNORE_PHONES, "0379637289, 0379637289, +84 902 065 233")]
    )
    config = await _service(db).resolve_cloudfone()
    assert config.ignore_phones == ("0379637289", "+84 902 065 233")


async def test_resolve_falls_back_to_the_legacy_single_key_row():
    """A pre-spec deployment's stored api_key rides as AuthKey until re-saved."""
    db = _MutableDb([_Row(CLOUDFONE_API_KEY, _encrypted_row("legacy-key"), True)])
    config = await _service(db).resolve_cloudfone()
    assert config.auth_key == "legacy-key"


async def test_resolve_prefers_the_spec_key_over_the_legacy_row():
    db = _MutableDb(
        [
            _Row(CLOUDFONE_API_KEY, _encrypted_row("legacy-key"), True),
            _Row(CLOUDFONE_AUTH_KEY, _encrypted_row("spec-key"), True),
        ]
    )
    assert (await _service(db).resolve_cloudfone()).auth_key == "spec-key"


async def test_admin_view_masks_the_key_and_reports_effective_state():
    db = _MutableDb(
        [
            _Row(CLOUDFONE_SERVICE_NAME, "CloudFone"),
            _Row(CLOUDFONE_AUTH_USER, "cloudfone-user"),
            _Row(CLOUDFONE_AUTH_KEY, _encrypted_row("cf-key-123"), True),
            _Row(CLOUDFONE_RECIPIENTS, "ops@vp.vn"),
            _Row(CLOUDFONE_ENABLED, "1"),
        ]
    )
    view = await _service(db).admin_cloudfone_view()
    assert view["service_name"] == "CloudFone"
    assert view["auth_user"] == "cloudfone-user"
    assert view["auth_key"] == {"configured": True, "preview": f"{len('cf-key-123')} ký tự"}
    assert "cf-key-123" not in str(view)
    assert view["recipients"] == ["ops@vp.vn"]
    assert view["enabled"] is True


async def test_admin_view_reports_off_without_recipients_even_when_enabled():
    db = _MutableDb(
        [
            _Row(CLOUDFONE_SERVICE_NAME, "CloudFone"),
            _Row(CLOUDFONE_AUTH_USER, "cloudfone-user"),
            _Row(CLOUDFONE_AUTH_KEY, _encrypted_row("cf-key-123"), True),
        ]
    )
    view = await _service(db).admin_cloudfone_view()
    assert view["enabled"] is False


async def test_admin_view_reports_off_with_a_missing_credential():
    db = _MutableDb(
        [
            _Row(CLOUDFONE_SERVICE_NAME, "CloudFone"),
            _Row(CLOUDFONE_AUTH_USER, "cloudfone-user"),
            _Row(CLOUDFONE_RECIPIENTS, "ops@vp.vn"),
            _Row(CLOUDFONE_ENABLED, "1"),
        ]
    )
    view = await _service(db).admin_cloudfone_view()
    assert view["enabled"] is False


async def test_update_stores_credentials_recipients_and_toggle():
    from app.services.integration_settings import IntegrationSettingsCipher

    db = _MutableDb()

    view = await _service(db).update_cloudfone(
        {
            "service_name": "CloudFone",
            "auth_user": "cloudfone-user",
            "auth_key": "new-key",
            "recipients": ["a@x.com", "a@x.com"],
            "enabled": True,
        },
        actor_id="admin-1",
    )
    assert view["service_name"] == "CloudFone"
    assert view["auth_user"] == "cloudfone-user"
    assert view["auth_key"]["configured"] is True
    assert view["recipients"] == ["a@x.com"]
    assert view["enabled"] is True
    stored = {row.key: row for row in db.rows.values()}
    assert stored[CLOUDFONE_SERVICE_NAME].is_secret is False
    assert stored[CLOUDFONE_AUTH_USER].is_secret is False
    assert stored[CLOUDFONE_AUTH_KEY].is_secret is True
    # The key is encrypted at rest — recoverable only through the cipher.
    assert (
        IntegrationSettingsCipher(_Settings()).decrypt(stored[CLOUDFONE_AUTH_KEY].encrypted_value)
        == "new-key"
    )
    assert stored[CLOUDFONE_RECIPIENTS].encrypted_value == "a@x.com"
    assert stored[CLOUDFONE_ENABLED].encrypted_value == "1"
    assert db.commit_count == 1


async def test_update_omitted_credentials_keep_stored_values():
    from app.services.integration_settings import IntegrationSettingsCipher

    db = _MutableDb(
        [
            _Row(CLOUDFONE_AUTH_KEY, _encrypted_row("old-key"), True),
            _Row(CLOUDFONE_AUTH_USER, "old-user"),
        ]
    )
    await _service(db).update_cloudfone({"enabled": True}, actor_id=None)
    assert (
        IntegrationSettingsCipher(_Settings()).decrypt(db.rows[CLOUDFONE_AUTH_KEY].encrypted_value)
        == "old-key"
    )
    assert db.rows[CLOUDFONE_AUTH_USER].encrypted_value == "old-user"


async def test_update_rejects_unknown_fields():
    with pytest.raises(ValidationError):
        await _service(_MutableDb()).update_cloudfone({"last_sent_at": "x"}, actor_id=None)


async def test_update_rejects_invalid_recipients():
    with pytest.raises(ValidationError):
        await _service(_MutableDb()).update_cloudfone({"recipients": ["khong-phai-email"]}, actor_id=None)


async def test_update_persists_the_ignore_list_without_empties():
    db = _MutableDb()
    view = await _service(db).update_cloudfone(
        {"ignore_phones": ["0379637289", ""]}, actor_id=1
    )
    assert view["ignore_phones"] == ["0379637289"]
    stored = {row.key: row for row in db.rows.values()}
    assert stored[CLOUDFONE_IGNORE_PHONES].encrypted_value == "0379637289"
    assert stored[CLOUDFONE_IGNORE_PHONES].is_secret is False


async def test_update_rejects_invalid_ignore_phones():
    with pytest.raises(ValidationError):
        await _service(_MutableDb()).update_cloudfone({"ignore_phones": ["abc123"]}, actor_id=None)


async def test_update_off_writes_explicit_zero():
    db = _MutableDb([_Row(CLOUDFONE_ENABLED, "1")])
    await _service(db).update_cloudfone({"enabled": False}, actor_id=None)
    assert db.rows[CLOUDFONE_ENABLED].encrypted_value == "0"
