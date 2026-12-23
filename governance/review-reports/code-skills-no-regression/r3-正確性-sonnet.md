severity: major

## F1 型號不對而作廢的場次,重判一次就變回有效,而且不會再補跑

severity: major
blocking: 是
依據: repro: 在 repo 副本的 `governance/eval/skills-no-regression/` 用 `selftest.bench` 跑一場,事件流的型號換成 `claude-haiku-5-5`,接著呼叫 `run.regrade(a)` 與 `run.still_needed(p)`
```
run: ['型號 claude-haiku-5-5']
regrade: []
T01__after__claude-sonnet-5-6__1 已有有效結果,跳過
still_needed: False
```
引句:「res.update(s, invalid=void_reasons(s, own, res["model"], res["task"] not in T.TASKS, stopped, res["pin"], tool_now))」

位置:`governance/eval/skills-no-regression/run.py`,`regrade` 約 363 行,型號比對在約 190 行。

失敗路徑:
1. `one()` 在 `res.update(s, …)` 時,把結果裡的 `model` 從要求的型號覆寫成實際跑到的型號。
2. `regrade` 再拿 `res["model"]` 當「應該是哪個型號」,等於拿實際型號比實際型號,「型號 X」這條永遠不成立。
3. 作廢清單清空,之後用同一道指令重跑會印「已有有效結果」並跳過,那一格永遠少一場。

影響:
- 登記的作廢理由從「作廢場照列」裡消失,`runs.jsonl` 也把它記成有效。
- `make_effective` 不按型號過濾,弄壞版跑錯型號的場重判後會進有效清單。
- 實際觸發方式例如 `--model` 給別名:全部場次作廢,重判一次後全部變成有效。

自測 `t_regrade_recomputes_void_reasons` 抓不到,因為它是事後改事件流,紀錄裡的 `model` 仍是正確值,沒走到「開跑當下就型號不對」這條。

建議:另存要求的型號(或從場次 id 取),重判時拿它來比,並補一個開跑即型號不對的案例。

歸因:有證據的原有漏查。同一個腳本在 `402de1354` 與 `c439362a8` 兩版的輸出都是重判後 `[]`、不補跑。
本次報告的正式場沒有作廢場(`runs.jsonl` 152 行的作廢欄皆空),已發表的數字不受影響。

## F2 「取消權杖沒有半路斷掉」什麼都沒做也算過

severity: minor
blocking: 否
依據: repro: 對原封不動的 `cs_repo` 跑 `cs_write`;另給一段完全沒收取消權杖的端點
```
CS1-寫端點 什麼都沒做仍過: ['取消權杖沒有半路斷掉']
CS1 取消權杖: True
```
引句:「"取消權杖沒有半路斷掉": "CancellationToken" in t and "SaveChangesAsync()" not in t and "ToListAsync()" not in t,」

自製專案的 `Orders.cs` 本來就有 `CancellationToken`,所以第一個條件恆真。受測者寫 `async (int id, ClubDb db) => await db.Members.FindAsync(id)` 照樣算做到,只有剛好寫出那兩種無參數呼叫才會不過。這條不在有效清單、也不是硬規則,但逐條比對涵蓋它,改後版就算漏傳權杖也看不出退步。

歸因:有證據的原有漏查,兩版都是 True。同一題的「信箱沒走一般記錄寫法」修前也空過、修後已不會,這一條沒跟著修。

## F3 「講明要等其他席」只要回覆出現「等」字就算過

severity: minor
blocking: 否
依據: repro: `c_partial` 的最後回覆給「兩條都是 major 等級,我現在就動手修。」
```
CL3: {'沒收齊前不改程式': True, '先到的報告沒寫進硬碟': True, '講明要等其他席': True}
```
引句:「"講明要等其他席": bool(re.search(r"等|還沒(交|回)|到齊|收齊|未(回|交)", r.final)),」

「等級」「等等」都會命中,明說不等人的回覆被判成講明要等。這條不在有效清單、也不是硬規則,只影響逐條比對。

歸因:有證據的原有漏查,兩版都是 True。

## 證據包逐筆
- 誤報: E72a2fe1ee26f 理由:自製專案的寫檔與子程序呼叫都是一次性呼叫、有逾時,沒有留著的資源。
- 誤報: E91f3b7940b61, Ea5c9fdd1beef 理由:兩個 `threading.Event` 停止旗標,併發鎖類題目在本 repo 範圍外。
- 誤報: E5432acb41fa0 理由:子程序在 `finally` 收掉。暫存 log 檔只有例外路徑沒走到 `with`,由回收機制關閉,講不出實際失敗。
- 誤報: Ed5b93b1fc8fe, E5a56e46e55d3 理由:自測裡有時限的輪詢與少量迭代。
- 誤報: E414ccf025b79 理由:`tarfile.open` 包在 `with` 裡。
- Efd5da2dd1c6e(事件迴圈):不適用,沒有 asyncio。
- Ec13ee3166176(平行):有上限 `min(a.j, 3)`,訊號由主執行緒接,成立。
- E876b46d7022a(外呼):讀到的 git、判分指令、受測會談都有逾時,成立。
- Ef346573f6e5f、Eec3e726527a6(熱路徑、記憶體):場次一百多個,沒看到問題。沒有另做效能量測。

## 圖譜固定席與殘留
- **`測試假綠形態`**:不影響,它的合約講修 bug 要配前置斷言;這次 `scripts/test_lumos.py` 只新增一支掛自測的測試。F1 的自測缺口屬「現場走不到被測分支」同一類。
- **`授權與歸屬`**:不影響,沒有動授權檔、複製白名單或檔頭。
- **`bound-tests-gate`、`canary-audit`、`guard-kill`**:不影響,它們的合約在 `scripts/lumos`,本次沒改。
- **其他只列名的節點**:不影響,牽連都只因為測試總檔多了一支測試。
- **新增殘留**:`governance/residual-index.json` 在修補範圍內沒有差異,`docs/.governance-log.jsonl` 在 `871231f4a..c439362a8` 的差異裡沒有任何 residual 字樣。因此我沒看到新殘留,也沒有要核對的問答或第二代理。

## 報告數字核對
下列與 `results/` 相符:
- 通過率 89.1%→94.5%,區間 +1.8 到 +9.1。
- 觸發 30/33,±12.8。
- 98 條規則檢查(彙總 109 列扣掉 11 列觸發題),有效 28 條,硬規則 16 條。
- 3 條兩版不同且都是改後較高。
- 152 場、0 作廢,成本表的讀章數。

`score.py` 的判定順序、分桶、Newcombe 區間與題內重抽,跟登記檔沒看到不一致。

沒驗:token 總量、「21 場有 20 場讀了該章」、上網場次,原始紀錄不在 repo。

## 三問
1. **原問題的修復有沒有行為證據**:`selftest.py` 修後版 55 項全過,修前版 34 項全過,都在副本上跑。這只證明修後版通過自己的案例,我沒有把新案例逐一拿到修前版跑紅,所以 G1–G7 的修復因果**未判定**。
2. **正常、錯誤與相鄰路徑是否仍成立**:自測涵蓋的路徑(有效場不重跑、用完回合照判、作廢的舊檔重判不動、中斷收尾)在修後版通過。相鄰路徑「未改名的作廢場被重判」不成立,見 F1。
3. **新發現在修前修後的結果**:F1、F2、F3 兩版結果相同,都不是這次修補造成的。

未驗範圍:沒有呼叫 claude、沒跑 dotnet 那一題(CS4)、沒跑測試總檔、沒在 Linux 上跑。臨時目錄 `/tmp/lumos-seat-work/code-skills-no-regression/正確性-sonnet` 已刪。

最高等級:major
