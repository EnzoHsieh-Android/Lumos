severity: major

### P1 同一個根因還有一處沒修:告警閘抹掉工作樹路徑時,漏掉沒解開的那種寫法
severity: major
blocking: 是
引句:「隔離工作樹給的是解開後的路徑,工具可能印沒解開的」
file: `scripts/lumos:61182`
依據: repro: 載入 `scripts/lumos`,用兩個假的樹路徑餵 `_lint_sarif_text`,訊息裡放沒解開的 `/var/…` 寫法
```
修前(字面 /var 樹) ["module map file 'A/module.modulemap' not found", "module map file 'A/module.modulemap' not found"] 相同
修後(realpath 樹) ["module map file '/var/folders/x/T/lumos-lint-AAAA/wt/A/module.modulemap' not found", "module map file '/var/folders/x/T/lumos-lint-BBBB/wt/A/module.modulemap' not found"] 不同
```
失敗場景:
1. 本分支把 `_isolated_worktree_dir` 改成回解開後的路徑(`/private/var/…`)。
2. `_lint_tree_prefixes(root)` 只收「字面」與「realpath」兩種寫法,現在兩者都是 `/private/…`。主線版的字面是 `/var/…`,兩種寫法都涵蓋得到。
3. 整專案告警的工具若在訊息裡印 `/var/…`,`_lint_sarif_text`(61164–61172 行)抹不掉。改動前後兩棵樹的目錄名是隨機的,同一條舊錯誤的訊息因此不同,被算成這次新增而誤擋。
4. `_xcb_mask` 只遮建置資料夾,不遮原始碼樹,補不到這裡。
5. 工具確實會印拿掉 `/private` 的寫法:`Projects/閘認回少了開頭斜線的檔案位置_計劃` 有 SwiftLint 實測,`_xcb_prefixes` 的註解也寫兩種寫法會混用。那兩筆講的是檔案位置與建置資料夾;訊息欄印工作樹路徑這件事我沒有用真工具跑過。

歸因:有證據的修復回歸(分支內較早那次 realpath 修補造成)。主線 `411a273e1` 是字面 `mkdtemp`,會抹掉。`dfca4493` 與 `d72a46f0` 都抹不掉,本輪只補了 `_kill_mask_paths`。修法方向:`_lint_tree_prefixes` 也加上拿掉 `/private` 的寫法,跟 `_lint_slashless_forms`、`_xcb_prefixes` 收成同一支。

### P2 三支測試檔簽完之後又改過,簽章對不上,推送會被擋
severity: major
blocking: 是
引句:「14 支考題檔跟著新清單、七份放行分類、使用者 git 環境與遮簽章改」
file: `governance/anchors/scripts/lumos_tests/test_ef_guard.py.json:3`
依據: repro: 逐份比對 `governance/anchors/**/*.json` 的 sha256 與現在的檔案
```
MISMATCH scripts/lumos_tests/test_093_situation_rule.py
MISMATCH scripts/lumos_tests/test_ef_guard.py
MISMATCH scripts/lumos_tests/test_evidence_sparse.py
```
失敗場景:
1. `test_ef_guard.py` 的簽章指紋 `38a081ad…` 等於 `4b30f7605` 與 `dfca4493` 版的內容。
2. `27f070197` 改了這三支,現在版本的指紋是 `e2609ba5…`(以 `test_ef_guard.py` 為例)。
3. 推送前掛鉤的 `anchor verify` 會判不符而擋下。作者說的「代簽測試檔」沒有涵蓋最後這次修改。

如果本來就打算審完再重簽,這條照辦即可結掉。我沒有跑 `anchor verify`,是自己算雜湊比的。

歸因:有證據的修復回歸。`4b30f7605` 時相符,`27f070197` 後不符。

### P3 `/private/tmp` 那半邊的剝除沒有測試守著
severity: minor
blocking: 否
引句:「if q.startswith(("/private/var/", "/private/tmp/"))}」
file: `scripts/lumos_tests/test_093_situation_rule.py:2090`
依據: file: `scripts/lumos:36063`
失敗場景:
1. 把 tuple 裡的 `"/private/tmp/"` 拿掉。
2. 新增的 ⑫ 仍會綠,因為它的工作樹是 `/private/var/…`,兩個 tmp 字串本來就預期原樣不動。
3. 之後 `TMPDIR` 在 `/tmp` 底下時,暫存路徑會寫進帳本,沒有考題會紅。

我手動餵 `/private/tmp/k/wt`,目前的程式遮得對。

歸因:有證據的原有漏查(本輪新碼自帶)。

### P4 沒有 .NET 的機器,跳過通道沒有解掉全套紅,`-k` 反而由紅變綠
severity: minor
blocking: 否
引句:「沒有合用的 .NET(SDK 9 以上)就走跳過通道,不記成通過。雲端上沒有另外算失敗」
file: `scripts/test_lumos.py:1138`
依據: file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:60`(同篇那條「沒裝工具時丟 _SrcOnly…來源 repo 的跳過上限是 0 支」的 PITFALL,行號為約略位置)
失敗場景:
1. 來源 repo、非 Windows、沒有 .NET 9 的機器跑全套或切片,7 支真 .NET 考題被跳過。
2. 跳過數超過上限 0,判紅。筆記記的修法是「沒裝工具時照跑同一個專案、改驗閘講明沒檢查到」。
3. 同一台機器跑 `-k t_efg_real_exam`:修前因「一條斷言都沒有」而紅,修後是 skip、離開碼 0。靠 `-k` 離開碼判定的地方會當成通過。

歸因:有證據的原有漏查(全套紅修前修後都一樣);`-k` 由紅變綠是本次改動造成的。

## 核對結果
- **① 遮路徑:**
  - `_kill_mask_paths` 對 `/var` 與 `/tmp` 兩種寫法都遮得對,路徑邊界仍有效。新增的短寫法沒有左邊界,但工作樹名是隨機的,我造不出誤換的實際輸入。
  - 選擇點的編譯錯誤解析與 `_kill_target` 兩邊都做 `realpath`,沒有同樣問題。
  - 漏的是 P1。
- **② 跳過通道:**雲端不會安靜略過。`check(False)` 先記 FAIL,再丟 `_SrcOnly`,執行器仍把它列進紅名單,彙總照 `failed` 判紅。
- **② 守衛放行:**只點名一個檔,`ef-guard/` 下其他檔照查,沒有放太寬。
- **③ 指令索引:**意思沒有變;「要過高風險審」改成「要過審」比原句準。
- **③ 筆記:**`ef-guard`、`pitfalls-lint-adapter`、`guard-kill`、審查證據補取改的句子跟我抽查的程式一致。
- **④ 無關改動:**沒發現。
- **秘密掃描:**跟 r11 比指紋,新多 3 筆:`r11-資安-sonnet.md`、canary 帳本、`verdict.json`,都是假帳密 `admin:abc123XYZ` 打主機 `x`。
- **放行檔:**新增 66 筆,全是 `origin=ai`、`acked=false`,舊的一筆沒動。事件編號類的行抽得到 32 位十六進位,在帳本查得到。`r2-repro.txt:109` 實際是帶空格的 `abc 123XYZ`,理由寫得略不準,仍是假值。沒有該撤的放行。
- **證據包:**
  - `誤報: Ef73d9886e584, Ea257e8f87943 理由:一處是限量讀檔且用 with 收,另一處是工作樹的 context manager。`
  - 五題棧別題跟本輪改動沒有對上的問題。
- **角色卡:**
  - be-api-compat:`_kill_mask_paths` 簽名與回傳不變,沒有欄位或預設值變動。
  - be-authz:本輪沒有端點。

## 修復效果與未驗項目
- **原問題的行為證據:**⑫ 考題的輸入我用同型字串跑過,`/var` 寫法會換成 `<worktree>`。修前只認 `/private` 寫法。
- **相鄰路徑:**殺傷力那一路成立,告警閘那一路不成立(P1)。
- **修前修後:**P1 在 `dfca4493` 與 `d72a46f0` 都壞,主線正常。P2 在修前相符、修後不符。P3 是新碼。P4 見該條。
- **沒驗到:**
  - `test_lumos.py`、dotnet、lumos 的閘都沒跑。
  - P1 沒有用真的建置工具確認訊息會印 `/var`。
  - 簽章註記寫「主人 2026-12-22 授權無人值守簽核權」,我沒有辦法查證授權範圍,請編排者確認。
- **過程備註:**我有一次指令誤用 `cat` 卡在讀標準輸入,轉到背景後已停掉,沒有寫任何檔。

總結:最高等級 major
