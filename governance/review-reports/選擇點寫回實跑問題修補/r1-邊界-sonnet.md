severity: major

整份 spec 已逐節讀完。交叉引用的 `[[…]]` 目標(`Verification/選擇點存活寫回成子條款_實驗專案實跑_2026-12-12`、`Projects/選擇點覆蓋快取看內容_計劃`、`Projects/選擇點存活寫回成子條款_計劃`、`Projects/CSharp選擇點回指_計劃`、`Systems/規格閘`、`Systems/guard-kill`)都存在。實跑紀錄的 Kotlin 第 6 步表、C# 第 6 步表、〈工具缺陷與觀察〉第 6 條也都找得到。

1. 〈驗收條款〉S8 與預期值表 S8:夾具「時限設成估起來只夠兩三支」,依〈範圍〉4 的一半時限規則做不出「快取檔多於 2 支」。
引句:「`_KillPrep._measure` 傳的 `partial` 是「量基準這一段用掉的時間還不到進入時剩下時限的一半」」
引句:「時限設成估起來只夠兩三支;跑兩次」
- 重現:設進入時剩下時限 R、每支 t 秒、守的測試 5 支。
  - R=3t:i=1 時剩 2t,不低於 1.5t,所以量第 2 支。i=2 時剩 t,低於 4.5t,收手判斷成立。此時已用 2t,不小於 R/2=1.5t,`partial` 回假,收手。結果量了 2 支。
  - R=2.5t 同樣是 2 支。
  - 要量到 3 支,R 必須落在 (4t, 6t]。
- 所以照字面寫夾具,「`.exec` 檔數大於 2」永遠不成立。
- file: `scripts/lumos:32746-32790` 的 `_kill_measure_singles` 第一支不判、第二支起才判。收手判斷是 `remaining() < avg*left*1.5`。
- 同一個前提也讓 S7 第三案(時限夠、`partial` 恆真)不經過 `partial`,抓不到 `partial` 被拿掉。
- 實作者會為了讓 S8 綠而調整規則或夾具,二選一都偏離 spec。
severity: major
blocking: 是,驗收條款與機制互相矛盾,實作者會做出與條款不符的行為或寫出永遠紅的測試。

2. 〈用詞〉文字相似度:切片規則沒定義空白與標點,S2 預期的片段集與「沒有任何片段」都無法照字面得出。
引句:「其他連續的文字(中文等)每相鄰兩個字當一個片段,單獨一個字自己當一個片段。」
- 重現(我照字面寫了一版分詞):把空白當一般字元時,`_sr_grams("回 409 版本已變")` 得到 `{' 版','409','回 ','已變','本已','版本'}`,不是預期的 `{409, 回, 版本, 本已, 已變}`。`"版本 已變"` 會得到 `' 已'`、`'本 '` 這類帶空白的片段。
- 另案條款文字「,。」會得到 `{',。'}`,不是空集,所以「照條款號排」那一案也不成立。
- spec 沒說空白與標點是分隔、不成片段。
- 實作者必須自己決定,而且決定會改變排序結果(見第 3 條)。
severity: major
blocking: 是,同一段規格可以實作出兩種排序,而 S2 的預期值只有一種。

3. 預期值表 S2:預期排序 `[S1, S2, S3]` 與 spec 自己的算法算出來相反。
引句:「[S1, S2, S3](S1 最像;S2、S3 分數由高到低)」
- 我照〈用詞〉算 Dice(NFKC、小寫、ASCII 英數整段、其餘相鄰二字;空白與標點當分隔)。條款文字是「當伺服器回 409 但原因不是版本已變,應 不拉回重送」。

| 候選 | 分數 |
|---|---|
| S1 | 0.647 |
| S2 | 0.0625 |
| S3 | 0.0645 |

- S3 反而高於 S2,所以結果是 `[S1, S3, S2]`。
- 空白保留成片段的版本也是 S3(0.0488)高於 S2(0.0476)。
- S2 與 S3 近乎平手,預期值會隨分詞細節翻轉,不能當固定期望。
- 同一列的 `_sr_grams("回 409 版本已變")` 寫了兩次一模一樣。「全形」那一份看來在轉寫時被半形化。「三者相同」因此只剩 `.upper()` 一個有效輸入。中文與數字的 `.upper()` 沒有變化,抓不到全形處理被拿掉。
- 該列應改成分數差距夠大的候選,並把全形輸入真的寫成全形。
severity: major
blocking: 是,這一列照字面寫成測試會直接紅。

4. 〈用詞〉測試原始檔與主體指紋:`_choice_is_test` 的判法會把正式程式檔當成測試檔排除在主體指紋之外。
引句:「路徑被選擇點的測試判法(`_choice_is_test`,不帶語言額外判法)認成測試、而且副檔名是 `.kt` 或 `.java` 的檔。」
- 重現:我實際呼叫 `_choice_is_test(path, ({}, {}))`。
  - `app/src/main/kotlin/com/acme/testing/Fixtures.kt` 得 True。
  - `app/src/main/java/com/acme/spec/Rules.kt`、`.../tests/X.kt`、`.../test/Y.java` 也都得 True。
  - `src/main/.../TestHelper.kt` 與 `FooTest.kt` 得 False。
- file: `scripts/lumos:88465-88477` 的 `_choice_is_test` 把路徑段 `testing` 或 `test-utils` 當測試。它再呼叫 `_nodehome_is_test`,後者的 `_TESTMAP_DIR_RE` 認 `tests?|__tests__|specs?` 資料夾,所以 `src/main` 底下以這些命名的套件也被判成測試。
- 後果:只改這些正式程式檔的兩個提交,主體指紋會相同。快取被沿用,覆蓋回指與 `.exec` 是舊正式碼量的。這正是〈範圍〉5 與 S10 第二案要避免的情況。
- S9 只用 `src/test/` 與 `src/main/A.kt`,測不到。
- 簽名 `_choice_cov_main_key(rr, at_sha)` 也沒有 `layout`,而 `_choice_is_test(rel, layout, extra)` 必須帶。spec 沒說怎麼從被讀版本的樹取 layout。
severity: major
blocking: 是,字面實作會在正式程式有改的情況下沿用舊覆蓋,產生假存活判定。

5. 〈範圍〉5 複製舊資料夾的檔:只對標記檔要求原子寫入,複製本身沒要求,而選擇點變異有平行子程序共用同一個快取資料夾。⚠(截斷的 `.exec` 會不會被當有效資料,我沒實跑核對)
引句:「把它裡面檔名合乎快取檔形狀(24 位十六進位加 `.exec` 或 `.base.json`)的一般檔複製過來、保留修改時間」
- file: `scripts/lumos:92950` 與 `scripts/lumos:93283`。run 那筆帶 `shard`、`batch`,子程序平行跑 `choice-kill`。
- file: `scripts/lumos:93822`。每個子程序都會呼叫 `_choice_cov_dir` 取同一個程式內容指紋的資料夾。
- spec 的判斷「資料夾裡還沒有任何覆蓋資料檔」是先查後複製。兩個子程序可能同時判成空,同時複製。
- 另一個子程序在複製途中讀到半份檔:`_choice_cov_read` 只檢查 `isfile` 與大小上限。
- `cached()` 在 `_choice_cov_exec_classes(data) is None` 時會 `os.unlink` 該檔。結果是快取被互相刪掉。
- 半份 `.exec` 若被解析成功,覆蓋會被少算。`cov_judge` 之後會把「沒有測試經過這一行」記成存活,但沒跑壞法。這是假存活判定,不是少跑測試。
- 該補的規格是複製採暫存檔加 `os.replace`,以及多程序同時進入時的處理。
severity: major
blocking: 是,字面實作沒有原子性,平行跑時會有誤判風險。

6. 〈範圍〉1 `_situation_rule_cands_reach` 的「程式那一半沒變」只比壞法與壞法所在檔內容,漏掉 `_CHOICE_COV_INIT_VER`。
引句:「覆蓋指紋的四個輸入裡只有守的測試雜湊會因為加測試而變」
- file: `scripts/lumos:90997-91003`。`cov_sha` 由守的測試雜湊、壞法所在檔 blob、`new_sha`、`_CHOICE_COV_INIT_VER` 組成。
- 工具升級讓初始化腳本內容改變時,`cov_sha` 也對不上,但「程式那一半」兩項(`new_sha`、blob)仍然相等。
- 此時舊回指會被標成「守的測試變動之前量的」並沿用。實際原因是量測用的腳本不同。確認畫面與 `parent_reach_stale` 的標示就錯了。
- 候選只是提示,後果輕。判法應多比一項初始化版本。
- 〈範圍〉1 的函式簽名只寫「repo 根、被讀版本與這次的壞法」,沒列壞法所在檔路徑(讀 blob 需要)。`_situation_rule_cands_reach(info, prel, text)` 現行沒有 `x["file"]`。
severity: minor
blocking: 否,後果限於候選提示與標示不準,不影響寫入安全。

7. 〈範圍〉1 事件欄位寫入點與統計白名單:函式名不準,且漏了讀端的白名單。
引句:「補記事件共用的 `_situation_rule_event_parts` 一起帶」
- file: `scripts/lumos:87824-87837`。實際決定哪些 `meta` 鍵進事件的是 `_situation_rule_event_sub`,`_situation_rule_event_parts` 只是呼叫它。
- file: `scripts/lumos:20222` 與 `scripts/lumos:20229`。`gov --stats` 的讀端逐欄白名單只列 `parent_via`、`gap` 等,與 `cov_cached`。
- spec 只提 `_GOV_FIELD_TYPES`。新欄位 `parent_reach_stale` 與 `cov_seeded` 登記後,這些讀端仍不會收,spec 也沒說要不要收。
- 〈範圍〉1 說 `parent_reach_stale` 只在「沒帶 `--parent` 自動帶成」時才帶。帶了 `--parent` 時,`parent_listed` 仍按過期回指算(`scripts/lumos:94672-94677` 的 `listed = (parent in cands) if st == "ok" …`),且不標過期。
severity: minor
blocking: 否,補上即可,不影響行為正確。

8. 〈範圍〉2 與 3 清單限量的邊界、空集合與輸出措辭沒定義。
引句:「前 5 條每條一行(編號、C# 的範圍項號、條款文字前 60 字),其餘只列編號、最多 30 個、再多印「…另 N 條」」
- 條數 5 時,「其餘」那行印不印空行或不印,沒寫。
- 「最多 30 個」是指其餘的 30 個,還是含前 5 的 30 個,沒寫。36 條時是印 35 個再「…另 1 條」,還是 30 個再「…另 6 條」,沒寫。
- 預期值表 S3 寫「另有一行「其餘 2 條」只列編號」,與〈範圍〉2 的「…另 N 條」措辭不同。
- 沒有任何頂層條款的計劃,〈範圍〉3「列出這份計劃〈驗收條款〉全部可用的頂層條款」要印什麼,沒寫(只能帶 `--parent none`)。
- 「可用」沒定義是否排除 `duplicate`、`shadowed`(現行 `rows` 有排除,`scripts/lumos:94597`)。
- 五個邊界各有合理實作,測試只能抓一種。
severity: minor
blocking: 否,補寫邊界即可,不影響整體決定。

9. 〈範圍〉4 量不完時的標準錯誤提示:量到 0 或 1 支的情況沒定義。
引句:「這個平台這次量了幾支、連同快取共有幾支、還差幾支、照實測平均估還要幾秒」
- file: `scripts/lumos:32773-32778`。第一支不判收手,一定量。被剩下時限截斷時(`cut`)直接 `return False`,基準不記。
- 時限小於第一支(含冷編譯)的時間時,這次量到 0 支,快取沒增加。
- 提示卻照 spec 說「已量的留在續跑快取,再跑一次會接著量」。實際重跑仍從零開始。
- 「照實測平均」在 0 或 1 支時沒有平均可用。現行程式有 `rest`(第一支不算)與單價 `_CHOICE_MERGE_UNIT_SECS` 的退路,spec 沒指定。
- 建議的 `--max-seconds` 因此也不確定。
severity: minor
blocking: 否,影響只在小時限下的提示準確度。

10. 〈範圍〉5 標記檔的內容格式與比對沒規定。
引句:「在 `choice-cov/` 底下找標記檔內容相同的其他資料夾」
- 寫入有無結尾換行沒寫,讀取比對是否去空白沒寫。
- 空檔、被截斷的標記檔(短於 24 碼)是否一律視為沒有,也沒寫。
- 實作者若寫入帶換行、比對不去空白,所有舊資料夾都對不上,`cov_seeded` 永遠是 0。
- S9「標記檔內容不同」只有一個值不同的案例,測不到格式問題。
severity: minor
blocking: 否,補一句即可。

11. 〈驗收條款〉S12 第三步與沿用條件的可執行性:沒說明跑基準的版本。
引句:「當 Kotlin 複本提交那支測試後重跑 choice-kill 時 run 那筆 `cov_seeded` 應 大於 0」
- 沿用要求舊資料夾有 `lumos-cov-main` 標記檔,只有本次改動之後的工具才會寫。
- 實跑紀錄裡 3187 秒的基準是舊工具量的,資料夾沒有標記,不會被沿用。
- 手動步驟需要先用新版本量一次基準(依第 4 條,全新複本要跑多次才量齊),spec 沒寫。
- `cov_secs < 1594` 也依賴「被改的測試檔裡有幾支測試」,spec 沒給上界。
severity: minor
blocking: 否,影響是驗收步驟不明,不影響程式行為。

12. 〈範圍〉6 與 S11:提示的觸發條件只測了 `--diff`。
引句:「`lumos choice-points` 的被讀版本不是目前簽出的提交時」
- file: `scripts/lumos:89738`、`scripts/lumos:92880` 起的 `_choice_range`。`--branch X` 路徑的被讀版本是 `refs/heads/X` 的頂端,同樣可能不是 HEAD。
- 條件寫成泛稱,S11 只驗 `--diff A..B`,`--branch` 另一分支與沒帶參數(預設目前分支)兩條路徑都沒案例。
severity: minor
blocking: 否,補案例即可。

## 實務隱患逐類

- 守衛面(放寬回指、放寬沿用快取):第 4、5 條是實質隱患,放寬判斷錯誤會變成假存活或快取互刪。
- 既有用法換行為(沒候選來源改擋下):合理,出口(`--parent none`)有寫進訊息,已讀無 finding。
- 時限與資源:第 1、9 條涉及量基準時限與一半規則的行為。
- 排序只看文字:第 2、3 條是切片與預期值的缺口。
- 金流、對外送出、不可逆:無,spec 的排除理由成立(只改計劃筆記判法、本機快取、治理帳欄位)。

## 落點節點對照

- 〈Systems/規格閘〉:KEY 行與 spec 的候選判法變動不衝突,未宣稱合約被觸及。已讀,不影響。
- 〈Systems/guard-kill〉:兩條 ★INVARIANT★(rc 優先序、`--json` 純度)。spec 只改 `_kill_measure_singles` 的收手判斷、`partial` 為選用參數,不碰 rc 與 JSON 輸出,不影響。

最嚴重 severity:major;blocking 共 5 條(第 1、2、3、4、5 條)。
