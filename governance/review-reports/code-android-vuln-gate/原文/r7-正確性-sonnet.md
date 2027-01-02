severity: minor

三個函式跟主線逐字相同,拆出去沒有拆壞一般專案。但「函式相同」不等於「行為相同」:名字帶換行的圖譜資料夾,體檢的輸出跟主線不一樣。另有兩處問題單的敘述對不上程式。

### F1 拆掉跳脫後,體檢在換行資料夾名上比主線多印一行冒充行(歸屬題 ①;be-api-compat)
severity: minor
blocking: 否
引句:「warn([_VAULT_SLUG_UNKNOWN.format(vault=env.vault)], "圖譜資料夾名推不出 slug,紀律區塊沒辦法比對:",」
file: `scripts/lumos:5313`
依據: repro: 用主線版與分支版主程式,各在圖譜資料夾名為 `x\nINJECTED-LINE-knowledge` 的臨時專案跑 `doctor`
```
base doctor lines starting INJECTED: 1
repo doctor lines starting INJECTED: 2

-  (無 scripts/templates/graph-discipline.md 範本,略過 Check D)
+  ⚠ 圖譜資料夾名推不出 slug,紀律區塊沒辦法比對:
+      • 圖譜資料夾 …/docs/x
+INJECTED-LINE-knowledge 的名字推不出 slug(…或名字裡有換行、控制字元)——把它改名成 …
-⚠ 發現 1 個 issue (2 篇)
+⚠ 發現 2 個 issue (2 篇)
```
1. `run_doctor` 的原文跟主線相同,但它呼叫的 `_slug_of_vault` 在分支上多擋了控制字元,回傳 None。
2. 主線遇到換行名字走不到這則警告。分支會走到,而這次差異拿掉了 `_risk_paths_show`,所以原樣印出第二行冒充行。
3. 問題數多 1。`--strict` 與 `--ci` 在我的專案裡兩版本來就是 rc 1。乾淨專案會不會因此從 0 變 1,我沒有實跑。
4. 「體檢遇到換行名字」這條路徑現在沒有測試:原本的 `doctor` 案例隨拆分刪掉了。`docs/-knowledge` 那支仍守著同一個分支的進入點,但不含控制字元。

歸因:有證據的修復回歸(差異中該行由 `_risk_paths_show(env.vault)` 改回 `env.vault`,而取名函式的新擋法仍在)。

### F2 問題單說整件事主線就是這樣,其中一行其實是這次才會出現
severity: minor
blocking: 否
引句:「主線一直是這樣,不是這次改出來的。」
file: `docs/lumos-toolchain-knowledge/Issues/圖譜資料夾名帶換行時體檢歸檔反安裝照樣印.md:35`
依據: repro: 同 F1,主線版體檢沒有「推不出名字」那則警告,分支版有。
1. 同篇〈症狀〉把「推不出名字」那則警告列在內。
2. 主線的 `_slug_of_vault` 對換行名字回傳原名,不會印那則警告。這一行是這次分支改出來的。
3. 接手的人若照這句去主線重現,重現不到警告那一行。

歸因:有證據的修復回歸(同 F1)。

### F3 問題單寫提交前掛鉤有兩處同一句,實際只有一處
severity: minor
blocking: 否
引句:「兩處,收工檢查放行時的同一句。」
file: `scripts/hooks/pre-commit:423`
依據: file: `scripts/hooks/pre-commit:423`
1. 「筆記放在這個資料夾」在 `scripts/hooks` 底下只出現一次,在 `pre-commit` 第 423 行。
2. 同一支掛鉤另一處印資料夾名的是第 297 行的 `git diff --cached -- ${GRAPH_ROOT}`,文字不是那一句。
3. 照字面去找第二處會找不到。「收工檢查放行時」那一處對得上,在 `check-graph-sync.py` 第 1147 行。

歸因:未判定(新問題單的敘述問題)。

## 〈拆分四問〉

### ① 三個函式跟主線逐字相同嗎
相同。我用 AST 取頂層定義逐字比對:
```
run_doctor same 2396
cmd_archive same 138
cmd_deinit same 91
```
`git diff -U0 3c87cf6f -- scripts/lumos` 的區段裡沒有落在這三個函式內的。

再沿呼叫鏈找分支改過的頂層定義(作者的比對沒涵蓋這一層):
- `cmd_archive`、`cmd_deinit`:走得到的定義都沒改。
- `run_doctor`:走得到且改過的有 `_slug_of_vault`、`_VAULT_SLUG_UNKNOWN`、`_lint_new_config`、`_LINT_NEW_DEFAULTS`、`_GOV_LOCAL_PAIRS`。
- 前兩個造成 F1。不拿帶換行的名字去比紀律區塊是合理的;缺點是警告原樣印名字,而且沒有體檢端的測試。
- 後三個屬於這條分支的其他功能,在一般專案上沒有看到輸出差異(見 ③)。

### ② 有沒有拆漏
沒找到。我用 `git grep` 在排除 `governance/review-reports` 與 `docs/.ledger` 後找「體檢/歸檔/反安裝」配「跳脫/控制字元/換行/消毒」,並另查 `skills`、`README`、測試檔。
- 計劃的 r5 紀錄仍寫「也先跳脫控制字元」,但下一行 r6 紀錄已寫明拆出去,屬歷史紀錄。
- `lumos-cli-lifecycle` 的 PITFALL 已改成「還沒擋」。
- `t_vuln_folder_name_cannot_speak` 的說明字串只講推送與初始化,沒有殘留。

### ③ 有沒有拆壞
沒有。`_risk_paths_show` 與 `_kill_esc` 仍有其他呼叫端,差異沒有新增匯入或變數。

兩版主程式在我的臨時專案實跑,資料夾名用 `foo-knowledge`、`我的 專案-knowledge`、`knowledge`:

| 指令 | 結果(三種名字皆同) |
|---|---|
| `doctor` | rc 0,輸出相同(167 行) |
| `archive` | rc 0,輸出相同 |
| `deinit --dry-run` | rc 0,輸出相同 |
| `deinit --dry-run --keep-graph` | rc 0,輸出相同 |

換行資料夾名下,`archive` 與兩種 `deinit` 預覽也相同,只有 `doctor` 不同(F1)。含換行的筆記檔名下,`recent`、`archive`、`doctor` 兩版相同,都原樣印,跟問題單寫的一致。

測試:`-k t_vuln_folder_name_cannot_speak` 9 passed;`-k t_vault_slug_round_trip` 17 passed。

### ④ 兩篇新問題單對得上程式嗎
- **合併指令那篇:**四個症狀、根因、修好的條件都對得上。`not_run_here` 確實用 `f"- name: {n}\n" in text` 比原文;守名單的測試只認 `LUMOS_\w+_STARTER_`;真流程檔那條斷言擋不住「永遠列整份名單」(我讀碼判斷,沒有實際改壞跑)。
- **資料夾名那篇:**症狀大致對得上,例外是 F2、F3。
- **重現字串:**兩篇都只寫「見卷證」,沒有可照做的字串。
- **格式:**兩篇 `lumos lint` 都是 0 問題。
- **另一個觀察(不列發現):**帶 `--name` 的 `init` 在換行資料夾旁不會擋下,會另建 `docs/p-knowledge/`。已有圖譜的提示有跳脫,`CLAUDE.md` 沒寫進那個名字。

## 證據包與固定席
- **E849b47a95498(`kotlin-hints.yml:29`):**誤報: E849b47a95498 理由:那行是 `with open(...)`,會自動關閉。
- **Ef0676b7270bf(`scripts/lumos:76650`):**誤報: Ef0676b7270bf 理由:`_dn_read` 同樣用 `with open`。
- **固定席節點:**
  - `lumos-cli-lifecycle` 的重注入合約不受影響,這次差異沒碰注入路徑。
  - `bound-tests-gate`、`guard-kill`、`pitfalls-code-loop`、`kotlin規則包`、回合結束寫法檢查、測試執行器、main 直推盲區那篇,它們的掛鉤與閘程式都不在這次差異裡,不受影響。
- **be-authz:**沒有端點或授權改動。
- **資料狀態:**這次差異沒有新的寫入格式或刪除路徑;反安裝的刪除邏輯跟主線相同。

## 未驗範圍
- `deinit` 的互動確認那一行與實際刪除沒有跑,只靠原始碼逐字相同判定。
- 沒跑全套測試,也沒跑真的 Gradle 或合併指令。
- 整條分支其他功能不在本席範圍。

臨時目錄已刪。跑的兩支測試都綠,沒有留下紅燈現場。`init --force` 的實驗用我臨時目錄裡的 HOME,真正的 `~/.claude` 設定裡查不到我的路徑。

最高等級:minor
