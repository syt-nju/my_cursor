---
title: "{Title}"
topic: {topic-slug}
summary: "{One-sentence search summary}"
lang: {zh-CN or en}
source_note: "{Optional disclosure when any linked raw source is partial}"
updated: {YYYY-MM-DD}
order: {integer within the topic}
sources:
  - title: "{Source title}"
    url: "{Source URL}"
raw:
  - raw/{topic}/{source-file}.md
---

<!-- Use this template only for justified supporting pages. For primary topic notes, use topic-note-template.md. -->

## Overview

{A concise synthesis that can be read end-to-end. For topic overviews, explain the main problem chain before sending readers to deeper pages. Link field terms to the heading that defines them, but do not rely on links to complete the prose.}

## {Body section}

{Grounded knowledge compiled from the linked raw files. State where this concept, mechanism, comparison, or evidence fits in the topic note. Important claims should have proof coverage in `_data/wiki_proofs/{topic}.yml`; expose links here only when they improve reading or lookup.}

> **Status: Disputed**
> {Optional explanation of conflicting claims with source attribution.}

## See Also

- [{Related article}](/wiki/{topic}/{slug}/)
