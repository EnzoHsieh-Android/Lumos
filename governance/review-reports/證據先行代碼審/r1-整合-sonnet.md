severity: major

我是照這份設計動手的接手者。通讀各節後,對 `scripts/lumos`、`scripts/merge-claude-settings.py`、`scripts/hooks/claude/dispatch-lens-hook.py` 逐項核對語意。secret-scan 讀的是本機分支 `csharp-sec-b`。另外有一個不是這份 spec 本身的小問題:我前面為了讀 `csharp-sec-b` 建的暫存目錄已刪(只刪我自己那一層)。

**F1 證據包快取「不設過期」,連逾時、沒裝的結果都釘死**
severity: major
blocking: 是——照此實作,安裝工具或重試之後,同一範圍的「資安沒掃到」會永遠出不來,實作者會做出壞系統。
1. spec 位置:〈範圍〉2「鍵只含 repo、base、head 與證據包格式版本,不含表態紀錄、不設過期」,加上 S3、S16、〈範圍〉6 第三點。
2. 重現:
   - 宣告了資安掃描命令,但第一次暖鏡頭時工具逾時或沒裝。
   - 證據包記成「沒檢查/資安沒掃到」並存進永久快取。
   - 使用者裝好工具、改了 `evidence_pack.security_scan.cmd`、或 secret-scan 的放行檔,同一個 base..head 的鍵不變,永遠讀到舊結果。
   - spec 只替「快取裡沒有」的情況給了補跑指令(S5),沒替「有但已過時」的情況給刷新路徑。
3. 佐證:
   - file: `scripts/lumos:78488`——現行派工鏡頭對「算不出來(逾時、暫時讀不出)的那次不寫快取」,理由是不讓之後每次派工都拿到「算不出來」直到 sha 改變。spec 的做法正好相反。
   - file: `scripts/lumos:76635`——現行鏡頭快取鍵還帶 `extra`(表態記錄雜湊),用來讓舊快取自然 miss。spec 把這一欄整個拿掉,又沒補上等價的失效機制(宣告命令的雜湊、工具版本、放行檔)。
   - file: `scripts/lumos:76662`——現行讀取端有 `ttl_sec=1200`。

**F2 secret-scan 命中在範圍內中間提交、之後被刪掉的行,會被 S2 整筆丟出證據包**
severity: major
blocking: 是——真外洩的密鑰在證據包裡消失,只剩來源狀態列一句原因。
1. spec 位置:〈範圍〉6 第一點(`--json` 印「規則、檔、行、提交前 8 碼」)、S2「有位置的來源缺檔或缺行的筆不進證據包」、〈實務隱患〉對外送出「切片取自改動後的檔」。
2. 重現:
   - 範圍 base..head 裡,第 1 個提交加入密鑰、第 2 個提交刪掉那一行,head 版本檔裡沒有那行。
   - secret-scan 掃的是範圍內每個提交,命中帶提交。
   - 證據包要的是「改動後版本的切片」,所以 head 找不到那檔或那行,依 S2 這筆被丟掉。
   - 歷史裡的外洩反而是最該列給審查員的。
3. 佐證:
   - file: `scripts/lumos:60888`(`csharp-sec-b` 分支)——`cmd_secret_scan` 以 `--diff A..B` 逐提交掃(`commits`、`merges`、`content_commits` 欄位),不是掃 head 工作樹。
   - spec 沒定義「命中所在提交的檔案版本」要不要當切片來源,也沒定義這類筆算不算缺行。

**F3 S20 的 `rule:` 合格範圍比〈範圍〉3 的「規則條款編號」窄,真依據會被降級**
severity: major
blocking: 是——實作 S20 會把合法的規則依據機械降成沒依據。
1. spec 位置:〈範圍〉3 與驗收條款前言寫「規則條款編號」(`rule:<規則代號或條款>`),S20 卻只認「這一輪 `rN-evidence.json` 的規則清單」與「pitfalls 題目編號」。
2. 重現:
   - 審查員寫 `依據: rule:S11`、`rule:` 指圖譜 `RULE:`/★INVARIANT★ 合約,或專案 lint 條款。
   - 這些都不在 `rN-evidence.json`,也不是 pitfalls 題目編號,S20 判成沒依據。
   - 原報 minor 的被降級;原報 major 的要靠 S17 重現表才保得住。
3. 佐證:file: `scripts/lumos:41652`——處置閘條款綁定這一步本來就把 `[SN]` 條款當正式規則。spec 自己認這類條款是依據,卻沒讓判法接得到。
4. 另有一個子問題:S20 沒說 `rN-evidence.json` 不存在時(S5 路徑:證據包沒附上、派工照常)`rule:` 怎麼判。S8 對「沒這個檔」也沒定義,可能整輪的 `E` 依據全判沒依據。

**F4 S13 與〈範圍〉5 的 token 欄位與上線日,現況不支撐**
severity: major
blocking: 是——S13 與 RETIRE-IF 的第二個量測照現況寫不出來。
1. spec 位置:〈範圍〉5「沿用記帳既有的每席 token 欄位(`canary record --tokens`)」、S13「各段每席 token 中位數」「治理帳第一筆證據包事件的日期」。
2. 問題:
   - `--tokens` 的定義是「該輪 subagent tokens(非負整數,選配)」。是整輪總量、選填,不是每席。每席中位數要除以席數,spec 沒定義。
   - `gov --stats` 目前沒有任何 token 中位數段。
   - 「治理帳第一筆證據包事件」要求有一個證據包閘事件,但 spec 沒寫證據包要寫哪個事件。
   - `_KNOWN_GATES` 是 `gov --stats` 的閘全集,漂移由測試 `t_gov_stats_gate_drift` 擋,新閘名不登記會直接紅。
3. 佐證:
   - file: `scripts/lumos:93599`——`--tokens` 的說明文字。
   - file: `scripts/lumos:21021`——只有帶了才寫入 `rec["tokens"]`。
   - file: `scripts/lumos:18745`——`_KNOWN_GATES`。
   - file: `scripts/lumos:18741`——漂移守衛註解。

**F5 S1 的編號算法在無位置來源與同行多筆時會撞號**
severity: minor
blocking: 否——撞號只讓兩筆證據共用一個編號,不會讓系統放行錯誤的東西,但編號要唯一才能當依據。
1. spec 位置:驗收條款前言「由『來源|規則|檔|行』算 sha256 取前 8 碼」、〈範圍〉1 無位置來源「檔與行寫『-』」。
2. 重現:
   - 圖譜鏡頭的多條合約行,檔與行都是「-」,spec 沒定義這類來源的「規則」欄填什麼。
   - 同一檔同一行的兩筆 SARIF 結果(同規則不同欄),或同行的兩個 secret-scan 命中(不同提交),輸入四元組相同。
   - 結果是 `E` 編號相同。S1 的測試只驗穩定,抓不到撞號。
3. 佐證:spec 內部的欄位表只列四個欄位,沒有提交、欄、內容雜湊之類的區分欄。

**F6 S19 的「每筆編號都保留」與「證據包先截到上限一半」在筆數大時無解**
severity: minor
blocking: 否——只在證據包很大的邊緣情況成立,實作者會被逼出一個沒寫的優先序。
1. spec 位置:S19、〈實務隱患〉派工詞過長。
2. 重現:
   - `_LENS_TEXT_MAX = 24000`,一半是 12000 字。
   - SARIF 範圍很大時,例如 500 筆,光編號、來源、規則、位置這四欄每筆約 100 字,就是約 5 萬字。
   - 超過一半時 spec 沒說再丟什麼。
   - 若交給既有的總量截斷,`_lens_text_cap` 是從尾端按行截,證據包排最前,會先截掉後面的圖譜固定席,這正是 S19 說要避免的事。
3. 佐證:
   - file: `scripts/lumos:77392`(`_LENS_TEXT_MAX`)。
   - file: `scripts/lumos:77403`(`_lens_text_cap`)。
   - 以上是從截法推出來的;spec 的 S19 範例只寫 30 筆,沒有覆蓋這個量級。

**F7 證據包在暖鏡頭裡的執行位置與暫存工作樹的釋放沒定義**
severity: minor
blocking: 否——這是可實作時補上的設計,不改變驗收條款的對錯,但現在沒寫會逼實作者自己決定資源釋放。
1. spec 位置:S4「暖鏡頭時同時產生證據包」、〈實務隱患〉Semgrep「一律在乾淨的暫存工作樹裡跑」。
2. 問題:
   - 現行暖鏡頭是背景行程加鎖檔,等待端只等「鏡頭快取檔出現」。若證據包的外部掃描跑在同一個暖行程、同一個等待視窗內,掃描慢會拖到整個鏡頭逾時,而鏡頭本身不依賴證據包。
   - 暫存工作樹在逾時或被訊號中止時的清理路徑,spec 沒寫。
   - 實務隱患只答了「不當零筆」,沒答「暫存工作樹與子行程有沒有確定釋放」。
3. 佐證:
   - file: `scripts/lumos:78090`——現行等待端只輪詢 `_lens_cache_read`,有 `.warming` 鎖檔避免重複暖。
   - `csharp-sec-b` 的 `scripts/lumos:61076`——secret-scan 已有 `_lint_wt_begin`/`_LINT_WT_REG` 的中止登記與 `shutil.rmtree` 收尾,spec 沒說證據包的暫存樹是否沿用。

**逐節與固定席結論**
- 白話、為什麼、範圍 1–5、驗收條款其餘條、預期值表、回退、已裁、不做、舊否決比對、依據來源:已讀,除上列外無 finding。
- 內部交叉引用:d1 到 d5、S1 到 S20、`範圍 N` 都能對到。
- 現況假設查證:`HOOK_BUDGET` 的 `dispatch-lens-hook.py` 為 60、內層 ×0.7(`_inner_budget`)約 42 秒,正確。`_lens_text_cap` 是從尾端截,正確。`_LENS_SCHEMA` 在,鏡頭快取鍵帶表態 `extra`、讀取有 1200 秒過期,正確。`--tokens`、重現表 HIT/MISS、處置閘適用 code 迴圈,都查到。
- 固定席逐條判:
  - Issues/hook卸載殘留註冊、Systems/hook逾時預算:不影響。這份只讀 `HOOK_BUDGET` 數值,不改 `merge-claude-settings.py`。
  - Systems/lumos-cli-lifecycle(sentinel byte-equal):不影響,沒碰 re-inject。
  - Systems/design-loop(處置閘第五步,設計審才要求 `.md` 審材):不影響,S11、S17 新增的判法不改第五步的判定;但 F3 的 `rule:` 窄化若進處置閘會誤降級。
  - Systems/canary-audit:
    - 第一條(record 成功必已落盤可讀回),新增的誤報、依據紀錄走同一寫帳路徑,不影響。
    - 第二條(`canary second` 純 telemetry、永不影響 gate)有風險:S11 要求「另一席複核紀錄」讓處置閘判不過,若實作者把複核記成 `canary second` 就違反這條合約。〈範圍〉4 寫的是從席報告讀出,所以字面上不違反,但沒寫明不准走 `second`,建議實作時鎖定。
  - Systems/bound-tests-gate:不影響,沒改 code-loop check 對固定席合約綁定測試的判法。
  - Systems/codex-harness、csharp規則包(連結節點):不影響。S6 沿用注入框,Semgrep 只跑專案宣告的命令,與「不接 Semgrep 社群版」不衝突。
- 〈實務隱患〉風險類逐類(金流、對外送出、正式環境不可逆、自我治理):
  - 金流「無」:理由站得住。
  - 對外送出:F2 使密鑰命中在歷史提交時進不了證據包,不是洩漏方向,但遮罩切片取的是 head 檔,對歷史命中也無效。
  - 正式環境不可逆:回放先於上線的做法站得住,但 F3 若不修,回放會大量誤降。
  - 自我治理:F1 的永久快取讓「資安沒掃到」可能永久失真。

總結:最嚴重等級 major,blocking 共 4 條
