"""Regenerate or check both client artifacts against one FastAPI export."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.export_openapi import export_openapi

ROOT = Path(__file__).resolve().parents[1]
CLI_MODELS = Path("apps/cli/argus_cli/api_models.py")
WEB_TYPES = Path("apps/web/src/api/schema.d.ts")


def generate(
    *, check: bool = False, web_only: bool = False, output_root: Path = ROOT
) -> int:
    with TemporaryDirectory() as directory:
        temp = Path(directory)
        schema = temp / "openapi.json"
        schema.write_text(export_openapi(), encoding="utf-8")
        raw_types = temp / "schema.raw.d.ts"
        subprocess.run(
            [
                "pnpm",
                "--filter",
                "@argus/web",
                "exec",
                "openapi-typescript",
                str(schema),
                "-o",
                str(raw_types),
            ],
            cwd=ROOT,
            check=True,
        )
        with (
            raw_types.open("rb") as source,
            (temp / WEB_TYPES.name).open("wb") as target,
        ):
            subprocess.run(
                ["pnpm", "exec", "prettier", "--stdin-filepath", str(WEB_TYPES)],
                cwd=ROOT,
                stdin=source,
                stdout=target,
                check=True,
            )

        artifacts = {WEB_TYPES: "Web TypeScript types"}
        if not web_only:
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "datamodel_code_generator",
                    "--input",
                    str(schema),
                    "--input-file-type",
                    "openapi",
                    "--openapi-scopes",
                    "api",
                    "--use-title-as-name",
                    "--output-model-type",
                    "pydantic_v2.BaseModel",
                    "--target-python-version",
                    "3.14",
                    "--extra-fields",
                    "allow",
                    "--collapse-root-models",
                    "--enum-field-as-literal",
                    "all",
                    "--disable-timestamp",
                    "--formatters",
                    "ruff-check",
                    "ruff-format",
                    "--output",
                    str(temp / CLI_MODELS.name),
                ],
                cwd=ROOT,
                check=True,
            )
            artifacts[CLI_MODELS] = "CLI Python models"

        stale = False
        for relative_path, label in artifacts.items():
            generated = temp / relative_path.name
            target_path = output_root / relative_path
            if not check:
                shutil.copyfile(generated, target_path)
            elif (
                not target_path.is_file()
                or target_path.read_bytes() != generated.read_bytes()
            ):
                print(f"{label} are out of date ({relative_path}).", file=sys.stderr)
                stale = True

    if stale:
        print(
            "Run `make generate` and commit the regenerated artifacts.", file=sys.stderr
        )
        return 1
    if check:
        print("OpenAPI client artifacts are up to date.")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--check", action="store_true", help="Compare without writing to the checkout."
    )
    mode.add_argument(
        "--web-only", action="store_true", help="Regenerate the web types only."
    )
    args = parser.parse_args()
    raise SystemExit(generate(check=args.check, web_only=args.web_only))
