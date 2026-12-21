severity: minor

我只做了行為驗證,沒有重跑全套。測試只跑了 `-k choice_draft`(修後 66 過 0 敗)。唯一一次改壞測試(見「測試鏡頭」)的 `-k situation_rule_point_parent` 子集是 46 過 0 敗。我的暫存目錄與 worktree 已刪。

## F1 計劃是 CRLF、BOM 或單獨 CR 時,草稿照印可貼的行與寫回指令,但真寫回會直接拒
severity: minor
blocking: 否
依據: repro: 載入修後的 `scripts/lumos`,把測試用計劃 `_CDR_TEXT` 的 `\n` 全換成 `\r\n`,再餵 `_choice_draft_lines`(S1 覆蓋回指,Kotlin)
```
    父條款:S1(候選只有這一條)
    子條款(貼進 Projects/選擇_計劃 的〈驗收條款〉,S1 底下;條款號 S4 是預覽):
        - [S4] 系統 應 把同一個實例才算相同 [test:vmLine5Boundary] [scope:1]
    寫回:lumos situation-rule --point app/src/main/java/x/Vm.kt:5 --plan 'Projects/選擇_計劃' --clause '…' --test vmLine5Boundary --parent S1
  草稿:可貼的子條款 1 份、…
```
- 位置:`scripts/lumos` 的 `_choice_draft_paste`,走到 `_situation_rule_insert(text, clause, name, parent=parent)`。
- 失敗場景:`ctx.text_of` 讀的是樹上原文,沒有過 `_situation_rule_read`。寫回指令真跑時用 `_situation_rule_read`,它的說明明寫 CRLF、BOM、單獨 CR 一律拒絕。所以草稿宣稱「寫回指令會擋才不給那一行」,對這三種計劃不成立,草稿給了一條人照抄會被拒的指令。
- 影響:只有一次被拒、計劃不動。repo 內計劃本來就不該有 CRLF,所以降為 minor。
- 引句:「寫成頂層時寫回指令帶 --parent none(跟印的那一行同一個位置),範圍提示恰好一項才在可貼那一行補 [scope:N],並講明寫回指令頂層不寫它。」
- 歸因:有證據的原有漏查。修前的草稿路徑也沒讀端檢查。我沒有拿修前版本跑同一輸入(未判定是否更早就有同樣的行為)。

## F2 建議的測試名只跟「這一次」比,不跟計劃裡已綁的測試名比
severity: minor
blocking: 否
依據: repro: 把 `_CDR_TEXT` 的 `[test:alphaCase]` 換成 `[test:vmLine5Boundary]`,再對同一檔 `Vm.kt:5` 餵另一個存活(引句 `系統 應 判成不同`)
```
        - [S4] 系統 應 判成不同 [test:vmLine5Boundary] [scope:1]
      fun vmLine5Boundary() {
```
- 位置:`_choice_draft_test_name` 的 `names` 集合,只在 `_choice_draft_lines` 的 `run = {"names": set(), …}` 一次呼叫內有效。
- 失敗場景:同一行有兩個壞法(例如 `<` 變 `<=` 與 `<` 變 `>`),先寫回第一個、測試貼進測試檔,第二個存活下一次跑 choice-points,草稿又建議 `vmLine5Boundary`。骨架貼進同一個測試檔會是重複方法名。
- 影響:`寫回指令` 的試插也放行同名測試綁第二條條款。這只是建議名、人可改,所以降為 minor。
- 引句:「檔名數字開頭時前面補 Case(識別字不能數字開頭);names 是這一次已經建議過的名字,撞名就在尾巴加 2、3…(C# 加 _2),用過的記進 names。」
- 歸因:有證據的原有漏查。這次修補只補了單次內的去重。同一輸入的修前結果我沒有跑(未判定)。

## F3 判讀引句含控制字元時,可貼的條款文字多了字面的 `\uXXXX`
severity: minor
blocking: 否
依據: repro: 引句 `系統 應 顯示\ttab 內容`(含 Tab,另測過 `\x1b`、`\u202e`、`\u2028`、`\x00`)
```
        - [S4] 系統 應 顯示\u0009tab 內容 [test:vmLine5Boundary] [scope:1]
    寫回:… --clause '系統 應 顯示\u0009tab 內容' …
```
- 位置:`_choice_draft_paste` 回傳時對 `line` 與 `cmd` 套 `_kill_esc`,而條款本身已是 Tab 原樣通過 `_situation_rule_clause_problem`。
- 失敗場景:貼上或照抄後,計劃裡寫進的是字面的反斜線加 `u0009`,不是引句原本那個字元。這違反「條款文字只引那一句、不多字」的主人裁定,寫回的 `--clause` 也跟引句對不上。
- 影響:輸出本身是安全的,終端不會被控制碼汙染。問題只在含控制字元的引句;計劃正文裡真有 Tab 時才會碰到,所以是 minor。
- 引句:「條款文字只引判讀從正文引的那一句,不合句式只套固定外殼,不替需求加料」
- 歸因:未判定。修前的 `_kill_esc(line)` 已有這個行為,但我沒有拿修前版本跑這個輸入對照。

## 圖譜固定席
派工單說「這次沒附固定席節點」,證據包的其他證據也是空的,所以沒有節點可逐條判。只能從這份 diff 判:
- 〈AI 草擬〉唯讀這一條沒被破壞。試插 `_situation_rule_insert` 只回傳新字串,我沒找到任何路徑寫檔或記帳。
- 角色卡:派工詞寫 on,但沒附卡,略過。

## 修補鏡頭三問(同一案例證據)
1. **原問題修復效果。** 修後可貼的那一行直接取自寫回指令的試插,所以條款號、縮排與 `[scope:]` 跟寫回指令一致。
   - 證據:`-k choice_draft` 66 過 0 敗;我另外跑了兩份同計劃接力、Tab、全形空白縮排、重複 S1、非數字條款號、引句含反引號與 `|` 與單引號與 `$()`,都沒有例外,輸出正確。
   - 接力案例:兩份草稿依序得 S4、S5。第一份失敗時(引句 `選 a | b 之一`)第二份仍得 S4,且不計入「可貼的子條款」。
   - 沒有〈驗收條款〉節時印「寫回指令會擋」,沒有可貼的行。
   - 修前版本沒有逐案對照,這部分只能說「修後行為正確」,不能判定因果。
2. **修補處的正常、錯誤、相鄰路徑是否仍成立。**
   - 抽出 `_situation_rule_auto_ok` 並把自動帶移到開頭,我逐狀態核對了:none、no-clause、truncated、bad 的候選本來就是空,stale 被明確排除,多條走 `_situation_rule_cand_list`,唯一有效才自動帶。這與原本的順序等價。
   - 驗證:直接呼叫 `_situation_rule_parent_auto("stale", [("S1",None)], …)`,修後回 2(擋下),維持原行為。
   - 我拿掉 `auto_ok` 裡的 `"stale"` 做了改壞,`-k choice_draft` 與 `-k situation_rule_point_parent` 都照綠,改壞後會自動帶出 S1。但 `t_situation_rule_parent_reach_tests_changed` 的案例①寫明「就算只有一條候選也不自動帶」,應該會抓到。我沒有跑那條測試,所以這裡是推論、未驗證。
   - `_choice_human_row`、`_choice_layer_text`、`_choice_ask_question` 改用 `_choice_layer_show` 後,函式本體逐字相同。`_choice_survived_rows` 的運算式與舊內聯逐字相同。`_choice_draft_split` 改叫 `_choice_human_split` 後,我逐層對照 skip 分類,結果等價。
3. **新發現的同一案例在修前修後各是什麼。**
   - F1、F2、F3 修前修後是否同結果,我都沒有拿修前版本重跑(我沒有建 `before` worktree),所以歸因為原有漏查或未判定。
   - 另外 `okc.ok` 的 try/except 拿掉,改成例外只落在「這一份草稿算不出來」。〈要人處理的〉同一位置原本就沒有包 try,所以一致,我不列為發現。

## 測試鏡頭
- 新測試的獨立判準做得好。可貼那一行用 `_situation_rule_insert` 自己的結果比對,引號用 `shlex.split` 反函數驗證,不是把實作重寫一次。
- 我沒找到「合理改壞而新測試照綠、且被保護的是合約」的案例。F2 的命名衝突測試只覆蓋單次內,屬於覆蓋可更完整。
- 沒做的:`-k situation_rule` 整組沒跑完(我中途停掉了),只跑了 `-k situation_rule_point_parent`;C# 的計劃範圍路徑與 `guard=None` 只看過程式、沒有逐案跑;`src_same` 為 stale 的覆蓋回指在草稿路徑上沒有輸入(草稿的 `info` 沒帶 `src_same`)。

severity: minor
(max)
