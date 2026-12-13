severity: major

先講結論。本輪修補處本身(BaseException 那層、`_queue` 別名)我走過邊界值,行為成立。但新加的「基準時刻要是有限數字」檢查有一個沒蓋到的輸入:超出浮點範圍的大整數,它會丟例外,而且是檢查本身丟的。

1. 基準時刻是超大整數時,`math.isfinite` 自己丟 OverflowError,finish 帶著追蹤退出
severity: major
blocking: 是
引句:「if not isinstance(base, dict) or not isinstance(base.get("ts"), (int, float)) or not math.isfinite(base["ts"]):」
file: `scripts/lumos:48556`
歸因:有證據的原有漏查(修前同一輸入也丟 OverflowError,只是丟的位置不同);這次修補想補這個洞但沒補完整,是「修補不完整」,不是新回歸。
1. 輸入:基準檔寫 `{"ts": 1` 後面接 400 個 0(整數,不是 1e400)。`json.loads` 把它讀成 Python `int`,`isinstance(..., (int, float))` 通過,接著 `math.isfinite(10**400)` 要先轉成 float,丟 `OverflowError: int too large to convert to float`。
2. 這一行沒有 try 包著,`cmd_deploy_verify` 整個炸掉。計劃書寫明清單檢查「不准丟例外」,基準檔壞掉應該落到「沒有基準,先跑 start」(結束碼 3)。
3. 修後查證:在副本 `/tmp/lumos-seat-work/code-部署後驗收第二批/邊界-sonnet/repo` 把 S2 D 的壞值清單加上 `10**400`,跑 `python3.14 scripts/test_lumos.py -k t_deploy_observe_two_phase`。結果是 `✗ t_deploy_observe_two_phase EXCEPTION: int too large to convert to float`,而 inf、-inf、nan 三項都綠。
4. 修前查證:修前版本沒有 isfinite,改成下一行 `age = now - base["ts"]`。`python3.14 -c "1.7e9-10**400"` 同樣丟 OverflowError,所以不是這次修補造成的。
5. 最小修法:把判斷改成 `type(ts) in (int, float)` 後用 `try: math.isfinite(ts) except OverflowError`。或先 `float(ts)` 包 try,例外就當沒有基準。
6. 補測試:現在的 S2 D 只有 inf、-inf、nan,打不到大整數。

2. 其他基準時刻值(布林、0、負數、1e308、未來時刻)走到的結果,不算 finding
- `True` 當 1 算、`-5`、`0` 都落在「基準過期或中間又部署,重跑 start」(結束碼 3),不炸。
- `1e308` 是有限值,落到「觀察時間未到」,但會印出一個 300 多位的「還要等 N 秒」。結束碼 3 正確,訊息醜。
- 這是舊行為,沒有具體風險,不標。

manifest 判定
- 第 1 條(資源,`scripts/lumos:48138` 的 `open(`):誤報。那是 `urllib.request.build_opener(...).open(req)`,有 `with ... as resp` 包著,離開區塊就關。
- 第 2 條(併發,`scripts/lumos:48156` 的 `threading.`):這個 repo 判範圍外,標誤報。佇列是 `SimpleQueue`,沒有共享可變狀態。

圖譜鏡頭回答
- `Systems/部署後驗收.md`(家):改動正是它的範圍。外部事實那兩條 FACT(子代理 session_id、收工鉤子的 systemMessage)跟 `_dv_http_get`、基準檢查無關,不影響。
- `bound-tests-gate`、`guard-kill`、`lumos-cli-lifecycle`、`測試假綠形態`、`lumos-cli-read`、`design-loop` 的 INVARIANT:改動只在 `_dv_http_get`、`cmd_deploy_verify` 的基準讀取,以及 `t_deploy_observe_*` 測試。沒碰這些合約的程式(bound-tests、guard kill、re-inject、search 預設排除 superseded、處置閘),不影響。`測試假綠形態`的「還原翻紅釘要配前置斷言」見下面第 4 項,S10 L/M 做到了。
- `pitfalls-code-loop`(RISK):沒改 pitfalls 計算,不影響。
- 其餘「超出上限只列名」的節點:這份 diff 沒有碰它們的檔案,我判不影響。這批沒有逐篇讀,判斷只依據 diff 檔案範圍。
- 殘留那題:`git diff 44174e38..11ae6394 --stat -- governance/residual-index.json` 輸出為空,這段範圍沒改它。

三問回答
- ①原問題的修復效果:
  - 結束程序類例外:我把 `OpenerDirector.open` 換成丟 `SystemExit`,呼叫 `_dv_http_get`,在 total=0.05 時回 `('fail', None, 'SystemExit')`,0.016 秒內。換成丟 `KeyboardInterrupt` 也回 `('fail', None, 'KeyboardInterrupt')`。
  - 基準時刻 inf、-inf、nan 當沒有基準:S2 D 實跑三項綠。
  - 唯一沒涵蓋的是大整數,見第 1 條。
- ②修補處的相鄰路徑:
  - `except Exception` 在 `except BaseException` 之前,所以 HTTPError、逾時分支沒被搶走。
  - `_queue` 別名跟 `_dv_mgmt_get` 的參數 `queue` 不再同名,沒有遮蔽問題。
  - total 給 0、-1、1e-9 時,主執行緒的 `box.get(timeout=max(total,0))` 幾乎立刻回「逾時」。這時背景執行緒就算丟 SystemExit 也會被報成逾時而不是類別名。這在 total≤0 本來就是逾時語意,不是缺陷。
  - total 給 1e18、inf 時,`queue.get` 丟 `OverflowError: timestamp out of range`;nan 丟 `ValueError`。呼叫端取的是 10 秒上限與總時限剩餘的較小值,到不了這些值,我沒找到實際路徑,不標。
- ③新發現同一案例的修前、修後:大整數基準時刻,修前 `now - ts` 丟 OverflowError,修後 `math.isfinite` 丟 OverflowError。結果相同,只是位置往前移了兩行。

S10 界線距離(鏡頭 4③)
- S10 L:對方 1.5 秒才回、整段上限 4 秒、斷言 `1.4 <= took < 3`。上限離實際值有 2.5 秒餘裕,不太會被機器忙碌誤紅。把等待改短到 1 秒以下會讓 `took` 小於 1.4 而翻紅。下界 1.4 與實際睡眠 1.5 只差 0.1,但睡眠只會更久,不會更短,所以安全。
- S10 M:SystemExit 在 total=3 時斷言 `took < 1`。拿掉 BaseException 那層,主執行緒會乾等到 3 秒才說逾時,斷言會翻紅。界線離實際值(約 0.02 秒)和對照(3 秒)都夠遠。
- 這兩條我沒有實際改壞後重跑。上面兩個結論來自讀程式與讀斷言,不是翻紅實測。

總結:最高等級 major
