# SPDX-FileCopyrightText: 2026 Enzo Hsieh
# SPDX-License-Identifier: MIT
# test_choice_layouts:測試總檔的分檔,由 scripts/test_lumos.py 在它自己的命名空間裡載入,不單獨執行。
# 改完要跑 lumos anchor approve;新功能的測試另開 test_<主題>.py(不帶編號)。
# ruff: noqa: F821


# ═══ 雲端補查:小範圍的分支布局全部走一遍(Projects/選擇點雲端補查_計劃〈布局窮舉〉)═══
# 預期答案是人先寫的表,只用兩句規則推:主線還要求的,分支不准自己拿掉;主線已經正式拿掉的,不該再擋。兩句衝突或說不清的,預設擋。
# 「主線」以預設分支為準;另一條主線自己加上的也算它的要求。表的左邊是人話的事實,由造布局的步驟直接得出(_ckx_facts),不問 git、也不問受測程式。

# 分支上的設定不算數:會放寬檢查的只看主線;平台宣告看「主線還要不要」。設定檔寫壞的那一版當作沒有這一版、往回看讀得懂的。

# 預設分支現在那一版的平台設定讀不懂(協調者 2026-12-30 第十輪裁定:整個維度收成一條,不看這次改了哪種檔):
# (預設分支或這條分支的來歷裡,有任何一版讀得懂的宣告過平台, 這條分支就是在修那份設定, 修好後的宣告比最後一版讀得懂的少) → 答案。
# 「在修那份設定」=這條分支接在寫壞的那一版後面,而且自己那一版讀得懂。預設分支往回沒有一版讀得懂時,「最後一版」改拿來歷裡宣告過的全部來比。
_CKX_NOW_BAD = {
    (False, False, False): "照下表,當作預設分支沒有宣告",   # 從來沒有宣告過的專案不受影響
    (False, True, False): "照下表,當作預設分支沒有宣告",
    (True, False, False): "擋",
    (True, False, True): "擋",
    (True, True, True): "擋",                                # 順便拿掉宣告的照擋
    (True, True, False): "照下表,當作預設分支是最後一版讀得懂的",
}

# 平台宣告:(預設分支現在, 分支碰過的另一條主線, 分支的來歷裡有過宣告) → 分支最後沒有宣告、又改到這類程式時的答案。分支有宣告的一律「查」。
_CKX_DECL = {
    ("有", "沒碰到", True): "擋",
    ("有", "沒碰到", False): "擋",          # 還沒跟上:先把預設分支合進來(原本是「放」,協調者 2026-12-30 裁定改)
    ("有", "不是自己加的", True): "擋",
    ("有", "不是自己加的", False): "擋",    # 同上
    ("有", "自己加的", True): "擋",
    ("有", "讀不懂", True): "擋",
    ("有", "讀不懂", False): "擋",
    ("拿掉過", "沒碰到", True): "放",
    ("拿掉過", "沒碰到", False): "放",
    ("拿掉過", "不是自己加的", True): "放",  # 只是沿用或帶來的舊值,預設分支已經決定不要
    ("拿掉過", "不是自己加的", False): "放",
    ("拿掉過", "自己加的", True): "擋",      # ★說不清★ 預設分支不要、另一條又自己加上或特意留著
    ("拿掉過", "讀不懂", True): "擋",        # ★說不清★ 另一條往回沒有一版讀得懂
    ("拿掉過", "讀不懂", False): "擋",
    ("沒有過", "沒碰到", False): "放",
    ("沒有過", "不是自己加的", True): "放",  # 另一條自己加過又自己拿掉,預設分支從來沒要求過
    ("沒有過", "不是自己加的", False): "放",
    ("沒有過", "自己加的", True): "擋",
    ("沒有過", "讀不懂", False): "擋",
}
# 只改到測試檔(沒改到這類的正式程式)的分支:來歷裡有過宣告的照上面那張(拿掉就是拿掉);沒有過的一律「放」——還沒跟上的分支不能多擋。

# 會放寬檢查的設定(排除資料夾、宣告成測試的資料夾、自動產生的檔頭):
# (預設分支現在准, 分支跟預設分支最後一次對上時就准, 碰過的另一條主線自己收回了) → 這次用不用。分支自己寫什麼都不影響。
# 「准」問的是那一支檔准不准,不是某一項還在不在:整個資料夾宣告成測試、裡面一塊又改回正式碼,那一塊就是不准。
# 那一版寫壞 → 不准;另一條主線往回都讀不懂 → 當它收回了。平台設定也跟著讀不懂的,先看 _CKX_NOW_BAD。
_CKX_SKIP = {
    (True, True, False): "用",
    (True, True, True): "不用",              # ★說不清★ 照嚴的
    (True, False, False): "不用",            # 還沒跟上,跟上就會用
    (True, False, True): "不用",
    (False, True, False): "不用",            # 預設分支已經收回
    (False, True, True): "不用",
    (False, False, False): "不用",
    (False, False, True): "不用",
}
# git 讀取失敗(重試一次還是失敗)→ 答案。讀設定檔、查歷史:一律擋。讀檔案內容:一律擋,只有不必讀檔就能放的照原表
# (沒有人要求宣告,或只看路徑就知道是測試檔、排除的資料夾)。寫在 _ckx_expect。
# 歷史不完整:→ (答案, 訊息裡要有的補救指令)
_CKX_GAPS = {
    "淺複製": ("擋", "git fetch --unshallow"),
    "分岔點那一版的設定檔讀不到內容": ("擋", "git fetch"),
    "預設分支現在那一版的設定檔讀不到內容": ("擋", "git fetch"),
    "另一條主線中間那一版的設定檔讀不到內容": ("擋", "git fetch"),
}

# ── 判定讀到的每一個輸入 → 表的哪一個維度 ──(跑真的判定時機械記下來的,多讀一個而這裡沒寫就紅:t_choice_ci_inputs_listed)
_CKX_MAINS = frozenset({"分岔點", "預設分支現在", "另一條主線現在", "另一條主線的舊版"})
_CKX_FIELDS = {     # 設定檔的欄位 → (主線的哪幾版會讀, 對到哪個維度)
    "test_profile": (_CKX_MAINS, "平台宣告:decl、decl-swap、decl-nofile"),
    "platforms": (_CKX_MAINS, "平台宣告的另一種寫法:decl-swap"),
    "platforms.*": (_CKX_MAINS, "同上"),
    "platforms.*.profile": (_CKX_MAINS, "同上;寫壞的一種:bad=field"),
    "choice": (_CKX_MAINS, "排除資料夾:skip"),
    "choice.skip_dirs": (_CKX_MAINS, "同上"),
    "choice.skip_dirs.[].dir": (_CKX_MAINS, "同上"),
    "choice.skip_dirs.[].why": (_CKX_MAINS, "寫壞的一種:skip 的 bad=field"),
    "source_sets": (_CKX_MAINS, "宣告成測試的資料夾:set、carve、kind"),
    "source_sets.[].dir": (_CKX_MAINS, "整個資料夾與裡面的一塊:set、carve"),
    "source_sets.[].kind": (_CKX_MAINS, "同一個資料夾改回正式碼:kind"),
    "source_sets.[].why": (_CKX_MAINS, "寫壞的一種:carve 的 bad=field"),
}
_CKX_FIELDS_OFF = {     # 刻意不列成維度的欄位 → 理由
    r"(test|platforms\.\*)\.(exts|file_name_match|method_regex|module_cmds|run_cmd|scaffold_ext|compile_check|coverage|root)|default_platform":
        "怎麼找到測試、怎麼跑測試:只用分支自己那一版(分支會一起改測試),跟主線怎麼分岔無關;主線各版會被讀到是因為先檢查平台那一段寫得對不對",
    r"test": "同上,只是外層",
}
_CKX_FILES = {      # 主線各版裡,設定檔以外還讀了哪些檔 → 維度或不列的理由
    r"\.lumos/config\.json": "上面兩張表",
    r"src/App/G\.cs": "自動產生的檔頭:gen",
    r"\.lumos/vendored\.json|scripts/.*": "不列:Lumos 自己裝進專案的檔免查,只認工具庫那張清單,裡面沒有這三種語言的檔(考題會確認)",
}
_CKX_REFS = {       # 從版本庫問了哪些名字 → 維度或不列的理由
    r"refs/remotes/origin/HEAD": "哪一條是預設分支(流程那一步先設好;認不出來時擋,另有 t_choice_ci_default_branch 那幾支)",
    r"refs/remotes/origin/(main|master)": "另一條主線有沒有、怎麼來:main;名字相近的別條分支:near",
    r"(main|master)@\{upstream\}": "同上,本機追蹤的那一條",
    r"HEAD": "分支頂端",
    r"refs/heads/": "不列:只在專案有好幾個遠端時,拿本機分支的追蹤設定認預設的遠端;雲端給了 --push-remote",
}
_CKX_READERS = {    # 主程式裡直接讀某一版設定檔的函式 → 在這道判定上的是哪個維度,不在的寫理由(新增一支而這裡沒寫就紅)
    "_lumos_config_at_ref": "底層", "_choice_cfg_state": "底層:每一版讀不讀得懂(bad)",
    "_choice_declared_at": "decl", "_choice_skip_dirs_ref": "skip", "_srcset_decl_ref": "set、carve、kind",
    "_choice_platforms_at": "分支自己那一版(_CKX_FIELDS_OFF)", "_vendored_state": "_CKX_FILES 寫了為什麼不列",
    "_review_roles": "不在這條路上:審查角色", "_e2e_config_at": "不在這條路上:實機驗收", "_arch_targets_at": "不在這條路上:目標架構",
    "_arch_legacy_at": "不在這條路上:目標架構的舊檔", "_risk_paths_ref_json": "不在這條路上:敏感路徑分級",
    "_lens_fallback": "不在這條路上:派工鏡頭", "_evidence_pack_config": "不在這條路上:證據包",
}
# 其他維度:哪一條分支=from、join、how;哪一個版本=base、flips、main;跟上了沒=from、join;讀不讀得懂=bad、kind;改到什麼檔=decl 對 decl-tests;git 讀不讀得到=fail。

_CKX_MODES = ("decl", "decl-swap", "decl-nofile", "decl-tests", "skip", "set", "carve", "kind", "gen")


# 每個維度的全部值。組合由程式全部相乘產生,不挑;不可能同時成立的只能用 _CKX_NOT 拿掉,每一條寫理由。
_CKX_DIMS = {
    "mode": _CKX_MODES,
    "base": (0, 1),                 # 兩條主線分岔時有沒有
    "flips": (0, 1, 2),             # 預設分支之後改了幾次
    # 另一條主線怎麼來:None 沒有這條、("own", n) 自己改 n 次、("merge"|"squash", i, n) 把預設分支第 i 版平常合併或整批併進來再自己改 n 次、
    # ("keep", 1) 併了第 1 版但特意留著自己的舊值、("cross", 誰的提交日期早) 互相併過對方
    "main": (None, ("own", 0), ("own", 1), ("own", 2), *((k, i, n) for k in ("merge", "squash") for i in (1, 2) for n in (0, 1)), ("keep", 1), ("cross", "develop"), ("cross", "master")),
    # 哪一版寫壞:"" 都沒有、"base" 兩條主線的共同祖先、("dev", i) 預設分支第 i 版之後那一版、"other-old" 另一條主線中間一版(之後修好)、"other-now" 它現在那一版、"tip" 分支自己
    "bad": ("", "base", ("dev", 0), ("dev", 1), ("dev", 2), "other-old", "other-now", "tip"),
    "kind": ("json", "field"),      # json 整個檔讀不懂、field 只有那一欄寫錯
    "from": ("base", "mid", "develop", "master", "rel", "rel-mid"),    # 分支從哪裡分出去;rel=從 base 分出去的維護線(長期開著、不會合回預設分支),rel-mid 從 mid 分
    "join": ("", "develop", "master"),      # 後來合過哪一條
    "how": ("pr", "push"),          # 合併請求,或直接推到 from 那一條(base、mid 是推功能分支自己)
    "tip": (0, 1),                  # 分支最後有沒有
    "near": (0, 1),                 # 遠端另有名字以主線名開頭的分支:main/1.x;沒有 master 時再加 master/1.x(兩個都有時 git 自己不准同名又當資料夾)
    "fail": ("", "config", "history", "blobs"),     # git 哪一類讀取一直失敗:讀設定檔、查歷史、讀檔案內容
}
_CKX_NOT = (        # (算到哪個維度就判得出來, 理由, 條件)
    ("main", "另一條主線併的那一版,預設分支還沒走到", lambda x: x["main"] and x["main"][0] in ("merge", "squash", "keep") and x["main"][1] > x["flips"]),
    ("main", "預設分支分岔後沒改過,沒有東西可以互相併", lambda x: x["main"] and x["main"][0] == "cross" and not x["flips"]),
    ("bad", "預設分支沒有走到那一版", lambda x: isinstance(x["bad"], tuple) and x["bad"][1] > x["flips"]),
    ("bad", "沒有另一條主線,就沒有它寫壞的版本", lambda x: x["main"] is None and x["bad"] in ("other-old", "other-now")),
    ("kind", "沒有寫壞,就沒有寫壞的種類", lambda x: not x["bad"] and x["kind"] == "field"),
    ("kind", "自動產生的檔頭不是設定欄位,沒有「欄位寫錯」", lambda x: x["mode"] == "gen" and x["kind"] == "field"),
    ("from", "沒有另一條主線,不能從它分出去", lambda x: x["main"] is None and x["from"] == "master"),
    ("from", "預設分支改不到兩次,就沒有中間那一版", lambda x: x["flips"] < 2 and x["from"] in ("mid", "rel-mid")),
    ("join", "沒有另一條主線,不能合它", lambda x: x["main"] is None and x["join"] == "master"),
    ("join", "從哪一條分出去就已經有那一條的內容", lambda x: x["join"] and x["join"] == x["from"]),
    ("join", "維護線的意思就是不跟主線合", lambda x: x["join"] and x["from"].startswith("rel")),
    ("tip", "分支自己那一版寫壞了,就沒有「有沒有」可言", lambda x: x["bad"] == "tip" and x["tip"]),
)


def _ckx_product(only=None, count=None):
    """全部維度相乘、扣掉 _CKX_NOT → 逐個布局(dict)。only={維度: 只要這幾個值};count 給 dict 時記下「全部」「排除」{理由: 幾種}「剩下」。"""
    import math
    dims = {k: [v for v in vs if not only or k not in only or v in only[k]] for k, vs in _CKX_DIMS.items()}
    names, left = list(dims), {}
    for i in range(len(names) - 1, -1, -1):
        left[names[i]] = left[names[i + 1]] * len(dims[names[i + 1]]) if i + 1 < len(names) else 1
    rules = {k: [(why, no) for at, why, no in _CKX_NOT if at == k] for k in names}
    if count is not None:
        count.update({"全部": math.prod(len(v) for v in dims.values()), "排除": {why: 0 for _at, why, _no in _CKX_NOT}, "剩下": 0})

    def walk(i, x):
        if i == len(names):
            if count is not None:
                count["剩下"] += 1
            yield dict(x)
            return
        k = names[i]
        for v in dims[k]:
            x[k] = v
            why = next((w for w, no in rules[k] if no(x)), None)
            if why is None:
                yield from walk(i + 1, x)
            elif count is not None:
                count["排除"][why] += left[k]
        del x[k]
    yield from walk(0, {})


def _ckx_pairs(x):
    """一個布局帶到的每一對(維度, 值)。"""
    kv = list(x.items())
    return {(a, b) for i, a in enumerate(kv) for b in kv[i + 1:]}


def _ckx_pairwise():
    """涵蓋每兩個維度的每一種搭配(排除掉的不算)的布局子集,每次算出來都一樣 → (布局清單, 該涵蓋的搭配)。
    該涵蓋的搭配從全部組合走出來;挑的時候照固定的跳步順序走,一次能補上很多對的先收。"""
    allx = list(_ckx_product({"fail": ("",)}))
    want = set()
    for x in allx:
        want |= _ckx_pairs(x)
    fails = _CKX_DIMS["fail"]
    want |= {(p, ("fail", f)) for a in {a for a, _b in want} | {b for _a, b in want} if a[0] != "fail" for p in [a] for f in fails}
    todo, got, n = set(want), [], len(allx)
    for need in (40, 30, 22, 16, 12, 9, 7, 5, 4, 3, 2, 1):
        for i in range(n):
            if not todo:
                break
            x = allx[i * 7919 % n]
            if need > 1 and i > 4000:
                break
            y = {**x, "fail": fails[len(got) % len(fails)]}
            new = _ckx_pairs(y) & todo
            if len(new) >= need:
                got.append(y)
                todo -= new
    return got, want


def _ckx_main_story(x):
    """另一條主線的來歷 → (現在有沒有, 最後一次從 0 變 1 是不是自己做的, 最後一次從 1 變 0 是不是自己做的, 跟預設分支對到第幾版)。"""
    kind, val, synced = x["main"][0], x["base"], 0
    added = removed = False
    if kind in ("merge", "squash"):
        synced = x["main"][1]
        val = (x["base"] + synced) % 2
    if kind in ("keep", "cross"):       # 併了預設分支改過的那一版,卻特意留著自己的舊值
        return val, bool(val), not val, x["main"][1] if kind == "keep" else 1
    for _ in range(x["main"][-1]):
        val = 1 - val
        added, removed = bool(val), not val
    return val, added, removed, synced


def _ckx_facts(x):
    """布局 → (平台宣告那張表的列, 放寬那張表的列, 預設分支現在寫壞時 _CKX_NOW_BAD 的列或 None)。只看造布局的步驟。
    看平台宣告時,放寬那幾種模式的每一版都有宣告;只有那一欄寫錯的,平台那一段照樣讀得懂。"""
    decl, bad, fl = x["mode"].startswith("decl"), x["bad"], x["flips"]

    def at(i):
        return (x["base"] + i) % 2
    points = {"base": 0, "rel": 0, "mid": 1, "rel-mid": 1, "develop": fl}
    direct = [points[p] for p in (x["from"], x["join"]) if p in points]
    touched = "master" in (x["from"], x["join"])
    val, added, removed, synced = _ckx_main_story(x) if touched else (0, False, False, 0)
    last = max(direct + ([synced] if touched else []))   # 跟預設分支最後一次對上是第幾版
    now_bad = bad == ("dev", fl) or (bad == "base" and fl == 0)

    def row(bad, has, val, added, removed):
        """一件事(平台宣告或放寬的設定)在這個布局的事實。bad 是這件事讀不懂的那一版。"""
        last_bad = (bad == ("dev", last) and last in direct) or (bad == "base" and last == 0)
        lost = touched and bad == "base" and x["main"] == ("own", 0)      # 另一條主線只有那一版寫壞的
        ever = any(has(i) for i in range(1 if bad == "base" else 0, fl + 1))
        had = bool((has(last) and not last_bad) or (touched and not lost and (val or removed)))
        other = "沒碰到" if not touched else "讀不懂" if lost else "自己加的" if val and added else "不是自己加的"
        return ever, other, had, last_bad, lost
    cfg_bad = "" if x["mode"] == "gen" else bad         # 檔頭不寫在設定檔裡,設定檔寫壞不影響它
    _e, _o, _h, last_bad, lost = row(cfg_bad, at, val, added, removed)
    skip = (bool(at(fl)) and not (now_bad and cfg_bad), bool(at(last)) and not last_bad, removed or lost)
    if not decl:        # 平台宣告:每一版都有
        bad, at, (val, added, removed) = bad if x["kind"] == "json" else "", lambda _i: 1, (1, False, False)
    ever, other, had, _lb, lost = row(bad, at, val, added, removed)
    now, nb = "有" if at(fl) else "拿掉過" if ever else "沒有過", None
    if now_bad and bad:
        ours = [at(0)] * (bad != "base") + [at(i) for i in range(1, fl + 1)]        # 預設分支讀得懂的各版
        theirs = (([x["base"] if decl else 1] * (bad != "base") + _ckx_main_values(x)) if touched else [])
        tip = x["tip"] if decl else 1
        fixes = "develop" in (x["from"], x["join"]) or (bad == "base" and fl == 0) or (bad == ("dev", 0) and fl == 0 and x["from"] in ("base", "rel"))
        lastv = ours[-1] if ours else any((*theirs, tip))
        nb = (bool(any((*ours, *theirs, tip)) or x["mode"] == "decl-swap"), fixes, bool(lastv and not tip and any((*ours, *theirs, tip))))      # decl-swap 的每一版都宣告了 Kotlin
        now = "有" if lastv and any(ours) else "拿掉過" if any(ours) else "沒有過"
    return (now, other, had), skip, nb


def _ckx_main_values(x):
    """另一條主線自己那幾版(共同祖先不算)的值。"""
    kind = x["main"][0]
    if kind in ("keep", "cross"):
        return [x["base"]]
    val = (x["base"] + (x["main"][1] if kind != "own" else 0)) % 2
    return ([val] if kind != "own" else []) + [(val + i + 1) % 2 for i in range(x["main"][-1])]


def _ckx_table(x):
    """布局 → 表上的答案(不管 git 讀取失敗)。"""
    mode, (decl, skip, nb) = x["mode"], _ckx_facts(x)
    if nb and _CKX_NOW_BAD[nb] == "擋":
        return "擋"
    if not mode.startswith("decl"):
        return "擋" if x["bad"] == "tip" and x["kind"] == "json" else _CKX_SKIP[skip]     # 分支自己那份讀不懂:主線還要宣告
    if mode == "decl-tests" and (x["tip"] or not decl[2]) and x["bad"] != "tip":
        return "放"
    if mode == "decl-tests" and not decl[2]:
        return "放"
    return "查" if x["tip"] else _CKX_DECL[decl]


def _ckx_expect(x):
    """布局 → 表上的答案。x["out"]:走過出路之後該有的答案(兩種都行的用 / 隔開)。"""
    mode, relax, on, step = x["mode"], not x["mode"].startswith("decl"), (x["base"] + x["flips"]) % 2, x.get("out")
    if not step:
        if x["fail"] in ("config", "history"):
            return "擋"
        a = _ckx_table(x)
        free = (a == "放" and (mode == "decl-tests" or not x["tip"])) or (a == "用" and mode != "gen")      # 沒有人要求宣告、或只看路徑就知道不用查
        return a if not x["fail"] or a == "擋" or free else "擋"
    if step == "back":      # 放寬的設定:這一步照不照用都不會卡住,要處置的行照常處置
        return "用/不用" if relax else "放" if mode == "decl-tests" else "查"
    if step == "drop":
        return {"gen": "沒改到/用", "decl-tests": "放"}.get(mode, "沒改到")      # gen:放回舊的檔頭本身就是改到那支檔
    if step == "done":
        return "用" if relax else "放" if mode == "decl-tests" or not x["tip"] else "查"
    if step == "declare":   # 維護線:在那條分支上補一次預設分支現在的宣告
        return _ckx_table(x) if relax else "放" if mode == "decl-tests" else "查"
    # merge=把預設分支合進來;fix=先把寫壞的主線修好再合進來。之後照同一張表,只是寫壞的那幾格變成讀得懂
    decl, skip, _nb = _ckx_facts(x)
    lost = decl[1] == "讀不懂"
    if relax:
        return _CKX_SKIP[(bool(on), bool(on), skip[2] and not lost)]
    return "放" if mode == "decl-tests" and (on or decl[1] != "自己加的") else "查" if on else _CKX_DECL[("拿掉過", "沒碰到" if lost else decl[1], True)]


_CKX_NOT_READ = ("讀取失敗", "讀不到", "時限用完", "工具沒接好")      # 沒有讓 git 失敗的布局出現這幾種說法 = 擋錯原因


def _ckx_why(x):
    """這個布局的訊息裡一定要有的字(原因與指令;正規式)→ 清單。表上寫「擋」的每一格都有,擋錯原因不能算對。"""
    want, relax, table = _ckx_expect(x), not x["mode"].startswith("decl"), _ckx_table(x)
    if x.get("out"):
        return []
    if x["fail"]:       # 表上本來就擋的,講讀取失敗或原本的原因都對
        return [] if want != "擋" else ["讀取失敗"] if table != "擋" else ["(?s)讀取失敗|" + _ckx_block_why(x)[0].replace("(?s)", "", 1)]
    skip = _ckx_facts(x)[1]
    if table == "擋":
        return _ckx_block_why(x)
    if relax and x["mode"] != "gen":
        now_bad = x["bad"] == ("dev", x["flips"]) or (x["bad"] == "base" and not x["flips"])
        return ["讀不懂", "origin/develop"] if now_bad else ["讀不懂", "origin/master"] if x["bad"] == "base" and x["main"] == ("own", 0) and skip[:2] == (True, True) and skip[2] else []
    return []


def _ckx_block_why(x):
    """表上寫「擋」的布局 → 訊息裡一定要有的原因(第一項)與指令。"""
    decl, _skip, nb = _ckx_facts(x)
    if nb and _CKX_NOW_BAD[nb] == "擋":
        return ["寫壞的設定修好了,但少了", "origin/develop", "宣告補回來"] if nb[1] else ["設定寫壞了,先修好", "origin/develop", "讀不懂"]
    if x["bad"] == "tip":       # 先講自己那一份寫壞了
        return ["讀不懂"]
    if decl[1] == "讀不懂" and decl[0] != "有":
        return ["讀不懂", "origin/master"]
    if decl[0] == "有" and not decl[2]:         # 還沒跟上
        late = ["分出去之後才加的", "git merge origin/develop", r"git checkout origin/develop -- \.lumos/config\.json"]
        # 碰過另一條主線時,git 分不出「這次拿掉」還是「還沒跟上」:兩種說法都對,照做都走得通
        return late if decl[1] == "沒碰到" else ["(?s)" + ".*".join(late) + "|主線上還有.*宣告補回來"]
    if nb and nb[1]:        # 預設分支第一次加設定檔就寫壞、往回沒有讀得懂的版本,宣告是另一條主線的:兩種說法都叫人補回來
        return ["(?s)(主線上還有|寫壞的設定修好了,但少了).*宣告補回來"]
    return ["主線上還有"]


_CKX_WHY = "只有除錯版會編進去,正式版沒有這個資料夾"
_CKX_HEAD = "// <auto-generated>\n// 這支檔由工具產生,不要手改\n// </auto-generated>\n"


def _ckx_files(mode, src):
    """模式 → (改到的檔, 分支寫進去的內容, {版本的值: 那一版要放的檔(值 None=刪掉)})。值:0/1=這件事沒有、有;json、field=兩種寫壞。"""
    cfg = ".lumos/config.json"

    def one(obj):
        return {cfg: obj if obj is None or isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)}

    def sets(*rows):
        return one({**_CS_CFG, "source_sets": [{"dir": d, "kind": k, "why": w} for d, k, w in rows]})
    broken = {"json": one("{寫壞了")}
    if mode.startswith("decl"):
        off, on = {"decl-swap": ({"test_profile": "kotlin-junit"}, {**_CS_BOTH, "default_platform": "api"}), "decl-nofile": (None, _CS_CFG)}.get(mode, ({}, _CS_CFG))
        return "src/App.Tests/MoreTests.cs" if mode == "decl-tests" else "src/App/C.cs", src, {0: one(off), 1: one(on), "field": one({"test_profile": "csharp-xunti"}), **broken}
    if mode == "skip":
        return "app/src/dbg/C.cs", src, {0: one(_CS_CFG), 1: one({**_CS_CFG, "choice": {"skip_dirs": [{"dir": "app/src/dbg", "why": _CKX_WHY}]}}),
                                         "field": one({**_CS_CFG, "choice": {"skip_dirs": [{"dir": "app/src/dbg", "why": "x"}]}}), **broken}
    if mode == "gen":       # 以前就有的檔,主線拿掉或加上檔頭;分支改它、檔頭留著
        old = "namespace App;\n\npublic class G\n{\n}\n"
        return "src/App/G.cs", _CKX_HEAD + src, {0: {**one(_CS_CFG), "src/App/G.cs": old}, 1: {**one(_CS_CFG), "src/App/G.cs": _CKX_HEAD + old}, **broken}
    whole, part = ("src/App", "test", _CKX_WHY), ("src/App/Ship", "main", _CKX_WHY)
    off = {"set": one(_CS_CFG), "carve": sets(whole, part), "kind": sets(("src/App", "main", _CKX_WHY))}[mode]
    return "src/App/Ship/C.cs", src, {0: off, 1: sets(whole), "field": sets(("src/App", "test", "x")), **broken}


_CKX_EARLY = ["develop"]        # 沒有互相併過時共同祖先只有一個,日期先後不影響答案(兩種各抽樣跑過);互相併過的兩種先後都在 main 維度裡


class _CkxRepo:
    """把布局造成真的 git 提交(fast-import 一次灌進同一個專案;一樣的步驟共用提交)。"""

    def __init__(self, mode, src):
        self.mode, self.out, self.memo, self.n, self.when, self.early = mode, [], {}, 0, {}, "develop"
        self.path, self.body, self.put = _ckx_files(mode, src)
        self.root = Path(tempfile.mkdtemp(prefix="gctl-ckx-"))
        _ckd_git(self.root, "init", "-q", "-b", "work")
        homes = ("src/App/C.cs", "app/src/dbg/C.cs", "src/App/Ship/C.cs", "src/App/G.cs")
        seed = _ckd_repo({"src/App/C.cs": src}, homes=homes)       # 借它的圖譜與測試(哪支檔歸誰管、計劃寫了哪些測試)
        self.seed = {f: (seed / f).read_text(encoding="utf-8") for f in _ckd_git(seed, "-c", "core.quotePath=false", "ls-files").splitlines() if f != ".lumos/config.json" and not f.endswith("/C.cs")}
        _ck_cleanup(seed)

    def commit(self, key, parents, val=None, files=None):
        """日期只由布局決定(跟造的先後無關):self.early 那一條主線的提交都比另一條早;git 有兩個以上的共同祖先時,挑哪一個看日期。"""
        name, key = key, (self.early, key, tuple(parents), val, tuple((files or {}).items()))      # 接在誰後面、內容都算進去:只比名字的話,名字少寫一項就會接到別的布局的歷史上
        if key in self.memo:
            return self.memo[key]
        self.n += 1
        body = {f"n/{self.n}.txt": name, **({} if val is None else self.put[val]), **(files or {})}
        late = {"develop": "M", "master": "D"}[self.early]
        self.when[self.n] = when = max((self.when[p] for p in parents), default=1700000000) + (100000 if name[:1] == late else 1)
        self.out.append("" if parents else "reset refs/heads/x\n\n")      # 沒寫上一個的提交會接在同名分支後面,起點要先清掉
        self.out.append(f"commit refs/heads/x\nmark :{self.n}\ncommitter a <a@example.com> {when} +0000\ndata 1\nx\n")
        self.out += [f"{'merge' if i else 'from'} :{p}\n" for i, p in enumerate(parents)]
        for path, text in body.items():
            self.out.append(f"D {path}\n" if text is None else f"M 100644 inline {path}\ndata {len(text.encode('utf-8'))}\n{text}\n")
        self.memo[key] = self.n
        return self.n

    def build(self, x):
        """一個布局 → {develop, master(沒有就空的), start(分支從哪裡來), tip}。x["out"]:照擋下訊息的出路走——
        "merge"=把預設分支合進這條分支;"fix"=先把寫壞的主線修好(另一條寫壞的,修好後合回預設分支)、再把預設分支合進來;"back"=把另一條主線合回預設分支,那一次宣告留著(順便帶進程式改動);
        "drop"=再單獨拿掉宣告;"done"=兩步都進了預設分支,再合進這條分支。"""
        b, fl, main, bad, kind = x["base"], x["flips"], x["main"], x.get("bad"), x.get("kind")
        gen = {self.path: self.put[b][self.path]} if self.mode == "gen" else {}       # 檔頭不在設定檔裡:設定檔寫壞的那一版,那支檔照樣在
        root = self.commit(f"base{b}" + (f"!{kind}" if bad == "base" else ""), [], kind if bad == "base" else b, {**self.seed, **gen})
        cross = main and main[0] == "cross"
        self.early = main[1] if cross else _CKX_EARLY[0]
        line = f"{b}" + (f"/{main}" if cross else "") + (f"!{bad}{kind}" if bad == "base" else "")
        side = self.commit(f"M{line}", [root]) if main else None
        if main and bad == "other-old":
            side = self.commit(f"M{line}/fixed{kind}", [self.commit(f"M{line}/broke{kind}", [side], kind)], b)
        mline = line + (f"!{bad}{kind}" if bad == "other-old" else "")
        dev = [root]
        for i in range(1, fl + 1):
            dev.append(self.commit(f"D{line}/{i}", [dev[-1]], (b + i) % 2))
            if cross and i == 1:
                first = dev[-1]
                dev[-1] = self.commit(f"D{mline}/join", [first, side], (b + 1) % 2)
        clean, seen = list(dev), dev
        if isinstance(bad, tuple):      # 預設分支第 i 版之後多一版寫壞的;後面那幾版接在它上面
            seen, dline = dev[:bad[1] + 1], f"{mline}!{bad}{kind}"
            seen[-1] = self.commit(f"D{dline}/broke", [seen[-1]], kind)
            for i in range(bad[1] + 1, fl + 1):
                seen.append(self.commit(f"D{dline}/{i}", [seen[-1]] + ([dev[1]] if i == 1 and cross else []), (b + i) % 2))
            clean = dev[:bad[1] + 1] + seen[bad[1] + 1:]
        else:
            dline = mline
        now = seen[-1] if fl or isinstance(bad, tuple) else self.commit(f"D{dline}/0", [root])
        if cross:
            side = self.commit(f"M{mline}/join", [side, first], b)
        elif main and main[0] == "keep":
            side = self.commit(f"M{dline}{mline}/keep{main[1]}", [side, clean[main[1]]], b)
        elif main:
            if main[0] != "own":
                side = self.commit(f"M{dline}{mline}/{main[:2]}", [side, clean[main[1]]] if main[0] == "merge" else [side], (b + main[1]) % 2)
            val, mkey = (b + (main[1] if main[0] != "own" else 0)) % 2, f"M{dline if main[0] == 'merge' else ''}{mline}/{main[:-1]}"
            for i in range(main[-1]):
                side = self.commit(f"{mkey}/own{i}", [side], (val + i + 1) % 2)
        if main and bad == "other-now":
            side = self.commit(f"M{dline}{mline}/{main}/broke{kind}", [side], kind)
        at = {"base": seen[0] if bad == ("dev", 0) else root, "mid": seen[1] if fl > 1 else None, "develop": now, "master": side}
        rel = {"rel": "base", "rel-mid": "mid"}.get(x["from"])
        if rel:                         # 維護線:分出去之後自己也有提交
            at[x["from"]] = self.commit(f"R{dline}/{rel}", [at[rel]])
        tag = f"{dline}/{mline}/{main}/{fl}/{bad}{kind}/{x['from']}+{x['join']}={x['tip']}"
        start = tip = at[x["from"]]
        if x["join"]:
            tip = self.commit(f"B{tag}", [tip, at[x["join"]]], None)
        code = {self.path: self.body}
        tip = self.commit(f"T{tag}", [tip], kind if bad == "tip" else x["tip"], code)
        step = x.get("out")
        if step == "fix":
            now = self.commit(f"F{tag}", [now], (b + fl) % 2)
            if bad == "base" and main == ("own", 0) and "master" in (x["from"], x["join"]):
                now = self.commit(f"F{tag}/in", [now, self.commit(f"F{tag}/side", [side], b)], (b + fl) % 2)
        if step == "declare":           # 維護線:照訊息把預設分支現在的設定檔搬進來補一次宣告
            tip = self.commit(f"OD{tag}", [tip], (b + fl) % 2)
        elif step in ("merge", "fix"):
            tip, start = self.commit(f"OT{tag}{step}", [tip, now], (b + fl) % 2, code), now if x["from"] == "develop" else start
        elif step:
            back = self.commit(f"O{tag}", [now, side], 1, code)
            drop = self.commit(f"O{tag}/drop", [back], (b + fl) % 2)
            if step != "done":
                return {"develop": now if step == "back" else back, "master": side, "start": now, "tip": back if step == "back" else drop}
            if self.mode != "gen":      # 帶進預設分支的那支檔先拿掉,分支自己的改動才看得出來(gen 在上一步已經放回舊的內容)
                drop = self.commit(f"O{tag}/clean", [drop], None, {self.path: None})
            tip = self.commit(f"OT{tag}", [tip, drop], x["tip"], code)
            now, start = drop, drop if x["from"] == "develop" else start
        return {"develop": now, "master": side, "start": start, "tip": tip}

    def load(self):
        """灌進 git → {記號: 提交編號}。"""
        r = subprocess.run(["git", "-C", str(self.root), "fast-import", "--quiet", "--export-marks=marks"], input="".join(self.out), text=True, capture_output=True, check=False)
        assert r.returncode == 0, r.stderr[-800:]
        rows = (ln.split() for ln in (self.root / "marks").read_text(encoding="utf-8").splitlines())
        return {int(a[1:]): sha for a, sha in rows}


def _ckx_answer(mode, rc, out):
    """補查印的字 → 擋/放/查(平台宣告)或 用/不用(放寬的設定);認不得就回原文。"""
    if rc == 1 and "沒查成" in out and "自己出錯" not in out:
        return "擋"
    if rc == 1 and "沒有有效處置" in out:
        return "查" if mode.startswith("decl") else "不用"
    if rc == 0 and (mode == "decl-tests" or "沒有宣告 C# 測試平台" in out):
        return "放"
    if rc == 0 and "這次沒有改到" in out:
        return "沒改到"
    if rc == 0 and not mode.startswith("decl") and ("主線設定排除的目錄" in out or "沒有 C# 正式碼" in out or "自動產生" in out):
        return "用"
    return f"?{rc} {out[:400]}"


_CKX_FIXED = re.compile(r"\^?[0-9a-f]{40}(\^\{\w+\})?(:.*)?|[0-9a-f]{40}\.{2,3}[0-9a-f]{40}")


_CKX_KNOWN = re.compile(r"rev-parse --verify -q (?:--end-of-options )?([0-9a-f]{40})\^\{commit\}")


def _ckx_fed(k):
    """這次開子程序餵了什麼輸入 → 內容,沒有餵=None。主程式把輸入寫進暫存檔再接過去(_run_fed),只看 input= 會把不同的輸入當成同一句、拿錯結果。"""
    f = k.get("stdin")
    if k.get("input") is not None or not hasattr(f, "fileno"):
        return k.get("input")
    at = f.tell()
    f.seek(0)
    data = f.read()
    f.seek(at)
    return data


def _ckx_same_git(cmd, data):
    """這個 git 指令的輸出只由寫死的提交編號決定(不問分支名、HEAD、工作目錄)→ 同一個專案裡跑幾次都一樣,可以重用。"""
    if not isinstance(cmd, (list, tuple)) or cmd[:2] != ["git", "-C"]:
        return False
    args = [str(a) for a in cmd[3:]]
    while args[:1] == ["-c"]:
        args = args[2:]
    if args[:1] == ["cat-file"] and args[1:2] and args[1].startswith("--batch"):
        text = data.decode("utf-8", "replace") if isinstance(data, bytes) else data or ""
        return all(re.match(r"[0-9a-f]{40}", ln) for ln in text.splitlines())
    head = args[1:args.index("--")] if "--" in args else args[1:]
    names = [a for a in head if not a.startswith("-")]
    return data is None and args[0] in ("show", "cat-file", "merge-base", "rev-list", "log", "diff", "ls-tree", "rev-parse") and bool(names) and all(_CKX_FIXED.fullmatch(a) for a in names)


def _ckx_same_refs(words, refs):
    """答案只由「設定」或「遠端某一條分支現在指到哪」決定的 git 指令 → 可以重用的鍵;不是這幾種回 None。這個專案沒有本機分支、設定不變、遠端的 HEAD 固定指 develop。"""
    at = {f"refs/remotes/origin/{k}": v for k, v in refs}
    name = re.sub(r"\^\{commit\}$", "", words[-1])
    if words == ("remote",) or words == ("rev-parse", "--is-shallow-repository") or (words[0] == "rev-parse" and name in ("main@{upstream}", "master@{upstream}")) or words[0] == "symbolic-ref":
        return words
    if words[0] == "for-each-ref" and name == "refs/heads/":
        return ("沒有本機分支",)
    if words[0] in ("rev-parse", "for-each-ref") and name.startswith("refs/remotes/origin/"):
        return words, at["refs/remotes/origin/develop"] if name.endswith("/HEAD") else at.get(name), tuple(kv for kv in sorted(at.items()) if kv[0].startswith(name + "/"))
    return None


def _ckx_git_kind(cmd):
    """這支 git 讀的是哪一類(同 fail 維度的值)→ config、history、blobs 或空字串(問分支名、列改動這些)。"""
    args = [str(a) for a in cmd[3:]]
    while args[:1] == ["-c"]:
        args = args[2:]
    if args[:1] in (["show"], ["cat-file"], ["ls-tree"], ["log"], ["rev-list"]) and any(a.endswith(".lumos/config.json") for a in args):
        return "config"
    if args[:1] in (["merge-base"], ["log"], ["rev-list"]):
        return "history"
    return "blobs" if args[:1] == ["cat-file"] and any(a.startswith("--batch") for a in args) else ""


_CKX_FRESH = {}        # 主程式剛載入時每一格的值,另外載入一份全新的抄下來,只抄一次


def _ckx_fresh():
    """主程式剛載入時,哪些格子是空的或還沒算過 → {名字: 值};名字含 CACHE 的不管是什麼值都列。"""
    if not _CKX_FRESH:
        _CKX_FRESH.update({k: v for k, v in vars(_load_lumos_module()).items() if not k.startswith("__") and (v is None or isinstance(v, (dict, list, set))) and (not v or "CACHE" in k)})
    return _CKX_FRESH


def _ckx_forget(m):
    """主程式記住的答案全部忘掉,每一格都放回剛載入時的值。不能一律清成空的:有的格子沒算過時是 None,清成空的會被當成算過了,
    同一個程序裡後面的考題就認不出程式語言(重新分片後踩到)。照剛載入的值放,以後新增的格子也不會踩到。"""
    import copy
    for k, v in _ckx_fresh().items():
        if "CACHE" in k or k == "_SRCSET_DECL_WARNED":
            setattr(m, k, copy.copy(v))
    for f in [f for f in vars(m).values() if callable(getattr(f, "cache_clear", None))]:
        f.cache_clear()


def _ckx_run(mode, layouts, broke=None, raw=None):
    """每個布局真的跑一次 lumos choice-ci → [(布局, 表上的答案, 實際)];該講的原因沒講,實際那一格後面接「·沒講:…」。
    broke(布局, 指令) 回真的那幾支 git 讓它失敗(None=照 fail 維度;回「回 1」時離開碼是 1,跟「沒有」同一個);raw 給清單時收每一次印的全文。"""
    import contextlib
    import copy
    import io
    import types
    src, hit = _ckd_src(1, "k")
    fake, repo = _cs_fake_sg({src: hit, _CKX_HEAD + src: [_choice_hit(_CKX_HEAD + src, "CS-1", "a1 > b1", mv={"A": "a1", "B": "b1"})]}), _CkxRepo(mode, src)

    def go(m):
        got, kept, here, real, state = [], {}, {}, subprocess.run, {}
        tool = str(Path(_ckd_git(repo.root, "--exec-path")) / "git")      # 直接叫真的 git、不複製整個大程序去開它,一次快好幾倍

        def run(cmd, *a, **k):
            """只省時間:寫死提交編號的整個專案重用;問遠端某一條分支的,那條分支指到同一個提交就重用;其他只在同一個布局裡重用(判定不會改到分支)。"""
            if a or not isinstance(cmd, (list, tuple)) or cmd[:1] != ["git"]:
                return real(cmd, *a, **k)
            lost = broke(state["x"], tuple(map(str, cmd[3:]))) if broke else state["fail"] and _ckx_git_kind(cmd) == state["fail"]
            if lost:
                none = "" if k.get("text") or k.get("encoding") else b""
                return subprocess.CompletedProcess(cmd, 1 if lost == "回 1" else 128, none, none)
            hit = _CKX_KNOWN.fullmatch(" ".join(map(str, cmd[3:])))
            if hit and hit[1] in known:         # 「這個編號是不是一個提交」:灌完就整批問過 git 了
                return subprocess.CompletedProcess(cmd, 0, *((hit[1] + "\n", "") if k.get("text") else (f"{hit[1]}\n".encode(), b"")))
            fed = _ckx_fed(k)
            key = (tuple(map(str, cmd)), fed, k.get("text"), k.get("encoding"), k.get("errors"))
            on = _ckx_same_refs(key[0][3:], state["refs"])
            box, key = (kept, key) if _ckx_same_git(cmd, fed) else (kept, (key[1:], on)) if on else (here, key)
            if key not in box:
                r = real([tool, *cmd[1:]], **{"close_fds": False, **k})
                if r.returncode not in (0, 1, 128):
                    return r
                box[key] = r
            return box[key]

        def once(name):             # 每個布局答案都一樣的,只算一次:這段歷史有沒有工具庫裝進來的檔(沒有)、語法樹工具能不能用
            box, f = {}, getattr(m, name)
            setattr(m, name, lambda *a, **k: box.setdefault(0, None) or box.__setitem__(0, f(*a, **k)) or box[0])
            return name, f
        scan, seen = m._choice_scan_one, {}

        def scan_one(exe, cfg, tmp, name, rel, text, timeout, lang="kotlin"):        # 掃描結果只看檔案內容(這裡的語法樹工具本來就是假的)
            if (rel, text, lang) not in seen:
                seen[(rel, text, lang)] = scan(exe, cfg, tmp, name, rel, text, timeout, lang=lang)
            return copy.deepcopy(seen[(rel, text, lang)])
        m._choice_scan_one = scan_one
        saved = [("_choice_scan_one", scan)] + [once(x) for x in (() if broke else ("_vendored_range_states", "_choice_sample_check", "_choice_sg_version"))]
        subprocess.run = run
        try:
            for x, at in built:
                sha = {k: ids[v] for k, v in at.items() if v}
                dst = {"develop": "develop", "master": "master", "rel": "release/1.x", "rel-mid": "release/1.x"}.get(x["from"], "feat") \
                    if x["how"] == "push" and x.get("out") not in ("back", "drop") else ""      # 出路的前兩步各自是一個進預設分支的合併請求
                refs = {"develop": sha["develop"], **({"master": sha["master"]} if x["main"] else {}), **({"release/1.x": sha["start"]} if x["from"].startswith("rel") else {}),
                        **({dst: sha["tip"]} if dst else {}),
                        **({n: sha["develop"] for n in ("main/1.x", *(() if x["main"] else ("master/1.x",)))} if x["near"] else {})}
                rows = sorted(refs.items())
                if tuple(rows) != state.get("refs"):
                    top = repo.root / ".git/refs/remotes/origin"        # 直接寫 git 自己的分支檔(每條一個檔、內容是編號),比叫 update-ref 快二十倍
                    for k, _v in state.get("refs") or ():
                        (top / k).unlink()
                        if "/" in k:            # master/1.x 的資料夾不拿掉,就放不下 master 那一支檔
                            (top / k).parent.rmdir()
                    for k, v in rows:
                        (top / k).parent.mkdir(parents=True, exist_ok=True)
                        (top / k).write_text(v + "\n", encoding="utf-8")
                (repo.root / ".git/HEAD").write_text(sha["tip"] + "\n", encoding="utf-8")
                state.update(refs=tuple(rows), fail="" if x.get("out") else x["fail"], x=x)
                _ckx_forget(m)          # 每個布局都忘掉:不准拿前一個布局記住的內容頂替這一次的 git 失敗
                here.clear()
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                    rc = m.cmd_choice_ci(types.SimpleNamespace(cci_repo=str(repo.root), cci_diff=f"{sha['start'] if dst else _CKC_ZERO}..{sha['tip']}", cci_push_remote="origin",
                                                                cci_pushed_ref=f"refs/heads/{dst}" if dst else "refs/pull/1/merge"))
                out = buf.getvalue()
                if raw is not None:
                    raw.append(out)
                miss = [w for w in _ckx_why(x) if not re.search(w, out)] + ([] if x["fail"] and not x.get("out") or broke else [f"多講 {w}" for w in _CKX_NOT_READ if w in out])
                got.append((x, _ckx_expect(x), _ckx_answer(mode, rc, out) + (f"·沒講:{miss}" if miss else "")))
        finally:
            subprocess.run = real
            for name, f in saved:
                setattr(m, name, f)
            _ckx_forget(m)              # 臨時專案的答案不留給後面的考題
        return got
    try:
        built = [(x, repo.build(x)) for x in layouts]
        ids = repo.load()
        rows = subprocess.run(["git", "-C", str(repo.root), "cat-file", "--batch-check"], input="\n".join(ids.values()), text=True, capture_output=True, check=True).stdout.splitlines()
        known = {ln.split()[0] for ln in rows if ln.split()[1:2] == ["commit"]}
        _ckd_git(repo.root, "remote", "add", "origin", "https://example.invalid/x.git")
        _ckd_git(repo.root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/develop")
        return _cs_run(repo.root, fake, go)[0]
    finally:
        _ck_cleanup(repo.root, fake)


# 只有它們會紅的布局(逐處改壞時,用窮舉的結果機械找出來的)
_CKX_ALSO = (
    {"mode": "decl", "base": 0, "flips": 2, "main": ("merge", 1, 0), "from": "base", "join": "master"},     # 沿用的舊值不算另一條自己加上的
    {"mode": "skip", "base": 1, "flips": 2, "main": ("own", 1), "from": "develop", "join": "master", "tip": 1, "bad": "base", "kind": "field"},   # 共同祖先寫壞時另一條的收回要算
    {"mode": "skip", "base": 0, "flips": 1, "main": ("own", 1), "from": "develop", "join": "master", "tip": 1, "bad": ("dev", 0)},     # 原本就有才談得上收回過
    {"mode": "carve", "base": 1, "flips": 1, "main": ("keep", 1), "from": "rel", "how": "push"},             # 預設分支後來改回正式碼的一塊要算
    {"mode": "gen", "base": 1, "flips": 0, "main": ("own", 1), "from": "master", "join": "develop", "bad": "other-old"},     # 自動產生的檔頭也看另一條主線收回過
    {"mode": "decl-tests", "base": 0, "flips": 1, "main": ("keep", 1), "from": "base"},                       # 還沒跟上、但只改測試檔的照放
    {"mode": "decl-tests", "base": 1, "flips": 2, "main": ("own", 1), "from": "base", "join": "master", "bad": "base", "how": "push"},     # 另一條主線宣告過又收回,來歷就算有宣告
)
_CKX_PLAIN = {"base": 0, "flips": 0, "main": None, "bad": "", "kind": "json", "from": "base", "join": "", "how": "pr", "tip": 0, "near": 0, "fail": ""}


def _ckx_picks():
    """常駐考題跑的布局:①每兩個維度的每一種搭配都有的子集;②平台宣告、放寬、預設分支寫壞三張表的每一列各一個;③_CKX_ALSO。"""
    pick = {}
    for md in ("decl", "decl-tests", "skip", "carve"):
        for x in _ckx_product({"mode": (md,), "fail": ("",)}):
            f = _ckx_facts(x)
            for i in ((0, 2) if md.startswith("decl") else (1, 2)):
                if f[i] and (i == 2 or not x["tip"]):
                    pick.setdefault((md, i, f[i]), x)
    return [*_ckx_pairwise()[0], *pick.values(), *({**_CKX_PLAIN, **x} for x in _CKX_ALSO)], pick


def _ckx_every(part, parts):
    """常駐考題的本體:挑出來的布局分幾份跑(只為了每支測試都短),跟表比。"""
    rows = _ckx_picks()[0]
    for mode in _CKX_MODES[part::parts]:
        mine = [x for x in rows if x["mode"] == mode]
        got = _ckx_run(mode, mine)
        check(f"S3 {mode} 該跑的都跑到了", len(got) == len(mine) > 0, f"{len(got)}/{len(mine)}")
        solo = [r for r in got if r[0]["main"] and r[0]["main"][0] == "cross"][:2] + got[-1:]      # 整批跑會共用提交與 git 結果:抽幾格單獨跑,答案要一樣
        check(f"S3 {mode} 單獨跑跟整批跑一樣", solo == [_ckx_run(mode, [r[0]])[0] for r in solo], str(solo))
        odd = [x for x, want, real in got if x["fail"] and want in ("放", "用") and real == "擋"]      # 沒有失敗時本來就照嚴的(已知會多擋的布局)→ 失敗了也擋,不算不合
        strict = {tuple(x.values()) for x, (_y, _w, real) in zip(odd, _ckx_run(mode, [{**x, "fail": ""} for x in odd]) if odd else (), strict=True) if real in ("擋", "不用")}
        for x, want, real in got:
            if tuple(x.values()) in strict:
                want = "擋"
            check(f"S3 {mode} {'·'.join(str(v) for k, v in x.items() if k != 'mode')} → {want}", real == want, f"{x}\n{_ckx_facts(x)}\n{real}")


def t_choice_ci_layouts_a():
    """[雲端補查 S3] 預期表:每兩個維度的每一種搭配、表的每一列,都用真的 git 專案跑一次。四支合起來是全部九種模式。
    全部組合跑過的結果在卷證(t_choice_ci_layouts_counted 核對數量)。翻紅釘:另一條主線自己加上的不算 → 「擋」那幾列紅。"""
    _ckx_every(0, 4)


def t_choice_ci_layouts_b():
    """[雲端補查 S3] 同上。翻紅釘:預設分支設定寫壞時,只改測試檔的分支照放 → decl-tests 那幾列紅。"""
    _ckx_every(1, 4)


def t_choice_ci_layouts_c():
    """[雲端補查 S3] 同上。翻紅釘:不看預設分支現在那一版 → 「不用」那幾列紅。"""
    _ckx_every(2, 4)


def t_choice_ci_layouts_d():
    """[雲端補查 S3] 同上。翻紅釘:git 讀取失敗當成沒有紀錄 → fail 那幾列紅。"""
    _ckx_every(3, 4)
    # 造布局時一樣的步驟共用提交:名字相近的兩種歷史放在同一批,各自要接在自己的歷史上(以前共用的代號少比一項,後面那種接到前面那種的歷史)
    x = {**_CKX_PLAIN, "mode": "decl", "base": 1, "flips": 2, "main": ("cross", "develop"), "from": "mid"}
    pair = [x, {**x, "bad": "other-old"}]
    alone = [_ckx_run("decl", [y])[0] for y in pair]
    check("S3 同一批裡歷史相近的布局,答案跟各自單獨跑一樣", _ckx_run("decl", pair) == alone and all(w == r for _x, w, r in alone), str(alone))


def t_choice_ci_layouts_leave_no_fake_answers():
    """跑完布局之後,主程式記住的每一格都不能變成「看起來算過、其實是空的」:後面的考題跟它在同一個程序裡。
    應抓到的錯:整批清成空的(沒算過時是 None 的那格,清完被當成算過,C# 與 Kotlin 都認不出來);布局之間或跑完沒忘掉;別的考題對這種格子直接清空。"""
    import copy
    m = _load_lumos_inproc()
    fresh, asked, stale = _ckx_fresh(), copy.deepcopy(m._stack_guess()), []       # 抄一份:跟主程式共用同一份的話,被清空時會一起變空,比不出來

    class Leave(list):
        """每個布局一跑完就在主程式的記憶裡留一筆;下一個布局跑完時看那一筆還在不在。"""

        def append(self, out):
            stale.append("上一個布局留的" in m._DRIFT_LS_CACHE)
            m._DRIFT_LS_CACHE["上一個布局留的"] = out
    unset = [k for k, v in fresh.items() if v is None]
    check("★前置★ 找得到「沒算過時是 None」的格子,而且那一格已經先算過", "_STACK_GUESS_CACHE" in unset and m._STACK_GUESS_CACHE == asked and {".cs", ".kt"} <= asked.keys(), str(unset))
    had = {k for k in unset if getattr(m, k) is not None and not getattr(m, k)}         # 前面的考題留下的不算這一次的
    got = _ckx_run("decl", [{**_CKX_PLAIN, "mode": "decl"}, {**_CKX_PLAIN, "mode": "decl", "base": 1}], raw=Leave())
    check("布局之間忘掉了上一個留的", stale == [False, False], str(stale))
    check("★前置★ 布局真的跑了、答案照表", len(got) == 2 and all(want == real for _x, want, real in got), str(got))
    fake = {k: repr(getattr(m, k)) for k in unset if getattr(m, k) is not None and not getattr(m, k) and k not in had}
    check("沒有一格從「沒算過」變成「算過但是空的」", not fake, str(fake))
    left = {k: repr(getattr(m, k))[:80] for k, v in fresh.items() if "CACHE" in k and getattr(m, k) != v}
    check("名字含 CACHE 的每一格都回到剛載入時的值", not left, str(left))
    check("後面的考題照樣認得出 C# 與 Kotlin", m._stack_guess() == asked, str(m._stack_guess())[:200])
    cleared = {k for k in re.findall(r"\._([A-Z][A-Z0-9_]*)\.clear\(\)", _suite_text()) if fresh.get("_" + k, 0) is None}
    check("沒有別的考題對「沒算過時是 None」的格子直接清空", not cleared, str(sorted(cleared)))


_CKX_RECORD = "governance/eval/choice_ci_layouts.json"      # 全部組合跑過一次的數字(在本機跑,太久不放常駐)。不放審查證據資料夾:雲端跑測試時不取出審查證據,讀那邊會找不到檔


def _ckx_must(x):
    """要全部跑的那一組:沒有 master,或遠端有名字相近的分支(第十一輪修的是「有沒有這條分支」的判斷,只有這兩種會受影響)。"""
    return x["main"] is None or bool(x["near"])


def t_choice_ci_layouts_counted():
    """[雲端補查 S3] 組合不准手挑:應有的組合數(全部相乘扣掉有理由的排除)要等於卷證裡跑到的加上沿用上一次全跑的,每一條排除各拿掉幾種也要相同;常駐子集涵蓋每兩個維度的每一種搭配。
    沿用的那些另外抽樣,修前修後的答案要完全相同(協調者 2026-12-31 第十一輪裁定)。判準來源:協調者 2026-12-30 第十輪裁定。
    翻紅釘:維度多一個值、多一條排除而沒有重跑 → 紅。"""
    count, must = {}, 0
    for x in _ckx_product(count=count):
        must += _ckx_must(x)
    check("S3 剩下的 = 全部相乘 − 排除", count["剩下"] == count["全部"] - sum(count["排除"].values()), str(count))
    check("S3 每一條排除都真的有拿掉東西", all(count["排除"].values()), str(count["排除"]))
    print("  布局:" + json.dumps(count, ensure_ascii=False))
    rec = json.loads((Path(GRAPHCTL).resolve().parents[1] / _CKX_RECORD).read_text(encoding="utf-8"))
    check("S3 卷證跑的就是現在這一組維度", rec["應有"] == count, f"{rec['應有']}\n{count}")
    now, kept = rec["這次全跑"], rec["沿用上一次全跑"]
    check("S3 要全跑的那一組:應有 = 實際跑到,一格不少", now["跑到"] == now["不重複"] == must > 0, f"{must} {now}")
    check("S3 沿用的加上全跑的 = 全部", kept["幾種"] + must == count["剩下"], f"{must} {kept} {count['剩下']}")
    check("S3 沿用的有抽樣重跑,修前修後答案都一樣", kept["抽樣"] > 10000 and kept["修前修後不同"] == 0, str(kept))
    check("S3 漏擋是 0", now["漏擋"] == kept["上次漏擋"] == kept["抽樣漏擋"] == 0, str(rec))
    got, want = _ckx_pairwise()
    have = set().union(*(_ckx_pairs(x) for x in got))
    check("S3 常駐子集涵蓋每一種兩兩搭配", want <= have, str(sorted(map(str, want - have))[:5]))
    pick = _ckx_picks()[1]
    rows = {i: {k[2] for k in pick if k[1] == i} for i in (0, 1, 2)}
    for i, name, table in ((0, "平台宣告", _CKX_DECL), (1, "放寬", _CKX_SKIP), (2, "預設分支寫壞", _CKX_NOW_BAD)):
        check(f"S3 {name}那張表的每一列都走得到、也沒有走到表上沒寫的", rows[i] == set(table), f"沒走到 {set(table) - rows[i]} 沒寫 {rows[i] - set(table)}")


# 已知會多擋的布局(表說「放」「用」,實際照嚴的),每一種各一個:另一條主線自己那邊改過這個設定,跟「自己加上、自己收回」在 git 裡分不出來。
# 欄位:(模式, base, 另一條主線, 分支從哪裡分出去, 後來合過哪一條, 寫壞的版本)
_CKX_STUCK = (
    ("decl", 0, ("squash", 1, 0), "base", "master", ""), ("decl", 0, ("squash", 1, 0), "base", "master", "base"), ("decl", 0, ("merge", 1, 0), "master", "", "other-old"),
    ("skip", 1, ("own", 2), "base", "master", ""), ("skip", 1, ("merge", 1, 0), "develop", "master", "other-old"), ("skip", 1, ("squash", 1, 0), "develop", "master", ""),
    ("skip", 1, ("cross", "master"), "develop", "master", ""), ("carve", 1, ("own", 2), "base", "master", ""), ("gen", 1, ("own", 2), "base", "master", ""),
)


def t_choice_ci_layouts_exits():
    """[雲端補查 S8] 擋下訊息給的路真的走得通:已知會多擋的布局各走三步(合回預設分支、單獨拿掉、合進分支);還沒跟上的把預設分支合進來;
    維護線在自己那條補一次宣告;預設分支設定寫壞的先修好再合。照訊息上的指令逐字跑的在 t_choice_ci_exit_commands。
    翻紅釘:合進來之後還是當成還沒跟上 → 對應那條紅。"""
    todo = {}
    for mode, base, main, start, join, bad in _CKX_STUCK:
        x = {**_CKX_PLAIN, "mode": mode, "base": base, "flips": 2, "main": main, "from": start, "join": join, "bad": bad}
        todo.setdefault(mode, []).extend([x, *({**x, "out": s} for s in ("back", "drop", "done"))])
    seen = set()
    for x in _ckx_product({"mode": ("decl",), "tip": (0,), "fail": ("",), "kind": ("json",)}):
        step = _ckx_exit(x)
        key = (step, _ckx_facts(x)[0], _ckx_facts(x)[2], x["from"].startswith("rel"))
        if step and key not in seen:
            seen.add(key)
            todo["decl"].append({**x, "out": step})
    for mode, rows in todo.items():
        for x, want, real in _ckx_run(mode, rows):
            if x.get("out"):
                check(f"S8 {mode} 走 {x['out']} → {want}", real in want.split("/"), f"{x}\n{real}")
            else:
                check(f"S8 {mode} 已知會多擋的還在(不再多擋就從 _CKX_STUCK 與說明拿掉)", (want, real) in (("放", "擋"), ("用", "不用")), f"{x}\n{want}\n{real}")


def _ckx_exit(x):
    """表上該擋(或照嚴的)的布局,訊息叫人走哪一條路 → merge、declare、fix 或空字串(把宣告補回來、照查就好這種不必另外走)。"""
    (now, other, had), _skip, nb = _ckx_facts(x)
    if x["bad"] == "tip" or x["fail"] or _ckx_table(x) not in ("擋", "不用"):
        return ""
    if nb and nb[0] and not nb[1]:
        return "fix"
    if nb:
        return ""
    if other == "讀不懂" and now != "有":
        return "fix"
    if x["mode"].startswith("decl") and now == "有" and not had:
        return "declare" if x["from"].startswith("rel") else "merge"
    return ""


class _CkxCfg(dict):
    """會記帳的設定物件:判定從哪一版(ver)問了哪個欄位,記進 seen。清單裡的寫成 []、platforms 底下的平台名寫成 *。"""

    def __init__(self, d, ver, seen, at=()):
        super().__init__(d)
        self.ver, self.seen, self.at = ver, seen, at

    def _wrap(self, v, at):
        return _CkxCfg(v, self.ver, self.seen, at) if isinstance(v, dict) else [self._wrap(x, (*at, "[]")) for x in v] if isinstance(v, list) else v

    def _note(self, k, v):
        at = (*self.at, "*" if self.at == ("platforms",) else str(k))
        self.seen.add((self.ver, ".".join(at)))
        return self._wrap(v, at)

    def get(self, k, default=None):
        return self._note(k, dict.get(self, k, default))

    def __getitem__(self, k):
        return self._note(k, dict.__getitem__(self, k))

    def __contains__(self, k):
        self._note(k, None)
        return dict.__contains__(self, k)

    def items(self):
        return [(k, self._note(k, v)) for k, v in dict.items(self)]

    def values(self):
        return [v for _k, v in self.items()]


def _ckx_inputs(form):
    """真的跑一次補查,記下它讀了什麼 → (離開碼與字, {(哪一版, 欄位)}, {(哪一版, 檔)}, {分支名})。form:keep 分支留著宣告、gone 分支拿掉、multi 多平台寫法(兩種可以接起來寫)。"""
    from unittest import mock
    src, hit = _ckd_src(1, "k")
    gen = _CKX_HEAD + src
    fake, root, top = _cs_fake_sg({src: hit, gen: [_choice_hit(gen, "CS-1", "a1 > b1", mv={"A": "a1", "B": "b1"})]}), _ckd_repo({"src/App/C.cs": src}), Path(tempfile.mkdtemp(prefix="gctl-ckx-"))
    plat, name, fields, files, refs = _CS_BOTH if "multi" in form else _CS_CFG, {}, set(), set(), set()

    def cfg(tag, drop=False):
        return json.dumps({**({} if drop else plat), "choice": {"skip_dirs": [{"dir": "app/src/dbg", "why": _CKX_WHY}]}, "source_sets": [{"dir": "app/src/tk", "kind": "test", "why": _CKX_WHY}], "zz": tag})

    def put(tag, at="", **more):
        if at:
            _ckd_git(root, "checkout", "-q", "--detach", at)
        sha = _ckd_put(root, {".lumos/config.json": cfg(tag, tag == "分支頂端" and "gone" in form), **more})
        name[sha] = tag
        return sha

    def ver(word):
        return next((tag for sha, tag in name.items() if word.lstrip("^").startswith(sha)), None)
    loads, real = json.loads, subprocess.run

    def spy_loads(t, *a, **k):
        d = loads(t, *a, **k)
        return _CkxCfg(d, d["zz"], fields) if type(d) is dict and "zz" in d else d

    def spy_run(cmd, *a, **k):
        if isinstance(cmd, (list, tuple)) and cmd[:1] == ["git"]:
            data = _ckx_fed(k) or ""
            words = [str(x) for x in cmd[3:]] + (data.decode("utf-8", "replace") if isinstance(data, bytes) else data).splitlines()
            files.update((ver(w), w.partition(":")[2]) for w in words if ver(w) and ":" in w)
            refs.update(re.sub(r"\^\{\w+\}$", "", w) for w in words if re.match(r"refs/|HEAD\b|.*@\{", w) and ver(w) is None)
        return real(cmd, *a, **k)
    try:
        feat = _ckd_git(root, "rev-parse", "HEAD")
        fork = put("分岔點", "main", **{"src/App/G.cs": _CKX_HEAD})
        now = put("預設分支現在")
        put("另一條主線的舊版", fork)
        side = put("另一條主線現在")
        _ckd_git(root, "merge", "-q", "--no-verify", "-s", "ours", "-m", "x", feat)
        _ckd_git(root, "checkout", feat, "--", "docs", "tests", "src/App.Tests")
        tip = put("分支頂端", **{"src/App/C.cs": src, "app/src/dbg/D.cs": src, "app/src/tk/T.cs": src, "src/App/G.cs": gen})
        _ckd_git(root, "remote", "add", "origin", "https://example.invalid/x.git")
        for br, at in (("develop", now), ("master", side)):
            _ckd_git(root, "update-ref", f"refs/remotes/origin/{br}", at)
        _ckd_git(root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/develop")
        (root / ".lumos/config.json").write_text(cfg("工作目錄", "gone" in form), encoding="utf-8")
        with mock.patch.object(json, "loads", spy_loads), mock.patch.object(subprocess, "run", spy_run):
            got = _ckc_ci(root, fake, tip=tip, ref="refs/pull/1/merge")
        return got, fields, files, refs
    finally:
        _ck_cleanup(root, fake, top)


def t_choice_ci_inputs_listed():
    """[雲端補查 S3] 判定讀到的每一個輸入都在窮舉表的清單裡:設定檔每一版的每個欄位、別的版本的檔、問的分支名、直接讀某一版設定檔的函式。
    判準來源:協調者 2026-12-30(維度不靠人想)。看得到的是這三種跑法走過的地方;沒走到的由「哪些函式讀設定檔」那一條補。
    翻紅釘:判定多讀一個設定欄位、多讀主線某一版的一個檔、多一支讀設定檔的函式 → 對應那條紅。"""
    import ast
    seen, files, refs = set(), set(), set()
    for form, want in (("keep", "沒有有效處置"), ("gone", "沒查成"), ("multi", "選擇點"), ("multi-gone", "沒查成")):
        (rc, out), a, b, c = _ckx_inputs(form)
        check(f"S3 前提:{form} 這一次真的判到底", want in out and "自己出錯" not in out, f"{rc}\n{out}")
        seen, files, refs = seen | a, files | b, refs | c

    def off(field):
        return any(re.fullmatch(rx, field) for rx in _CKX_FIELDS_OFF)
    main = {(v, f) for v, f in seen if v in _CKX_MAINS}
    check("S3 從主線各版讀的設定欄位都對到一個維度或寫了理由", all(v in _CKX_FIELDS.get(f, ((),))[0] or off(f) for v, f in main), str(sorted(x for x in main if x[0] not in _CKX_FIELDS.get(x[1], ((),))[0] and not off(x[1]))))
    check("S3 清單上的欄位都真的讀到(過期的要拿掉)", set(_CKX_FIELDS) <= {f for _v, f in main}, str(set(_CKX_FIELDS) - {f for _v, f in main}))
    mine = {f for v, f in seen if v in ("分支頂端", "工作目錄")}
    check("S3 分支自己寫的放寬設定一個都沒讀", mine and not [f for f in mine if f.startswith(("choice", "source_sets"))], str(sorted(mine)))
    check("S3 分支自己那一版讀的欄位也都在清單上", all(f in _CKX_FIELDS or off(f) for f in mine), str(sorted(f for f in mine if f not in _CKX_FIELDS and not off(f))))
    old = {f for v, f in files if v in _CKX_MAINS}
    check("S3 從主線各版讀的檔都在清單上", old and all(any(re.fullmatch(rx, f) for rx in _CKX_FILES) for f in old), str(sorted(f for f in old if not any(re.fullmatch(rx, f) for rx in _CKX_FILES))))
    check("S3 不列的那一類真的沒有這三種語言的檔", not [f for f in old if f.lower().endswith((".cs", ".kt", ".swift")) and f != "src/App/G.cs"], str(sorted(old)))
    check("S3 問過的分支名都在清單上", refs and all(any(re.fullmatch(rx, r) for rx in _CKX_REFS) for r in refs), str(sorted(r for r in refs if not any(re.fullmatch(rx, r) for rx in _CKX_REFS))))
    tree = ast.parse(Path(GRAPHCTL).read_text(encoding="utf-8"))
    readers = {f.name for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) for c in ast.walk(f)
               if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id in ("_lumos_config_at_ref", "_json_at_ref")}
    check("S3 直接讀某一版設定檔的函式都在清單上", readers == set(_CKX_READERS), f"沒列 {readers - set(_CKX_READERS)} 過期 {set(_CKX_READERS) - readers}")


def t_choice_ci_mains_split():
    """[雲端補查 S3] 列舉走不到的兩種:①兩條主線把同一個資料夾一條宣告成測試、一條宣告成正式碼 → 說不清,照嚴的查;
    ②被強制推送蓋掉的舊值是預設分支以前寫壞的那一版 → 預設分支已經修好也已經拿掉宣告,不擋。判準來源:協調者 2026-12-30 的兩句規則。
    翻紅釘:同一個資料夾兩種說法時讓測試的先算 → ①紅;預設分支自己的舊版也拿來當另一條主線的意見 → ②紅。"""
    src, hit = _ckd_src(1, "k")
    fake, root, v = _cs_fake_sg({src: hit}), _ckd_repo({"src/App/C.cs": src}, homes=("src/App/C.cs", "src/App/Ship/C.cs")), {}

    def put(name, at, cfg, **more):
        _ckd_git(root, "checkout", "-q", "--detach", at)
        v[name] = _ckd_put(root, {".lumos/config.json": cfg if isinstance(cfg, str) else json.dumps(cfg), "n.txt": name, **more})
        return v[name]

    def kind(k):
        return {**_CS_CFG, "source_sets": [{"dir": "src/App/Ship", "kind": k, "why": _CKX_WHY}]}

    def ci(develop, master, **kw):
        for br, at in (("develop", develop), ("master", master)):
            _ckd_git(root, "update-ref", f"refs/remotes/origin/{br}", at)
        return _ckc_ci(root, fake, **kw)
    try:
        feat = _ckd_git(root, "rev-parse", "HEAD")
        fork = put("fork", "main", _CS_CFG)
        dev, side = put("dev", fork, kind("test")), put("side", fork, kind("main"))
        _ckd_git(root, "remote", "add", "origin", "https://example.invalid/x.git")
        _ckd_git(root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/develop")
        _ckd_git(root, "checkout", "-q", "--detach", dev)
        _ckd_git(root, "merge", "-q", "--no-verify", "-s", "ours", "-m", "x", side)
        _ckd_git(root, "checkout", feat, "--", "docs", "tests", "src/App.Tests")
        tip = _ckd_put(root, {"src/App/Ship/C.cs": src})
        rc, out = ci(dev, dev, tip=tip, ref="refs/pull/1/merge")
        check("S3 ★對照★ 只有預設分支的說法(測試資料夾)→ 不用查", rc == 0 and "沒有 C# 正式碼" in out, out)
        rc, out = ci(dev, side, tip=tip, ref="refs/pull/1/merge")
        check("S3 兩條主線對同一個資料夾說法相反 → 照查", rc == 1 and "沒有有效處置" in out, out)

        one = put("one", fork, _CS_CFG)
        broken = put("broken", one, "{寫壞了")
        off = put("off", broken, "{}")
        tip = put("tip", one, "{}", **{"src/App/C.cs": src})
        rc, out = ci(off, tip, old=broken, tip=tip, ref="refs/heads/master")
        check("S3 蓋掉的舊值是預設分支以前寫壞的那一版 → 不擋", rc == 0 and "沒有宣告" in out, out)
        rc, out = ci(one, tip, old=broken, tip=tip, ref="refs/heads/master")
        check("S3 ★對照★ 預設分支現在還有宣告 → 擋", rc == 1 and "主線上還有" in out, out)
    finally:
        _ck_cleanup(root, fake)


def t_choice_ci_history_gaps():
    """[雲端補查 S3] 歷史不完整(_CKX_GAPS):淺複製、某一版設定檔的內容不在這個複本裡 → 擋,訊息有補救指令;不當成「那一版沒有設定檔」。
    判準來源:協調者 2026-12-30。翻紅釘:讀不到內容的當成沒有設定檔 → 後三條紅。"""
    src, hit = _ckd_src(1, "k")
    fake, root, top = _cs_fake_sg({src: hit}), _ckd_repo({"src/App/C.cs": src}), Path(tempfile.mkdtemp(prefix="gctl-ckx-"))
    v = {}

    def put(name, at, **more):
        _ckd_git(root, "checkout", "-q", "--detach", at)
        v[name] = _ckd_put(root, {".lumos/config.json": json.dumps({"zz": name}), **more})
    try:
        put("分岔點", "main")
        put("預設分支現在", v["分岔點"])
        put("另一條主線中間", v["分岔點"])
        put("另一條主線現在", v["另一條主線中間"])
        put("分支", v["另一條主線現在"], **{"src/App/C.cs": src + "\n"})
        fake2 = _cs_fake_sg({src + "\n": hit})
        _ckd_git(root, "remote", "add", "origin", "https://example.invalid/x.git")
        for br, at in (("develop", "預設分支現在"), ("master", "另一條主線現在")):
            _ckd_git(root, "update-ref", f"refs/remotes/origin/{br}", v[at])
        _ckd_git(root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/develop")
        rc, out = _ckc_ci(root, fake2, tip=v["分支"], ref="refs/pull/1/merge")
        check("S3 ★對照★ 歷史完整、哪一版都沒宣告 → 不擋", rc == 0 and "沒有宣告" in out, out)
        never = _ckd_git(root, "commit-tree", v["預設分支現在"] + "^{tree}", "-m", "從來沒宣告過的歷史")
        for br in ("develop", "master"):
            _ckd_git(root, "update-ref", f"refs/remotes/origin/{br}", never)
        rc, out = _ckc_ci(root, fake2, old="1" * 40, tip=never, ref="refs/heads/develop")
        check("S3 ★對照★ 推之前的版本取不回、但歷史完整而且哪一版都沒宣告過 → 不適用,不擋", rc == 0 and "不適用" in out, out)
        for br, at in (("develop", "預設分支現在"), ("master", "另一條主線現在")):
            _ckd_git(root, "update-ref", f"refs/remotes/origin/{br}", v[at])
        for what, (_ans, cmd) in _CKX_GAPS.items():
            c = top / f"c{len(list(top.iterdir()))}"
            if what == "淺複製":
                _ckd_git(root, "branch", "-f", "tipbr", v["分支"])
                subprocess.run(["git", "clone", "-q", "--depth", "1", "-b", "tipbr", root.as_uri(), str(c)], check=True, capture_output=True)
            else:
                shutil.copytree(root, c, symlinks=True)
                blob = _ckd_git(c, "rev-parse", v[next(k for k in v if what.startswith(k))] + ":.lumos/config.json")
                gone = c / ".git" / "objects" / blob[:2] / blob[2:]
                gone.chmod(0o644)
                gone.unlink()
            rc, out = _ckc_ci(c, fake2, tip=v["分支"], ref="refs/pull/1/merge")
            check(f"S3 {what} → 擋,講怎麼補", rc == 1 and "沒查成" in out and cmd in out, out)
            if what.startswith("分岔點"):        # 雲端由「讀取失敗就擋」先擋下;推送前走的是 _choice_cfg_state 那一句
                _ckd_git(c, "update-ref", "refs/heads/main", v["分岔點"])
                got, out = _ckd_push(c, fake2, rng=f"{v['分岔點']}..{v['分支']}", push=("origin", "refs/heads/zz"))
                check(f"S3 {what}:本機推送前 → 一樣擋", "沒查成" in str(got) and "平台設定" in str(got), f"{got}\n{out}")
    finally:
        _ck_cleanup(root, fake, fake2, top)
