"""Remove upstream sponsor, affiliate, and third-party recommendation content.

Rerun after each upstream merge: python3 .github/scripts/strip-upstream-ads.py
Exits non-zero when an expected heading is gone or promotional text remains.
"""
import pathlib
import re
import subprocess
import sys

root = pathlib.Path(__file__).resolve().parents[2]

FILES = {
    "README.md": {
        "promo_line": "If you want to use CLIProxyAPI on your desktop",
        "usage_heading": "## Usage Statistics",
        "cuts": [("## Sponsor", "## Overview"),
                 ("## Who is with us?", "## License")],
        "usage_end": "no longer ship built-in usage statistics.",
        "kimi_end": "CLIProxyAPI supports Kimi through OAuth or compatible API interfaces.",
        "kimi_docs": "https://platform.kimi.ai/docs/guide/kimi-k3-quickstart",
    },
    "README_CN.md": {
        "promo_line": "如果您想在您的桌面使用 CLIProxyAPI",
        "usage_heading": "## 使用量统计",
        "cuts": [("## 赞助商", "## 功能特性"),
                 ("## 谁与我们在一起？", "## 许可证"),
                 ("## 写给所有中国网友的", None)],
        "usage_end": "不再预置数据统计功能",
        "usage_end_punct": "。",
        "kimi_end": "CLIProxyAPI 支持通过 OAuth 或兼容 API 接入 Kimi。",
        "kimi_docs": "https://platform.kimi.com/docs/guide/kimi-k3-quickstart",
    },
    "README_JA.md": {
        "promo_line": "デスクトップで CLIProxyAPI を利用したい場合は",
        "usage_heading": "## 使用量統計",
        "cuts": [("## スポンサー", "## 概要"),
                 ("## 関連プロジェクト", "## ライセンス")],
        "usage_end": "使用量統計機能がプリセットされなくなりました。",
        "kimi_end": "CLIProxyAPIはOAuthまたは互換APIインターフェース経由でKimiをサポートします。",
        "kimi_docs": "https://platform.kimi.ai/docs/guide/kimi-k3-quickstart",
    },
}

LEFTOVER = re.compile(
    r"aff=|utm_|invitecode|track_id|[?&]code=|register\?|sign-?up\?|[Ss]ponsor|^### \[|赞助|スポンサー|EasyCLIProxyAPI|t\.me/"
)


def find(lines, prefix, after=-1):
    return next((n for n, l in enumerate(lines) if n > after and l.startswith(prefix)), None)


def cut(name, lines, start, stop):
    i = find(lines, start)
    if i is None:
        return lines
    j = len(lines) if stop is None else find(lines, stop, i)
    if j is None:
        sys.exit(f"{name}: heading {stop!r} after {start!r} not found; update the script")
    return lines[:i] + lines[j:]


def strip(name, spec):
    path = root / name
    lines = path.read_text(encoding="utf-8").splitlines(keepends=True)

    n = find(lines, spec["promo_line"])
    if n is not None:
        del lines[n:n + 2 if n + 1 < len(lines) and not lines[n + 1].strip() else n + 1]

    for start, stop in spec["cuts"]:
        lines = cut(name, lines, start, stop)

    u = find(lines, spec["usage_heading"])
    if u is None:
        sys.exit(f"{name}: heading {spec['usage_heading']!r} not found; update the script")
    tools = find(lines, "### ", u)
    nxt = find(lines, "## ", u)
    if tools is not None and (nxt is None or tools < nxt):
        lines = lines[:tools] + lines[nxt if nxt is not None else len(lines):]

    out = []
    for l in lines:
        k = l.find(spec["usage_end"])
        if k >= 0 and "CPAMC" in l:
            l = l[:k + len(spec["usage_end"])] + spec.get("usage_end_punct", "") + "\n"
        k = l.find(spec["kimi_end"])
        if k >= 0 and "<td>" in l:
            l = l[:k + len(spec["kimi_end"])] + "</td>\n"
        if "assets/logo/kimi.svg" in l:
            l = re.sub(r'href="[^"]*"', f'href="{spec["kimi_docs"]}"', l, count=1)
        out.append(l)

    text = re.sub(r"\n{3,}", "\n\n", "".join(out)).rstrip("\n") + "\n"
    path.write_text(text, encoding="utf-8")
    return [f"{name}:{i}: {l.strip()[:120]}" for i, l in enumerate(text.splitlines(), 1) if LEFTOVER.search(l)]


leftovers = [hit for name, spec in FILES.items() for hit in strip(name, spec)]

for f in (root / "assets").iterdir():
    ref = subprocess.run(["git", "grep", "-q", "--untracked", f"assets/{f.name}"], cwd=root)
    if ref.returncode not in (0, 1):
        sys.exit(f"git grep failed for assets/{f.name}; run inside the repository")
    if f.is_file() and ref.returncode == 1:
        f.unlink()

(root / ".github" / "FUNDING.yml").unlink(missing_ok=True)

if leftovers:
    sys.exit("Promotional text remains; extend the script:\n" + "\n".join(leftovers))
