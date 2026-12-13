severity: minor

我先看了設計稿全文,再對照 `scripts/lumos` 讀了 `_kill_measure_singles`、`_KillPrep._measure`、`_KillCovBase`(cached、settle、take)、`_situation_rule_cands_reach`、`_situation_rule_cands_scope`、`_situation_rule_point_parent`、`_situation_rule_parent_auto`、`_situation_rule_point_seg`、`_situation_rule_event_sub`、gov 統計那一段和 `_GOV_FIELD_TYPES`。沒有跑任何測試,沒有碰 repo 內的檔,也沒有建臨時目錄,所以沒有東西要刪。

## 固定席節點

- 〈Systems/規格閘〉:不影響。這份只改「列父條款候選給人看」和「沒有來源時擋下」。規格閘判門、條款句式和綁定的邏輯都不動。治理帳新增的 `parent_cands` 是追加欄位,`_spec_gate_ruled_events` 讀人裁事件時只認 plan、clause_id、clause_sha、test_name 這幾欄(`scripts/lumos:15425`),不受影響。
- 〈Systems/guard-kill〉INVARIANT「rc 優先序」:不影響。`partial` 只改量基準何時收手,不碰 survived、drifted、abort、error 的判法。`_measure` 目前也不看 `_kill_measure_singles` 的回傳值(`scripts/lumos:31538`),所以新增的 rc 都落在 `_measure` 之外。
- 〈Systems/guard-kill〉INVARIANT「--json 恰一行」:不影響。新增的「⚠」提示都走標準錯誤,而且是 choice-kill 的路徑,不是 guard kill。

## 逐條 finding

1.
severity: minor
blocking: 否。〈回退〉教的「先關」做得到,但接下來推送會被綁定測試擋住;不改只是多一次意外。
〈回退〉「先關不還原」。把 `_CHOICE_COV_PARTIAL_FRAC` 改成 1 以上,確實等於改動前的行為:
- `partial` 在第一支量完之後才會被問到,那時 `remaining()` 已經嚴格小於呼叫當下記下的 R。
- 所以 `remaining() > R * 1` 永遠為假,兩道收手判斷照舊成立。

問題在後面。S7 和預期值表把 0.5 寫死在算式裡(「剩 3 秒多於一半 2.5 秒照量第三支」),而且用真的 `_choice_cov_partial` 當 `partial`。常數改成 1 之後 S7 ① 會從「量 3 支」變成「量 2 支」而紅,`t_kill_measure_singles_partial` 擋推送。要推就得改測試總檔,而改測試總檔要先 anchor approve(使用者簽)。RETIRE-IF 第二句要「調小」常數,同樣會踩到。
引句:「要關只能還原提交或把 `_CHOICE_COV_PARTIAL_FRAC` 改成 1 以上」
file: `scripts/lumos:32746`。目前沒有 `partial` 參數,新增後 S7 的期望值綁死常數。
建議在 S7 裡用 monkeypatch 設常數,並在〈回退〉註明「改常數要同時改 S7 的期望值」。

2.
severity: minor
blocking: 否。不影響寫回行為;但 WHY 宣稱的用途只達成三分之二,後面 RETIRE-IF 的讀法要小心。
`parent_cands` 分得開「照過期清單指定的」(`stale` 加 `flag`)。但「被擋下後補 `--parent none`」和「本來就想寫頂層、一開始就帶 `--parent none`」寫出來完全一樣,都是 `parent_cands` 為 `none` 或 `no-clause`、`parent_via` 為 `none-flag`,事件裡其他欄位也沒有差別。
另外有兩處不同原因的狀態被合在一起:
- Kotlin 過期但「沒有條款經過」會被記成 `none`,跟「從沒量過」的 `none` 混在一起。
- `bad` 同時涵蓋三種原因:過期且程式變了、覆蓋不明、帳或守的測試算不出來。
引句:「不記的話三件事事後都分不出來:人照舊清單指定的父條款、被擋下之後補 `--parent none` 的、本來就想寫頂層的」
file: `scripts/lumos:94654-94705`。`--parent none` 在新流程裡也只多算一個狀態字串,沒有記「有沒有被擋過」。
RETIRE-IF 第三句靠人工回頭看計劃判斷,不依賴這個區分,所以不擋;建議把 WHY 那句改成「只分得出第一種」。

3.
severity: minor
blocking: 否。只是「承認風險要附回頭條件」這條家規沒做到,不影響行為。
RETIRE-IF 三句裡,排序那句靠「實跑或驗證紀錄累計 5 次」,但沒有任何地方規定誰、記在哪。〈回退〉開關兩處的 REVISIT 只涵蓋第二句(量不完繼續量)和「完整列前 5 條」那幾個數字。第三句(擋下)靠「人工抽查 10 筆」,也沒有 REVISIT 日期或事件觸發。
再加上計劃自己寫了「`gov --stats` 印的字不改」,抽查得手動篩治理帳,沒有指令能直接算。
引句:「排序:帳上沒有記當時的候選清單,所以這一條靠實跑紀錄」
file: `scripts/lumos:19592-19605`。`gov --stats` 只印 `parent_via` 的分類,沒有帶出 `parent_cands`。
建議第一句和第三句也各補一行 `REVISIT:` 帶日期。

4.
severity: minor
blocking: 否。還原後讀者看到過期說明,但不會讓系統行為出錯。
〈回退〉只講「還原功能提交」,漏了三件事:
- (i) 這份計劃筆記本身在更早的 docs 提交(`9aefb7b91` 等),不在功能提交裡,還原後它仍是 `status: doing`,兩條 `REVISIT:2027-01-31` 到期照樣被 doctor 點名,幾條 WHY 還在描述一個已經不存在的行為。
- (ii) 還原後舊計劃 RETIRE-IF 句尾的加註(「只拿 `parent_cands` 是 `ok` 的來算」)也拿掉了,但上線期間因被擋而補 `--parent none` 的 `none-flag` 事件還留在治理帳,而 `gov --stats` 會把它們算進「頂層」。舊計劃 RETIRE-IF「明講 `--parent none` 超過一半」就可能被灌水觸發,而且沒有任何字提醒讀的人。
- (iii) 上線期間可以先篩 `parent_cands`,但 `gov --stats` 本身不能,所以那句加註在上線期間也只能手動套用。
引句:「舊計劃開頭加的那一段與 RETIRE-IF 句尾的加註一起拿掉」
file: `scripts/lumos:19597-19603`。`via['none-flag']` 照舊進「頂層」那一格,沒有按 `parent_cands` 過濾。
建議〈回退〉補一行:還原時把這份計劃標 superseded、移除兩條 REVISIT,並在舊計劃 RETIRE-IF 註明「上線窗口內的 none-flag 事件不計入」。

5.
severity: minor
blocking: 否。診斷訊息不夠用,不影響結果對不對。
〈回退〉「怎麼看出是量不完繼續量造成的」給了兩個判準,都分不乾淨:
- 「再跑一次會接著量」那行:`partial` 有傳進去(快取拿得到)、這次又新量到至少一支時就會印,常數改成 1 以上(行為等同改動前)時照樣印,所以不能證明繼續量有開著。
- `cov_secs` 近一半、`cov_cached` 少於守的測試數:`cov_cached` 記的是這次一開始從續跑快取沿用的支數(`scripts/lumos:32385`),不是「已量齊多少支」;守的測試總數帳上也沒有。`cov_secs` 是 `pr.secs`,把量基準和分析都加進去了。
- 結果:全新複本的第一次跑,不論新舊行為,`cov_cached` 都是 0,分不開。
引句:「帳上 run 那筆 `cov_secs` 接近總時限的一半而 `cov_cached` 少於守的測試數」
file: `scripts/lumos:91813-91823`。`cov_fields` 的 `cov_cached` 來自 `pr.cached_n`。
RETIRE-IF 第二句借同一個看法,同樣只能當線索。

6.
severity: minor
blocking: 否。出口 `--parent S<n>`、`--parent none` 都在訊息裡,但教的第一條路可能很貴。
我把設計裡所有擋下(離開碼 2)的入口列出來,逐一看被擋的人照訊息走得出去嗎:
- **A**:`stale` 沒帶 `--parent`(包含只有一條候選、候選是空的兩種)。出口是 `--parent S<n>` 或 `--parent none`,不叫人重量。照做走得出去,不繞開保護:被保護的是「父條款有人看過」,而 `parent_cands` 為 `stale` 的人裁事件事後找得回來。
- **B**:Kotlin `none`(帳上沒有覆蓋回指)。訊息把「先跑 `--reach-only`」放在 `--parent none` 之前。
- **C**:Kotlin `none`(覆蓋回指是沒有條款經過)。不叫人重量,出口兩個。
- **D**:C# `none` 或 `no-clause`。出口是補家節點連結或補 `[scope:N]`,或兩個旗標。
- **E**:原有的 `truncated`、`bad`、多候選、候選都在別份計劃,訊息不變。

B 的具體情境:無人看顧的 AI 在全新複本(量基準約 53 分鐘)照訊息跑 `choice-kill --reach-only`。預設時限 1800 秒,剩下一半給基準,每次大約量 56 支,378 支要連跑 6 到 7 次。
- 這幾次跑完,覆蓋回指的原因都是「時間不夠」。
- 每次回到 `situation-rule` 都落在 `bad`(覆蓋不明),訊息又叫它重量。
- 一直重量到快取量齊,才第一次看到真的候選。

這是花時間而不是繞過保護,但訊息裡完全沒提「冷的複本可能要很多次」。
引句:「平台開了逐測試覆蓋的話,先跑 lumos choice-kill --reach-only 量這一行再重跑,候選會準」
file: `scripts/lumos:94680-94705`(現行 `_situation_rule_parent_auto` 的出口措辭)和 `scripts/lumos:32378-32390`(續跑快取命中才跳過重量)。
建議在那句補「全新複本可能要連跑多次,趕時間就直接帶 `--parent`」。

## 逐節

- 白話、為什麼、PRIOR-ART:已讀,無 finding。
- 實測、用詞:已讀,無 finding。我手算了 S7 的①到⑤,結果都對得上:
  - ① 量 3 支後回 False。
  - ③ 在量完第一支剩 5 秒、門檻 4.5 秒時照量,最後量完 3 支回 True。
- 範圍 1:已讀,判法五項與現行程式(`info["seg"]`、`info["why"]`)銜接得上,無 finding。
- 範圍 2、3、5:已讀,無 finding,只有上面的 finding 6。
- 範圍 4:已讀,無 finding。我另外確認了兩件事:
  - `_measure` 每個平台組只呼叫一次,「剩一半」是每平台各算一次,多平台的限制設計稿已寫在〈實務隱患〉。
  - `settle()` 把沒量到的記成「時間不夠」,這個原因在 `_CHOICE_REACH_TEMP` 裡,`--reach-only` 會重補。
- 範圍 6、不做:已讀,無 finding。
- 驗收條款、預期值表:已讀,無 finding。
- 回退:finding 1、4、5。另外確認了「帳上多的 `parent_cands` 欄舊版不讀、也不擋」成立:`_GOV_FIELD_TYPES` 只驗表裡認得的欄位(`scripts/lumos:20139-20143`)。
- 實務隱患、依據來源、審計修正紀錄:已讀,無 finding。

## 實務隱患鏡頭

- **守衛面:** 只有 finding 6 的訊息成本一項。
- **被擋下補 `--parent none` 繞過:** 設計稿已承認,而且 `parent_cands` 為 `none` 或 `no-clause`、`parent_via` 為 `none-flag` 的事件查得到(finding 2 說明它分不出「被擋過」和「直接帶」)。
- **金流、對外送出、不可逆:** 無。理由同設計稿所寫,不碰交易、不連網,帳只追加、快取可刪。
- **併發:** 無新風險。續跑快取沿用既有的原子寫入,鍵與期限不變。
- **效能與記憶體:** 無新風險。`--parent none` 多算一次候選,只多一次 git ls-tree 和文字相似度。排序用 NFKC 加相鄰兩字切法,輸入是單一計劃的條款行,量級很小。

最嚴重 severity:minor,blocking 共 0 條。
