severity: clean

本輪沒有找到要擋的問題,只有幾處低風險觀察,都不構成 finding。

## manifest 判定
1. `scripts/lumos:48138`,資源類,問檔案 handle 有沒有 with/close。判為誤報。
   - 這一行是 `urllib.request.build_opener(...).open(req, ...)`,不是檔案 `open()`。
   - 它包在 `with ... as resp`,而且 HTTPError 路徑有 `e.close()`。
2. `scripts/lumos:48156`,併發類,問共享狀態有沒有鎖。判為誤報,也屬範圍外。
   - `threading.Thread(...)` 開的背景讀取執行緒只靠 `queue.SimpleQueue` 傳結果。
   - 它沒有其他共享可變狀態,也沒有 global。

## 圖譜鏡頭
- 我核對了 `git diff 44174e38..2d8ecdf2 --stat -- governance/residual-index.json`,輸出為空,所以這次沒有新增殘留。
- 家節點 `Systems/部署後驗收.md`:
  - 程式現況跟它的摘要一致:自成程序群組、逾時收整組、port-forward 在 `finally` 收掉、讀取函式「從佇列等結果、最多等整段秒數」。
  - 兩條外部 FACT 是鉤子行為,這批改的程式沒碰。
- `bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read`、`design-loop` 這幾條 INVARIANT 都在不同的函式與指令上,diff 沒碰它們宣稱的行為。
- `pitfalls-code-loop` 的 `★RISK★` 是風險分級用的,這批沒改它的判級邏輯。
- 其餘「超出上限只列名」的節點,diff 沒有碰到它們的程式路徑。

## 三問(修補的正常、錯誤、相鄰路徑)
1. **原問題的修復效果**
   - 修前:`join` 之後只看 `box`,再看 `is_alive`。結果在兩次檢查之間交回時會被丟掉,回「讀取執行緒沒有交回結果」。
   - 修後:`box.get(timeout=total)` 一次等到點。
   - 我把它改壞成 `box.get_nowait()` 在副本裡跑 `-k t_deploy_observe_http_total_deadline`,S10 C、D、E、F、H、K、L、I、J 都翻紅(出現 `逾時` 的錯誤分類)。S10 正常路徑對這個改壞有鎖定力。
   - 不帶改壞的原版,同一組 17 項全綠。
2. **修補處的正常、錯誤、相鄰呼叫路徑**
   - 成功、非 200、`HTTPError`、`TimeoutError`/URLError 包逾時、其他例外,都改成 `box.put`,每條路徑只放一筆。
   - 逾時走 `queue.Empty`,說明字串跟 worker 內的逾時說明一致。
   - `_dv_wait_left` 三處呼叫都換了(AI 觀測項、Prometheus、觀察時間未到),我 grep 不到殘留的 `int(...+0.999)`。
   - 修前 `int(0.0005+0.999)` 得 0,所以 S2 C(`+59.9995`)在修前會印「還要等 0 秒」,修後印 1。這個測試用固定時鐘,不是用真實時間量,所以不會因機器忙而不穩。
3. **新發現的同一案例在修前、修後**
   - 本輪沒有新發現。

## 本案特定鏡頭
- **①8 項全慢會不會超過 90 秒。**
  - 單項上限:az 與 kubectl 取 `min(20, left)`,HTTP 取 `min(10, max(left,0.1))`,port-forward 等待取 `min(10, left)`。
  - 每次開新呼叫前都先查 `left() >= 5`。剩 5 秒時,HTTP 與 port-forward 的上限也只剩 5 秒。
  - 所以呼叫本身不會超過 90 秒。收尾另加 `_dv_reap` 最多約 2 秒,以及 `close()` 對每個 port-forward 最多等 2 秒,總共仍在 Bash 預設 120 秒之內。
  - 慢機器上排後面的觀測項會得到「時間不夠」(結果碼 2)。這是計劃書承諾的行為,不是漏洞。
- **②被放棄的執行緒與佇列。**
  - 每次呼叫都新建一個局部的 `SimpleQueue`,晚到的那一筆只會放進這個已被放棄的佇列,沒有任何人讀得到。
  - 執行緒與佇列在 worker 跑完後一起被回收,不會累積在別的呼叫上。
  - worker 的 socket 逾時與 `end` 時限會讓它在 `total` 內結束。
  - 唯一例外是對方連標頭都一個位元組一個位元組慢慢吐:worker 會活到 `http.client` 的標頭上限為止,但它是 daemon 執行緒,程序結束時直接丟掉。這是修前就有的行為,也不會影響別的呼叫。
  - S10 L 的「結果晚到」模擬不太對題。
    - 新程式碼不再呼叫 `join` 與 `is_alive`,所以那兩個被替換的方法在新程式裡根本沒被碰到,S10 L 實際上只是把正常路徑再跑一次。
    - 它仍能擋住有人把舊的 `join` 加 `is_alive` 寫法改回去,因為舊寫法在這個模擬下會回「沒有交回結果」。
    - 就風險來看是措辭與模擬意圖不符,不是會讓壞行為通過的洞,所以只列為觀察。
  - 它對同一程序其他測試的影響:替換只在 `get(...)` 呼叫期間存在,`finally` 會換回(見⑤),替換期間該程序沒有別處在 `join` 執行緒。
- **③新加測試在忙碌機器上會不會不穩。**
  - S2 C 用固定時鐘,穩定。
  - S6 ⑯⑰⑱ 是替身 `az` 回固定的錯誤字串,穩定。
  - S7 權杖失敗只拿一次也走替身,穩定。
  - S10 L 的伺服器是正常回應,穩定。
  - 這批裡真正靠時間的是修補前就有的 S10 A、B、G(例如 2 秒上限對 3 秒內回來),餘裕約 1 秒,在極忙的機器上有小機率誤紅。
  - 這些不是本輪新增的,所以不列 finding。
- **④Ctrl-C 與 SIGTERM。**
  - `_situation_rule_handlers_install(on_term)` 把 SIGINT 轉成 `KeyboardInterrupt`,SIGTERM 與 SIGHUP 轉成 `SystemExit(143)`。主程式 `box.get`、`communicate` 與 `forward` 的 `select` 迴圈都會被它打斷。
  - `spawn` 的 `except BaseException` 會呼叫 `_dv_reap` 再重新拋出,連同子程序群組一起收掉。
  - port-forward 一開出來就登記進 `self.forwards`,外層 `finally` 的 `run.close()` 會 `killpg`。
  - 兩個很窄的空窗我沒當 finding:Popen 回傳到登記或進入 `try` 之間的訊號,以及 `close()` 進行到一半時的第二個訊號。前者只有幾條位元組碼,後者要使用者在毫秒內連按兩次 Ctrl-C。
- **⑤S10 L 換掉的方法有沒有換回。**
  - `threading.Thread.join, threading.Thread.is_alive = join0, alive0` 放在 `finally`,例外時也會執行。
  - 兩個原件都在進入 `try` 之前存好,換回是成對賦值,不會只換回一半。

總結:最高等級 clean
