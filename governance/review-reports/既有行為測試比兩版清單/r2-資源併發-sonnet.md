severity: major

以下發現都對照 `scripts/lumos` 的現況查過。第 1 條和第 2 條的 git 失敗情形另在自己的臨時 repo 實跑過。臨時目錄已用指定的字面指令刪除。

### 1. 「驗不了」與「這次沒驗成」在現成函式裡是同一種回傳值
severity: major
blocking: 是(照字面實作會在 S6 與 S7 之間選錯,git 失敗可能被當成驗不了而放行)

引句:「| 這次沒驗成 | 找不到而歷史沒抓全;git 失敗;逾時 | 擋,講原因與指令(補抓歷史、重跑) |」

1. `_NsTrJudge._tree` 只回 yes、no、undecidable 三類。平台根在 repo 外(detail 是 `outside`)、跟子模組有關、git grep 失敗、列子模組清單失敗,全部回 `("undecidable", 細節)`。
2. `_NsTrJudge.__call__` 另有逾時的 `("undecidable", "逾時")`,以及 `("skip", "時間用完")`、`("skip", "平台跳過")`。spec 的四格表沒有說 skip 歸哪一格。
3. 實跑結果:終點給不存在的提交時回 `('undecidable', 'git grep rc=128:fatal: unable to parse object…')`,跟「平台根在 repo 外」同一類。
4. 實作者把 undecidable 整類當「驗不了」,git 失敗就會印「沒驗」並往下走。整類當「沒驗成」,子模組與 repo 外的平台就被擋,S7 不過。
5. S6 只要求測逾時,git 失敗回 rc 128 與列子模組清單失敗這兩條沒有測試會抓。
6. 建議:讓 `_NsTrJudge` 回傳可機判的原因代碼(不要靠比對中文 detail),spec 列出每個代碼與 skip 歸哪一格。S6 加「git 回錯誤碼」與「列子模組失敗」兩例。
7. 附帶:`st["notes"]` 裡的字串寫的是「判不了(…),不擋」。規格閘若照印,風險低被擋時會同時看到「不擋」。

file: `scripts/lumos:69592` 一帶的 `_NsTrJudge._tree`、`_submodule_hit`、`__call__`。

### 2. 找計劃第一個提交這一步,git 失敗或逾時分不出「還沒進歷史」
severity: minor
blocking: 否(風險低照樣擋,錯在原因與指令)

引句:「舊版本是計劃第一次進 git 的那個提交的上一個。`_plan_first_commit` 的 git log 加 `-m`」

1. `_plan_first_commit` 在 OSError、逾時、rc 非 0 時都回 None,跟「沒進歷史」相同。
2. 表格寫 git 失敗與逾時算「這次沒驗成」。照現有函式做,會印「先提交計劃」,而使用者已經提交過,照做沒有用。
3. 「歷史完整」靠 `_plan_head` 的淺複製旗標。它在失敗或逾時時回 `(root, None, False)`,不看提交是否為 None 就會當成歷史完整,印「當時沒有」。
4. 規格閘這一處呼叫沒有傳 timeout,這是既有行為。`-m` 的成本我量過:本 repo 約 4900 個提交、597 個合併,單檔查詢從 0.09 秒變 0.12 秒,不是問題。
5. 建議:讓這支分得出三種結果(查到、沒有、沒查成),呼叫端給 timeout,`_plan_head` 回 None 時算沒驗成。

file: `scripts/lumos:16682`(`_plan_first_commit`)、`scripts/lumos:16711`(`_plan_head`)、`scripts/lumos:17819`。

### 3. 20 秒預算把建索引算在內,而 `_spec_gate_prepare` 交出來的索引還沒建
severity: minor
blocking: 否(要建索引超過約 20 秒的大 repo 才會發生)

引句:「`_spec_gate_prepare` 把它建好的平台索引一併交出來,不另建一份。」

1. `_platform_test_index` 是惰性的。`_spec_gate_prepare` 只呼叫 `resolve_test_refs`,沒有呼叫 `methods_for`。
2. `_NsTrJudge.__init__` 先記 `t0`,第一次判斷時 `_mset` 才掃整個平台根,所以掃描時間吃掉 20 秒預算。
3. 掃超過 20 秒時,第一條的 git grep 只拿到 0.1 秒,其餘全部回「時間用完」。實跑模擬(預算 1 秒、建索引 1.2 秒):第二條回 `('skip', '時間用完')`。
4. 後果是風險低被擋,訊息叫人重跑。掃描時間每次一樣時重跑也過不了,而「沒驗成」這一格沒有給出路。
5. 本 repo 建索引量到 0.9 秒。
6. 建議:建 judge 之前先對會用到的平台呼叫 `methods_for`,讓預算只算 git 查詢。

file: `scripts/lumos:32500`(`_platform_test_index`)、`scripts/lumos:69257`(`_NS_TR_BUDGET`,註解寫「從建索引起算」)。

### 4. 多守的既有測試一出錯或逾時,存活會變成「跑不出結果」,而這種不受回報上限限制
severity: minor
blocking: 否(放行出口仍在,缺的是 spec 沒寫這個後果)

引句:「條款全標既有行為的 Kotlin、C# 計劃,以前只提醒,以後改到的判斷沒有測試抓到就要處置。」

1. `_choice_kill_judge` 在沒有任何測試強殺掉時,只要有一支回 error、逾時或弱證據,整個壞法記 `no_result`。
2. `_choice_push_judge` 對 `no_result` 是每一行都擋;`survived` 只擋 `_choice_cap_pick` 抽中的那幾行。
3. 加進一支慢的或不穩的既有測試(例如整合測試),原本只抽查的存活行會全部變成必擋。`no_result` 每次都重跑,不穩的測試不會自己消失。
4. 「變嚴」只寫了沒抓到要處置,沒寫這條路。
5. 建議:在〈實務隱患〉寫明,並加一條驗收:keeps 測試逾時時的判定與出口。

file: `scripts/lumos:107022`(`_choice_kill_judge`)、`scripts/lumos:111570`(`_choice_push_judge`)。

### 5. 單一壞法跑完全部守的測試超過總時限時,重跑不會前進
severity: minor
blocking: 否(⚠ 需要很慢的測試才會撞到,沒有量過真專案)

引句:「效能:選擇點要多跑標了既有行為的測試,存活的壞法會把守的測試全部跑過。」

1. 存活壞法的測試次數從「沒標 keeps 的支數」變成「全部支數」,倍數沒有上限。原本 2 支、加上 8 支 keeps 就是 5 倍。
2. C# 不走合併快篩,程式明寫一律逐支跑。覆蓋挑測試這條路只支援 Gradle,所以 C# 是純線性。
3. 預設總時限 1800 秒。一個壞法沒跑完就不記帳(`run` 在 `halted` 時不呼叫 `finish`)。`_choice_kill_pick` 把沒紀錄的排最前,下次又從同一個壞法開始,後面的壞法永遠輪不到。
4. 收尾提示只說「再跑一次 lumos choice-kill」,照做不會前進,推送一直停在缺紀錄。出路是調大 `--max-seconds` 或放行,spec 沒寫。
5. 這個結構是既有的,本設計放大了撞到的機率。
6. 建議:在〈實務隱患〉寫明倍數與出路。整次跑下來一個壞法都沒判完時,提示改成叫人調大 `--max-seconds`。

file: `scripts/lumos:108500` 一帶的 `stop` 與 `run`、`scripts/lumos:107334`(`_choice_kill_pick`)、`scripts/lumos:110277`。

### 各節結果
- 為什麼、需求原話、範圍、不做:已讀,無 finding。
- 做法:範圍 1 見第 4、5 條,範圍 2 見第 1 到 3 條。範圍 3 共用同一支判定,第 1 條的分類問題同樣適用,提醒會講錯原因。
- 驗收條款、預期值表:S6 覆蓋不足見第 1 條。
- 依據來源、回退、審計修正紀錄:已讀,無 finding。

### 風險類逐類
- **併發:** 無。只讀 git、不建暫存檔,多會談同時寫入不在範圍。
- **效能:** 見第 3、5 條。
- **資源釋放:** 無新增。`subprocess.run` 逾時會收掉直接子程序;`ls-tree -r` 的輸出整份進記憶體,大小隨檔案數成長。部分複製時 git 自己開的抓取程序我沒有實測是否殘留。
- **回滾:** 無。帳的格式沒變。
- **相容:** `_plan_first_commit` 加 `-m` 也會影響 `drift fix` 的 c4 呼叫端,合併時才加入的計劃會從查不到變查得到,方向是好的。

### 附加節點
- **`Systems/規格閘`:** 沒有合約行,不會破壞合約。它講 keeps 的三處會過時,spec 的收尾已列入要改。
- **`Issues/標錯既有行為的測試沒有可靠的檢查`:** 計劃連結,沒有合約行,不影響;它的狀態由收尾結案處理。

最嚴重的是第 1 條:現成判定函式分不出「驗不了」與「這次沒驗成」,blocking 共 1 條。
