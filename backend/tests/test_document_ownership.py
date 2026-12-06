from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api.routes import documents, intelligence
from app.core.auth import AuthenticatedUser


class EmptyScalarDB:
    """A DB stub that models an ID belonging to a different user or not existing."""
    def scalar(self, statement):
        self.statement = statement
        return None

    def scalars(self, statement):
        self.statement = statement
        return SimpleNamespace(all=lambda: [])


def make_user():
    return AuthenticatedUser(
        id=uuid4(),
        email="synthetic@example.test",
        access_token="synthetic-test-token",
    )


def make_profile():
    return SimpleNamespace(is_active=True)


@pytest.mark.parametrize(
    "route_call",
    [
        lambda doc_id, user, db: documents.create_document_signed_url(
            doc_id, user, make_profile(), db
        ),
        lambda doc_id, user, db: documents.delete_document(
            doc_id, user, make_profile(), db
        ),
        lambda doc_id, user, db: intelligence.analyze_document(
            doc_id, user, make_profile(), db
        ),
        lambda doc_id, user, db: intelligence.read_analysis(
            doc_id, user, make_profile(), db
        ),
        lambda doc_id, user, db: intelligence.ask_document(
            doc_id,
            intelligence.QuestionRequest(question="What is the deadline?"),
            user,
            make_profile(),
            db,
        ),
    ],
)
def test_document_operations_hide_documents_not_owned_by_request_user(route_call):
    user = make_user()
    other_users_document_id = uuid4()
    db = EmptyScalarDB()

    with pytest.raises(HTTPException) as error:
        route_call(other_users_document_id, user, db)

    assert error.value.status_code == 404
    assert error.value.detail == "Document not found"


def test_document_listing_is_scoped_to_authenticated_owner():
    user = make_user()
    db = EmptyScalarDB()

    result = documents.list_documents(user, make_profile(), db)

    assert result == []
    compiled = str(db.statement.compile(compile_kwargs={"literal_binds": True}))
    assert "user_documents.owner_id" in compiled
    assert user.id.hex in compiled.replace("-", "")
