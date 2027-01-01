#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# MIT licensed. Full text: scripts/lumos header, or LICENSE at
# https://github.com/EnzoHsieh-Android/Lumos
"""test_lumos.py — lumos 行為鎖定測試(stdlib only,零依賴)

跑法: python3 scripts/test_lumos.py
退出碼: 0 全過 / 1 有失敗(CI 可用)

涵蓋 2026-06-13 Sonnet 對抗審計找到的 bug + 核心讀寫行為。每個 fixture 對應一條
[[2026-06-13_lumos審計與測試套件]] 列出的優先案例。
"""
import gc
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")   # cp950 印 ✓/✗ 會 UnicodeEncodeError
except Exception:
    pass

import os as _os_k2
_os_k2.environ.setdefault("LUMOS_PANEL_K2_CUTOFF", "9999-12-31")
# ↑ A案 K=2 cutoff pin(2026-08-05):既有 panel fixtures 建立於執行當日,不 pin 則 2026-08-06 起
#   整批變「新 loop」使 K=1 PASS 迴歸測試誤紅;K=2 專屬測試(t_panel_k2_and_probe)顯式覆寫。
GRAPHCTL = str(Path(__file__).resolve().parent / "lumos")
# 純文件推送只跑文件子集(2026-09-18):白名單直接讀 scripts/lumos 的 _DOCS_ONLY_PATHS(架構席 r1:這個檔的慣例是
# _load_lumos_inproc() 讀活的常數,不抄第二份)。`--suite docs` 挑「原始碼提到這些路徑」的測試——寧可多挑不可少挑;
# 不靠人手維護清單,新寫的測試只要提到 README/docs/… 就自動進子集。
_HELPER_SRC_CACHE = {}


def _class_source(cls):
    """類別自己那一段原始碼。分檔都在入口的命名空間執行,類別只記得行號、不記得是哪支檔(__module__ 一律是入口),
    標準庫的 getsource 會拿那個行號去切本檔;函式的程式物件帶著檔名,沒有這個問題。所以逐檔看那一行是不是這個類別。
    找不到就丟 OSError,跟讀不到原始碼同一種(當場組出來的類別沒有行號,也算)。"""
    import inspect as _insp
    import linecache as _lc
    import re as _re
    import tokenize as _tk
    if not (top := getattr(cls, "__firstlineno__", 0)):
        raise OSError(f"類別 {cls.__name__} 沒有原始碼位置")
    for p in (Path(__file__).resolve(), *sorted(_SUITE_DIR.glob("*.py"))):
        at = _lc.getlines(str(p))[top - 1:]
        if not at or not _re.match(rf"class {cls.__name__}\b|@", at[0]):
            continue
        try:
            block = _insp.getblock(at)
        except (SyntaxError, _tk.TokenError):      # 別支檔的那一行剛好在長字串裡、又以 @ 開頭:切不出來就不是它
            continue
        if any(_re.match(rf"class {cls.__name__}\b", ln) for ln in block):
            return "".join(block)
    raise OSError(f"找不到類別 {cls.__name__} 的原始碼")


def _helper_sources_in(src):
    """測試原始碼裡呼叫到的、本檔定義的非測試函式(一跳):把它們的原始碼一起拿來比對。
    合約席 r1:t_commands_table_shape 把「要讀哪幾份文件」交給輔助函式,測試本身一個路徑字樣都沒有,單看它自己會被漏掉。"""
    import inspect as _insp
    import re as _re
    out = []
    for name in set(_re.findall(r"\b(_?[a-z][a-z0-9_]*)\s*\(", src)):
        if name.startswith("t_") or name == "main":      # main 是執行器本身,什麼字樣都有
            continue
        fn = globals().get(name)
        if not callable(fn) or getattr(fn, "__module__", None) != __name__:
            continue
        if name not in _HELPER_SRC_CACHE:
            try:
                _HELPER_SRC_CACHE[name] = _class_source(fn) if isinstance(fn, type) else _insp.getsource(fn)
            except (OSError, TypeError):
                _HELPER_SRC_CACHE[name] = ""
        out.append(_HELPER_SRC_CACHE[name])
    return out


_KEYS_BUDGET = 1200          # 關鍵字子集的時間上限(耗時表累計秒數):雲端真紅過的六支守衛(七次推送)都挑得到的最小值,切 4 片約 5 分鐘
_KEYS_SOURCE_BUDGET = 900    # 其中「讀原文的守衛」那一類最多用這麼多,留 5 分鐘給提到改到名字的測試
_KEYS_QUICK = 0.2            # 幾乎不花時間的測試在第三類裡先收:不然 0.01 秒的守衛會被擠到預算外(重放時真的漏過一支雲端紅過的)
_KEYS_NO_TABLE_SECS = 12.0   # 整份耗時表不在時每支估幾秒(2026-12-23 全表平均 11.9)
# 直接把主程式整份讀進來掃的守衛:不會提到改到的函式名,靠名字挑不到(雲端紅過六支裡有這種),改到主程式時另外成一類
_KEYS_SOURCE_PATH = r"(?:GRAPHCTL|(?:\"scripts\"|\.parent) / \"lumos\")\)*(?:\.resolve\(\))?\)*"   # 主程式的路徑在測試裡的寫法(Path(GRAPHCTL)、root / "scripts" / "lumos"…)
_KEYS_SELF_PATH = r"(?:__file__|/ \"test_lumos\.py\")\)*(?:\.resolve\(\))?\)*"   # 測試總檔自己的路徑;掃總檔原文的守衛同樣不提改到的名字
_KEYS_SOURCE_READ = r"\.read_(?:text|bytes)\("


def _reads_main_source(src):
    """這支測試是不是把主程式整份讀進來掃。假環境裡的 scripts/lumos 光看原始碼分不出來,照算(多挑,不會少挑)。
    直接讀的認寬一點(任何 / "lumos"):守衛的根變數各自取名;存成變數的要認得出是 scripts 底下那支,不然瘦身版的重測試也會進來。"""
    return _reads_whole_file(src, rf"(?:{_KEYS_SOURCE_PATH}|/ \"lumos\"\)*(?:\.resolve\(\))?\)*)", _KEYS_SOURCE_PATH)


def _reads_suite_source(src):
    """這支測試是不是把測試總檔的原文讀進來掃:走 _suite_text()、逐一列出真的分檔資料夾,或自己照路徑讀那支檔。"""
    return "_suite_text()" in src or _reads_each_part(src) or _reads_whole_file(src, _KEYS_SELF_PATH, _KEYS_SELF_PATH)


def _reads_each_part(src):
    """這支測試是不是逐一列出真的分檔資料夾。"""
    return "_SUITE_DIR.glob(" in src


def _reads_whole_file(src, at, saved):
    """原始碼裡有沒有整份讀某一支檔:直接讀(路徑寫法 at),或先存成變數再讀(寫法 saved,看讀之前最近一次指定)。只是執行它、讀別的檔的不算。"""
    import re as _re
    if _re.search(rf"{at}{_KEYS_SOURCE_READ}|(?<![A-Za-z_])open\({at}(?!\w)", src):
        return True
    for m in _re.finditer(rf"\b(\w+)(?:{_KEYS_SOURCE_READ})|(?<![A-Za-z_])open\((\w+)\b", src):
        put = _re.findall(rf"\b{m.group(1) or m.group(2)} = ([^\n]*)", src[:m.start()])
        if put and _re.search(saved + r"[ \t]*(?:#.*)?$", put[-1]):
            return True
    return False


def _keys_suite_select(tests, keys, cap=0.3, table=None):
    """挑出跟這次改動有關的測試(keys:改到的頂層函式名/子命令名/檔名/資料夾名),排順序、設時間上限。回 (選中的測試, 說明 dict)。
    逐一讀真的分檔資料夾的守衛最先收(改到分檔時;只有整套一起看才會紅,而且只有幾支),改到的測試再多也擠不掉。
    其餘分三類依序收(Projects/推送排隊與挑測試修復_計劃 範圍 5):①名字就在 keys 裡的 ②改到主程式或測試總檔時,直接讀那支檔原文的守衛(有自己的配額)
    ③原始碼整字提到任何一個關鍵字的:0.2 秒以內的先收,其餘提到的名字越少測試用的越先。同級快的先、再照名字;放不下的跳過、續試下一支;排最前面那支一定收。
    一個關鍵字選中超過 cap 的測試就當它太泛、整個丟掉(併發席 r1:改到 check 這種名字會選中全部,單行程跑比全套分片還慢)。
    每一片都各自算一次,所以同樣的輸入一定要挑出同一批(不看時鐘、不看上次結果)。"""
    import inspect as _insp
    import re as _re
    import statistics as _st
    srcs = []
    for t in tests:
        try:
            srcs.append((t.__name__, _insp.getsource(t)))
        except (OSError, TypeError):
            srcs.append((t.__name__, ""))
    med = _st.median(table.values()) if table else _KEYS_NO_TABLE_SECS   # 表裡沒有的用中位數,跟 _shard_by_duration 同一個算法
    secs = {n: max(float((table or {}).get(n, med)), _DURATION_FLOOR) for n, _s in srcs}
    rare, dropped = {}, []
    _mentioned = _load_lumos_inproc()._keys_mentioned   # 整字比對只有一份定義(在 lumos;推送前掛鉤那邊也用它)
    for k in keys:
        hit = [n for n, src in srcs if _mentioned(src, [k])]
        if tests and len(hit) > cap * len(tests):
            dropped.append(k)
            continue
        for n in hit:
            rare[n] = min(rare.get(n, len(hit)), len(hit))
    own = [n for n, _s in srcs if n in set(keys)]
    # 看丟掉太泛的字之前的 keys:主程式的檔名 lumos 本身就快被三成門檻丟掉了
    parts = {Path(p).stem for p in _load_lumos_inproc()._suite_part_rels(_SUITE_DIR.parents[1])}   # 改到測試分檔等於改到測試總檔
    main, me = Path(GRAPHCTL).name in keys, bool({Path(__file__).stem, *parts} & set(keys))
    src_guards = [n for n, src in srcs if n not in own and ((main and _reads_main_source(src)) or (me and _reads_suite_source(src)))]
    rest = [n for n in rare if n not in own and n not in src_guards]
    by = lambda n: (secs[n] > _KEYS_QUICK, rare.get(n, 0), secs[n], n)   # noqa: E731
    fast = lambda n: (secs[n], n)   # noqa: E731
    picked, used, late = [], 0.0, []

    def _take(n):
        nonlocal used
        if picked and used + secs[n] > _KEYS_BUDGET:
            return False
        picked.append(n)
        used += secs[n]
        return True
    first = {n for n, src in srcs if me and _reads_each_part(src)}
    for n in [*sorted(first, key=fast), *sorted(set(own) - first, key=fast)]:
        _take(n)
    quota = 0.0
    for n in sorted(set(src_guards) - first, key=fast):
        if picked and quota + secs[n] > _KEYS_SOURCE_BUDGET:
            late.append(n)
        elif _take(n):
            quota += secs[n]
    for n in [*sorted(rest, key=by), *late]:
        _take(n)
    got = set(picked)
    skipped = [n for n in [*sorted(own, key=fast), *sorted(src_guards, key=fast), *sorted(rest, key=by)] if n not in got]
    info = {"dropped": dropped, "own": len(got & set(own)), "source": len(got & set(src_guards)), "mention": len(got & set(rest)),
            "secs": used, "skipped": skipped, "skipped_secs": sum(secs[n] for n in skipped)}
    return [t for t in tests if t.__name__ in got], info


def _keys_suite_line(info):
    """關鍵字子集挑了什麼、略過什麼,一行講完;推送掛鉤從第一片的輸出抓這一行印給人看(開頭的字不要改)。"""
    n = info["own"] + info["source"] + info["mention"]
    out = (f"關鍵字子集:選中 {n} 支(改到的測試 {info['own']}、讀主程式或測試總檔原文的守衛 {info['source']}、提到改到名字的 {info['mention']};"
           f"單一程序估 {info['secs'] / 60:.1f} 分)")
    sk = info["skipped"]
    if sk:
        out += (f";超過 {_KEYS_BUDGET // 60} 分的上限,略過 {len(sk)} 支(估 {info['skipped_secs'] / 60:.1f} 分),"
                f"例:{'、'.join(sk[:3])},這些由雲端的全套跑")
    return out


def _docs_suite_select(tests, graph=False):
    """挑出★真的去讀這個 repo 的文件★的測試:測試(或它呼叫的本檔輔助函式,一跳)用了「真 repo 根」的寫法,
    而且同一批原始碼提到純文件路徑(README、CLAUDE.md、docs/、assets/…)。

    2026-09-18 實推一次 README 改字才量到:第一版只看「有沒有提到那些路徑」,挑了 209 支、四片跑 234 秒,
    跟全套幾乎一樣慢——因為一堆整合測試在假環境裡順手寫了一份 CLAUDE.md 或 README(最慢一支 136 秒)。
    假環境裡的文件跟這次改的真文件無關,所以改成兩個條件都要:讀的是真 repo 根、而且讀的是文件。"""
    import inspect as _insp
    import re as _re
    paths = tuple(_load_lumos_inproc()._DOCS_ONLY_PATHS)
    frags = sorted({w.split(".")[0] if not w.endswith("/") else w for w in paths} - {"governance/", "docs/"}, key=len, reverse=True)
    # docs/ 只認圖譜以外的(心智模型、指令參考…);讀真圖譜(docs/*-knowledge)的測試不算——圖譜筆記由推送前與 CI 都會跑的
    # `lumos doctor --ci`(嚴格)驗,那些測試多半是拿真圖譜當語料的重測試(t_slim_gate 34 秒);帳本(docs/.xxx.jsonl)也不算
    rx_doc = _re.compile("|".join(_re.escape(f) for f in frags) + r"|docs/(?![\w.-]*-knowledge)(?!\.)")
    # 真 repo 根的幾種寫法(本檔實際出現過的):Path(GRAPHCTL).resolve().parent.parent、_P(GRAPHCTL).parent.parent、
    # Path(__file__).resolve().parent.parent、REPO_ROOT
    rx_real = _re.compile(r"\(GRAPHCTL\)(?:\.resolve\(\))?\.parent\.parent|\(__file__\)\.resolve\(\)\.parent\.parent|REPO_ROOT")
    # graph=True(推送碰到圖譜筆記):讀★真★圖譜的測試也算——檢索品質、評測、goldset 這些圖譜健檢驗不到(r1 通才席)。
    # 只認真圖譜的目錄名(lumos 自己找到的那個,本 repo 是 lumos-toolchain-knowledge):只認 -knowledge 字樣會把
    # x-knowledge / demo-knowledge 這種假環境圖譜的測試全帶回來(r2 通才席:加回 46 支裡 34 支是假環境,時間翻倍)
    _vault = None
    try:
        _vault = _load_lumos_inproc().find_vault(Path(GRAPHCTL).resolve().parent.parent)
    except Exception:
        pass
    rx_graph = _re.compile(_re.escape(_vault.name) if _vault else r"(?!x)x")
    out = []
    for t in tests:
        try:
            src = _insp.getsource(t)
        except (OSError, TypeError):
            out.append(t)      # 讀不到原始碼就保守算進來
            continue
        blobs = [src, *_helper_sources_in(src)]
        if any(rx_real.search(x) for x in blobs) and (any(rx_doc.search(x) for x in blobs) or (graph and any(rx_graph.search(x) for x in blobs))):
            out.append(t)
    return out


PASS, FAIL, SKIP = 0, 0, 0
# 跑全套時「預期最多跳過幾支」的基準線。跳過不會紅,所以沒有基準線的話,
# 「本來跑得到、現在跑不到」會完全無聲——2026-09-06 就這樣漏過一次(見 main() 尾段)。
# 目前值 0:這台是 POSIX 又是來源 repo,所有跳過通道的條件都不成立。
# 在別的環境(Windows、消費端)跳過本來就會多,那裡只記不判紅(_skip_baseline_applies)。來源 repo 紅了不要調這個數,
# 修好現場或改寫那支測試(_print_skip_over 的兩種可能)。
EXPECTED_SKIP_MAX = int(__import__("os").environ.get("LUMOSEXPECTED_SKIP_MAX", "0"))


class _SrcOnly(Exception):
    """★這條測試需要「工具鏈來源 repo」才有的東西★(slim/ 交付包、get.sh、
    docs/ 文件列舉、governance/golden/ 凍結語料、真圖譜事故…)。

    背景(2026-08-02 在 Landmark clone 上實測):本套件會被 `lumos update` vendored
    進消費端專案,但其中一大批測試驗的是★來源 repo 自己的產物★,在消費端必定紅。
    實測 Landmark:更新前 8 紅、更新後 ★91 紅★(我這次的精簡版工作讓它變 10 倍)。
    目前沒有實害(pre-push 的測試閘要求 `skills/lumos-project-notes/` 存在,消費端
    沒有故跳過),但★一個會給假紅的套件,下一次就會被人用「反正它本來就紅」帶過★
    ——那正是本專案這兩天一直在修的同一個病(閘給假紅 → 被 waive → 等於閘不存在)。

    ★判定必須是狀態驅動、不是名單驅動★:`_need_src()` 檢查「那個檔案/目錄是不是
    真的不在」。在來源 repo 一切照跑、零行為改變,不可能誤遮真失敗;只有在消費端
    (東西真的不在)才轉成 skip。
    """


def _need_src(*rels):
    """來源 repo 專用產物的守門:任一不存在 → 拋 _SrcOnly,由 runner 記成 skip。

    ★只認檔案系統實況★——不看測試名字、不維護清單(分支簿記天生會漏,本專案
    2026-08-01 才因同型的簿記漏一條被代碼審抓到)。"""
    repo = Path(GRAPHCTL).resolve().parent.parent
    for rel in rels:
        if not (repo / rel).exists():
            raise _SrcOnly(f"需要來源 repo 的 {rel}(消費端專案沒有,非失敗)")


# 代碼審手冊的入口頁是目錄,做法分在各章(Projects/技能檔矛盾清理與拆檔_計劃);守手冊內容的測試讀「目錄頁加各章」接起來的全文,
# 不綁哪一句在哪一章。章的名單與順序照目錄頁兩張表最後一欄的連結:有測試從「第 2 步」切到「第 3 步」,順序亂了會切到別章、抓不到該抓的
# (改用檔名排序時真的發生過)。資料夾裡的章沒進目錄、或目錄連不到,由 t_skill_reference_pointers_resolve 抓。
def _cl_chapters():
    import re as _re
    p = Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-code-loop" / "SKILL.md"
    rows = p.read_text(encoding="utf-8").splitlines() if p.is_file() else []   # 消費專案沒有來源技能檔;用到它的測試自己先過 _need_src
    return tuple(dict.fromkeys(m[1] for m in (_re.search(r"\| \[`([\w-]+\.md)`\]\([^)]*\)[^|]*\|\s*$", ln) for ln in rows) if m))


_CL_CHAPTERS = _cl_chapters()
# 入口頁的內容有一部分搬到同資料夾附檔的技能 → 那幾支附檔。C# 只列從入口頁拆出去的三支;參考檔(analyzer-recipe、security-scans…)本來就另外寫,不在內。
_SKILL_PARTS = {"skills/lumos-code-loop/SKILL.md": _CL_CHAPTERS, "skills/csharp-idioms/SKILL.md": ("security.md", "performance.md", "choice-points.md")}


def _skill_doc_text(repo, rel):
    """讀 repo 底下的說明檔;rel 是拆過檔的入口頁時回入口頁加附檔的全文(名單在 _SKILL_PARTS),其他檔原樣讀。
    查「有沒有寫到」「不准出現」用這支;查「入口頁自己有沒有留」的要直接讀入口頁(t_skill_entry_keeps_hard_rules)——接起來讀看不出那句搬走了。"""
    p = Path(repo) / rel
    return "\n".join(x.read_text(encoding="utf-8") for x in (p, *(p.parent / c for c in _SKILL_PARTS.get(Path(rel).as_posix(), ()))))


import os as _os_mod
_os_mod.environ.setdefault("LUMOS_PANEL_RETIRE_CUTOFF", "9999-12-31")   # probe輪退場 d1:既有 panel 行為測試凍結在退役前語意;退役行為由 t_panel_probe_retired 自帶 cutoff 覆寫驗
_os_mod.environ.setdefault("LUMOS_HIGH_RISK_EVIDENCE_SINCE", "9999-12-31")   # 高風險測試證據加嚴:既有規格閘測試停在生效前(不要求預期值表與簽);新測試用 _hre_since 改
_os_mod.environ.setdefault("LUMOS_PLAN_SOURCES_SINCE", "9999-12-31")   # 計劃依據來源必填:既有規格閘、推送前與健檢測試停在生效前(不要求〈依據來源〉);新測試用 _psrc_since 改
_os_mod.environ.setdefault("LUMOS_SCOPE_COVER_SINCE", "9999-12-31")   # 條款回指範圍:既有規格閘、推送前測試停在生效前(範圍覆蓋只提醒不擋);新測試用 _scope_since 改
_os_mod.environ.setdefault("LUMOS_KT_SIT_SPEC_SINCE", "9999-12-31")   # 情境題引出處:既有情境題測試停在生效前(不要求 spec/quote);新測試用 _ksp_since 改
_os_mod.environ.setdefault("LUMOS_FINDING_SEAT_SINCE", "9999-12-31")   # 代碼審發現記出處席位:既有造帳測試停在生效前(載體不必填 --finding-seat);新測試用 _fs_since 改
_os_mod.environ.setdefault("LUMOS_CODELOOP_TIER_MATCH_SINCE", "9999-12-31")   # 高風險改動要高風險審查留痕:既有代碼審測試停在生效前(不比審查等級);新測試用 _tm_since 改
_os_mod.environ.setdefault("LUMOS_FIX_RECHECK_SINCE", "9999-12-31")   # 末輪修補複看:既有造帳測試停在生效前(最後一輪有 major 也不要求複看);新測試用 _frc_on 改
_os_mod.environ.setdefault("LUMOS_REVIEW_COVER_SINCE", "9999-12-31")   # 審過的內容:既有造帳測試停在生效前(不核對看過的是哪一版);新測試用 _cov_on 改
_os_mod.environ.setdefault("LUMOS_REVIEW_BASIS_SINCE", "9999-12-31")   # 記帳依據判讀:既有造帳測試停在生效前(不判、不寫新欄位、不印提示);新測試用 _rbj_since 改
_os_mod.environ.setdefault("LUMOS_EXPECTED_SOURCE_SINCE", "9999-12-31")   # 預期結果寫是誰定的:既有計劃與推送測試停在生效前(不讀來源欄、不擋沒有條款的計劃);新測試用 _ex_new 改
_os_mod.environ.setdefault("LUMOS_UNDECIDED_SINCE", "9999-12-31")   # 待問沒回答不能簽核:既有計劃測試停在生效前(看不出誰定的列照舊能簽);新測試用 _ud 改


def run(vault, *args, expect_rc=None):
    r = subprocess.run([sys.executable, GRAPHCTL, "--vault", str(vault), *args],
                       capture_output=True, text=True)
    if expect_rc is not None and r.returncode != expect_rc:
        raise AssertionError(f"rc={r.returncode} 預期 {expect_rc}\n{r.stdout}\n{r.stderr}")
    return r


def run_inproc(*args, vault=None, cwd=None, expect_rc=None):
    """同 run,但在測試程序裡走 lumos 的命令列入口(共用 _cli_inproc),省掉每次約 1.5 秒的啟動。給一支裡要跑幾十次、
    貼著單支時間上限的測試用;哪些子指令不能走,看 _cli_inproc 的說明。"""
    import io
    import os as _os
    full = [*(["--vault", str(vault)] if vault is not None else []), *map(str, args)]
    err = io.StringIO()
    rc, out = _cli_inproc(full, dict(_os.environ), cwd or _os.getcwd(), err=err)
    r = subprocess.CompletedProcess(full, rc, out, err.getvalue())
    if expect_rc is not None and r.returncode != expect_rc:
        raise AssertionError(f"rc={r.returncode} 預期 {expect_rc}\n{r.stdout}\n{r.stderr}")
    return r


def _cpu_now():
    """到目前為止用掉的 CPU 秒數:這個程序,加上它已經收掉的子程序(含子程序自己收掉的孫程序)。
    ★判「程式算得快不快」一律用這個,不用牆鐘★:機器忙的時候牆鐘會把排隊等 CPU 的時間也算進去,程式沒變慢也會紅
    (t_wall_clock_guard 會擋新寫的牆鐘門檻)。還在跑、沒收掉的子程序不算;要量它就先等它結束。
    只量自己這個程序裡的一小段計算、又不想混進剛好在這時收掉的子程序,可以直接用 time.process_time()。
    沒有 resource 模組的平台(Windows)退回只算自己的 CPU 時間。"""
    try:
        import resource as _rs
    except ImportError:
        import time as _tm
        return _tm.process_time()
    a, b = _rs.getrusage(_rs.RUSAGE_SELF), _rs.getrusage(_rs.RUSAGE_CHILDREN)
    return a.ru_utime + a.ru_stime + b.ru_utime + b.ru_stime


def check(name, cond, detail=""):
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"  ✓ {name}")
    else:
        FAIL += 1
        print(f"  ✗ {name}  {detail}")


def mkvault():
    # 巢狀私有 root(2026-07-26 測試池去共用):vault 包在自有 mkdtemp 下 → vault.parent=私有,
    # 各 cmd 寫的帳檔(.canary-log/.governance-log/.kill-log…落 vault.parent)不再進共用系統 tmp
    # ——共用時代任兩個測試(或平行 suite)寫帳即互踩(t_canary_findings 假紅/平行 agent 假紅實錘)。
    d = Path(tempfile.mkdtemp(prefix="gctl-test-")) / "kg"
    d.mkdir()
    for sub in ("Systems", "Verification", "Projects", "MOC"):
        (d / sub).mkdir(parents=True)
    (d / "MOC" / "idx.md").write_bytes("---\ntype: moc\n---\n# idx\n".encode("utf-8"))
    return d


def _ledger_patch_last(ledger, loop, **fields):
    """把帳本裡某個迴圈的最後一筆改掉(測試專用)。

    ★為什麼需要這支★:2026-09-06 起,「載體席的引句必須全錨」在記帳當下就擋(不再只有閘擋)。
    所以「載體引句錨不到的帳」透過現行 CLI 已經產不出來——它只可能來自舊版本、手改、或竄改。
    而閘讀側那道檢查防的正是這種帳,所以測試改成直接把帳寫成壞的,比繞過寫側更貼近真實威脅。

    給 report/snapshot 路徑時會順便把對應的 sha256 一起更新(讀側會驗 sha)。
    """
    import json as _j, hashlib
    lines = ledger.read_text(encoding="utf-8").splitlines()
    idx = max(i for i, l in enumerate(lines) if l.strip() and _j.loads(l).get("loop") == loop)
    rec = _j.loads(lines[idx])
    for k, v in fields.items():
        rec[k] = str(v)
        if k in ("report_path", "snapshot_path"):
            rec[k.replace("_path", "_sha256")] = hashlib.sha256(Path(v).read_bytes()).hexdigest()
    lines[idx] = _j.dumps(rec, ensure_ascii=False)
    ledger.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _ledger_rows_edit(ledger, loop, fn):
    """把帳本裡某個迴圈的每一列交給 fn(dict) 改(測試專用;造現行寫側已經產不出的舊帳形狀,例如全無輪次的高風險迴圈、輪次混用)。"""
    import json as _j
    lines = ledger.read_text(encoding="utf-8").splitlines()
    for i, ln in enumerate(lines):
        if ln.strip():
            rec = _j.loads(ln)
            if rec.get("loop") == loop:
                fn(rec)
                lines[i] = _j.dumps(rec, ensure_ascii=False)
    ledger.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _sevrep(dirp, sev="clean", n=0):
    """[嚴重度綁定機械掃 S1] 寫側強制(2026-08-26)後,審查席 CLI 記帳必附含宣告行的報告——
    測試共用最小報告。clean=值序最低,任何帳面等級都不構成低報(高報僅 stderr 提醒不擋)。
    n=報幾條(2026-09-09 審查有沒有用記帳 S1:--findings 不得多於報告裡的獨立宣告行數,所以帶 --findings ≥1 的記帳要 n≥findings)。"""
    p = Path(dirp) / (f"sev-ok-{sev}.md" if not n else f"sev-ok-{sev}-{n}.md")
    if not p.exists():
        p.write_text(f"severity: {sev}\n" + "".join(f"## f{i}\nseverity: {sev}\n" for i in range(1, n + 1)), encoding="utf-8")
    return str(p)


_LUMOS_INPROC = None


_CHILD_BODY_DRV = r'''import importlib.machinery, importlib.util, sys
ld = importlib.machinery.SourceFileLoader("_test_lumos_child", sys.argv[1])
sp = importlib.util.spec_from_loader("_test_lumos_child", ld)
m = importlib.util.module_from_spec(sp)
sys.modules["_test_lumos_child"] = m
ld.exec_module(m)
try:
    getattr(m, sys.argv[2])()
except m._SrcOnly as e:
    print("CHILD-SRCONLY " + str(e), flush=True)
    sys.exit(3)
print(f"CHILD-DONE pass={m.PASS} fail={m.FAIL}", flush=True)
sys.exit(1 if m.FAIL else 0)
'''


def _run_body_in_child(name, timeout=600):
    """把一支會對測試程序自己送訊號的測試本體(本檔的函式名 name)放進另開的 Python 跑(代碼審 code-選擇點變異平行 r2 U2;同 pytest-forked 的形狀,
    零依賴自己開):被測的訊號處理沒接上時,被訊號殺掉或被 KeyboardInterrupt 打斷的是那個子程序(回傳碼非 0),這裡變成一條紅斷言,不會連測試程序自己與切片裡
    同一片的其他測試一起被殺。★整類規則(代碼審 r3 U1)★:測試程序裡凡是對自己送訊號(os.kill(os.getpid(), …)、signal.raise_signal、對自己的群組 killpg;
    含寫在替身或回呼裡、在測試程序內執行的)一律走這支,不分訊號種類——r2 判「SIGINT 只丟 KeyboardInterrupt、安全」被實測推翻(EXIT 130)。
    子程序載入本檔(模組名不是 __main__,不會跑 main)、只叫那一支;它印的 ✓/✗ 照轉印;回傳碼 0 而且印了 CHILD-DONE fail=0 才算過。
    子程序的暫存目錄跟這一輪相同(TMPDIR),SIGINT 先裝回預設(_ppc_sigint_default;背景分片可能繼承「忽略 SIGINT」)。"""
    env = dict(_os_mod.environ, TMPDIR=tempfile.gettempdir())
    r = subprocess.run([sys.executable, "-c", _CHILD_BODY_DRV, str(Path(__file__).resolve()), name], capture_output=True, text=True, timeout=timeout,
                       check=False, stdin=subprocess.DEVNULL, env=env, preexec_fn=_ppc_sigint_default if _os_mod.name != "nt" else None)
    sys.stdout.write(r.stdout)
    if r.returncode == 3 and "CHILD-SRCONLY" in r.stdout:
        raise _SrcOnly(r.stdout.split("CHILD-SRCONLY", 1)[1].strip())
    check(f"{name} 在另開的 Python 跑完、裡面的斷言全過(被訊號殺掉或被中斷時回傳碼非 0)", r.returncode == 0 and "CHILD-DONE" in r.stdout and " fail=0" in r.stdout,
          f"回傳碼={r.returncode}\n{r.stdout[-800:]}{r.stderr[-800:]}")


def _load_lumos_inproc():
    """把 scripts/lumos 當模組載入(fail-open 注錯與切詞單元釘用;subprocess 注不進例外,
    產品碼也不塞測試鉤)。main 有 __main__ 守衛,載入無副作用;快取單例。"""
    global _LUMOS_INPROC
    if _LUMOS_INPROC is None:
        import importlib.machinery, importlib.util
        loader = importlib.machinery.SourceFileLoader("_lumos_inproc", GRAPHCTL)
        spec = importlib.util.spec_from_loader("_lumos_inproc", loader)
        mod = importlib.util.module_from_spec(spec)
        loader.exec_module(mod)
        _LUMOS_INPROC = mod
    return _LUMOS_INPROC


def _suite_text():
    """整套測試的原文(入口加全部分檔,組成一份)。要掃「測試總檔」自己原文的守衛、沙盒裡要跑到真測試的才用它;
    沙盒只跑假測試的只抄入口(`_ts_entry`,做法見 `_fan_box`):整份約 17 MB,每開一個程序都要重編一次,電腦忙時會超過單支時限。
    
    直接讀 __file__ 只看得到入口,拆檔之後會安靜變成少看一大半(Projects/拆測試總檔_計劃 範圍 2,由 t_tsplit_suite_text_sees_all 守)。"""
    return _load_lumos_inproc()._suite_bundle(Path(GRAPHCTL).resolve().parents[1]).decode("utf-8")


def write(vault, rel, fm, body="# x\n"):
    p = vault / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(f"---\n{fm}\n---\n{body}".encode("utf-8"))
    return p


def read(p):
    return p.read_text(encoding="utf-8")


def _mk_gate_fixture():
    """gate 測試三件套:vault(canary-log 落 vault.parent)+ repo(scripts/real.py)+ 好/壞 spec。"""
    vault = mkvault()
    repo = Path(tempfile.mkdtemp(prefix="gctl-gate-repo-"))
    (repo / "scripts").mkdir()
    (repo / "scripts" / "real.py").write_text("L1\nL2\nL3\n", encoding="utf-8")
    spec_ok = repo / "spec-ok.md"
    spec_ok.write_text("# s\n見 `scripts/real.py:2`。\n", encoding="utf-8")
    spec_bad = repo / "spec-bad.md"
    spec_bad.write_text("# s\n見 `scripts/ghost.py` 實作。\n", encoding="utf-8")
    return vault, repo, spec_ok, spec_bad


# ── per-test 超時(2026-08-22 立;症狀真實發生)────────────────────────────
# 症狀:全套跑到某支會卡死——CPU 只走 3 秒、牆鐘走了 7 分鐘,得人工 kill 整輪,
# 而且看不出是卡在哪一支。一輪 10 分鐘的套件卡住一次就等於整輪報廢。
#
# ★超時判紅,不判 skip★:沒跑完就是沒驗過。判 skip 會讓消費 rc 的一方(pre-push /
# CI)把「沒驗」當「驗過」——這個 repo 已經為同型假綠付過代價(-k 選中 0 個也判紅)。
#
# 用 SIGALRM:單進程、零依賴、不影響既有測試。沒有 SIGALRM 的平台(Windows)自動
# 退回「不設限」,行為與加這條之前完全一致。
import time as _time_slow

TEST_TIMEOUT_SEC = 180   # 沒設時的上限,跟主程式的 _TEST_TIMEOUT_DEFAULT 同一個數(t_test_timeout_override_visible 守);有設時由 _apply_test_timeout 換掉


def _apply_test_timeout():
    """環境有設 LUMOS_TEST_TIMEOUT 時,照主程式的讀法換掉單支時限並講一句(跟合約測試同一支讀法,Projects/檢查變鬆要講出來_計劃 範圍 7)。
    沒設就不載入主程式;主程式載不進來時照預設,不放寬。"""
    global TEST_TIMEOUT_SEC
    import os as _o
    if not _o.environ.get("LUMOS_TEST_TIMEOUT", "").strip():
        return
    try:
        secs, said, _wide = _load_lumos_inproc()._test_timeout()
    except Exception as e:   # 載入主程式丟什麼都有可能(同 _load_durations_table)
        print(f"⚠ LUMOS_TEST_TIMEOUT 沒有用上:主程式載不進來({type(e).__name__}),單支時限照預設 {TEST_TIMEOUT_SEC} 秒", file=sys.stderr)
        return
    TEST_TIMEOUT_SEC = secs
    if said:
        print(f"⚠ {said}", file=sys.stderr)


# 每支耗時,收尾印最慢五支。★這不是效能監控,是超時上限的校準依據★:
# 上限要對「現在最慢那支」有足夠餘裕,否則慢一點的機器(CI)會假紅,
# 然後下一步就是有人把 LUMOS_TEST_TIMEOUT 設 0 繞過——閘變裝飾。
SLOWEST = []
_PER_TEST = {}           # 這一輪每支測試 → [過的斷言數, 紅的斷言數],寫進機讀摘要;兩次執行之間逐支比對用(Projects/拆測試總檔_計劃 S19)
_DURATIONS = {}          # 這一輪每支測試的實測秒數(過、紅、逾時、例外都記;跳過的不記),跑完寫給耗時表刷新用
_DURATION_FLOOR = 0.05   # 權重下限:一堆 0 秒的測試不能全擠進同一份(推送與CI提速 r1 邊界失效席)


def _durations_table_path():
    # 路徑與讀表規則只在 scripts/lumos 一份(本檔慣例:_load_lumos_inproc 讀活的常數,不抄第二份;代碼審 r2 架構對齊席)
    return Path(GRAPHCTL).resolve().parent.parent / _load_lumos_inproc()._TEST_DURATIONS_REL


def _load_durations_table():
    """讀耗時表,回 (表, 雜湊前 8 碼);沒有表回 (None, None);讀不懂丟 ValueError(訊息帶表的路徑)。規則在 scripts/lumos 的
    _read_durations_table,刷新指令用的是同一支。同一個提交的每一份讀到的是同一個檔,所以格式不對時每一份都會擋——不各自退回輪流分,
    免得混用兩種分法、聯集出錯。主程式載不進來(不在、語法錯)也轉成 ValueError,讓呼叫端照樣乾淨擋下(代碼審 r3 正確性、邊界輸入席)。"""
    try:
        path = _durations_table_path()
        read = _load_lumos_inproc()._read_durations_table
    except Exception as e:   # 載入主程式丟什麼都有可能(FileNotFoundError、SyntaxError、AttributeError…)
        raise ValueError(f"讀表規則在 scripts/lumos,載不進來:{type(e).__name__}: {e}") from e
    try:
        return read(path)
    except ValueError as e:
        raise ValueError(f"{path}:{e}") from e


def _write_text_atomic(path, text):
    """寫暫存檔再原子換名;暫存檔名每次不同、獨佔建立,所以放在固定位置的符號連結不會被跟著寫(代碼審 r3 通才席:
    原本快取與 run 檔都用固定的 .lumos-tmp 名稱)。失敗時清掉暫存檔、把 OSError 往外丟。"""
    import os as _ow, uuid as _uw
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{_ow.getpid()}-{_uw.uuid4().hex[:8]}.lumos-tmp")
    fd = _ow.open(str(tmp), _ow.O_WRONLY | _ow.O_CREAT | _ow.O_EXCL, 0o666)
    try:
        with _ow.fdopen(fd, "wb") as fh:
            fh.write(text.encode("utf-8"))
        _ow.replace(tmp, path)
    except BaseException:
        try:
            _ow.unlink(tmp)
        except OSError:
            pass
        raise


_FETCHES = {}            # 這一輪哪支測試期間多了幾次臨時抓檔(0 次的不記),寫進機讀摘要


def _fetch_pack_dir():
    """這個 repo 放 git 物件包的資料夾;不在 git 專案裡、或 git 跑不起來回 None(只少這個線索,不影響測試)。"""
    try:
        r = subprocess.run(["git", "-C", str(Path(__file__).resolve().parent), "rev-parse", "--path-format=absolute", "--git-path", "objects/pack"],
                           capture_output=True, text=True)
    except OSError:
        return None
    return Path(r.stdout.removesuffix("\n")) if r.returncode == 0 else None


def _fetch_count(folder):
    """到目前為止從遠端補抓過幾次:部分複製每連網抓一次,git 就留一個 .promisor 檔。完整複製一個都沒有。"""
    return sum(1 for _ in folder.glob("*.promisor")) if folder else 0


def _print_fetches(counts):
    """結尾列出抓過的測試,多的在前;一支都沒有就不印。只列不判紅。單一程序與預設切片共用。"""
    if counts:
        top = sorted(counts.items(), key=lambda x: -x[1])
        print("跑的期間臨時連網抓過檔案的測試(只列出來,不判紅;同一台同時跑兩份、共用一個 repo 時,另一份那時在跑的測試也會被列進來):"
              + "、".join(f"{k} {n} 次" for k, n in top[:10]) + (f"…共 {len(top)} 支" if len(top) > 10 else ""))


def _settle_gc():
    """每支測試開跑前:先收掉上一支留下的垃圾,再把還活著的物件排除在之後的清記憶體之外。
    為什麼:同一個程序跑上百支後累積兩百萬個物件,Python 完整清一次要一秒多,剛好落在計時的那一段,程式沒變慢也會紅
    (2027-01-01 線上連紅兩次)。在這裡一處做,不用每支計時的測試各自關回收。
    順序不能反:先排除再收,垃圾會被當成還活著的留到結束。測試自己新建的物件照常會被收,靠回收判斷的測試不受影響。
    管不到的:測試自己在計時那一段建了很多物件,清那些的時間還是算它的。"""
    gc.collect()
    gc.freeze()


def _write_now_file(path, line):
    """--now-file:先把目前為止的輸出沖進日誌,再把這一行寫進 path;沒給檔就什麼都不做。寫不進去不影響測試,只少這個線索。"""
    if path is None:
        return
    sys.stdout.flush()   # 日誌導到檔案時有緩衝,不沖的話被砍掉時最後幾支的輸出(含紅的)看不到
    try:
        _write_text_atomic(path, line + "\n")   # 原子換名:剛好在寫的當下被砍,檔案裡仍是上一支,不會是空的
    except OSError:
        pass


def _shard_by_duration(names, table, n):
    """照耗時把 names 分成 n 份:權重 = 表裡秒數(沒有的用全表中位數,下限 0.05 秒),由大到小、同權重照名字,
    逐支丟給總權重最小的一份(同總權重取支數少的、再取編號小的)。同輸入同結果,各份聯集等於全部、不重複。
    份數比測試多時,多出來的份一定是空的:只回傳前 min(n, len(names)) 份,呼叫端取不到的編號就是空片
    (代碼審 r1、r2 邊界輸入與併發資源席:原本照份數配置,打錯成 1/100000000 要 7.7GB)。"""
    import statistics as _sd
    med = _sd.median(table.values())
    w = {nm: max(float(table.get(nm, med)), _DURATION_FLOOR) for nm in names}
    live = min(n, len(names))
    loads, counts, buckets = [0.0] * live, [0] * live, [[] for _ in range(live)]
    for nm in sorted(names, key=lambda x: (-w[x], x)):
        k = min(range(live), key=lambda j: (loads[j], counts[j], j))
        loads[k] += w[nm]
        counts[k] += 1
        buckets[k].append(nm)
    return buckets
SKIPPED_NAMES = []   # r1 代碼審折入:跳過只記總數的話,「換掉哪一支」看不出來;把名字也留著
# 天生就慢的測試(輪詢 CI 這種)給自己的上限。
# ★不要為了遷就最慢那支把全域上限拉高★——那會讓真的卡死也要等到那個上限才被打斷,
# 等於把偵測能力送掉。實測(2026-08-22 本機):t_ci_wait 132.3s、次慢 25.8s,
# 所以全域 180s 對「一般測試」有 7x 餘裕,只有 t_ci_wait 需要單獨放寬。
TIMEOUT_OVERRIDE = {"t_ci_wait": 450,          # 132.3s → 餘裕 3.4x
                    # 真的推送掛鉤跑三、四次:2026-12-26 又拆成下面兩支(拆之前跑七次,CI 210–333s、有一次超過 360s)
                    "t_prepush_docs_and_light_run_subset": 360,
                    "t_prepush_code_runs_full_suite": 360,      # 從上一支拆出,同一種真跑推送掛鉤的場景
                    # 本機約 93s;CI 機器慢約一倍,PR #238 的 CI 第 11、12 份連兩次超過 180s 被砍(斷言全過)
                    "t_m2_cluster_gate": 360,
                    # 本機約 107 到 110s(2026-12-05 在合併前後兩版各量一次,不是新改動拖慢的);主線 51b8c7b11 的 CI 第 13、14 份連兩次超過 180s 被砍
                    "t_slim_gate": 360,
                    # 掛鉤整支真跑三趟(共四個 ref);主線 3c5697b69 的 CI 量到 139.3s,PR #306 的 CI 第 5、6 份連兩次超過 180s 被砍(斷言沒跑到)。
                    # 本機同一台機器交替量:主線約 139s、多了介面契約差異閘那一步之後約 143s(每個 ref 多啟動一次 lumos)
                    "t_prepush_feature_branch_mixed_with_main": 360,
                    # 主線 3c5697b69 的 CI 量到 157.3s;PR #306 第一次 CI 第 11、12 份超過 180s 被砍,另一次量到 163.5s
                    "t_suite_strips_git_env_from_hook_invocation": 360,
                    # 本機單跑就要 187 到 236s(2026-12-12 在介面契約差異閘合併前後的主線交替量,合併前也超過 180s;
                    # 2026-12-13 代碼審正確性席在負載約 5 時單跑又逾時一次),是這支本身慢,不是別的測試擠的
                    "t_codeloop_guard_prepush": 360,
                    # 本機 53 到 85s、66s(2026-12-30 兩次量,後一次機器較忙);都要真的開很多次 lumos,CI 慢約一倍就貼著 180s
                    "t_skip_once_all_say_and_log": 360,
                    "t_test_timeout_override_visible": 360}


# 繼承 BaseException(同 pytest 的 OutcomeException):測試在程序內叫 lumos 時,受測程式的 except Exception 不准把逾時當成自己的錯吞掉
# (吞掉的話鬧鐘已用掉,之後真卡住就沒有上限;t_contract_diff_inproc_runner_keeps_test_timeout)。
class TestTimeout(BaseException):
    pass


# lumos main() 入口會改的 git 環境變數(代碼審 code-派工鏡頭可指定目標repo r2 通才3):測試在行程內呼叫 main() 時,改的值不准留給後面的測試;
# 執行器每支測試前後存回(t_lumos_inproc_main_keeps_git_entry_env 比對這份清單與 main() 實際改的變數)。
_LUMOS_ENTRY_ENV = ("GIT_ALLOW_PROTOCOL", "GIT_TRACE2_EVENT", "GIT_NO_LAZY_FETCH", "GIT_TRACE2_PARENT_SID", "GIT_NO_REPLACE_OBJECTS", "GIT_GRAFT_FILE", "GIT_DIFF_OPTS", "GIT_EXTERNAL_DIFF", "GIT_OPTIONAL_LOCKS", "GIT_PAGER", "GIT_CONFIG_PARAMETERS")


def _keep_lumos_entry_env(fn):
    """跑 fn,跑完把 _LUMOS_ENTRY_ENV 那幾個變數存回跑之前的樣子(原本沒有的拿掉)。執行器包每一支測試都用這支。"""
    import os as _o
    saved = {k: _o.environ.get(k) for k in _LUMOS_ENTRY_ENV}
    try:
        return fn()
    finally:
        for k, v in saved.items():
            if v is None:
                _o.environ.pop(k, None)
            else:
                _o.environ[k] = v


def run_with_timeout(fn, seconds):
    """跑 fn,超過 seconds 秒(收小數)拋 TestTimeout。seconds<=0 或平台無 SIGALRM = 不設限。"""
    import signal
    if seconds <= 0 or not hasattr(signal, "SIGALRM"):
        return fn()

    def _boom(signum, frame):
        raise TestTimeout(f"超過 {seconds:g}s 未結束")

    old = signal.signal(signal.SIGALRM, _boom)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def _isolate_environment():
    """★把整輪測試關進拋棄式的家目錄與暫存目錄★(2026-09-06 全 repo 審視 #11)。

    出身:兩支 install 測試直接跑 `lumos install --force` 而且沒帶任何環境隔離,
    所以★每跑一次全套,開發機真正的 ~/.claude 與 ~/.agents 底下的 skill 連結就被
    刪掉重建一次★(實測:連結的 inode 從 37184038 變成 37197577)。同型事故發生過兩次
    ——2026-08-01 刪掉真機的 hook、2026-09-02 重連真 skills——兩次之後「假 HOME 是
    最低門檻」都只寫在事故筆記裡,沒有任何機制擋住。

    另一半是暫存殘骸:系統暫存目錄底下累積了 34 萬個 gctl-* 測試殘骸,連 `ls` 都會卡住。
    測試自己用的是 `tempfile.mkdtemp(prefix="gctl-...")`,沒有人收尾。

    ★為什麼修在唯一進入點★:跟 main() 裡清 git 環境變數同一個理由——替代方案是「每支會碰
    家目錄的測試各自隔離」,那是幾十個呼叫點的分支簿記,天生會漏(這個專案已經漏過兩次)。
    關在進入點,對現有與未來新增的測試都自動成立。

    ★為什麼這次抽成函式,而前兩個同型前例是就地展開的★(r1 架構席問的,答案寫在這裡免得
    以後有人以為是隨手寫的):清 git 環境變數那段是 7 行的 pop 迴圈、檔頭那個版本釘是 3 行,
    就地展開讀起來就是一段敘事。這一段要建目錄、寫一份 git 身分設定、還要掃系統暫存目錄
    做修剪,量體差一個數量級,塞進 main() 會把「這輪要跑哪些測試」的主線淹掉;而且它有
    回傳值(這一輪的根,收尾要用),就地展開會多一個裸露的區域變數。**論證形狀一樣
    (唯一進入點),只是實作成函式**——不是另立一套隔離手法。

    既有的 per-call 假家目錄 helper(_teardown_run / _codex_run 那種)不受影響也沒變多餘:
    它們要的是「內容由那支測試自己控制、可以拿來斷言」的假家目錄,跟這裡的全域兜底互補。
    兩者疊起來時,呼叫端自己帶的 env 覆寫一律贏。

    回傳這一輪的根目錄(收尾要用)。
    """
    import os, tempfile, shutil, time
    real_tmp = tempfile.gettempdir()
    root = Path(tempfile.mkdtemp(prefix="gctl-run-", dir=real_tmp))

    # ① 暫存:之後所有 tempfile.mkdtemp() 與子進程的 TMPDIR 都落在這一輪的根底下
    tempfile.tempdir = str(root)
    os.environ["TMPDIR"] = str(root)

    # ② 家目錄:換成拋棄式的
    home = root / "home"
    (home / ".config").mkdir(parents=True, exist_ok=True)
    # git 在沒有全域設定的家目錄下會抱怨身分;先給一份,免得測試裡的 git 指令噴錯
    (home / ".gitconfig").write_text(
        "[user]\n\tname = lumos-test\n\temail = lumos-test@example.invalid\n"
        "[init]\n\tdefaultBranch = main\n", encoding="utf-8")
    os.environ["HOME"] = str(home)
    os.environ["USERPROFILE"] = str(home)
    # 外層測試的共用檔(Systems/測試共用主程式)不能一路傳進來:這一輪沒開共用時,會說沒共用、實際還在用別輪那份。
    # 只認 gctl-run- 開頭:t_suite_strips_git_env_from_hook_invocation 刻意放在 gctl-lend- 底下借給它開的執行器,放寬會讓它悄悄變慢、逼近時限
    if Path(os.environ.get("PYTHONUSERBASE", "")).parent.name.startswith("gctl-run-"):
        os.environ.pop("PYTHONUSERBASE")
    # CODEX_HOME 若在開發機上設過,會繞過假家目錄直接打到真的 ~/.codex
    os.environ.pop("CODEX_HOME", None)
    # 2026-10-05 Lumos事件帳 S10:同一個理由——CLAUDE_CONFIG_DIR 會繞過假家目錄打到真的 Claude 設定;
    # 再加一道開關,讓 install / uninstall 的外掛步驟在測試裡整段略過(要測外掛的那幾支自己取消、放假的 claude)
    os.environ.pop("CLAUDE_CONFIG_DIR", None)
    # 2026-10-09 ★外面繼承來的 LUMOS_SKIP_* 單次略過變數一律清掉★(代碼審發現):掛鉤的逃生段教人
    # `LUMOS_SKIP_REREAD_CHECK=1 git push`,掛鉤跑全套測試時原樣繼承,行程內直接呼叫工具函式的測試就被它改了行為而紅
    # (同族的 NOTE_SHAPE、DRIFT_CHECK 洩漏會讓 t_note_shape_*、t_drift_m1 紅)——逃生寫法反而讓推送被「測試有紅」擋下。
    # 清整族(前綴)不列名單:新加的略過變數不用回來補。要用的測試一律自己設(env= 或設了再還原),沒有測試靠「從外面繼承」;
    # 清在下一行把 LUMOS_SKIP_CLAUDE_PLUGIN 設回 1 之前。CI、GITHUB_ACTIONS 不清:它們是 CI 平台的變數,第三方工具也照它決定
    # 要不要互動;lumos 裡只影響回頭重讀的一句提示、帳的來源欄與版本檢查的一行說明,用到的測試都自己設或清
    # (t_runner_drops_inherited_skip_env 帶著它們驗過)。
    for k in [k for k in os.environ if k.startswith("LUMOS_SKIP_")]:
        os.environ.pop(k, None)
    os.environ["LUMOS_SKIP_CLAUDE_PLUGIN"] = "1"
    # 2026-11-06 Android 寫法情境題(Projects/Android寫法語意情境表態與盲判_計劃):★既有測試停在情境題上線前的語意★——
    # 型錄指到一份觸發字永遠不會中的小表(kt-situation 照樣在題表裡、id 集合照釘,只是不會亮;不然 _disp_repo 那類
    # 含 viewModelScope.launch 的樣本全部多出一題要答)。要測情境題的測試自己用 _sit_run / table= 指到測試型錄;
    # 真型錄的讀法由 t_kt_catalog_evidence_patterns 直接讀檔驗。
    _frozen = root / "kt-catalog-frozen.md"
    _frozen.write_text(_SIT_FROZEN_CATALOG, encoding="utf-8")
    os.environ["LUMOS_KT_CATALOG"] = str(_frozen)
    # ★LUMOS_HOME 不是使用者家目錄,是「lumos 來源 repo 在哪」★——一開始我把它也設成假家目錄,
    #   結果有支測試找不到來源就跳過了(跑得到變跑不到=覆蓋悄悄少掉,是比 skip 數字才發現)。
    #   它的預設值是 ~/harness/lumos-toolchain,家目錄一換成假的那條路就斷了。
    # ★但不能無條件指向「這個 repo」★(r1 外家席抓到):這支測試檔會被複製進消費專案,
    #   在那邊 repo 根就是消費專案自己,於是「vendored 的工具是不是最新版」這條檢查會
    #   **拿自己跟自己比,永遠判最新**——過期的工具在消費端會被說成沒問題,是假綠。
    #   所以只有確認自己就是來源 repo 時才指向自己;不是的話讓它保持找不到,
    #   那條路本來就該走跳過通道(誠實的「沒驗到」勝過假的「驗過了」)。
    repo_root = Path(GRAPHCTL).resolve().parent.parent
    if (repo_root / "skills" / "lumos-project-notes").is_dir():
        os.environ["LUMOS_HOME"] = str(repo_root)
    else:
        os.environ.pop("LUMOS_HOME", None)

    # ★排隊、估時間會在隔離之前先載入主程式★(載入當下就讀了環境與型錄):丟掉,第一支用到的測試再照隔離後的環境重載
    global _LUMOS_INPROC
    _LUMOS_INPROC = None

    # ③ 修剪舊殘骸:只碰「已標記結束」或「超過一天沒動」的本輪型根目錄。
    #    ★不按數量硬刪★——hook 會平行起 runner,刪掉別人正在用的根就是製造假紅。
    try:
        cutoff = time.time() - 86400
        pruned = 0
        with os.scandir(real_tmp) as it:
            for e in it:
                if not e.name.startswith("gctl-run-") or not e.is_dir(follow_symlinks=False):
                    continue
                p = Path(e.path)
                done = (p / ".finished").exists()
                try:
                    old = e.stat(follow_symlinks=False).st_mtime < cutoff
                except OSError:
                    continue
                if done or old:
                    shutil.rmtree(p, ignore_errors=True)
                    pruned += 1
                    if pruned >= 200:      # 一輪最多清這麼多,不要讓收尾變成掃地大會
                        break
    except OSError:
        pass
    return root


_FANOUT_MAX = 16   # 片數上限:各片各載入整支測試檔(約 600MB),開跑時還各編一次主程式(再約 600MB,編完就還),片數照環境變數無上限地開會把記憶體吃光(代碼審 r1)


def _fanout_shards():
    """預設切片的片數:LUMOS_TEST_SHARDS,判法跟推送前閘一樣(沒設或空字串是 4;不是半形數字組成的正整數當 1,前後空白、全形、上標都不算),
    再壓在 _FANOUT_MAX 以內。"""
    import os, re as _re
    v = os.environ.get("LUMOS_TEST_SHARDS") or "4"
    n = int(v) if _re.fullmatch(r"[0-9]+", v) else 0
    return min(n, _FANOUT_MAX) if n >= 1 else 1


_FANOUT_CHILD_ENV = "LUMOS_FANOUT_CHILD"   # 預設切片開的子程序帶這個標記;帶著就絕不再切


def _chat_env_snapshot(environ):
    """一進 main 就存下判斷要用的四個環境值([[Projects/對話裡不准跑全套測試_計劃]] 做 1):之後會把 CLAUDECODE 從環境拿掉,
    判斷只讀這份,不讀當下環境(r3:拿掉與讀取的先後原本打架)。切片子程序標記讀 _FANOUT_CHILD_ENV(呼叫時才讀,常數定義在後面)。"""
    return {k: environ.get(k) for k in ("CLAUDECODE", "LUMOS_PUSH_ATTEMPT", _FANOUT_CHILD_ENV, "LUMOS_ALLOW_FULL_SUITE")}


def _chat_reason_ok(reason):
    """逃生門理由照 lumos lint-waive --note 的判法:去空白後至少 10 字、至少一個文字或數字字元。"""
    import re as _re_r
    return bool(reason) and len(_re_r.sub(r"\s", "", reason)) >= 10 and bool(_re_r.search(r"[^\W_]", reason))


def _chat_full_suite_block(args, snap):
    """對話裡不帶篩選條件跑全套 → 回 (擋下訊息, 種類);不擋回 (None, 種類)。種類:"block"、"allow"(逃生門放行)、None(不判)。
    只看有沒有篩選條件(關鍵字、--suite、--list),--shard、--serial、-x、--ff、--seed 不縮小範圍、照擋(做 2)。
    `-k t_` 這類等於全套的關鍵字擋不到,寫在計劃天花板 4。"""
    if snap.get("CLAUDECODE") != "1" or snap.get("LUMOS_PUSH_ATTEMPT") or snap.get(_FANOUT_CHILD_ENV):
        return None, None
    if args.keyword or args.suite or args.list:
        return None, None
    reason = snap.get("LUMOS_ALLOW_FULL_SUITE") or ""
    if _chat_reason_ok(reason):
        return None, "allow"
    lines = ["擋下:在對話裡不帶篩選條件會跑滿全套(約 8 分鐘),不准跑。",
             "為什麼:超過對話工具的時間上限、會吃掉大量記憶體;推送前閘會自己跑全套。",
             ("放行理由不算數:要寫清楚為什麼(去掉空白後至少 10 個字)。" if reason else None),
             "跑子集:",
             "    python3.14 scripts/test_lumos.py -k <關鍵字>",
             "    python3.14 scripts/test_lumos.py --suite docs",
             "全套交給推送前閘(git push 放背景跑),或請使用者在一般終端機跑。"]
    return "\n".join(x for x in lines if x), "block"


def _chat_guard_log(kind, reason=""):
    """擋下與逃生門放行各追加一行到 ~/.cache/lumos/full-suite-guard/events.jsonl(做 7);要在隔離環境之前叫,HOME 還是真的。
    寫法走 scripts/lumos 的 _home_cache_append_line(逐層信任檢查、O_NOFOLLOW、0600,代碼審 r1 架構對齊席);
    只在真的要記時才載入 scripts/lumos,平常啟動不載。載入或寫入失敗都略過,不影響判斷。"""
    import json as _jg, time as _tg
    line = _jg.dumps({"ts": _tg.strftime("%Y-%m-%dT%H:%M:%S"), "kind": kind, "reason": reason[:200]}, ensure_ascii=False) + "\n"
    try:
        _load_lumos_inproc()._home_cache_append_line((".cache", "lumos", "full-suite-guard"), "events.jsonl", line)
    except Exception:   # 計數是盡力而為:scripts/lumos 讀不到或載入出錯都不該讓擋下判斷跟著壞
        pass


_PUSH_QUEUE_HELD_ENV = "LUMOS_PUSH_QUEUE_HELD"   # 跟 scripts/push_queue.py 的 HELD_ENV 同一個(消費專案沒有那支檔,不能從它拿;測試比對兩邊一致)

def _queue_lane(args, q):
    """這次該排哪一隊:整套排重的;關鍵字挑出來的加總估計秒數分長短;子集與分片一律算長的。一支都沒挑到回 None(不排,馬上回報)。
    估錯只影響排哪一隊,不影響跑不跑。"""
    if args.suite or args.shard:
        return q.LONG
    if not args.keyword:
        return q.HEAVY
    names = [k for k in globals() if k.startswith("t_") and args.keyword in k]
    if not names:
        return None
    try:
        table = _load_durations_table()[0]
    except ValueError:   # 表讀不懂:這裡只是估時間,當長的;要不要擋由真的用到表的那一步決定
        return q.LONG
    if not table:
        return q.LONG
    import statistics as _st
    med = _st.median(table.values())   # 表裡沒有的(剛寫的測試)用中位數,跟 _shard_by_duration 同一個算法
    return q.SHORT if sum(table.get(n, med) for n in names) <= q.SHORT_SECS else q.LONG


def _full_suite_queue(args):
    """跑測試之前先跟同一台機器的推送與其他測試排隊(Projects/本機測試共用名額_計劃);回要一直留著的名額(不用排回 None)。
    只在工具鏈本體、而且有 scripts/push_queue.py 時排;消費專案與沙盒副本不排、不印。排隊壞掉不擋測試。
    ★叫的時機有講究★:要在換假家目錄之前(鎖在真的家目錄才互斥得到)、設內部標記之前(標記寫在檔案最上層的話整套永遠不排)。"""
    if args.list:
        return None
    f = Path(GRAPHCTL).resolve().parent / "push_queue.py"
    if not f.is_file() or not (f.parent.parent / "skills" / "lumos-project-notes").is_dir():
        return None
    try:
        q = _load_push_queue()
        back = q.carried()
        if back is not None:
            return back
        lane = _queue_lane(args, q)
        if lane is None:
            return None
        what = "整套測試" if lane == q.HEAVY else "測試 " + " ".join(f"{k} {v}" for k, v in (("-k", args.keyword), ("--suite", args.suite), ("--shard", args.shard)) if v)
        return q.queue(what, lane, load_lumos=_load_lumos_inproc)
    except Exception as e:
        print(f"排隊:排隊程式跑不起來({type(e).__name__}: {e});不排隊,照常跑完全部檢查。", file=sys.stderr)
        import types as _ty
        return _ty.SimpleNamespace(fds=[], missed="排隊程式跑不起來")


def _load_sibling(name):
    """把主程式旁邊的 <name>.py 當模組載入(執行器與測試共用)。"""
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, Path(GRAPHCTL).resolve().parent / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_push_queue():
    return _load_sibling("push_queue")


_SHARE_MIN = 10   # 不到這麼多支就不共用:編一次要 5 到 14 秒運算時間,啟動一次省約 1.2 秒

def _share_build(args, count, root):
    """這一輪開的 Python 共用一份當場編好的主程式(家 Systems/測試共用主程式)→ (有沒有共用, 印在結尾的一句;不必講的是空字串)。
    守門跟 _full_suite_queue 同一種:只在工具鏈本體、而且有那支檔時做;做不成只是變慢,不擋測試。"""
    import os
    f = Path(GRAPHCTL).resolve().parent / "shared_build.py"
    if args.keyword or sys.platform == "win32" or not f.is_file() or not (f.parent.parent / "skills" / "lumos-project-notes").is_dir():
        return False, ""
    if os.environ.get("LUMOS_TEST_SHARED_BUILD") == "0":
        return False, "不共用主程式:設了 LUMOS_TEST_SHARED_BUILD=0"
    if count < _SHARE_MIN:
        return False, f"不共用主程式:只有 {count} 支,編一次划不來"
    try:
        return _load_sibling("shared_build").start(root, GRAPHCTL)
    except Exception as e:
        return False, f"不共用主程式:{type(e).__name__}: {e}"


def _fanout_wanted(args):
    """全套(沒帶 -k、--shard、--suite、--list、--serial、-x)而且片數大於 1 才切;其他照舊在本程序跑。
    -x 要的是「一紅就停」,切片後只停得了紅的那一片、其他片照跑完,所以帶 -x 照舊單一程序跑(代碼審 r1)。
    ★帶 LUMOS_FANOUT_CHILD 的一律不切★:子程序本來就帶 --shard,這是第二道——參數判斷哪天寫錯,子程序也不會一層層再開
    (2026-11-05 自我變異把「帶 --shard 就不切」改壞,沙盒裡分裂出 245 支、吃光記憶體,整台當機)。"""
    import os
    if os.environ.get(_FANOUT_CHILD_ENV):
        return False
    return not (args.keyword or args.shard or args.suite or args.list or args.serial or args.exitfirst) and _fanout_shards() > 1


def _fanout_kill(procs):
    """收掉各片與它們開的子程序:有行程群組的平台每一片的整組都送 TERM、等領頭的最多 5 秒,再每一組都送 KILL——
    不看領頭死了沒:領頭先死、同組孫程序忽略 TERM 時也要收得到(代碼審 r1);沒有行程群組的平台只收得到領頭那一個。"""
    import os, signal as _sig, time
    ps = [p for _i, p, _log, _t0 in procs]
    grp = hasattr(os, "killpg")
    for sig in (_sig.SIGTERM, getattr(_sig, "SIGKILL", _sig.SIGTERM)):
        for p in ps:
            try:
                if grp:
                    os.killpg(p.pid, sig)
                elif p.poll() is None:
                    p.terminate() if sig == _sig.SIGTERM else p.kill()
            except OSError:
                pass
        end = time.time() + 5
        while time.time() < end and any(p.poll() is None for p in ps):
            time.sleep(0.1)


def _fanout_wait(procs, work, n):
    """等各片結束,每片結束印一行;回 {片號: (離開碼, 機讀摘要 dict 或 None)}。摘要讀不到或形狀不對當 None(算紅)。"""
    import json as _j, time
    done, res = set(), {}
    while len(done) < n:
        for i, p, log, t0 in procs:
            if i in done or p.poll() is None:
                continue
            done.add(i)
            log.close()
            try:
                d = _j.loads((work / f"shard{i}.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                d = None
            d = d if isinstance(d, dict) else None
            res[i] = (p.returncode, d)
            if d is None:
                print(f"  第 {i} 片:沒寫出結果摘要就結束了(離開碼 {p.returncode}),當成紅", flush=True)
            else:
                print(f"  第 {i} 片:{d.get('passed', 0)} 過、{d.get('failed', 0)} 紅、跳過 {d.get('skipped', 0)}"
                      f"(離開碼 {p.returncode},{time.time() - t0:.0f} 秒)", flush=True)
        time.sleep(0.2)
    return res


def _fanout_total(res, n):
    """各片摘要加總;回 (加總 dict, 沒過的片號清單)。離開碼不是 0 或沒有摘要的片算沒過;數字欄只收整數(布林不算)。"""
    tot = {"passed": 0, "failed": 0, "skipped": 0, "failed_names": [], "skipped_names": [], "fetches": {}}
    bad = []
    for i in range(1, n + 1):
        rc, d = res[i]
        if d is None or rc != 0:
            bad.append(i)
        d = d or {}
        for k in ("passed", "failed", "skipped"):
            v = d.get(k, 0)
            tot[k] += v if isinstance(v, int) and not isinstance(v, bool) else 0
        for k in ("failed_names", "skipped_names"):
            v = d.get(k)
            tot[k] += [x for x in v if isinstance(x, str)] if isinstance(v, list) else []
        v = d.get("fetches")
        tot["fetches"].update({k: x for k, x in v.items() if type(x) is int} if isinstance(v, dict) else {})
    return tot, bad


def _fanout_main(args, no_slot=""):
    """全套切成 N 片、各開子程序跑 --shard i/N(加上使用者給的 --seed、--keep-tmp、--ff),各寫一份機讀摘要;
    每片結束印一行,全部結束印總數與紅的測試名;沒寫出摘要的片算紅;各片跳過加總照單一程序的上限判。
    子程序各自一個行程群組;中斷(Ctrl-C、TERM、HUP)或開片、等片途中出任何例外,都先把已開的整組收掉。
    回 0 全綠、1 有紅、被訊號中斷回 128+訊號編號(Ctrl-C 130、TERM 143、HUP 129,同推送前閘)。"""
    n = _fanout_shards()
    work = Path(tempfile.mkdtemp(prefix="gctl-run-fanout-"))   # gctl-run- 前綴:紅了留下的超過一天由 _isolate_environment 的修剪收掉(代碼審 std r1)
    extra = ([] if args.seed is None else ["--seed", str(args.seed)]) + (["--keep-tmp"] if args.keep_tmp else []) \
        + (["--ff"] if args.ff else [])
    print(f"全套切成 {n} 片同時跑(要單一程序跑加 --serial;片數用 LUMOS_TEST_SHARDS 調,最多 {_FANOUT_MAX});各片輸出寫在 {work}", flush=True)
    procs, prev = [], _fanout_trap()
    try:
        _fanout_spawn(procs, n, work, extra)
        res = _fanout_wait(procs, work, n)
    except KeyboardInterrupt:
        _fanout_hush(prev)   # 收片途中再來的訊號不准打斷收尾(代碼審 std r1)
        _fanout_kill(procs)
        print(f"\n中斷:各片已收掉;輸出留在 {work}", file=sys.stderr)
        return 128 + (prev["got"][-1] if prev["got"] else 2)
    except BaseException:
        _fanout_hush(prev)
        _fanout_kill(procs)   # 開片開到一半出錯(檔案描述子用完、記憶體不足):已開的片不能留成孤兒
        raise
    finally:
        for _i, _p, log, _t0 in procs:
            log.close()
        _fanout_untrap(prev)
    return _fanout_report(args, res, n, work, no_slot)


def _fanout_trap():
    """TERM、HUP 跟 Ctrl-C 走同一條收尾(丟 KeyboardInterrupt),記下是哪個訊號;回原本的處理器與收到的訊號清單。
    原本就被設成忽略的(nohup 忽略 HUP、背景程序忽略 INT)照舊忽略,不接(代碼審 std r1)。"""
    import signal as _sig
    st = {"got": [], "old": {}}

    def _h(signum, _frame):
        st["got"].append(signum)
        raise KeyboardInterrupt
    for name in ("SIGTERM", "SIGHUP"):
        sig = getattr(_sig, name, None)
        if sig is None or _sig.getsignal(sig) == _sig.SIG_IGN:
            continue
        try:
            st["old"][sig] = _sig.signal(sig, _h)
        except (ValueError, OSError):
            pass
    return st


def _fanout_hush(st):
    """開始收片之後 INT、TERM、HUP 一律先忽略,第二個訊號不會打斷收尾;原本的處理器記進 st,收尾後由 _fanout_untrap 還原。"""
    import signal as _sig
    for name in ("SIGINT", "SIGTERM", "SIGHUP"):
        sig = getattr(_sig, name, None)
        if sig is None:
            continue
        try:
            old = _sig.signal(sig, _sig.SIG_IGN)
        except (ValueError, OSError):
            continue
        st["old"].setdefault(sig, old)


def _fanout_untrap(st):
    import signal as _sig
    for sig, old in st["old"].items():
        try:
            _sig.signal(sig, old)
        except (ValueError, OSError):
            pass


def _fanout_spawn(procs, n, work, extra):
    """開 n 個子程序(各帶子程序標記、各自一個行程群組),邊開邊放進 procs——開到一半被中斷時,已開的也收得到。
    開一片到記進 procs 之間先擋住 INT、TERM、HUP,訊號等記好了才處理,不會漏收剛開的那片;子程序開頭把遮罩還原(代碼審 std r1)。"""
    import os, signal as _sig, subprocess as _sp, time
    sigs = {getattr(_sig, x) for x in ("SIGINT", "SIGTERM", "SIGHUP") if hasattr(_sig, x)}
    mask = hasattr(_sig, "pthread_sigmask")
    for i in range(1, n + 1):
        log = open(work / f"shard{i}.log", "wb")
        cmd = [sys.executable, str(Path(__file__).resolve()), "--shard", f"{i}/{n}", "--json-summary", str(work / f"shard{i}.json"), *extra]
        kw = {"start_new_session": True} if hasattr(os, "setpgid") else {}
        env = dict(os.environ, **{_FANOUT_CHILD_ENV: "1"})
        old = _sig.pthread_sigmask(_sig.SIG_BLOCK, sigs) if mask else None
        try:
            if mask:
                kw["preexec_fn"] = lambda: _sig.pthread_sigmask(_sig.SIG_SETMASK, old)
            procs.append((i, _sp.Popen(cmd, stdout=log, stderr=_sp.STDOUT, stdin=_sp.DEVNULL, env=env, **kw), log, time.time()))
        except BaseException:
            log.close()
            raise
        finally:
            if mask:
                _sig.pthread_sigmask(_sig.SIG_SETMASK, old)


def _no_slot_line(why):
    """結果摘要裡「沒排到名額就跑」的記號(測試一支都沒少;只是當時可能很擠,逾時要這樣看)。有排到、不用排都不印。"""
    return f"\n沒排到名額就跑:{why}" if why else ""


def _print_skip_over(what, n, names):
    """跳過超過上限而判紅時講的話,單一程序與切片彙總共用(Projects/跳過說實話_計劃)。
    ★每一行都要帶 ✗★:推送前掛鉤的紅燈摘要只撈帶 ✗ 的行,少了它推送的人看不到是哪幾支、該怎麼辦。
    ★不教人調高上限★:調了之後少跑的測試就再也沒人發現。"""
    more = f" 等 {len(names)} 支" if len(names) > 20 else ""
    print(f"  ✗ {what} {n} 支,比預期上限 {EXPECTED_SKIP_MAX} 支多,判紅(跳過=這輪沒驗到):{', '.join(names[:20])}{more}")
    print("  ✗ 兩種可能:①現場壞了(東西不見、工具沒裝、環境變數設錯)→ 修好現場再跑一次;"
          "②這支測試在這個系統本來就跑不了 → 把測試改寫成跑得了,或回報。上限不是出路,不要動它")


def _fanout_report(args, res, n, work, no_slot=""):
    """各片都結束後:加總、判跳過上限、印總數、寫合併摘要;有紅印紅的測試名與沒過的片的輸出路徑回 1,全綠刪工作目錄(沒帶 --keep-tmp)回 0。"""
    import json as _j, shutil as _sh
    tot, bad = _fanout_total(res, n)
    if _skip_baseline_applies() and tot["skipped"] > EXPECTED_SKIP_MAX:
        _print_skip_over("各片跳過加總", tot["skipped"], tot["skipped_names"])
        bad.append(0)
    _print_fetches(tot["fetches"])
    for i in range(1, n + 1):
        shared, said = (res[i][1] or {}).get("shared_build") or (False, "")
        if said and not shared:
            print(f"  第 {i} 片{said}")
    tail = f", {tot['skipped']} skipped(來源 repo 專用)" if tot["skipped"] else ""
    print(f"\n{'─' * 40}{_no_slot_line(no_slot)}\n{tot['passed']} passed, {tot['failed']} failed{tail}")
    if args.json_summary:
        try:
            Path(args.json_summary).write_text(_j.dumps({**tot, "shard": None, "bad_shards": [x for x in bad if x], "skip_over": 0 in bad, "no_slot": no_slot},
                                                        ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            print(f"  (寫不出機讀摘要:{e})", file=sys.stderr)
    if bad:
        if tot["failed_names"]:
            print("紅的是這幾支:" + "、".join(tot["failed_names"][:30]))
        if [x for x in bad if x]:
            print("沒過的片,完整輸出在:")
            for i in [x for x in bad if x]:
                print(f"    {work / f'shard{i}.log'}")
        return 1
    if not args.keep_tmp:
        _sh.rmtree(work, ignore_errors=True)
    return 0


def _skip_baseline_applies():
    """跳過基準線有意義的環境:來源 repo(有 skills/lumos-project-notes)而且不是 Windows(單一程序與預設切片同一個判法)。"""
    return (Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-project-notes").is_dir() and sys.platform != "win32"


_SUITE_DIR = Path(__file__).resolve().parent / "lumos_tests"


def _load_suite_parts(folder, ns):
    """把測試分檔照檔名排序逐一在入口的命名空間執行(Projects/拆測試總檔_計劃 範圍 1)。資料夾不存在就跳過(消費專案裝的是單檔包)。
    收哪些檔的規則跟主程式的 _suite_part_rels 是兩份(入口啟動時不能依賴主程式),由 t_tsplit_loader_refuses 拿同一組資料夾比對兩邊。"""
    import re as _re
    import types as _types
    if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
        raise SystemExit(f"擋下:測試分檔資料夾不是一般資料夾:{folder}")
    if not folder.is_dir():
        return
    where = {k: Path(__file__).name for k, v in ns.items()
             if isinstance(v, (_types.FunctionType, type)) and getattr(v, "__module__", None) == ns["__name__"]}
    for p in sorted(folder.iterdir(), key=lambda q: q.name):
        if p.name in ("__pycache__", ".DS_Store"):
            continue
        if p.is_symlink() or not p.is_file() or not _re.fullmatch(r"test_[a-z0-9_]+\.py", p.name):
            raise SystemExit(f"擋下:測試分檔資料夾裡有不認得的東西,先移走再跑:{p}")
        code = compile(p.read_bytes(), str(p), "exec", dont_inherit=True)
        for c in code.co_consts:
            name = getattr(c, "co_name", "_")
            if isinstance(c, _types.CodeType) and not name.startswith(("<", "__")):
                if name in where:
                    raise SystemExit(f"擋下:最外層有兩個同名的 {name}:{where[name]} 與 {p.name},改掉一個名字再跑")
                where[name] = p.name
        exec(code, ns)


def main():
    # ★把 git 的環境變數從進程 env 清掉(2026-08-01,pre-push 假紅實錘)★
    #
    # 症狀:同一個 commit、同一棵樹,直接跑 `python3 scripts/test_lumos.py` 是
    # 2039 passed / 0 failed,但由 pre-push hook 跑同一支就 3~5 條紅,而且每次
    # 紅的條數還不一樣。
    #
    # 真因:`git push` 會把 `GIT_DIR` 這類變數 export 給 hook,hook 再把整個
    # env 傳給測試進程。大量測試會自己 `git init` 一個臨時 repo 再對它下 git
    # 指令——但 `GIT_DIR` 一旦存在就★覆蓋 cwd 推斷★,那些 git 指令全部打到
    # 本 repo 而不是臨時 repo,行為當然對不上。實測把 `GIT_DIR` 指向本 repo
    # 再跑,紅的條數暴增到 65,機制確認。
    #
    # 為什麼修在這裡:替代方案是「每個建臨時 repo 的測試各自清 env」——那是
    # 幾十個呼叫點的分支簿記,天生會漏(本專案 2026-08-01 才因為同型的分支簿記
    # 漏一條被代碼審抓到)。清在唯一進入點,對現有與未來新增的測試都自動成立。
    #
    # ★為什麼這不是把閘關掉★:清掉的是「測試進程該用哪個 repo」的外部注入,
    # 不是任何斷言。清完之後 hook 跑出來的結果會跟人手跑的一致——閘從「會給
    # 假紅」變成「可信」,是加嚴不是放寬。一個持續給假紅的閘,下一次就會被人
    # 用 --no-verify waive 掉,那才是真的把閘關掉。
    import os as _os_env
    # ★對話裡不准跑全套★(Projects/對話裡不准跑全套測試_計劃 做 1):先存判斷要用的環境值,再把 CLAUDECODE 拿掉,
    # 測試開的沙盒執行器與子程序不繼承;判斷只讀這份快照。
    _chat_snap = _chat_env_snapshot(_os_env.environ)
    _os_env.environ.pop("CLAUDECODE", None)
    for _v in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX",
               "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES"):
        _os_env.environ.pop(_v, None)

    # ★子程序的錯誤追蹤一律不上色★(2026-10-07,另一個會談推送前全套 6 條假紅):殼裡設了 FORCE_COLOR=3 時,
    # Python 3.14 會把子程序 traceback 上色,`RuntimeError` 被 ANSI 碼切開,比對錯誤名稱的斷言就比不到;CI 沒設這個變數所以綠。
    # 修在唯一進入點、理由同上面清 GIT_*:對現有與未來起子程序比對輸出的測試都自動成立,不用每支各自帶 env。
    # PYTHON_COLORS 優先於 FORCE_COLOR 與 NO_COLOR(Python 3.13 起),設 0 就關;FORCE_COLOR 一併拿掉,免得別的工具照它上色。
    _os_env.environ["PYTHON_COLORS"] = "0"
    _os_env.environ.pop("FORCE_COLOR", None)

    # ★參數要嚴格解析★(2026-09-06 全 repo 審視 #12):原本用的是「不認得的參數就靜默丟掉」,
    # 於是 `--help`、打錯的旗標、甚至直接打測試名(情境錄音裡真的有人這樣敲),全部會被當成
    # 「沒帶任何條件」→ **直接跑滿八分鐘的全套**。實測:`--help` 當場把全套跑起來了。
    # 對照組 Codex 就曾因為在對話裡跑全套而超時。
    import argparse as _ap
    _p = _ap.ArgumentParser(
        prog="test_lumos.py",
        description="lumos 的測試執行器。不帶參數=跑全套:切成 LUMOS_TEST_SHARDS 片(預設 4)各開子程序同時跑,約 4-5 分鐘;"
                    "--serial 在單一程序跑(約 8 分鐘)。要跑子集就給關鍵字,它會比對測試函式名。")
    _p.add_argument("keyword_pos", nargs="?", default=None, metavar="關鍵字",
                    help="跟 -k 一樣(直接打名字比較順手)")
    _p.add_argument("-k", dest="keyword", default=None, help="只跑名稱含此字串的測試")
    _p.add_argument("--list", action="store_true", help="只列出測試名稱,不跑")
    _p.add_argument("--keep-tmp", action="store_true",
                    help="跑完不要刪這一輪的暫存根目錄(要進去翻現場時用)")
    _p.add_argument("-x", "--exitfirst", action="store_true",
                    help="第一支紅就停(不用等剩下的跑完才看到)")
    _p.add_argument("--ff", action="store_true",
                    help="上次紅過的先跑(配 -x 用,最快知道修好沒)")
    _p.add_argument("--seed", type=int, default=None, metavar="N",
                    help="用這個亂數種子打亂測試順序,探順序相依;紅了會把種子印出來讓你重現")
    _p.add_argument("--shard", default=None, metavar="第幾片/共幾片",
                    help="只跑其中一片(例:2/4)。推送前的閘用它把八分鐘拆成幾片同時跑")
    _p.add_argument("--serial", action="store_true",
                    help="全套在單一程序跑,不切片(預設切成 LUMOS_TEST_SHARDS 片同時跑;設 1 也是單一程序)")
    _p.add_argument("--json-summary", default=None, metavar="檔案",
                    help="把這一片的結果(過/紅/跳過/紅的是哪幾支)寫成 JSON,給彙總的人讀")
    _p.add_argument("--now-file", default=None, metavar="檔案",
                    help="每支測試開跑前把它的名字寫進這個檔(蓋掉上一支);整份被外面砍掉時看得到最後在跑哪一支。"
                         "不帶條件跑全套(會切片)時不寫")
    _p.add_argument("--suite", default=None, choices=("docs", "keys"),
                    help="只跑某個子集:docs=原始碼提到 README/docs/assets 這些文件路徑的測試(純文件推送用);"
                         "keys=原始碼整字提到 --keys 任一名字的測試(小改動推送用)")
    _p.add_argument("--graph", action="store_true",
                    help="配 --suite docs:推送碰到圖譜筆記時,讀真圖譜的測試(檢索品質、評測)也算進來")
    _p.add_argument("--keys", default=None, metavar="名字,名字",
                    help="配 --suite keys:改到的函式名/子命令名/檔名,逗號隔開(lumos pitfalls --json 的 affected_keys)")
    _args = _p.parse_args()
    if _args.suite == "keys" and not [k for k in (_args.keys or "").split(",") if k.strip()]:
        print("擋下:--suite keys 要配 --keys 給至少一個名字", file=sys.stderr)
        return 2
    if _args.graph and _args.suite != "docs":
        print("擋下:--graph 只配 --suite docs 用", file=sys.stderr)
        return 2
    if _args.keys and _args.suite != "keys":
        print("擋下:--keys 只配 --suite keys 用", file=sys.stderr)
        return 2
    if _args.keyword and _args.keyword_pos:
        print("擋下:關鍵字給了兩次(-k 一次、直接打一次),只留一個", file=sys.stderr)
        return 2
    if _args.keyword_pos:
        _args.keyword = _args.keyword_pos
    if not any(k.startswith("t_") for k in globals()):
        print("擋下:一支測試都沒有,測試分檔(scripts/lumos_tests/)不見了。消費專案請再跑一次 lumos update;lumos 自己的 repo 用 git checkout 把資料夾還原", file=sys.stderr)
        return 2
    # 判在隔離與切片之前:還沒開子程序、沒建暫存根目錄、HOME 還是真的家目錄(做 3)
    _chat_msg, _chat_kind = _chat_full_suite_block(_args, _chat_snap)
    if _chat_kind == "block":
        _chat_guard_log("block")
        print(_chat_msg, file=sys.stderr)
        return 2
    if _chat_kind == "allow":
        _chat_guard_log("allow", _chat_snap["LUMOS_ALLOW_FULL_SUITE"])
        print(f"對話裡放行,理由:{_chat_snap['LUMOS_ALLOW_FULL_SUITE']}", file=sys.stderr)
    _slot = _full_suite_queue(_args)   # 留著它就是握著名額,整支跑完才還
    if getattr(_slot, "waited", 0) >= 1:
        # ★等過就重新啟動自己,不會回到這裡★:測試檔、挑到的名單、耗時表、主程式都是排隊前讀的,排隊可以排到 50 分鐘;
        # 沿用舊的,這段時間改壞了會照綠。放在這裡不放進上面那支:那支接住所有例外照常跑,換不成時不能照常
        _slot.restart()
    _no_slot = _slot.missed if _slot else ""
    # 從這裡起,測試裡真跑的推送掛鉤與切片子程序都不再排:外層握著鎖時會自己等自己
    _os_env.environ[_PUSH_QUEUE_HELD_ENV] = "1"
    if _fanout_wanted(_args):   # 不帶條件跑全套:預設切片同時跑(Projects/測試總檔預設切片_計劃)
        return _fanout_main(_args, _no_slot)
    _now_file = Path(_args.now_file).resolve() if _args.now_file else None   # 先轉絕對路徑:測試會換工作目錄
    _run_root = _isolate_environment()
    try:
        tests = [v for k, v in sorted(globals().items()) if k.startswith("t_")]
        # ★子集要在分片之前挑★:先切片再挑,某一片可能一支都不剩,「0 支視為失敗」就會冤枉它。
        if _args.suite == "docs":
            tests = _docs_suite_select(tests, graph=_args.graph)
            if not _args.list:
                print(f"文件子集:{len(tests)} 支(原始碼提到 README/docs/assets 這些路徑的)")
        elif _args.suite == "keys":
            _keys = [k.strip() for k in _args.keys.split(",") if k.strip()]
            try:
                _ktable, _khash = _load_durations_table()
            except (OSError, ValueError) as _e:
                print(f"擋下:耗時表讀不懂({_e});修好或刪掉它(刪掉就每支當 {_KEYS_NO_TABLE_SECS:.0f} 秒估)", file=sys.stderr)
                return 2
            tests, _kinfo = _keys_suite_select(tests, _keys, table=_ktable)
            if not _args.list:
                print(_keys_suite_line(_kinfo))
                print(f"  關鍵字:{'、'.join(_keys[:8])}{f'…共 {len(_keys)} 個' if len(_keys) > 8 else ''}")
            if _kinfo["dropped"]:
                print(f"  太泛的關鍵字不算(各自選中超過三成的測試,等於全套):{'、'.join(_kinfo['dropped'])}", file=sys.stderr)
        if _args.suite and not tests:
            if _args.list:
                print(f"(--suite {_args.suite} 沒有對到任何測試)", file=sys.stderr)
                return 0
            print(f"✗ --suite {_args.suite} 選中 0 個測試——視為失敗(跑了個寂寞不算通過;要退回全套由呼叫端決定)", file=sys.stderr)
            return 3
        if _args.shard:
            # ★分片★:把測試名排序後平均切成 N 片,只跑第 I 片。
            # 切的依據是「排序後的位置」,不是執行順序——所以同一個 I/N 每次拿到的內容一樣,
            # 跟 --seed 打不打亂無關(打亂只影響片內順序)。
            try:
                _i, _n = (int(x) for x in _args.shard.split("/", 1))
            except ValueError:
                print(f"擋下:--shard 要寫成「第幾片/共幾片」,例如 2/4;收到的是 {_args.shard!r}",
                      file=sys.stderr)
                return 2
            if _n < 1 or not (1 <= _i <= _n):
                print(f"擋下:--shard {_args.shard} 不合理(第幾片要在 1 到共幾片之間)", file=sys.stderr)
                return 2
            try:
                _table, _thash = _load_durations_table()
            except (OSError, ValueError) as _e:
                print(f"擋下:耗時表讀不懂({_e});修好或刪掉它(刪掉就照名字輪流分)",
                      file=sys.stderr)
                return 2
            _total = len(tests)
            if _table is None:
                print("沒有耗時表,照名字輪流分")
                tests = [t for k, t in enumerate(tests) if k % _n == _i - 1]
            else:
                _buckets = _shard_by_duration([t.__name__ for t in tests], _table, _n)
                _mine = set(_buckets[_i - 1]) if _i <= len(_buckets) else set()
                tests = [t for t in tests if t.__name__ in _mine]
                print(f"分法:耗時表 {_thash},共 {_total} 支,這份分到 {len(tests)} 支")
            print(f"這是第 {_i} 片(共 {_n} 片),分到 {len(tests)} 支")
            if not tests and _args.suite:
                # 子集配分片(r2 正確性席 blocker):關鍵字子集常常只選中一兩支,切 4 片必有空片;子集整體非空(上面 rc3 那關已過),
                # 空片是「沒分到」不是「跑了個寂寞」,回 0 讓掛鉤把其他片的結果當數
                print(f"第 {_i} 片沒分到(子集比片數少,別片有跑),這片算過")
                return 0
            if not tests:
                print(f"擋下:第 {_i} 片一支測試都沒分到——片數比測試數還多,或切法寫錯了;"
                      f"跑了個寂寞不算通過", file=sys.stderr)
                return 1

        # ★上次紅過的先跑★:配 -x 用,修完重跑幾秒就知道好了沒,不用等八分鐘。
        # ★r1 折入:排序必須在分片之後★——原本先重排再分片,而各片是獨立行程、
        #   讀到的快取可能不同(某片先跑完就把快取覆蓋掉了),於是「第 k 支」對不同片
        #   指的不是同一支,**各片聯集不再等於全部:有些跑兩次、有些一次都沒跑**。
        #   分片先做(在穩定的排序清單上切),重排只影響片內順序,聯集就永遠正確。
        # ★r1 折入:快取只在來源 repo 寫★——這支測試檔會被複製進消費專案,
        #   而安裝時只幫 docs/ 底下寫忽略規則,不會忽略 .lumos/,所以在消費端寫這個檔
        #   等於污染別人的工作樹。
        _is_src = (Path(GRAPHCTL).resolve().parent.parent / "skills" / "lumos-project-notes").is_dir()
        _cache_dir = Path(GRAPHCTL).resolve().parent.parent / ".lumos"
        _cache = _cache_dir / (f"test-cache-shard{_args.shard.replace('/', 'of')}.json"
                               if _args.shard else "test-cache.json")
        _last_failed = []
        if _is_src:
            try:
                import json as _jc
                for _f in sorted(_cache_dir.glob("test-cache*.json")):
                    _last_failed += _jc.loads(_f.read_text(encoding="utf-8")).get("failed", [])
            except (OSError, ValueError):
                pass
        if _args.ff and _last_failed:
            _lf = set(_last_failed)
            _n_first = len([t for t in tests if t.__name__ in _lf])
            tests = [t for t in tests if t.__name__ in _lf] + [t for t in tests if t.__name__ not in _lf]
            print(f"上次紅過的 {_n_first} 支排到最前面")
        elif _args.ff:
            print("(沒有上次紅過的紀錄,照原順序跑)")
        if _args.seed is not None:
            # ★順序相依探針★:預設關,只給每日治理跑;紅了印種子讓人原樣重現。
            import random as _rnd
            _rnd.Random(_args.seed).shuffle(tests)
            print(f"這輪用種子 {_args.seed} 打亂了順序(要重現同一種順序就帶同一個種子)")
        if _args.keyword:
            tests = [t for t in tests if _args.keyword in t.__name__]
        if _args.list:
            # ★--list 要排在★所有★篩選之後★(2026-09-07,另一個 session 實測回報)。
            # 上一次(r1)只把它移到「分片」後面,關鍵字那道漏了——於是 `--list -k 任何字串`
            # 都回全部,連一個完全不存在的關鍵字也回 666 支。
            # 後果不是「多印幾行」:介面看起來支援篩選、實際不篩,拿它去判「某支測試存不存在」
            # 會永遠得到「存在」。★同一個 bug 修過一次卻只修了一半,是這一型的典型★——
            # 修的時候要問「這道閘前面還有幾道篩選」,不是只看當時踩到的那一道。
            for _t in tests:
                print(_t.__name__)
            if _args.keyword and not tests:
                # ★列不到不等於失敗★:這是查詢不是執行,「沒有這支測試」本來就是一個
                # 合法答案,所以 rc 維持 0(跟下面「跑了個寂寞要紅」是不同的事)。
                # 但不能靜默——查的人要分得出「沒有」和「工具沒印」。
                print(f"(-k '{_args.keyword}' 沒有對到任何測試)", file=sys.stderr)
            return 0
        if _args.keyword and not tests:
            # 假綠洞修補:-k 選中 0 案例 ≠ 全綠——「跑了個寂寞」必須紅,
            # 否則消費 rc 的一方(hook/CI 等機制)會把「沒驗」當「驗過」。
            # ★這條只管「要真的跑」的路★:上面 --list 是查詢,不適用。
            print(f"✗ -k '{_args.keyword}' 選中 0 個測試(t_ 名單無此子字串)——視為失敗", file=sys.stderr)
            return 1
        _apply_test_timeout()
        print(f"lumos 測試({len(tests)} 案例)")
        _shared = _share_build(_args, len(tests), _run_root)
        global FAIL, SKIP
        _failed_names = []
        _pack_dir = _fetch_pack_dir()
        for _nth, t in enumerate(tests, 1):
            _write_now_file(_now_file, f"{_time_slow.strftime('%H:%M:%S')} 開始跑第 {_nth} 支(共 {len(tests)} 支):{t.__name__}")
            _round_fail_before, _round_pass_before = FAIL, PASS
            _fetch_before = _fetch_count(_pack_dir)
            _settle_gc()
            _dur_start = _time_slow.time()
            try:
                # ★單一處的自動規則,不往每支測試塞一行★:`t_slim_*` 整族驗的是「交付包」
                # (slim/ 底下的產物 + slim-gen/slim-scan),那是來源 repo 專用。用前綴在
                # 這裡一次涵蓋,★新增的 t_slim_* 自動繼承★——往 40 個函式各插一行才是
                # 會漏的分支簿記(本專案 2026-08-01 剛因同型簿記漏一條被代碼審抓到)。
                # 判定仍是狀態驅動:`slim/` 真的在(來源 repo)就照跑,零行為改變。
                if t.__name__.startswith("t_slim_"):
                    _need_src("slim")
                _fail_before, _pass_before = FAIL, PASS
                _t_start = _time_slow.time()
                run_with_timeout(lambda t=t: _keep_lumos_entry_env(t), TIMEOUT_OVERRIDE.get(t.__name__, TEST_TIMEOUT_SEC))
                SLOWEST.append((_time_slow.time() - _t_start, t.__name__))
                # ★跑完卻一條斷言都沒有=沒驗過,判紅★(2026-09-06 全 repo 審視 #13)
                # 跟「-k 選中 0 支判紅」同一個理由:綠燈必須代表「驗過而且過了」,不能代表
                # 「什麼都沒發生」。原本有十處寫成 check(…, True) 當跳過用,那是把「沒驗」
                # 記成 PASS;已全部改走 _SrcOnly 跳過通道,這條是防它再長回來的機械守衛。
                if FAIL == _fail_before and PASS == _pass_before:
                    FAIL += 1
                    print(f"  ✗ {t.__name__}: 跑完了但一條斷言都沒有(沒驗過≠通過;"
                          f"真的不該在這台跑就 raise _SrcOnly 走跳過通道)")
                elif FAIL > _fail_before:
                    # 殺傷力驗證歸因用(2026-08-22 首跑判「弱證據」):失敗要跟測試名同一行,
                    # lumos guard kill 的 _kill_attribute 才能把紅燈歸到綁定測試頭上。
                    print(f"  ✗ FAILED {t.__name__}({FAIL - _fail_before} 條斷言)")
            except _SrcOnly as e:
                SKIP += 1
                SKIPPED_NAMES.append(t.__name__)   # r1:只記總數的話,「換了一支跳過」量不到
                print(f"  - skip {t.__name__}: {e}")
            except TestTimeout as e:
                # ★判紅不判 skip★:沒跑完 = 沒驗過。名字印出來,才知道要去修哪一支。
                FAIL += 1
                print(f"  ✗ TIMEOUT {t.__name__}: {e}"
                      f"(調整:LUMOS_TEST_TIMEOUT=<秒>,0=不設限)")
            except Exception as e:
                FAIL += 1
                print(f"  ✗ {t.__name__} EXCEPTION: {e}")
            _fetched = _fetch_count(_pack_dir) - _fetch_before
            if _fetched > 0:
                _FETCHES[t.__name__] = _fetched
            _PER_TEST[t.__name__] = [PASS - _round_pass_before, FAIL - _round_fail_before]
            if t.__name__ not in SKIPPED_NAMES:
                _DURATIONS[t.__name__] = round(_time_slow.time() - _dur_start, 3)
            # 這一支有沒有紅,決定要不要進「上次紅過」的快取,以及 -x 要不要停在這裡
            if FAIL > _round_fail_before:
                _failed_names.append(t.__name__)
                if _args.exitfirst:
                    print(f"  停在第一支紅的({t.__name__});"
                          f"修完用 --ff -x 重跑,它會先跑這幾支")
                    if _args.seed is not None:
                        print(f"  這輪是打亂順序跑的,要原樣重現請帶 --seed {_args.seed}")
                    break
        _write_now_file(_now_file, f"{_time_slow.strftime('%H:%M:%S')} 測試都跑完了,在收尾")
        # 把紅的名字留下來給 --ff 用(全綠就清空,免得舊名字一直排前面)
        # ★r1 折入:原子寫入★——沿用專案既有的 .lumos/*.json 寫法(寫暫存檔再 rename),
        #   不是直接覆蓋;分片時各片各寫各的檔名,不會互相蓋掉。
        if _is_src:
            import json as _jc2
            try:
                _write_text_atomic(_cache, _jc2.dumps({"failed": _failed_names}, ensure_ascii=False))
            except OSError:
                pass
            # 各支實測秒數:給 `lumos test-durations refresh` 合進耗時表(推送與CI提速 S3);同快取的位置與條件
            if _DURATIONS:
                _dur = _cache_dir / (f"test-durations-run-shard{_args.shard.replace('/', 'of')}.json"
                                     if _args.shard else "test-durations-run.json")
                # 同名的舊 run 檔先合進來:不分片時每次都寫同一個檔,跑一小段子集不能把先前全套量到的蓋掉(代碼審 r3 通才席)
                _old_tests, _old_failed = {}, []
                try:
                    _od = _jc2.loads(_dur.read_bytes())
                    if isinstance(_od, dict) and isinstance(_od.get("tests"), dict):
                        _old_tests = _od["tests"]
                        _old_failed = [x for x in _od.get("failed") or [] if isinstance(x, str)]
                except (OSError, ValueError, RecursionError):
                    pass
                _fail_now = set(_failed_names)
                _merged_failed = sorted({x for x in _old_failed if x not in _DURATIONS} | (_fail_now & set(_DURATIONS)))
                try:
                    _write_text_atomic(_dur, _jc2.dumps({"version": 1, "tests": {**_old_tests, **_DURATIONS},
                                                         "failed": _merged_failed}, ensure_ascii=False, sort_keys=True))
                except OSError:
                    pass
        if SLOWEST:
            top = sorted(SLOWEST, reverse=True)[:5]
            print(f"\n最慢 5 支(超時上限 {TEST_TIMEOUT_SEC:g}s;餘裕 = 上限 / 最慢):")
            for sec, name in top:
                lim = TIMEOUT_OVERRIDE.get(name, TEST_TIMEOUT_SEC)
                ratio = (lim / sec) if sec > 0 else float("inf")
                flag = "  ⚠ 餘裕不足 3 倍" if ratio < 3 else ""
                lim_note = f"/上限 {lim}s" if name in TIMEOUT_OVERRIDE else ""
                print(f"  {sec:6.1f}s  {name}{lim_note}  (餘裕 {ratio:.0f}x){flag}")
        _print_fetches(_FETCHES)
        if _args.json_summary:
            # 機讀摘要:分片時給彙總的人讀(每片各寫一份)
            import json as _jsum
            try:
                Path(_args.json_summary).write_text(_jsum.dumps(
                    {"passed": PASS, "failed": FAIL, "skipped": SKIP,
                     "failed_names": _failed_names, "skipped_names": SKIPPED_NAMES,
                     "shard": _args.shard, "per_test": _PER_TEST, "secs": _DURATIONS, "fetches": _FETCHES, "no_slot": _no_slot, "shared_build": _shared}, ensure_ascii=False), encoding="utf-8")
            except OSError as _e:
                print(f"  (寫不出機讀摘要:{_e})", file=sys.stderr)
        if _shared[1]:
            print(_shared[1])
        tail = f", {SKIP} skipped(來源 repo 專用)" if SKIP else ""
        print(f"\n{'─'*40}{_no_slot_line(_no_slot)}\n{PASS} passed, {FAIL} failed{tail}")
        # ★跳過的支數要有基準線★(2026-09-06 全 repo 審視 #11 現場學到的):
        # 我把一個環境變數設錯,害一支測試找不到來源就靜默跳過——全套照樣「零紅」,
        # 是我自己去比 skip 從 0 變 1 才發現。**跑得到變跑不到=覆蓋悄悄少掉,而它不會紅。**
        # 所以在這裡對基準線比一次:超過就出聲(只在跑全套時比,-k 子集本來就會跳很多)。
        # ★超過基準線要判紅,不是印個提醒就算★(r1 外家席抓到):只印不紅的話,
        # 覆蓋退化照樣以成功狀態碼離開,CI 與推送閘收到的還是 rc0——那就等於沒有這道基準線。
        # 只在「基準線有意義」的環境判:來源 repo(消費端本來就會跳過一批來源專用的)
        # 且非 Windows(Windows 分支的跳過是合法的)。其餘環境只印一行觀測,不判紅。
        if not _args.keyword and SKIP > EXPECTED_SKIP_MAX:
            _baseline_applies = _skip_baseline_applies()
            if _baseline_applies:
                FAIL += 1
                _print_skip_over("這次跳過", SKIP, SKIPPED_NAMES)
            else:
                print(f"  這次跳過 {SKIP} 支,比預期上限 {EXPECTED_SKIP_MAX} 支多:{', '.join(SKIPPED_NAMES)}")
                print("  (這台不是來源 repo 或是 Windows,跳過本來就會多,所以只記不判紅)")
        if _args.shard:
            # ★跑完再讀一次耗時表,跟開頭讀到的比★(代碼審 r1 併發資源席):各片各自讀表,有人在各片啟動之間換了表
            # (刷新、切分支、git pull),各片就照不同的表分,聯集不再等於全部、卻全綠。先啟動的那片結尾一定讀到新表,在這裡擋下。
            try:
                _thash_end = _load_durations_table()[1]
            except (OSError, ValueError):
                _thash_end = "讀不懂"
            if _thash_end != _thash:
                print(f"擋下:這一片跑的期間耗時表換了(開頭 {_thash or '沒有表'}、結尾 {_thash_end or '沒有表'});"
                      f"各片可能照不同的表分,聯集不保證等於全部,重跑一次", file=sys.stderr)
                return 2
        return 1 if FAIL else 0
    finally:
        # ★收尾一定要跑到★(r1 外家席抓到):原本寫在 return 之前,所以 `-k` 打錯字的早退、
        # Ctrl-C、以及測試迴圈外的例外通通會繞過它,把整個現場留在系統暫存目錄裡等一天後
        # 才被下一輪修剪掉。改成 finally:不管從哪條路離開都收尾。
        import shutil as _sh
        if FAIL or _args.keep_tmp:
            print(f"  這一輪的暫存現場留著沒刪(有紅或 --keep-tmp):{_run_root}")
        else:
            try:
                (_run_root / ".finished").write_text("", encoding="utf-8")
                _sh.rmtree(_run_root, ignore_errors=True)
            except OSError:
                pass


# >>> 載入測試分檔
_load_suite_parts(_SUITE_DIR, globals())
# <<< 載入測試分檔


if __name__ == "__main__":
    sys.exit(main())
