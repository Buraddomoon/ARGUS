"""Base Problem Details catalog from the REST API v1 contract."""

from collections.abc import Mapping
from enum import Enum
from http import HTTPStatus

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

from argus_server.validation_locations import validation_location

PROBLEM_MEDIA_TYPE = "application/problem+json"
HTTP_TITLES = {status.value: status.phrase for status in HTTPStatus}
BASE_TYPES = {
    401: "urn:uuid:bb3e6948-a1aa-41b9-a5de-6c83ff312bd8",
    403: "urn:uuid:13097bfd-a05a-48e9-8845-33347a496bb5",
    404: "urn:uuid:60f9982f-7bc5-436b-b588-1bffd17ccdab",
    409: "urn:uuid:060591f4-0d67-416d-8850-8697ff31193f",
    422: "urn:uuid:7c86ffb4-25b4-46ba-ba04-59df01279736",
    429: "urn:uuid:edd9e593-68a3-49cc-ac72-75e37d83d3f1",
    500: "urn:uuid:da43b7bb-9588-482b-9b81-8ce96202107f",
    503: "urn:uuid:03f4343a-438a-4774-ad2f-341423a6c73c",
}


class ConventionProblem(Enum):
    PAGINATION = (
        400,
        "urn:uuid:ec26fad8-f91e-4200-a7b1-76b5e200f473",
        "The cursor or page limit is invalid.",
    )
    QUERY = (
        400,
        "urn:uuid:ca63b0cc-4f16-464c-998f-0c4af30f670b",
        "The sort or filters are invalid for this resource.",
    )
    KEY_MISMATCH = (
        422,
        "urn:uuid:11f1c722-d288-4c72-9c4a-f9afde3ed880",
        "This idempotency key was used with a different request body.",
    )
    IN_PROGRESS = (
        409,
        "urn:uuid:17d8b3cb-70c1-44c6-85b8-ea1adbc157c0",
        "Timed out waiting for the operation associated with this idempotency key.",
    )
    PRECONDITION = (
        412,
        "urn:uuid:ccf62f9f-5c0f-4ef9-8bc0-4798215170e6",
        "If-Match does not match the current ETag.",
    )


class ConventionError(Exception):
    def __init__(self, problem: ConventionProblem) -> None:
        super().__init__(problem.name)
        self.problem = problem


class ProblemDetails(BaseModel):
    type: str
    title: str
    status: int
    detail: str
    instance: str
    request_id: str


class ProblemResponse(JSONResponse):
    media_type = PROBLEM_MEDIA_TYPE


def problem_response(
    request: Request,
    status: int,
    *,
    headers: Mapping[str, str] | None = None,
    extensions: Mapping[str, object] | None = None,
    convention: ConventionProblem | None = None,
) -> ProblemResponse:
    title = HTTP_TITLES.get(status, "HTTP Error")
    detail = {
        422: "The request did not match the expected input.",
        500: "An unexpected error prevented the request from completing.",
        503: "The service is temporarily unavailable.",
    }.get(status, title)
    problem_type = BASE_TYPES.get(status, "about:blank")
    if convention is not None:
        _, problem_type, detail = convention.value
    request_id: str = request.state.request_id
    problem = ProblemDetails(
        type=problem_type,
        title=title,
        status=status,
        detail=detail,
        instance=f"urn:uuid:{request_id}",
        request_id=request_id,
    )
    return ProblemResponse(
        {**(extensions or {}), **problem.model_dump()},
        status_code=status,
        headers=headers,
    )


async def http_problem(request: Request, exc: Exception) -> ProblemResponse:
    assert isinstance(exc, HTTPException)
    return problem_response(request, exc.status_code, headers=exc.headers)


async def convention_problem(request: Request, exc: Exception) -> ProblemResponse:
    assert isinstance(exc, ConventionError)
    status, _, _ = exc.problem.value
    return problem_response(request, status, convention=exc.problem)


async def invalid_request_problem(request: Request, exc: Exception) -> ProblemResponse:
    assert isinstance(exc, RequestValidationError)
    errors = exc.errors()
    if getattr(request.state, "list_query", False):
        query_errors = [error for error in errors if error["loc"][:1] == ("query",)]
        if query_errors:
            pagination = any(
                error["loc"][1:2] in (("cursor",), ("limit",)) for error in query_errors
            )
            problem = (
                ConventionProblem.PAGINATION if pagination else ConventionProblem.QUERY
            )
            return await convention_problem(request, ConventionError(problem))
    safe_errors = []
    for error in errors:
        code = error["type"]
        location = tuple(error["loc"])
        if code == "json_invalid":
            location = location[:1]
        source, path = validation_location(request, location)
        safe_errors.append({"source": source, "path": path, "code": code})
    return problem_response(request, 422, extensions={"errors": safe_errors})
