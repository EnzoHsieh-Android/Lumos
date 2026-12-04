# code-選擇點變異平行 代碼審 r3 收貨紀錄(high 上限輪)

preflight-4: ran

## 收貨(2026-12-03)

九席全部交回後才一次存檔:正確性 2、邊界 0、資源 0、通才 0、架構對齊 2、測試合約 2、測試合約二 4、規格符合 1、資安 1,共 12 條;major 3 條(測試合約 T1、測試合約二 G1、G2)。

- 通才席檔首等級寫成粗體,`report-normalize --write` 純格式搬移(等級不變)。
- 資源席零發現卻沒附任何引句,quote-check 抽不到;退回該席自補一句引句後重交,存的是重交全文。
- 測試合約二席留下一個測試紅時保留的現場目錄(系統暫存區 gctl-run-*),編排者確認 lsof 無程序後以字面絕對路徑刪除。

審材:`r3-snapshot.patch`(cd87c1188 → 3b10b4558,4559 行);分包 `r3-pack-code.patch`(-U3,1396)、`r3-pack-test1/2.patch`(1038/1086)、`r3-pack-notes.patch`(670);修補差異 `r3-repair.patch`(1684)按檔切成 notes/code/test1/test2。規格符合與資安讀整份(超 1800,照實記)。

## 編號對照(撞號改記)

| 席 | 報告編號 | 帳上編號 |
|---|---|---|
| 正確性 | C1、C2 | K1、K2 |
| 架構對齊 | A1、A2 | B1、B2 |
| 測試合約 | T1、T2 | T1、T2 |
| 測試合約二 | G1–G4 | U1–U4 |
| 規格符合 | X1 | X1 |
| 資安 | S1 | S1 |

## 機械重現

| 條目 | quote-check | 重現 | 結果 |
|---|---|---|---|
| T1 | 全錨定 | 席位把 cgroup 逐層取小改成「第一個讀到就算」,`-k choice_kill_shares_cap` 33 passed | HIT(席位重現) |
| U1 | 全錨定 | 席位讓訊號處理器不裝,`-k abnormal_after_interrupt` EXIT=130、KeyboardInterrupt traceback,無紅斷言 | HIT(席位重現) |
| U2 | 全錨定 | 席位把 `fh.seek(off)` 改 `fh.seek(0)`,`-k parallel_unrun_count` 2 passed | HIT(席位重現) |
| K1 | 全錨定 | `PYTHON_CPU_COUNT=+4` Python 認為 4,regex `[0-9]+` 不收 | HIT(席位重現) |
| K2、X1 | 全錨定 | 兩版 `_choice_shard_env` 實跑:RUN 不在、PARENT 不是父程序 → 修前 ok=True、修後 ok=False 走單份 | HIT(兩席獨立) |
| S1 | 全錨定 | 席位探針:RUN 在、PARENT 不是父程序 → nested ok True、監看立即 gone、結果檔指向真子程序那份 | HIT(席位重現) |

## 修補因果(regression)

- K1:r2 修補把「有設就印」改成只收 `[0-9]+`,`+4` 修前印、修後不印,有證據的修補回歸(只影響提示行)。
- X1(與 K2 同一窗口):兩版同案例實跑修前 ok=True 自停、修後 ok=False 走單份,有證據的修補造成的行為改變。
- 其餘(T1、T2、U1–U4、B1、B2、S1):原有漏查或修補新補的測試本身沒抓到退化,修前沒有對應行為,不列回歸。
→ regression-set K1,X1。

## 根因分組與處置(本輪有 major,minor 一律折;12 條全折)

| 組 | 條目 | 折法 |
|---|---|---|
| 測試抓不住改壞(連三輪) | T1(major)、U2(major)、T2、U3、U4 | **每個比較的兩側都有案例**:cgroup 加「父層比自己小」;沒跑數的舊帳放命中這份行的舊判定;同批含布林的批次案例;gate 篩選案例;S10 等待改事件不靠睡眠 |
| 自送訊號會打斷測試程序(連三輪) | U1(major) | **所有對測試程序自己送任何訊號(SIGTERM、SIGINT、SIGHUP…)的測試一律搬進子程序**,不再判「哪種訊號安全」;r2 判 S34「只丟 KeyboardInterrupt 安全」被實測推翻(KeyboardInterrupt 一樣打斷整支測試程序) |
| 子程序模式成立條件 | S1、K2、X1 | 開測試程序時從環境去掉 LUMOS_CHOICE_SHARD* 五個變數(巢狀呼叫不再繼承);殘留窗口(RUN 不在、主程序已死)寫進〈範圍〉5 情況表與〈天花板〉,行為照現在(印原因、走單份;主程序已 os._exit 時轉印管線斷、第一個 print 就結束) |
| 提示 | K1 | `PYTHON_CPU_COUNT` 照 Python 的認法判(去空白後 `+?[0-9]+` 且 ≥1) |
| 同一件事兩份 | B1、B2 | 子程序隔離輔助改用既有 `_ppc_sigint_default`;`_lint_wt_end` 加 `handler=False`、`_choice_shard_hold_lint_reg` 收尾改呼叫它 |

## 先查世界

PRIOR-ART:測試抓不住改壞——MC/DC 要求每個條件單獨證明能影響結果,邊界值分析要求比較兩側都取點(https://en.wikipedia.org/wiki/Modified_condition/decision_coverage 、https://en.wikipedia.org/wiki/Boundary-value_analysis )。PIT 的 conditionals boundary 預設開(https://pitest.org/quickstart/mutators )。採。
方向:對 — 連三輪的形狀都是「補的案例只覆蓋點名那一側」;這輪改成每個比較兩側都要有案例,符合上面的獨立條件與邊界要求。
PRIOR-ART:測試對自己送訊號——pytest-forked/pytest-isolate 一律把測試放進子程序,不分訊號種類(https://pypi.org/project/pytest-forked/ 、https://github.com/gilfree/pytest-isolate );Python 文件:SIGINT 預設處理器丟 KeyboardInterrupt,未接住會結束程式(https://docs.python.org/3/library/signal.html#signal.default_int_handler )。採:一律隔離。
方向:要換 — r2 用「哪種訊號會殺程序」逐一判斷,被 SIGINT 打穿;改成整類拿掉:凡是對自己送訊號就隔離,不再字面判斷(上面兩個來源)。
PRIOR-ART:子程序繼承環境——subprocess 文件:不給 env 時子程序繼承父程序全部環境(https://docs.python.org/3/library/subprocess.html#subprocess.Popen );巢狀呼叫要自己清掉內部協調用的變數。採。
