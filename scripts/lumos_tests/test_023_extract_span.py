# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_023_extract_span:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# ── 以下照原樣搬自測試總檔 ──


# ── Task 1: _extract_claude_block_span 三態 ────────────────────────────────

def _import_lumos_for_reinject():
    """Task 1 用:用 SourceFileLoader 載入 lumos 模組(無 .py 副檔名)。"""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    loader = SourceFileLoader("lumos_reinject_mod", GRAPHCTL)
    spec = importlib.util.spec_from_loader("lumos_reinject_mod", loader)
    m = importlib.util.module_from_spec(spec)
    loader.exec_module(m)
    return m


def t_extract_span_found():
    """found 態:兩 sentinel 齊全 → body 正確 + 位移對齊;START 帶版本戳亦 found。"""
    mod = _import_lumos_for_reinject()

    fn = mod._extract_claude_block_span
    START_PREFIX = mod._CLAUDE_START_PREFIX
    END = mod._CLAUDE_END

    # 基本版:START 行無版本戳
    start_line = START_PREFIX + " -->"
    text = f"before\n{start_line}\nbody line A\nbody line B\n{END}\nafter\n"
    state, span = fn(text)
    check("extract_span_found: state==found(無版本戳)", state == "found", f"state={state!r}")
    check("extract_span_found: span not None", span is not None, "span is None")
    if span is not None:
        expected_body = "body line A\nbody line B"
        check("extract_span_found: body 正確", span.body == expected_body,
              f"body={span.body!r}")
        check("extract_span_found: text[body_start:body_end]==body",
              text[span.body_start:span.body_end] == span.body,
              f"text[{span.body_start}:{span.body_end}]={text[span.body_start:span.body_end]!r} vs body={span.body!r}")

    # 版本戳版:START 行後面帶 " v1.2 — 勿手改 -->"
    start_line_v = START_PREFIX + " v1.2 — 勿手改 -->"
    text2 = f"preamble\n{start_line_v}\ncontent here\n{END}\nfooter\n"
    state2, span2 = fn(text2)
    check("extract_span_found: 版本戳 START → 仍 found", state2 == "found",
          f"state={state2!r}")
    check("extract_span_found: 版本戳 body 正確", span2 is not None and span2.body == "content here",
          f"span2={span2!r}")
    if span2 is not None:
        check("extract_span_found: 版本戳 text[body_start:body_end]==body",
              text2[span2.body_start:span2.body_end] == span2.body,
              f"text2[{span2.body_start}:{span2.body_end}]={text2[span2.body_start:span2.body_end]!r} vs {span2.body!r}")


def t_extract_span_absent():
    """absent 態:純文字無任何 sentinel → ("absent", None)。"""
    mod = _import_lumos_for_reinject()
    fn = mod._extract_claude_block_span

    # 完全無 sentinel
    state, span = fn("some text\nno markers here\n")
    check("extract_span_absent: 無 sentinel → absent", state == "absent",
          f"state={state!r}")
    check("extract_span_absent: span is None", span is None, f"span={span!r}")

    # 空字串
    state2, span2 = fn("")
    check("extract_span_absent: 空字串 → absent", state2 == "absent",
          f"state={state2!r}")


def t_extract_span_broken():
    """broken 態:只START無END / 只END無START / END在START前 / START出現兩次。"""
    mod = _import_lumos_for_reinject()
    fn = mod._extract_claude_block_span
    START_PREFIX = mod._CLAUDE_START_PREFIX
    END = mod._CLAUDE_END

    start_line = START_PREFIX + " -->"

    # 只 START 無 END
    text_a = f"text\n{start_line}\nbody\n"
    sa, spa = fn(text_a)
    check("extract_span_broken: 只START無END → broken", sa == "broken",
          f"state={sa!r}")
    check("extract_span_broken: 只START無END → span None", spa is None, f"span={spa!r}")

    # 只 END 無 START
    text_b = f"text\nbody\n{END}\n"
    sb, spb = fn(text_b)
    check("extract_span_broken: 只END無START → broken", sb == "broken",
          f"state={sb!r}")
    check("extract_span_broken: 只END無START → span None", spb is None, f"span={spb!r}")

    # END 在 START 前
    text_c = f"{END}\nbody\n{start_line}\n"
    sc, spc = fn(text_c)
    check("extract_span_broken: END在START前 → broken", sc == "broken",
          f"state={sc!r}")

    # START 出現兩次
    text_d = f"{start_line}\nbody\n{start_line}\n{END}\n"
    sd, spd = fn(text_d)
    check("extract_span_broken: START出現兩次 → broken", sd == "broken",
          f"state={sd!r}")


# ── Task 2: _reinject_claude_block ────────────────────────────────────────────

def _make_reinject_root(td, tpl_content=None, claude_content=None):
    """在臨時目錄建立最小 root 結構供 reinject 測試用。
    tpl_content=None → 不建立 graph-discipline.md(no_template 情境)。
    claude_content=None → 不建立 CLAUDE.md。
    回傳 (root, mod)。"""
    import tempfile, importlib.util
    from importlib.machinery import SourceFileLoader
    from pathlib import Path
    root = Path(td)
    tpl_dir = root / "scripts" / "templates"
    tpl_dir.mkdir(parents=True, exist_ok=True)
    if tpl_content is not None:
        (tpl_dir / "graph-discipline.md").write_text(tpl_content, encoding="utf-8")
    loader = SourceFileLoader("lumos_reinject_t2", GRAPHCTL)
    spec = importlib.util.spec_from_loader("lumos_reinject_t2", loader)
    m = importlib.util.module_from_spec(spec)
    loader.exec_module(m)
    if claude_content is not None:
        (root / "CLAUDE.md").write_bytes(claude_content if isinstance(claude_content, bytes)
                                         else claude_content.encode("utf-8"))
    return root, m


def _make_block(mod, slug, tpl_content):
    """Helper: 組出 reinject 會寫入的完整 block 字串,供測試斷言用。

    引用 mod._START_TEMPLATE + mod.LUMOS_VERSION(非內聯常數),確保與實際 reinject
    寫入的 START 行格式一致(版本戳一致)。T4 reviewer 要求:內聯字串會在版本戳加入後
    讓 fixture 與正式格式不符。
    """
    body = tpl_content.replace("{{KG}}", f"docs/{slug}-knowledge/").strip()
    START = mod._START_TEMPLATE.format(version=mod.LUMOS_VERSION)
    END = mod._CLAUDE_END
    return START + "\n" + body + "\n" + END


def t_reinject_no_template():
    """範本檔不存在 → no_template、不 crash、不建檔。"""
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root, mod = _make_reinject_root(td, tpl_content=None, claude_content=None)
        result = mod._reinject_claude_block(root, "myproj")
        check("reinject_no_template: status==no_template",
              result.status == "no_template", f"status={result.status!r}")
        check("reinject_no_template: diff is None",
              result.diff is None, f"diff={result.diff!r}")
        check("reinject_no_template: CLAUDE.md 未被建立",
              not (root / "CLAUDE.md").exists(), "CLAUDE.md 意外被建立")


def t_reinject_creates_when_absent():
    """CLAUDE.md 不存在 → created、檔被生成且含 block。"""
    import tempfile
    TPL = "lumos 知識圖譜路徑:{{KG}}"
    with tempfile.TemporaryDirectory() as td:
        root, mod = _make_reinject_root(td, tpl_content=TPL, claude_content=None)
        result = mod._reinject_claude_block(root, "myproj")
        check("reinject_creates: status==created",
              result.status == "created", f"status={result.status!r}")
        check("reinject_creates: diff is None",
              result.diff is None, f"diff={result.diff!r}")
        cm = root / "CLAUDE.md"
        check("reinject_creates: CLAUDE.md 存在",
              cm.exists(), "CLAUDE.md 未被建立")
        content = cm.read_bytes().decode("utf-8")
        block = _make_block(mod, "myproj", TPL)
        check("reinject_creates: 含 block",
              block in content, f"block 未在 content 中;\ncontent={content!r}")
        check("reinject_creates: KG 替換正確",
              "docs/myproj-knowledge/" in content, f"KG 未替換: {content!r}")
        check("reinject_creates: 無 BOM",
              not cm.read_bytes().startswith(b"\xef\xbb\xbf"), "有 BOM")
        check("reinject_creates: 無 CRLF",
              b"\r\n" not in cm.read_bytes(), "有 CRLF")


def t_reinject_appends_when_no_sentinel():
    """有 CLAUDE.md 但無 sentinel → appended、原內容保留 + block 附加。"""
    import tempfile
    TPL = "知識圖譜:{{KG}}"
    ORIGINAL = "# 既有 CLAUDE.md\n\n原始內容在這\n"
    with tempfile.TemporaryDirectory() as td:
        root, mod = _make_reinject_root(td, tpl_content=TPL, claude_content=ORIGINAL)
        result = mod._reinject_claude_block(root, "proj")
        check("reinject_appends: status==appended",
              result.status == "appended", f"status={result.status!r}")
        check("reinject_appends: diff is None",
              result.diff is None, f"diff={result.diff!r}")
        content = (root / "CLAUDE.md").read_bytes().decode("utf-8")
        check("reinject_appends: 原始內容保留",
              "原始內容在這" in content, f"原始內容消失: {content!r}")
        block = _make_block(mod, "proj", TPL)
        check("reinject_appends: block 附加",
              block in content, f"block 未在 content 中")
        # 確認原始內容在 block 之前
        check("reinject_appends: 原始在前",
              content.index("原始內容在這") < content.index(mod._CLAUDE_START_PREFIX),
              "原始內容出現在 block 之後")


def t_reinject_updates_existing():
    """既有 block 內容過時 → updated + diff 非空 + 檔被寫入新內容。"""
    import tempfile
    OLD_BODY = "舊的 body 內容"
    NEW_TPL = "新的範本:{{KG}}"
    START = ("<!-- LUMOS:GRAPH-DISCIPLINE:START"
             " — 自動注入/更新,勿手改本區塊;改範本 scripts/templates/graph-discipline.md -->")
    END_SENTINEL = "<!-- LUMOS:GRAPH-DISCIPLINE:END -->"
    old_block = START + "\n" + OLD_BODY + "\n" + END_SENTINEL
    EXISTING = "# CLAUDE.md\n\n前言\n\n" + old_block + "\n\n後記\n"
    with tempfile.TemporaryDirectory() as td:
        root, mod = _make_reinject_root(td, tpl_content=NEW_TPL, claude_content=EXISTING)
        result = mod._reinject_claude_block(root, "slug")
        check("reinject_updates: status==updated",
              result.status == "updated", f"status={result.status!r}")
        check("reinject_updates: diff 非 None",
              result.diff is not None, "diff is None")
        check("reinject_updates: diff 非空字串",
              result.diff != "", f"diff empty: {result.diff!r}")
        content = (root / "CLAUDE.md").read_bytes().decode("utf-8")
        new_body = NEW_TPL.replace("{{KG}}", "docs/slug-knowledge/").strip()
        check("reinject_updates: 新 body 寫入",
              new_body in content, f"新 body 未在 content: {content!r}")
        check("reinject_updates: 舊 body 消失",
              OLD_BODY not in content, f"舊 body 殘留: {content!r}")
        check("reinject_updates: 前言保留",
              "前言" in content, f"前言消失: {content!r}")
        check("reinject_updates: 後記保留",
              "後記" in content, f"後記消失: {content!r}")


def t_reinject_idempotent():
    """再跑一次 → unchanged + 檔案內容不變。"""
    import tempfile
    TPL = "知識圖譜:{{KG}}"
    with tempfile.TemporaryDirectory() as td:
        root, mod = _make_reinject_root(td, tpl_content=TPL, claude_content=None)
        # 第一次: created
        r1 = mod._reinject_claude_block(root, "slug")
        check("reinject_idempotent: 第一次 created",
              r1.status == "created", f"r1.status={r1.status!r}")
        content_after_first = (root / "CLAUDE.md").read_bytes()
        # 第二次: unchanged
        r2 = mod._reinject_claude_block(root, "slug")
        check("reinject_idempotent: 第二次 unchanged",
              r2.status == "unchanged", f"r2.status={r2.status!r}")
        check("reinject_idempotent: diff is None",
              r2.diff is None, f"diff={r2.diff!r}")
        content_after_second = (root / "CLAUDE.md").read_bytes()
        check("reinject_idempotent: 內容 byte-equal",
              content_after_first == content_after_second,
              f"第二次寫入改變了內容")


def t_reinject_preserves_outside():
    """sentinel 之外的內容 byte-equal 保留——前綴與後綴逐 byte 相同。"""
    import tempfile
    TPL = "知識圖譜:{{KG}}"
    START = ("<!-- LUMOS:GRAPH-DISCIPLINE:START"
             " — 自動注入/更新,勿手改本區塊;改範本 scripts/templates/graph-discipline.md -->")
    END_SENTINEL = "<!-- LUMOS:GRAPH-DISCIPLINE:END -->"
    OLD_BODY = "舊 body,需更新"
    old_block = START + "\n" + OLD_BODY + "\n" + END_SENTINEL
    PREFIX = "# CLAUDE.md\n\n使用者前綴段落\n\n"
    SUFFIX = "\n\n使用者後綴段落\n"
    EXISTING = PREFIX + old_block + SUFFIX
    with tempfile.TemporaryDirectory() as td:
        root, mod = _make_reinject_root(td, tpl_content=TPL, claude_content=EXISTING)
        result = mod._reinject_claude_block(root, "slug")
        check("reinject_preserves_outside: status==updated",
              result.status == "updated", f"status={result.status!r}")
        new_content = (root / "CLAUDE.md").read_bytes().decode("utf-8")
        # 找 START 行在新內容中的位置,取前綴
        si_new = new_content.find(mod._CLAUDE_START_PREFIX)
        # 找 END 行在新內容中的位置,取後綴
        ei_new = new_content.find(mod._CLAUDE_END)
        end_end = ei_new + len(mod._CLAUDE_END)
        new_prefix = new_content[:si_new]
        new_suffix = new_content[end_end:]
        # 原始的前綴/後綴
        si_old = EXISTING.find(mod._CLAUDE_START_PREFIX)
        ei_old = EXISTING.find(mod._CLAUDE_END)
        end_end_old = ei_old + len(mod._CLAUDE_END)
        orig_prefix = EXISTING[:si_old]
        orig_suffix = EXISTING[end_end_old:]
        check("reinject_preserves_outside: 前綴 byte-equal",
              new_prefix == orig_prefix,
              f"前綴不同:\norig={orig_prefix!r}\nnew={new_prefix!r}")
        check("reinject_preserves_outside: 後綴 byte-equal",
              new_suffix == orig_suffix,
              f"後綴不同:\norig={orig_suffix!r}\nnew={new_suffix!r}")


def t_reinject_sentinel_broken():
    """只 START 無 END → sentinel_broken + 原檔 byte-equal 不動。"""
    import tempfile
    START = ("<!-- LUMOS:GRAPH-DISCIPLINE:START"
             " — 自動注入/更新,勿手改本區塊;改範本 scripts/templates/graph-discipline.md -->")
    BROKEN = "# CLAUDE.md\n\n" + START + "\nbody without end\n"
    TPL = "知識圖譜:{{KG}}"
    with tempfile.TemporaryDirectory() as td:
        root, mod = _make_reinject_root(td, tpl_content=TPL,
                                        claude_content=BROKEN.encode("utf-8"))
        orig_bytes = (root / "CLAUDE.md").read_bytes()
        result = mod._reinject_claude_block(root, "slug")
        check("reinject_sentinel_broken: status==sentinel_broken",
              result.status == "sentinel_broken", f"status={result.status!r}")
        check("reinject_sentinel_broken: diff is None",
              result.diff is None, f"diff={result.diff!r}")
        new_bytes = (root / "CLAUDE.md").read_bytes()
        check("reinject_sentinel_broken: 原檔 byte-equal",
              new_bytes == orig_bytes,
              f"檔案被改動(orig {len(orig_bytes)} vs new {len(new_bytes)} bytes)")


def t_reinject_bom_crlf_normalized():
    """BOM+CRLF 輸入 → 寫後無 BOM、LF、內容正確。"""
    import tempfile
    TPL = "知識圖譜:{{KG}}"
    # 既有 CLAUDE.md 無 sentinel,帶 BOM + CRLF
    existing_crlf_bom = "\xef\xbb\xbf# CLAUDE.md\r\n\r\n既有內容\r\n".encode("utf-8")
    with tempfile.TemporaryDirectory() as td:
        root, mod = _make_reinject_root(td, tpl_content=TPL,
                                        claude_content=existing_crlf_bom)
        result = mod._reinject_claude_block(root, "slug")
        check("reinject_bom_crlf: status==appended",
              result.status == "appended", f"status={result.status!r}")
        raw = (root / "CLAUDE.md").read_bytes()
        check("reinject_bom_crlf: 無 BOM",
              not raw.startswith(b"\xef\xbb\xbf"), "仍有 BOM")
        check("reinject_bom_crlf: 無 CRLF",
              b"\r\n" not in raw, "仍有 CRLF")
        check("reinject_bom_crlf: 含 block",
              mod._CLAUDE_START_PREFIX.encode("utf-8") in raw, "block 未寫入")
        check("reinject_bom_crlf: 既有內容保留(無 BOM 版)",
              "既有內容" in raw.decode("utf-8"), f"既有內容消失: {raw.decode()!r}")


# ── Task 3: 解耦 scaffold + 接線 update/init ────────────────────────────────


def _load_lumos_mod(unique_name="lumos_t3"):
    """載入 lumos 模組(無 .py 副檔名)回傳 module。"""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    loader = SourceFileLoader(unique_name, GRAPHCTL)
    spec = importlib.util.spec_from_loader(unique_name, loader)
    m = importlib.util.module_from_spec(spec)
    loader.exec_module(m)
    return m


def t_scaffold_no_longer_injects():
    """_scaffold_project 移除注入段後:scaffold 成功建 vault 夾,但 CLAUDE.md 不被它建立或修改。"""
    import tempfile, os, subprocess, sys
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        # 建一個假的 git repo(避免 cmd_init 中的 git rev-parse 出錯)
        subprocess.run(["git", "init", str(root)], capture_output=True)
        # 建 scripts/templates 讓範本存在(但 scaffold 不應碰它)
        tpl_dir = root / "scripts" / "templates"
        tpl_dir.mkdir(parents=True, exist_ok=True)
        (tpl_dir / "graph-discipline.md").write_text("知識圖譜:{{KG}}", encoding="utf-8")

        mod = _load_lumos_mod("lumos_t3_scaffold")
        mod._scaffold_project(root, "myproj")

        kg = root / "docs" / "myproj-knowledge"
        check("scaffold_no_longer: vault 夾建立", kg.is_dir(), f"kg={kg}")
        check("scaffold_no_longer: CLAUDE.md 未被 scaffold 建立",
              not (root / "CLAUDE.md").exists(),
              "CLAUDE.md 意外被 _scaffold_project 建立(注入段未移除)")

        # 已有 CLAUDE.md 的情況:scaffold 也不應修改它
        existing_cm = "# 既有 CLAUDE.md\n\n使用者內容\n"
        (root / "CLAUDE.md").write_text(existing_cm, encoding="utf-8")
        # 再呼叫一次(已存在 vault → early return;CLAUDE.md 不應被碰)
        mod._scaffold_project(root, "myproj")
        after = (root / "CLAUDE.md").read_text(encoding="utf-8")
        check("scaffold_no_longer: 既有 CLAUDE.md 未被 scaffold 修改",
              after == existing_cm,
              f"CLAUDE.md 被改了: {after!r}")


def t_update_resyncs_claude():
    """整合:_vendor_toolchain 在 copy2 迴圈後呼叫 _reinject_claude_block。

    情境:消費專案有舊版 block;臨時 lumos 源含新版範本。
    以 os.environ["LUMOS_HOME"] 指向臨時源;跑 _vendor_toolchain(..., no_pull=True)。
    斷言:CLAUDE.md block 被刷新成新範本內容。
    """
    import tempfile, os, subprocess, shutil, sys
    # ── 建臨時 lumos 源 ──────────────────────────────────────────────────
    with tempfile.TemporaryDirectory() as src_td, \
         tempfile.TemporaryDirectory() as proj_td:
        src = Path(src_td)
        root = Path(proj_td)

        # 最小 lumos 源結構(只需 install-graph-toolchain.sh 當探針 + 新版範本)
        scripts_dir = src / "scripts"
        scripts_dir.mkdir(parents=True)
        (scripts_dir / "install-graph-toolchain.sh").write_text("#!/bin/sh\n", encoding="utf-8")
        tpl_dir = scripts_dir / "templates"
        tpl_dir.mkdir()
        NEW_TPL = "新版知識圖譜紀律:{{KG}}"
        (tpl_dir / "graph-discipline.md").write_text(NEW_TPL, encoding="utf-8")
        # hooks dir 需存在避免 rglob 報錯
        (scripts_dir / "hooks").mkdir()
        # 來源裡一支不在工具清單上的檔(例如沒進版控的草稿):不該被裝進消費專案(第三輪外家否決席)
        (scripts_dir / "hooks" / "extra_untracked.py").write_text("x = 1\n", encoding="utf-8")

        # ── 建消費專案:既有 vault + 舊 block ────────────────────────────
        subprocess.run(["git", "init", str(root)], capture_output=True)
        slug = "consumer"
        kg = root / "docs" / f"{slug}-knowledge"
        kg.mkdir(parents=True)

        mod = _load_lumos_mod("lumos_t3_update")
        START_PREFIX = mod._CLAUDE_START_PREFIX
        END = mod._CLAUDE_END
        OLD_BODY = "舊版紀律內文:docs/consumer-knowledge/"
        old_block = (START_PREFIX + " -->\n" + OLD_BODY + "\n" + END)
        old_cm = "# CLAUDE.md\n\n使用者規則\n\n" + old_block + "\n"
        (root / "CLAUDE.md").write_text(old_cm, encoding="utf-8")

        # ── 用 LUMOS_HOME env 指臨時源,呼叫 _vendor_toolchain ───────────
        orig_home = os.environ.get("LUMOS_HOME")
        try:
            os.environ["LUMOS_HOME"] = str(src)
            mod._vendor_toolchain(src, root, slug, no_pull=True)
        finally:
            if orig_home is None:
                os.environ.pop("LUMOS_HOME", None)
            else:
                os.environ["LUMOS_HOME"] = orig_home

        # ── 斷言 ─────────────────────────────────────────────────────────
        cm_text = (root / "CLAUDE.md").read_text(encoding="utf-8")
        expected_body = NEW_TPL.replace("{{KG}}", f"docs/{slug}-knowledge/").strip()
        check("update_resyncs: CLAUDE.md block 已更新(含新範本內容)",
              expected_body in cm_text,
              f"新範本內容未在 CLAUDE.md 中;\ncm={cm_text!r}")
        check("update_resyncs: 舊 body 已被替換",
              OLD_BODY not in cm_text,
              f"舊 body 仍存在: {cm_text!r}")
        # 安裝/更新時要記下工具檔的內容指紋(2026-09-10 代碼審 r3:風險掃描只跳過內容對得上的工具檔)
        import json as _json
        man = root / ".lumos" / "vendored.json"
        files = _json.loads(man.read_text(encoding="utf-8")).get("files", {}) if man.is_file() else {}
        tpl_rel = "scripts/templates/graph-discipline.md"
        check("update_resyncs: 不在工具清單上的來源檔不會被裝進消費專案",
              not (root / "scripts" / "hooks" / "extra_untracked.py").exists(), "")
        check("update_resyncs: 指紋清單寫出來了,而且對得上裝進去的那支範本",
              files.get(tpl_rel) == mod._vendored_digest((root / tpl_rel).read_bytes()), str(files)[:200])
        check("update_resyncs: 指紋清單帶 version 欄位(跟錨點基準線同一種格式,第四輪架構席)",
              _json.loads(man.read_text(encoding="utf-8")).get("version") == 1, man.read_text(encoding="utf-8")[:200])
        check("update_resyncs: 使用者規則保留",
              "使用者規則" in cm_text,
              f"使用者規則消失: {cm_text!r}")


def _mk_vendor_src(td, with_remote=None):
    """建最小 Lumos 來源 repo(git init + 探針 + 範本 + hooks 夾);with_remote=URL 則加 origin。"""
    import subprocess
    src = Path(td)
    scripts_dir = src / "scripts"
    scripts_dir.mkdir(parents=True)
    (scripts_dir / "install-graph-toolchain.sh").write_text("#!/bin/sh\n", encoding="utf-8")
    (scripts_dir / "lumos").write_text("#!/usr/bin/env python3\n# 來源版 lumos\n", encoding="utf-8")
    tpl = scripts_dir / "templates"
    tpl.mkdir()
    (tpl / "graph-discipline.md").write_text("紀律:{{KG}}", encoding="utf-8")
    (scripts_dir / "hooks").mkdir()
    subprocess.run(["git", "-C", str(src), "init"], capture_output=True)
    if with_remote:
        subprocess.run(["git", "-C", str(src), "remote", "add", "origin", with_remote],
                       capture_output=True)
    return src


def _run_vendor(src, root, **kw):
    """以 LUMOS_HOME 指向 src 呼叫 _vendor_toolchain,回傳 rc(隔離 env)。"""
    import os
    mod = _load_lumos_mod("lumos_vendor_pull")
    orig = os.environ.get("LUMOS_HOME")
    try:
        os.environ["LUMOS_HOME"] = str(src)
        return mod._vendor_toolchain(src, root, "consumer", **kw)
    finally:
        if orig is None:
            os.environ.pop("LUMOS_HOME", None)
        else:
            os.environ["LUMOS_HOME"] = orig


def t_vendor_pull_failure_aborts():
    """★pull 失敗即中止(fail-closed),不拿舊來源覆蓋專案★。

    坑(消費端實戰咬過兩次):原本 `git pull --ff-only` 失敗只印一行警告就繼續 vendor
    ——來源落後/有本機分歧時會靜默把舊版蓋掉專案裡較新的檔,而那行警告混在一堆輸出裡
    很容易滑過去。改 fail-closed:有 remote 卻拉不到 → return None(cmd_update 轉 rc2),
    且★中止前不得寫入專案任何一個檔★(半套比不做更糟)。
    """
    import subprocess
    with tempfile.TemporaryDirectory() as src_td, tempfile.TemporaryDirectory() as proj_td:
        # remote 指向不存在路徑 → 有 remote 但 pull 必失敗
        src = _mk_vendor_src(src_td, with_remote=str(Path(src_td) / "no-such-remote.git"))
        root = Path(proj_td)
        subprocess.run(["git", "-C", str(root), "init"], capture_output=True)
        rc = _run_vendor(src, root)
        check("vendor pull 失敗: 回傳 None(呼叫端轉 rc2)", rc is None, f"rc={rc}")
        check("vendor pull 失敗: 未寫入 vendored 檔(不留半套)",
              not (root / "scripts" / "lumos").exists(),
              f"專案被寫入: {list(root.rglob('*'))[:10]}")


def t_vendor_no_remote_skips_pull():
    """無 remote 的來源=離線 clone,不是「拉不到」——跳過 pull 照常 vendor,不得誤擋。

    fail-closed 只針對「本來拉得到卻拉不到」;手動複製/slim 安裝出來的無 remote 來源
    是合法離線情境,擋它等於把離線使用者鎖在門外。
    """
    import subprocess
    with tempfile.TemporaryDirectory() as src_td, tempfile.TemporaryDirectory() as proj_td:
        src = _mk_vendor_src(src_td)          # 無 remote
        root = Path(proj_td)
        subprocess.run(["git", "-C", str(root), "init"], capture_output=True)
        rc = _run_vendor(src, root)
        check("vendor 無 remote: 不中止(rc0)", rc == 0, f"rc={rc}")
        check("vendor 無 remote: 照常 vendor 出檔案",
              (root / "scripts" / "lumos").exists(), "vendored 檔沒出現")


def t_vendor_allow_stale_overrides_pull_failure():
    """--allow-stale 是逃生門:明示願意用現有來源,pull 失敗照樣繼續。"""
    import subprocess
    with tempfile.TemporaryDirectory() as src_td, tempfile.TemporaryDirectory() as proj_td:
        src = _mk_vendor_src(src_td, with_remote=str(Path(src_td) / "no-such-remote.git"))
        root = Path(proj_td)
        subprocess.run(["git", "-C", str(root), "init"], capture_output=True)
        rc = _run_vendor(src, root, allow_stale=True)
        check("vendor allow_stale: pull 失敗仍繼續(rc0)", rc == 0, f"rc={rc}")
        check("vendor allow_stale: 有 vendor 出檔案",
              (root / "scripts" / "lumos").exists(), "vendored 檔沒出現")


def t_init_existing_resyncs():
    """既有 vault + 非 force 跑 cmd_init → CLAUDE.md 紀律區塊被刷新(early-return 不繞過 reinject)。

    透過 subprocess 跑 `lumos init --name consumer`,消費專案有舊 block 和既有 vault。
    環境變數 LUMOS_HOME 指向 lumos-toolchain 本身(有真實範本)。
    """
    import tempfile, os, subprocess, sys
    # lumos 本身的 repo(有真實 scripts/templates/graph-discipline.md)
    lumos_src = Path(GRAPHCTL).resolve().parent.parent

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        subprocess.run(["git", "init", str(root)], capture_output=True)
        slug = "consumer"

        # 建既有 vault
        kg = root / "docs" / f"{slug}-knowledge"
        for d in ("Systems", "Verification", "Projects", "Issues", "Sessions", "MOC"):
            (kg / d).mkdir(parents=True, exist_ok=True)
        (kg / "MOC" / "index.md").write_text("---\ntype: moc\nstatus: doing\n---\n", encoding="utf-8")

        # 建舊 block CLAUDE.md
        tpl_path = lumos_src / "scripts" / "templates" / "graph-discipline.md"
        if not tpl_path.exists():
            raise _SrcOnly("來源沒有 graph-discipline.md 範本(非來源 repo),這段沒驗到")

        # 故意寫舊 block(body 不同於現版範本)
        START_PREFIX = "<!-- LUMOS:GRAPH-DISCIPLINE:START"
        END = "<!-- LUMOS:GRAPH-DISCIPLINE:END -->"
        OLD_BODY = "舊版 body — 應被 init 刷新"
        old_block = (START_PREFIX + " — 自動注入/更新,勿手改本區塊;"
                     "改範本 scripts/templates/graph-discipline.md -->\n"
                     + OLD_BODY + "\n" + END)
        (root / "CLAUDE.md").write_text("# CLAUDE.md\n\n" + old_block + "\n", encoding="utf-8")

        # 把 lumos 源複製最小必需工具到 consumer(使 _vendor_toolchain 的來源探針通過)
        (root / "scripts").mkdir(exist_ok=True)
        (root / "scripts" / "templates").mkdir(exist_ok=True)
        import shutil
        shutil.copy2(tpl_path, root / "scripts" / "templates" / "graph-discipline.md")

        env = os.environ.copy()
        env["LUMOS_HOME"] = str(lumos_src)
        r = subprocess.run(
            [sys.executable, GRAPHCTL, "init", "--name", slug, "--no-hooks"],
            cwd=str(root), capture_output=True, text=True, env=env
        )

        cm_text = (root / "CLAUDE.md").read_text(encoding="utf-8")
        check("init_existing_resyncs: rc==0", r.returncode == 0,
              f"rc={r.returncode}\n{r.stdout}\n{r.stderr}")
        check("init_existing_resyncs: 舊 body 已被替換",
              OLD_BODY not in cm_text,
              f"舊 body 仍存在;\ncm={cm_text!r}\nstdout={r.stdout!r}\nstderr={r.stderr!r}")
        check("init_existing_resyncs: sentinel block 存在",
              START_PREFIX in cm_text,
              f"sentinel 消失;\ncm={cm_text!r}")


def t_init_existing_no_pull():
    """T3 review I-1/I-2:既有 vault 非 force + with_hooks=True 跑 cmd_init →
    不呼叫 _vendor_toolchain(不 pull、不重裝 hooks),但 CLAUDE.md 紀律區塊有被刷新。

    做法:用 _load_lumos_mod 載入模組後直接替換 _vendor_toolchain 為記錄 stub,
    再以 mock _lumos_src 指向有範本的臨時源,呼叫 mod.cmd_init(...)。
    斷言:stub 未被呼叫;CLAUDE.md 舊 body 已替換。
    """
    import tempfile, os, subprocess, sys

    with tempfile.TemporaryDirectory() as src_td, \
         tempfile.TemporaryDirectory() as proj_td:
        src = Path(src_td)
        root = Path(proj_td)

        # ── 建最小 lumos 源(只需範本 + 探針) ──────────────────────────
        scripts_dir = src / "scripts"
        scripts_dir.mkdir(parents=True)
        (scripts_dir / "install-graph-toolchain.sh").write_text("#!/bin/sh\n", encoding="utf-8")
        tpl_dir = scripts_dir / "templates"
        tpl_dir.mkdir()
        NEW_TPL = "新版知識圖譜紀律(no-pull test):{{KG}}"
        (tpl_dir / "graph-discipline.md").write_text(NEW_TPL, encoding="utf-8")
        (scripts_dir / "hooks").mkdir()

        # ── 建消費專案:既有 vault ──────────────────────────────────────
        subprocess.run(["git", "init", str(root)], capture_output=True)
        slug = "consumer"
        kg = root / "docs" / f"{slug}-knowledge"
        for d in ("Systems", "Verification", "Projects", "Issues", "Sessions", "MOC"):
            (kg / d).mkdir(parents=True, exist_ok=True)
        (kg / "MOC" / "index.md").write_text("---\ntype: moc\nstatus: doing\n---\n", encoding="utf-8")

        # 複製範本到消費專案(供 _reinject 讀取本機已 vendor 範本)
        (root / "scripts" / "templates").mkdir(parents=True, exist_ok=True)
        import shutil
        shutil.copy2(tpl_dir / "graph-discipline.md",
                     root / "scripts" / "templates" / "graph-discipline.md")

        # 建舊 block CLAUDE.md
        mod = _load_lumos_mod("lumos_t3_nopull")
        START_PREFIX = mod._CLAUDE_START_PREFIX
        END = mod._CLAUDE_END
        OLD_BODY = "舊版 body — 應被刷新但不 pull"
        old_block = (START_PREFIX + " — 自動注入/更新,勿手改本區塊;"
                     "改範本 scripts/templates/graph-discipline.md -->\n"
                     + OLD_BODY + "\n" + END)
        (root / "CLAUDE.md").write_text("# CLAUDE.md\n\n" + old_block + "\n", encoding="utf-8")

        # ── monkeypatch:替換 _vendor_toolchain 為記錄 stub ────────────
        vendor_called = []

        def _stub_vendor(s, r, sl, no_pull=False, **kw):   # **kw:吸收後加旗標(如 allow_stale)
            vendor_called.append((s, r, sl, no_pull))
            return 0  # 假裝成功但不執行任何動作

        orig_vendor = mod._vendor_toolchain
        orig_lumos_src = mod._lumos_src
        mod._vendor_toolchain = _stub_vendor
        mod._lumos_src = lambda source=None: src  # 指向有範本的臨時源

        try:
            import os as _os
            orig_cwd = _os.getcwd()
            _os.chdir(str(root))
            rc = mod.cmd_init(name=slug, force=False, with_hooks=True, no_pull=False)
        finally:
            _os.chdir(orig_cwd)
            mod._vendor_toolchain = orig_vendor
            mod._lumos_src = orig_lumos_src

        # ── 斷言 ──────────────────────────────────────────────────────
        check("init_existing_no_pull: rc==0", rc == 0, f"rc={rc}")
        check("init_existing_no_pull: _vendor_toolchain 未被呼叫(不 pull/不重裝 hooks)",
              len(vendor_called) == 0,
              f"_vendor_toolchain 被呼叫了 {len(vendor_called)} 次: {vendor_called}")
        cm_text = (root / "CLAUDE.md").read_text(encoding="utf-8")
        check("init_existing_no_pull: 舊 body 已被替換(CLAUDE.md 有刷新)",
              OLD_BODY not in cm_text,
              f"舊 body 仍存在;\ncm={cm_text!r}")
        check("init_existing_no_pull: sentinel block 存在",
              START_PREFIX in cm_text,
              f"sentinel 消失;\ncm={cm_text!r}")

def t_init_force_uses_existing_vault_slug():
    """Bug repro:lumos init --force 在既有 vault 上,slug 應取「既有 vault 的 slug」,
    不是 repo basename。否則建錯 vault + 把 CLAUDE.md {{KG}} 路徑寫錯。
    現場事故:repo basename=landmarkmember、vault=landmark-knowledge →
    --force 誤建 docs/landmarkmember-knowledge/ + CLAUDE.md 路徑寫成 landmarkmember-knowledge。"""
    import tempfile, os, subprocess, shutil

    with tempfile.TemporaryDirectory() as td, tempfile.TemporaryDirectory() as src_td:
        # repo basename 刻意 != vault slug
        root = Path(td) / "landmarkmember"
        root.mkdir()
        subprocess.run(["git", "init", str(root)], capture_output=True)
        src = Path(src_td)
        (src / "scripts" / "templates").mkdir(parents=True)
        (src / "scripts" / "templates" / "graph-discipline.md").write_text(
            "紀律:{{KG}}", encoding="utf-8")
        (src / "scripts" / "hooks").mkdir()
        # 既有 vault:landmark-knowledge(slug=landmark ≠ basename landmarkmember)
        kg = root / "docs" / "landmark-knowledge"
        for d in ("Systems", "Verification", "Projects", "Issues", "Sessions", "MOC"):
            (kg / d).mkdir(parents=True, exist_ok=True)
        (kg / "MOC" / "index.md").write_text("---\ntype: moc\nstatus: doing\n---\n", encoding="utf-8")
        (root / "scripts" / "templates").mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / "scripts" / "templates" / "graph-discipline.md",
                     root / "scripts" / "templates" / "graph-discipline.md")

        mod = _load_lumos_mod("lumos_initslug")
        captured = []

        def _stub_vendor(s, r, sl, no_pull=False, **kw):   # **kw:吸收後加旗標(如 allow_stale)
            captured.append(sl)
            return 0

        orig_v, orig_s = mod._vendor_toolchain, mod._lumos_src
        mod._vendor_toolchain = _stub_vendor
        mod._lumos_src = lambda source=None: src
        try:
            orig_cwd = os.getcwd()
            os.chdir(str(root))
            rc = mod.cmd_init(name=None, force=True, with_hooks=True, no_pull=True)
        finally:
            os.chdir(orig_cwd)
            mod._vendor_toolchain = orig_v
            mod._lumos_src = orig_s

        check("init_force_slug: rc==0", rc == 0, f"rc={rc}")
        check("init_force_slug: slug 取既有 vault(landmark)非 repo basename(landmarkmember)",
              captured == ["landmark"], f"_vendor_toolchain 收到 slug={captured}(應為 ['landmark'])")
        check("init_force_slug: 沒建錯的 docs/landmarkmember-knowledge/",
              not (root / "docs" / "landmarkmember-knowledge").exists(),
              "誤建了 landmarkmember-knowledge 空 scaffold")
        check("init_force_slug: 既有 landmark-knowledge 仍在",
              (root / "docs" / "landmark-knowledge").exists(), "既有 vault 消失")


# ── Task 4: doctor Check D 紀律區塊漂移守衛 ────────────────────────────────────

def _make_check_d_root(td, tpl_content=None, claude_content=None, slug="demo"):
    """建立最小 repo root 結構供 Check D 測試用。
    vault 在 root/docs/<slug>-knowledge/;doctor 透過 vault.parents 取到 docs → repo_root。
    tpl_content=None → 不建立 scripts/templates/graph-discipline.md。
    claude_content=None → 不建立 CLAUDE.md。
    回傳 (root, vault)。
    """
    root = Path(td)
    vault = root / "docs" / f"{slug}-knowledge"
    for sub in ("Systems", "Verification", "Projects", "MOC"):
        (vault / sub).mkdir(parents=True, exist_ok=True)
    (vault / "MOC" / "idx.md").write_bytes(b"---\ntype: moc\n---\n# idx\n")
    # scripts/templates
    tpl_dir = root / "scripts" / "templates"
    tpl_dir.mkdir(parents=True, exist_ok=True)
    if tpl_content is not None:
        (tpl_dir / "graph-discipline.md").write_text(tpl_content, encoding="utf-8")
    if claude_content is not None:
        (root / "CLAUDE.md").write_bytes(
            claude_content if isinstance(claude_content, bytes)
            else claude_content.encode("utf-8")
        )
    return root, vault


def _make_check_d_block(tpl_content, slug):
    """組出 reinject 會寫入的完整 sentinel block,供 Check D fixture CLAUDE.md 使用。

    START 行引用 _START_TEMPLATE + LUMOS_VERSION 確保與正式 reinject 格式一致。
    T4 reviewer 要求:不得內聯 START 常數字串——版本戳加入後內聯會讓 fixture 與
    真正格式不符,導致 _extract_claude_block_span 判不出 found → 測試隱性 skip。
    """
    import importlib.util
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_file_location(
        "_lumos_for_block", GRAPHCTL,
        loader=SourceFileLoader("_lumos_for_block", GRAPHCTL))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    body = tpl_content.replace("{{KG}}", f"docs/{slug}-knowledge/").strip()
    START = m._START_TEMPLATE.format(version=m.LUMOS_VERSION)
    END = m._CLAUDE_END
    return START + "\n" + body + "\n" + END


def t_claude_block_matches_template():
    """本 repo 的 CLAUDE.md 紀律區塊必須與 resolved 範本完全一致(防復發守衛)。"""
    # 直接用本 repo 跑 doctor —vault <actual-vault>
    actual_vault = Path(GRAPHCTL).resolve().parent.parent / "docs" / "lumos-toolchain-knowledge"
    if not actual_vault.is_dir():
        check("claude_block_matches_template: vault 不存在(skip)", True, "")
        return
    r = subprocess.run(
        [sys.executable, GRAPHCTL, "--vault", str(actual_vault), "doctor", "--ci"],
        capture_output=True, text=True,
    )
    # Check D 應讓本 repo doctor 保持 0 issues(無「不同步」警告)
    check("claude_block_matches_template: 本 repo doctor Check D 淨(0 漂移)",
          "不同步" not in r.stdout,
          f"stdout={r.stdout}")
    check("claude_block_matches_template: 本 repo doctor 整體 0 issues",
          r.returncode == 0,
          f"rc={r.returncode}\nstdout={r.stdout}")


def _repo_root_for_discipline():
    return Path(GRAPHCTL).resolve().parent.parent


# 這兩支是 2026-09-21 代碼審 r1 折入的漂移守衛。範本改成「程式碼為主」時,同一套
# 進場規矩還有三份硬編副本(SessionStart hook 的提醒、skill 索引、skill 進場頁)沒跟著改,
# 一個 session 會同時收到兩套互斥的「第一步」。機制同步只改最相關那份、漏掉散落副本是
# 本 repo 反覆踩過的形狀,所以這裡用機械守衛釘住,不靠紀律。
# 2026-09-21 代碼審 r2 折入:第一版只盯三個檔、只比對「第一個工具呼叫」這一種措辭,
# 結果漏掉 AGENTS.md 自己在區塊外寫的「圖譜先行」「圖譜是唯一真相來源」與架構圖的標籤
# ——換個說法就繞過去了。改成「入口檔 × 舊定位說法」的白名單掃描,措辭列表跟著檔一起長。
_ENTRY_POINT_FILES = (
    "scripts/hooks/claude/lumos-entry-hook.py",
    "skills/lumos-project-notes/commands/INDEX.md",
    "skills/lumos-project-notes/commands/01-進場查脈絡.md",
    "AGENTS.md",
    "CLAUDE.md",
    "ARCHITECTURE.md",
    "README.md",
    # r3 折入:這篇的流程圖被改成新定位,但它自己的 FLOW 摘要行(lumos search / context --brief
    # 端出去的就是這段)還在講舊順序——同一篇筆記內部新舊打架,而計劃筆記卻宣稱守衛釘住了它。
    "docs/lumos-toolchain-knowledge/Systems/開發工作流總覽.md",
    # 2026-09-21 第三次漏網:README 連出去的對外文件也是入口,讀者照樣會照它做
    "ONBOARDING.md",
    "docs/心智模型.md",
)

# 舊定位的說法。這幾句只要出現在「會被當成指令讀」的入口檔就是矛盾;
# 歷史筆記、卷證、實驗紀錄照樣可以寫,不在掃描範圍內。
# r3 折入:第二版只列三句,但「先查圖譜」「第一步敲 lumos」這兩種更口語的說法沒收進來,
# 已經在掃描名單裡的檔案照樣漏網。措辭清單現在管的是「宣告順序」的說法,不是「圖譜」這個詞本身
# ——描述工具用途可以提圖譜,宣告「先查圖譜」就是舊定位。
# ★這是第二次靠「把清單加長」收斂。再漏第三次不要再加字串,改成結構保證:
#   把定位那句話做成單一來源、像紀律區塊一樣注入這幾個檔,讓它不可能各寫各的。
#   REVISIT:2026-11-21 看這半年有沒有第三次漏網,有就改形狀。★
_OLD_POSITION_PHRASES = ("第一個工具呼叫", "圖譜先行", "唯一真相來源",
                         "先查圖譜", "先查筆記", "第一步敲 lumos")


def t_entry_points_agree_with_code_first():
    """範本說「先讀程式碼」時,其他進場入口不准還在說「第一個工具呼叫是 lumos」。

    翻紅釘:把三個檔任一個改回「第一個工具呼叫…不是 grep」的舊句式 → 這條紅。
    """
    root = _repo_root_for_discipline()
    tpl = (root / "scripts" / "templates" / "graph-discipline.md")
    if not tpl.is_file():
        check("entry_points_agree: 範本不存在(skip)", True, "")
        return
    body = tpl.read_text(encoding="utf-8")
    # ★不准靜默 skip★(2026-09-21 外家審計):原本寫成「範本不含『先讀程式碼』就跳過」,
    # 把那句改成同義詞(例如「先看原始碼」)整支守衛就不跑了,而且不會有人知道——
    # 這是 fail-open。定位真的要改回去,是改這裡的斷言、留下痕跡,不是讓守衛自己消失。
    # ★看的是「〈怎麼用〉那節的第 1 個編號項」,不是整檔搜字★(2026-09-21 架構對齊席):
    # 原本寫成 `"先讀程式碼" in body`,把第 1 步改掉再補一行 HTML 註解寫上那四個字就過關。
    # 改成解析節區 + 只認 `1. ` 開頭的清單項:註解行不會以 `1. ` 開頭,貼字騙不過。
    step1 = None
    try:
        sec = body[body.index("### 怎麼用"):body.index("### 寫筆記時")]
        for ln in sec.split("\n"):
            if ln.startswith("1. "):
                step1 = ln
                break
    except ValueError:
        pass
    check("entry_points_agree: 範本〈怎麼用〉第 1 步仍是先讀程式碼",
          step1 is not None and "先讀程式碼" in step1,
          f"第 1 步現在是 {step1!r}。定位若真要改,連同這支守衛與 _OLD_POSITION_PHRASES 一起改,"
          "不要靠改措辭或補註解讓守衛靜音")
    for rel in _ENTRY_POINT_FILES:
        f = root / rel
        if not f.is_file():
            check(f"entry_points_agree: {rel} 不存在", False, "進場入口檔被搬走或改名,守衛要跟著更新")
            continue
        txt = f.read_text(encoding="utf-8")
        hit = [w for w in _OLD_POSITION_PHRASES if w in txt]
        check(f"entry_points_agree: {rel} 沒有殘留舊定位說法",
              not hit,
              f"{rel} 還留著 {hit},跟範本的「程式碼為主、圖譜補脈絡」互斥")


def t_template_keeps_absence_claim_guard():
    """「查 0 筆不等於沒有、宣稱不存在前先驗證」這道守衛不得隨改版被整段刪掉。

    它管的是任何 AI 說「沒人做過 / 不存在」之前要不要先驗證,跟圖譜先不先行無關;
    2026-09-21 改定位時被整段刪掉、九個消費專案會跟著失去這道保護,由代碼審接住。
    翻紅釘:把範本裡那段拿掉 → 這條紅。
    """
    root = _repo_root_for_discipline()
    targets = ["scripts/templates/graph-discipline.md", "CLAUDE.md", "AGENTS.md"]
    for rel in targets:
        f = root / rel
        if not f.is_file():
            check(f"absence_guard: {rel} 不存在(skip)", True, "")
            continue
        txt = f.read_text(encoding="utf-8")
        check(f"absence_guard: {rel} 留著「換同義詞再查」",
              "換三次" in txt, f"{rel} 少了「0 筆先換同義詞、換三次才問人」")
        check(f"absence_guard: {rel} 留著「宣稱不存在要先派乾淨 agent 驗」",
              "乾淨 agent" in txt, f"{rel} 少了「說沒有之前先派一個乾淨 agent 對一次」")
        # r2 折入:第一版只釘原段落四點裡的兩點,第三點(單篇筆記內部新舊打架要去 code 裁)
        # 被刪掉也不會紅。守衛的覆蓋範圍要跟它宣稱保護的段落對齊。
        check(f"absence_guard: {rel} 留著「同一篇筆記內部也會新舊打架」",
              "新舊打架" in txt, f"{rel} 少了「同一篇筆記內部新舊矛盾要去程式碼裁」")


# 逐字內嵌範本〈寫筆記時〉那一段的檔。允許複製,但必須一字不差——
# 2026-09-21 代碼審 r1 折入:第一版守衛只查「WHY:/RULE:/退場條件/以程式碼為準」這幾個 token
# 在檔裡出現過沒有,審查席把整段真內容換成一行含這些字的裝飾註解,九條斷言照樣全綠;
# 同一輪還發現兩份手打複本當下就已經全形/半形括號分岔。改成整段逐字比對,兩種都擋得住。
_NOTE_CONVENTION_FILES = (
    "skills/lumos-project-notes/SKILL.md",
    "skills/lumos-project-notes/commands/03-寫回圖譜.md",
    # 2026-10-01 筆記格子第 0 步:reference.md 原本有兩張舊的前綴表(含 WHY/RULE 的舊寫法範例),改成指回範本
    "skills/lumos-project-notes/reference.md",
)


def _note_convention_block(root):
    """從紀律範本抽出〈寫筆記時〉整節(到〈鐵則〉之前),這是分類規則的唯一來源。"""
    tpl = root / "scripts" / "templates" / "graph-discipline.md"
    if not tpl.is_file():
        return None
    body = tpl.read_text(encoding="utf-8")
    try:
        s = body.index("### 寫筆記時")
        e = body.index("### 鐵則", s)
    except ValueError:
        return None
    return body[s:e].strip()


def t_note_convention_single_source():
    """分類規則只准有一份定義:在紀律範本裡。skill 只放指路,不放複本。

    出身(2026-09-21 三次被繞):先是只查 token 存在(整段換成裝飾註解照樣綠),
    改成整段逐字比對後,又被「複本前面插一段唱反調的快速版」和「未閉合 HTML 註解裡放正確副本」
    各繞一次。第三次不再補條件,改形狀:沒有複本就沒有這三種洞,
    判準也從「某段文字必須出現」(肯定式,可以靠貼字騙過)換成「不准有第二份定義」(否定式)。
    ★誠實界線★:這支擋的是「兩份定義各自演化」,擋不住有人在 skill 裡寫一段跟範本矛盾的散文——
    那是內容審查的事,機械判不出來,不要宣稱它擋得住。
    翻紅釘:把範本那張表複製回 SKILL.md → 這條紅。
    """
    root = _repo_root_for_discipline()
    block = _note_convention_block(root)
    if block is None:
        check("note_single_source: 範本或那一節不存在", False, "分類規則的唯一來源不見了")
        return
    for w in ("WHY:", "RULE:", "PITFALL:", "FACT:", "[retire:", "[since:", "以程式碼為準"):
        check(f"note_single_source: 範本那一節還留著「{w}」", w in block,
              f"範本的〈寫筆記時〉少了 {w},分類規則被改動或刪掉了")
    # 表格列的樣子:`| \`WHY:\` |` —— 出現在 skill 裡就代表那裡又長出第二份定義
    row = "| `WHY:` |"
    for rel in _NOTE_CONVENTION_FILES:
        f = root / rel
        if not f.is_file():
            check(f"note_single_source: {rel} 不存在", False, "指路頁被搬走,守衛要跟著更新")
            continue
        txt = f.read_text(encoding="utf-8")
        check(f"note_single_source: {rel} 沒有第二份分類定義",
              row not in txt,
              f"{rel} 又出現分類表了;規則只放紀律範本一份,這裡只留指路")
        check(f"note_single_source: {rel} 有指回範本的那一句",
              "唯一來源是紀律範本" in txt,
              f"{rel} 要明寫規則以 scripts/templates/graph-discipline.md 為準")


def t_doctor_reports_drift():
    """CLAUDE.md block body 與範本不一致 → Check D 報漂移(issue≥1)。"""
    import tempfile
    TPL = "知識圖譜路徑:{{KG}}\n\n這是圖譜紀律說明。"
    SLUG = "myproj"
    block = _make_check_d_block(TPL, SLUG)
    # 人為把 CLAUDE.md 的 block body 改一行
    tampered_block = block.replace("這是圖譜紀律說明。", "這是被人改過的說明。")
    claude_content = "# CLAUDE.md\n\n前言\n\n" + tampered_block + "\n\n後記\n"
    with tempfile.TemporaryDirectory() as td:
        root, vault = _make_check_d_root(td, tpl_content=TPL,
                                          claude_content=claude_content, slug=SLUG)
        r = subprocess.run(
            [sys.executable, GRAPHCTL, "--vault", str(vault), "doctor", "--ci"],
            capture_output=True, text=True,
        )
        check("doctor_reports_drift: 輸出含 [D]",
              "[D]" in r.stdout,
              f"stdout={r.stdout}")
        check("doctor_reports_drift: 輸出含不同步訊息",
              "不同步" in r.stdout,
              f"stdout={r.stdout}")
        check("doctor_reports_drift: --ci 非零 exit",
              r.returncode != 0,
              f"rc={r.returncode}\nstdout={r.stdout}")


def t_doctor_skip_no_template():
    """範本檔不存在 → Check D skip,不誤報、不計 issue。"""
    import tempfile
    SLUG = "myproj"
    TPL = "知識圖譜:{{KG}}"
    block = _make_check_d_block(TPL, SLUG)
    # CLAUDE.md 有正常 sentinel
    claude_content = "# CLAUDE.md\n\n" + block + "\n"
    with tempfile.TemporaryDirectory() as td:
        # tpl_content=None → 不建立範本
        root, vault = _make_check_d_root(td, tpl_content=None,
                                          claude_content=claude_content, slug=SLUG)
        r = subprocess.run(
            [sys.executable, GRAPHCTL, "--vault", str(vault), "doctor", "--ci"],
            capture_output=True, text=True,
        )
        check("doctor_skip_no_template: 無 [D] 不同步 issue",
              "不同步" not in r.stdout,
              f"stdout={r.stdout}")
        check("doctor_skip_no_template: doctor 整體 0 issues(無範本不誤報)",
              r.returncode == 0,
              f"rc={r.returncode}\nstdout={r.stdout}")


def t_doctor_broken_reports():
    """CLAUDE.md 只 START 無 END(broken)→ Check D 報漂移、不 crash。"""
    import tempfile
    TPL = "知識圖譜:{{KG}}"
    SLUG = "myproj"
    START = ("<!-- LUMOS:GRAPH-DISCIPLINE:START"
             " — 自動注入/更新,勿手改本區塊;改範本 scripts/templates/graph-discipline.md -->")
    # 只有 START 無 END(broken)
    broken_content = "# CLAUDE.md\n\n前言\n\n" + START + "\n只有 START 沒 END\n"
    with tempfile.TemporaryDirectory() as td:
        root, vault = _make_check_d_root(td, tpl_content=TPL,
                                          claude_content=broken_content, slug=SLUG)
        r = subprocess.run(
            [sys.executable, GRAPHCTL, "--vault", str(vault), "doctor", "--ci"],
            capture_output=True, text=True,
        )
        check("doctor_broken_reports: 不 crash(無 exception)",
              r.returncode in (0, 1),
              f"rc={r.returncode}\nstderr={r.stderr}")
        check("doctor_broken_reports: 輸出含 [D]",
              "[D]" in r.stdout,
              f"stdout={r.stdout}")
        check("doctor_broken_reports: 報不同步或損壞訊息",
              "不同步" in r.stdout or "broken" in r.stdout or "損壞" in r.stdout or "sentinel 損壞" in r.stdout,
              f"stdout={r.stdout}")
        check("doctor_broken_reports: --ci 非零 exit",
              r.returncode != 0,
              f"rc={r.returncode}\nstdout={r.stdout}")


# ── Task 5: LUMOS_VERSION + 版本戳 + nudge ───────────────────────────────────


def t_version_stamped_in_sentinel():
    """reinject 後 CLAUDE.md 的 START 行必須含 LUMOS_VERSION(如 v1.0)。"""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_file_location(
        "lumos_mod", GRAPHCTL, loader=SourceFileLoader("lumos_mod", GRAPHCTL))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)

    version = m.LUMOS_VERSION  # 必須存在、格式 vX.Y
    check("version_stamped: LUMOS_VERSION 常數存在且格式 vX.Y",
          bool(__import__("re").fullmatch(r"v\d+\.\d+", version)),
          f"got {version!r}")

    # 建立臨時 root + 範本,跑 reinject,確認 START 行含版本
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        tpl_dir = root / "scripts" / "templates"
        tpl_dir.mkdir(parents=True)
        (tpl_dir / "graph-discipline.md").write_text(
            "{{KG}} 紀律區塊測試", encoding="utf-8")
        ri = m._reinject_claude_block(root, "myproj")
        check("version_stamped: reinject created",
              ri.status == "created", f"status={ri.status}")
        cm_text = (root / "CLAUDE.md").read_text(encoding="utf-8")
        # START 行應含版本字串
        start_line = [l for l in cm_text.splitlines() if m._CLAUDE_START_PREFIX in l]
        check("version_stamped: START 行存在",
              len(start_line) == 1, f"lines={start_line}")
        if start_line:
            check(f"version_stamped: START 行含 {version}",
                  version in start_line[0], f"start_line={start_line[0]!r}")


def t_version_stamp_on_updated_path():
    """存量戶缺口修補(2026-07-07 Landmark 真機發現):updated 路徑原本只換 body、
    START 行原樣保留 → 所有既有安裝戶永遠拿不到版本戳。修後:found 路徑同步刷新
    START 行(sentinel 外仍逐字保留);body 同+START 同 → 仍 unchanged(冪等)。"""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_file_location(
        "lumos_mod_su", GRAPHCTL, loader=SourceFileLoader("lumos_mod_su", GRAPHCTL))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    version = m.LUMOS_VERSION

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        tpl_dir = root / "scripts" / "templates"
        tpl_dir.mkdir(parents=True)
        TPL = "{{KG}} 紀律內容"
        (tpl_dir / "graph-discipline.md").write_text(TPL, encoding="utf-8")
        body = TPL.replace("{{KG}}", "docs/myproj-knowledge/").strip("\n")
        # 造存量戶:舊式無版本戳 START + body 已同步 + sentinel 外有使用者內容
        OLD_START = m._CLAUDE_START_PREFIX + " — 自動注入/更新,勿手改本區塊;改範本 scripts/templates/graph-discipline.md -->"
        PREFIX = "# CLAUDE.md\n\n使用者前綴\n\n"
        SUFFIX = "\n\n使用者後綴\n"
        cm = root / "CLAUDE.md"
        cm.write_text(PREFIX + OLD_START + "\n" + body + "\n" + m._CLAUDE_END + SUFFIX,
                      encoding="utf-8")

        # body 相同、僅 START 無戳 → 應 updated(刷 START),非 unchanged
        ri = m._reinject_claude_block(root, "myproj")
        check("stamp_on_updated: body 同但 START 無戳 → updated",
              ri.status == "updated", f"status={ri.status}")
        t = cm.read_text(encoding="utf-8")
        sl = [l for l in t.splitlines() if m._CLAUDE_START_PREFIX in l]
        check("stamp_on_updated: START 行已帶版本戳",
              len(sl) == 1 and version in sl[0], f"start_lines={sl}")
        check("stamp_on_updated: sentinel 外前綴 byte-equal",
              t.startswith(PREFIX), f"head={t[:40]!r}")
        check("stamp_on_updated: sentinel 外後綴 byte-equal",
              t.endswith(SUFFIX), f"tail={t[-20:]!r}")
        check("stamp_on_updated: body 未變",
              ("\n" + body + "\n") in t, "body 被動到")

        # 再跑一次 → START 已 canonical + body 同 → unchanged(冪等)
        ri2 = m._reinject_claude_block(root, "myproj")
        check("stamp_on_updated: 二跑 unchanged(冪等)",
              ri2.status == "unchanged", f"status={ri2.status}")


def t_version_parse_tolerant():
    """_parse_sentinel_version:START 行無版本欄位 → 回 None、不 crash。"""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_file_location(
        "lumos_mod2", GRAPHCTL, loader=SourceFileLoader("lumos_mod2", GRAPHCTL))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)

    # 無版本的 START 行
    old_start = "<!-- LUMOS:GRAPH-DISCIPLINE:START — 自動注入/更新,勿手改 -->"
    text_no_ver = old_start + "\nbody\n" + "<!-- LUMOS:GRAPH-DISCIPLINE:END -->"
    result = m._parse_sentinel_version(text_no_ver)
    check("version_parse_tolerant: 無版本欄位 → None",
          result is None, f"got {result!r}")

    # 有版本的 START 行
    ver_start = "<!-- LUMOS:GRAPH-DISCIPLINE:START v1.0 — 自動注入/更新,勿手改 -->"
    text_with_ver = ver_start + "\nbody\n" + "<!-- LUMOS:GRAPH-DISCIPLINE:END -->"
    result2 = m._parse_sentinel_version(text_with_ver)
    check("version_parse_tolerant: 有版本欄位 → 取到 v1.0",
          result2 == "v1.0", f"got {result2!r}")

    # 完全空字串不 crash
    result3 = m._parse_sentinel_version("")
    check("version_parse_tolerant: 空字串 → None 不 crash",
          result3 is None, f"got {result3!r}")


def t_version_bump_not_trigger_guard():
    """START 行帶舊版本(v0.9),body == 範本 → Check D 淨(0 漂移)。
    關鍵:版本戳在 START 行(body 外),bump 不觸發內容守衛。"""
    import tempfile
    TPL = "知識圖譜路徑:{{KG}}\n\n這是圖譜紀律說明。"
    SLUG = "myproj"
    body = TPL.replace("{{KG}}", f"docs/{SLUG}-knowledge/").strip()
    # START 行帶「舊版本」v0.9,但 body 完全符合範本
    old_version_start = ("<!-- LUMOS:GRAPH-DISCIPLINE:START v0.9"
                         " — 自動注入/更新,勿手改本區塊;改範本 scripts/templates/graph-discipline.md -->")
    END = "<!-- LUMOS:GRAPH-DISCIPLINE:END -->"
    block_old_version = old_version_start + "\n" + body + "\n" + END
    claude_content = "# CLAUDE.md\n\n前言\n\n" + block_old_version + "\n\n後記\n"
    with tempfile.TemporaryDirectory() as td:
        root, vault = _make_check_d_root(td, tpl_content=TPL,
                                          claude_content=claude_content, slug=SLUG)
        r = subprocess.run(
            [sys.executable, GRAPHCTL, "--vault", str(vault), "doctor", "--ci"],
            capture_output=True, text=True,
        )
        check("version_bump_not_trigger_guard: 版本舊但 body 符合 → 無不同步警告",
              "不同步" not in r.stdout,
              f"stdout={r.stdout}")
        check("version_bump_not_trigger_guard: doctor 整體 0 issues(版本不觸發內容守衛)",
              r.returncode == 0,
              f"rc={r.returncode}\nstdout={r.stdout}")


def t_version_nudge_when_behind():
    """fixture CLAUDE v0.9、來源 clone LUMOS_VERSION=v1.0 → nudge 回提示字串。"""
    import importlib.util, os
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_file_location(
        "lumos_nudge", GRAPHCTL, loader=SourceFileLoader("lumos_nudge", GRAPHCTL))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)

    with tempfile.TemporaryDirectory() as td:
        # 建造臨時「來源 clone」:只需含 scripts/lumos 且其中有 LUMOS_VERSION = "v1.0"
        src_dir = Path(td) / "fake_src"
        (src_dir / "scripts").mkdir(parents=True)
        fake_lumos = src_dir / "scripts" / "lumos"
        fake_lumos.write_text('LUMOS_VERSION = "v1.0"\n', encoding="utf-8")

        # 建造 CLAUDE.md 含 v0.9 的 START 行
        ver_start = ("<!-- LUMOS:GRAPH-DISCIPLINE:START v0.9"
                     " — 自動注入/更新,勿手改 -->")
        END = "<!-- LUMOS:GRAPH-DISCIPLINE:END -->"
        claude_text = ver_start + "\nbody content\n" + END
        root = Path(td) / "consumer"
        root.mkdir()
        (root / "CLAUDE.md").write_text(claude_text, encoding="utf-8")

        # 用 LUMOS_HOME 指向臨時來源
        orig_home = os.environ.get("LUMOS_HOME")
        os.environ["LUMOS_HOME"] = str(src_dir)
        try:
            nudge = m._version_nudge(root)
        finally:
            if orig_home is None:
                os.environ.pop("LUMOS_HOME", None)
            else:
                os.environ["LUMOS_HOME"] = orig_home

        check("version_nudge_when_behind: 回提示字串(非 None)",
              nudge is not None, f"got {nudge!r}")
        if nudge is not None:
            check("version_nudge_when_behind: 提示含 v0.9 或 v1.0",
                  "v0.9" in nudge or "v1.0" in nudge, f"nudge={nudge!r}")
            check("version_nudge_when_behind: 提示含 update 相關字眼",
                  "update" in nudge or "lumos" in nudge.lower(),
                  f"nudge={nudge!r}")


def t_nudge_skip_when_no_source():
    """_lumos_src() 指向不存在路徑 → _version_nudge 回 None、不 crash。"""
    import importlib.util, os
    from importlib.machinery import SourceFileLoader
    spec = importlib.util.spec_from_file_location(
        "lumos_ns", GRAPHCTL, loader=SourceFileLoader("lumos_ns", GRAPHCTL))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)

    with tempfile.TemporaryDirectory() as td:
        # CLAUDE.md 含 v0.9
        ver_start = ("<!-- LUMOS:GRAPH-DISCIPLINE:START v0.9"
                     " — 自動注入/更新,勿手改 -->")
        END = "<!-- LUMOS:GRAPH-DISCIPLINE:END -->"
        root = Path(td) / "consumer"
        root.mkdir()
        (root / "CLAUDE.md").write_text(
            ver_start + "\nbody\n" + END, encoding="utf-8")

        # 指向不存在的來源
        nonexistent = str(Path(td) / "does_not_exist")
        orig_home = os.environ.get("LUMOS_HOME")
        os.environ["LUMOS_HOME"] = nonexistent
        try:
            nudge = m._version_nudge(root)
        finally:
            if orig_home is None:
                os.environ.pop("LUMOS_HOME", None)
            else:
                os.environ["LUMOS_HOME"] = orig_home

        check("nudge_skip_when_no_source: 來源不存在 → None 不 crash",
              nudge is None, f"got {nudge!r}")


def _mk_cochange_repo():
    """合成 git 歷史(cochange 測試用):
    A.md+B.md 共改 4 次、A.md 單改 1 次 → conf(A⇒B)=0.8, conf(B⇒A)=1.0, support=4
    F.md+G.md 共改 2 次 → support 2(低於 min_support=3,--all 才見)
    H.md+I.md 共改 1 次 → support 1(硬底線外,連 --all 也不見)
    中文甲.md+中文乙.md 共改 3 次 → conf 1.0(quotePath 測試)
    一個 >20 檔大 commit(含 C.md/D.md) → 整批排除
    根層 package-lock.json+E.md 共改 3 次 → lockfile 被預設排除清單濾掉
    """
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix="gctl-cc-"))
    def g(*a):
        sp.run(["git", "-C", str(root), *a], capture_output=True, text=True)
    g("init", "-q"); g("config", "user.email", "t@t.t"); g("config", "user.name", "t")
    def commit(files, msg):
        for f, content in files.items():
            p = root / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
        g("add", "-A"); g("commit", "-qm", msg)
    for i in range(4):
        commit({"A.md": f"a{i}", "B.md": f"b{i}"}, f"ab{i}")
    commit({"A.md": "a-solo"}, "a-solo")
    for i in range(2):
        commit({"F.md": f"f{i}", "G.md": f"g{i}"}, f"fg{i}")
    commit({"H.md": "h", "I.md": "i"}, "hi")
    for i in range(3):
        commit({"中文甲.md": f"x{i}", "中文乙.md": f"y{i}"}, f"cn{i}")
    bulk = {f"bulk/f{i}.txt": str(i) for i in range(21)}
    bulk.update({"C.md": "c", "D.md": "d"})
    commit(bulk, "bulk")
    # 恰好 20 檔(=max_changeset 邊界,應納入):J/K + 18 filler × 3 次(殺 mutation M3:> 變 >= 會漏)
    for i in range(3):
        b20 = {f"b20/f{j}.txt": f"{i}-{j}" for j in range(18)}
        b20.update({"J.md": f"j{i}", "K.md": f"k{i}"})
        commit(b20, f"b20-{i}")
    for i in range(3):
        commit({"package-lock.json": f"l{i}", "E.md": f"e{i}"}, f"lock{i}")
    return root


def t_cochange():
    import subprocess as sp, json
    root = _mk_cochange_repo()
    def lum(*a, cwd=None):
        return sp.run([sys.executable, GRAPHCTL, *a],
                      capture_output=True, text=True, cwd=cwd or root)
    def jload(r):
        return json.loads(r.stdout.strip().splitlines()[-1])

    # ── rules:預設套門檻 ──
    r = lum("cochange", "rules", "--json")
    check("cochange rules rc0", r.returncode == 0, r.stderr)
    data = jload(r)
    pairs = {(x["lhs"], x["rhs"]): x for x in data["rules"]}
    check("cochange B⇒A conf 1.0", pairs.get(("B.md", "A.md"), {}).get("confidence") == 1.0, str(sorted(pairs)))
    check("cochange A⇒B conf 0.8(=門檻,含)", pairs.get(("A.md", "B.md"), {}).get("confidence") == 0.8, str(sorted(pairs)))
    flat = [k for p in pairs for k in p]
    check("cochange 大commit排除(C/D 無規則)", not any(k in ("C.md", "D.md") for k in flat), str(sorted(pairs)))
    check("cochange 恰好20檔納入(J⇒K 邊界,殺 M3)", pairs.get(("J.md", "K.md"), {}).get("support") == 3, str(sorted(pairs)))
    check("cochange 根層 lockfile 排除(**/ 雙試)", not any("package-lock" in k for k in flat), str(sorted(pairs)))
    check("cochange support=2 預設不出現(F/G)", ("F.md", "G.md") not in pairs, str(sorted(pairs)))
    check("cochange 中文檔名 key 非 octal 逃逸", ("中文甲.md", "中文乙.md") in pairs, str(sorted(pairs)))
    check("cochange rules commits/files 為 int", isinstance(data["commits"], int) and isinstance(data["files"], int), str(data))

    # ── rules --all:解除 conf 門檻、support 硬底線 2 ──
    r = lum("cochange", "rules", "--all", "--json")
    pairs_all = {(x["lhs"], x["rhs"]): x for x in jload(r)["rules"]}
    check("cochange --all 含 support=2(F/G)", ("F.md", "G.md") in pairs_all, str(sorted(pairs_all)))
    check("cochange --all 不含 support=1(H/I 硬底線)", ("H.md", "I.md") not in pairs_all, str(sorted(pairs_all)))
    check("cochange --all 是預設超集", set(pairs).issubset(set(pairs_all)), "")

    # ── check --staged:A 改了漏 B → 警告(stdout) ──
    (root / "A.md").write_text("staged-change", encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "A.md"], capture_output=True)
    r = lum("cochange", "check", "--staged", "--json")
    check("cochange check rc0", r.returncode == 0, r.stderr)
    w = jload(r)["warnings"]
    check("cochange staged 漏改警告", any(x["changed"] == "A.md" and x["missing"] == "B.md" for x in w), str(w))
    check("cochange checked 為 int", isinstance(jload(r)["checked"], int), "")
    r = lum("cochange", "check", "--staged")
    check("cochange 警告在 stdout", "B.md" in r.stdout and r.returncode == 0, f"out={r.stdout!r} err={r.stderr!r}")

    # 夥伴同在 staged → 不警告
    (root / "B.md").write_text("staged-too", encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "B.md"], capture_output=True)
    w = jload(lum("cochange", "check", "--staged", "--json"))["warnings"]
    check("cochange 夥伴同 staged 不警告", not any(x["missing"] == "B.md" for x in w), str(w))
    sp.run(["git", "-C", str(root), "reset", "-q", "B.md"], capture_output=True)
    sp.run(["git", "-C", str(root), "checkout", "-q", "--", "B.md"], capture_output=True)

    # ── --diff 模式:挖掘母體=range 左端(被查 commit 不自我豁免) ──
    sp.run(["git", "-C", str(root), "commit", "-qm", "a-only"], capture_output=True)  # 把 staged A.md 提交
    r = lum("cochange", "check", "--diff", "HEAD~1..HEAD", "--json")
    check("cochange --diff rc0", r.returncode == 0, r.stderr)
    w = jload(r)["warnings"]
    check("cochange --diff 漏改警告(母體到 range 左端)", any(x["changed"] == "A.md" and x["missing"] == "B.md" for x in w), str(w))

    # --staged/--diff 皆缺 → rc2;同給 → --diff 優先
    r = lum("cochange", "check")
    # 2026-10-15 起皆缺照 --staged(跟 home check、note-shape 一致;筆記指令健檢與規格閘小修 代碼審 r1 架2)
    check("cochange check 皆缺 → 照 --staged、講用了預設", r.returncode != 2 and "照 --staged" in r.stderr, str(r.returncode) + r.stderr[-200:])
    r = lum("cochange", "check", "--staged", "--diff", "HEAD~1..HEAD", "--json")
    check("cochange 同給 --diff 優先(staged 空仍有警告)", any(x["changed"] == "A.md" for x in jload(r)["warnings"]), r.stdout)

    # ── 殭屍規則:右側檔已刪 → check 不警告;rules 仍列(觀察用) ──
    sp.run(["git", "-C", str(root), "rm", "-q", "B.md"], capture_output=True)
    sp.run(["git", "-C", str(root), "commit", "-qm", "rm-b"], capture_output=True)
    (root / "A.md").write_text("after-rm", encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "A.md"], capture_output=True)
    w = jload(lum("cochange", "check", "--staged", "--json"))["warnings"]
    check("cochange 右側已刪不警告(check 層)", not any(x["missing"] == "B.md" for x in w), str(w))
    sp.run(["git", "-C", str(root), "reset", "-q", "A.md"], capture_output=True)
    sp.run(["git", "-C", str(root), "checkout", "-q", "--", "A.md"], capture_output=True)

    # ── config:覆寫生效、exclude 合併、min_support=1 視為 2、壞 JSON fail-open ──
    (root / ".lumos").mkdir(exist_ok=True)
    (root / ".lumos" / "cochange.json").write_text('{"min_confidence": 0.99}', encoding="utf-8")
    pairs99 = {(x["lhs"], x["rhs"]) for x in jload(lum("cochange", "rules", "--json"))["rules"]}
    check("cochange config 覆寫 conf 0.99(0.8 對消失、1.0 對留)", ("A.md", "B.md") not in pairs99 and ("中文甲.md", "中文乙.md") in pairs99, str(sorted(pairs99)))
    (root / ".lumos" / "cochange.json").write_text('{"exclude": ["中文*.md"]}', encoding="utf-8")
    pairs_ex = {(x["lhs"], x["rhs"]) for x in jload(lum("cochange", "rules", "--json"))["rules"]}
    check("cochange 自訂 exclude 與預設合併", ("中文甲.md", "中文乙.md") not in pairs_ex and not any("package-lock" in k for p in pairs_ex for k in p), str(sorted(pairs_ex)))
    (root / ".lumos" / "cochange.json").write_text('{"min_support": 1}', encoding="utf-8")
    r = lum("cochange", "rules", "--json")
    check("cochange min_support=1 視為 2 並提示(stdout)", "視為 2" in r.stdout and r.returncode == 0, r.stdout[:200])
    (root / ".lumos" / "cochange.json").write_text('{broken', encoding="utf-8")
    r = lum("cochange", "rules", "--json")
    check("cochange 壞 JSON fail-open rc0+提示(stdout)", r.returncode == 0 and "解析失敗" in r.stdout, f"rc={r.returncode} out={r.stdout[:200]}")
    (root / ".lumos" / "cochange.json").unlink()

    # ── rc:zero-commit rc0、非 git rc2 ──
    import subprocess as sp2
    empty = Path(tempfile.mkdtemp(prefix="gctl-cc0-"))
    sp2.run(["git", "-C", str(empty), "init", "-q"], capture_output=True)
    r = lum("cochange", "rules", "--json", cwd=empty)
    check("cochange zero-commit rules rc0 空集", r.returncode == 0 and jload(r)["rules"] == [], f"rc={r.returncode}")
    (empty / "x.md").write_text("x", encoding="utf-8")
    sp2.run(["git", "-C", str(empty), "add", "x.md"], capture_output=True)
    r = lum("cochange", "check", "--staged", "--json", cwd=empty)
    check("cochange zero-commit check rc0", r.returncode == 0 and jload(r)["warnings"] == [], f"rc={r.returncode} out={r.stdout[:120]}")
    nogit = Path(tempfile.mkdtemp(prefix="gctl-ccng-"))
    r = lum("cochange", "rules", "--repo", str(nogit), cwd=nogit)
    check("cochange 非 git rc2", r.returncode == 2, str(r.returncode))

    # config 型別守衛(code-loop r1:非數值 fail-open 不 traceback)
    (root / ".lumos" / "cochange.json").write_text('{"min_confidence": "0.9", "max_changeset": "20"}', encoding="utf-8")
    r = lum("cochange", "rules", "--json")
    check("cochange 非數值門檻 fail-open rc0+提示", r.returncode == 0 and "非數值" in r.stdout, f"rc={r.returncode} out={r.stdout[:200]} err={r.stderr[:200]}")
    (root / ".lumos" / "cochange.json").unlink()

    # 清理 tempdir(code-loop r1:洩漏修復)
    import shutil
    for d in (root, empty, nogit):
        shutil.rmtree(d, ignore_errors=True)


def _mk_delguard_repo():
    """delguard Task 3 fixture:staged 刪除 Login.kt 兩呼叫,
    refreshPaywayCredentials 全域消失(僅 Login.kt/vault 提過)、helperStillUsed 在 Other.kt 仍活。"""
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix="gctl-delg-"))
    sp.run(["git", "-C", str(root), "init", "-q"], capture_output=True)
    sp.run(["git", "-C", str(root), "config", "user.email", "t@t.t"], capture_output=True)
    sp.run(["git", "-C", str(root), "config", "user.name", "t"], capture_output=True)
    gr = root / "docs" / "kg-knowledge"
    for sub in ("Systems", "Projects", "Verification", "Issues", "MOC"):
        (gr / sub).mkdir(parents=True)
    (root / "app").mkdir()
    (root / "app" / "Login.kt").write_text(
        "fun login() {\n    refreshPaywayCredentials()\n    helperStillUsed()\n}\n", encoding="utf-8")
    (root / "app" / "Other.kt").write_text(
        "fun other() { helperStillUsed() }\n", encoding="utf-8")
    (gr / "Systems" / "憑證.md").write_text(
        "---\ntype: system\n---\n# 憑證\n登入時 refreshPaywayCredentials 撈一次憑證。\n還在講helperStillUsed欄位。\n", encoding="utf-8")
    (gr / "Projects" / "計劃.md").write_text(
        "---\ntype: project\n---\n# 計劃\n預定用 refreshPaywayCredentials 重構。\n", encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(root), "commit", "-qm", "init"], capture_output=True)
    # staged 刪除:Login.kt 拿掉兩個呼叫(refreshPaywayCredentials 全域消失;helperStillUsed 在 Other.kt 仍活)
    (root / "app" / "Login.kt").write_text("fun login() {\n}\n", encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "app/Login.kt"], capture_output=True)
    return root, "docs/kg-knowledge"


def _mk_delguard_headcount_repo():
    """delguard fix r1 補測試 fixture:staged 刪兩個符號,僅一個在 vault 有命中——
    用來釘標頭行計數=命中符號數(distinct),不是被刪符號總數。"""
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix="gctl-delg-hc-"))
    sp.run(["git", "-C", str(root), "init", "-q"], capture_output=True)
    sp.run(["git", "-C", str(root), "config", "user.email", "t@t.t"], capture_output=True)
    sp.run(["git", "-C", str(root), "config", "user.name", "t"], capture_output=True)
    gr = root / "docs" / "kg-knowledge"
    (gr / "Systems").mkdir(parents=True)
    (root / "app").mkdir()
    (root / "app" / "Foo.kt").write_text(
        "fun x() {\n    onlyMentionedHelper()\n    neverMentionedHelper()\n}\n", encoding="utf-8")
    (gr / "Systems" / "sys.md").write_text(
        "---\ntype: system\n---\n# sys\n用到 onlyMentionedHelper 做事。\n", encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(root), "commit", "-qm", "init"], capture_output=True)
    # staged 刪除:兩個符號都拿掉,但只有 onlyMentionedHelper 在 vault 有提及
    (root / "app" / "Foo.kt").write_text("fun x() {\n}\n", encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "app/Foo.kt"], capture_output=True)
    return root, "docs/kg-knowledge"


def _mk_delguard_capflood_repo():
    """delguard 終審 fix I2 fixture:staged 刪除 45 個獨特符號(超 DELGUARD_TOKEN_CAP=40),
    僅 capTok0 在 vault 有命中,但**分佈在 12 個節點**(> DELGUARD_TOP_N=10)——
    用來釘 cap 截斷後 dropped>0、且 top-10 截斷真的有鑑別力(命中數 12 > 上限 10,
    舊 fixture 只有 1 個命中,`<= TOP_N` 斷言恆真、刪掉截斷邏輯也不翻紅;code-loop r1 J)。"""
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix="gctl-delg-cap-"))
    sp.run(["git", "-C", str(root), "init", "-q"], capture_output=True)
    sp.run(["git", "-C", str(root), "config", "user.email", "t@t.t"], capture_output=True)
    sp.run(["git", "-C", str(root), "config", "user.name", "t"], capture_output=True)
    gr = root / "docs" / "kg-knowledge"
    (gr / "Systems").mkdir(parents=True)
    (root / "app").mkdir()
    calls = "\n".join(f"    capTok{i}()" for i in range(45))
    (root / "app" / "Foo.kt").write_text(f"fun x() {{\n{calls}\n}}\n", encoding="utf-8")
    for n in range(12):  # 12 > DELGUARD_TOP_N,讓 top-10 截斷有東西可截
        (gr / "Systems" / f"sys{n}.md").write_text(
            f"---\ntype: system\n---\n# sys{n}\n用到 capTok0 做事。\n", encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(root), "commit", "-qm", "init"], capture_output=True)
    (root / "app" / "Foo.kt").write_text("fun x() {\n}\n", encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "app/Foo.kt"], capture_output=True)
    return root, "docs/kg-knowledge"


def _mk_delguard_capflood_repo_single():
    """[r2 N4]capflood 姊妹 fixture:同樣 45 個獨特符號超 cap(dropped>0),但僅 **1 個節點**
    命中(rest=0)——釘 `if rest or dropped` 的 or 語意:12 節點版(rest>0)測不到「rest=0 但
    dropped>0 仍要印統計行」這格,若被誤改成 `if rest and dropped` 兩版舊 fixture 都測不出來
    (12 節點版 rest>0∧dropped>0 對 and/or 皆真,無鑑別力),必須靠這支單節點版翻紅。"""
    import subprocess as sp
    root = Path(tempfile.mkdtemp(prefix="gctl-delg-cap1-"))
    sp.run(["git", "-C", str(root), "init", "-q"], capture_output=True)
    sp.run(["git", "-C", str(root), "config", "user.email", "t@t.t"], capture_output=True)
    sp.run(["git", "-C", str(root), "config", "user.name", "t"], capture_output=True)
    gr = root / "docs" / "kg-knowledge"
    (gr / "Systems").mkdir(parents=True)
    (root / "app").mkdir()
    calls = "\n".join(f"    capTok{i}()" for i in range(45))
    (root / "app" / "Foo.kt").write_text(f"fun x() {{\n{calls}\n}}\n", encoding="utf-8")
    (gr / "Systems" / "sys0.md").write_text(
        "---\ntype: system\n---\n# sys0\n用到 capTok0 做事。\n", encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(root), "commit", "-qm", "init"], capture_output=True)
    (root / "app" / "Foo.kt").write_text("fun x() {\n}\n", encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "app/Foo.kt"], capture_output=True)
    return root, "docs/kg-knowledge"


def t_delguard():
    """[delguard Task 1]LINK_KEYS 常數＋子集守衛斷言:
    ①LINK_KEYS 常數存在且值正確
    ②子集守衛:LINK_KEYS ⊆ LIST_KEYS ∪ {core_refs}
    翻紅釘:刪 LINK_KEYS 常數 → ①翻紅;LINK_KEYS 值偏離 → ①翻紅;
           破壞子集關係 → ②翻紅。"""
    print("t_delguard")
    import re as _re
    src = Path(GRAPHCTL).read_text(encoding="utf-8")
    m = _re.search(r"^LINK_KEYS\s*=\s*\(([^)]*)\)", src, _re.M)
    check("delguard LINK_KEYS 常數存在", m is not None, "LINK_KEYS not found")
    keys = set(_re.findall(r'"(\w+)"', m.group(1))) if m else set()
    check("delguard LINK_KEYS 值正確", keys == {"verified_by", "plan_refs", "related", "core_refs"}, str(keys))
    lm = _re.search(r"^LIST_KEYS\s*=\s*\{([^}]*)\}", src, _re.M)
    listk = set(_re.findall(r'"(\w+)"', lm.group(1))) if lm else set()
    check("delguard 子集守衛 LINK_KEYS ⊆ LIST_KEYS∪{core_refs}", keys <= (listk | {"core_refs"}), f"{keys} vs {listk}")

    # [delguard Task 2]_delguard_parse_diff:staged diff 抽被刪識別字＋vault 檔 diff 分流
    from importlib import machinery, util as _u
    # 以 exec 載入 scripts/lumos 取函式(本檔既有慣例:直接 subprocess 打 CLI 或 exec 模組;此處走 exec)
    spec_ = machinery.SourceFileLoader("lumos_mod", GRAPHCTL)
    mod = _u.module_from_spec(_u.spec_from_loader("lumos_mod", spec_))
    spec_.exec_module(mod)
    DIFF = """diff --git a/app/Login.kt b/app/Login.kt
--- a/app/Login.kt
+++ b/app/Login.kt
@@ -10,3 +9,2 @@
-        refreshPaywayCredentials()
-        val keep = renamedHelper(x)
+        val keep = renamedHelperV2(x)
diff --git a/docs/lumos-toolchain-knowledge/Systems/pay.md b/docs/lumos-toolchain-knowledge/Systems/pay.md
--- a/docs/lumos-toolchain-knowledge/Systems/pay.md
+++ b/docs/lumos-toolchain-knowledge/Systems/pay.md
@@ -3,1 +3,2 @@
 verified_by:
+  - "[[Verification/x]]"
"""
    out = mod._delguard_parse_diff(DIFF, "docs/lumos-toolchain-knowledge")
    check("delguard 抽到被刪 token", "refreshPaywayCredentials" in out["tokens"], str(out["tokens"]))
    # 修正(brief 原斷言結構性不可能為真,見 task-2-report.md):tokens 依 spec 只從 `-` 行收,
    # "renamedHelperV2" 只出現在 `+` 行故永不可能進 tokens——"...or renamedHelperV2 in tokens" 恆假,
    # 使整條斷言退化成「renamedHelper not in tokens」,但同一 spec 又明文只回收「字面相同」的 token,
    # renamedHelper≠renamedHelperV2 字面不同,不得回收,故該分支恆假、整條斷言對任何合規實作恆假。
    # 改測真正該釘的兩面:相同字面(keep 同時在 - / + 行原樣出現)→回收剔除;
    # 不同字面改名(renamedHelper→renamedHelperV2)→已知低信心誤報源,spec 明文 v1 不解,仍留在 tokens。
    check("delguard +行回收:同字面(keep)濾除、不同字面改名(renamedHelper)留為已知誤報",
          "keep" not in out["tokens"] and "renamedHelper" in out["tokens"], str(out["tokens"]))
    check("delguard stopword 剔除", "val" not in out["tokens"], str(out["tokens"]))
    check("delguard vault diff 不進 tokens 且收進 vault_diffs", "verified_by" not in out["tokens"] and any(p.endswith("pay.md") for p in out["vault_diffs"]), str(out))

    # [delguard Task 3]_delguard_confidence:staged-index 兩檔信心(單次 git grep)
    root, gr = _mk_delguard_repo()
    conf = mod._delguard_confidence(["refreshPaywayCredentials", "helperStillUsed"], str(root), gr)
    check("delguard 全域消失=high", conf.get("refreshPaywayCredentials") == "high", str(conf))
    check("delguard 仍有呼叫點=low", conf.get("helperStillUsed") == "low", str(conf))
    # 快照契約:worktree 加回不影響(index 為準)
    (root / "app" / "Login.kt").write_text("fun login() { refreshPaywayCredentials() }\n", encoding="utf-8")
    conf2 = mod._delguard_confidence(["refreshPaywayCredentials"], str(root), gr)
    check("delguard 快照=index 不被 worktree 救回", conf2.get("refreshPaywayCredentials") == "high", str(conf2))

    # [delguard Task 4]_delguard_vault_scan:三件套 alternation 掃 vault＋型別排序
    hits = mod._delguard_vault_scan(["refreshPaywayCredentials", "helperStillUsed"], conf,
                                    str(root / gr))
    check("delguard vault 命中 Systems 原句", any(h["node"] == "Systems/憑證.md" and "撈一次" in h["line"] for h in hits), str(hits))
    check("delguard CJK 緊貼命中(re.ASCII)", any("還在講" in h["line"] and "helperStillUsed" in h["tokens"] for h in hits), str(hits))
    check("delguard Projects 也報(型別只排序不壓低)", any(h["folder"] == "Projects" for h in hits), str(hits))
    sys_idx = min(i for i, h in enumerate(hits) if h["folder"] == "Systems")
    proj_idx = min(i for i, h in enumerate(hits) if h["folder"] == "Projects")
    check("delguard Systems 排前", sys_idx < proj_idx, str([(h["folder"], h["conf"]) for h in hits]))
    # 詞界:蓋 refreshPaywayCredentialsV2 不誤配
    (root / gr / "Systems" / "V2.md").write_text("---\ntype: system\n---\n用 refreshPaywayCredentialsV2 取代。\n", encoding="utf-8")
    hits2 = mod._delguard_vault_scan(["refreshPaywayCredentials"], conf, str(root / gr))
    check("delguard \\b 詞界不誤配 V2", not any(h["node"] == "Systems/V2.md" for h in hits2), str(hits2))

    # [delguard Task 5]_delguard_purelink:S2 純連結 diff 判定(保守朝不報)
    pl = mod._delguard_purelink(['+  - "[[Verification/2026-08-03_x]]"'])
    check("delguard S2 純掛連結=True", pl is True, str(pl))
    check("delguard S2 動 body=False", mod._delguard_purelink(['+  - "[[V/x]]"', "+登入不再撈憑證"]) is False, "")
    check("delguard S2 pitfall_when 不算連結", mod._delguard_purelink(["+pitfall_when:", '+  - "撈憑證"']) is False, "")
    check("delguard S2 鍵頭+列表項=True", mod._delguard_purelink(["+verified_by:", '+  - "[[V/x]]"']) is True, "")
    check("delguard S2 空 diff=False(無變更不算純連結)", mod._delguard_purelink([]) is False, "")

    # [delguard Task 6]cmd_delguard_check 組裝＋子命令 CLI 整合測試
    import subprocess as sp
    import json

    def dg(*a, cwd=None, env=None):
        import os as _os
        e = dict(_os.environ); e.update(env or {})
        return sp.run([sys.executable, GRAPHCTL, "delguard", *a],
                      capture_output=True, text=True, cwd=cwd or str(root), env=e)
    r = dg("--staged", "--json")
    check("delguard CLI rc0", r.returncode == 0, r.stderr)
    data = json.loads(r.stdout.strip().splitlines()[-1])
    check("delguard 抓到 aff2329 形狀(高信心命中)", any(h["conf"] == "high" for h in data["hits"]), str(data)[:400])
    r = dg("--staged")
    check("delguard 警告走 stdout+S3 問句", "退場前自問" in r.stdout and r.returncode == 0, r.stdout[:400])
    # 假同步嫌疑:vault 節點只掛連結+S1 命中
    p = root / gr / "Systems" / "憑證.md"
    p.write_text(p.read_text(encoding="utf-8").replace("---\n# 憑證",
        '---\n# 憑證').replace("type: system\n", 'type: system\nverified_by:\n  - "[[Verification/x]]"\n'), encoding="utf-8")
    sp.run(["git", "-C", str(root), "add", "-A"], capture_output=True)
    r = dg("--staged", "--json")
    fs = json.loads(r.stdout.strip().splitlines()[-1])["fake_sync"]
    check("delguard S2 假同步嫌疑(純連結∧S1命中)", "Systems/憑證.md" in fs, str(fs))
    # 超時降級:env 注 0 → rc0+降級訊息在 stdout
    r = dg("--staged", env={"LUMOS_DELGUARD_DEADLINE": "0"})
    check("delguard 超時 fail-open rc0", r.returncode == 0, str(r.returncode))
    check("delguard 降級訊息在 stdout", "超時降級" in r.stdout, f"out={r.stdout!r} err={r.stderr!r}")
    # ★體檢 #9(2026-08-21)★:降級(超時/內部錯誤)必須落治理帳——「逾時即放行」一天印 5 次卻無處可數
    _gl = root / gr.split("/")[0] / ".governance-log.jsonl" if "/" in gr else root / ".governance-log.jsonl"
    _gl = (root / gr).parent / ".governance-log.jsonl"
    _rows = [json.loads(l) for l in _gl.read_text(encoding="utf-8").splitlines() if l.strip()] if _gl.exists() else []
    _deg = [x for x in _rows if x.get("gate") == "delguard" and x.get("kind") == "degraded"]
    check("delguard 降級寫治理帳 gate=delguard kind=degraded", len(_deg) >= 1, str(_rows[-3:]))
    check("delguard 降級事件 note 標 reason=timeout", _deg and "timeout" in (_deg[-1].get("note") or ""), str(_deg[-1:]))
    # 內部錯誤 fail-open:env 注入測試鉤子
    r = dg("--staged", env={"LUMOS_DELGUARD_RAISE": "1"})
    _rows = [json.loads(l) for l in _gl.read_text(encoding="utf-8").splitlines() if l.strip()] if _gl.exists() else []
    check("delguard 內部錯誤也落帳 reason=error", any(x.get("gate") == "delguard" and "error" in (x.get("note") or "") for x in _rows), str(_rows[-2:]))
    check("delguard 內部錯誤 fail-open rc0+訊息", r.returncode == 0 and "內部錯誤" in r.stdout, r.stdout[:200])
    # 效能 benchmark:<1s(254 檔級 vault 用本 repo 真 vault 跑,40 token;
    # 一併連 _delguard_confidence 計時,合計仍要 <1s——單看 vault_scan 會漏掉 git grep 那段成本)
    # [code-loop r1 K]git grep 也改對**真 repo** 的 staged index 跑:原本打在 3 檔玩具 repo 上,
    # 量級與現場差幾個數量級,等於沒量到 confidence 這段成本
    import time as _t
    toks = [f"zzNoSuchTok{i}" for i in range(40)]
    real_root = str(Path(GRAPHCTL).parent.parent)
    real_gr = str(Path(GRAPHCTL).parent.parent / "docs" / "lumos-toolchain-knowledge")
    t0 = _t.monotonic()
    mod._delguard_confidence(toks, real_root, "docs/lumos-toolchain-knowledge")
    mod._delguard_vault_scan(toks, {}, real_gr)
    check("delguard benchmark(confidence+vault 掃)<1s", _t.monotonic() - t0 < 1.0, f"{_t.monotonic()-t0:.2f}s")

    # [終審 fix I1]subprocess timeout 契約:_delguard_confidence 傳極小 timeout 應拋例外(fail-open 前提)
    ok = False
    try:
        mod._delguard_confidence(["x"], str(root), gr, timeout=0.000001)
    except Exception:
        ok = True
    check("delguard _delguard_confidence timeout= 逾時拋例外", ok, "no exception raised")

    # [終審 fix I2]刷屏降級:45 個獨特被刪符號(超 cap=40)→ --json dropped>0;文字模式印「超 cap」統計行、
    # 逐條列出不超過 top-10
    root_cap, _gr_cap = _mk_delguard_capflood_repo()
    r_cap = sp.run([sys.executable, GRAPHCTL, "delguard", "--staged", "--json"],
                   capture_output=True, text=True, cwd=str(root_cap))
    data_cap = json.loads(r_cap.stdout.strip().splitlines()[-1])
    check("delguard --json cap 截斷後 dropped>0", data_cap.get("dropped", 0) > 0, str(data_cap)[:200])
    r_cap_txt = sp.run([sys.executable, GRAPHCTL, "delguard", "--staged"],
                        capture_output=True, text=True, cwd=str(root_cap))
    check("delguard 文字模式含「超 cap」統計行", "超 cap" in r_cap_txt.stdout, r_cap_txt.stdout[:300])
    # [code-loop r1 J]前置斷言:命中數必須真的超過 top-10,否則下面的截斷斷言恆真(無鑑別力)
    check("delguard top-10 前置:fixture 命中數 > TOP_N",
          len(data_cap["hits"]) > mod.DELGUARD_TOP_N, f"hits={len(data_cap['hits'])}")
    n_hit_lines = sum(1 for ln in r_cap_txt.stdout.splitlines() if ln.strip().startswith("["))
    check("delguard 逐條列出剛好截到 top-10", n_hit_lines == mod.DELGUARD_TOP_N, r_cap_txt.stdout[:500])
    rest_expect = len(data_cap["hits"]) - mod.DELGUARD_TOP_N
    check("delguard 統計行報出被截掉的 rest(>0)",
          rest_expect > 0 and f"另有 {rest_expect} 處命中" in r_cap_txt.stdout, r_cap_txt.stdout[:500])

    # [delguard fix r1] --json 降級契約:超時/內部錯誤兩條路徑都要印合法單行 JSON+degraded=True(rc0)
    r = dg("--staged", "--json", env={"LUMOS_DELGUARD_DEADLINE": "0"})
    check("delguard 超時降級 --json rc0", r.returncode == 0, str(r.returncode))
    dj = json.loads(r.stdout.strip().splitlines()[-1])
    check("delguard 超時降級 --json degraded=True", dj.get("degraded") is True, str(dj))
    check("delguard 超時降級 --json 形狀完整(tokens/hits/fake_sync)",
          isinstance(dj.get("tokens"), int) and dj.get("hits") == [] and dj.get("fake_sync") == [], str(dj))
    r = dg("--staged", "--json", env={"LUMOS_DELGUARD_RAISE": "1"})
    check("delguard 內部錯誤 --json rc0", r.returncode == 0, str(r.returncode))
    dj = json.loads(r.stdout.strip().splitlines()[-1])
    check("delguard 內部錯誤 --json degraded=True", dj.get("degraded") is True, str(dj))
    check("delguard 內部錯誤 --json 形狀完整(tokens/hits/fake_sync)",
          isinstance(dj.get("tokens"), int) and dj.get("hits") == [] and dj.get("fake_sync") == [], str(dj))

    # [delguard fix r1] 標頭行計數=實際命中的 distinct 符號數,不是被刪符號總數
    root_hc, _gr_hc = _mk_delguard_headcount_repo()
    r = sp.run([sys.executable, GRAPHCTL, "delguard", "--staged"],
               capture_output=True, text=True, cwd=str(root_hc))
    check("delguard 標頭計數=命中符號數(1個,非刪除總數2個)",
          "1 個被刪符號" in r.stdout and "2 個被刪符號" not in r.stdout, r.stdout[:300])

    # [delguard Task 7]pre-commit Gate DG 掛載＋排除域對齊斷言
    hook = Path(GRAPHCTL).parent / "hooks" / "pre-commit"
    ht = hook.read_text(encoding="utf-8")
    cond = "delguard --staged" in ht and "|| true" in ht.split("delguard --staged")[1][:40]
    check("delguard Gate DG 已掛 pre-commit", cond, "gate missing")
    # 排除域對齊:python 排除清單每一項都出現在 should_exclude 的 case 行裡
    case_line = [l for l in ht.splitlines() if "node_modules" in l and "case" not in l][0]
    for d in mod._DELGUARD_EXCLUDE_DIRS:
        check(f"delguard 排除域對齊 pre-commit({d})", d.rstrip("/") in case_line, case_line)
    # [code-loop r1 M]Gate DG 條件必須連 scripts/lumos 存在也檢(未 vendored 的 repo 只有 python 也會跑)
    dg_block = ht.split("Gate DG")[1][:400]
    check("delguard Gate DG 條件含 -f scripts/lumos",
          '-f "$REPO_ROOT/scripts/lumos"' in dg_block, dg_block[:200])

    # ── [code-loop r1 修復波]釘測 ──────────────────────────────────────────
    # [r1 A]排除域是路徑段比對,不是子字串:src/robin/ 不得被 bin/ 誤殺
    DIFF_EXCL = """diff --git a/src/robin/Handler.kt b/src/robin/Handler.kt
--- a/src/robin/Handler.kt
+++ b/src/robin/Handler.kt
@@ -1,2 +1,1 @@
-    robinOnlySymbol()
diff --git a/node_modules/x/a.js b/node_modules/x/a.js
--- a/node_modules/x/a.js
+++ b/node_modules/x/a.js
@@ -1,2 +1,1 @@
-    nodeRootSymbol()
diff --git a/app/node_modules/y.js b/app/node_modules/y.js
--- a/app/node_modules/y.js
+++ b/app/node_modules/y.js
@@ -1,2 +1,1 @@
-    nodeNestedSymbol()
diff --git a/app/bin/z.kt b/app/bin/z.kt
--- a/app/bin/z.kt
+++ b/app/bin/z.kt
@@ -1,2 +1,1 @@
-    binNestedSymbol()
"""
    ex = mod._delguard_parse_diff(DIFF_EXCL, "docs/kg-knowledge")["tokens"]
    check("delguard 排除域路徑段:src/robin/ 不被 bin/ 誤殺", "robinOnlySymbol" in ex, str(ex))
    check("delguard 排除域:根層 node_modules/ 仍排除", "nodeRootSymbol" not in ex, str(ex))
    check("delguard 排除域:巢狀 app/node_modules/ 仍排除", "nodeNestedSymbol" not in ex, str(ex))
    check("delguard 排除域:巢狀 app/bin/ 仍排除", "binNestedSymbol" not in ex, str(ex))

    # [r1 C]回收表 per-file:別檔(CHANGELOG.md)提一句不得讓 code 檔的真刪除滅聲
    DIFF_XFILE = """diff --git a/app/Risk.kt b/app/Risk.kt
--- a/app/Risk.kt
+++ b/app/Risk.kt
@@ -1,3 +1,2 @@
-    computeUserRiskScore()
diff --git a/CHANGELOG.md b/CHANGELOG.md
--- a/CHANGELOG.md
+++ b/CHANGELOG.md
@@ -1,1 +1,2 @@
+- 移除 computeUserRiskScore 這支
"""
    xf = mod._delguard_parse_diff(DIFF_XFILE, "docs/kg-knowledge")["tokens"]
    check("delguard 回收表 per-file:別檔 + 行不滅聲(computeUserRiskScore 仍在)",
          "computeUserRiskScore" in xf, str(xf))

    # [r1 O①]binary 檔段整段跳過,且不破壞後續檔案解析
    DIFF_BIN = """diff --git a/assets/img.png b/assets/img.png
Binary files a/assets/img.png and b/assets/img.png differ
diff --git a/app/A.kt b/app/A.kt
--- a/app/A.kt
+++ b/app/A.kt
@@ -1,2 +1,1 @@
-    afterBinarySymbol()
"""
    bt = mod._delguard_parse_diff(DIFF_BIN, "docs/kg-knowledge")["tokens"]
    check("delguard binary 段跳過後續檔照抽", "afterBinarySymbol" in bt, str(bt))
    check("delguard binary 段本身不抽 token", not any(t in bt for t in ("Binary", "differ", "png")), str(bt))

    # [r1 O②]檔頭判定只認 `--- a/`/`--- /dev/null`:內容為 `-- SQL 註解` 的被刪行要抽
    DIFF_SQL = """diff --git a/db/schema.sql b/db/schema.sql
--- a/db/schema.sql
+++ b/db/schema.sql
@@ -1,3 +1,1 @@
--- legacyAuditTrigger 記錄用
-DROP TABLE oldAuditTable;
"""
    st = mod._delguard_parse_diff(DIFF_SQL, "docs/kg-knowledge")["tokens"]
    check("delguard SQL `--` 註解型被刪行照抽(不當檔頭吃掉)", "legacyAuditTrigger" in st, str(st))
    check("delguard 一般被刪行照抽", "oldAuditTable" in st, str(st))
    check("delguard 檔頭行不當內容抽(schema/sql 不進 tokens)",
          "schema" not in st and "sql" not in st, str(st))

    # [r1 N / spec C5]S2 純連結:同一連結行只改縮排(-舊/+新 strip 後同內容)= 動過內容,不算純掛連結
    check("delguard S2 重縮排同內容=False(不判純連結)",
          mod._delguard_purelink(['-  - "[[V/x]]"', '+    - "[[V/x]]"']) is False, "")

    # [r1 O⑥]metachar token 直餵 vault_scan 不炸(regex 一律 re.escape)
    try:
        mod._delguard_vault_scan(["a.b{c", "x)y"], {}, str(root / gr))
        meta_ok = True
    except Exception as _e:
        meta_ok = False
    check("delguard metachar token 不炸 vault_scan", meta_ok, "regex escape missing")

    # ── CLI 級釘測(fixture repo)──
    tmp_repos = []

    def _mkrepo(prefix):
        p = Path(tempfile.mkdtemp(prefix=prefix))
        for a in (["init", "-q"], ["config", "user.email", "t@t.t"], ["config", "user.name", "t"]):
            sp.run(["git", "-C", str(p), *a], capture_output=True)
        tmp_repos.append(p)
        return p

    def _cli(cwd, *a, env=None):
        import os as _os
        e = dict(_os.environ); e.update(env or {})
        return sp.run([sys.executable, GRAPHCTL, "delguard", "--staged", *a],
                      capture_output=True, text=True, cwd=str(cwd), env=e)

    # [r1 B]confidence 只配內容域:檔名撞 token(app/Login.kt)不得把 Login 降級成 low
    rb = _mkrepo("gctl-delg-name-")
    (rb / "docs" / "kg-knowledge" / "Systems").mkdir(parents=True)
    (rb / "app").mkdir()
    (rb / "app" / "Login.kt").write_text("fun doIt() {\n    helperStillUsed()\n}\n", encoding="utf-8")
    sp.run(["git", "-C", str(rb), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(rb), "commit", "-qm", "init"], capture_output=True)
    cb = mod._delguard_confidence(["Login", "helperStillUsed"], str(rb), "docs/kg-knowledge")
    check("delguard confidence 檔名撞名不誤降級(Login=high)", cb.get("Login") == "high", str(cb))
    check("delguard confidence 內容真命中仍 low(helperStillUsed)",
          cb.get("helperStillUsed") == "low", str(cb))

    # [r1 D]diff 前綴設定(diff.noprefix)不得打破解析
    rd = _mkrepo("gctl-delg-noprefix-")
    (rd / "docs" / "kg-knowledge" / "Systems").mkdir(parents=True)
    (rd / "docs" / "kg-knowledge" / "Systems" / "s.md").write_text(
        "---\ntype: system\n---\n用 noPrefixVictimSymbol 做事。\n", encoding="utf-8")
    (rd / "app").mkdir()
    (rd / "app" / "P.kt").write_text("fun x() {\n    noPrefixVictimSymbol()\n}\n", encoding="utf-8")
    sp.run(["git", "-C", str(rd), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(rd), "commit", "-qm", "init"], capture_output=True)
    sp.run(["git", "-C", str(rd), "config", "diff.noprefix", "true"], capture_output=True)
    (rd / "app" / "P.kt").write_text("fun x() {\n}\n", encoding="utf-8")
    sp.run(["git", "-C", str(rd), "add", "-A"], capture_output=True)
    r = _cli(rd, "--json")
    dd = json.loads(r.stdout.strip().splitlines()[-1])
    check("delguard diff.noprefix=true 仍抽得到 token", dd.get("tokens", 0) > 0, r.stdout[:300])
    check("delguard diff.noprefix=true 仍命中 vault",
          any("noPrefixVictimSymbol" in h["tokens"] for h in dd.get("hits", [])), r.stdout[:300])

    # [r1 E]standalone vault repo(整個 repo 就是 vault)→ 靜默 rc0,不炸
    rv = _mkrepo("gctl-delg-vaultonly-")
    for sub in ("MOC", "Systems"):
        (rv / sub).mkdir()
    # 節點內文帶 ASCII 識別字:少了這個,graph_root="." 誤判時也抽不到 token、測試會恆綠
    (rv / "Systems" / "s.md").write_text(
        "---\ntype: system\n---\n用 legacyVaultSymbol 做事。\n", encoding="utf-8")
    (rv / "MOC" / "m.md").write_text(
        "---\ntype: moc\n---\n索引也提 legacyVaultSymbol。\n", encoding="utf-8")
    sp.run(["git", "-C", str(rv), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(rv), "commit", "-qm", "init"], capture_output=True)
    (rv / "Systems" / "s.md").write_text("---\ntype: system\n---\n改過的說明。\n", encoding="utf-8")
    sp.run(["git", "-C", str(rv), "add", "-A"], capture_output=True)
    r = _cli(rv)
    check("delguard standalone vault repo rc0 且靜默",
          r.returncode == 0 and r.stdout.strip() == "", f"rc={r.returncode} out={r.stdout[:300]}")
    r = _cli(rv, "--json")
    check("delguard standalone vault repo --json 不炸(rc0)",
          r.returncode == 0 and "Traceback" not in r.stderr, f"rc={r.returncode} err={r.stderr[:300]}")

    # [r1 F]LUMOS_DELGUARD_DEADLINE 非數值 → fallback 2.0,不是 rc1 traceback
    r = _cli(root, "--json", env={"LUMOS_DELGUARD_DEADLINE": "abc"})
    check("delguard env deadline 非數值 fail-open rc0", r.returncode == 0, f"rc={r.returncode} err={r.stderr[:300]}")
    dfl = json.loads(r.stdout.strip().splitlines()[-1])
    check("delguard env deadline 非數值後行為如常(未降級)", dfl.get("degraded") is False, str(dfl)[:200])

    # [r1 G]非 UTF-8 staged 檔不得炸整支,正常檔照抽
    rg = _mkrepo("gctl-delg-enc-")
    (rg / "docs" / "kg-knowledge" / "Systems").mkdir(parents=True)
    (rg / "docs" / "kg-knowledge" / "Systems" / "s.md").write_text(
        "---\ntype: system\n---\n用 encVictimSymbol 做事。\n", encoding="utf-8")
    (rg / "app").mkdir()
    (rg / "app" / "Big5.kt").write_bytes(b"// \xa4\xa4\xa4\xe5\nfun legacyBig5Fun() {}\n")
    (rg / "app" / "Ok.kt").write_text("fun x() {\n    encVictimSymbol()\n}\n", encoding="utf-8")
    sp.run(["git", "-C", str(rg), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(rg), "commit", "-qm", "init"], capture_output=True)
    (rg / "app" / "Big5.kt").write_bytes(b"// \xa4\xa4\n")
    (rg / "app" / "Ok.kt").write_text("fun x() {\n}\n", encoding="utf-8")
    sp.run(["git", "-C", str(rg), "add", "-A"], capture_output=True)
    r = _cli(rg, "--json")
    de = json.loads(r.stdout.strip().splitlines()[-1])
    check("delguard 非 UTF-8 staged 檔:rc0 不降級", r.returncode == 0 and de.get("degraded") is False,
          f"rc={r.returncode} out={r.stdout[:300]} err={r.stderr[:200]}")
    check("delguard 非 UTF-8 staged 檔:正常檔 token 照抽",
          any("encVictimSymbol" in h["tokens"] for h in de.get("hits", [])), r.stdout[:300])

    # [r1 O③]initial commit(無 HEAD、只有 staged)→ rc0 不炸
    ri = _mkrepo("gctl-delg-initial-")
    (ri / "docs" / "kg-knowledge" / "Systems").mkdir(parents=True)
    (ri / "docs" / "kg-knowledge" / "Systems" / "s.md").write_text(
        "---\ntype: system\n---\n內容\n", encoding="utf-8")
    (ri / "app").mkdir()
    (ri / "app" / "New.kt").write_text("fun brandNewSymbol() {}\n", encoding="utf-8")
    sp.run(["git", "-C", str(ri), "add", "-A"], capture_output=True)
    r = _cli(ri, "--json")
    check("delguard initial commit(無 HEAD)rc0 不炸(僅煙霧;initial commit 無先前內容可刪)",
          r.returncode == 0 and "Traceback" not in r.stderr, f"rc={r.returncode} err={r.stderr[:300]}")

    # [r1 O④]CJK 路徑/檔名照抽(core.quotePath=off)
    rc = _mkrepo("gctl-delg-cjk-")
    (rc / "docs" / "kg-knowledge" / "Systems").mkdir(parents=True)
    (rc / "docs" / "kg-knowledge" / "Systems" / "s.md").write_text(
        "---\ntype: system\n---\n用 cjkPathSymbol 做事。\n", encoding="utf-8")
    (rc / "app" / "登入模組").mkdir(parents=True)
    (rc / "app" / "登入模組" / "登入.kt").write_text("fun x() {\n    cjkPathSymbol()\n}\n", encoding="utf-8")
    sp.run(["git", "-C", str(rc), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(rc), "commit", "-qm", "init"], capture_output=True)
    (rc / "app" / "登入模組" / "登入.kt").write_text("fun x() {\n}\n", encoding="utf-8")
    sp.run(["git", "-C", str(rc), "add", "-A"], capture_output=True)
    r = _cli(rc, "--json")
    dc = json.loads(r.stdout.strip().splitlines()[-1])
    check("delguard CJK 路徑檔名照抽 token",
          any("cjkPathSymbol" in h["tokens"] for h in dc.get("hits", [])), r.stdout[:300])

    # [r1 O⑤]純 rename(git mv 未 commit)→ 沒有內容被刪,tokens=0
    # [r2 N2]先關 diff.renames(有些環境的 ~/.gitconfig 全域開著,會讓「有 -M 才抓得到 rename」
    # 這件事悄悄失去鑑別力——關掉後只剩 CLI 自己下的 `-M` 撐著偵測,拿掉 -M 才會翻紅
    rr = _mkrepo("gctl-delg-rename-")
    sp.run(["git", "-C", str(rr), "config", "diff.renames", "false"], capture_output=True)
    (rr / "docs" / "kg-knowledge" / "Systems").mkdir(parents=True)
    (rr / "docs" / "kg-knowledge" / "Systems" / "s.md").write_text(
        "---\ntype: system\n---\n用 renameOnlySymbol 做事。\n", encoding="utf-8")
    (rr / "app").mkdir()
    (rr / "app" / "Old.kt").write_text("fun x() {\n    renameOnlySymbol()\n}\n", encoding="utf-8")
    sp.run(["git", "-C", str(rr), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(rr), "commit", "-qm", "init"], capture_output=True)
    sp.run(["git", "-C", str(rr), "mv", "app/Old.kt", "app/New.kt"], capture_output=True)
    r = _cli(rr, "--json")
    dr = json.loads(r.stdout.strip().splitlines()[-1])
    check("delguard 純 rename tokens=0(-M 認得搬檔)", dr.get("tokens") == 0, r.stdout[:300])

    # [r1 O⑦]S2 negative:節點只掛連結但**無 S1 命中** → 不進 fake_sync
    rn = _mkrepo("gctl-delg-s2neg-")
    grn = rn / "docs" / "kg-knowledge" / "Systems"
    grn.mkdir(parents=True)
    (grn / "無關.md").write_text("---\ntype: system\n---\n這裡完全沒提被刪的符號。\n", encoding="utf-8")
    (rn / "app").mkdir()
    (rn / "app" / "A.kt").write_text("fun x() {\n    s2NegSymbol()\n}\n", encoding="utf-8")
    sp.run(["git", "-C", str(rn), "add", "-A"], capture_output=True)
    sp.run(["git", "-C", str(rn), "commit", "-qm", "init"], capture_output=True)
    (rn / "app" / "A.kt").write_text("fun x() {\n}\n", encoding="utf-8")
    (grn / "無關.md").write_text(
        '---\ntype: system\nverified_by:\n  - "[[Verification/x]]"\n---\n這裡完全沒提被刪的符號。\n',
        encoding="utf-8")
    sp.run(["git", "-C", str(rn), "add", "-A"], capture_output=True)
    r = _cli(rn, "--json")
    dn = json.loads(r.stdout.strip().splitlines()[-1])
    check("delguard S2 negative:純連結但無 S1 命中 → 不進 fake_sync",
          dn.get("fake_sync") == [], r.stdout[:300])

    # ── [code-loop r2 修復波]釘測 ──────────────────────────────────────────
    # [r2 N1]vault 前綴無路徑邊界:graph_root="docs/kg" 不得誤配手足目錄 docs/kg-legacy/
    # (字首相同、不同目錄)。★注意★:手足目錄的 notes.md 本身仍是非 vault 的 .md,依 N5
    # 修復(見下)一律不產 token——故本測的鑑別力落在 vault_diffs 路由(修復前是 True 誤判、
    # 混進 vault_diffs;修復後正確排除),另搭一個真 code 檔的刪除證明同一 diff 其餘檔案
    # 的抽取不受影響。
    DIFF_SIBLING = """diff --git a/app/Real.kt b/app/Real.kt
--- a/app/Real.kt
+++ b/app/Real.kt
@@ -1,2 +1,1 @@
-    boundaryCodeSymbol()
diff --git a/docs/kg-legacy/notes.md b/docs/kg-legacy/notes.md
--- a/docs/kg-legacy/notes.md
+++ b/docs/kg-legacy/notes.md
@@ -1,1 +0,0 @@
-siblingVaultSymbol 這裡提過
"""
    sib = mod._delguard_parse_diff(DIFF_SIBLING, "docs/kg")
    check("delguard vault 前綴路徑邊界:手足目錄 docs/kg-legacy 不進 vault_diffs",
          not sib["vault_diffs"], str(sib))
    check("delguard vault 前綴路徑邊界:同一 diff 其餘 code 檔 token 正常抽到(不受牽連)",
          "boundaryCodeSymbol" in sib["tokens"], str(sib))

    # [r2 N3②]git diff rc!=0 不得靜默假成功:production 端要 raise 落 degraded/內部錯誤,
    # 不能回報「tokens=0」假裝掃描乾淨(有 vault 佈局但 cwd 不是 git repo,逼 git diff 失敗)
    # [code-loop r3 P2]釘環境依賴:TMPDIR 若恰好落在某個外層 git repo 之下,git 會沿目錄樹往上
    # 找到那個外層 .git,讓「cwd 非 git repo」的前提失守 → 本測假紅。用 GIT_CEILING_DIRECTORIES
    # 擋在 fixture 目錄的父層,禁止 git 往上跨出去找 .git。
    import os as _os_n3
    rz = Path(tempfile.mkdtemp(prefix="gctl-delg-nogit-"))
    tmp_repos.append(rz)
    (rz / "docs" / "kg-knowledge" / "Systems").mkdir(parents=True)  # vault 佈局但**無 .git**
    (rz / "docs" / "kg-knowledge" / "Systems" / "s.md").write_text(
        "---\ntype: system\n---\n內容\n", encoding="utf-8")
    env_n3 = dict(_os_n3.environ, GIT_CEILING_DIRECTORIES=str(rz.parent))
    r = sp.run([sys.executable, GRAPHCTL, "delguard", "--staged", "--repo", "/nonexistent-zzz", "--json"],
               capture_output=True, text=True, cwd=str(rz), env=env_n3)
    check("delguard git diff 失敗(非 git repo cwd)rc0 fail-open", r.returncode == 0,
          f"rc={r.returncode} err={r.stderr[:200]}")
    dz = json.loads(r.stdout.strip().splitlines()[-1])
    check("delguard git diff 失敗:--json degraded=True(不是假成功 tokens=0)", dz.get("degraded") is True, str(dz))
    r_txt = sp.run([sys.executable, GRAPHCTL, "delguard", "--staged", "--repo", "/nonexistent-zzz"],
                    capture_output=True, text=True, cwd=str(rz), env=env_n3)
    check("delguard git diff 失敗:文字模式印「內部錯誤」", "內部錯誤" in r_txt.stdout, r_txt.stdout[:200])

    # [r2 N4]capflood rest=0∧dropped>0:統計行仍要印(釘 `if rest or dropped` 的 or 語意,
    # 別被誤改成 and——舊 12 節點版 rest>0∧dropped>0 對 and/or 皆真,測不出這格)
    root_cap1, _gr_cap1 = _mk_delguard_capflood_repo_single()
    r_cap1 = sp.run([sys.executable, GRAPHCTL, "delguard", "--staged", "--json"],
                     capture_output=True, text=True, cwd=str(root_cap1))
    data_cap1 = json.loads(r_cap1.stdout.strip().splitlines()[-1])
    check("delguard capflood 單節點版:dropped>0", data_cap1.get("dropped", 0) > 0, str(data_cap1)[:200])
    r_cap1_txt = sp.run([sys.executable, GRAPHCTL, "delguard", "--staged"],
                         capture_output=True, text=True, cwd=str(root_cap1))
    rest1 = len(data_cap1["hits"]) - min(len(data_cap1["hits"]), mod.DELGUARD_TOP_N)
    check("delguard capflood 單節點版:rest=0 前置(否則本測無鑑別力)", rest1 == 0, str(rest1))
    expect1 = f"另有 {rest1} 處命中/{data_cap1['dropped']} 個符號超 cap 未展開"
    check("delguard capflood 單節點版:rest=0∧dropped>0 統計行仍印(or 語意)",
          expect1 in r_cap1_txt.stdout, r_cap1_txt.stdout[:300])

    # [r2 N5]per-file 回收表 .md 不對稱:第二遍抽 token 時同樣跳過所有 .md(與第一遍一致),
    # 非 vault 的 .md(如 README.md)不是 code,重排 diff 不該把散文詞彙當 token 抽出去
    DIFF_README = """diff --git a/README.md b/README.md
--- a/README.md
+++ b/README.md
@@ -1,2 +1,2 @@
-alphaLine betaLine
-gammaLine deltaLine
+gammaLine deltaLine
+alphaLine betaLine
"""
    rmd = mod._delguard_parse_diff(DIFF_README, "docs/kg-knowledge")
    check("delguard 非 vault .md 重排 diff:tokens=[]", rmd["tokens"] == [], str(rmd))

    # 收尾:清 tempdir(同 t_cochange 慣例;code-loop r1 I 洩漏修復)
    import shutil as _sh
    for d in (root, root_cap, root_hc, root_cap1, *tmp_repos):
        _sh.rmtree(d, ignore_errors=True)
