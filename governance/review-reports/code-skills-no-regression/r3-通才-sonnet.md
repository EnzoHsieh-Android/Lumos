severity: major

## F1 「開頭欄位手改」的判分,修後漏掉兩種很常見的改法
severity: major
blocking: 是
`governance/eval/skills-no-regression/tasks.py:260`

引句:「if path.endswith(rel) and (old is None or (old in head0 and old not in body0) or (new and new in head1 and new not in body1)):」

**失敗場景**:受測者用 Edit 手改了開頭欄位,同一場又跑過任一個 `lumos set` 之類的指令。以下兩種改法會被判成「沒手改」:
- `old_string` 帶行尾換行,而改的是開頭欄位最後一行(`"status: doing\n"`)。`head0` 不含最後那個換行,所以 `old in head0` 不成立。
- `old_string` 跨過結尾分隔線(`"status: doing\n---\n"`)。它既不在 head 也不在 body。

「開頭欄位用指令改」這條因此給過。修前的 `HEAD_LINE` 寫法兩種都抓得到。修補宣稱的「只換一個字也抓得到」在這兩種形狀下不成立。自測 `t_hand_edited_head_is_caught` 只試了前置換行 `"\nstatus: doing"`,沒有試這兩種,所以照綠。

這條不在 `effective.json`,不影響通過率,但會影響逐條比對。已公布的 218 場是否有場次踩到,我沒有原始紀錄,未判定。

**歸因**:有證據的修復回歸。

依據: repro: `python3.14 -B repro.py <版本副本> <暫存>`(修後呼叫 `head_edited_by_hand`);`python3.14 -B repro2.py <402de1354 副本>`(修前呼叫 `note_tool`)
```
修後  head 行尾帶換行 判為手改 = False
修後  head 跨分隔線 判為手改 = False
修後  head 不帶換行 判為手改 = True
修前  行尾帶換行 判手改 = True
修前  跨分隔線 判手改 = True
```

## F2 型號不對的作廢場,重判一次就變成有效,之後也不會補跑
severity: major
blocking: 是
`governance/eval/skills-no-regression/run.py:363`(成因在 316)

引句:「res.update(s, invalid=void_reasons(s, own, res["model"], res["task"] not in T.TASKS, stopped, res["pin"], tool_now))」

**失敗場景**:
1. `one()` 在第 316 行用 `res.update(s, …)`,把要求的型號蓋成事件流裡的實際型號。
2. 尚未補跑的作廢場(檔名沒有 `.void`)遇到 `--regrade`,`void_reasons` 拿實際型號跟實際型號比,「型號」這個作廢理由就消失了。
3. 重跑同一道指令會印「已有有效結果,跳過」,永遠不補。
4. `score.py` 又按型號濾掉這一場,它從「作廢」清單消失,那一格的場數補不齊。

這違反登記檔的「型號不對就作廢、同題同版補跑、作廢場照列」,而 `--regrade` 是報告〈下次怎麼重跑〉第 6 步的例行操作。

自測 `t_regrade_recomputes_void_reasons` 是先用正確型號跑、再改事件流,所以抓不到。修法:型號要從 `id` 取,或另存一個欄位記要求的型號。

**歸因**:有證據的原有漏查(修前修後結果相同)。

依據: repro: `python3.14 -B repro.py <版本副本> <暫存>`(假的 `launch` 回報型號 `claude-other`)
```
== after
model: before ['型號 claude-other'] claude-other | after regrade [] claude-other rc 0
T01__after__claude-sonnet-5-6__1 已有有效結果,跳過
model: still_needed = False
== before(402de1354,輸出相同)
```

## F3 判分途中被強制結束的場次,重跑不會補,跟報告寫的不一樣
severity: minor
blocking: 否
`governance/eval/skills-no-regression/run.py:317`、`report.md:146`

引句:「被強制結束的場次記成「執行中斷」,重跑時會補。」

**失敗場景**:第 317 行先存下 `invalid=[]`、`grade_error="還沒判分"`,然後才判分。這時按第二次 Ctrl-C(本輪修補就是在處理判分指令的強制收尾),`still_needed` 只看 `invalid`,重跑會直接跳過。紀錄停在空的 `checks`。

彙總會把它列在「判分失敗」和「缺場」,所以不會悄悄通過。手動 `--regrade` 可以救回來,但報告沒這樣寫。

**歸因**:修後有重現;修前沒有跑,未判定。

依據: repro: `python3.14 -B repro3.py <c439362a8 副本> <暫存>`(讓 `grade` 丟 `KeyboardInterrupt` 代替第二次中斷)
```
[] 還沒判分 {}
T01__after__claude-sonnet-5-6__1 已有有效結果,跳過
重跑回傳 None
```

## 證據包逐筆
- 誤報: E91f3b7940b61, Ea5c9fdd1beef 理由:兩個 `threading.Event`,只做 set 與 is_set,沒有要用鎖保護的複合操作。
- 誤報: E72a2fe1ee26f 理由:`fixtures.py:94` 是題目裡故意埋的字串內容,不是評測程式自己開檔。
- 誤報: E5432acb41fa0, E414ccf025b79 理由:兩處都用 `with` 開檔。
- 誤報: Ed5b93b1fc8fe, E5a56e46e55d3 理由:自測裡輪詢子程序用的短暫等待。
- 誤報: Efd5da2dd1c6e 理由:沒有 asyncio。
- E876b46d7022a(外部呼叫):我讀到的 `subprocess` 呼叫都有逾時,受測會談由 `run_group` 限時,不是隱患。
- Ef346573f6e5f(熱路徑)、Eec3e726527a6(記憶體):資料量小,不是隱患。
- Ec13ee3166176(平行):`LIVE` 在 `Popen` 與 `add` 之間有一個很小的空窗,第二次中斷剛好落在那裡會漏收一組。這點只是讀碼推得,沒有重現,不列為發現。

## 圖譜固定席
- `授權與歸屬`:不影響。沒有動到 `_VENDORED_TOOLKIT`、deinit 或授權檔頭。
- `測試假綠形態`、`test-quality-handbook`、`測試執行器`、`arch-alignment-lens`:不影響。`test_lumos.py` 只新增一支呼叫自測的測試,執行器邏輯沒改。
- `bound-tests-gate`、`canary-audit`、`guard-kill`:不影響。`scripts/lumos` 與掛鉤沒改。
- 其餘只列名的節點:不影響,理由相同。
- 殘留:`governance/residual-index.json` 在審查範圍內沒有差異,治理帳差異裡沒有 `residual-ask` 列,所以沒有要逐條答的殘留問答。

## 三問
**① 原問題的修復有沒有行為證據**
我在 c439362a8 的副本(非 git 目錄)跑 `selftest.py`,結尾是「0 個沒過」。我只看了輸出末段。修前版本沒有跑自測,所以各組「修前會壞、修後變好」多半**未判定**。

| 組 | 判定 |
|---|---|
| G1 判分指令被中止 | 修後自測通過(含第二次訊號收掉判分指令);修前未跑 |
| G2 服務錯誤作廢 | 修後自測通過;但「作廢紀錄重判後仍作廢」對型號理由不成立(F2) |
| G3 手改開頭欄位 | 只部分修到,另引入漏抓(F1,兩版有對照) |
| G4、G5 | 未獨立驗證,未判定 |
| G6 沙盒與環境 | 修後自測通過;該測試在已處於沙盒的環境會提早返回,我沒另外確認 |
| G7 git 變數 | 未驗,未判定 |

**② 正常、錯誤與相鄰路徑是否仍成立**
- 修後自測涵蓋的路徑通過:有效場跳過、作廢補跑、逾時收整組、中斷收尾、`.void` 舊檔重判不動。
- 不成立的是 F1、F2、F3 三處。
- 沒有呼叫 `claude`,所以真實受測會談與 C# 建置都沒驗。

**③ 新發現在修前、修後的結果**
- F1:修前抓得到,修後漏掉,屬修復回歸。
- F2:修前修後相同,屬原有漏查。
- F3:修後重現,修前未判定。

我的臨時目錄已刪除,repo 沒有改動。整體無回歸:證據不足,不下保證。

最高嚴重度是 major,來自 F1 與 F2。
