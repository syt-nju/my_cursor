"""Check an EXPERIMENT_PROTOCOL.md: every required section present, non-empty, and with nothing left 待确认."""

import argparse
import re
import sys
from pathlib import Path

REQUIRED = ("适用范围", "数据划分", "选择规则", "对照公平性", "可调白名单", "固定项", "额度", "测试集规则", "验收细则", "结论标准")
UNSETTLED = ("待确认", "TODO")
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)


def sections(text: str) -> dict[str, list[str]]:
    out, current = {}, None
    for line in COMMENT_RE.sub("", text).splitlines():
        if line.startswith("## "):
            current = line[3:].strip()
            out[current] = []
        elif current is not None and line.strip():
            out[current].append(line.strip())
    return out


def problems(text: str) -> list[str]:
    found = sections(text)
    issues = [f"缺少小节：## {name}" for name in REQUIRED if name not in found]
    for name in REQUIRED:
        lines = found.get(name)
        if lines is None:
            continue
        if not lines:
            issues.append(f"## {name} 没有内容")
        issues += [f"## {name} 未确定：{line}" for line in lines if any(mark in line for mark in UNSETTLED)]
    return issues


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("protocol", type=Path, nargs="?", default=Path("EXPERIMENT_PROTOCOL.md"))
    a = ap.parse_args()
    if not a.protocol.exists():
        print(f"ERROR {a.protocol} 不存在：按 references/protocol-template.md 和用户确认后创建")
        sys.exit(1)
    issues = problems(a.protocol.read_text(encoding="utf-8"))
    for issue in issues:
        print(f"ERROR {issue}")
    print(f"{a.protocol}: {len(REQUIRED)} 个必需小节，{len(issues)} 个问题")
    sys.exit(1 if issues else 0)


if __name__ == "__main__":
    main()
