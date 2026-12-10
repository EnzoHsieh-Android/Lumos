severity: major

先講結論:〈回退〉兩種退法對 Kotlin 與已寫下的帳都站得住,帳讀不懂的疑慮查無實據。但設計有三處照字面實作會出事:列出選擇點等手動入口對 Kotlin 的判法、預期值表一列設定檔形狀、強制環境變數的適用範圍與回退。

## 先答你問的幾件事(已查證)

- **舊版讀得懂新帳**:`CS-` 列號在舊版治理統計的排序鍵裡落到 `10**9`,排最後。
  - file: `scripts/lumos:18829-18832`(`_row_key`)
  - file: `scripts/lumos:18591-18607`(`_gov_choice_by_row` 對列號沒有格式假設)
  - file: `scripts/lumos:83044-83056`(`_choice_ledger_index` 以 `(file, fp)` 為鍵,檔不再被掃就查不到)
  - file: `scripts/lumos:83018`、`83272`(型錄雜湊只記不比,舊版不會因它誤判)
  - file: `scripts/lumos:45936-45954`、`45956-45966`(放行檔裡 `choice:` 開頭的 C# 放行只被計數,不會讓舊版出錯)
- **本機新版、CI 舊版不會卡死**:這個 repo 的 CI 不跑選擇點那一道。選擇點只在推送前掛鉤(`scripts/hooks/pre-push:619`)與 `code-loop pass` 預判(`scripts/lumos:77887`)跑,兩者同一份安裝。
- **Kotlin 守的測試雜湊不變**:現況 `_choice_guard` 就只留 `kotlin-junit` 的測試(`scripts/lumos:83180`),同語言過濾對 Kotlin 結果相同。
- **進行中的舊計劃不會被突然要求**:`_choice_requirement` 以計劃日期對生效日判(`scripts/lumos:86644-86647`),與設計一致。
- **入口與出口對照**:
  | 入口 | 非綠時的出口 | 退版後 |
  |---|---|---|
  | 要不要求 | 補 `lands_in`、或設 `LUMOS_CHOICE_SINCE_CSHARP` 到未來 | 出口失效但閘已不在 |
  | 守的測試篩選 | 沒同語言測試只提醒、不擋 | 不適用 |
  | 總開關 | 兩個環境變數 | 同上 |
  | 開跑前檢查 | 改 `run_cmd` | 檢查消失 |
  | 合批編譯預設 | `compile_check: false`、`--no-compile-check` | 設定鍵舊版也認 |
  | 逐支編不過 | `lint-waive choice:...` 標「不適用」 | 放行檔留著無害 |
  | 誠實層 | 純提醒,不擋 | 同上 |
  | 表壞 | 設定生效日環境變數到未來 | 同上 |

## 風險類逐類

- **守衛面**:生效日起,宣告 C# 平台的專案改到 `.cs` 而沒碰到計劃會被擋「無規格」。設計已承認,出口也寫了。退版後 `.cs` 不再被擋,且誠實層照第 0 層列出。
- **回滾**:見下面 finding 3。
- **資料遷移/相容**:無新問題,理由見上方已查證項。
- **併發、外部呼叫**:dotnet 常駐程序的處理見 finding 3。
- **資源、權限、不可逆**:不在我這一席的立場內,已讀,無 finding。

## Findings

**1. 手動入口對 Kotlin 的判法**
severity: major
blocking: 是——照字面實作會讓既有 Kotlin 手動指令在未宣告、或生效日未到時變成什麼都不列,既有 `t_choice_` 測試必紅,違反 S1 與「Kotlin 一個字不變」。
引句:「語言表裡、專案宣告了它的測試平台、而且生效日不晚於今天的語言」
- 位置:〈用詞〉「實際看的語言」,以及範圍 2 的「列出選擇點的指令用宣告且已生效的語言」。
- 問題:設計沒有把 Kotlin 排除在「宣告且已生效」之外,只在誠實層寫了「Kotlin 照現在一律算」。
- 現況:`choice-points` 完全不看宣告平台,也不看生效日。
  - file: `scripts/lumos:82927-82975`(`cmd_choice_points`)
  - file: `scripts/lumos:83005-83007`(`_choice_since` 只有 `_choice_requirement` 與 `_choice_push_round` 兩個呼叫端)
- 佐證:`t_choice_points_scan` 在沒有 `.lumos/config.json` 的臨時 repo 跑 `choice-points`,環境 `LUMOS_CHOICE_SINCE` 預設為 9999-12-31,仍期待列出 `.kt` 行。
  - file: `scripts/test_lumos.py:146069-146081`(`_choice_cli`)
  - file: `scripts/test_lumos.py:146462`(模組層級預設)
  - file: `scripts/test_lumos.py:146117`(期待列出的斷言)
- 同一族還有 `choice-kill`、`lint-waive choice:`、`situation-rule --point`、判讀材料。它們走同一組 `_choice_compute`,設計要求六個入口共用分流。
- 建議:寫明這幾個入口對 Kotlin 無條件有效。只有 C# 受「宣告且已生效」限制,並補一列預期值。

**2. 預期值表一列的設定檔形狀是錯的**
severity: major
blocking: 是——照這列寫測試,輸入會被當成設定錯誤或「沒宣告」,得不到預期的「要求」,與〈用詞〉互相矛盾。
引句:「{"platforms": {"api": {"test_profile": "csharp-xunit", "test": {"run_cmd": …}}}}」
- 位置:預期值表「S4 多平台寫法」那一列,在 `S4 設定檔存在但只有 knowledge_dir` 之後。
- 問題:多平台設定的 profile 鍵叫 `profile`,`run_cmd` 與平台同層,不在 `test` 底下。
- 佐證:
  - file: `scripts/lumos:6568-6572`(`load_platforms` 讀 `spec.get("profile")`,不認得會丟 `ValueError`,`run_cmd` 讀 `spec.get("run_cmd")`)
  - file: `scripts/lumos:87703`(`_unseen_decl_cfg` 用 `sp.get("profile")` 判宣告)
- 結果:這份設定在 `load_platforms` 會丟設定錯誤,在誠實層的宣告判斷裡則是「沒宣告」。
- 同表上一列(單平台 `test_profile` 加 `test.run_cmd`)才是對的。

**3. 強制環境變數落在共用入口,既不受生效日管,也不在〈回退〉的清單裡**
severity: major
blocking: 是——既有 C# 專案的合約測試閘在工具更新那一刻就被改慢;「臨時關」與「拿掉語言表一列」都退不掉;〈回退〉卻宣稱兩種退法退完都是「沒檢查、有講」。
引句:「加在現有清理環境變數的那個共用入口,只對 C# 平台」
- 問題:這三個變數(`MSBUILDDISABLENODEREUSE`、`DOTNET_CLI_USE_MSBUILD_SERVER`、`UseSharedCompilation=false`)加在共用入口,不看生效日。
- 佐證:
  - file: `scripts/lumos:29151-29170`(`_kill_run` 是唯一開測試程序的地方,簽名沒有平台參數,Popen 的 env 是 `_choice_shard_scrub_env()`)
  - file: `scripts/lumos:78429`(合約測試閘走同一支)
  - file: `scripts/lumos:29467`、`29515`(guard-kill 走同一支)
- 影響:兩件事。
  - 實作者不知道要不要讓合約測試閘與 guard-kill 也帶這三個變數。
  - 若帶了,既有 C# 專案每次推送的合約測試閘,工具一更新就被關掉常駐編譯,且不受 `LUMOS_CHOICE_SINCE_CSHARP` 管。
- 〈回退〉那段列出「不隨 C# 那一列拿掉而退」的共用改動,只有寫檔保留換行與掃描解析,漏了這一項。
  - 引句:「寫檔保留原換行、掃描解析改查語言表這兩處是共用路徑的改動,不隨 C# 那一列拿掉而退」
- 建議:要嘛只在 choice-kill 那條路上帶、寫明參數怎麼傳;要嘛擴到整個 C# 並補進回退說明與生效日管轄。

**4. 計劃日期早於生效日時,誠實層靜默**
severity: minor
blocking: 否——不影響字面實作的正確性,是「沒檢查、有講」的覆蓋範圍沒講全。
引句:「而且碰到的進行中計劃日期不早於那個語言的生效日」
- 問題:範圍 7 說關掉的各種情形都有講,但 `.cs` 在「宣告且生效日到了」時就算看過。碰到的計劃都早於生效日而「不要求」時,不檢查也不提醒。
- 這就是你問的「生效日當天進行中的舊計劃」那條路:不被要求,也不被告知沒檢查。
- 與 Kotlin 現況對稱,但這是 C# 剛上線的過渡期,建議至少印一行。

**5. 開跑前檢查沒定義 `run_cmd` 缺失或非字串的行為**
severity: minor
blocking: 否——實作者可以自己補,但 S6 沒有對應的列。
引句:「一律先照 shell 規則切詞再比對」
- 問題:範圍 6 明寫推法對缺、清單、數字都回「推不出」且不丟例外,範圍 3 的三道檢查卻只講「切不開」。
- 後果:`run_cmd` 缺、是清單或數字時,切詞可能丟例外,變成 traceback,而不是設計想要的「離開碼 2 加原因」。
- 建議:S6 補這三種輸入。

**6. 既有 Kotlin 加 Java 專案的誠實層提醒字樣會變**
severity: minor
blocking: 否——只是字樣,掛鉤只靠「提醒:」開頭;但與「Kotlin 路徑訊息逐字相同」的總述不符。
引句:「其他語言(例如宣告了 Java 平台、改到 `.java`)那一句裡的」
- 現況:
  - file: `scripts/lumos:87866`(寫死「選擇點只看 Kotlin」)
- 設計改成「選擇點只看 Kotlin、C#」。S13 只涵蓋「只宣告 Kotlin」,漏了 Kotlin 加 Java 這種常見混編組合。
- 建議:要嘛承認這是 Kotlin 專案訊息的唯一變動,要嘛讓這句在沒宣告 C# 時維持原字樣。

**7. `LUMOS_CHOICE_SINCE_CSHARP` 設成非日期時的行為沒寫**
severity: minor
blocking: 否——只影響緊急出口的可靠度。
引句:「`LUMOS_CHOICE_SINCE_CSHARP` 有設就用它;沒設而 `LUMOS_CHOICE_SINCE` 有設時,取它與 C# 常數兩者較晚的那一天」
- 現況:
  - file: `scripts/lumos:83005-83007`(`_choice_since` 對非 YYYY-MM-DD 的值退回常數,等於閘仍開)
- 問題:〈回退〉與「無規格」的出口都靠這個變數。打錯日期時,是照 Kotlin 的做法靜默退回常數,還是報錯,設計沒說。
- 建議:寫明並補一列預期值。

**8. 「缺紀錄」的處置句沒有指向長期失敗時的出口**
severity: minor
blocking: 否——出口存在(`lint-waive` 標「不適用」或生效日環境變數),只是訊息沒講。
引句:「那些行維持沒跑(推送前照缺紀錄擋,訊息裡本來就有重跑的指令)」
- 現況:
  - file: `scripts/lumos:86683-86686`(`缺紀錄` 的處置句固定是「跑 lumos choice-kill 記帳」)
- 問題:暖身建置或開跑前檢查長期失敗(例如掛鉤環境無法還原套件)時,使用者只會被指去重跑一個一定失敗的指令。環境變數出口只寫在「無規格」與「表壞」兩種訊息裡。
- 建議:缺紀錄且原因是環境沒就緒時,附上這個出口。

## 牽連節點判定

- **`Systems/kotlin規則包`**:大致不影響。Kotlin 那一列的值原封搬進語言表,自檢程式加參數而不改預設,S8 守載入隔離。例外是 finding 6 的訊息字樣。
- **`Systems/guard-kill`**:受影響,見 finding 3。guard-kill 是 choice-kill 與 situation-rule 的「唯一判法」,共用 `_kill_run`。其餘的壞法判定、逾時與歸因只對 C# 平台分流,不碰八態判定與 rc 優先序合約。

## 總結

最嚴重 severity 是 major,blocking 共 3 條(finding 1、2、3);另有 5 條 minor,blocking 皆為否。

沒有寫入任何檔案,沒有建立臨時目錄,所以沒有需要清理的暫存。
