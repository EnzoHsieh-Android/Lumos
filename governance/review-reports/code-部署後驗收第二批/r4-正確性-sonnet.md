severity: minor

我沒找到 major 以上的問題。本輪改的四處,正常路徑與相鄰路徑都成立,只有一條 minor。

## Findings

1. 基準時刻的有限檢查漏了「超大整數」,`math.isfinite` 會丟 OverflowError
severity: minor
blocking: 否
引句:「or not isinstance(base.get("ts"), (int, float)) or not math.isfinite(base["ts"]):」
file: `scripts/lumos:48558`
歸因:有證據的原有漏查(同一類壞基準,修補補了 inf 與 nan,沒補超大整數)
1. 輸入:基準檔的 `ts` 寫成 400 位的十進位整數(例如 `10**400`、`-10**400`)。JSON 會把它解析成 Python 的 int,通過 `isinstance(.., (int, float))`。
2. 走到第 48558 行的 `math.isfinite(10**400)`,丟出 `OverflowError: int too large to convert to float`。這條例外沒人接,finish 以 traceback 結束。計劃〈結果怎麼合〉說的是要印「沒有基準,先跑 start」並回 3。
3. 修後查證:把 S2 D 的迴圈改成多測 `10**400` 和 `-10**400`,跑 `python3.14 scripts/test_lumos.py -k t_deploy_observe_two_phase`。inf、-inf、nan 都過,第一個超大整數出現 `EXCEPTION: int too large to convert to float`。
4. 修前查證:換回 2d8ecdf 的 `scripts/lumos`,同一支測試在 inf 就紅(`cannot convert float infinity to integer`),超大整數同樣會在 `age = now - base["ts"]` 丟 OverflowError。所以這不是修補造成的回歸,是同一類問題沒收乾淨。
5. 降成 minor 的理由:要有人手寫 400 位整數才會觸發(單人用的工具),而且錯誤訊息是 traceback,沒有讓指令誤通過。
6. 建議:改成 `isinstance(ts, float) and not math.isfinite(ts)`,或用 `try: math.isfinite(ts) except OverflowError`;`True` 這類 bool 照舊走過期分支。

## manifest 判定
- 48138 行的 `open(`:誤報。它是 `build_opener(..).open(req)`,放在 `with` 裡。轉址與非 200 的 `HTTPError` 路徑有呼叫 `e.close()`,我也試過 `fp=None` 時 `close()` 不會丟例外。
- 48156 行的 `threading.`:誤報。這是併發類題目,本 repo 判範圍外。這條執行緒只透過 `SimpleQueue` 交結果,沒有共享的可變狀態。

## 圖譜鏡頭
- 我核對過 `governance/residual-index.json` 在 44174e3..11ae639 之間沒有改動(`--stat` 輸出 0 行),所以「這次新增的殘留」那一題不適用。
- 這份 diff 沒有破壞固定席節點宣稱的行為或合約,摘要如下。
  - `Systems/部署後驗收.md`(家):只補了「讀管理介面」那一行的半句,程式行為與筆記一致。
  - `bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read`、`design-loop` 這幾個 INVARIANT 節點:diff 只動 `_dv_http_get` 的例外處理與 `cmd_deploy_verify` 的基準檢查,沒碰 code-loop、guard、reinject、search 這些路徑。
  - `pitfalls-code-loop`(RISK):不影響,diff 沒動 pitfalls 計算。
  - 其餘「超出上限,只列名」的節點:diff 沒有碰到它們的程式範圍。

## 三問
1. 原問題的修復效果,行為證據如下。
   - 我在副本把 `except BaseException` 改成 `except ZeroDivisionError` 重跑,S10 M 變紅,`took=3.0` 回 `逾時(超過 3 秒還沒送完)`,其餘 17 條綠。這證明 M 抓得到「接住結束程序類例外」這個修補。
   - S10 L(對方 1.5 秒才回、上限 4 秒)在修後實跑通過。
   - S2 D 對 inf、-inf、nan 修後全綠,修前 inf 就紅。
2. 修補處的正常、錯誤與相鄰路徑仍成立。
   - `except Exception` 排在 `except BaseException` 前面,所以一般例外仍交回「類別名:訊息」,底層逾時仍說逾時,`HTTPError` 仍回 `status`。
   - 結束程序類例外只會從背景執行緒出來。信號轉成的例外只在主執行緒觸發,而主執行緒不被 `box.get` 吞掉,所以不會吞掉該往外傳的中斷。
   - `_queue` 別名在 `_dv_http_get` 內自洽;檔內另一處 `import queue as _queue` 在 85035 行,是另一個函式的區域匯入,沒有衝突。
   - 第一批管理介面 `-k mgmt` 9 條全綠,404、非 200、逾時、過大、壞 JSON 的翻譯沒變。
   - 一個沒有證據的邊角:`except Exception` 的處理區塊裡若 `str(e)` 本身丟例外,兄弟的 `except BaseException` 接不到,結果會變成佇列空著等到上限。我想不出實際會觸發的輸入,所以不立 finding。
3. 同一案例的修前與修後:基準時刻 inf 修前是例外(`cannot convert float infinity to integer`),修後印「沒有基準」回 3。超大整數修前和修後都是 OverflowError(見 finding 1)。

## 計劃書與程式的一致性
S10 條款與預期值表 L、M 兩列,以及〈共用讀取函式〉的新句子,和程式行為相符。M 的「說明以例外類別名開頭」對應 `box.put(("fail", None, type(e).__name__))`。我沒有發現文件與程式矛盾。

清理:副本、`gctl-run-*` 暫存現場和我建的 seat 層目錄都已用字面路徑刪除。

總結:最高等級 minor
