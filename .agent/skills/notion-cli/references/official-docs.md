# Official Notion CLI references

Use these pages as the source of truth. Prefer live `ntn --help`,
`ntn api <path> --docs`, and `ntn api <path> --spec` when behavior differs
from this Skill.

- [CLI overview](https://developers.notion.com/cli/get-started/overview)
- [Installation](https://developers.notion.com/cli/get-started/installation)
- [Authentication](https://developers.notion.com/cli/get-started/authentication)
- [API requests](https://developers.notion.com/cli/guides/api-requests)
- [Data sources](https://developers.notion.com/cli/guides/data-sources)
- [File uploads](https://developers.notion.com/cli/guides/file-uploads)
- [Command reference](https://developers.notion.com/cli/reference/commands)
- [Notion Workers](https://developers.notion.com/workers/get-started/overview)
- [Complete documentation index](https://developers.notion.com/llms.txt)

## Upstream Skill

This project Skill is adapted from Notion's MIT-licensed
[`makenotion/skills` notion-cli Skill](https://github.com/makenotion/skills/blob/main/skills/notion-cli/SKILL.md).
It adds mutation safeguards, verification requirements, remote-login guidance,
pagination guidance, and command corrections based on the current official
command reference.
