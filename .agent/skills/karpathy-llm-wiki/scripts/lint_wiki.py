#!/usr/bin/env python3

import argparse
import datetime
import logging
import re
from pathlib import Path
from urllib.parse import urlparse

import yaml


REQUIRED_FIELDS = {"title", "topic", "summary", "lang", "updated", "order", "sources", "raw"}
PRECISE_LITERAL = re.compile(
    r"\b\d{4}-\d{2}-\d{2}\b|(?<![\w@.-])[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:\s?(?:%|K|M|B|ms|s|x))?(?![\w.-])",
    re.IGNORECASE,
)
LOGGER = logging.getLogger(__name__)


def parse_front_matter(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}, text

    marker = text.find("\n---\n", 4)
    if marker == -1:
        return {}, text

    header = text[4:marker]
    body = text[marker + 5 :]
    return yaml.safe_load(header) or {}, body


def load_topics(root):
    topics_file = root / "_data" / "wiki_topics.yml"
    if not topics_file.exists():
        return set()
    topics = yaml.safe_load(topics_file.read_text(encoding="utf-8")) or []
    return {topic.get("slug") for topic in topics if isinstance(topic, dict) and topic.get("slug")}


def validate_fields(article, fields):
    issues = []
    for key in ("title", "topic", "summary"):
        if not isinstance(fields.get(key), str) or not fields[key].strip():
            issues.append(f"{article}: {key} must be a non-empty string")
    if fields.get("lang") not in {"zh-CN", "en"}:
        issues.append(f"{article}: lang must be zh-CN or en")

    updated = fields.get("updated")
    if not isinstance(updated, (str, datetime.date)):
        issues.append(f"{article}: updated must be an ISO date")
    if not isinstance(fields.get("order"), int) or fields["order"] < 1:
        issues.append(f"{article}: order must be a positive integer")

    sources = fields.get("sources")
    if not isinstance(sources, list) or not sources:
        issues.append(f"{article}: sources must be a non-empty list")
    else:
        for source in sources:
            if not isinstance(source, dict) or not isinstance(source.get("title"), str):
                issues.append(f"{article}: each source needs a title and URL")
                continue
            parsed = urlparse(str(source.get("url", "")))
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                issues.append(f"{article}: unsafe source URL: {source.get('url', '')}")

    return issues


def resolve_raw_files(root, article, raw_entries):
    issues = []
    resolved = []
    raw_root = (root / "raw").resolve()

    for entry in raw_entries:
        if not isinstance(entry, str):
            issues.append(f"{article}: raw entries must be paths")
            continue
        candidate = (root / entry).resolve()
        if not candidate.is_relative_to(raw_root):
            issues.append(f"{article}: raw path escapes raw/: {entry}")
        elif not candidate.is_file():
            issues.append(f"{article}: missing raw file: {entry}")
        else:
            resolved.append(candidate)

    return resolved, issues


def check_evidence(article, body, raw_files):
    if not raw_files:
        return []

    source_text = "\n".join(path.read_text(encoding="utf-8") for path in raw_files)
    literals = sorted(set(PRECISE_LITERAL.findall(body)))
    return [
        f"{article}: precise claim not found in linked raw files: {literal}"
        for literal in literals
        if literal not in source_text
    ]


def check_internal_links(root, article, body):
    issues = []
    for route in re.findall(r"\]\((/wiki/[^)#?]+)", body):
        relative_route = route.removeprefix("/wiki/").strip("/")
        target = root / "_wiki" / f"{relative_route}.md"
        if not target.is_file():
            issues.append(f"{article}: broken wiki link: {route}")
    return issues


def check_math_delimiters(article, body):
    issues = []
    if re.search(r"\\[\[(]", body):
        issues.append(
            f"{article}: use $...$ / $$...$$ for MathJax; Kramdown strips \\[ and \\("
        )
    for line in body.splitlines():
        if "{#" in line and not re.match(r"^#{1,6} .+", line):
            issues.append(
                f"{article}: put {{#id}} only on heading lines; inline **term** {{#id}} renders as text"
            )
            break
    return issues


def lint_wiki(root):
    root = Path(root)
    wiki_root = root / "_wiki"
    issues = []

    if not wiki_root.is_dir():
        return [f"{wiki_root}: wiki directory does not exist"]

    try:
        topics = load_topics(root)
    except yaml.YAMLError as error:
        LOGGER.error("Failed to parse wiki topics: %s", error)
        return [f"{root / '_data' / 'wiki_topics.yml'}: invalid YAML"]

    for article in sorted(wiki_root.rglob("*.md")):
        relative = article.relative_to(root)
        if len(article.relative_to(wiki_root).parts) != 2:
            issues.append(f"{relative}: articles must use _wiki/<topic>/<slug>.md")

        try:
            fields, body = parse_front_matter(article)
        except yaml.YAMLError as error:
            LOGGER.error("Failed to parse %s: %s", relative, error)
            issues.append(f"{relative}: invalid YAML front matter")
            continue
        if not isinstance(fields, dict):
            issues.append(f"{relative}: front matter must be a mapping")
            continue

        missing = sorted(REQUIRED_FIELDS - fields.keys())
        if missing:
            issues.append(f"{relative}: missing front matter fields: {', '.join(missing)}")
        issues.extend(validate_fields(relative, fields))

        topic = fields.get("topic")
        if topic and topic not in topics:
            issues.append(f"{relative}: unknown topic: {topic}")
        if topic and article.parent.name != topic:
            issues.append(f"{relative}: topic does not match its directory: {topic}")

        raw_entries = fields.get("raw", [])
        if not isinstance(raw_entries, list):
            raw_entries = []
        if not raw_entries:
            issues.append(f"{relative}: no raw files referenced")
        raw_files, raw_issues = resolve_raw_files(root, relative, raw_entries)
        issues.extend(raw_issues)
        issues.extend(check_evidence(relative, body, raw_files))
        issues.extend(check_internal_links(root, relative, body))
        issues.extend(check_math_delimiters(relative, body))

    issues.extend(lint_proof_indexes(root))
    return issues


def lint_proof_indexes(root):
    issues = []
    proofs_root = root / "_data" / "wiki_proofs"
    if not proofs_root.is_dir():
        return issues

    for path in sorted(proofs_root.glob("*.yml")):
        relative = path.relative_to(root)
        try:
            yaml.safe_load(path.read_text(encoding="utf-8"))
        except yaml.YAMLError as error:
            LOGGER.error("Failed to parse %s: %s", relative, error)
            issues.append(f"{relative}: invalid YAML ({error})")
    return issues


def main():
    parser = argparse.ArgumentParser(description="Lint the Jekyll-backed LLM wiki.")
    parser.add_argument("root", nargs="?", default=".", help="Jekyll site root")
    args = parser.parse_args()
    issues = lint_wiki(Path(args.root).resolve())

    if issues:
        print("\n".join(issues))
        return 1

    print("Wiki lint passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
