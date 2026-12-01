severity: major

固定席(整合與知識同步)逐條判:有 1 條 major,其餘文件與程式一致。

## I1 `esc` 只處理字串,lens 或 seat 寫成陣列或物件時,孤立代理字元仍讓 seat-check 崩潰
severity: major
blocking: 是
file: `scripts/lumos` 的 `cmd_seat_check` 內的 `esc()`,以及 `out = {...}` 組輸出那一段(輸出行 `print(json.dumps(out, ensure_ascii=False))` 約在第 40021 行)。

失敗場景:派工單的 `lens` 或 `seat` 不是字串(例如 `"lens":["\udc80L"]`、`"lens":{"k":"\udc80"}`、`"seat":["\udc80"]`)。`esc` 遇到非字串原樣放行,`json.dumps(ensure_ascii=False)` 把孤立代理字元寫給 stdout,丟 `UnicodeEncodeError` 並印 traceback。文字模式加 `--ledger` 時也崩,因為帳檔的 `seat` 欄收到的是沒跳脫的原值。

這和第二輪三個 major 同一根因,補丁只蓋了字串型別。計劃的 S12 條款寫「文字、`--json`、`--ledger` 三條路 應 不崩潰」,〈用詞〉與 design-loop 的 WHY 也寫「外來字串一律 `_kill_esc`」。實際對非字串欄位不成立。

重現(都在臨時目錄跑過):
- `d.json` = `{"round":"r1","seat":"s","lens":["\udc80L",{"a":"\udc80"}],"materials":["m.md"]}`,指令 `lumos seat-check r.md --dispatch d.json --json`。輸出 traceback,結尾 `UnicodeEncodeError: 'utf-8' codec can't encode character '\udc80' in position 57`。
- `d3.json` = `{"round":"r1","seat":["\udc80"],"materials":["m.md"]}`,指令 `lumos seat-check r.md --dispatch d3.json --ledger l.jsonl`。同樣 `UnicodeEncodeError`。

修法方向:`esc` 對容器遞迴,或對非字串先走 `json.dumps(v, ensure_ascii=True)` 轉字串再跳脫,不要原樣放行。

引句:「return _kill_esc(v) if isinstance(v, str) else v」

## I2 計劃〈範圍〉備註自己前後矛盾:「恆 rc0(壞輸入與挑不到席 rc2)」
severity: minor
blocking: 否
file: `docs/lumos-toolchain-knowledge/Projects/實驗回饋小修第二批_計劃.md:102`。

同一行寫「恆 rc0」又寫 rc2。修補已把 docstring 和 help 改成「觀測 rc0」,這行是漏網的舊措辭。

引句:「`seat-check` 恆 rc0(壞輸入與挑不到席 rc2)」

## 逐項判斷(無新增問題)
- **外來字串跳脫**:計劃〈範圍〉、〈條款〉S12、〈預期值表〉、design-loop 的新 WHY 都寫同一套。程式對字串型別確實是 `_kill_esc` 後才組進文字、JSON、帳。`_seat_check_say` 全 repo 已無引用,只留在計劃審計紀錄的敘述裡,這是合理的。除 I1 外一致。
- **roster 非空 seats 才優先**:`_dispatch_seat_elems` 開頭那條判斷與計劃、WHY 一致。seats 為空、null、非陣列而頂層有 `auditor` 時整份算一席。沒有 `auditor` 而 seats 不是陣列時仍回錯誤,計劃預期值表只列帶 `auditor` 的情形,不衝突。
- **RecursionError**:`seat-check`、roster、`_sc_judge` 的錨點讀取三處都已接住,和計劃條款與預期值表一致。
- **lint-new 起點**:`_lint_new_verdict` 把空樹不論縮寫或完整、兩點或三點一律改寫成完整空樹..終點,和計劃 S13 與天花板第 7 條一致。
- **裁判檔看舊路徑**:`_sc_judge` 取 `f[0]` 與 `f[4]`(改名前路徑),和計劃、規格閘 WHY 一致。計劃與規格閘寫「歷史維度的落點與逃逸帳看計劃落點、不看改到的檔」,對照 `_sc_history` 成立。
- **Systems 舊 KEY 與新 WHY**:規格閘 KEY 已補「只豁免這次新增的原封不動工具副本」。design-loop 的 KEY 已把「恆 rc0」改成「觀測 rc0、輸入壞損與挑不到席 rc2」。兩處不再互相矛盾。
- **兩篇 Verification 與異常派工單計劃**:都只加了指向新計劃的註,沒有推翻原結論。`seat-check` 的 help 也已改成「觀測 rc0/輸入壞損與挑不到席 rc2」。
- **repo 其他舊說法**:全 repo(不含卷證)沒有殘留「孤立代理字元原樣輸出」。另外三篇仍寫「恆 rc0」:`impact鏡頭機械化_計劃.md:21`、`派工編制資料化_計劃.md:28`、`閘觸發帳統計_計劃.md:60`。前兩篇是歷史設計審紀錄,第三篇是「觀測不進閘」慣例的泛稱,都不算會誤導的現況描述。

臨時目錄已刪(`/tmp/lumos-seat-work/code-實驗回饋小修第二批/r3-整合-sonnet`),沒有背景程序。

最嚴重 severity:major;blocking 共 1 條
