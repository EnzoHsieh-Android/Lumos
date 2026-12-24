severity: minor

上一輪五個症狀在修後版本都有行為證據顯示修好了。但這次修補讓三處守衛比修前鬆,照平常操作就能意外走過去。沒有任何一條能導致執行任意碼、資料外洩或密鑰外露,所以都標 minor。

## F1 — C# 只拿方法名去歷史裡找,別的類別的同名方法或產品碼裡的同一個詞會讓新測試被當成早就有

severity: minor
blocking: 否
引句:「換成集合裡對到的方法段(掃不到的照原字)」
依據: ③非刻意就能繞過的守衛。歸因:有證據的修復回歸。
file: `scripts/lumos:18128`(`_keeps_seek_refs`;查找在 `_test_rev_state`,是整棵樹的 `git grep -w`)

- **攻擊路徑**:
  - 誰:照常操作的 AI。
  - 從哪:寫計劃條款,再跑 `lumos spec-gate`。
  - 送什麼:`[test:OrderTests.Returns_ok] [keeps]`。`OrderTests` 是計劃之後才寫的,但 `PayTests` 早就有一支 `Returns_ok`。
  - 拿到什麼:keeps 守衛被走過,也不印「沒驗」,推送前的選擇點檢查會跳過這條的測試。
- **實測(風險高,`--no-run`)**:
  - 同名方法:修前 rc=1,點名 `S1 OrderTests.Returns_ok`;修後 rc=0,沒有任何「既有行為」訊息。
  - 產品碼同詞:舊版只有 `src/Pay.cs` 裡的 `void Archive()`,新測試綁 `OrderTests.Archive`。修前 rc=1,修後 rc=0。
- **適用範圍**:風險低那扇門讀的是同一份 `seek`(讀程式確認,沒有另跑出這個案例)。
- **會遇到的情境**:`Handle_ValidRequest_ReturnsOk` 這類名字在多個測試類別裡重複很常見。
- **方向**:類別段也要在舊版本的同一個檔裡找到;做不到就講「沒驗」,不要靜默放行。

## F2 — 「在不在自己工作目錄」的查法比測試索引窄,本 repo 的新測試被說成在子模組或別的 repo 而放行

severity: minor
blocking: 否
引句:「找不到、平台根在 repo 外或 git 失敗 → False」
依據: ③。歸因:有證據的修復回歸。
file: `scripts/lumos:16851`(`_test_in_own_worktree`、`_keeps_test_elsewhere`)

- **原因**:測試索引掃得到名字,但這裡只用原字做 `git grep -F`,對不到就推定測試在看不到的地方,只講沒驗、rc=0。
- **攻擊路徑**:
  - 誰:照常操作的 AI。
  - 從哪:新寫一支 Jest 測試,再在條款標 keeps。
  - 送什麼:原始碼是 `test('doesn\'t double charge', …)`,綁定寫 `[test:doesn't double charge] [keeps]`。
  - 拿到什麼:風險高的 keeps 守衛放行。
- **實測**:修前 rc=1;修後 rc=0,印「這幾條沒驗——測試的程式不在這個 repo 的版控裡」,這句話與事實不符。
- **同族案例**:平台根資料夾名帶方括號(`app[v2]`)時,`:(glob)` 把它當字元類別。實測修前 rc=1、修後 rc=0。這個情境少見。
- **已試、沒中**:平台根大小寫與版控不同(`App` 對 `app`),兩版都照擋。
- **方向**:比照 `_test_in_tree` 補上引號跳脫的寫法;pathspec 的資料夾段要跳脫。

## F3 — 最外層是各包總表、席上多列一份參考筆記時,填整份行數又放行了

severity: minor
blocking: 否
引句:「這一席的材料全在最外層裡就是總表,只看這一席自己的;有一份不在就併進來」
依據: ③。歸因:有證據的修復回歸。
file: `scripts/lumos:28883`(`_scope_lines_dispatch_block` 的 `mats`)

- **攻擊路徑**:
  - 誰:照常操作的 AI。
  - 從哪:`lumos canary record --scope-lines`。
  - 送什麼:最外層 `materials` 列 `[pkg-code, pkg-docs]`,某席列 `[pkg-code, ref.md]`,行數填整份的 2000。
  - 拿到什麼:另一包被併進這一席,加總變成 2040 ≥ 2000,帳寫得進去。
- **實測(直接呼叫函式)**:修前擋下,列出 300 + 40 行;修後回 `None`(放行)。
- **取捨**:這跟症狀④在結構上很難分辨,規格又寫「只在確定時擋」,接受它也合理,但應該明寫這個限制。可考慮:這一席有任何一包(`.patch`)出現在最外層、又沒有獨有的 `.patch` 時,不併最外層的 `.patch`。

## 三問

**①原問題修好了嗎**

我用修後的測試檔配修前的 `scripts/lumos`,再跟修後版本對跑。

| 測試 | 修後 | 修前的 `scripts/lumos` |
|---|---|---|
| `-k t_spec_gate_high_keeps` | 41 過、0 敗 | ①②③⑤⑥⑦⑧⑨ 類斷言有紅 |
| `-k t_spec_gate_keeps_cs` | 4 過、0 敗 | 0 過、4 敗 |
| `-k t_canary_scope_lines` | 49 過、0 敗 | 48 過、1 敗(正是「兩邊又都列了參考筆記」那一案) |

症狀①到⑤都有對應的翻紅到轉綠,判定修好。

**②相鄰路徑有沒有弄壞**

有,就是 F1、F2、F3。另外看過下列幾處,沒發現問題:
- `git grep -e` 接計劃裡的測試名,沒有選項注入,也不經 shell。
- `_test_in_tree` 抽出 `_test_pathspec`,讀程式看行為不變。
- `_NsTrJudge` 把子模組判斷搬回原處,讀程式看行為不變。
- `LC_ALL=C` 只影響那一次子行程。

**③同一案例修前、修後**

見各條的實測。

## 其他

- **提示注入、越界讀寫、密鑰**:這次修補沒有新增把外來文字送進派工詞或 hook 的路,沒有新的寫檔,也沒看到新的密鑰或信箱。
- **殘留問答**:機器附加說殘留清單算不出來,我改看 diff。`r3-snapshot.patch` 沒有改 `governance/residual-index.json`,`.governance-log.jsonl` 新增的列裡也沒有 `residual-ask`。所以沒有要逐筆回答的新殘留,換編號、改字重問、第二代理是否同一個這幾問都不適用。
- **清理**:實驗目錄 `/tmp/lumos-seat-work/code-小缺口第二批/資安-sonnet` 已刪。被審工作目錄我只讀,沒有設任何 `LUMOS_SKIP_` 變數,也沒跑全套。
