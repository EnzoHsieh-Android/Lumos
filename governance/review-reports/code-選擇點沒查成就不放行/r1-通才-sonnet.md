severity: major

### F1 掃描時才發現的型錄表壞被新流程丟掉,受影響的檔記成「挑不出壞法」後放行
severity: major
blocking: 是
file: `scripts/lumos:118248`
引句:「res = self.compute(self.scan_langs, deadline=self.deadline, scan_timeout=max(1.0, left), pick_timeout=_CHOICE_EACH_TOTAL, but=frozenset(later))」
依據: repro: 用測試檔現成的臨時專案(C#,一支檔兩行比較),假語法樹工具對照樣本照常命中,但對使用者檔回型錄沒有的列號 `ZZ-1`(行程內呼叫 `_ckd_repo`、`_cs_fake_sg`、`_ckd_push`,執行器環境用臨時 TMPDIR 與 HOME 模擬)
```
CONTROL blocked: 1 ['[選擇點] 缺紀錄 2 行(推送範圍):']
TABLE-BROKEN blocked: 0 []
[spec-gate 推送前] 選擇點:改到的行沒有挑得出壞法的(例如只改了 log、import),這次不用處置
[spec-gate 推送前] 選擇點對帳:改到 1 支——不用查 1(不用查的理由:改到的行挑不出壞法 1)
```
- **走到哪裡**:`_choice_scan_parse` 丟 `_ChoiceTableBroken`。`_choice_compute` 接住後寫進 `res["table_bad"]`,並把該語言移出 `tables_ok`,這些檔既不進 `lines`,也不進 `unverified`。
- **新碼漏了什麼**:`look()` 只讀 `lines`、`blind`、`unverified`。接著 `lines()` 把這些檔標成「不用查:改到的行挑不出壞法」,於是放行,帳上也記成通過。
- **被刪掉的守衛**:舊的 `_choice_push_scan` 呼叫 `_choice_tables_state(res)`,有 `t_bad` 就記 blocked「表壞」擋下。
- **為什麼前置檢查擋不住**:`tools()` 只用對照樣本先驗一次。規則包裡列號寫錯的規則只要樣本沒踩到,就抓不到。
- **同根的另一處**:`recheck()` 一樣沒看 `table_bad`,放行過的檔遇到表壞會印「這次查得了——放行不算數」,然後沒有任何行要判。`res["table_missing"]` 也沒有人讀。

### F2 只改名這類推送印出空括號的「這次不用處置()」
severity: minor
blocking: 否
file: `scripts/lumos:118117`
引句:「self.quiet("這次不用處置(" + ";".join(f"{row['label']}:{self.whys[x]}" for x, row in _CHOICE_LANGS.items() if self.whys.get(x)) + ")")」
依據: repro: 同上的臨時專案,只做 `git mv src/App/Old.cs src/App/New.cs` 後呼叫 `_ckd_push`
```
RENAME [] [spec-gate 推送前] 選擇點:這次不用處置()
```
所有檔在 `account()` 開頭就有去向(沒有增行、符號連結、子模組指標)時,`declared()` 收到空清單,`whys` 是空的。使用者看到一句沒有理由的話。理由其實在 `self.acct` 裡。

### F3 記通過前的預判因「沒查成」被擋時,標題講成有行沒有處置
severity: minor
blocking: 否
file: `scripts/lumos:104427`
引句:「if not self.acct or (self.site == "pass" and not self.bad):」
依據: file: `scripts/lumos:104427`
- **輸入**:沒裝 ast-grep 的機器跑 `lumos code-loop pass`。舊版只提醒,新版由 `_ChoicePushRun` 回傳非空清單。
- **壞在哪**:`_codeloop_pass_choice` 仍印「代碼審還不能記通過:選擇點有行沒有有效處置」,`_CHOICE_PASS_TAIL` 叫人先跑 `choice-kill`。實際原因是沒查成,照這句做解不了;要看上面逐條原因裡的安裝指令。這是照程式推得的,沒有實跑。

### 被刪行為的對照結果
下列舊行為在新碼都找得到對應,或屬計劃明寫的改動:
- **改成擋**:工具不在、掃描逾時、部分檔算不出、型錄缺檔、範圍算不出。
- **仍在**:帳不在或讀不了照擋;無規格、空計劃、逐行放行照舊;沒有測試守時照舊只能人驗;同一版本同一原因不重記帳;〈待看〉照印。
- **依計劃拿掉**:「被環境變數關掉」那行改由測試用設定的無效提示接手。
- **漏掉的**:只有 F1 的表壞守衛。

### 圖譜固定席逐條
| 節點 | 判定 |
|---|---|
| `bound-tests-gate` | 掛鉤新增的 `--choice-only` 在 `code-loop check` 走獨立早返回,不經合約測試判定,我這包沒有改到它的合約 |
| `guard-kill` | 兩條 rc 與 JSON 合約所在的程式不在本包,不影響 |
| `lumos-cli-lifecycle` | 本包沒動 re-inject |
| `lumos-cli-read` | 本包沒動 search |
| `測試假綠形態` | 本包是產品碼,不影響其斷言規則;F1 這條路徑沒有測試守(`test_choice_checked.py` 裡查不到掃描期表壞的案例) |
| `測試執行器` | 型錄與 TTY 覆寫只在執行器裡生效,跟本包一致 |
| `code-loop守衛main-direct盲區` 事故 | 本包沒改代碼審留痕的判定 |
| `pitfalls-code-loop` | 預判與 light 降級有接 `no_light`;F1 那條路 `no_light` 為假,表壞時仍可能被降成 light |
| 只列名的其餘節點 | 本包沒改到它們的指令行為,只有規格閘相關節點受 F1、F2 影響 |

- **新增殘留**:沒有新增。分岔點到 HEAD 之間,`governance/residual-index.json` 與 `docs/.governance-log.jsonl` 沒有任何差異,所以沒有換編號或改字重問的問答,也沒有第二代理可對照。
- **證據包 `Ecb762a4d1c3a`**(資源,`scripts/lumos:49069`):該處只是把 `LUMOS_TTY` 改成走 `_env_test_only`,開檔與原本相同,沒有新增資源洩漏。

實驗只在自己的臨時目錄做,做完已刪;repo 沒有改動。

最高等級:major(F1)
