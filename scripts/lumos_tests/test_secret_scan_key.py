# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_secret_scan_key:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821
# 秘密掃描指紋的寫法(Projects/Lumos自己打開秘密掃描_計劃;家 Systems/secret-scan):四碼一組冒號隔開,舊的 16 碼連寫照樣認得。


def _ssk_file(root, keys):
    """直接寫一份放行檔(模擬舊版留下的、或兩條分支合併之後的樣子)。"""
    import json as _j
    p = Path(root) / ".lumos" / "lint-waivers.json"
    p.parent.mkdir(exist_ok=True)
    p.write_text(_j.dumps({"waivers": [{"key": k, "rule": "github-pat", "file": "conf/app.env", "reason": "測試資料裡的假金鑰", "origin": "ai", "acked": False}
                                       for k in keys]}, indent=2) + "\n", encoding="utf-8")
    return p


def _ssk_waived(p):
    import json as _j
    return [w["key"] for w in _j.loads(p.read_text(encoding="utf-8"))["waivers"]]


def t_secret_scan_key_spelling():
    """[S48] 指紋印成四碼一組冒號隔開;放行檔裡寫成舊的連寫、少幾個冒號、新舊各一筆,都認成同一筆:命中算放行過、清單只算一筆。
    截短、多一碼、大寫的不算同一筆,照擋。應抓到的錯:換了寫法之後舊的放行全部失效;同一個值變成兩筆;截短的也放行(等於放寬)。"""
    root, helper = _ss_repo("block"), _ss_helper()
    c, _tok = _ss_leak(root)
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])

    def go():
        return _ss_run(root, *_ss_push(root), helper=helper)
    rc, out = go()
    new = _ss_fps(out)[0]
    raw = new[len("secret:"):].replace(":", "")
    check("S48 新寫法:四碼一組、共 16 碼", rc == 1 and re.fullmatch(r"secret:[0-9a-f]{4}(:[0-9a-f]{4}){3}", new) is not None, new)
    d = _ss_json_obj(_ss_run(root, "--diff", "main..HEAD", "--json", helper=helper)[1])
    check("S48 --json 也是新寫法", [h["fingerprint"] for h in d["hits"]] == [new], str(d["hits"]))
    old = "secret:" + raw
    for what, keys in (("舊的連寫", [old]), ("新寫法", [new]), ("少了幾個冒號", ["secret:" + raw[:4] + ":" + raw[4:]]), ("新舊各一筆", [old, new])):
        _ssk_file(root, keys)
        rc, out = go()
        d = _ss_json_obj(_ss_run(root, "--diff", "main..HEAD", "--json", helper=helper)[1])
        check(f"S48 放行檔裡是{what} → 算放行過、只算一筆", rc == 0 and len(d["waived_hits"]) == 1 and d["unseen"]["waived"] == 1 and "1 筆秘密掃描的放行" in out, f"{rc} {out[-300:]} {d}")
    for what, key in (("截短一碼", old[:-1]), ("新寫法截短一組", new[:-5]), ("多一碼", old + "0"), ("大寫", "secret:" + "ABCD" + raw[4:])):
        _ssk_file(root, [key])
        check(f"S48 放行檔裡是{what}的 → 照擋", go()[0] == 1, key)


def t_secret_scan_key_waive():
    """[S48] 登記放行:給舊寫法或新寫法都記成新寫法;已經有舊寫法那一筆時,用新寫法再登記會說放行過、不多一筆;截短的不收、講要整串;
    登記別的時,舊寫法那一行一個字都不改(別的分支上的舊版還要讀)。應抓到的錯:同一把放行兩次;截短的收下來卻永遠對不上。"""
    root = _ss_repo("block")
    raw = "0123" + "4567" + "89ab" + "cdef"
    old, new, other = "secret:" + raw, "secret:0123:4567:89ab:cdef", "secret:ffff:4567:89ab:cdef"
    rc, _o = _ss_waive(root, old)
    p = root / ".lumos" / "lint-waivers.json"
    check("S48 給舊寫法 → 記成新寫法", rc == 0 and _ssk_waived(p) == [new], str(_ssk_waived(p)))
    _ssk_file(root, [old])
    line = next(ln for ln in p.read_text(encoding="utf-8").splitlines() if raw in ln)
    rc, out = _ss_waive(root, new)
    check("S48 已有舊寫法那一筆 → 講放行過、沒多一筆", rc == 1 and "放行過" in out and _ssk_waived(p) == [old], f"{rc} {out[-200:]}")
    rc, _o = _ss_waive(root, other)
    check("S48 登記別的 → 舊的那一行沒變", rc == 0 and _ssk_waived(p) == [old, other] and line in p.read_text(encoding="utf-8").splitlines(), str(_ssk_waived(p)))
    for bad in (old[:-1], new[:-5], "secret:", old + "0"):
        rc, out = _ss_waive(root, bad)
        check(f"S48 不完整的指紋({len(bad)} 字)→ 不收、講要整串", rc == 2 and "整串" in out and _ssk_waived(p) == [old, other], f"{rc} {out[-200:]}")
    m = _load_lumos_module()
    m._confirm_tty = lambda *_a, **_k: True
    import contextlib
    import io
    import json as _j
    with contextlib.redirect_stdout(io.StringIO()):
        rc = m.cmd_lint_waive(key=new, repo=str(root), ack=True)
    seen = {w["key"]: w["acked"] for w in _j.loads(p.read_text(encoding="utf-8"))["waivers"]}
    check("S48 用新寫法標看過 → 標到舊寫法那一筆", rc == 0 and seen == {old: True, other: False}, f"{rc} {seen}")


def t_secret_scan_key_quiet():
    """[S48] 真工具看一份抄了 300 個指紋的放行檔與審查材料:新寫法一筆都不報;同樣 300 個用舊寫法報得出來(證明這支真的會紅)。
    應抓到的錯:指紋自己被當成金鑰,放行一筆又多一筆要放行。"""
    if not _ss_real():
        raise _SrcOnly(_SS_NO_REAL)
    m = _load_lumos_module()
    new = [m._ss_fp("r", f"f{i}", b"x") for i in range(300)]
    for what, keys, quiet in (("新寫法", new, True), ("舊寫法", ["secret:" + k[len("secret:"):].replace(":", "") for k in new], False)):
        text = "".join(f'      "key": "{k}",\n+  lumos lint-waive {k} --rule generic-api-key\n- 指紋 {k}\n{{"fingerprint": "{k}", "token": "{k}"}}\n' for k in keys)
        got = _ssg_real_lines(text, _ssg_mod().rules_text())
        check(f"S48 {what} → {'一筆都不報' if quiet else '報得出來'}", (got == set()) is quiet, f"{len(got)}")


def t_secret_scan_exit_wording():
    """[S48] 擋下的說明:測試用的假值先改成執行時才組出來,改不了的才放行。應抓到的錯:說明只教放行,假值照樣寫死在檔裡,抄到哪裡擋到哪裡。"""
    root, helper = _ss_repo("block"), _ss_helper()
    c, _tok = _ss_leak(root)
    _ss_plan(helper, scanned=1, hits=[_ss_hit(c, "conf/app.env", 1)])
    _rc, out = _ss_run(root, *_ss_push(root), helper=helper)
    row = next((ln for ln in out.splitlines() if "是誤報" in ln), "")
    check("S48 誤報那一條先講假值改成執行時組出來,再講放行", 0 < row.find("執行時才組出來") < row.find("放行"), row)
