severity: major

## A1 登記「上線、CI 才抓到的 bug」另開一條通道,沒接上既有的逃逸帳和 rule-gap

severity: major

blocking: 是

引句:「出處是審查發現的寫法時來源就是審查,不准帶 `--from`;否則 `--from` 必填。」

- 既有做法:審查放行後,下游(實作、CI、prod、使用者回報)抓到的缺陷記進逃逸帳(`scripts/lumos:27958` 的 `cmd_loop_escape`)。`--rule` 欄位就是「本來哪條規則該抓」(`scripts/lumos:113679`)。`lumos rule-gap` 把還沒寫的規則列成待辦(`scripts/lumos:54997`、`scripts/lumos:114377`)。手冊也這樣指路(`skills/lumos-project-notes/commands/06-代碼審與推送.md:34`)。
- 這份計劃:`note --from 上線|CI` 把同一類事件記到另一本帳,candidates 只讀那本帳和席報告。全文沒提逃逸帳或 rule-gap,也沒說兩者的分工。
- 結果:「漏網問題要變成檢查」有兩個入口、兩份待辦清單,互相看不到。帶 `--rule` 的逃逸列不會算進來源數。
- 對齊方向:candidates 讀逃逸列當一種來源,或讓 `note` 的出處接逃逸帳的 token。至少要寫明分工,以及為什麼不併。

## A2 `--layer` 的值域跟同一模組既有的層名是兩套

severity: minor

blocking: 否

引句:「`--accept` 另外必填:`--layer 架構|現成lint|自寫規則|測試|技能文字`」

- `_FR_LAYERS = ("架構/型別", "lint", "測試", "筆記")`(`scripts/lumos:55073`),類別表的「建議層」用的就是這組(`scripts/lumos:55075` 起)。
- 計劃用 `架構`、`現成lint`、`自寫規則`、`技能文字`。candidates 印「建議放 lint」,接受時卻沒有 `lint` 這個值可填。
- 建議沿用 `_FR_LAYERS`。要更細就改那張表,讓兩邊共用一份。

## A3 同一個 `decide --rule`,帶不帶 `--lang` 驗法不同

severity: minor

blocking: 否

引句:「規則名稱不查存不存在(現成 lint 的規則 lumos 不認得),印一句「規則存在與否沒有查」。」

- 既有 `decide --accept` 要求 `--rule` 是 lumos 認得的規則(fr/、tq/、`.lumos/rules/`),不認得就 rc 2(`scripts/lumos:55573` 的 `_fr_decide_error`)。
- 新分支一律不查,連 `--layer 自寫規則` 這種查得到的情況也不查。
- 建議只有「現成 lint」和型別名不查,自寫規則照既有那支查。

## A4 `--severe` 跟既有的 `--severity` 名字幾乎一樣,值域完全不同

severity: minor

blocking: 否

引句:「[--confirmed] [--severe 金額|資料遺失|資安個資|當機]」

- 全專案的 `--severity` 值域是 `minor|major|blocker`(`scripts/lumos:113671`)。
- 這裡的 `--severe` 實際是「後果種類」,打成 `--severity` 很容易發生。建議改成表達種類的名字。

## 四問

1. **分層與依賴方向:大致一致。**
   - 新碼放在 `scripts/lumos` 的 `_fr_` 段,子指令掛在既有的 `finding-rules` 下,由 `_fr_dispatch` 分派(`scripts/lumos:56362` 附近),跟鄰居一樣。
   - `code-loop pass` 多呼叫一段只提醒的輸出,例外只印一行。同型先例是依據判讀(`scripts/lumos:26342`)。
   - 折入判定讀帳上的 `finding_sources`,型別檢查已有共用的 `_finding_sources_typed`(`scripts/lumos:47384`),實作應沿用。

2. **命名與錯誤處理:結構一致,有上面 A2–A4 三處偏差。**
   - rc 2 加點名缺項、`FR-` 憑證、`--by`、`--note` 都跟 `cmd_finding_rules_decide` 一致(`scripts/lumos:55594`)。
   - 中文旗標值有先例(`_FR_LAYERS`)。
   - 同一本帳用 `kind` 欄分列,跟逃逸帳的 `kind: withdraw` 同型(`scripts/lumos:27945` 附近)。
   - 決策寫在 `verdict` 而不是 `decision`,是為了舊版相容,理由成立,不列。
   - 語言代號用全名加別名:全名跟 `_CHOICE_LANGS`(`scripts/lumos:103734`)同風格。提問題組用的是 `kt`、`cs`(`scripts/lumos:49759`),別名有收。我用幾個常見寫法搜過,沒找到現成的別名換算函式,不列。

3. **第二種做法:有一處,就是 A1。**
   - 舊報告借 `normalize_report_text`(`scripts/lumos:24298`),沒另寫解析。
   - 「同一個專案」用 `--git-common-dir`,跟既有判法一致(`scripts/lumos:43679`、`scripts/lumos:48508`)。
   - 專案根應沿用 `_anchor_repo_root`(`scripts/lumos:46688`)。`--also` 的路徑要另外驗是不是 git 專案,因為該函式只驗是不是目錄。
   - ⚠ 相近名稱提示沒指定做法。實作應沿用 `_el_near_ratio`(`scripts/lumos:29127`),不要另寫。不列。
   - ⚠ 平台類別另開一張小表,等於類別 id 有兩個來源。`_fr_tags`、`_fr_decisions` 目前只認 `_FR_CLASS_IDS`(`scripts/lumos:55145`),實作時要收成一支共用判定。計劃有講分表的理由,不列。
   - 讀帳應沿用 `_canary_ledger_rows`(`scripts/lumos:28793`),寫帳沿用 `_escape_log_guard` 加 `_jsonl_append_verified`(`scripts/lumos:24644`、`scripts/lumos:26436`)。

4. **落點:合理,不需另開一篇。**
   - 主體寫進 `Systems/審查發現收成規則`。它的負責範圍現在寫「四個子指令、類別表」(`docs/lumos-toolchain-knowledge/Systems/審查發現收成規則.md` 的 `responsibility`),實作時要一起改。
   - `code-loop pass` 的收尾提醒寫進 `Systems/pitfalls-code-loop`,跟它既有的「記通過前先跑……」各節一致(`docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:392`、`:403`)。
   - 若照 A1 接上逃逸帳,那篇管逃逸帳的筆記也要連過去。

我沒有建立臨時目錄,所以沒有東西要刪;全程唯讀。

不對齊共 4 條
