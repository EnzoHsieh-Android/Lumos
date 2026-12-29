severity: major

### F1 「沒有要處置的」逐語言結論行,改完後沒有任何測試在守
severity: major
blocking: 是
file: `scripts/lumos_tests/test_122_spec_gate.py:778`
引句:「check("沒改到看得懂的程式檔:印一行講不適用", _r == [] and out.strip() == f"{P}這次沒有改到 Kotlin、C#、Swift 的檔,不適用", out + err)」
依據: repro: `grep -rn "這次不用處置" scripts/lumos_tests scripts/test_lumos.py | wc -l`
```
0
```
- 原本 `t_push_gates_say_one_line_each` 斷言有且只有一行 `…選擇點:這次不用處置(…)`,而且逐語言講原因。`test_114` 的設定檔壞掉那段也比對過同一行的開頭。
- 這份 diff 把兩處都拿掉了。`test_122` 的現場現在走到更早的「這次沒有改到…的檔,不適用」分支。
- 正式碼 `scripts/lumos:118117`(`_ChoicePushRun.account` 的 `self.quiet("這次不用處置(…)")`)仍在,會走到它的情況是:改到了三語言的檔,但全部不用查(例如只改測試檔,或該語言沒宣告平台)。
- 把那一行連同它的 `if` 刪掉,測試仍全綠。這時 `say()` 在沒有 `scan_langs`、沒有 `probs` 時也不印任何東西,整道閘不出聲,看不出有沒有查。

### F2 假掃描器的對照樣本命中由樣本字串自己推出,C#、Swift 樣本壞了測試照綠
severity: major
blocking: 是
file: `scripts/lumos_tests/test_102_choice_kill.py:70`
引句:「return {r["sample"]: [_choice_hit(r["sample"], r["row_prefix"] + "1", "a < b", mv={"A": "a", "B": "b"})] for r in rows.values()}」
依據: repro: 把 C#、Swift 的 `sample` 換成 `// a < b\n`,用本機真的 ast-grep 0.51.2 呼叫 `m._choice_sample_check(Path('.'), x)`
```
csharp ('', ('tool', '掃對照樣本沒有命中(工具或規則在這台機器上不能用)'))
swift ('', ('tool', '掃對照樣本沒有命中(工具或規則在這台機器上不能用)'))
```
- `_choice_fake_sg` 與 `_cs_fake_sg` 拿語言表的 `sample` 當鍵,自己造一個命中。字串裡只要還有 `a < b`(即使在註解裡),假工具就說命中。
- 現行三個樣本用真工具都掃得到,我跑過,回 `('0.51.2', None)`。問題在以後改樣本或規則包時沒有東西守。
- 我 grep 了 `scripts/lumos_tests`,沒有任何測試用真工具對 C#、Swift 的樣本呼叫 `_choice_sample_check`。這兩個語言走推送判定的測試(`_cs_push`)都用假工具。Kotlin 有 `test_121` 的真工具推送測試間接守到。
- 樣本或規則包改壞後的後果:每一次改到 C#、Swift 的推送,都被擋成「沒查成·工具」,並叫人重裝一個沒壞的工具。

### F3 掃描失敗那條的帳上原因斷言,空清單也會過
severity: minor
blocking: 否
file: `scripts/lumos_tests/test_104_spec_gate.py:512`
引句:「all(r.startswith("沒查成") for r in last_reasons()),」
依據: file: `scripts/lumos_tests/test_104_spec_gate.py:512`
- `last_reasons()` 在沒有任何 `blocked` 事件時回 `[]`,`all([])` 是 True。
- 舊版逐次斷言事件筆數 `n0+1`、`n0+2`、`n0+3`。新版三條裡,掃描失敗這條是空真,檔讀不了與讀帳超時兩條完全不看帳。
- 掃描失敗時若不寫治理帳,這支照樣綠。別處的測試仍守著工具、單一檔、設定讀不懂三種會記帳,但 `_choice_compute` 失敗這條路沒有斷言。改成 `last_reasons() == ["沒查成·環境"]` 就守得住。

### F4 打錯平台名的案例改了名稱,但沒有斷言「往外丟」
severity: minor
blocking: 否
file: `scripts/lumos_tests/test_114_cs_choice.py:736`
引句:「check("S4 {\"test_profile\": \"csharp-xunt\"}(打錯)→ 判不了(往外丟、講工具不認得),不當成宣告了", "csharp" not in req and m._platform_declares(r2, "csharp-xunit") is False, f"{req} {whys}")」
依據: file: `scripts/lumos_tests/test_114_cs_choice.py:736`
- 前面的 `try/except` 只在有丟例外時驗型別和訊息,沒丟例外也照走。
- 把 `_choice_requirement_langs` 在未傳 `declared` 時對壞設定改成靜默回「不要求」,這條仍綠,與名稱宣稱的「判不了(往外丟)」相反。
- 推送判定那條路有傳 `declared`,它的壞設定行為另有 `kotlin-junt` 案例守著,所以只列 minor。

### 其餘 hunk 的判斷
- **提醒改擋**:下列斷言跟著新規則收緊,沒有放寬:S6 缺工具、S20 檔讀不了與超時、S23 型錄缺檔、二進位或 UTF-16 的 `.cs` 與 `.kt`、設定檔壞掉、沒有圖譜資料夾。
- **掛鉤版本**:`test_054`、`test_055` 的版本號由 2 升 3、指紋更新,與 `_PP_HOOK_API_MIN=3` 一致。
- **`lambda p,n: True`**:`test_103`、`test_105` 的過期判定略過了「測試還在不在」,但 `test_choice_checked.py` 的 S25 另外守著。
- **直接呼叫內部方法**:`test_121` 與 `test_122` 直接呼叫 `no_plan`、`lines`,事件記帳改由別的整條路測試守。

### 固定席節點與證據
- **bound-tests-gate 的合約**:我這包沒改 `code-loop check` 跑綁定測試的期望,不影響。
- **guard-kill 的兩條合約**:沒有改到 rc 優先序或 `--json` 的測試,不影響。
- **lumos-cli-lifecycle、lumos-cli-read**:沒有改 re-inject 或 search 的測試,不影響。
- **測試假綠形態**:F3、F4 是斷言可空過的同類形態,不是「翻紅釘缺前置斷言」本身。
- **code-loop 守衛 main-direct 盲區事故,及測試執行器節點**:本包只改掛鉤介面版本與中斷測試的假規格閘回傳碼,沒有放寬主線直推的守衛。
- **只列名的節點**:我這包是既有測試期望的改動,沒看到會破壞它們宣稱行為的地方。
- **新增殘留**:`git diff --name-only f56fbe08d2b7..HEAD` 裡沒有 `residual-index.json`,也沒有治理帳,所以沒有新增。
- **證據包 Ecb762a4d1c3a**(`scripts/lumos` 第 49069 行的資源類):這行是 `_env_test_only("LUMOS_TTY", …)` 的開啟,不在我這包的測試改動裡,不判。

實驗只在記憶體裡替換模組變數,沒改任何 repo 檔;我的臨時目錄已刪。沒有跑 `-k` 或整套測試,F1、F3、F4 是讀碼加 grep 推得的。

最高等級:major
