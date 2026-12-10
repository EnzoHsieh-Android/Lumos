severity: major

# 回滾席 r1 報告:CSharp規則包地基與回合結束檢查

我是收拾殘局的人,假設上線後要退回去。結論是回退清單有漏洞,而且「升接閘」那一刻有一個計劃沒寫的假擋下。最後有各條牽連節點的判定。

## 會改變判定結果的入口

| # | 入口 | 上線那一刻誰受影響 |
|---|---|---|
| 1 | 消費專案 `.lumos/lint.json` 的 `cs` 鍵,走回合結束檢查與推送前新增告警閘 | 只有宣告了 `cs` 的專案。沒宣告的 C# 專案行為不變。 |
| 2 | `configs/ast-grep/csharp/sgconfig.yml` 載哪個級別目錄(`rules/` 或 `rules-unwired/`) | 所有已宣告的專案。工具鏈一更新,不用改宣告就生效。 |
| 3 | `_RULEPACK_SAMPLE_RE` 與 `node_home.ignore` 的 `.cs` | 已在主線,本計劃不改。我實跑 `_cochange_excluded` 與該正則:`samples/bad/…/*.cs` 兩處都排除,`check.py` 與樣本目錄裡的 `.py` 照掃,S14 的說法成立。 |
| 4 | `skills/csharp-idioms/SKILL.md` 的〈回合結束檢查〉範本 | 消費專案照抄。 |
| 5 | `checks-catalog.md` 加〈告警型錄〉節 | 只有自檢會用到。我用三種放法實跑第 2 層的 `choice_pack_problems`:原檔、附在檔尾、插在〈乾節點規則〉之前,都是 69 列、3 列、0 個問題。加節不會弄壞第 2 層自檢。 |
| 6 | `check.py`、測試 | 只有工具鏈本身。 |

- **既有 Kotlin 專案:** 不受影響。
- **只接了 `lint-project.json` 的 C# 專案:** 不受影響。`_lint_wt_unready` 要求 `.lumos/lint.json` 在 HEAD 裡,回合結束檢查不讀 `lint-project.json`。這些專案要自己補一支 `lint.json` 才會被檢查。
- **治理帳:** 不影響。`_lint_new_record_stop_block` 只寫 `batch`、`count`、`prompt_id`,不帶規則名或語言。退版後帳照讀,放行指紋的 key 是 `規則 id` 加檔名加片段,也不含訊息或型錄代號。

## Findings

### 1. 撤除清單與回退會順手拆掉第 5 層,而且跟第 2 層的相依只寫了單向

severity: major
blocking: 是。照字面退,會刪掉另一份計劃的規則與測試,留下紅測試。

引句:「`configs/ast-grep/csharp/` 整個目錄、技能檔〈回合結束檢查〉小節、型錄的 `SGC-` 各列、16 支測試」
引句:「也放進這個包的停放級,它的去留歸第 5 層計劃」

- **第 5 層的檔都在 `csharp/` 底下。** file: `/private/tmp/claude-501/s/775841488459/scratchpad/peer-reports/w48/w48-l5-otel-on-l4.patch:5,57,90,115`:規則 `rules-unwired/cs-metriccollector-null-scope.yml` 與三個樣本都在 `configs/ast-grep/csharp/` 下。同一個補丁也改了 `scripts/test_lumos.py` 與 `SKILL.md`。
- **後果:** 第 5 層已疊上去時,照撤除清單刪整個目錄,SGC-4 規則跟著消失。第 5 層的測試(`-k csharp_rulepack` 115 過)與 SKILL 那行 SGC-4 標註成為孤兒。
- **要補:**
  - 回退節寫明「第 5 層在,先撤第 5 層,或只撤本計劃自己的四條規則檔」。
  - 撤除清單把 SGC-4 與第 5 層測試排除在整目錄刪除之外。
- **反向相依也沒寫。** 本計劃靠第 2 層的 `.cs` 樣本排除。file: `scripts/lumos:84757`:`_RULEPACK_SAMPLE_RE` 的副檔名由 `_CHOICE_LANGS` 衍生。若第 2 層被退,`csharp/samples/**/*.cs` 會被當產品碼掃。S14 會轉紅,但回退節沒說「第 2 層退則本層先退」。

### 2. 升接閘那一刻:既有空 catch 會因整檔重新縮排被當成「新增」而擋下

severity: major
blocking: 是。要人裁第 2 項的 A 案代價欄漏了這條,裁的人會少一項決策依據。

引句:「既有空 catch 不報;`tests/` 底下不掃;約 2.1 秒」
引句:「第一版就會擋人,冤枉時只能逐筆 `lint-waive`。」

實跑步驟:

1. 暫存 repo 的 `main` 提交一個「區塊式 namespace、內含既有空 catch」的 `A.cs`。
2. 下一個提交把它改成 file-scoped namespace(`namespace Shop;`,整檔去縮排),空 catch 一行不動。
3. 規則用與附錄 A 同一條正規式,執行 `lumos lint-new --diff main..HEAD`。

結果:

- status 是 `blocked`,印「src/A.cs:8 [cs-empty-catch] … 1 條新增告警」。
- 這是舊債,不是新寫的。

原因:

- file: `scripts/lumos:48143`(`_lint_new_key`)與 `scripts/lumos:48124`(`_lint_new_norm_snippet`):指紋用命中處片段,而且「前導空白原樣保留」。
- 縮排一變,指紋就變,基準版與現在版比不上。
- 回合結束那條路用同一組函式,所以同一回合 AI 跑格式化或套用 IDE0161 時,會被擋一次。
- file-scoped namespace 改寫是 C# 現代化的常見動作。實測上的 T1 只驗了「不動縮排」的情況。

補法:A 案代價欄加這一條,並寫明處理方式(放行或改成不比縮排)。

### 3. 退版或新舊版工具混用時,守衛悄悄失效,而且 `lint-check` 靜態層仍回綠

severity: minor
blocking: 否。計劃已寫出正確的退版順序與放行結果,缺的是偵測與量法。

引句:「閘判 `env-unavailable` 自動放行、不擋(讀碼,見〈實務隱患〉相容那條)」

實跑:

- 宣告 `--config` 指到不存在的 `configs/ast-grep/csharp/sgconfig.yml`。
- `lint-new --worktree --json` 回 `env-unavailable`,`unchecked_kind: failed`,不擋。
- `lumos lint-check --repo .` 印「宣告健康(格式通過)」。
- 只有 `lint-check --smoke` 報「冒煙失敗」。

後果:

- 本機新版、CI 舊版,或工具鏈先退而消費專案沒刪宣告時,C# 專案整道閘都不擋。
- 推送前路徑同樣是自動放行並記帳,沒有人被提示。
- file: `scripts/lumos:45158`(`_lintcheck_validate`):靜態層不驗 `--config` 路徑存不存在。

RETIRE-IF 受影響:

- RETIRE-IF 的量法只看 `stop-lint` 擋下次數。
- 「連續 8 週零擋下」在閘被關掉時同樣成立,會把「閘壞了」誤判成「沒有問題」。

補法(二選一或都做):

- 回退步驟加一句「退完對每個已宣告專案跑 `lint-check --smoke`」。
- 量法加看 stop-lint 的 `error` 事件數,零擋下搭配零 error 才算乾淨。

### 4. 回退清單漏列圖譜與簽章步驟,殘留懸空綁定;消費端「刪命令」會留空清單

severity: minor
blocking: 否。提交閘會當場擋下,不會悄悄壞掉,但「照做回得去」不成立。

- **圖譜漏列。**
  - 範圍 6 寫入了:`Systems/csharp規則包` 的 RULE、WHY、PITFALL(會帶 `[test:]`),`Systems/回合結束寫法檢查` 的 SEE,`Systems/linter精選目錄` 的 C# 範本行(內有 `csharp/` 路徑)。
  - 回退節只列了 `about_code` 的項。
  - 測試與目錄刪掉後,這些行會綁到不存在的測試與路徑。
  - `lumos remove` 存在,可移除 `about_code` 項。其餘行要用摘要指令撤,回退節沒寫。
- **改 `test_lumos.py` 要重簽。** 撤 16 支測試必須改 `scripts/test_lumos.py`,同樣要簽章。回退節沒提,〈D〉只說推送前簽章「沒處理」。
- **消費端留空清單。**
  - 回退寫「把 `lint.json` 的 `cs` 那條命令刪掉即恢復」。
  - 若 `cs` 清單只有這一條,刪完是 `"cs": []`。
  - file: `scripts/lumos:45158`(`_lintcheck_validate`)會報「命令列表為空」。
  - 應寫成「整個 `cs` 鍵刪掉」。

### 5. 沒有 `.gitignore` 的 C# 專案:`obj/` 產生的 `.cs` 會佔掉 50 支上限

severity: minor
blocking: 否。只影響沒帶 `.gitignore` 的專案,而且是少擋,不是誤擋。

實測:

- 暫存 repo 的 12 個專案各有 `obj/Debug/net9.0/` 底下 3 支產生的 `.cs`,都未被忽略。
- file: `scripts/lumos:46453`(`_lint_wt_pairs`)算出 36 支「這回合碰過」的檔。
- file: `scripts/lumos:70503`(`_stack_changed_ok`):沒有 `obj/`、`bin/` 的排除。

後果:

- 17 個專案(51 支)就超過 `_LINT_WT_MAX_FILES = 50`。
- 整回合記成 `not-checked`,類別是 deliberate。
- 鉤子對 deliberate 不記事件(`_unchecked_kind` 回 None),使用者看不出這回合沒檢查。

建議:SKILL 範本的〈先決條件〉補一句「要有 `.gitignore` 排除 `obj/`、`bin/`」,或在 `_stack_changed_ok` 補路徑排除。

### 6. 「樣本外 12 筆全真」不是樣本外,判的也是形狀不是該不該擋

severity: minor
blocking: 否。計劃已把 A、B 兩案交設計審,並在〈拿不準〉揭露了「舊正規式、四個專案」兩個保留。

引句:「樣本外 12 筆全真,已過現行升級線」

- 實測表:修前 67 筆,多為非空 catch,是用 T8 那四個專案挑出來。修後 12 筆,正規式是看過這四個專案的誤報之後才調的。
- 所以 12 筆是調參用的同一批,不是調參之外的樣本。
- 「全真」判的是「確實是空 catch」,不是「確實是該擋的壞寫法」。例如 `catch (OperationCanceledException) { }` 這類針對性吞例外,屬於形狀命中、寫法合理。
- 建議把「樣本外」改成「同批調參後」。d3 的 10 處線要用新增專案量,REVISIT 2027-03-05 已經排了。

## 已讀無 finding 的項目

- **相容:** 沒宣告 `cs` 的專案、既有 Kotlin 專案不受影響。
- **併發、不可逆操作:** 無。只在單人、依序操作的情境,不寫使用者檔案。
- **資源釋放:** 無新問題。同批去重與行程群組收尾是既有機制,鉤子與逾時沒動。
- **catalog 加節的相容:** 見入口 5。
- **`.gitkeep` 與 rc 6:** 目錄不存在報錯、有目錄回 0 筆,由計劃 P4 實測,與我讀到的路徑一致。
- **CI 的 0.51.1 與本機 0.51.2:** 計劃已列在〈拿不準〉與 REVISIT。我只有 0.51.2,不能驗證 0.51.1。
- **16 支測試的計數:** 對得上(S1–S12、S14、S17、S18、S20)。

## 計劃牽連節點的判定

- **`Systems/回合結束寫法檢查`:** 不影響。白名單 RULE 與 `_lint_wt_allow` 不動,宣告檔要先提交的前提也一致。
- **`Systems/kotlin規則包`:** 不影響合約。只改一行描述,共用 `check.py` 已驗證不受影響。A 案直放 `rules/` 要靠 d3 過線,見 finding 6。
- **`Systems/test-guard`:** 不屬回滾範圍,不影響。計劃自己把第 5 層 SGC-4 與否決的關係放在要人裁第 6 項。
- **`Issues/hook卸載殘留註冊`、`Systems/hook逾時預算`、`Systems/lumos-cli-lifecycle`(★INVARIANT★ re-inject 位元組保留):** 不影響。`merge-claude-settings.py`、`HOOK_BUDGET`、`stop-lint-hook.py` 都沒動。
- **`Systems/pitfalls-code-loop`、`Systems/lumos-cli-read`(★INVARIANT★ search 預設排除 superseded):** 不影響。計劃沒碰審查範圍或搜尋濾網。
- **`Systems/csharp規則包`:** 見 finding 1 與 4。about_code 的加減要分開列。

最嚴重 severity 是 major,blocking 共 2 條(finding 1、2)。

我只動了暫存目錄,實驗用的 `/tmp/lumos-seat-work/CSharp規則包地基與回合結束檢查/回滾-sonnet` 已刪。沒有程序佔用,也沒有碰 repo。
