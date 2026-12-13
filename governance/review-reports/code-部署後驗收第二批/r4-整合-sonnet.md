severity: minor

## findings

1. 基準時刻的「有限數字」檢查漏了超大整數
severity: minor
blocking: 否
引句:「or not isinstance(base.get("ts"), (int, float)) or not math.isfinite(base["ts"]):」
file: `scripts/lumos:48558`
歸因:有證據的原有漏查(修前同樣丟 OverflowError,修補沒有造成回歸,只是沒蓋住「基準時刻不合法」這一整類)
1. 輸入:基準檔寫 `{"ts": 1 後面接 400 個 0, ...}`。JSON 會把它讀成 Python 的 int,不是 inf。
2. 走到 `cmd_deploy_verify` 的 `finish` 讀基準那段。`math.isfinite(base["ts"])` 對超過 float 範圍的 int 會丟 OverflowError。結果是指令帶 Traceback 崩掉,不是印「還不能判:沒有基準,先跑 start」並回 3。
3. 修後查證:在副本把 `t_deploy_observe_two_phase` 的 S2 D 迴圈改成 `for bad in (10**400, ...)` 後執行 `python3.14 scripts/test_lumos.py -k t_deploy_observe_two_phase`。輸出 `✗ t_deploy_observe_two_phase EXCEPTION: int too large to convert to float`。
4. 修前查證:舊程式沒有 `isfinite`,走的是 `age = now - base["ts"]`。`python3.14 -c "1.7e9-10**400"` 丟 OverflowError。修前修後都崩,只是崩的行不同。
5. 觸發條件是手改或寫壞基準檔,而基準檔只由本工具寫入,單人用。所以只列 minor。修法:把 `isfinite` 包進 try,或改成 `isinstance(ts, float)` 才檢查 `isfinite`,再另外限制 int 範圍。

2. 說明文字把「執行緒預設會靜悄悄吞掉」講成整類例外的行為
severity: minor
blocking: 否
引句:「背景執行緒連結束程序那一類例外也接住交回(執行緒預設會靜悄悄吞掉它,不接住主執行緒就只能乾等到上限)」
file: `docs/lumos-toolchain-knowledge/Systems/部署後驗收.md:99`
歸因:有證據的修復相關文件(本輪新增的句子)
1. 同樣的句子也在計劃書 `docs/lumos-toolchain-knowledge/Projects/部署後驗收第二批_計劃.md:150`。
2. 只有 `SystemExit` 會被 `threading.excepthook` 靜默忽略。其他 BaseException 子類(例如 `KeyboardInterrupt`)會印到 stderr。
3. 兩種情況下佇列都是空的,所以「主執行緒乾等到上限」成立,程式本身也處理對了。錯的只是「靜悄悄吞掉」這個概括。三個月後的接手人照字面理解,會以為其他類不會在 stderr 留痕。
4. 程式裡 `_dv_http_get` 的 docstring 沒有提到這條 BaseException 路徑。docstring 只寫「例外的以類別名開頭」,不影響行為。

## manifest 判定
- 第 1 條(`scripts/lumos:48138`,資源:`open(` 有沒有 close):誤報。實際位置是 `with urllib.request.build_opener(*handlers).open(req, ...) as resp:`,離開區塊時自動關閉。
- 第 2 條(`scripts/lumos:48156`,併發:共享狀態有沒有鎖):誤報。這個 repo 把併發類題目判為範圍外。實況上也只有 `queue.SimpleQueue`(本身執行緒安全)一個共享物件,沒有裸的全域可變狀態。

## 圖譜鏡頭回答
- `Systems/部署後驗收`(家):摘要行與正文對照程式後,沒有寫錯的地方。兩段流程、讀取函式、`_queue` 別名、基準檢查都跟程式一致。只有上面第 2 點的措辭問題。
- `bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read`、`design-loop` 的 ★INVARIANT★:不影響。這份修補只動 `_dv_http_get` 的例外分支、匯入別名和基準檢查,不碰 code-loop 閘、guard kill、re-inject、還原翻紅釘(這條 INVARIANT 的綁定測試是 `t_slim_uninstall_manifest_parent_cleanup_is_best_effort` 等,與本修補無關)、search 濾網與處置閘。新增的測試 S10 L、S10 M、S2 D 都是真跑的行為斷言。
- `pitfalls-code-loop`(★RISK★):不影響。
- 其餘「超出上限只列名」的節點:此輪沒有可判的依據,未逐條讀。
- 殘留題:我用 `git diff 44174e38..11ae6394 --stat -- governance/residual-index.json` 核過,輸出是空的,沒有改動。這次沒有新增殘留,沒有問答換編號或改字重問的情形。

## 三問回答
1. 修復效果的行為證據:
   - S10 M:我在副本跑 `-k t_deploy_observe_http`,18 項全過。`SystemExit` 在 1 秒內回「失敗」加 `SystemExit`,不說逾時。
   - S10 L:慢 1.5 秒、上限 4 秒時收到 ok。
   - S2 D(inf、-inf、nan):測試通過。
   - 修前版本沒有逐項重跑,這幾項都標未判定。作者的修前紅記錄在 `r3-mutation.txt`,我沒有拿它當證據。
2. 修補處的正常、錯誤與相鄰路徑:
   - 正常路徑(一般例外、`TimeoutError`、`URLError` 包逾時、連線被拒、404、204、轉址、代理、本文過大)都還成立,S10 A 到 K 全綠。
   - 相鄰路徑只有一處破口:基準 `ts` 是超大整數時,`isfinite` 丟 OverflowError(finding 1)。
   - 次要觀察:`ts=True` 因為 bool 是 int 而會通過檢查,這是原有行為。
3. 新發現的同一案例在修前、修後各是什麼結果:finding 1 修前修後都丟 OverflowError。finding 2 是文件措辭,修前沒有這句話。

## 知識同步(鏡頭 4)
- ①:grep 整個 repo 找「有佇列的目標才跑 finish」「只管本文」類說法,程式、鉤子、技能速查、子指令說明、`scripts/lumos:97874` 的說明都已改成「佇列或觀測項」。
  - 第一批計劃 `docs/lumos-toolchain-knowledge/Projects/部署後驗收_計劃.md` 的第 34 行(「沒有宣告佇列的目標只要 start」)和第 86 行(「不需要觀察…對這種目標跑 finish 也照 start 一次判完」)仍是舊語,對有觀測項的目標已不成立。檔案第 21 行有一條「以第二批為準」的橫幅蓋住,所以只算 minor,沒有獨立引句,不當 finding。
- ②:守檔筆記的摘要與正文逐句對照,沒有寫錯的地方,只有上面第 2 點的措辭問題。
- ③:修補後的訊息「說明以例外類別名開頭、不含逾時」與程式一致,`SystemExit` 回的是裸類別名。S10 條款、預期值表 L、M、〈共用讀取函式〉、守檔筆記四處互相一致。
- ④:第一批既有測試與鉤子文字:鉤子 `deploy-verify-hook.py:1646,1652,1664` 已更新,沒有找到還在描述舊行為的測試。

總結:最高等級 minor
