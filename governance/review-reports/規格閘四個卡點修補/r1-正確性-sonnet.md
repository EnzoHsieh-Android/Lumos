severity: major

我只讀了 spec 和程式碼,沒有跑任何測試。臨時目錄 `/tmp/lumos-seat-work/design-規格閘四個卡點修補/正確性-sonnet` 已建,沒用到,沒有做 git 實驗。

**逐節狀態**
- 範圍 1、2、3、4 的做法與根因都已讀完,有 finding 的列在下面。
- 〈既有刻意決定〉、〈不做〉、〈驗收條款〉、〈預期值表〉、〈誤報估算〉、〈落點〉、〈依據來源〉、〈回退〉已讀,無獨立 finding。
- 內部引用都對得上:`_spec_gate_print_door` 確實沒收 text,`_plan_effective_day` 確實有 `scope` 參數,`_nogo_light_cmd` 和 `_clause_rows_noindex` 都存在。
- 固定席逐條判:
  - 規格閘:不影響合約,因為門判定和 `_door_judge` 照〈不做〉不動。
  - lumos-cli-write:不影響合約,因為 about_code 要存在的規定照擋,只加說明。
  - design-loop 的 INVARIANT(處置閘第五步,審材要是 .md、有 [SN] 時條款要綁測試):不影響。規則密集走 -std 時才會經過處置閘,這份設計沒改處置閘判法。
  - 每輪修補差異派工:不影響,只加範本文字。

**Finding 1**
severity: major
blocking: 是——照字面實作,工具對「規則密集」計劃放行的出口(輕量審)是設計審手冊明文禁止的檔位,實作者會做出自相矛盾的規則。
- 位置:範圍 2「推送前」「輕量審看什麼」「為什麼不升成風險高」,加〈落點〉裡 design-loop 只改 SKILL.md「先判門段」。
- 問題:規則密集的計劃(排序鍵、公式、金額試算)被判風險低後,spec 要求推送前補一筆輕量審(light 檔)就放行。但手冊把「演算法密集」列為 light 的硬否決,命中就不給 light、一律走完整迴圈。
- 走一遍:金額試算計劃表有 20 列、判低 → 規格閘印「規則密集,要輕量審」→ 作者照做一筆 light,審查席判 clean → 推送前放行。同一份 SKILL.md 第 16 行與 reference.md 第 55 行卻說這類計劃不准用 light,單席加探針接不住,洞藏在公式邊界。
- spec 只改了「先判門段」,沒改 light 檔的硬否決,也沒在手冊裡說「規則密集」是例外。結果是工具放行的路徑、手冊禁止的路徑同時存在。
- spec 的〈為什麼不升成風險高〉說「一筆輕量審夠」,但沒回應 reference.md 那兩案實證(light r1 即 blocker)。
- 引句:「規則密集的錯在本機改得回來,要的是有人在實作前看過公式邊界,一筆輕量審夠」
- file: `skills/lumos-design-loop/SKILL.md:16`:light 檔「碰金流 / 對外寄送 / 正式環境不可逆 / 守衛面、動到 ★INVARIANT★、演算法密集、改動偏大——任一命中就走完整迴圈」。
- file: `skills/lumos-design-loop/reference.md:55`:「此類 spec 的洞藏在公式邊界與母體定義,單席＋探針接不住」,同檔第 50-52 行把它列為「硬否決」。
- 要定下來:規則密集的出口是真的只收 light,還是改成非 light 檔?前者要在 SKILL.md 與 reference.md 的硬否決條改寫成例外並說明理由;後者要改〈做法〉的「出口完全沿用」。

**Finding 2**
severity: major
blocking: 是——範圍 3 把「自願簽」和「必簽」放進同一種事件,但讀這些事件的統計與撤除條件沒定怎麼分,實作者會各自猜。
- 位置:範圍 3、〈實務隱患〉第 3 條「實作時要看那幾支要不要分開數」、RETIRE-IF(範圍 3)。
- 問題一,統計混算:`lumos gov --stats` 的「預期值表簽核:人 N 次、AI M 次」只看 gate=signoff、kind=expected-signed、origin。自願簽照寫 expected-signed,就會被算進去。這段的註解寫明是在看「人抽離了多少」,是衡量風險高必簽的指標。風險低計劃的 AI 自願簽(沒有互動終端就記 AI)會直接拉高「AI 簽」數,指標失真。
- 問題二,欄位會被丟掉:gov 把帳映射成統計列的那支(`_gov_row`)只帶 `origin`。新加的 `voluntary` 在映射時就被丟了,所以〈實務隱患〉說「讀帳的人分不出時以 voluntary 欄位為準」,在 `gov` 這條讀法上做不到。
- 問題三,撤除條件數不到:RETIRE-IF(範圍 3)「90 天沒有一筆 voluntary 為真的 expected-signed 事件」透過 gov 讀不到那個欄位。
- spec 把決定推給實作,驗收條款也沒有任何一條(S11-S15)驗 gov 統計不混算。
- 引句:「`gov --stats` 一類統計若數 expected-signed,會把自願簽也算進去,實作時要看那幾支要不要分開數」
- file: `scripts/lumos:19195-19201`:`exp = [r for r in ded if r.get("gate") == "signoff" and r.get("kind") == "expected-signed"]`,「人/AI」兩個數都不看 voluntary。
- file: `scripts/lumos:19425`:映射只保留 origin,沒有 voluntary。
- 要定下來:統計要把 voluntary 分開數或排除,映射要帶 `voluntary`,並補一條驗收條款。
- 其餘讀者我查過:推送前 `_expected_push_one` 只比 plan 和 table_sha,doctor 沒有讀 expected-signed。自願簽之後升成風險高,指紋相同照認是對的。
- 兩種條款集合不會讓指紋對錯:table_sha 只由資料列算,不含 new/keeps 集合。自願簽用的集合(含已人裁的條款)比風險高用的(扣掉已人裁)更嚴,所以「風險低簽過的表」一定也過風險高的表檢查。

**Finding 3**
severity: minor
blocking: 否——只影響訊息與一個邊角輸入,不會誤放行或誤擋推送。
- 位置:範圍 3 第一點。
- 問題:`_expected_requirement` 回 None 有四種原因(沒有新行為條款、門不是 high、生效日之前、人裁條款扣光),而且它不回原因。spec 的分支寫成「是不是風險低(或生效日之前)而且有條款」,沒涵蓋「門判高、生效日之後、新行為條款全被人裁寫回扣光」。
- 該輸入走到哪:門判高 → 不算風險低、不算生效日之前 → 照擋,訊息卻是「沒有新行為條款」,但計劃其實有條款。
- 另外,簽核指令要自己再判一次門才分得出原因,spec 沒寫要重判。
- file: `scripts/lumos:14838-14870`:`_expected_requirement` 四處 `return None`,不回原因。

**Finding 4**
severity: minor
blocking: 否——只影響規格閘那一行提示,rc 與留痕照 spec 不變。
- 位置:範圍 3 第三點「規格閘印一行指紋對不對得上」。
- 問題一,現在這張表如果格式不過(例如加了新條款還沒補列),`_expected_table` 回 data=None,算不出指紋。spec 沒說這時印什麼。現有推送前的寫法有 `if data is not None` 保護,新那一行沒寫。
- 問題二,簽了 v1、改成 v2 再簽、又改回 v1,「最後一筆」是 v2,會印「表改過」,但帳上其實有一筆對得上的 v1 簽。推送前的寫法是找所有符合的,兩邊判法不一致。
- 問題三,spec 沒說這行印在哪條分支。`cmd_spec_gate` 在 `_spec_gate_low_not_red` 會提早 return,若行放在 PASS 尾端,實作後補跑的那條路就不印。S13 沒有涵蓋。
- file: `scripts/lumos:17936-17975`:推送前用 `hits = [e for e in evs if ...table_sha == sha]` 找所有相符的。

**Finding 5**
severity: minor
blocking: 否——只是帳與訊息的標籤,放行與擋下判定不受影響。
- 位置:範圍 2「推送前」。
- 問題一:兩個呼叫端擋下時共用 `_nogo_light_block_event`,事件 kind 寫死 `nogo-light-review-missing`。規則密集擋下也會記成這個種類,而 2026-12-15 到期的 REVISIT(規格閘不把不做節的詞算進風險_計劃)就是靠數這個 kind。兩個理由的數字會混在一起。spec 沒說是否另立 kind。
- 問題二:兩把鍵之一對不上時,現有訊息是「快照裡被略過的那幾行跟現在的不一樣」。只改了規則密集那把鍵、不做清單沒動的人,會被導去看不做清單,spec 沒寫新鍵的訊息。
- file: `scripts/lumos:17688`:kind 寫死 `nogo-light-review-missing`。
- file: `scripts/lumos:17486`:`if rows != nogo_skipped` 回的訊息講的是不做清單。

**Finding 6**
severity: minor
blocking: 否——是流程摩擦,不會做出錯的放行。
- 位置:範圍 2 綁定鍵(`_dense_review_key`)。
- 問題:規則密集的鍵綁的正是審查席被要求去改的東西(條款定義行加預期值表)。不做清單的鍵綁的是很少會被審查修改的行,所以不會有這個問題。
- 走一遍:審查席挑到公式邊界的 minor,作者折進條款 → 鍵對不上 → 要重審一筆;light 上限是 2 筆(SKILL.md 第 67 行)。第二筆又折一次就到頂,只剩 -std 一條路。
- 這不算 bug,但 spec 的〈為什麼不升成風險高〉「一筆輕量審夠」沒提這一點。
- file: `skills/lumos-design-loop/reference.md`:light 上限「light 2 筆」。

**Finding 7**
severity: minor
blocking: 否——只影響回頭條件數字的準確度。
- 位置:範圍 4 第二點與 REVISIT「≥ 3 次就開計劃」。
- 問題一:事件只在 `greens` 非空、沒有相符留痕時記,每跑一次就記一筆。同一個作者對同一份計劃補跑三次(換空殼卡住)就算「3 次」,會誤觸發 REVISIT。
- 問題二:這個擋下路徑也包含「根本還沒實作、測試本來就綠(弱測試)」的情況,事件名叫 `low-after-impl`,算進去不準。
- file: `scripts/lumos:16910-16942`:`_spec_gate_low_not_red` 只看 greens 與留痕,分不出有沒有實作過。

**Finding 8**
severity: minor
blocking: 否——只影響範圍 1 的提示文字。
- 位置:範圍 1「擋下訊息後面接這句(new 另印一行去掉 --code 的完整重下指令)」與「只限系統節點」。
- 問題一:使用者給了好幾個 `--code`,一個不存在、其餘存在時,「去掉 --code」會把存在的也一起去掉。`cmd_new` 逐個檢查,遇到第一個錯就回 2,spec 沒說保留存在的 `--code` 與其他旗標(例如 `--responsibility`)。
- 問題二:`cmd_append` 要怎麼判斷節點是不是系統節點沒定義。S2 用的是通用的「<節點>」。
- 問題三:大小寫寫錯在大小寫敏感的檔案系統上,和「檔不存在」分不開,會誤收「先不帶 --code 建」這句。spec 說大小寫不符不接,但分不出來。
- file: `scripts/lumos:34722-34765`:`_about_code_path` 找不到就只回「(找不到)」字串,沒有理由代碼。

**實務隱患鏡頭**
- 治理帳寫入(voluntary 簽核、low-after-impl 事件):有隱患,見 Finding 2、7。
- 推送前出口(兩個理由共用一筆輕量審):有隱患,見 Finding 1、5、6。兩把鍵、ratchet、-std 出口照 spec 字面做不會放錯,也不會擋錯合法的審;問題在手冊衝突與訊息、事件標籤。
- 外部輸入回顯(使用者路徑、帳上的原話):無新增。範圍 1 回顯路徑沿用既有寫法;帳上原話是既有路徑,spec 沒新增讀帳欄位。
- 資安:無,全部在本機跑、不對外送。
- 併發與多語系:依立場不審,中英文以外不管。
- 效能與記憶體:無。規則密集訊號是對條款定義行與表格列做字面計數,不建測試索引,規模跟計劃檔大小成正比,沒有巢狀或遞迴。

**最嚴重 severity 是 major,blocking 共 2 條(Finding 1、2)。**
