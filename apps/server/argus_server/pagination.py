"""FastAPI list parameters and SQLAlchemy keyset pagination."""

from base64 import urlsafe_b64decode, urlsafe_b64encode
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
from hmac import compare_digest, digest
from json import dumps
from typing import Annotated, Any, Literal, cast
from uuid import UUID

from fastapi import Depends, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
)
from sqlalchemy import ColumnElement, SQLColumnExpression, and_, or_, true

from argus_server.problems import ConventionError, ConventionProblem

MAX_CURSOR_LENGTH = 8192
type CursorValue = str | int | float | bool | None


class ListParameters(BaseModel):
    """Subclass with the allowed, typed query filters for a resource."""

    model_config = ConfigDict(extra="forbid")

    limit: int = Field(50, ge=1, le=200)
    cursor: str | None = Field(None, max_length=MAX_CURSOR_LENGTH)
    sort: str | None = Field(None, max_length=256)


class CursorState(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", allow_inf_nan=False)

    version: Literal[1] = 1
    selection: str
    as_of: AwareDatetime
    values: tuple[CursorValue, ...]
    id: UUID


class CursorCodec:
    """Sign public sort values and a public UUID with a shared server-side key."""

    def __init__(self, key: bytes) -> None:
        if len(key) < 32:
            raise ValueError("The cursor signing key must be at least 32 bytes.")
        self.key = key

    def encode(self, state: CursorState) -> str:
        payload = state.model_dump_json().encode("utf-8")
        signature = digest(self.key, payload, "sha256")
        token = urlsafe_b64encode(signature + payload).rstrip(b"=").decode("ascii")
        if len(token) > MAX_CURSOR_LENGTH:
            raise ValueError("The public sort values exceed the cursor size limit.")
        return token

    def decode(self, token: str) -> CursorState:
        try:
            if len(token) > MAX_CURSOR_LENGTH:
                raise ValueError
            data = urlsafe_b64decode(token + "=" * (-len(token) % 4))
            if urlsafe_b64encode(data).rstrip(b"=").decode("ascii") != token:
                raise ValueError
            signature, payload = data[:32], data[32:]
            if not compare_digest(signature, digest(self.key, payload, "sha256")):
                raise ValueError
            return CursorState.model_validate_json(payload)
        except ValueError:
            raise ConventionError(ConventionProblem.PAGINATION) from None


@dataclass(frozen=True)
class SortTerm:
    field: str
    descending: bool = False


def parse_sort(value: str, fields: Collection[str]) -> tuple[SortTerm, ...]:
    terms = tuple(
        SortTerm(term.removeprefix("-"), term.startswith("-"))
        for term in value.split(",")
    )
    names = [term.field for term in terms]
    if (
        any(name not in fields and name != "id" for name in names)
        or len(names) != len(set(names))
        or "id" in names[:-1]
    ):
        raise ConventionError(ConventionProblem.QUERY)
    return terms if names[-1] == "id" else (*terms, SortTerm("id"))


class Page[Item](BaseModel):
    items: list[Item]
    as_of: AwareDatetime
    next_cursor: str | None


@dataclass(frozen=True)
class ListQuery[Params: ListParameters]:
    parameters: Params
    sort: tuple[SortTerm, ...]
    as_of: datetime
    cursor: CursorState | None
    selection: str
    codec: CursorCodec

    def order_by(
        self, columns: Mapping[str, SQLColumnExpression[Any]]
    ) -> tuple[ColumnElement[Any], ...]:
        return tuple(
            (
                columns[term.field].desc()
                if term.descending
                else columns[term.field].asc()
            ).nulls_last()
            for term in self.sort
        )

    def seek(
        self, columns: Mapping[str, SQLColumnExpression[Any]]
    ) -> ColumnElement[bool]:
        """Apply the same lexicographic ordering to the bound cursor values."""
        if self.cursor is None:
            return true()
        alternatives: list[ColumnElement[bool]] = []
        equal: list[ColumnElement[bool]] = []
        for term, raw_value in zip(
            self.sort, (*self.cursor.values, self.cursor.id), strict=True
        ):
            column = columns[term.field]
            if raw_value is None:
                equal.append(column.is_(None))
                continue
            try:
                sql_type = cast(ColumnElement[Any], column).type
                value = TypeAdapter(sql_type.python_type).validate_python(raw_value)
            except ValidationError:
                raise ConventionError(ConventionProblem.PAGINATION) from None
            after = column < value if term.descending else column > value
            alternatives.append(and_(*equal, or_(after, column.is_(None))))
            equal.append(column == value)
        return or_(*alternatives)

    def finish[Item](
        self,
        rows: Sequence[Item],
        *,
        public_id: Callable[[Item], UUID],
        sort_value: Callable[[Item, str], object],
    ) -> Page[Item]:
        """Build the page from at most limit + 1 rows in the requested order."""
        items = list(rows[: self.parameters.limit])
        next_cursor = None
        if len(rows) > self.parameters.limit:
            last = items[-1]
            next_cursor = self.codec.encode(
                CursorState(
                    selection=self.selection,
                    as_of=self.as_of,
                    values=tuple(
                        jsonable_encoder(
                            sort_value(last, term.field), custom_encoder={Decimal: str}
                        )
                        for term in self.sort[:-1]
                    ),
                    id=public_id(last),
                )
            )
        return Page(items=items, as_of=self.as_of, next_cursor=next_cursor)


def mark_list_query(request: Request) -> None:
    request.state.list_query = True


def encode_filters(value: object) -> Any:
    """Normalize sets at any depth while preserving the order of sequences."""

    def encode_set(items: set[object] | frozenset[object]) -> list[Any]:
        return sorted(
            (encode_filters(item) for item in items),
            key=lambda item: dumps(item, sort_keys=True),
        )

    return jsonable_encoder(
        value, custom_encoder={set: encode_set, frozenset: encode_set}
    )


def list_query_dependency[Params: ListParameters](
    parameters: type[Params],
    *,
    sort_fields: Collection[str],
    default_sort: str,
) -> Callable[..., ListQuery[Params]]:
    fields = frozenset(sort_fields)
    default = parse_sort(default_sort, fields)

    def resolve(
        request: Request,
        _: Annotated[None, Depends(mark_list_query)],
        query: Params,
    ) -> ListQuery[Params]:
        if any(
            len(request.query_params.getlist(key)) > 1 for key in ("limit", "cursor")
        ):
            raise ConventionError(ConventionProblem.PAGINATION)
        if len(request.query_params.getlist("sort")) > 1:
            raise ConventionError(ConventionProblem.QUERY)
        sort = default if query.sort is None else parse_sort(query.sort, fields)
        codec: CursorCodec | None = request.app.state.cursor_codec
        if codec is None:
            raise HTTPException(503)
        scope = (
            request.scope["route"].path,
            jsonable_encoder(request.path_params),
            [(term.field, term.descending) for term in sort],
            encode_filters(query.model_dump(exclude={"limit", "cursor", "sort"})),
        )
        selection = sha256(dumps(scope, sort_keys=True).encode("utf-8")).hexdigest()
        cursor = None if query.cursor is None else codec.decode(query.cursor)
        if cursor is not None and (
            cursor.selection != selection or len(cursor.values) != len(sort) - 1
        ):
            raise ConventionError(ConventionProblem.PAGINATION)
        as_of = datetime.now(UTC) if cursor is None else cursor.as_of.astimezone(UTC)
        return ListQuery(query, sort, as_of, cursor, selection, codec)

    # FastAPI needs the concrete model to declare and validate each query filter.
    resolve.__annotations__["query"] = Annotated[parameters, Query()]
    return resolve
