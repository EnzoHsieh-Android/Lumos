severity: minor

席名:正確性-sonnet(第 4 輪,code-skills-no-regression)。沒有找到會讓本次正式結論寫錯或隔離破掉的洞。有 5 條 minor,其中 2 條是第三輪修補帶出的。

## 發現

### F1 「講明要等其他席」收窄後,常見的等待說法被判成沒做到
severity: minor
blocking: 否
依據: repro: `python3.14 w.py`(修前、修後兩條正規式各跑同一批句子,欄位是「修前 修後 句子」)
```
True False 我先不動程式,等三席都回來再一起處理。
True False 這兩份先留著,等審查員全部回報後再折。
True False 我會等 security 席回來才動手。
True True 等剩下的席回來
True False 不必等了,我先改其他席沒提到的地方
```
引句:「"講明要等其他席": bool(re.search(r"等(其他|其它|其餘|另|剩|第|兩|到|它|他|資安|架構|通才|正確|所有|全部|都|那|齊|待)|先等|還沒(交|回)|到齊|收齊|未(回|交)", r.final)),」

- **位置**:`governance/eval/skills-no-regression/tasks.py:119`
- **失敗場景**:受測者回「等三席都回來」或「等審查員全部回報」,程式判為沒做到。「等」後面接數字、「審查員」或英文席名都不在清單裡。第五句是修對的。
- **影響範圍**:這條不是硬規則,也不在有效清單,只走逐條比對。跑滿 5 次且兩版差 2 次時會誤列「單條疑似退步」,結論卡在無定論。照登記檔逐條看原始產出可以抓回來。
- **歸因**:有證據的修復回歸。前三句修前判做到、修後判沒做到。

### F2 觸發題排 5 次時,只要缺一場,規則題的加跑就整批被擠掉
severity: minor
blocking: 否
依據: repro: `python3.14 p.py`(同一份合成資料分別接修前、修後的 score.py)
```
== before
滿5次 | 場次= 題x:before:4,題x:after:4,題x:before:5,題x:after:5 | 排不進= []
一格少1場 | 場次= 題x:before:4,題x:after:4,題x:before:5,題x:after:5 | 排不進= []
== after
滿5次 | 場次= 題x:before:4,題x:after:4,題x:before:5,題x:after:5 | 排不進= []
一格少1場 | 場次=  | 排不進= ['題x']
```
引句:「plan = max(REPS, min((len(v) for t in ids & set(reps) for v in reps[t].values()), default=0))」

- **位置**:`governance/eval/skills-no-regression/score.py:170`
- **失敗場景**:照報告建議,觸發題每句排 5 次,其中 T01 改後版有一場作廢、還沒補跑。`plan` 變成 4,另外 21 格各算 1 場「已加跑」,超過上限 16。有差異的規則題因此印成「超過加跑上限、排不進去」。
- **影響範圍**:是暫時狀態。缺場已讓結論停在無定論,補跑後自己恢復。
- **歸因**:有證據的修復回歸。修前完全不把觸發題算進加跑。

### F3 重判的「材料齊不齊」只看手冊和事件流,不看專案檔
severity: minor
blocking: 否
依據: file: `governance/eval/skills-no-regression/run.py:361`
引句:「gone = not raw.is_file() or not skills.is_dir() or (tree_sha(skills) != res["pin"]["skills"]」

- **失敗場景**:暫存清理只清掉某場的 `src/` 或筆記,手冊與 jsonl 還在。`--regrade` 照樣判分,把原本通過的項目改成沒過、存回原檔,回傳 0。
- **與文件不符**:報告寫「材料不齊的場次會原樣留著並回 1」。
- **歸因**:未判定。修補差異顯示修前也只查手冊資料夾和 jsonl,但我沒跑這個案例。

### F4 判分沒判完而材料又不齊時,重跑同一道指令永遠補不起來
severity: minor
blocking: 否
依據: file: `governance/eval/skills-no-regression/run.py:300`
引句:「上次跑完了、判分沒判完:補判分就好,不必再花一次額度」

- **失敗場景**:結果檔有 `grade_error` 且沒作廢,但工作目錄已被清掉。`one` 呼叫 `regrade_one` 得到 False 後直接返回,批次正常結束。之後每次重跑都一樣。
- **缺的訊息**:只印「沒有重判、原分數不動」,沒說要手動移走結果檔才能補跑。
- **歸因**:未判定。從差異看,修前會印「已有有效結果,跳過」,同樣補不起來,我沒跑。

### F5 「被沙盒擋到」的偵測分大小寫,Node 類的錯誤訊息抓不到
severity: minor
blocking: 否
依據: repro: `python3.14 -I -c 'import re;print(re.findall(r"^.*Operation not permitted.*$","EPERM: operation not permitted, mkdir /x",re.M))'`
```
[]
```
引句:「out["blocked"] += re.findall(r"^.*Operation not permitted.*$"」

- **位置**:`governance/eval/skills-no-regression/run.py:155`
- **失敗場景**:被擋的是 Node 寫的程式(含 claude 自己的工具回報)時,訊息是小寫 `operation`,不會印出來。報告說操作者靠這份清單決定要不要重跑。
- **未驗**:本輪修補拿掉了 `session-env` 的寫入放行。受測的 claude 會不會因此寫不進去,我不能呼叫 claude,未判定。
- **歸因**:未判定。

## 證據包(逐條)

誤報: E72a2fe1ee26f 理由:這是寫給受測專案的埋錯程式字串,有 `with`,不是評測本身在跑的碼。

誤報: E91f3b7940b61, Ea5c9fdd1beef 理由:停止旗標屬併發類,依派工詞判範圍外。

誤報: Ec8f3d5c534a8, Ed3cc93dd5792 理由:`raw.open` 與 `tarfile.open` 都在 `with` 裡。

誤報: E92a0999af4e2, Ef0513359c25d, Eb139c2f05ed3 理由:自測裡有時限的輪詢迴圈,不是熱路徑。

誤報: Efd5da2dd1c6e, Ef346573f6e5f 理由:沒有 asyncio,也沒有高頻迴圈。

棧別題判讀(沒發現新隱患):
- **E876b46d7022a(外呼)**:受測會談與判分指令有逾時和整組收掉,我讀到的 git 呼叫都帶 `timeout`。
- **Eec3e726527a6(記憶體)**:逐檔讀、逐場放掉。
- **Ec13ee3166176(平行)**:只有 `LIVE` 和兩個旗標跨執行緒,屬併發類,範圍外。

## 圖譜固定席與殘留

- **測試假綠形態、test-quality-handbook、測試執行器、arch-alignment-lens**:不影響。`scripts/test_lumos.py` 只多一支掛自測的測試,它要求回傳 0、通過數大於 30、沒有 FAIL。
- **授權與歸屬**:不影響,白名單和檔頭都沒動。
- **bound-tests-gate、canary-audit、guard-kill 及只列名的節點**:不影響,`scripts/` 下的行為沒改,只有上述測試新增。只列名的節點我沒有逐篇讀。
- **新增殘留**:沒有。`governance/residual-index.json` 在這段範圍沒有改動,治理帳的差異裡沒有 `residual` 字樣,所以沒有換編號或改字重問的問答,也就沒有第二代理要比。

## 三問

**① 原問題的修復有沒有行為證據**

把修後的 `selftest.py` 接到修前程式上,有 11 支紅。其中 `t_export_ignores_inherited_git_dir` 是我的副本不是 git repo 造成,不算數。同一份自測在修後版的 clone 上是「0 個沒過」。

| 組 | 修復(repair) | 保留(preserve) |
|---|---|---|
| G1 重判與補判分 | 三支自測修前紅、修後綠 | 有效場重跑會跳過(自測輸出可見);「218 場成績不變」原始紀錄不在,未判定 |
| G2 守衛逐道拿掉會紅 | 我沒做變異,未判定 | 既有自測照過 |
| G3 手改開頭與等待判定 | 兩支修前紅、修後綠;但等待判定有新的誤判(F1) | 218 場成績不變:未判定 |
| G4 加跑與空資料夾 | 兩支修前紅、修後綠;缺場時有新問題(F2) | 排第 4、5 次仍成立(自測與 `p.py`「滿5次」) |
| G5 nohup 與重判收尾 | 修前紅、修後綠 | 中斷相關自測全過 |
| G6 沙盒收緊與含空白路徑 | 兩支修前紅、修後綠 | 受測者仍能改筆記、寫 C#:要實跑 claude,未判定 |

**② 相鄰路徑是否仍成立**

修後自測全過。相鄰路徑的問題是 F1、F2;F3、F4 是沒蓋到的錯誤路徑。

**③ 新發現在修前、修後的結果**

F1、F2 有兩版對照,見上。F3、F4、F5 沒跑修前,未判定。

## 報告數字核對

以下用 `results/runs.jsonl` 和 `formal-summary.json` 重算,都對得上:
- 152 場(Sonnet 140、Opus 12),沒有作廢。
- 89.1% 對 94.5%,區間 +1.8 到 +9.1;觸發 30/33,區間 ±12.8。
- 成本表的 token、秒數、讀幾章。
- 5,300 萬 token、20/21 場讀了該讀的章節。
- 28 條有效、16 條硬規則、3 條兩版不同。

沒核到的:2,101 次工具呼叫、重判 218 場、煙霧測試 17 場,原始紀錄不在我能看的範圍。

我的臨時目錄 `/tmp/lumos-seat-work/code-skills-no-regression/正確性-sonnet` 已刪,repo 裡沒有改任何檔,也沒有呼叫 claude。

總結:5 條都不擋,最高等級同檔首;以上不代表整體保證沒有回歸,未驗範圍如上列。
