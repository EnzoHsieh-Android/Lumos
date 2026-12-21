severity: major

整體判讀:我在副本裡(未動 repo)跑了 `-k choice_draft`,49 條全綠;`-k choice_points` 276 條全綠。下面是我另外挑具體輸入走出來的洞。

## F1 條款號「依序往下排」沒有任何測試守,改壞照綠
severity: major
blocking: 是
依據: repro: 把 `_choice_draft_next_id` 的 `used[prel] += 1` 拿掉、改成 `return f"S{used[prel] + 1}"`,再跑 `python3.14 scripts/test_lumos.py -k choice_draft`
file: `scripts/lumos`(diff 內 `_choice_draft_next_id`)
引句:「    used[prel] += 1」
場景:同一次有兩份第 2 層草稿要寫進同一份計劃時,改壞後兩份都印成 `S4`。計劃〈驗證〉與預期值表宣稱「條款號不依序」這種改壞有測試翻紅,實際沒有。
- `t_choice_draft_body_kotlin` 只放一份草稿。
- `t_choice_draft_readonly_cap` 印了 5 份,但只數份數,沒比對條款號。
- 我另用兩個存活跑了一次,真實輸出是 S4、S5;改壞後測試仍是 `49 passed, 0 failed`。
- 缺的是一條「兩份草稿 → 號碼 S4、S5」的測試。

```
M1(不遞增): 49 passed, 0 failed
```

## F2 輸出跳脫與寫回指令的引號都沒有測試守,改壞照綠
severity: major
blocking: 是
依據: repro: 把 `_choice_draft_show` 裡的 `_kill_esc(...)` 拿掉;另一次把 `--clause {_sh_quote(clause)}` 改成 `--clause {clause}`;各跑 `-k choice_draft`
file: `scripts/lumos`(`_choice_draft_show`、`_choice_draft_paste`)
引句:「    return _kill_esc(str(s or ""))[:_CHOICE_LAYER_SHOW]」
場景:判讀代理寫的 before、after、引句是外來字串,會進骨架的 `// 註解` 與終端。
- `_kill_esc` 本身會把 `\n`、`\r`、`\u2028`、`\x85`、ESC 轉成 `\uXXXX`,所以目前程式是安全的。
- 但拿掉跳脫,測試仍 `49 passed`;沒有任何一條測試餵含換行或控制字元的 before、after、quote。
- 寫回指令那行同樣:拿掉 `_sh_quote(clause)`,指令變成 `--clause 系統 應 把…`(含空白、「」),測試只比對 `--point`、`--plan`、`--test`、`--parent`,照綠。
- 這兩條是計劃自己要求的「輸出安全、貼了能跑」,現在沒有測試保護。

```
M2(拿掉 _kill_esc): 49 passed, 0 failed
M3(拿掉 _sh_quote(clause)): 49 passed, 0 failed
```

## F3 依據分類「人說的」不看〈需求原話〉的內容,AI 署名的條目也標成人說的
severity: major
blocking: 是
依據: repro: `m._choice_draft_origin({"plans":[P]}, {"plan":P,"where":"〈需求原話〉","quote":"x"})`
file: `scripts/lumos`(diff 內 `_choice_draft_origin`)
引句:「    return "human" if str(b.get("where") or "").strip().strip("〈〉") == "需求原話" else "ai"」
場景:只看判讀代理填的 `where` 字串是不是「需求原話」,函式拿不到計劃文字,所以不會看那一節裡的條目是誰說的。
- 〈需求原話〉那一節若有 `- [Q2] AI 2026-12-20` 這種 AI 署名的條目,spec-origin 的讀端(`_so_who_is_ai`、`_so_quote_rows`)明明不算數,但這裡會標成 `人說的`,也不印 `⚠ 依據是 AI 寫的`。
- 第 3 層用的 `_ChoiceClauseOk` 會驗「使用者 日期 加原話」,第 2 層卻沒驗,兩邊口徑不一致。
- 這是主人「不能替需求加料」鏡頭最在意的方向:AI 寫的被標成人說的,會讓人少一次確認。
- 重現只到函式層(結果恒為 `human`);要走到完整判讀檔需造一份帶 AI 署名條目的計劃,我沒做,所以只能如實講到這裡。

```
repro 輸出: human
```

## F4 草稿的父條款和寫回指令實際會做的不一致
severity: minor
blocking: 否
依據: repro: 把計劃的 `- [S1] 當使用者…` 改成 `\t- [S1] 當使用者…` 後跑 `_cdr_run`
file: `scripts/lumos`(`_choice_draft_paste`)
引句:「    parent = pairs[0][0] if st == "ok" and len(pairs) == 1 and pairs[0][0] in rows else None」
場景:
- 草稿只檢查父條款在不在 `rows`,沒跑寫回指令用的 `_situation_rule_parent_problem`。
- 父條款那行用 Tab 縮排時,草稿印「父條款:S1(候選只有這一條)」和 `--parent S1`,但寫回指令會擋下「S1 那一行的縮排不是半形空白」。
- 父條款不是清單項時,`_list_item_col(...) or 0` 會悄悄縮成 0 欄,仍說「S1 底下」。
- 頂層那行另有兩處不一致:草稿在範圍項恰一項時帶 `[scope:N]`,但 `_situation_rule_insert` 的頂層那行沒有 scope。草稿的指令寫死 `--parent S<n>`,貼進 shell 會被當成重導向。
- 只是會被寫回指令擋下,不會寫壞計劃,所以標 minor。

```
草稿:父條款:S1(候選只有這一條)  …  --parent S1
writer: S1 那一行的縮排不是半形空白,工具算不準內容欄:改成半形空白;計劃沒動
```

## F5 收尾統計把沒產出可貼條款的草稿也算成「子條款 N 份」,另有「(ok)」殘句
severity: minor
blocking: 否
依據: repro: 引句 `選 a | b 之一的話要怎麼辦`(外殼也不合格)跑 `_cdr_run`;另用 `reach_clauses` 指到別份計劃的 `#S1`
file: `scripts/lumos`(`_choice_draft_lines` 與 `_choice_draft_paste`)
引句:「    out.append(f"  草稿:子條款 {min(len(body), _CHOICE_DRAFT_TOP)} 份、測試骨架照條款 {min(len(keys), _CHOICE_DRAFT_TOP)} 條;沒產草稿:{miss or '沒有'}")」
場景:
- 引句放不進條款(印「引句放不進條款」)、或讀不到計劃時,統計仍印「子條款 1 份…沒產草稿:沒有」。
- 候選狀態是 `ok` 但候選都在別份計劃時,印出「沒有父條款候選(ok)」。原因是 `extra` 在 ok 時是清單,落到 `show(st)`。

```
草稿:子條款 1 份、測試骨架照條款 0 條;沒產草稿:沒有
    沒有父條款候選(ok);寫回時用 --parent 指定一條頂層條款,或 --parent none 寫成頂層
```

## F6 建議測試名可能不是合法識別字,也可能撞名
severity: minor
blocking: 否
依據: repro: `m._choice_draft_test_name("kotlin","app/2fa.kt","Line5")`
file: `scripts/lumos`(`_choice_draft_test_name`)
引句:「    stem = re.sub(r"\W", "", Path(str(file)).stem) or "Case"」
場景:
- 檔名 `2fa.kt` 得到 `2faLine5Boundary`,`404.cs` 得到 `404_Line5_Boundary`,都以數字開頭。
- 這個名字會被當成 `[test:…]` 與骨架函式名貼出去,Kotlin 和 C# 都不是合法識別字。
- 兩支不同目錄的同名 `Vm.kt` 同行號,第 2 層會建議同一個名字。
- 兩份計劃都有 `S1` 且同檔名時,第 3 層也會建議同一個名字。

```
2faLine5Boundary 404_Line5_Boundary
```

## 圖譜固定席與其他鏡頭
- **圖譜節點**:這次派工沒附固定席節點(鏡頭計算超時),也沒有「新增殘留」段與證據包的其他證據,我沒有節點可逐條判。
- **對圖譜的影響**:diff 只動 `choice-points` 的印出與文件,不碰記帳與寫回。F1、F2 另有牽連:計劃筆記〈驗證〉寫的「改壞 18 種每種都有測試翻紅」,對「條款號不依序」這種實際不成立,筆記該同步更正。
- **唯讀**:我讀過所有新增函式,沒有寫檔或記帳的路徑;`_choice_clause_ok_here` 與 `_situation_rule_cands_scope` 只讀。
- **弱依據、待複核**:判讀狀態先判 `pending`,再判 `weak`,再判 `cite` 讀不到,沒找到漏網路徑。條款文字最多是「原句」或「固定外殼加原句」,沒有額外字。
- **不影響**:
  - 引句為空的情形:choice-layer 驗證要求 10 到 200 個實字,所以草稿的空殼條款走不到,我沒報。
  - 輸出跳脫:程式本身安全,問題只在測試沒守(F2)。
  - 旁證(家節點)標「原本就這樣」,沿用〈出處舉證〉三類,不算把 AI 標成人說的。
- **角色卡**:這次改動沒附前端或後端卡,略過。

我的臨時目錄已用字面指令刪除。

severity: major
