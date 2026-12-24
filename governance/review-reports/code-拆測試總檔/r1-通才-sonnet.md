severity: major

## F1 一檔一份模式的驗簽漏掉掛鉤名單檢查,新增沒登記的 hook 照樣通過

severity: major
blocking: 是
依據: repro: 在 `git clone --shared` 出來的 3f5c3539 上跑 `printf '#!/bin/sh\necho evil\n' > scripts/hooks/post-merge; printf 'x=1\n' > scripts/hooks/claude/new-evil.py; python3.14 scripts/lumos anchor verify; echo rc=$?`
```
✓ anchor verify — 17 個驗證器檔案都跟各自的簽章一致,沒被動過
rc=0
```
改動前(837ae9342)只放一支 `scripts/hooks/post-merge`:
```
✗ anchor verify 失敗——會自動執行的 hook 檔,登記的名單跟實際檔案對不上:
  scripts/hooks 底下多了 1 支沒登記的檔:scripts/hooks/post-merge
rc=1
```
引句:「mism, more = _anchor_scope_problems(root, scope, good, bad)」

- **位置**:`scripts/lumos:48000`(`_anchor_split_problems`)。
- **原因**:`_anchor_hook_roster` 只剩單檔那條路(`cmd_anchor_verify`)在呼叫。一檔一份模式在 `return _anchor_verify_split(...)` 就走掉了。`_anchor_scope` 只看 `ANCHOR_FILES` 加測試分檔,`scripts/hooks/` 底下多出來的檔沒有任何一條會看到。
- **後果**:
  - 本 repo 換成一檔一份後,推送前掛鉤、CI 與各層防護狀態都看不到「偷偷多一支會自動執行的 hook」。
  - 這違反任務要求 4(防竄改不可下降)。
  - 計劃〈範圍〉5 寫明「掛鉤資料夾的登記名單要等於實際檔案照舊,墓碑不算登記」,實作沒有做。
- **測試沒抓到**:`t_tsplit_tamper_each_blocked` 的案例表沒有「多一支 hook」這一種。
- **修法方向**:把名單檢查接進 `_anchor_split_problems`,以指紋非空的簽章當登記名單,並在上述案例表加一列。

## F2 carry 碰到沒有固定檔頭的主題分檔,會把整個檔寫成兩份,還回報成功

severity: major
blocking: 是
依據: repro: 用小型臨時 repo,主線 `split` 之後把 `t_a` 搬到手寫的 `test_theme.py`(沒有「以下照原樣搬自測試總檔」那行);舊分支改 `t_a`,`git merge main` 後跑 `suite_split.py carry`
```
carry rc 0 ✓ 搬進 scripts/test_lumos.py
✓ 搬進 scripts/lumos_tests/test_theme.py
⚠ 兩邊都改過、結果跟分支那版不完全一樣,看一眼對不對:t_a
✓ 測試 2 支,等於主線加上這條分支的增減。接著:python3.14 scripts/lumos anchor approve --note "<理由>",git add governance,再 git commit

--- 寫出的 test_theme.py ---
# SPDX-License-Identifier: MIT
# 主題分檔
def t_a():
    y = 1
# ── 以下照原樣搬自測試總檔 ──
# SPDX-License-Identifier: MIT
# 主題分檔
def t_a():
    y = 2
```
引句:「heads = {f: _git(root, "show", f"MERGE_HEAD:{PARTS}/{f}").stdout.decode("utf-8").split(HEADER_END, 1)[0] + HEADER_END」

- **位置**:`scripts/suite_split.py:306`,寫出在 `:345`。
- **原因**:沒有 `HEADER_END` 的檔,`split(...)[0]` 是整個檔。`strip_header` 回的也是整個檔。寫出 `heads[f] + result[f]` 就是「舊的全文、多一行標記、合併後全文」。
- **檢查擋不到**:寫檔前的比對只看記憶體裡的 `result`,看不到 `heads`。
- **什麼時候會遇到**:主題分檔是人手開的,不會帶這行標記。成長提醒又叫人「把一部分搬到新的分檔」,分支改到搬過去的測試就中。
- **後果**:檔案寫壞,舊版函式留在前面,載入器之後報「兩個同名」;`carry` 卻回 0,還叫人直接核可、提交。另外那行「兩邊都改過」是誤報,主線其實沒改 `t_a` 的內容。
- **修法方向**:原檔沒有 `HEADER_END` 時檔頭給空字串;寫檔前比對實際要寫出的內容。

## F3 消費專案自己有 governance/anchors 資料夾時,推送前會把它當簽章資料夾

severity: minor
blocking: 否
依據: rule:Projects/拆測試總檔_計劃#S10
引句:「[[ ! -d "$REPO_ROOT/governance/anchors" ]] || _BASELINE="governance/anchor-baseline.json governance/anchors"」

- **位置**:`scripts/hooks/pre-push:498`;同檔約 480 行的訊息也用同一個判法。
- **情境**:消費專案有 `governance/anchor-baseline.json`,自己又有一個 `governance/anchors/mine.json` 還沒追蹤。
- **後果**:`status --porcelain --untracked-files=all` 非空,推送被擋,訊息說「簽名檔改過了但沒提交」,要人把自己無關的檔提交掉。改動前只看清單檔,不會擋。
- **與 lumos 不一致**:主程式特地用 `_is_toolchain_repo` 排除這種情形,掛鉤沒有。`t_tsplit_single_file_mode_unchanged` 只測核可與驗簽。這條是讀碼推得,沒有另跑掛鉤。

## F4 單檔包裝進消費專案前沒有編譯過,分檔單獨合法、合起來可能語法錯

severity: minor
blocking: 否
依據: repro: 做一個分檔 `test_a.py`,第一行 `from __future__ import annotations`,分別 `compile` 分檔與 `_suite_bundle(d)`
```
分檔單獨編譯 OK
單檔包: from __future__ imports must occur at the beginning of the file
```
引句:「body.append(data if data.endswith(b"\n") else data + b"\n")」

- **位置**:`scripts/lumos:45504`(`_suite_bundle`)。
- **情境**:之後有人在主題分檔寫 `from __future__`,或存成帶 BOM。
- **後果**:本 repo 的載入器逐檔編譯,全綠。`lumos update` 照樣把編不過的 `test_lumos.py` 裝進消費專案。
- **修法方向**:`_vendor_toolchain` 在寫任何檔之前對單檔包 `compile` 一次,或加一支測試編譯本 repo 的真單檔包。

## F5 py-hotpath 表態引用的測試不量耗時

severity: minor
blocking: 否
依據: E Ef346573f6e5f
引句:「切檔程式:切完每個頂層單位的原文與語法樹、測試名單與先後都相同」

- **位置**:`scripts/test_lumos.py:238173`(`t_tsplit_split_and_verify`)。
- **問題**:表態寫 `satisfied test:t_tsplit_split_and_verify`。這支測試只餵幾十行的小總檔,只驗內容正確。
- **具體改壞**:把 `units()` 的粗切拿掉、整份 17MB 一次解析(註解自稱要半分鐘),這支照綠。
- 其餘四題表態我沒找到不符。

## 固定席

- **Issues/code-loop守衛main-direct盲區**:不影響。`pre-push` 只改了驗簽的提示文字與「簽了沒提交」的判法,代碼審守衛那段沒動。
- **Systems/anchor-integrity**:受影響,見 F1;「防無聲新增 hook」的行為在本 repo 失效。F3 是同一道閘對消費專案的副作用。
- **Systems/lumos-cli-lifecycle**(重注入只蓋標記之間):不影響,diff 沒碰 `_reinject_*`。工具檔安裝改用單檔包另見 F4。
- **Systems/測試執行器**:入口仍支援 `-k`、`--list`、`--shard`、`--suite`;載入器在 `main()` 之前跑,零測試回 2。我沒看到破壞。
- **Systems/bound-tests-gate**:不影響。綁定測試仍用同一個入口加 `-k` 跑,分檔是 `test_*.py`,本次也還沒搬任何測試。
- **Systems/guard-kill**(回傳碼優先序、`--json` 單行):不影響,`guard kill` 的程式沒改。
- **Systems/lumos-cli-read**(search 排除 superseded):不影響,`search` 沒改。
- **Systems/pitfalls-code-loop**:簽章資料夾加進簿記檔與「非純文件」排除名單,與舊清單檔原本的待遇一致。
- **其餘只列名的節點**:我沒有逐篇打開。diff 碰到它們牽連檔的地方是錨點、安裝、挑測試三塊,除上面幾條外沒看到相關行為改變。
- **新增殘留**:範圍內沒有改 `governance/residual-index.json` 與 `docs/.governance-log.jsonl`。`docs/.ledger` 的差異裡 `residual-ask` 出現 0 次。所以沒有換編號或改字重問的列,也沒有第二代理可比。

## 其他

- 實驗都在 `/tmp/lumos-seat-work/code-拆測試總檔/通才-sonnet/` 內做,做完已用指定的那一行刪掉;repo 沒有改。
- 我沒有跑任何 `test_lumos.py` 的測試。

(整份最高等級同檔首)
