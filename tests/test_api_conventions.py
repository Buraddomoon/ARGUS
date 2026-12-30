from base64 import urlsafe_b64decode
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from json import loads
from os import environ
from subprocess import run
from sys import executable
from typing import Annotated
from uuid import UUID, uuid4

import pytest
from argus_server.app import create_app
from argus_server.etags import EditPrecondition, if_match, strong_etag
from argus_server.pagination import (
    ListParameters,
    ListQuery,
    Page,
    list_query_dependency,
)
from argus_server.settings import Settings
from fastapi import Depends, Response
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError
from sqlalchemy import Engine, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from sqlalchemy.pool import StaticPool

PAGINATION = "urn:uuid:ec26fad8-f91e-4200-a7b1-76b5e200f473"
QUERY = "urn:uuid:ca63b0cc-4f16-464c-998f-0c4af30f670b"
PRECONDITION = "urn:uuid:ccf62f9f-5c0f-4ef9-8bc0-4798215170e6"


class Base(DeclarativeBase): ...


class ItemRow(Base):
    __tablename__ = "items"

    internal_id: Mapped[int] = mapped_column(primary_key=True)
    id: Mapped[UUID]
    bucket: Mapped[int | None]
    label: Mapped[str]
    created: Mapped[datetime]


class Item(BaseModel):
    id: UUID
    bucket: int | None
    created: datetime


class ItemQuery(ListParameters):
    label: str | None = Field(None, min_length=1, max_length=24)


@pytest.fixture
def engine() -> Iterator[Engine]:
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def listing(engine: Engine) -> TestClient:
    Base.metadata.create_all(engine)
    app = create_app(Settings(cursor_signing_key=SecretStr("11" * 32)))
    resolve = list_query_dependency(
        ItemQuery,
        sort_fields={"bucket", "created"},
        default_sort="-bucket,created",
    )

    @app.get("/api/v1/probe/{group}")
    def read(
        group: str, query: Annotated[ListQuery[ItemQuery], Depends(resolve)]
    ) -> Page[Item]:
        columns = {
            "bucket": ItemRow.bucket,
            "created": ItemRow.created,
            "id": ItemRow.id,
        }
        statement = (
            select(ItemRow)
            .where(ItemRow.created <= query.as_of, query.seek(columns))
            .order_by(*query.order_by(columns))
            .limit(query.parameters.limit + 1)
        )
        if query.parameters.label is not None:
            statement = statement.where(ItemRow.label == query.parameters.label)
        with Session(engine) as session:
            rows = [
                Item(id=row.id, bucket=row.bucket, created=row.created)
                for row in session.scalars(statement)
            ]
        return query.finish(
            rows,
            public_id=lambda row: row.id,
            sort_value=lambda row, field: getattr(row, field),
        )

    return TestClient(app)


def test_cursor_uses_public_ids_and_passes_all_ties(
    engine: Engine, listing: TestClient
) -> None:
    ids = sorted(uuid4() for _ in range(5))
    created = datetime.now(UTC) - timedelta(seconds=1)
    with Session(engine) as session, session.begin():
        session.add_all(
            ItemRow(
                internal_id=12345000 + index,
                id=ids[index],
                bucket=bucket,
                label="fixture",
                created=created,
            )
            for index, bucket in enumerate([9, 9, 3, None, None])
        )
        session.add(ItemRow(id=uuid4(), bucket=10, label="other", created=created))

    first = listing.get("/api/v1/probe/group?limit=1&label=fixture").json()
    token = first["next_cursor"]
    payload = urlsafe_b64decode(token + "=" * (-len(token) % 4))[32:]
    assert str(ids[0]).encode() in payload
    assert b"12345000" not in payload
    assert b"internal_id" not in payload
    with Session(engine) as session, session.begin():
        session.add(
            ItemRow(id=uuid4(), bucket=8, label="fixture", created=datetime.now(UTC))
        )

    snapshots = {first["as_of"]}
    actual = list(first["items"])
    for _ in range(4):
        result = listing.get(
            "/api/v1/probe/group",
            params={"cursor": token, "limit": 1, "label": "fixture"},
        )
        assert result.status_code == 200, result.text
        page = result.json()
        snapshots.add(page["as_of"])
        actual.extend(page["items"])
        token = page["next_cursor"]
    assert token is None
    assert len(snapshots) == 1
    assert [item["id"] for item in actual] == list(map(str, ids))

    descending = listing.get(
        "/api/v1/probe/group?sort=-bucket,-id&label=fixture"
    ).json()
    assert [item["id"] for item in descending["items"][:2]] == [
        str(ids[1]),
        str(ids[0]),
    ]
    assert [item["id"] for item in descending["items"][-2:]] == [
        str(ids[4]),
        str(ids[3]),
    ]


def test_cursor_cannot_change_route_sort_or_filter(
    engine: Engine, listing: TestClient
) -> None:
    with Session(engine) as session, session.begin():
        session.add_all(
            ItemRow(id=uuid4(), bucket=5, label="fixture", created=datetime.now(UTC))
            for _ in range(2)
        )
    path = "/api/v1/probe/group"
    token = listing.get(path, params={"limit": 1, "label": "fixture"}).json()[
        "next_cursor"
    ]
    tampered = ("A" if token[0] != "A" else "B") + token[1:]
    for url, parameters in [
        (path, {"cursor": tampered, "label": "fixture"}),
        (path, {"cursor": token, "label": "other"}),
        (path, {"cursor": token, "label": "fixture", "sort": "bucket"}),
        ("/api/v1/probe/other", {"cursor": token, "label": "fixture"}),
    ]:
        response = listing.get(url, params=parameters)
        assert response.status_code == 400
        assert response.json()["type"] == PAGINATION


@pytest.mark.parametrize(
    ("query", "family"),
    [
        ("limit=0", PAGINATION),
        ("limit=201", PAGINATION),
        ("limit=2&limit=3", PAGINATION),
        ("cursor=bad", PAGINATION),
        ("sort=internal_id", QUERY),
        ("sort=label", QUERY),
        ("sort=id,bucket", QUERY),
        ("sort=bucket,-bucket", QUERY),
        ("sort=", QUERY),
        ("unexpected=private-value", QUERY),
        ("label=", QUERY),
    ],
)
def test_list_query_validation(listing: TestClient, query: str, family: str) -> None:
    response = listing.get(f"/api/v1/probe/group?{query}")
    assert response.status_code == 400
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["type"] == family
    assert response.json()["request_id"] == response.headers["x-request-id"]
    assert "private-value" not in response.text


def test_list_dependency_declares_the_filters_in_openapi(listing: TestClient) -> None:
    endpoint = listing.get("/api/v1/openapi.json").json()["paths"][
        "/api/v1/probe/{group}"
    ]["get"]
    params = {
        parameter["name"]: parameter["schema"]
        for parameter in endpoint["parameters"]
        if parameter["in"] == "query"
    }
    assert params.keys() == {"cursor", "sort", "limit", "label"}
    assert params["limit"]["maximum"] == 200


def test_cursor_is_portable_across_processes_with_different_set_order() -> None:
    script = """
from json import dumps
from sys import argv
from typing import Annotated
from uuid import uuid4

from argus_server.app import create_app
from argus_server.pagination import ListParameters, ListQuery, list_query_dependency
from fastapi import Depends
from fastapi.testclient import TestClient


class Filters(ListParameters):
    labels: set[str]


resolve = list_query_dependency(Filters, sort_fields=set(), default_sort="id")
app = create_app()


@app.get("/probe")
def probe(query: Annotated[ListQuery[Filters], Depends(resolve)]):
    page = query.finish([uuid4(), uuid4()], public_id=lambda item: item,
                        sort_value=lambda item, field: item)
    return {"cursor": page.next_cursor, "order": list(query.parameters.labels)}


params = [("labels", value) for value in "abcdwxyz"] + [("limit", "1")]
if len(argv) > 1:
    params.reverse()
    params.append(("cursor", argv[1]))
response = TestClient(app).get("/probe", params=params)
assert response.status_code == 200, response.text
print(dumps(response.json()))
"""

    def process(seed: str, *arguments: str) -> str:
        return run(
            [executable, "-c", script, *arguments],
            env={
                **environ,
                "PYTHONHASHSEED": seed,
                "ARGUS_CURSOR_SIGNING_KEY": "11" * 32,
            },
            capture_output=True,
            text=True,
            check=True,
            timeout=20,
        ).stdout.splitlines()[-1]

    first = loads(process("1"))
    second = loads(process("2", first["cursor"]))
    assert first["order"] != second["order"]


def test_cursor_setting_has_no_default_and_rejects_invalid_key(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("ARGUS_CURSOR_SIGNING_KEY", raising=False)
    monkeypatch.delenv("ARGUS_SECRETS_DIR", raising=False)
    resolve = list_query_dependency(
        ListParameters, sort_fields=set(), default_sort="id"
    )
    app = create_app()

    @app.get("/probe")
    def list_probe(
        query: Annotated[ListQuery[ListParameters], Depends(resolve)],
    ) -> bool:
        return True

    client = TestClient(app)
    assert client.get("/api/v1/meta").status_code == 200
    assert client.get("/probe").status_code == 503
    monkeypatch.setenv("ARGUS_CURSOR_SIGNING_KEY", "malformed-test-key")
    with pytest.raises(ValidationError, match="64 hexadecimal characters") as error:
        create_app()
    assert "malformed-test-key" not in str(error.value)


class ValidationItem(BaseModel):
    limit: int = Field(alias="pageLimit")


class ValidationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[ValidationItem]
    attributes: dict[str, int]


def test_validation_paths_only_include_declared_fields_and_array_indices() -> None:
    app = create_app()

    @app.post("/api/v1/validation-probe")
    def validate(payload: ValidationPayload, offset: int) -> bool:
        return True

    response = TestClient(app).post(
        "/api/v1/validation-probe?offset=private-query-value",
        json={
            "items": [{"pageLimit": "private-limit"}],
            "attributes": {"private-map-key": "private-map-value"},
            "private-extra-key": "private-extra-value",
        },
    )
    assert response.status_code == 422
    assert response.json()["errors"] == [
        {"source": "query", "path": ["offset"], "code": "int_parsing"},
        {"source": "body", "path": ["items", 0, "pageLimit"], "code": "int_parsing"},
        {"source": "body", "path": ["attributes"], "code": "int_parsing"},
        {"source": "body", "path": [], "code": "extra_forbidden"},
    ]
    assert "private-" not in response.text


def test_edit_precondition_checks_current_strong_tag_and_preserves_state() -> None:
    app = create_app()
    value = b"first"

    @app.put("/api/v1/edit-probe")
    def edit(condition: Annotated[EditPrecondition, Depends(if_match)]) -> Response:
        nonlocal value
        condition.check(strong_etag(value))
        value = b"second"
        return Response(value, headers={"ETag": strong_etag(value)})

    with TestClient(app) as client:
        first_tag = strong_etag(b"first")
        for header in (f"W/{first_tag}", '"stale"', "malformed", f"*,{first_tag}"):
            stale = client.put("/api/v1/edit-probe", headers={"If-Match": header})
            assert stale.status_code == 412
            assert stale.json()["type"] == PRECONDITION
            assert value == b"first"
        missing = client.put("/api/v1/edit-probe")
        assert missing.status_code == 422
        assert missing.json()["errors"] == [
            {"source": "header", "path": ["If-Match"], "code": "missing"}
        ]

        updated = client.put(
            "/api/v1/edit-probe",
            headers=[("If-Match", '"wrong,tag"'), ("If-Match", first_tag)],
        )
        assert updated.status_code == 200
        assert updated.headers["etag"] == strong_etag(b"second")
        assert (
            client.put(
                "/api/v1/edit-probe", headers={"If-Match": first_tag}
            ).status_code
            == 412
        )
        assert (
            client.put("/api/v1/edit-probe", headers={"If-Match": "*"}).status_code
            == 200
        )
