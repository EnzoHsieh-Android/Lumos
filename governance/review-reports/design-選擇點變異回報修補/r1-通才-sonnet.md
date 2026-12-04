severity: major

通才席的審查報告(第 1 輪)。我讀了整份 spec,並對照 `scripts/lumos`、`check.py`、型錄、`scripts/test_lumos.py` 與圖譜查證。沒有跑會寫帳的指令,也沒有改任何檔。

## Findings

**1. 〈做法〉4、S9:`CHOICE_FIRST_CAND` 自檢看解析後的列,會讓既有合成型錄測試全紅,spec 沒給解法**

- 位置:〈做法〉4 與驗收條款 S9。
- 問題:自檢要求鍵是「表裡的列號」、值在「那一列候選」裡,否則整張表判壞。現有的合成型錄只有 C-1(NUL,候選 `!!.`)與 C-2(API)。照字面實作,`choice_tables(合成型錄)` 會回報「C-3、C-4 不在表裡」和「C-1 的候選不含 `$A >= $B`」。
- 會紅的既有測試:
  - `t_choice_table_batch2` 的「型錄有 NUL 類…→ 認得、不擋」,斷言 `not probs`。
  - 同一支裡的 `retired=C-40` 等多案,對 `probs` 做精確比對。
  - 另有 `_CB3_SYN_CAT` 那支,以及 `scripts/test_lumos.py` 的 152230 那處。
- 兩條路都有代價:改全部合成型錄 fixture,或對缺列放寬檢查。放寬又違反 S9「鍵不是表裡的列號要回報」。spec 只提醒改釘 C-1~C-4 壞法內容與「測試掛住」字樣,沒提這批 fixture。實作者得自己選。
- 同族:型錄用「已撤列號」撤掉 C-1~C-4 任何一列,整張選擇點表就判壞,要先去改 check.py。spec 沒寫這個耦合。`_choice_tier_problems` 只看常數、不看列,所以沒有這個問題。
- 佐證:
  - file: `scripts/test_lumos.py:150968`(`_CB2_SYN_CAT` 只有 C-1、C-2)
  - file: `scripts/test_lumos.py:150995`(斷言 `not probs`)
  - file: `scripts/test_lumos.py:151498`
  - file: `scripts/test_lumos.py:152230`
  - file: `configs/ast-grep/kotlin-android/check.py:1529`(`choice_tables`)
- 引句:「讀選擇點表 應 在 CHOICE_FIRST_CAND 的鍵不是表裡的列號、或值不在那一列候選裡時回報問題、整張表判壞」
- 引句:「自檢要看解析後的列,所以放在讀完列之後」

severity: major
blocking: 是 — 實作者會被 S9 與至少 4 支既有測試逼著自己決定,不改 spec 就沒有不矛盾的做法。

**2. 〈做法〉2、S3/S4:逾時摘錄為空時,「最後輸出:」後面會接上重複的 detail**

- 位置:〈做法〉2 與驗收條款 S3、S4。
- 問題:`_choice_kill_judge` 取摘錄的寫法是 `r.get("fail_excerpt") or r.get("detail")`。spec 要把 `detail` 開頭設成「逾時:壞版測試跑超過時限 N 秒」。
- 失敗情境:spec 自己的 S3 測試命令(`sleep`)沒有任何輸出,`_kill_fail_excerpt("")` 回空字串。於是 reason 變成「壞版測試跑超過時限:上限 2 秒:最後輸出:逾時:壞版測試跑超過時限 2 秒」。
- 後果:同一句講兩遍,而且「最後輸出:」標籤是假的。S4 只比 startswith,測試照綠。
- 佐證:
  - file: `scripts/lumos:82378`(judge 取摘錄)
  - file: `scripts/lumos:28159`(`_kill_fail_excerpt` 對空輸出回空)
- 引句:「假測試命令:被改的檔含壞法字樣時才 `sleep 30`、否則立刻成功(基準約 0.1 秒)」

severity: minor
blocking: 否 — 只是訊息冗餘,不影響判定,實作者不會因此做出壞系統。

**3. 〈做法〉2、S5:`gradle` 欄位只判「是不是 Gradle」,提示卻寫成 Android 專屬**

- 位置:〈做法〉2、S5。
- 問題:`_gradle_task_list` 只回答有沒有 Gradle 段。非 Android 的 Gradle 專案(純 JVM 的 kotlin-junit 平台)逾時,也會印「Android 的 Compose 與 Espresso…」提示。這時的逾時成因多半是無窮迴圈之類,提示會誤導。
- 現成可用的判法:repo 已有 Android 判法(`_KT_BUILD_ANDROID`、`_android_build_texts`),spec 沒用,S5 也沒有「Gradle 但非 Android」的案例。
- 佐證:file: `scripts/lumos:80745`(`_gradle_task_list`)
- 引句:「`gradle` 為真時同一行下面多印一行提示」

severity: minor
blocking: 否 — 只會多印一行不準的提示,不影響判定。

**4. 〈做法〉2 末行、〈落點〉:要改的既有測試點名過寬,同時漏了一處要同步的計劃條款**

- 位置:〈做法〉2 末行與〈落點〉。
- 過寬:「治理帳『跑不出結果原因前 5』統計那幾支」與 `_choice_event_extra` 截斷那支,是手造帳列餵給統計器,不經過 `_choice_kill_judge`。
  - 這兩處的測試:file: `scripts/test_lumos.py:147296`、file: `scripts/test_lumos.py:147309`、file: `scripts/test_lumos.py:147244`。
  - 它們不會因改字樣而紅,反而是「舊帳『測試掛住』照舊統計」的覆蓋。改成新字樣會讓舊鍵不再被測。
  - 真正會紅的只有三處:file: `scripts/test_lumos.py:146264`、file: `scripts/test_lumos.py:149691`、file: `scripts/test_lumos.py:149692`。
- 漏掉:`Projects/改動選擇點都要有需求守住_計劃`(status: doing)的 S9 預期值表仍寫「reason 測試掛住」,綁 `t_choice_kill_no_result`。改字樣後,這條預期值與綁定測試脫節,〈落點〉沒列要同步。
- 佐證:file: `docs/lumos-toolchain-knowledge/Projects/改動選擇點都要有需求守住_計劃.md:273`

severity: minor
blocking: 否 — 多改測試與漏改文件,實作者推送前閘或審查會發現,不會做出壞系統。

**5. 〈做法〉4:修的深度只到「挑到 ROR 的行」,殘留沒有量測口徑**

- 位置:〈做法〉4。
- 問題:三級挑法的第 3 級有 AOR、ROR、LCR、UOI,同級用行指紋打亂。`if (a > 0 && b < 5)` 同時有 C-9(LCR)與 C-1/C-2,ROR 被挑中約一半。
- 更前面:同行有 API、NUL、SBR 時,第 1、2 級會先於 ROR 被挑。
- 對照:Issue 4 的症狀是「代碼審 3 輪的『測試抓不住改壞』有一半是這類」。spec 的 REVISIT 與 RETIRE-IF 只量「邊界候選被判等價放行的比例」,沒有量「含比較運算的行最終挑到邊界互換的比例」。
- 佐證:file: `scripts/lumos:81737`(同級打亂邏輯)。已確認 C-17(UOI)只收簡單識別字條件,不會搶單獨的 `daySum > CAP`,所以 Issue 的原例會被修好。
- 備註:這不是要折回〈不做〉的範圍,只是殘留沒有被任何條款或 REVISIT 度量。
- 引句:「類別先後(三級)不動,所以只有」

severity: minor
blocking: 否 — 屬已知範圍內的不完整,不影響照 spec 實作的正確性。

**6. 〈做法〉2:逾時字樣與 Issue 2 的「修好條件」字面不一致,spec 沒交代**

- 位置:〈做法〉2。
- 問題:Issue 2 寫「逾時印『壞版測試跑超過時限(N 秒)』」,spec 改成冒號前段固定、「上限 N 秒」放後面。改的理由正確(統計鍵不能隨秒數拆開),但 spec 沒標明偏離 Issue 的字面。〈落點〉要求 Issue 修好後改 done,拿 Issue 字面核對會不符。
- 佐證:`git show 9e5cdbb0decf:docs/lumos-toolchain-knowledge/Issues/壞版測試逾時被報成測試掛住加Gradle輸出.md` 的〈什麼條件算修好〉。

severity: minor
blocking: 否 — 只是文件字面差異。

## 必答檢驗點

**(③) 逾時處置決定有沒有被翻掉:沒有。**

- 既有決定:
  - file: `docs/lumos-toolchain-knowledge/Systems/guard-kill.md:22`,KEY 寫弱證據(unattributed/timeout)不放行執行錯誤。
  - file: `docs/lumos-toolchain-knowledge/Projects/選擇點變異加速第四段_計劃.md:33`,[不選] 欄含「逾時直接判殺掉」,理由是工具要的是哪一支測試守著規格。
  - spec 引用的兩處都對得上。
- 逐項核對,都不受影響:
  - verdict:`timed_out_weak` 的判定沒動,file: `scripts/lumos:29498`。
  - 停組與立即判定:`_CHOICE_STOP_ON`、`on_row` 的 `decisive` 沒動。
  - rc:`_choice_kill_rc` 對 no_result 仍是 2。
  - 推送前處置:`_choice_disposition` 不看 reason 文字。唯一讀 reason 的是 `_CHOICE_BASE_RED` 的統計排除與「跑不出結果原因」計數。
  - 統計:新舊字樣分成兩個鍵,是 spec 已認的取捨;`split(":")[0]` 的鍵邏輯 spec 描述正確。
  - 其他讀者:`hooks/` 與非文件的 repo 檔裡沒有任何程式讀「測試掛住」字樣,只有 `judge` 一處產生。
- 結論:這份設計只補訊息,沒有實質翻案。

**成本估算與排除理由:算對,理由站得住。**

- 7%:17 / 255 約 6.7%。
- 11 到 13 分鐘:17 × 40 s 約 11.3 分,17 × 46 s 約 13.0 分。
- 70 個:1039 × 17 / 255 約 69。
- 50 分鐘:70 × 40 s 約 47 分,70 × 46 s 約 54 分。
- 46 秒:4574 / 99 約 46.2。
- 引用的 Verification 筆記裡 255、1039、323、4574、99 都對得上。
- 「約五分之四」只是上限,spec 也寫了「上限」。
- 「要動一行一個壞法的資料形狀」:有效處置確實以 `(檔, 行指紋)` 為鍵,file: `scripts/lumos:82195`。排除理由成立。

## 固定席逐條判

- `Systems/guard-kill` 的 INVARIANT「rc 優先序」:不影響。rc 判定邏輯完全沒動,只多結果列欄位與 detail 前綴。
- `Systems/guard-kill` 的 INVARIANT「`--json` 成功時 stdout 恰一行合法 JSON」:不影響。`timeout_s`、`gradle` 會自動出現在 JSON 列(排除清單只列私有鍵),但仍是同一行 JSON。
- `Systems/規格閘`:choice-layer、choice-kill 的訊息與逾時處置照舊。我沒找到被破壞的合約。
- `Systems/kotlin規則包`:見 finding 1,自檢設計與既有 fixture 衝突。

## 逐節結論

- 白話:已讀,無 finding。
- 根因 1~4:對照程式碼逐項屬實,無 finding。
  - `cmd_choice_layer` 的判模式順序、同族被忽略的選項、`_kill_res_excerpts` 先挑錯誤行再取結尾、survived 固定字串、C-1~C-4 各 5 個候選,都對得上。
- 查世界:已讀。PIT、Stryker、mutmut、Android 文件的外部宣稱我沒有重新抓取,標 ⚠ 未獨立驗證。對結論無影響,因為只當佐證。
- 實測(來源):已讀,數字正確,無 finding。
- 用詞:已讀,無 finding。
- 做法 1(choice-layer 互斥):已讀,無 finding。
  - 表與現行行為對得上,`--list`、`--diff`、`--redo` 各模式讀不讀的判斷與程式一致。
  - 現有測試與 `commands/06` 文件的用法都不會被擋。
- 做法 2:finding 2、3、4、6。
- 做法 3(存活分兩句):已讀,無 finding。
  - 「沒有測試守著」只出現在 `finish` 一處。
  - `p["order"]` 扣 aborted 的 N 在單支、合併、覆蓋子集三種路徑都成立。
- 做法 4:finding 1、5。
  - `functools.partial` 只有 file: `scripts/lumos:81900` 一處。
  - 重跑路徑(`_choice_disposition` 與 `via: cov` 的 `cov_sha` 含 `new_sha`)與 spec 描述一致。
- 落點、不做、回退、依據來源:已讀,無 finding(落點的缺口見 finding 4)。
- 驗收條款、預期值表:已讀,除 finding 1、2 外無 finding。
- 實務隱患:已讀。
  - 金流、對外送出、不可逆:本席核對成立,無影響。
  - 併發、效能、資源:spec 的「無+理由」可接受。
  - 守衛面:互斥擋下附正確下法,`--list`、`--part` 多帶的退路都有交代,無 finding。

最嚴重 severity:major;blocking 共 1 條(finding 1)。
