severity: major

# 架構對齊審查:選擇點存活草擬(r1)

整體結構大致對齊。新碼都放在 `_choice_points_human` 之後、`_choice_points_unverified` 之前,由 `cmd_choice_points` 呼叫 `_choice_points_draft`,這點跟鄰居一樣。〈AI 草擬〉的資料來源也都走既有的函式:`_situation_rule_clause_problem`、`_situation_rule_cands_reach`、`_situation_rule_cands_scope`、`_choice_scope_route1`、`_choice_scope_route2`、`_choice_hint_lines`、`_choice_rerun_only`、`_ChoiceClauseOk`、`_choice_layer_cite_item`、`_kill_esc`、`_sh_quote`。

不對齊的有三處:

- 「決定父條款、算新條款號、組子條款那一行」被抄了一份,沒有走寫回指令那一支(A1,major)。
- 存活分類和排序又寫了一份(A2、A4,minor)。
- 其餘是錯誤處理和測試輔助的小差異(A3、A5、A6、A7,minor)。

## 問 1 分層與依賴方向

- **對齊的部分**
  - 新碼放在跟 `_choice_points_human` 同一層。
  - 輸入是同一批存活列。這批列在 `_choice_points_draft` 裡用同一份推導重算,對照 `_choice_points_human`(scripts/lumos:99107)。
  - 沒有誰反向呼叫它。
  - 沒有直接讀檔、讀 git 或讀帳。
  - `cmd_choice_points` 只多一行 `view.update(...)` 和一個 `*_choice_points_draft(view)`。
- **沒走既有入口的部分**:A1 到 A4。

## A1 父條款自動帶、新條款號、子條款那一行,都在草稿裡重算了一份
severity: major
blocking: 是

- **草稿怎麼做**:`_choice_draft_paste` 自己判斷要不要自動帶父條款(`st == "ok"` 且候選恰好一條且在 rows 裡)。它自己算新條款號(`_choice_draft_next_id` 取全文最大號加一)。它自己組子條款那一行(縮排、`[test:]`、抄父條款的 `[scope:]`)。
- **既有做法**:這三件事寫回指令各有一支。
  - 「唯一有效候選才自動帶,多條、stale、truncated 都擋」由 `_situation_rule_parent_auto` 判(scripts/lumos:105776)。
  - 父條款合不合格(在〈驗收條款〉節、是清單項、縮排)由 `_situation_rule_parent_problem` 判,在 `_situation_rule_insert_sub` 裡用。
  - 條款號和子條款那一行由 `_situation_rule_insert`(scripts/lumos:96126)和 `_situation_rule_insert_sub`(scripts/lumos:96092)產生。
- **會出什麼岔**:使用者貼草稿那一行、再跑印出來的寫回指令,兩邊各有一套規則,日後改任一邊,另一邊會悄悄對不上。
  - 草稿用 `pairs[0][0] in rows` 當父條款合格條件,沒有跑 `_situation_rule_parent_problem`。父條款合不合格,寫回時才由試插判,草稿看不到。
  - 草稿的新條款號篩了 `isdigit()`,`_situation_rule_insert` 沒有。
  - 草稿沒有 `parent_auto` 的 `stale`/`truncated` 分支,這兩種都會直接落到「沒有父條款候選」那句。
- **可以怎麼收**:對計劃全文呼叫 `_situation_rule_insert(text, clause, name, parent=…)` 試插。回傳的新全文裡取新那一行,條款號也從回傳值取。父條款的決定改走 `_situation_rule_parent_auto`。

對照:草稿在 scripts/lumos:99294(`line = f"{' ' * col}- [{cid}] {clause} [test:{name}]" …`),抄的是 scripts/lumos:96092 那一行。
引句:「parent = pairs[0][0] if st == "ok" and len(pairs) == 1 and pairs[0][0] in rows else None」
依據: file: `scripts/lumos:96092`(另見 `scripts/lumos:96126`、`scripts/lumos:105776`)

## A2 存活分類又寫了一份,跟 `_choice_human_split` 平行
severity: minor
blocking: 否
⚠ 判不準:兩邊要的類別不完全一樣,交編排者。

- **草稿怎麼做**:`_choice_draft_split` 另外把存活列分成「第 2 層、第 3 層、各種略過」。
- **既有做法**:這個分流本來由 `_choice_human_split`(scripts/lumos:104985)管,規則是 `n == 1 or (n == 2 and weak)`、`n == 3`、其餘照 `{None:…, 2:…, 4:…}` 分。
- **為什麼判不準**:草稿多了「待複核」「引句讀不到」兩類略過,`_choice_human_split` 沒有,不能整支拿來用。但第 2 層「弱依據」「第 1 層」「第 4 層」「第 3 層引條款」這幾條判斷是同一套規則的兩份,日後新增一層時會漏改其中一份。
- **排序也不一致**:草稿的條款排序多一句 `if c[1][1:].isdigit() else 0` 的容錯,`_choice_human_split` 直接 `int(k[1][1:])`。

引句:「order = sorted(clauses, key=lambda c: (c[0], int(c[1][1:]) if c[1][1:].isdigit() else 0))」
依據: file: `scripts/lumos:104985`

## A3 父條款候選的「語言決定來源」判斷抄了一份
severity: minor
blocking: 否

- **草稿怎麼做**:`_choice_draft_parent` 自己判「做逐測試覆蓋的語言走 `_situation_rule_cands_reach`,不做的走 `_situation_rule_cands_scope`」,外面再包一層 `try/except Exception`。
- **既有做法**:寫回指令的 `_situation_rule_point_parent` 也有同一段分派,內容是 `scope = not (lang and _CHOICE_LANGS[lang].get("coverage"))` 加同樣的 try/except。
- **結構**:底下的候選函式有共用,算法沒有第二套,所以只算 minor。
- **輸入形狀不一樣**:草稿手拼 `{"ent": {"reach": …}, "seg": seg}`,沒有 `why` 和 `src_same`。寫回指令用 `_situation_rule_point_seg` 的完整 info。所以草稿永遠算不出 `stale` 狀態(沒有 `src_same` 就退成 `bad`)。草稿的原因文字也不同:「算不出守的測試,讀不到家節點」、`{e.__class__.__name__}`。
- **候選顯示不限量**:草稿用 `'、'.join(cands)` 全列。寫回指令用 `_situation_rule_cand_list` 做限量顯示(`_SR_CAND_FULL`、`_SR_CAND_IDS`)。
- **排序失敗的處理不同**:草稿的 `_situation_rule_rank` 失敗時 `except Exception: pass`,不吭聲。`_situation_rule_cand_list` 失敗時會說「排序算不出來,照條款號列」。

引句:「st, cands, extra = _situation_rule_cands_reach({"ent": {"reach": (seg or (None, None, False))[1]}, "seg": seg}, prel, text)」
依據: file: `scripts/lumos:105734`(分派)、`scripts/lumos:105668`(限量顯示)

## A4 第 2 層的「依據分類」另訂了一條判法
severity: minor
blocking: 否

- **草稿怎麼做**:`_choice_draft_origin` 用 `where == "需求原話"` 和「引句在不在判讀的計劃裡」把依據分成 human、before、ai 三類。
- **既有做法**:第 2 層旁證的可信度由 `_choice_layer_src_tail` 判(提交說明、內文提到的筆記、家節點摘要)。第 3 層的人確認由 `_ChoiceClauseOk` 判,草稿的第 3 層有走它。
- **差別**:第 2 層沒有走既有的可信度函式。分類字樣「人說的」「原本就這樣」「AI 定的」是新詞,對不上〈要人處理的〉印的「可信度 高/中/低」。這是新增的第二套第 2 層依據分級,只是目前只用於顯示。
- **佐證**:草稿註解自己寫著「沿用〈出處舉證〉三類」,但實作沒有呼叫〈出處舉證〉那邊的 `_so_*` 函式。

引句:「return "human" if str(b.get("where") or "").strip().strip("〈〉") == "需求原話" else "ai"」
依據: file: `scripts/lumos:101903`

## 問 2 命名與錯誤處理

**對齊的部分**
- `_choice_draft_*` 前綴、`_CHOICE_DRAFT_*` 常數和中文 docstring 都跟 `_choice_*` 一致,docstring 也註明計劃出處。
- 輸出跳脫一致:使用者可控的字串都過 `_kill_esc`,shell 指令的引數都過 `_sh_quote`,骨架用的測試名先用 `\W` 清過。
- 草稿整個失敗時降級:`_choice_draft_body_all` 和 `_choice_draft_clause_all` 每份獨立 `except Exception`,只講一句,不讓 choice-points 崩。這跟 `_choice_scope_fill` 的 `except Exception` 降級一致。

**不對齊的部分**
- A3:`_situation_rule_rank` 失敗時靜默 `pass`,既有那一支會照實講。
- A5:`_choice_draft_clause` 把 `okc.ok(...)` 包了 try/except,失敗時當「沒人確認」。`_choice_human_clauses` 直接呼叫 `okc.ok`,不包。
- A6:`_choice_draft_show` 是新的模組層函式,內容跟 `_choice_human_row` 與 `_choice_layer_text` 裡各自的區域 `show` 一樣(`_kill_esc(str(s or ""))[:_CHOICE_LAYER_SHOW]`)。鄰居本身就是各自定義一份,所以這份不算新做法。
- A7:`_CHOICE_DRAFT_TOP` 另設一個常數,數值跟 `_CHOICE_ASK_TOP` 相同,但沒有引用它。註解說因為「那個常數定義在後面」。函式裡晚綁定其實用得到,不需要複製一份。

## A5 草稿多包了一層鄰居沒有的 try/except
severity: minor
blocking: 否

引句:「ok = bool(okc is not None and okc.ok(plan, cid))」
依據: file: `scripts/lumos:105136`(`_choice_human_clauses` 內 `if not okc.ok(*key):`)

## A6 又多了一個截斷函式
severity: minor
blocking: 否
⚠ 判不準:鄰居自己就各定義一份區域版,交編排者。

引句:「return _kill_esc(str(s or ""))[:_CHOICE_LAYER_SHOW]」
依據: file: `scripts/lumos:105093`

## A7 `_CHOICE_DRAFT_TOP` 與 `_CHOICE_ASK_TOP` 是兩個數值相同的常數
severity: minor
blocking: 否

引句:「_CHOICE_DRAFT_TOP = 5」
依據: file: `scripts/lumos:104911`

## 問 3 第二種做法

- **A1**:父條款自動帶、新條款號、子條款那一行,跟寫回指令是兩套。這是本份唯一的 major。
- **A2、A4**:存活分流和第 2 層依據分級各多一套,只是目前不影響結果。
- **沒有新做法的部分**:條款文字的句式檢查、建議輸入、範圍項、跳脫、驗法那兩行,都借既有那一支。
- **`_choice_points_draft` 重複列推導**:`_choice_points_draft` 把 `_choice_points_human` 裡的 rows 推導原樣抄了一次。
  - 這是 minor 的重複,可以抽成共用函式,例如 `_choice_survived_rows(view)`。
  - 兩支現在算出來的結果相同。
- **測試輔助**:測試用新前綴 `_cdr_` 加自己的假 `_CdrCtx`,不是鄰居的 `_cpl_*` 真 repo 輔助。
  - 單元層只有假 ctx;S8 才跑真的 choice-points。
  - 假 ctx 的 `view()` 形狀要自己跟 `_ChoiceLayerCtx` 保持一致。這點交編排者判斷,我沒列成獨立發現。
  - 依據:`scripts/test_lumos.py:217130`(`_cpl_cli`)。

不對齊共 7 條,其中 major 1 條
