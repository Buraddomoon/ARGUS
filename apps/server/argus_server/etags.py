"""Strong ETags and FastAPI edit preconditions."""

from dataclasses import dataclass
from hashlib import sha256
from re import compile
from typing import Annotated

from fastapi import Header

from argus_server.problems import ConventionError, ConventionProblem

ENTITY_TAG = r'(?:W/)?"[\x21\x23-\x7e\x80-\xff]*"'
TAG_LIST = compile(rf"[ \t]*{ENTITY_TAG}(?:[ \t]*,[ \t]*{ENTITY_TAG})*[ \t]*")
TAGS = compile(ENTITY_TAG)


def strong_etag(representation: bytes) -> str:
    return f'"{sha256(representation).hexdigest()}"'


@dataclass(frozen=True)
class EditPrecondition:
    tags: tuple[str, ...]

    def check(self, current: str | None) -> None:
        """Check against the locked current version before writing the resource."""
        if current is None or (
            self.tags != ("*",)
            and (current.startswith("W/") or current not in self.tags)
        ):
            raise ConventionError(ConventionProblem.PRECONDITION)


def if_match(
    if_match: Annotated[list[str], Header(alias="If-Match")],
) -> EditPrecondition:
    value = ",".join(if_match).strip(" \t")
    if value == "*":
        return EditPrecondition(("*",))
    if not TAG_LIST.fullmatch(value):
        raise ConventionError(ConventionProblem.PRECONDITION)
    return EditPrecondition(tuple(TAGS.findall(value)))
