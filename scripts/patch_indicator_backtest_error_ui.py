# -*- coding: utf-8 -*-
"""Patch prebuilt frontend: indicator IDE backtest shows server msg + titled toast."""
from pathlib import Path

REPLACEMENTS = [
    (
        't.$message.error(i.msg||t.$t("indicatorIde.backtestFailed"))',
        'function(t,m){var i=String(m!=null&&m!==""?m:t.$t("indicatorIde.backtestFailed")),a=t.$t("indicatorIde.backtestFailed");t.$message.error(t.$createElement("div",[t.$createElement("strong",[a]),t.$createElement("div",{staticStyle:{"margin-top":"8px","white-space":"pre-wrap","max-width":"520px","line-height":"1.65","word-break":"break-word"}},[i])]),12)}(t,i.msg)',
    ),
    (
        'case 4:e.p=4,n=e.v,t.$message.error(n.message||t.$t("indicatorIde.backtestFailed"));',
        'case 4:e.p=4,n=e.v,function(t,e){var i=e&&e.response&&e.response.data&&e.response.data.msg,a=e&&e.message,r=i||a||t.$t("indicatorIde.backtestFailed"),o=t.$t("indicatorIde.backtestFailed");t.$message.error(t.$createElement("div",[t.$createElement("strong",[o]),t.$createElement("div",{staticStyle:{"margin-top":"8px","white-space":"pre-wrap","max-width":"520px","line-height":"1.65","word-break":"break-word"}},[String(r)])]),12)}(t,n);',
    ),
]


def patch_file(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    orig = text
    for old, new in REPLACEMENTS:
        c = text.count(old)
        if c != 1:
            raise SystemExit(f"{path.name}: expected 1 occurrence of snippet, found {c}: {old[:60]}...")
        text = text.replace(old, new, 1)
    if text == orig:
        raise SystemExit("no changes")
    path.write_text(text, encoding="utf-8")
    print("OK", path)


def main() -> None:
    root = Path(__file__).resolve().parents[1] / "frontend" / "dist" / "js"
    patch_file(root / "878.45f0194a.js")
    patch_file(root / "22-legacy.82ac2f08.js")


if __name__ == "__main__":
    main()
