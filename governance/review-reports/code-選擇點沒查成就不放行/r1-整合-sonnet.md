severity: major

### F1 英文 README 仍寫沒裝 ast-grep 就什麼都不查
severity: major
blocking: 是
file: `README.en.md:407`
引句:「★推送那一道查不成就擋★」
依據: repro: `grep -c "when ast-grep is not installed" README.en.md; grep -o "nothing is checked when pushing with .*installed\." README.en.md`
```
1
nothing is checked when pushing with `--no-verify` or when ast-grep is not installed.
```
- 輸入:英文讀者照 README 的〈限制〉段,認為沒裝 ast-grep 的機器推送時不檢查、會放行。
- 實際:宣告了 Kotlin、C#、Swift 平台而且改到正式碼時,沒裝 ast-grep 會以「沒查成·工具」擋下(`scripts/lumos` 的 `_ChoicePushRun.tools`)。
- 這次改了技能手冊,沒改 README.en.md。`t_choice_docs_no_since_advice` 依計劃 S20 只掃主程式提示與四份技能說明,抓不到這一句。
- 中文 README 沒有對應的句子。

### F2 推送判定段開頭的註解仍寫算不出來只提醒
severity: minor
blocking: 否
file: `scripts/lumos:117705`
引句:「每支都要有去向(_ChoicePushRun.acct),沒有的與查不成的分工具」
依據: file: `scripts/lumos:117705`
- 現在的註解寫「掃描或讀檔算不出來只提醒、記 unverified(規格閘「算不出來就放行」);治理帳在 B 不在或 git 讀帳回錯才擋」,跟新行為與系統筆記相反。
- `_choice_push_event` 的說明(`scripts/lumos:117965`)也還寫「算不出來(unverified)記一筆」。它現在的兩個呼叫點只傳 `blocked` 與 `skipped-env`。
- 接手人照這段註解改碼,會把沒查成改回放行。

### F3 lint-waive 的說明沒列 choice-file
severity: minor
blocking: 否
file: `scripts/lumos:122859`
引句:「單一檔(修檔,修不了才 `lumos lint-waive choice-file:<檔>」
依據: repro: `python3.14 scripts/lumos lint-waive --help`
```
什麼時候用:…選擇點存活逐行放行寫 choice:<檔>:<行>;引同一條人工驗條款的整條放行寫
choice-clause:Projects/<計劃名>#S<n>(底下每個存活各記一筆)。--list 看放行過什麼。
  --diff WAIVE_DIFF  只給 choice:<檔>:<行> 與 choice-clause:Projects/<計劃名>#S<n>:用
                     A..B 這段範圍算選擇點(主線上、或新專案第一次推送起點是空樹時用)
```
- 手冊與擋下訊息都叫人打 `lumos lint-waive choice-file:<檔>`,但 `--help` 查不到這種寫法。
- `--diff` 的程式實際收 `choice-file:`(`cmd_lint_waive` 的前綴判斷含 `_CHOICE_FILE_PREFIX`),說明(`scripts/lumos:124431`)與併用時的擋下訊息都只列另外兩種。主線上或首推用空樹時,接手人會以為逐檔放行不能帶 `--diff`。

### F4 計劃說要寫進更新說明的兩件事沒有落點
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/選擇點沒查成就不放行_計劃.md:323`
引句:「掛鉤介面版本加一之後,還沒合主線的工作樹整次推送會被握手擋下」
依據: file: `docs/lumos-toolchain-knowledge/Systems/secret-scan.md:126`
- 計劃寫了兩類要進更新說明的事:掛鉤握手與合併後先更新主目錄;原本把生效日設早的專案會變回預設日期。
- `CHANGELOG.md` 只在發版時寫,這個 repo 的做法是先在系統筆記開「下次發版要寫進更新說明的」一節(見依據那一行)。
- 這次沒有任何系統筆記開這一節,發版時沒有地方提醒要寫。

### 已核對、沒發現問題
- 計劃與本次改到的系統筆記裡的 `[test:]` 名字,在測試檔裡都找得到。
- 手冊教的 `code-loop check --choice-only`、`--push-remote`、`--pushed-ref`、`--push-old` 存在。掛鉤介面版本兩邊都是 3。
- `LUMOS_SKIP_CHOICE` 落在既有問人掛鉤的 `LUMOS_SKIP_*` 樣式內。
- C#、Swift、代碼審三份選擇點說明的舊出路已換掉。全 repo 搜尋沒有找到叫人把生效日設成未來的現行手冊句子;舊計劃已加指向新出路的段落。
- 沒看到文件寫出完整的繞過步驟。
- 預期值表與 27 條條款我只挑風險高的幾條讀程式核對(S8、S10、S11、S13、S15、S19、S24 相關段),沒有逐條實跑。
- 沒跑任何測試,也沒建臨時 git 專案,沒有要清的暫存。

### 圖譜固定席與證據包
- `bound-tests-gate`(合約:固定席綁定測試紅就擋):本包沒改該判定,掛鉤新增的是選擇點單獨詢問那一段,不影響。
- `guard-kill`(回傳碼優先序、`--json` 純淨)、`lumos-cli-lifecycle`(re-inject 保留 sentinel 外內容)、`lumos-cli-read`(search 排除 superseded):我這包沒有改動這幾條行為的內容,不影響。
- `測試假綠形態`(還原翻紅要配前置斷言):屬測試碼,不在我這包;未判各支新測試。
- `pitfalls-code-loop`、`測試執行器`:本包新增的敘述(審查等級生效日是唯一例外、測試用設定只有執行器認)跟 `_ENV_TEST_ONLY`、`_ENV_USER` 登記表一致。
- `code-loop守衛main-direct盲區` 事故:本包沒動 main-direct 判定,不影響。
- 其餘只列名的節點:本包是選擇點的文件與手冊改動,沒看到改到它們宣稱的行為。
- 新增殘留:沒有新增。repo 沒有 `governance/residual-index.json`,`docs/.ledger` 的 diff 裡 `residual` 字樣 0 次,所以沒有問答要比對編號或第二代理。
- 證據 `Ecb762a4d1c3a`(資源,`scripts/lumos:49069`):`os.open` 回傳 fd 是既有寫法,這次只把路徑改成經 `_env_test_only` 讀,沒有改變 fd 的生命週期,不影響。

最高等級:major
