severity: major

1. 基準時刻是超大整數時,`math.isfinite` 自己丟 OverflowError,finish 帶著追蹤訊息崩掉
severity: major
blocking: 是
引句:「not isinstance(base.get("ts"), (int, float)) or not math.isfinite(base["ts"])」
file: `scripts/lumos:48559`(對應 r4-repair-code.patch 的 `cmd_deploy_verify` 一段)
歸因:有證據的修復回歸(本輪新加的檢查自己會丟例外。修前同一輸入也會在下一行 `now - base["ts"]` 崩,所以崩潰本身是原有漏查)
1. 來源:https://docs.python.org/3/library/math.html#math.isfinite 。`math.isfinite(x)` 先把引數轉成 float。Python 的 int 沒有上限,轉換超出範圍就丟 OverflowError。
2. 來源:https://docs.python.org/3/library/json.html 。`json.loads` 對整數字面值(不是 `1e999` 那種浮點寫法)會產生任意大的 Python int,只受 4300 位數轉換上限限制。`{"ts": 1<<400 位的整數}` 讀進來是 int,`isinstance(..., (int, float))` 通過。
3. 輸入:基準檔內容是 `{"ts": 1` 後面接 400 個 0 `}`。目前讀取檔案那一段只接 `(OSError, ValueError, UnicodeDecodeError)`,OverflowError 不在裡面,所以不會走「沒有基準,先跑 start」那條路。
4. 這跟本輪修補要處理的是同一類壞檔(手動改壞或寫壞),只是只擋了浮點的 inf 和 nan,沒擋超大整數。
5. 實跑:我在副本的 `t_deploy_observe_two_phase` 測試裡,於 S2 D 之前加一段,把基準檔寫成上述 400 位整數,再跑 `python3.14 scripts/test_lumos.py -k t_deploy_observe_two_phase`。輸出是 `✗ t_deploy_observe_two_phase EXCEPTION: int too large to convert to float`。例外沒有被指令接住,一路傳出 `cmd_deploy_verify`。
6. 沒有重現成指令實際輸出 Traceback 的版本。這份重現是測試執行器看到例外,不是指令的 stdout。我另外單獨跑 `math.isfinite(json.loads('{"ts":1'+'0'*400+'}')['ts'])`,得到 `OverflowError: int too large to convert to float`。
7. 修法方向:把兩個檢查合成一個 try,例如 `try: ok = math.isfinite(float(ts)) except (OverflowError, ValueError): ok = False`。測試迴圈也要補一個超大整數(`10**400`)的案例,現有 S2 D 只有 inf、-inf、nan。另外 `True` 這種 bool 也會通過 `isinstance(..., (int, float))`,但它是有限值,走的是「觀察期已過」,屬原有行為,不另列。

2. 背景執行緒的 `except Exception` 區塊自己再丟例外時,新加的 `except BaseException` 接不到,會乾等到上限
severity: minor
blocking: 否
引句:「except BaseException as e:  # 結束程序那一類:執行緒預設會靜悄悄吞掉、佇列空著,主執行緒會乾等到上限;照樣交回類別名」
file: `scripts/lumos:48166`
歸因:有證據的修復回歸(本輪加 BaseException 想堵的是「佇列空著乾等」,同一個洞在 `except Exception` 區塊內部還開著)
1. 來源:https://docs.python.org/3/reference/compound_stmts.html#the-try-statement 。同一個 try 的各個 except 子句彼此不是外層包內層的關係,在某個 except 區塊裡丟出的新例外,不會被同一個 try 的後面其他 except 接住。
2. 來源:https://docs.python.org/3/library/concurrent.futures.html 。成熟實作 `concurrent.futures` 的 worker 是用 `except BaseException as exc` 包住整個工作,錯誤處理本身(`set_exception`)才是最後一道,這裡等於把最後一道設在兄弟子句而不是外層。
3. 輸入:`urllib.request.OpenerDirector.open` 丟出一個 `__str__` 會丟例外的例外。`str(e)[:200]` 在 `except Exception` 區塊內執行,丟 RuntimeError,不會進下面的 `except BaseException`,執行緒帶著 traceback 死亡,佇列空著。
4. 實跑:把 `_dv_http_get` 從副本原始碼用 `exec` 載入,patch `OpenerDirector.open` 丟自訂 `Bad`(`__str__` 丟 RuntimeError),整段上限 3 秒。輸出 `('fail', None, '逾時(超過 3 秒還沒送完)') 3.0`,同時 stderr 印出 `Exception in thread Thread-1 (work)` 加兩段 traceback。這證明了「被放棄的執行緒事後把例外印到錯誤輸出」和「乾等到上限」兩件事都發生。
5. ⚠ 實際會讓例外的 `__str__` 丟例外的輸入很少見,標準函式庫的例外不會這樣。要成立得是不合常理的例外類別,所以降為 minor。可以用把整個 `work` 本體再包一層 `try/except BaseException`(或把 `except BaseException` 改成外層)修掉。

查了什麼
- 題 1:查 `threading` 的 daemon 執行緒、`queue.SimpleQueue.get(timeout)` 的 0 與負數、`urllib.request` 的 timeout 範圍。來源 https://docs.python.org/3/library/threading.html 、https://docs.python.org/3/library/queue.html 、https://docs.python.org/3/library/urllib.request.html 。這裡用 `max(total, 0)`,0 與負數的情況已處理,`get(timeout=0)` 不會拋錯。沒有發現違背。`http.client` 標頭上限(行長 65536、標頭數 100)超過會丟 `LineTooLong` 或 `HTTPException`,走 `except Exception` 變成失敗加類別名,對得上。
- 題 2:查 `concurrent.futures` worker 對 BaseException 的做法、KeyboardInterrupt 只送主執行緒。來源 https://docs.python.org/3/library/concurrent.futures.html 、https://docs.python.org/3/library/signal.html 。接住 BaseException 轉成失敗結果的做法跟 `concurrent.futures` 一致。KeyboardInterrupt 不會進到非主執行緒,GeneratorExit 在這個函式裡沒有 generator 用到。唯一問題是 finding 2 的子句結構。
- 題 3:查 JSON 的 NaN 與 Infinity。來源 https://docs.python.org/3/library/json.html 、https://www.rfc-editor.org/rfc/rfc8259 。`json.loads` 預設接受 NaN、Infinity、-Infinity,RFC 8259 不允許。時刻欄位的 inf 與 nan 現在擋得住。同檔其他欄位:`_dv_queue_numbers` 的 `num()` 只收 int 且排除 bool,管理介面回 NaN 或 inf 會變 0,不崩;基準檔裡 `base["queues"]` 讀出的數字沒有型別檢查,是否與本輪相關我沒有進一步重現,不交。唯一重現的崩潰是 finding 1(超大整數)。
- 題 4:查「整段時限」的業界做法。來源 https://requests.readthedocs.io/en/latest/user/advanced/#timeouts 、https://www.python-httpx.org/advanced/timeouts/ 、https://curl.se/docs/manpage.html#-m 。requests 與 httpx 的 timeout 也只管單次收發,curl 的 `--max-time` 是整段;背景執行緒加等待的做法已知限制是被放棄的執行緒仍佔用連線與暫存,這裡計劃文件有寫「被放棄的執行緒最多再讀到本文上限就停」,與實作的 `while` 條件 `time.monotonic() <= end` 一致。DNS 解析卡住時 `getaddrinfo` 不受 timeout 管,但執行緒方案對主執行緒仍有效,沒有違背。

清理:我只刪了自己的副本目錄與測試留下的 `gctl-run` 現場。

總結:最高等級 major
