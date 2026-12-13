severity: major

我把投稿裡每個會寫帳、寫快取、寫計劃的入口都列出來逐一問過。下面先列入口,再列 finding。

**入口與「寫錯怎麼發現、怎麼退」**

| 入口 | 寫什麼 | 寫錯時怎麼發現 | 怎麼退 |
|---|---|---|---|
| 範圍 1,`situation-rule --point` | 用過期回指自動帶出的子條款;人裁事件多 `parent_reach_stale` | 要自己去讀 jsonl,`lumos gov` 看不到(finding 3) | 手動搬那一行(finding 3) |
| 範圍 3,同一指令 | `--parent none` 寫成頂層條款;不再寫 `no-reach`、`no-scope` | `parent_via` 是 `none-flag` | 手動搬 |
| 範圍 4,`choice-kill` | 續跑快取多存;run 那筆事件 | 無新欄位 | 刪快取 |
| 範圍 5,`_choice_cov_dir` | `lumos-cov-main` 標記檔、複製來的 `.exec` 與 `.base.json`;run 那筆的 `cov_seeded` | 只有 run 那筆有 `cov_seeded`,壞法與 reach 事件沒有(finding 1) | 刪快取(finding 5) |
| 範圍 7,筆記與說明 | 說明文字、舊計劃開頭一段 | 無 | 還原提交 |

**1. 用沿用來的覆蓋判出的存活,事後找不到、也救不回**
- 節:〈回退〉第 1、3 條,〈實務隱患〉第 1 條,〈範圍〉5。
- 引句:「已寫進計劃的子條款與帳上的事件不用救(多的兩個欄位舊讀者不讀)」
- 引句:「懷疑沿用到過期覆蓋:刪掉快取資料夾後對那幾行 `choice-kill --only` 重判」
- 引句:「複製了幾個覆蓋資料檔記在 run 那筆的新欄位 `cov_seeded`」
- 問題:
  - 沿用來的舊覆蓋會讓某測試被誤判成沒經過某行,於是 `cov_judge` 把壞法記成 survived 且 `via cov`,同時寫出 reach 事件。這種假存活的判讀會留在帳上。
  - 溯源只有 run 那筆的 `cov_seeded` 一個計數。每個壞法的事件(`cov_judge` 寫的)、reach 事件的欄位裡都沒有「這是沿用來的覆蓋」的標記。
  - 〈回退〉只說「那幾行」,沒說怎麼找出是哪幾行。〈回退〉第 1 條說「帳上的事件不用救」,對這批假存活不成立。
  - 這批事件要重判,但不能靠一般重跑,見下面第二個 file 與 `選擇點覆蓋快取看內容_計劃.md:85`。
- 查證:
  - file: `scripts/lumos:91589` reach 事件有 `run_id`。
  - file: `scripts/lumos:91606` 到 `91615` `cov_judge` 的 survived 事件靠 `_choice_event_extra(... self.run_id ...)` 帶 `run_id`,另有 `cov_sha`。所以只能「找 `cov_seeded` 大於 0 的 run,再用 `run_id` 撈事件」。
  - file: `scripts/lumos:90577` `_choice_kill_pick` 對 `via cov` 的 survived,只要 `cov_sha` 相同且該筆 `head_sha` 不在抽查判錯集合就帶過去不重跑。
  - file: `scripts/lumos:90997` `cov_sha` 由測試雜湊、壞法所在檔、`new_sha`、初始化腳本版本組成,不含沿用與否。刪快取後不帶 `--only` 的重跑,照樣把假存活帶過去。
  - file: `docs/lumos-toolchain-knowledge/Projects/選擇點覆蓋快取看內容_計劃.md:85` 自己寫「cov_sha 不綁快取指紋」。
  - 〈回退〉第 3 條的 `--only` 能重判是對的(`only is None` 才帶過去),但漏了「怎麼知道要對哪幾行用」。
severity: major
- blocking: 是。照字面實作,上線後退回或懷疑沿用出錯時,沒有辦法列出受影響的壞法,假存活也會在帳上一直留著。
- 補法:每筆壞法事件與 reach 事件標記是否用了沿用覆蓋,或在〈回退〉寫明「找 `cov_seeded` 大於 0 的 run,再用 `run_id` 撈該 run 內 `via cov` 的 survived,逐行 `choice-kill --only`」。

**2. 沿用快取沒有可持續的開關,但 RETIRE-IF 預設有**
- 節:〈回退〉第 2 條,RETIRE-IF,〈範圍〉5。
- 引句:「沿用快取:刪掉 `.lumos/note-audit/choice-cov/` 就整份重量」
- 引句:「查到一次覆蓋抽查判不一致、而那次 run 的 `cov_seeded` 大於 0,就先關掉沿用(回到整份重量)再查」
- 問題:
  - 範圍 5 沒定義任何開關或環境變數。刪資料夾只影響刪完那一次:下一次 `_choice_cov_dir` 會重建資料夾並寫標記檔,之後換提交時又會從它複製。
  - RETIRE-IF 的「先關掉沿用」,除了還原提交以外沒有機制可做。
  - 同樣的缺口還有範圍 1 的「用測試變動之前的回指」。〈回退〉第 2 條只講排序和擋下沒有開關,沒提這項,第 4 條也只管事後搬條款。
- 查證:file: `scripts/lumos:91079` `_choice_cov_dir` 每次都建資料夾並算 key;目前沒有旗標可跳過複製。`choice-kill --no-cov` 會連整個覆蓋一起關,不是只關沿用。
severity: major
- blocking: 是。不改的話,RETIRE-IF 的第一步無法執行,實作者會做出關不掉的行為。
- 補法:在範圍 5 加一個「不沿用」的開關,或在 RETIRE-IF 與〈回退〉改寫成「只能還原提交」。

**3. 用了過期回指自動帶出的父條款,提示放在無人看顧流程裡沒人讀,而且 gov 看不到那個欄位**
- 節:〈範圍〉1,WHY 3,〈實務隱患〉第 1 條。
- 引句:「唯一候選自動帶時確認畫面多印一行」
- 引句:「AI 代跑時那一行提示很容易被略過」
- 問題:
  - WHY 3 用「AI 代跑時只印提示會被略過」,把「沒有候選來源」改成擋下。範圍 1 對「回指是測試變動之前量的」卻只多印一行確認畫面提示,就自動帶出父條款,兩處的判斷標準自相矛盾。
  - 回指過期代表之後新加的測試沒算進去,自動帶錯的風險比有效回指高。
  - 追蹤手段只剩 `parent_reach_stale`,但 `lumos gov` 讀帳時不會顯示它。要找回錯的那幾筆,只能直接讀 `.jsonl`。
  - 範圍 1 只說把欄位登記進 `_GOV_FIELD_TYPES`。
- 查證:
  - file: `scripts/lumos:20222` 到 `20224` `_gov_row` 對 situation-rule 只帶出 `parent_via`、`gap`、`gap_via`、`gap_layer`、`gap_pending`。
  - file: `scripts/lumos:20229` choice-kill 的 `ck` 白名單有 `cov_cached`,沒有 `cov_seeded`。
  - file: `scripts/lumos:19602` `gov --stats` 的人裁段只照 `parent_via` 統計。
  - 所以〈實務隱患〉第 1 條寫「靠 … `cov_seeded` 欄位追得到」,在 gov 這層是追不到的。
severity: major
- blocking: 是。不改的話,「自動帶錯父條款要怎麼發現」只剩人手動讀 jsonl;而 WHY 3 的同一個理由就推翻了範圍 1 的自動帶。
- 補法:過期回指改為沿用候選但一律擋下請人指定;或把兩個新欄位加進 gov 的白名單。

**4. 範圍 3 取代了舊計劃的行為,舊計劃條款與綁定測試沒被列進修改清單**
- 節:〈範圍〉3 與 7,WHY 3 的代價。
- 引句:「開頭加一段指到這份(哪兩處行為被改)」
- 引句:「[noclause:只改說明文字與舊筆記的指路]」
- 問題:
  - 舊計劃[[Projects/選擇點存活寫回成子條款_計劃]]的 S5、S7 條款寫著「沒有候選來源時寫成最後一條頂層條款、`parent_via` 是 no-reach、no-scope」,並綁了測試。這些測試在新行為下會變紅。
  - 範圍 7 只在舊計劃開頭加一段指路,而且標了 noclause,等於不改舊條款也不改測試。
  - 照字面實作,舊計劃條款跟新行為矛盾,還原與前進都會留下不一致的條款。
- 查證:
  - file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活寫回成子條款_計劃.md:155` 舊 S5 條款綁 `t_situation_rule_point_parent_from_reach`;同檔 `:157` 的 S7 綁 `t_situation_rule_point_parent_csharp`。
  - file: `scripts/test_lumos.py:159352`、`:159385`、`:159477`、`:159506` 現有測試斷言「寫成最後一條頂層」與 `parent_via` 是 `no-reach`、`no-scope`。
  - file: `scripts/lumos:94686` 與 `:94689` 現行寫出 `no-scope`、`no-reach`。
severity: major
- blocking: 是。不改的話,實作者交付後現有的綁定測試全部紅,舊條款也不會跟著修。
- 補法:範圍 7 明列要改的舊條款與測試。

**5. 沿用所留下的檔,〈回退〉第 1 條沒提,另有部分複製的邊界**
- 節:〈回退〉第 1 條,〈範圍〉5。
- 引句:「快取資料夾裡的標記檔舊版不認得、當一般檔留著,資料夾照舊被清」
- 問題:
  - 回退後留下的不只標記檔,還有複製來的 `.exec` 與 `.base.json`。它們的檔名是測試名、測試所在檔內容與覆蓋初始化腳本版本的雜湊,舊版會當成命中,24 小時內照用。
  - 這些檔的修改時間被保留成原本量的那一刻,所以舊版不會覺得它們比較新、也不會提早丟掉。
  - 範圍 5 的條件是「資料夾裡還沒有任何覆蓋資料檔」才複製。如果複製中途出錯,已複製的檔留在裡面,往後就不會再補複製,只能整份重量(spec 自己說「照舊整份重量」,但沒說殘留的處置)。
- 查證:
  - file: `scripts/lumos:31523` 快取檔名由平台、測試名、簽章與 `_CHOICE_COV_INIT_VER` 組成,內容不含主體指紋。
  - file: `scripts/lumos:91041` 期限看修改時間。
severity: minor
- blocking: 否。只影響回退後 24 小時內的快取,刪資料夾即可,但〈回退〉應提一句。

**6. 〈回退〉第 1 條說「六處行為」,範圍有七項(其中第 7 項是說明)**
- 節:〈回退〉第 1 條,〈範圍〉。
- 引句:「還原功能提交:六處行為都回到改動前。」
- 問題:行為變動是第 1 到 6 項,第 7 項是說明與筆記,算法一致,只是沒講清楚。
severity: minor
- blocking: 否。措辭。

**已讀,無 finding 的部分**
- 舊版讀帳遇到不認得的欄位:讀帳是走表的鍵,不是走事件的鍵。
  - file: `scripts/lumos:20139` 到 `20142` `_gov_event_types_ok` 只迴圈 `_GOV_FIELD_TYPES` 的鍵,事件裡多出來的 `cov_seeded`、`parent_reach_stale` 不影響該行被保留。
  - file: `scripts/lumos:20183` 到 `20185` 型別不對才跳過整行。
  - 所以〈回退〉第 1 條「多的兩個欄位舊讀者不讀」是對的。兩個新欄位若型別寫對(整數、布林),新讀者也不會丟行。
- 新舊版交替跑時的快取互清:
  - file: `scripts/lumos:91100` `_choice_cov_prune` 只看資料夾,不讀資料夾裡的檔,標記檔不會讓舊版清錯。
  - file: `scripts/lumos:90805` `_CHOICE_COV_KEEP = 2` 時,新版先複製再清,不會把來源先清掉,spec 這一點寫對了。舊版建的資料夾沒有標記檔,不會被拿來當來源(S9 有案例)。
- 交叉引用:`Projects/選擇點存活寫回成子條款_計劃`、`Projects/選擇點覆蓋快取看內容_計劃`、`Projects/CSharp選擇點回指_計劃`、`Verification/選擇點存活寫回成子條款_實驗專案實跑_2026-12-12` 都存在。`_clause_body_of(line, keep_code=True)`、`_kill_measure_singles`、`_choice_is_test`、`_GOV_FIELD_TYPES` 等也都存在。
- 帳本只追加與刪檔:〈回退〉沒有要求改帳,沒有發現需要改寫歷史帳的步驟。
- 圖譜節點:
  - 〈Systems/規格閘〉不受影響,只改父條款候選與寫回的判法,不碰殺傷力驗證與同意紀錄。
  - 〈Systems/guard-kill〉的兩條 INVARIANT 都針對 `guard kill` 的 rc 優先序與 `--json` 輸出,這份改的是 `choice-kill` 的覆蓋量測,不碰那兩條。

**實務隱患逐類**
- 帳(治理帳):有,見 finding 1、3(溯源與可見性)。
- 快取:有,見 finding 2、5。
- 計劃寫回:有,見 finding 3(自動帶錯父條款只能手動搬)、4(舊條款與測試不一致)。
- 資安與金流:無,這份只改本機快取與計劃寫回,不碰憑證與交易。

最嚴重 severity:major;blocking 共 4 條(finding 1、2、3、4)。
