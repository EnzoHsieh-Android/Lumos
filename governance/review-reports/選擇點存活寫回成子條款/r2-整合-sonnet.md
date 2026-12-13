severity: major

我只審了凍結快照 `r2-snapshot.md`。以下查證都靠讀程式與圖譜,沒有執行任何會寫帳的指令。

## F1
severity: major
blocking: 是——不改的話,同一份計劃的存活寫第二條起幾乎都得帶 `--gap`,而且跟被引用的 WHY 相反。

位置:〈範圍〉4 對「待複核」的處置、〈實務隱患〉第三條、〈範圍〉7 的 `gap_layer` 與 RETIRE-IF。

引句:「沒帶、未判讀或待複核、或判讀讀不出來(守的測試算不出來)→ 離開碼 2」

引句:「判讀的依據含條款全文,同一件事也會讓下一行的判讀變成待複核,要帶 `--gap` 或重判。」

問題與佐證:
- file: `scripts/lumos:88622` 的 `_choice_layer_deps`:第 1、4 層的依據是涉及計劃的條款全文加正文,第 2 層是全部條款原文加預期值表。
- 所以寫回第一條子條款並提交後,同一份計劃上所有第 1、2、4 層的判讀都變成待複核,連判讀本身都沒錯。稿子把待複核當成未判讀擋下,等於一批存活只有第一條能靠判讀免 `--gap`,其餘 N-1 條只能 `--gap` 或重判。
- 存活回指條款 WHY 已明講代價:`Projects/選擇點存活回指條款_計劃.md:54` 的 WHY 寫「處置第 1、2 層本來就要改計劃,依據一變就丟掉判讀會變成 n 個存活重判約 n²/2 次;標待複核只影響提示文字,擋不擋本來就不看層」,並用「一批處置完再重判」作為設計。新閘等於把被否決的「依據一變就當沒判讀」做法接回寫回這條路。
- file: `scripts/lumos:89063` 的 `_choice_layer_want` 把待複核的行再次列入判讀材料,所以重判是現成路,但每寫回一條就要重判一輪。
- 量測也會失真:待複核時 `gap_layer` 記 null,〈範圍〉7 的 g 不計 null。批次裡最常見的「帶 `--gap`、判讀是待複核」全落在 g 之外。RETIRE-IF 第二半要看「`gap_src` 是 `flag` 而且跟判讀的層不同」,會看不到判讀擋不擋得住。

修法方向:
- 待複核仍保有它的層,用該層判斷(第 1、2 層放行、第 3、4 層擋),另印「⚠ 判讀待複核」。
- `gap_layer` 記那個層,並另記一個 `gap_pending` 欄。

## F2
severity: minor
blocking: 否——測試會當場翻紅,實作者能自己發現,但稿子漏列了受影響的既有測試。

位置:〈範圍〉5 改 `_situation_rule_point_target` 的回傳。

引句:`_situation_rule_point_target` 多回範圍 `rng`

佐證:
- file: `scripts/test_lumos.py:173595`、`scripts/test_lumos.py:174799`、`scripts/test_lumos.py:166452` 都直接呼叫它。
- file: `scripts/test_lumos.py:173598` 的 `_cs_entry_norm` 靠 `got[-1]` 是帶 `mutant` 的 dict 來比對六個入口。把 `rng` 加在最後一格,`t_cs_choice_same_pick_all_entries` 與 C# 一族修補測試就判成 None,比對失效。稿子沒講回傳位置,也沒列這些測試。
- 稿子只說 `t_gov_situation_field_types` 要補。其實 `t_situation_rule_point`(`scripts/test_lumos.py:158284`)整支沒帶判讀與 `--gap`,在新的缺口閘下會變離開碼 2,也要改。
- 該測試同時被 `Systems/規格閘.md:74` 的 WHY 以 `[test:t_situation_rule_point]` 綁定。
- 修法:`rng` 放在回傳的 x 之前,或在 `_situation_rule_point_seg` 內自己再算一次範圍。稿子應列出「既有點路徑測試要補 `--gap` 或預放判讀」。

## F3
severity: minor
blocking: 否——是漏列的文件同步,不會讓程式做錯。

位置:〈範圍〉9 同步清單。

引句:「`skills/lumos-code-loop/SKILL.md` 改動選擇點那一段有提到寫回的句子同步」

漏列的地方:
- file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:24`:「推送被擋下」那一列寫「第 1 層問人後 situation-rule --point、第 2 層照正文補條款…」,稿子只提第 22 列。
- file: `scripts/lumos:93785` 的 `HELP_WHEN["choice-kill"]` 寫「存活要人處置(situation-rule --point、補測試…)」,`scripts/lumos:93787` 的 `HELP_WHEN["situation-rule"]` 也要寫需求缺口。
- file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:74`:既有 WHY 寫 `--point` 是「存活『規格沒寫』的出口」,綁 `t_situation_rule_point`。稿子只說「補這份的 WHY」,沒說要改這條已過時的句子。
- file: `skills/csharp-idioms/SKILL.md:619` 講 C# 的 `situation-rule --point`,沒有「C# 父條款只能人指定」的說明。

## F4
severity: minor
blocking: 否——使用者 2026-12-11 的話可以當授權,但引用的來源句本身跟新行為反向。

位置:〈依據來源〉第 4 列。

引句:「人明講 `--gap` 可以蓋過 AI 的判讀,只提醒不擋」

佐證:
- 該列引路線計劃〈不做〉第 4 條。file: `Projects/選擇點對應需求路線_計劃.md:97` 同一條緊接著寫「AI 判層只決定提示句與要不要問人,不改擋不擋」。
- 新的缺口閘讓第 3、4 層與未判讀的判讀直接決定能不能寫回,這句字面上被推翻。人用 `--gap` 蓋過是補救,但預設就擋是新行為。
- 稿子沒把路線計劃〈不做〉這句列入同步,也沒說它是使用者授權的例外。幾個月後的讀者會看到兩份計劃互相矛盾。

## F5
severity: minor
blocking: 否——訊息引導不到手冊要求的反證流程。

位置:〈範圍〉4 第 4 層的擋下訊息。

引句:「判讀建議等價:不是需求就不寫條款,人確認後 lumos lint-waive choice:<檔>:<行> --note」

佐證:
- file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:21`:第 4 層放行前要先反證,殺得掉的走 `choice-layer --template --redo` 重判,殺不掉才 `lint-waive`,note 格式是「等價:反證未果:<試了什麼>」。
- 稿子的出口訊息直接叫人 `lint-waive` 並寫 `"等價:<理由>"`,跳過反證,也跟手冊的 note 格式不同。
- 這句與 `_CHOICE_PUSH_FIX["存活·第4層"]`(`scripts/lumos:90568`)同病,稿子可順手把兩處一起改成指向「放行之前」那一列。

## F6
severity: minor
blocking: 否——只影響統計顯示的「重用既有條款」筆數,不影響 RETIRE-IF 判準。

位置:〈範圍〉7 統計行。

引句:「重用既有條款 c」

佐證:
- file: `scripts/lumos:20268` 的去重鍵是 `(commit, nodes, gate, kind, token, check)`。
- file: `scripts/lumos:20166` 的 situation-rule 的 token 是 `ts + clause_id`,其中 `ts` 是 HEAD 提交時間。
- 重用路徑不改計劃、帳檔屬簿記檔,所以同一個 HEAD 上連續把兩個存活行記給同一條既有條款時,會被去重併成一筆,`c` 少算。
- S9 的夾具六筆各不相同,沒覆蓋這個情況。稿子需要在鑑別子加 `file:fp`,或承認 `c` 是下限。

## F7
severity: minor
blocking: 否——欄位語意含糊,不影響主流程。

位置:〈範圍〉7 `parent` 欄。

引句:「`existing` 而那條既有條款照結構判法有上層時是它的上層」

佐證:稿子在別處明確區分「上層」(`_clause_parents` 回的直接上層)與「頂層上層」。這裡沒說用哪一個,手寫多層時兩者不同。S4 只測單層。應明寫成頂層上層,跟 `parent` 在非 existing 時的意義一致。

## 逐節與牽連節點判讀
- 〈白話〉、〈為什麼〉、〈用詞〉、〈不做〉:已讀,無新增 finding。`_list_item_col` 對照 `_NOGO_ITEM_RE`,九個樣本前六個是、後三個不是,與 S10 一致。〈用詞〉的反例 `-   x` 回 4 也對。
- 稿子引用的既有函式與常數都存在:`_ns_indent`、`_nogo_skip_lines`、`_clause_rows_noindex`、`_choice_guard`、`_choice_ledger_aux`、`_choice_seg_fill`、`_choice_reach_valid`、`_choice_layer_state`、`_CHOICE_CLI_SCAN_TIMEOUT`、`_gate_event_fit_drop`、`_GOV_FIELD_TYPES`、`_gov_choice_counts`、`_render_gov_choice`、`_CHOICE_PUSH_FIX`、`_situation_rule_locked_write`、`_situation_rule_event_parts`。標明新函式的不計。
- 抽查稿子的現況宣稱,全部屬實:
  - 縮排的條款定義行早就被認(`_CLAUSE_LEAD_RE` 開頭 `[\s…]*`)。
  - C# 語言表 `coverage` 為假。
  - 「計劃#條款號」的行內拆法確實只有 `_choice_scope_route1` 與 `_choice_layer_plans` 兩處。
  - 圖譜裡縮排條款 0 份。
  - `spec-trace --json` 的 `bindings` 目前沒有 `parent` 鍵。
- 〈回退〉:四步都做得到。縮排的子條款舊版照讀。舊版讀帳程式只檢查表內鍵,新欄不影響。條款指紋不含縮排,搬動後仍對得上。
- 牽連節點:
  - 存活回指條款:四層定義與 `choice-layer` 記帳對得上,只有待複核的處理有衝突(F1)。
  - 路線計劃第 3 步②與〈衡量〉:稿子的引用屬實;〈不做〉那句見 F4。
  - 改動選擇點計劃範圍 3:帶 point 的事件不免預期值表列,與 `_spec_gate_ruled_events` 的 `if e.get("point")` 一致,不受影響。
  - CSharp 選擇點回指:C# 無逐測試覆蓋屬實,C# 的判讀與 `--point` 手動入口都在。
  - 條款回指範圍:子條款抄 `[scope:]` 與「孤兒條款」提醒相容。
  - 高風險測試證據加嚴與 `Systems/規格閘`:子條款要算新行為、要補預期值表列,與 `_expected_clause_sets` 一致。
  - `Projects/選擇點覆蓋快取看內容_計劃`:稿子用它支持「對照測試守兩張表」,實際只有簿記清單對常數那一件,方向相同,可接受。

## 實務隱患鏡頭
- 帳相容與統計:新欄對舊讀者不影響;`parent_on_reach` 與 `gap_layer` 型別要含 null。稿子在〈範圍〉7 的括號裡寫了「布林或 null」「整數 1 到 4 或 null」,但沒在〈範圍〉7 的登記句寫清楚。已有的 `t_gov_situation_field_types` 風格覆蓋得到,算輕微。
- 既有用法被新行為擋下:稿子〈實務隱患〉有講,但沒列受影響的測試與手冊(F2、F3)。
- 並行與寫入鎖:鎖內重讀並重驗父條款;自動帶出的父條款不在鎖內重算,編號重用的風險稿子已承認,可接受。
- 效能與記憶體:`_clause_parents` 線性;讀判讀要建記憶體圖譜,稿子已把逾時算成「算不出來」擋下;無新增問題。
- 輸出跳脫:新印的父條款文字、候選清單、別份計劃的 `reach_clauses` 來自計劃與帳。稿子沒寫要過 `_kill_esc`,實作者照既有慣例會用,屬自用框架容忍範圍,不列 finding。
- 資安與金流、對外送出、不可逆:無,這份只改計劃寫回位置與只追加的帳,沒有新輸入通道。

最嚴重:major,blocking 共 1 條(F1)。
