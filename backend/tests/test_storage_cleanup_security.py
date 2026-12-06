from types import SimpleNamespace
from uuid import uuid4

from app.api.routes import documents
from app.core.auth import AuthenticatedUser


class TaskQuery:
    def __init__(self, tasks):
        self.tasks = tasks

    def all(self):
        return self.tasks


class FakeDB:
    def __init__(self, tasks):
        self.tasks = tasks
        self.commits = 0

    def scalars(self, statement):
        return TaskQuery(self.tasks)

    def commit(self):
        self.commits += 1


def make_user():
    return AuthenticatedUser(
        id=uuid4(),
        email="cleanup-owner@example.test",
        access_token="synthetic-test-token",
    )


def make_task(owner_id, storage_key):
    return SimpleNamespace(
        id=uuid4(),
        owner_id=owner_id,
        storage_key=storage_key,
        operation="delete_object",
        status="pending",
        attempts=0,
        last_error_code=None,
    )


def test_cleanup_key_must_belong_to_authenticated_owner():
    owner_id = uuid4()

    assert documents._cleanup_key_belongs_to_owner(
        f"{owner_id}/document-1", owner_id
    )
    assert not documents._cleanup_key_belongs_to_owner(
        f"{uuid4()}/document-1", owner_id
    )
    assert not documents._cleanup_key_belongs_to_owner(
        f"other-prefix/{owner_id}/document-1", owner_id
    )


def test_retry_marks_mismatched_storage_key_failed_without_deleting(monkeypatch):
    user = make_user()
    task = make_task(user.id, f"{uuid4()}/foreign-document")
    db = FakeDB([task])

    def unexpected_delete(*args, **kwargs):
        raise AssertionError("Foreign storage object must never be deleted")

    monkeypatch.setattr(documents, "_delete_storage_object", unexpected_delete)

    result = documents.retry_pending_storage_cleanup(
        user, SimpleNamespace(is_active=True), db
    )

    assert result == {"processed": 1, "completed": 0, "pending": 1}
    assert task.status == "failed"
    assert task.last_error_code == "storage_key_owner_mismatch"
    assert task.attempts == 0
    assert db.commits == 1


def test_retry_deletes_only_owner_storage_key(monkeypatch):
    user = make_user()
    task = make_task(user.id, f"{user.id}/owned-document")
    db = FakeDB([task])
    deleted = []

    monkeypatch.setattr(
        documents,
        "_delete_storage_object",
        lambda storage_key, token: deleted.append((storage_key, token)),
    )

    result = documents.retry_pending_storage_cleanup(
        user, SimpleNamespace(is_active=True), db
    )

    assert result == {"processed": 1, "completed": 1, "pending": 0}
    assert deleted == [(task.storage_key, user.access_token)]
    assert task.status == "completed"
    assert task.last_error_code is None
    assert task.attempts == 1
