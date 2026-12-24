severity: major

## F1 `carry` 遇到手寫、沒有分隔行的主題分檔,會把整支檔寫成兩份,還印 ✓ 回 0

severity: major
blocking: 是
依據: repro: python3.14 -I scripts/suite_split.py --root <迷你 repo> carry(迷你 repo 的做法見下)
```
merge rc 1  CONFLICT (content): Merge conflict in scripts/test_lumos.py
carry rc 0
✓ 搬進 scripts/test_lumos.py
✓ 搬進 scripts/lumos_tests/test_pay.py
⚠ 兩邊都改過、結果跟分支那版不完全一樣,看一眼對不對:t_c
✓ 測試 3 支,等於主線加上這條分支的增減。
===== test_pay.py
# 付款的測試

def t_c():
    check("c", 3 == 3)
# ── 以下照原樣搬自測試總檔 ──
# 付款的測試

def t_c():
    check("c", 3 == 33)

拿寫出來的資料夾餵 _load_suite_parts:
擋下:最外層有兩個同名的 t_c:test_pay.py 與 test_pay.py,改掉一個名字再跑
```
引句:「heads = {f: _git(root, "show", f"MERGE_HEAD:{PARTS}/{f}").stdout.decode("utf-8").split(HEADER_END, 1)[0] + HEADER_END」

位置:`scripts/suite_split.py:306`,寫檔在 `:345`。

- **觸發輸入**:主線的某個分檔沒有「以下照原樣搬自測試總檔」那一行,而且舊分支改到或新加的內容歸到這個檔。
- **這種檔怎麼來**:手冊與核可提醒都叫人「另開 test_<主題>.py」或「把一部分搬到新的分檔」,手寫的檔不會帶這行。
- **走法**:`split(HEADER_END, 1)[0]` 找不到分隔行時回整支檔,當成檔頭;`result[f]` 又是合併後的整支檔。寫出去的就是「主線原版 + 分隔行 + 合併版」。
- **為什麼擋不到**:`_carry_problems` 只檢查 `result`,不檢查實際寫出的 `heads[f] + result[f]`,所以回報成功。撞衝突時,三份暫存區內容也一樣各多一份原檔。
- **重現步驟**:
  1. 主線總檔含 `t_a`、`t_b`、`t_c`。分支把 `t_c` 的 `3 == 3` 改成 `3 == 33`。
  2. 主線跑 `split`,再把 `t_c` 搬到手寫的 `test_pay.py`(只有一行註解開頭),提交。
  3. 分支 `git merge main`,再跑 `carry`。
- **測試缺口**:我只看到 carry 案例用工具切出的分檔,沒有「主線側分檔沒有分隔行」的案例。

## F2 `carry --check` 對留在說明文字裡的衝突標記回 ✓

severity: minor
blocking: 否
依據: repro: git add -A && python3.14 -I scripts/suite_split.py --root . carry --check(兩邊改同一支測試的 docstring,標記不解就 add)
```
⚠ 兩邊都改過、結果跟分支那版不完全一樣,看一眼對不對:t_c
✓ 測試 3 支,等於主線加上這條分支的增減。接著:…anchor approve …,git add governance,再 git commit
rc=0
```
引句:「return _carry_report(*_carry_problems(base, ours, theirs, suite_at(root)))」

位置:`scripts/suite_split.py:299`。衝突落在三引號字串內時,語法照樣解析得過,`--check` 沒有另外找 `<<<<<<<`。只剩一行「看一眼」的警告,標記會被提交進去。

## F3 `carry` 不查同名的輔助函式,印 ✓ 的結果載入時被擋

severity: minor
blocking: 否
依據: repro: carry --new-file pay2(分支新增 `_h` 與呼叫它的測試,主線切檔後在 test_001_a.py 也新增 `_h`)
```
carry rc 0
✓ 搬進 scripts/lumos_tests/test_pay2.py
✓ 測試 4 支,等於主線加上這條分支的增減。
(test_001_a.py 有 def _h(): return 2;test_pay2.py 有 def _h(): return 1)
```
引句:「bad += [f"重複的測試 {n}" for n, k in sorted(Counter(g).items()) if k > 1]」

位置:`scripts/suite_split.py:262`。重複檢查只看 `t_` 開頭的名字。`_load_suite_parts` 對任何最外層同名函式或類別都會擋下,所以工具說好了,下一步跑測試才紅。

## F4 分檔帶 BOM 時,本 repo 載入正常,裝給消費專案的單檔包是語法錯誤

severity: minor
blocking: 否
依據: repro: 分檔寫入 `\xef\xbb\xbfdef t_x(): pass`,分別 compile 分檔與 `_suite_bundle(root)` 的結果
```
分檔單獨載入 OK
單檔包: invalid non-printable character U+FEFF (bundle, line 3)
```
引句:「body.append(data if data.endswith(b"\n") else data + b"\n")」

位置:`scripts/lumos:45519`。串接時不去 BOM,檔中間的 U+FEFF 編不過。`_vendor_toolchain` 組完沒有 compile 就裝進專案。`t_tsplit_no_undefined_names` 查的是已載入的命名空間,不編單檔包,抓不到。

## F5 重演工具在 git 失敗時印出全 0 並回 0

severity: minor
blocking: 否
依據: repro: python3.14 governance/eval/merge_replay.py --tip no-such-ref
```
接主線回分支的合併 0 次(2026-11-23 到 now)
當時會撞 0;四本帳拆成分段檔之後 0(其中只撞簽章清單 0);測試總檔拆檔、簽章一檔一份之後 0(其中測試檔或簽章撞的 0)
rc=0
```
引句:「mainline = set(git("rev-list", "--first-parent", tip)[1].split())」

位置:`governance/eval/merge_replay.py:36`。`rev-list`、`log`、`ls-tree`、`cat-file` 的離開碼都被丟掉,打錯 `--tip` 會得到看起來像「零衝突」的數字。這也跟 py-external 表態的「失敗就停下講原因」不符,只有 `merge-tree` 那一步會停。

## 實跑結果(沒有發現問題的部分)

- 在本版複本上跑 `split`,切出 142 個分檔。`verify --before HEAD` 回報 8401 個單位相同。`--list` 與 `_platform_test_index` 都看得到分檔裡的測試(5253 支與 5254 個方法)。整套單檔包 compile 得過。
- 我沒有跑任何測試(含 `-k t_tsplit_*`),也沒有做改壞測試。
- `_anchor_old_revs`、`_anchor_vanished`、`_suite_part_rels`、`_load_suite_parts` 只讀碼追過邊界(第一個提交、淺層複本、40 個 0、捷徑、資料夾不存在),沒有另外造 repo 實跑,讀碼沒找到需要報的問題。

## pitfalls 表態

- py-eventloop、py-parallel、py-memory:讀碼沒找到反例。
- py-external:「失敗就停下」對 `merge_replay.py` 不成立,見 F5。
- py-hotpath:`split` 實跑約 6 秒,`verify` 約 11 秒,沒有異常。我沒有跑它背書的那支測試。

## 〈固定席〉

- **code-loop守衛main-direct盲區**:不影響。`pre-push` 只改錨點那兩段的提示文字與未提交判定,代碼審守衛沒動。
- **anchor-integrity**:這份 diff 是刻意改它的機制(一檔一份、墓碑、`--base`)。消費專案的單檔路徑維持原行為。讀碼沒找到比拆之前弱的路。
- **lumos-cli-lifecycle**:re-inject 的 byte-equal 合約不受影響,`_reinject_*` 沒改。安裝只有 `test_lumos.py` 改成寫單檔包,BOM 邊角見 F4。
- **測試執行器**:分檔在入口命名空間載入,`--list` 實跑數量正常。
- **bound-tests-gate**:不影響。實跑索引找得到分檔裡的方法,`run_cmd` 的 `-k` 走同一個命名空間。
- **guard-kill**:兩條合約(rc 優先序、`--json` 單行)相關程式沒改。
- **lumos-cli-read**:`search` 濾網沒改。
- **pitfalls-code-loop**:`_BOOKKEEPING_DIRS` 加了 `governance/anchors/`,`_DOCS_ONLY_NEVER` 同步加了同一路徑,所以只改簽章的推送仍跑全套。
- **只列名的節點**:沒有逐篇打開。
- **新增殘留**:diff 裡沒有 `governance/residual-index.json` 或 `docs/.governance-log.jsonl` 的改動,`residual-ask` 出現 0 次。新增的 `.ledger` 列是審查記帳、核可、表態與閘事件,所以沒有換編號或改字重問,也沒有第二代理要比對。

臨時目錄 `/tmp/lumos-seat-work/code-拆測試總檔/邊界-sonnet` 已刪除,repo 沒有改動。

最高 severity:major
