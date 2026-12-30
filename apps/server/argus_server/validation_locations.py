"""Project validation error paths onto the declared request schema."""

from collections.abc import Sequence
from types import UnionType
from typing import Annotated, Union, get_args, get_origin

from fastapi import Request
from fastapi.routing import APIRoute
from pydantic import AliasChoices, AliasPath, BaseModel, RootModel
from pydantic.fields import FieldInfo

type Location = tuple[str | int, ...]
PARAM_SOURCES = {"query", "path", "header", "cookie"}


def validation_location(request: Request, location: Location) -> tuple[str, Location]:
    if not location or location[0] not in (*PARAM_SOURCES, "body"):
        return "request", ()
    source = str(location[0])
    path = location[1:]
    route = request.scope.get("route")
    if not path or not isinstance(route, APIRoute):
        return source, ()
    if source == "body":
        return source, declared_path(
            route.body_field.field_info.annotation, path
        ) if route.body_field else ()

    candidates: list[Location] = []
    pending = [route.dependant]
    while pending:
        dependant = pending.pop()
        pending.extend(dependant.dependencies)
        fields = getattr(dependant, f"{source}_params")
        for field in fields:
            path_at_param = field_path(field.name, field.field_info, path)
            if not path_at_param and len(fields) == 1 and source != "path":
                # FastAPI flattens a sole query, header or cookie model.
                path_at_param = declared_path(field.field_info.annotation, path)
            candidates.append(path_at_param)
    return source, max(candidates, key=len, default=())


def field_path(
    name: str, field: FieldInfo, path: Location, *, use_name: bool = False
) -> Location:
    alias = field.validation_alias or field.alias or name
    choices = alias.choices if isinstance(alias, AliasChoices) else [alias]
    aliases = [
        tuple(choice.path) if isinstance(choice, AliasPath) else (choice,)
        for choice in choices
    ]
    if use_name:
        aliases.append((name,))
    for prefix in sorted(aliases, key=len, reverse=True):
        if path[: len(prefix)] == prefix:
            return (*prefix, *declared_path(field.annotation, path[len(prefix) :]))
    return ()


def declared_path(annotation: object, path: Location) -> Location:
    if not path:
        return ()
    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin is Annotated:
        return declared_path(args[0], path)
    if origin in (Union, UnionType):
        alternatives = [
            declared_path(arg, path) for arg in args if arg is not type(None)
        ]
        common: list[str | int] = []
        for parts in zip(*alternatives):
            if len(set(parts)) != 1:
                break
            common.append(parts[0])
        return tuple(common)
    if isinstance(annotation, type) and issubclass(annotation, BaseModel):
        if issubclass(annotation, RootModel):
            return declared_path(annotation.model_fields["root"].annotation, path)
        config = annotation.model_config
        use_name = bool(
            config.get("validate_by_name")
            or config.get("populate_by_name")
            or config.get("loc_by_alias") is False
        )
        return max(
            (
                field_path(name, field, path, use_name=use_name)
                for name, field in annotation.model_fields.items()
            ),
            key=len,
            default=(),
        )
    index = path[0]
    if (
        origin in (list, set, frozenset, tuple, Sequence)
        and type(index) is int
        and index >= 0
        and args
    ):
        if origin is tuple and args[-1] is not Ellipsis:
            if index >= len(args):
                return ()
            item = args[index]
        else:
            item = args[0]
        return (index, *declared_path(item, path[1:]))
    # Mapping keys and positions below an unconstrained value are client data.
    return ()
