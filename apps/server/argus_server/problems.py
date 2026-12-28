"""Base Problem Details catalog from the REST API v1 contract."""

from collections.abc import Mapping
from http import HTTPStatus

from fastapi import Request
from pydantic import BaseModel
from starlette.exceptions import HTTPException
from starlette.responses import JSONResponse

PROBLEM_MEDIA_TYPE = "application/problem+json"
HTTP_TITLES = {status.value: status.phrase for status in HTTPStatus}
BASE_TYPES = {
    401: "urn:uuid:bb3e6948-a1aa-41b9-a5de-6c83ff312bd8",
    403: "urn:uuid:13097bfd-a05a-48e9-8845-33347a496bb5",
    404: "urn:uuid:60f9982f-7bc5-436b-b588-1bffd17ccdab",
    409: "urn:uuid:060591f4-0d67-416d-8850-8697ff31193f",
    429: "urn:uuid:edd9e593-68a3-49cc-ac72-75e37d83d3f1",
    500: "urn:uuid:da43b7bb-9588-482b-9b81-8ce96202107f",
    503: "urn:uuid:03f4343a-438a-4774-ad2f-341423a6c73c",
}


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
) -> ProblemResponse:
    title = HTTP_TITLES.get(status, "HTTP Error")
    detail = {
        422: "The request did not match the expected input.",
        500: "An unexpected error prevented the request from completing.",
        503: "The service is temporarily unavailable.",
    }.get(status, title)
    request_id: str = request.state.request_id
    problem = ProblemDetails(
        type=BASE_TYPES.get(status, "about:blank"),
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


async def invalid_request_problem(request: Request, exc: Exception) -> ProblemResponse:
    return problem_response(request, 422)
