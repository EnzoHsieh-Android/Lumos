severity: major

這次的修正本身(沒有審查帳時,磁碟上沒有證據就改問版本庫)有用,把它拿掉或改壞,新測試都會紅。另外找到兩個重大、一個小問題。F1 在舊的過渡判斷裡,不是這次改壞的。F2 是測試缺口,產品程式目前是對的。

## F1
severity: major
blocking: 是
引句:「三級都走。翻紅釘:只看磁碟 → 第一處紅;入口不補 → 第二處紅(對照那條)。」
依據: rule:Projects/記通過認看過的內容_計劃#S20

位置:`scripts/review_cover.py` 的 `Judge.no_header`(約 497 行)與 `Judge.load`(約 510 行)。這段不在這次的改動裡,是同一分支先前的程式。

- **失敗情境**:`load` 把「帳上這輪本來就沒有材料」和「帳上寫了材料、但檔案讀不到」都回成 `missing`。`no_header` 再把 `missing` 當成「沒用過新材料」。
- **結果**:生效日前開的迴圈,即使用新指令凍過材料,只要那份檔不在了,7 天過渡內改過的程式照樣記得過,紀錄寫 `by=grace`。實測輕量與標準兩級都是:檔在時擋下(rc 2),檔不在時放行(rc 0)。步驟見附錄甲。
- **違反的條款**:S20 寫「中間有一輪用過新指令時應直接擋」。
- **編排者清單的缺口**:第 2 項說「靠指令入口先補回來,補不到就擋」。入口只補「沒取出」的檔;已刪除、或材料放在版本庫外又被清掉的,不會補也不會擋。
- **觸發面有限**:只影響生效日前開的迴圈、只在過渡那 7 天,而且材料檔要被刪掉或清掉。
- **修法方向**:只有帳上沒記材料的輪次才算「沒用過」;有記路徑和指紋卻讀不到的,不給過渡。

## F2
severity: major
blocking: 是
引句:「_EVSP_WRITE_ONLY = ("evidence-pack", "spec-freeze", "code-loop freeze")」
依據: rule:Projects/審查證據不隨工作區取出_計劃#S18

位置:`scripts/lumos_tests/test_evidence_sparse.py:133-134`。

- **缺口**:`code-loop freeze` 這次進了比對清單,但同時列進只寫不讀,所以跳過「關掉補取就不同」的對照。上一行註解說這類指令由 `t_evsp_write_then_add`、`t_evsp_new_loop_addable` 守,這兩支都只跑 `spec-freeze` 和 `evidence-pack`,沒跑 `code-loop freeze`。註解也還寫「這兩支」,實際已是三支。
- **具體改壞**:把 `"code-loop freeze": {}` 從 `EVIDENCE_NEEDS` 移到 `EVIDENCE_FREE`,下面四支照樣全綠。
- **改壞後的行為**:在證據沒放到磁碟的工作樹,往全新迴圈凍材料,指令回 rc 0,但 `git add` 失敗。這正是 S18 要保證不發生的事。失敗時 git 會印錯誤,不是靜默。
- **為什麼列重大**:照派工詞的判準(保護驗收條款的測試抓不住合理改壞)。
- **修法方向**:在 `t_evsp_new_loop_addable` 加一條 `code-loop freeze` 寫進全新迴圈、再 `git add`。

依據: repro: 改登記後逐支跑 `python3.14 scripts/test_lumos.py -k <測試名>`
```
== M4 freeze 改登記成不需要 :: t_evsp_same_result_full_and_sparse
75 passed, 0 failed
== M4 freeze 改登記成不需要 :: t_evsp_registry_guard
13 passed, 0 failed
== M4 freeze 改登記成不需要 :: t_evsp_write_then_add
4 passed, 0 failed
== M4 freeze 改登記成不需要 :: t_evsp_new_loop_addable
3 passed, 0 failed
```
自寫探針(瘦身的小專案,凍進新迴圈後 `git add`):改壞版 2 次都是 `git add 1`(路徑在取出範圍外),原版 8 次都是 `git add 0`。

## F3
severity: minor
blocking: 否
引句:「or any(n.startswith("code-") for n in _evidence_ask(repo_root, lambda t: t.loop_dirs(), ()))」
依據: rule:Projects/記通過認看過的內容_計劃#S43

位置:`scripts/lumos` 的 `_codeloop_pass_no_ledger`。

- **不一致**:磁碟那一半看 `governance/replay` 和 `governance/review-reports` 兩處,版本庫那一半的 `loop_dirs()` 只看 `review-reports`。
- **失敗情境**:代碼審卷證只剩 `replay/code-*`、而且沒放到磁碟時,「有」被答成「沒有」。
- **為什麼只列小**:要使用者自己設規則排除 `replay`,而且沒有任何 `review-reports/code-*`。工具的瘦身不收 `replay`,一般代碼審兩邊都有。步驟見附錄甲。

## 派工詞第 4 點逐題
1. **改的那一處判斷**:
   - 除了 F3,沒找到把「有」答成「沒有」的路。
   - 版本庫裡只認 `code-` 開頭的資料夾,與磁碟判法一致,沒有誤擋。`t_cover_no_ledger` 與新測試的「從沒開過」案例都過。
   - 問不到版本庫時,`Unavailable` 轉成 `_EvidenceBlocked`,由最外層接住,離開碼 2,不會放行。
   - 一個小副作用:這次查詢排在生效日判斷之前,所以生效日前 git 查詢失敗也會擋。這不算問題。
2. **清單有沒有漏**:第 2 項不完整(F1)。第 1 項漏了 `replay`(F3)。第 3、4、6 項讀過,沒找到放行路徑。
3. **新測試守不守得住**:原版 57 條全過。三種改壞都會紅:
   - 拿掉修正:6 條紅。
   - 入口不照迴圈補:9 條紅。
   - 只弄壞輕量:6 條紅。

   標準與高風險沒有各自單獨做變異,但前兩種改壞的紅燈清單裡有它們。對照那條確實走到 `by=grace`。
4. **四支舊測試**:只補了 `env` 參數,斷言沒放鬆,四支實跑都過。`_EVSP_WRITE_ONLY` 改成比整串開頭,只多放掉 `code-loop freeze`,沒讓別的指令少驗。
5. **其他假函式**:`test_039_dispatch_lens.py` 約 1080 行、`test_057_when_changed.py` 約 1103 行的假函式沒有 `env`。目前走到它們的呼叫端不傳 `env`,不會壞;039 那支我實跑過,057 只讀碼。

## 證據包逐筆
- `誤報: Edd3802720054 理由:` `scripts/lumos:104789` 的 `open` 在 `with` 裡,提早 `break` 或 `continue` 都會關檔。
- `誤報: Efd5da2dd1c6e, Ec13ee3166176 理由:` 沒有 async 或並行程式。
- `E876b46d7022a`(外呼):這次新增的是一次 `git ls-files`,走既有包裝、有 60 秒上限,失敗會擋,沒問題。
- `Ef346573f6e5f`、`Eec3e726527a6`(熱路徑、記憶體):只在記通過且沒有審查帳時多列一次證據路徑,量小,沒問題。
- 16 筆已放行的密鑰命中:沒有要改判的。秘密掃描有 1 支檔太大或讀不到,我沒另外核。

## 固定席與筆記
- **硬合約節點**(`design-loop`、`lumos-cli-read`、`測試假綠形態`):這次程式只改代碼審記通過且沒有帳的那條路,不碰設計審處置閘、search 的過濾和還原翻紅釘,不影響。
- **其他固定席**(`loop-convergence-recording`、`pitfalls-code-loop`、`測試執行器`、兩篇事故):行為只變嚴,測試改動只是假函式簽名,不影響。超出上限只列名的節點我沒逐篇開。
- **改動到的筆記**:抽看三篇 Systems 與計劃的 S43、S45,沒發現跟這次程式相反的說法。
- **角色卡**:派工沒附,略過。

## 執行紀錄
- 沒跑整套測試。
- `t_evsp_registry_guard` 原版第一次撞到 180 秒上限(機器忙),用 `LUMOS_TEST_TIMEOUT=580` 重跑,13 條全過。
- 一個背景指令中途被我停掉,複本停在改壞狀態,之後已還原。F2 的探針次數已照實際跑的版本分開計。
- 我的席位目錄已刪。
- 一次紅燈探針留下 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-epo0wvr6`。它不在我的席位目錄下,照派工限制沒刪,請編排者處理。變異測試紅的那幾次可能也在同一暫存區留了 `gctl-run-*`,我沒逐一核對。
