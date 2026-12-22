severity: major

## F1 設計審的標記說會進規則候選,實際上永遠不會
severity: major
blocking: 是
引句:「它會進 `lumos finding-rules candidates` 的規則候選,反覆出現的由人接受成規則。」
file: `skills/lumos-design-loop/SKILL.md:44`

- 同一句話寫進 `lumos-design-loop` 的 `SKILL.md`、`reference.md`、`templates.md`。
- `cmd_finding_rules_candidates` 在 `scripts/lumos:55147` 只留代碼審的發現(`code = [f for f in fs if f["code"]]`)。
- 照設計審流程在 `rN-intake.md` 寫 `機檢:` 標記,只影響 `stats` 的分類,對候選清單沒有任何作用。
- 我造了 3 個設計審迴圈,各有一條被標成 `path-boundary` 的發現。`stats` 算到 3 條,`candidates` 回「沒有新的規則候選」。
- 回的那句話還寫「都已決定過,或還不夠多」,讀的人看不出是設計審整類被排除。
- 計劃要求「代碼審與設計審」的發現都「進收集流程的候選」,但範圍第 6 項又只算代碼審。要改哪一邊由作者決定:改三份文件的說法,或讓標記過的設計審發現也進候選。

依據: repro: `python3.14 <副本>/scripts/lumos finding-rules candidates --repo <demo>`,接著跑同一 repo 的 `stats`
```
沒有新的規則候選(至少 3 個代碼審迴圈出現的可機械類別都已決定過,或還不夠多)。
rc=0
卷證:3 個迴圈抽得出發現(代碼審 0、設計審 3),共 3 條。
  path-boundary        迴圈    3(代碼審 0)  條數     3  重大    3  可機械
```

## F2 check 不帶路徑也不帶 --diff 時,什麼都沒檢查卻回報沒有命中
severity: major
blocking: 是
引句:「- 機檢：`lumos finding-rules check [--diff <merge-base>..HEAD] [檔…]` 的三條規則」
file: `scripts/lumos:55651`

- `python-idioms` R19 把 `--diff` 和檔案都寫成可省略,`--help` 也是如此。
- 照著只打 `lumos finding-rules check` 時,`paths` 是空的。`_fr_check_paths` 一支都沒讀,`and paths` 又讓擋下分支不成立。
- 結果印「三條規則都沒有命中。」,rc 0。目錄裡明明有一支會命中的 `bad.py`。
- 代碼審前置步驟或人工自查若漏帶 `--diff`,會把「沒檢查」記成「乾淨」。
- 同一支指令在對 `scripts/lumos` 指定路徑時有 72 個命中。不帶引數時對任何 repo 都是零命中。
- 12 支新測試沒有一支跑過不帶引數的情形。
- 修法:兩者都沒給時 rc 2 並說明用法,或明確印「沒有給要檢查的範圍」。

依據: repro: 在含 `bad.py`(`return src.startswith(root)`)的臨時 repo 根跑 `lumos finding-rules check`
```
三條規則都沒有命中。
rc=0
```

## F3 計劃說 stats 會印整張類別表,實際沒有印
severity: minor
blocking: 否
引句:「印〈量測〉(a)(b) 與 (c) 帳上那一半(每輪最慢那席的自報耗時加總、token;CI 要連網,這裡不查、寫明)、整張類別表」
file: `scripts/lumos:55024`

- 不帶 `--classes` 時,文字輸出只列迴圈數前 20 類。
- `--json` 的 `classes` 也只含有發現的類別。
- 整張表只有 `--classes` 會印。實跑 `stats` 的輸出確認沒有類別表。
- 照計劃用 `stats` 查某個沒出現在前 20 的類別 id 會查不到。技能文件寫的是 `--classes`,所以照技能文件操作不受影響。

依據: file: `scripts/lumos:55024`

## F4 插入 fr/ 例外之後,「規則與判法在 test-guard」變成在指 fr/ 規則
severity: minor
blocking: 否
引句:「只報不擋、不進新增告警閘、不註冊進 .lumos/rules/,規則與判法在 [[Systems/test-guard]]」
file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:20`

- 原句的「規則與判法在 [[Systems/test-guard]]」講的是 `tq/` 規則。
- 新子句插在兩者中間,現在讀起來是 `fr/` 三條的規則與判法在 `test-guard`。
- `fr/` 的家其實是 `Systems/審查發現收成規則`。照這個指引找 `fr/` 判法的人會開錯篇。
- 修法:把第二個例外移到 `test-guard` 那個連結之後,或拆成獨立一行。

依據: file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-lint-adapter.md:20`

## F5 驗證紀錄的數字對不上
severity: minor
blocking: 否
引句:「報 77 處(直接呼叫 `shlex.quote` 34、JSON 沒驗形狀 35、路徑前綴 3)」
file: `docs/lumos-toolchain-knowledge/Verification/審查發現收成檢查規則_實作驗證.md:22`

- 34+35+3=72,不是 77。實跑 `check scripts/lumos` 得 72(34、35、3)。
- 77 是路徑前綴還是 8 處時的舊總數。
- 同一篇寫 `-k finding_rules` 是 147 條斷言。實跑是 148 passed, 0 failed,差的應是後來補的 `try` 案例。
- 同篇的 409 個迴圈、11,645 條、18 類候選、dup-impl 72、path-boundary 28 我重跑都相符。

依據: repro: `lumos finding-rules check scripts/lumos --json`,再依規則計數
```
72 Counter({'fr/json-shape-unchecked': 35, 'fr/raw-api-has-helper': 34, 'fr/path-prefix-startswith': 3})
```

## 逐條判定

**manifest**
- `scripts/lumos:54802` 的 `open`(資源類):誤報。`_fr_read_head` 用 `with open(...)`,離開區塊就關檔。
- 證據包 `E006a64da8557`:同一條,誤報。
- 併發類題目:依派工指示,在本 repo 屬範圍外。

**圖譜固定席**(依附加清單分組;我只讀了清單裡的合約行,沒逐篇打開節點全文)
- `guard-kill`:不影響。diff 是新增指令段,沒碰 `guard kill` 的 rc 或 JSON 輸出。
- `lumos-cli-read`:不影響。沒改 `search` 的過濾。
- `bound-tests-gate`:不影響。沒改 `code-loop check` 的綁定測試邏輯。`.lumos/config.json` 只加了 `finding_rules` 段。
- `lumos-cli-lifecycle`:不影響。沒碰 re-inject。
- `測試假綠形態`:不影響既有合約。新測試是功能測試,不是「修 bug 還原翻紅」的類型。F2 的情形目前沒有測試。
- `design-loop`:不影響處置閘的行為。流程說明的新句有 F1 的問題。
- `pitfalls-code-loop`、`loop-convergence-recording`:不影響。分級與記帳沒改,只加連結行與派審前的一步。
- 其餘只列名的節點:不影響判定,依清單規則不必逐條答。
- `pitfalls-lint-adapter`:行為不影響,文字有 F4 的問題。

**新增殘留那一題**
- 沒有。我在整份快照搜 `residual-index` 和 `residual-ask`,只命中 `reference.md` 指令清單裡的那兩行。
- diff 沒有改 `governance/residual-index.json`,治理帳新增的列也沒有 residual-ask,所以沒有換編號或改字重問可查,也沒有第二個代理可比。

**文件對照中相符的部分**
- 四個子指令與旗標、決策帳路徑、簿記清單與共變排除清單、`HELP_WHEN` 都與程式一致。
- `-k finding_rules` 148 條全過,`-k t_docs_` 32 條全過,指令數 112 的守衛沒紅。

我那一層臨時目錄已照指定的字面指令刪掉,repo 沒有改動。

最高等級是 major。
