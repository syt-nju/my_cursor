#!/usr/bin/env python3
"""Convert task records into vLLM custom benchmark JSONL."""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import pathlib
import statistics
import sys
from collections.abc import Iterable
from typing import Any

logger = logging.getLogger("prepare-benchmark-dataset")

OUTPUT_FIELD_CANDIDATES = (
    "output_tokens",
    "max_completion_tokens",
    "max_tokens",
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert JSON/JSONL records to vLLM custom benchmark JSONL."
    )
    parser.add_argument("source", type=pathlib.Path)
    parser.add_argument("target", type=pathlib.Path)
    parser.add_argument(
        "--prompt-field",
        default="prompt",
        help="Source field used directly as prompt (default: prompt).",
    )
    parser.add_argument(
        "--template-file",
        type=pathlib.Path,
        help="UTF-8 format template, e.g. 'Context:\\n{context}\\nQ:\\n{question}'.",
    )
    parser.add_argument(
        "--output-field",
        help="Source field containing maximum output tokens. Auto-detected if omitted.",
    )
    parser.add_argument(
        "--default-output-tokens",
        type=int,
        default=256,
        help="Fallback maximum output tokens (default: 256).",
    )
    parser.add_argument(
        "--deduplicate",
        action="store_true",
        help="Remove exact duplicate prompt/output-token pairs.",
    )
    parser.add_argument(
        "--manifest",
        type=pathlib.Path,
        help="Manifest path (default: TARGET.manifest.json).",
    )
    return parser.parse_args()


def sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_records(path: pathlib.Path) -> list[dict[str, Any]]:
    if path.suffix == ".jsonl":
        records = []
        with path.open(encoding="utf-8") as file:
            for line_number, line in enumerate(file, start=1):
                if not line.strip():
                    continue
                record = json.loads(line)
                if not isinstance(record, dict):
                    raise ValueError(
                        f"line {line_number}: each JSONL record must be an object"
                    )
                records.append(record)
        return records

    if path.suffix == ".json":
        with path.open(encoding="utf-8") as file:
            records = json.load(file)
        if not isinstance(records, list) or not all(
            isinstance(record, dict) for record in records
        ):
            raise ValueError("source JSON must be an array of objects")
        return records

    raise ValueError("source must have a .json or .jsonl suffix")


def build_prompt(
    record: dict[str, Any],
    prompt_field: str,
    template: str | None,
) -> str:
    if template is not None:
        prompt = template.format_map(record)
    else:
        prompt = record.get(prompt_field)

    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("mapped prompt must be a non-empty string")
    return prompt.strip()


def get_output_tokens(
    record: dict[str, Any],
    output_field: str | None,
    default: int,
) -> int:
    if output_field is not None:
        if output_field not in record:
            raise ValueError(f"missing output field: {output_field}")
        value = record[output_field]
    else:
        value = default
        for candidate in OUTPUT_FIELD_CANDIDATES:
            if record.get(candidate) is not None:
                value = record[candidate]
                break

    output_tokens = int(value)
    if output_tokens <= 0:
        raise ValueError("output token count must be positive")
    return output_tokens


def convert_records(
    records: Iterable[dict[str, Any]],
    prompt_field: str,
    template: str | None,
    output_field: str | None,
    default_output_tokens: int,
    deduplicate: bool,
) -> list[dict[str, Any]]:
    converted = []
    seen = set()

    for index, record in enumerate(records, start=1):
        try:
            item = {
                "prompt": build_prompt(record, prompt_field, template),
                "output_tokens": get_output_tokens(
                    record,
                    output_field,
                    default_output_tokens,
                ),
            }
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"record {index}: {error}") from error

        fingerprint = json.dumps(item, ensure_ascii=False, sort_keys=True)
        if deduplicate and fingerprint in seen:
            continue
        seen.add(fingerprint)
        converted.append(item)

    if not converted:
        raise ValueError("no benchmark records were produced")
    return converted


def write_json(path: pathlib.Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def write_jsonl(path: pathlib.Path, records: Iterable[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = path.with_suffix(path.suffix + ".tmp")
    with temporary_path.open("w", encoding="utf-8") as file:
        for record in records:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
    temporary_path.replace(path)


def build_manifest(
    args: argparse.Namespace,
    records: list[dict[str, Any]],
    template: str | None,
) -> dict[str, Any]:
    prompt_lengths = [len(record["prompt"]) for record in records]
    output_lengths = [record["output_tokens"] for record in records]
    return {
        "format": "vllm-custom-jsonl",
        "source_path": str(args.source.resolve()),
        "source_sha256": sha256(args.source),
        "target_path": str(args.target.resolve()),
        "target_sha256": sha256(args.target),
        "record_count": len(records),
        "mapping": {
            "prompt_field": None if template is not None else args.prompt_field,
            "template_file": (
                str(args.template_file.resolve()) if args.template_file else None
            ),
            "output_field": args.output_field,
            "default_output_tokens": args.default_output_tokens,
            "deduplicate": args.deduplicate,
        },
        "prompt_chars": {
            "min": min(prompt_lengths),
            "median": statistics.median(prompt_lengths),
            "max": max(prompt_lengths),
        },
        "output_tokens": {
            "min": min(output_lengths),
            "median": statistics.median(output_lengths),
            "max": max(output_lengths),
        },
    }


def run(args: argparse.Namespace) -> None:
    if args.default_output_tokens <= 0:
        raise ValueError("--default-output-tokens must be positive")
    if args.source.resolve() == args.target.resolve():
        raise ValueError("source and target must be different files")

    template = (
        args.template_file.read_text(encoding="utf-8")
        if args.template_file
        else None
    )
    source_records = load_records(args.source)
    target_records = convert_records(
        source_records,
        prompt_field=args.prompt_field,
        template=template,
        output_field=args.output_field,
        default_output_tokens=args.default_output_tokens,
        deduplicate=args.deduplicate,
    )
    write_jsonl(args.target, target_records)

    manifest_path = args.manifest or args.target.with_suffix(
        args.target.suffix + ".manifest.json"
    )
    manifest = build_manifest(args, target_records, template)
    write_json(manifest_path, manifest)
    logger.info(
        "Converted %d source records into %d benchmark records",
        len(source_records),
        len(target_records),
    )
    logger.info("Dataset: %s", args.target)
    logger.info("Manifest: %s", manifest_path)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        run(parse_args())
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as error:
        logger.error("Dataset preparation failed: %s", error)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
