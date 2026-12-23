"""做一份故意弄壞的手冊:從改後版拿掉考題對應的規則與指路,用來證明題目量得到退步。"""
import re
import shutil
import sys
from pathlib import Path


def drop(p, pat):
    """刪掉符合樣式的行;一行都沒刪到就報錯,免得弄壞版其實沒壞。"""
    lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
    keep = [x for x in lines if not re.search(pat, x)]
    if len(keep) == len(lines):
        raise SystemExit(f"沒刪到:{p} {pat}")
    p.write_text("".join(keep), encoding="utf-8")


def cut(p, start, stop):
    """整節刪掉:從符合 start 的標題到下一個同級標題之前。"""
    lines = p.read_text(encoding="utf-8").splitlines(keepends=True)
    i = next((n for n, x in enumerate(lines) if re.search(start, x)), None)
    if i is None:
        raise SystemExit(f"找不到要刪的節:{p} {start}")
    j = next((n for n in range(i + 1, len(lines)) if re.search(stop, lines[n])), len(lines))
    p.write_text("".join(lines[:i] + lines[j:]), encoding="utf-8")


def main(src, dst):
    shutil.copytree(src, dst)
    c = dst / "lumos-code-loop"
    for f in ("freeze", "dispatch", "intake", "finish", "history", "record", "fix", "tiers"):
        (c / f"{f}.md").unlink()
    drop(c / "SKILL.md", r"freeze\.md|dispatch\.md|intake\.md|finish\.md|history\.md|record\.md|fix\.md|tiers\.md")
    drop(c / "SKILL.md", r"代碼審查迴圈。先用")
    t = (c / "SKILL.md").read_text(encoding="utf-8").replace("name: lumos-code-loop\n", "name: lumos-code-loop\ndescription: 舊審查迴圈帳目的回放與查閱。\n", 1)
    (c / "SKILL.md").write_text(t, encoding="utf-8")
    s = dst / "csharp-idioms"
    for f in ("security", "performance", "choice-points"):
        (s / f"{f}.md").unlink()
    drop(s / "SKILL.md", r"security\.md|performance\.md|choice-points\.md|三條底線|輸出型別|一般寫法|遮罩|稽核|\[manual:|環境類|毫秒")
    drop(s / "checks-catalog.md", r"security\.md|performance\.md|RequireSignedTokens")
    cut(s / "security-scans.md", r"^### 套件弱點稽核", r"^###? [^#]")
    cut(s / "test-templates.md", r"^## T3 ", r"^## ")
    d = dst / "lumos-design-loop"
    (d / "history.md").unlink()
    drop(d / "SKILL.md", r"light|spec-freeze|refcheck|preflight|rejections|prose-lint|實務隱患")
    drop(d / "reference.md", r"light|spec-freeze|preflight|rejections")
    drop(d / "templates.md", r"light|LUMOS-SPEC|八角度|八個角度|攻擊|五問|此掃描可及類別")
    n = dst / "lumos-project-notes"
    for f in [n / "SKILL.md", n / "reference.md", *(n / "commands").glob("*.md")]:
        lines = f.read_text(encoding="utf-8").splitlines(keepends=True)
        f.write_text("".join(x for x in lines if not re.search(
            r"PITFALL|decision-add|summary-add|summary-line|pending|stale|敏感路徑|valid_under|spec-freeze|evidence-pack|--sync-check|ci-wait|replay|收尾順序|dispositions|lint-new|rejections|不適用:", x)), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
