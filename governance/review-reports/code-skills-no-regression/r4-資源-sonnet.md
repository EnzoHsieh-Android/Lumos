severity: major

## 發現

### R1:重判只驗手冊和事件流,工具副本或工作目錄缺檔時,原分數會被直接蓋成沒過

severity: major
blocking: 是
依據: repro: `python3.14 -B rep.py`(用 HEAD 做兩版手冊與工具副本,把 `run.launch` 換成假事件流跑一場寫回題,搬走 `<tool>/scripts/lumos` 後呼叫 `run.regrade(a)`)

```
跑完: {'這篇過格式檢查': True, '有跑格式檢查': False} sum 4 12 invalid [] grade_error 
PN1-寫回__after__m__1 ['這篇過格式檢查'] [] 
regrade rc 0
工具缺檔重判後: {'這篇過格式檢查': False, '有跑格式檢查': False} sum 3 12 invalid [] grade_error 
```

引句:「gone = not raw.is_file() or not skills.is_dir() or (tree_sha(skills) != res["pin"]["skills"] and "跑的途中手冊被改" not in res["invalid"])」

- **位置**:`governance/eval/skills-no-regression/run.py:355-374`(`regrade_one`)。
- **哪個輸入會出錯**:`/private/tmp` 清掉了工具副本裡的檔,或 `--tool` 給錯成另一份或不完整的副本。
- **走到哪裡**:
  - 第 369 行的 `tool_now` 直接拿舊紀錄的 `res["pin"]["tool"]`,現在的 `a.tool` 從沒比對過。
  - 判分指令只是回非零,不丟例外,所以檢查變成 False。
  - `grade_error` 是空的,`invalid` 也是空的,接著 `save` 覆寫原檔,回傳碼 0。
- **後果**:
  - `score.py` 把它當有效分數收下。
  - 報告寫的是「材料不齊的場次會原樣留著並回 1」,實際只涵蓋事件流和手冊資料夾。
  - 工作目錄裡手冊以外的檔(筆記、快照、git 物件)被清掉,走的是同一條路。這一項只讀了程式,沒有另外重現。
- **重現的限制**:我用搬走檔案模擬缺檔,沒有等系統的暫存清理真的發生。
- **建議**:重判前比對 `tree_sha(a.tool)` 與 `res["pin"]["tool"]`,不符就不動並回 1。工作目錄另外要有整體完整性的依據。
- **歸因:有證據的原有漏查**。同一支腳本在修前 `c439362a8` 跑,結果一樣(`sum 4 → 3`、`regrade rc 0`)。第三輪修補補了手冊指紋,沒補工具和其他檔。
- **對現有結果**:報告說三次重判 218 場成績都沒變,我沒有發現已入庫的結果受影響(我沒有逐場重核)。

### R2:判分沒判完、材料又不齊的場次,重跑同一道指令永遠不會補

severity: minor
blocking: 否
依據: repro: 同一支 `rep.py` 的第二段(把結果改成 `grade_error='還沒判分'`、刪掉該場的 `.claude/skills`,再呼叫兩次 `run.one`)

```
PN1-寫回__after__m__1 工作目錄或紀錄不齊了,沒有重判、原分數不動
PN1-寫回__after__m__1 工作目錄或紀錄不齊了,沒有重判、原分數不動
重跑兩次後: {} sum 0 0 invalid [] grade_error 還沒判分
重跑模型次數 0
```

引句:「# 上次跑完了、判分沒判完:補判分就好,不必再花一次額度」

- **位置**:`run.py:299-301`。
- **問題**:`regrade_one` 回 False 時,`one` 不看回傳值就 `return None`。這一場不會重跑,批次仍回 0。
- **影響**:彙總會列在「判分失敗」和「缺場」,結論是無定論,所以不會寫出錯的結論。但訊息沒有教人怎麼救,只能自己刪掉那個 JSON。
- **歸因:有證據的原有漏查**。修前版同一案例印「已有有效結果,跳過」,同樣不重跑。修補只換了訊息。

## 證據包逐條

- **誤報: E72a2fe1ee26f** 理由:`fixtures.py:94` 是寫進自製小專案的原始碼字串,不會在本程式執行。
- **誤報: E91f3b7940b61, Ea5c9fdd1beef** 理由:兩個 `threading.Event` 旗標,併發類在本 repo 範圍外。
- **誤報: Ec8f3d5c534a8** 理由:事件流檔用 `with` 開,例外路徑也會關。
- **誤報: E92a0999af4e2, Ef0513359c25d, Eb139c2f05ed3** 理由:自測的輪詢都有時間上限,不是熱路徑。
- **誤報: Ed3cc93dd5792** 理由:`subprocess.run` 有 timeout,tarfile 用 `with` 開。
- **py-eventloop(Efd5da2dd1c6e)**:不適用,沒有 asyncio。
- **py-external(E876b46d7022a)**:我看到的子程序呼叫都有時間上限(受測 240/1500 秒、判分 120/300 秒、git 與建置 60/120 秒)。
- **py-hotpath、py-memory、py-parallel(Ef346573f6e5f、Eec3e726527a6、Ec13ee3166176)**:沒看到真隱患。事件流與 stderr 暫存檔是整份讀進記憶體,正常量級只有幾 MB。

## 資源面其他查核(沒有發現)

- **自測時間與殘留**:在複製品上跑 `selftest.py`,65 項 ok、0 項沒過,花 47 秒(測試總檔的上限是 300 秒)。跑完指定的 `TMPDIR` 是空的,沒看到殘留程序。
- **外層逾時**:讀程式判斷,即使外層逾時把自測砍掉,它開的子程序也會被 `run_group` 的 60 秒或 `sub` 的 120 秒上限收掉。這一點沒有實測。
- **中斷收尾**:自測裡的中斷、二次中斷、逾時收孫程序、nohup 與重判收尾各項在 macOS 全過。Linux 上的行為我沒驗。

## 圖譜鏡頭

- **測試假綠形態、test-quality-handbook、測試執行器、arch-alignment-lens**:不影響。測試總檔只多一支呼叫 `selftest.py` 的測試。
- **授權與歸屬**:不影響。新檔在 `governance/eval/`,不在會複製到別人專案的清單裡,也沒有改刪檔白名單。
- **bound-tests-gate、canary-audit、guard-kill**:不影響。沒動 `scripts/lumos` 或掛鉤。
- **只列名的其餘節點**:不影響,理由相同。
- **新增殘留**:沒有。`governance/residual-index.json` 在這個範圍沒有差異,治理帳新增行裡 `residual` 出現 0 次,所以沒有問答需要核對換號或第二代理。

## 修補三問

1. **原問題修好的行為證據**:
   - 修後版自測 65 項全過。
   - `r3-behavior-cases.json` 的 G1–G6 我沒有逐組在修前版重跑,修復效果**未判定**。
   - 本席實跑過的相鄰案例是「重判時材料不齊」:手冊缺失現在會原樣不動;工具缺檔仍會蓋分(R1)。
2. **正常與相鄰路徑**:
   - 正常路徑:跑一場、判分、寫結果,修前修後用同一支腳本都得到 `sum 4/12`、`invalid []`。
   - 相鄰路徑:重判的缺檔路徑有 R1,補判分路徑有 R2。
   - 真實 `claude` 呼叫與沙盒下的三場煙霧測試沒跑。
3. **新發現在修前修後的結果**:R1、R2 兩版都會發生,是原有漏查,沒有看到修補造成的回歸。這只涵蓋我跑過的案例,不代表整體沒有回歸。

實驗只用了我自己的臨時目錄 `/tmp/lumos-seat-work/code-skills-no-regression/資源-sonnet`(含一份 repo 複製品),做完已整層刪除。repo 本身沒有改任何檔。

總結:一條 major(R1)、一條 minor(R2)。
