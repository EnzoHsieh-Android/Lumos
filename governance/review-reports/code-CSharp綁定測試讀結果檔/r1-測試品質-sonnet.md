severity: minor

這八支新測試大多真的打到正式程式。假指令只做一件事:往結果夾寫 .trx、印字、回離開碼。判定表、結果夾、讀取、判決、記帳、規格閘和推送前閘都走真的程式碼。預期值也是照計劃〈預期值表〉的字面值或工作十七的真實結果檔寫的,不是把實作重寫一次。

假 .trx 的形狀(`TestDefinitions`、`UnitTest`/`TestMethod`、`UnitTestResult`)和真檔的結構對得上。解析器只認 `testId`、`id`、`className`、`name`、`outcome`,所以缺了真檔的其他欄位沒影響。

基線 `-k bound_tests_cs_` 是 227 全過。我做了 41 處改壞實驗(放在複本,不是 8 處),結果如下。

### 改壞實驗(41 處)

**測試會紅(34 處):**
- 停用「命中的筆有不是 Passed 也不是 NotExecuted 就判紅」:13 紅。
- 只認 Failed 才紅:4 紅。
- 綁定名的 `+` 不換成 `.`:2 紅。
- 說明改成原因在前、修法在後:5 紅。
- 原因碼 `no-trx` 先於 `over-limit`:6 紅。
- `read_nonzero` 改 True:1 紅。
- 結果夾不刪:5 紅。
- `started` 永不傳:2 紅。
- `started` 為 None 也傳:2 紅。
- 逾時也讀結果:1 紅。
- 不呼叫殘骸清理:2 紅。
- 沒有 C# 綁定也清:1 紅。
- 清理用錯前綴:2 紅。
- 結果夾前綴改掉:2 紅。
- 平台根寫絕對路徑:20 紅。
- `cs_reasons` 把紅的也算進去:4 紅。
- `TreatNoTestsAsError` 偵測改成 `=false` 也算:3 紅。
- 偵測改成只看字樣:1 紅。
- 兩句 `no-reader` 說明對調:4 紅。
- `reader_ok` 不看配套:10 紅。
- `unfilterable` 回傳的 `hints` 清空:3 紅。
- 兜底 `unclassified` 改記 `no-match`:1 紅。
- 截斷量法不補 `ts`、`commit`:1 紅。
- 不截斷 `cs_items`:3 紅。
- `no-match` 說明少括號固定句:2 紅。
- 巢狀深度的 `over-limit` 不特判:1 紅。
- `non_cs_unproven` 恆假:1 紅。
- `no-reader` 常數少一句 `_ENV_MISSING_WHYS`:2 紅。
- `not-executed` 改成要全部 NotExecuted:2 紅。
- 整套跑的去重鍵不含指令:91 紅。
- 整套跑不教加 `{method}`:1 紅。
- 判定表不傳 profile:1 紅。
- `_cs_lang_row` 不看 `run_env`:5 紅。
- 通用那句永遠印:3 紅。
- `timeout` 的原因碼寫成 `exit-code`:2 紅。

**測試仍全綠(7 處):**
- 平台根標籤一律用設定原字串:等價改動。預設平台落回 `.`,`api` 這種寫法本來就跟解析後相同。
- `not-executed` 與 `no-match` 的判斷順序對調:等價改動,沒有命中的筆就不可能有 NotExecuted。
- 下面三條 finding 各自對應的四處,見下。

### 守不住的判斷(三條 minor)

### 通用那句「設定檔在 test.run_cmd」何時印,沒有任何斷言守
severity: minor
blocking: 否,只影響提示文字,不影響擋或放行
引句:「check("S5 同上:Kotlin 那條不進 cs_reasons 與 cs_items、照舊在 nodes;回傳字典的 non_cs_unproven 為真、cs_reason_codes 是排序過的 C# 原因碼」
file: `scripts/lumos:80194`

把 `_bound_unfilterable_generic` 改成只看 `no-trx`,也就是拿掉 `non_cs_unproven` 那一項,`-k bound_tests_cs_` 是 227 全過。擴大到 `-k unfilterable` 是 4 全過,擴大到 `-k bound` 是 798 全過。S10 條款要求「非 C# 證不出時印」,測試只驗了字典欄位,沒驗印出來的字。「混著非 C# 證不出時有印」和「純非 C# 證不出時有印」兩條都沒有案例。

### S8 在放行分支與非 C# 平台的提醒沒守
severity: minor
blocking: 否,只影響提示文字
引句:「check("S8 code-loop check 印 red 分支(_cl_say_bound)→ 標準輸出有「提醒:」那一行、標準錯誤沒有」
file: `scripts/lumos:91506`

兩處改壞測試都全綠(227 全過):
- `_cl_say_bound` 在 green 狀態不印 `hints`。計劃寫「各分支都印」,`code-loop check` 只驗了 red 和 unfilterable。
- `_bound_cs_hints` 不看平台是不是 C#。沒有「Kotlin 平台的指令含 `TreatNoTestsAsError=true` 不得提醒」的反例。

### 整套跑判綠時的 `whole-suite` 說明沒守
severity: minor
blocking: 否,只影響說明字串,判綠本身有守
引句:「check("S1 整套跑、綁 M5、結果檔裡 M5 一筆 Passed → 綠", v[:2] == ("green", None), str(v))」
file: `scripts/lumos:79630`

判綠時把說明恆設為空字串,測試仍全綠。這條斷言只看 `v[:2]`,沒看說明那欄。

### 穩定性與其他觀察(不另列 finding)

- `t_bound_tests_cs_unproven_reason` 裡「一條 rc=3、一條 sleep 30」的案例把逾時設成 1 秒。機器很忙時(我跑的時候 load 約 7),python 子程序啟動超過 1 秒就會把 `exit-code` 判成 `timeout`,有時間相依的偶發紅風險。我這幾十輪都沒遇到。
- 刪不掉結果夾的案例用 `chmod 0o500` 製造。以 root 跑(例如某些容器 CI)擋不住刪除,那條會紅。
- 這幾支測試依賴 `governance/review-reports/CSharp測試守衛/evidence/w17/files/lib/` 底下的卷證。卷證被整理或搬走就會紅。
- `len(m._ENV_MISSING_WHYS) == 3` 是硬寫的數字。以後多加任何環境缺的 profile 會誤紅。
- 配套在時的「工作執行緒不重載」那條斷言,載入只發生在主執行緒前置檢查時成立(我實測 `loads` 是 `[True]`)。若整個行程先前已載入配套,`loads` 為空,斷言恆真。
- `t_cs_choice_run_env` 刪掉的那項「合約測試閘跑 C# 時只跑一次」,已由 `t_bound_tests_cs_result_dir_per_run` 的 `log` 長度與環境變數斷言取代。涵蓋沒有退步。
- 結果夾清理的一天門檻測試改的是系統暫存區的檔案修改時間。它只動 `lumos-bttrx-` 前綴,所以不會誤傷別的前綴。

### 總結

三條 finding,最高 minor。S1 到 S11 各列在 `t_bound_tests_cs_*` 都找得到對應斷言,沒有斷言比表寬的地方。S3 是 manual 條款,我沒驗。

實際跑了基線 `-k bound_tests_cs_`(227 全過),加 41 處在複本上改壞實作的實驗。其中 `non_cs_unproven` 那處另用 `-k unfilterable`、`-k bound` 各擴大測了一次。

沒驗到的有三項:
- 不需要真 dotnet,所以真 `dotnet` 寫出的 .trx 沒對過。形狀只對了工作十七的樣本。
- 時間相依的偶發紅只讀碼判斷,沒做壓力重跑。
- 以 root 跑的情形只讀碼判斷。

唯讀紅線有守:沒碰 `lumos-csharp-l3-s3` 本體。改壞實驗都在臨時複本做,臨時目錄已用字面絕對路徑刪除。
