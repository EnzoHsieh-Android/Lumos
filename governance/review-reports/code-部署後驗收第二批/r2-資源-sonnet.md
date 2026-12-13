severity: minor

## 發現

1. 逾時剛好收尾時,主執行緒可能丟掉讀取執行緒剛交回的結果
severity: minor
blocking: 否
引句:「    if th.is_alive():」
file: `scripts/lumos:48166`
歸因:有證據的原有漏查。修前 8a7e496 與修後 b520d6d 這段都沒動,下面兩版跑出同一個結果。
1. 輸入:`_dv_http_get` 的整段上限(`th.join(total)`)到點,同一刻讀取執行緒也剛好寫完結果並結束。
2. 走到哪一行:主執行緒在 `if box:` 看到是空的,執行緒接著 `box.append(...)` 並結束,然後 `th.is_alive()` 回 False。函式回 `("fail", None, "讀取執行緒沒有交回結果")`。
3. 壞在哪:實際上有結果,可能是成功的 200,也可能是剛歸成「逾時」的底層逾時。成功的 200 會被誤判成驗不了,結束碼 2。逾時則變成另一句說法,跟 S10 K 想鎖的「誰先到都說逾時」不一致。
4. 這輪修補讓這個時機更容易撞上:底層連線逾時的秒數跟整段上限相同,兩邊都在差不多同一時刻到點。
5. 修法是 `is_alive()` 回 False 之後再看一次 `box`。
6. 兩版查證:我在副本把 `Thread.join` 換成立刻返回、`Thread.is_alive` 換成「先等執行緒跑完再回 False」,模擬「執行緒在兩次檢查之間完成」。對一台正常回 200 的本機伺服器呼叫 `_dv_http_get(url, {}, 5, 4096, False)`,修前與修後都回 `('fail', None, '讀取執行緒沒有交回結果')`。
7. ⚠ 這是注入模擬,不是自然撞上的重現。窗口只有微秒級,真實發生機率無法量。

## 修復與保留(分開報)

- **修復,有行為證據**
  - 底層逾時說「逾時」:我讀了 `except` 分支的程式,`TimeoutError` 與包著 `TimeoutError` 的 `URLError` 都歸成逾時,連線被拒仍用例外類別名。我另外跑了 `-k t_deploy_observe_combined`,10 項全綠。
  - `v.isascii()`:`_DV_PROM_ENDPOINT` 帶 `re.IGNORECASE`,我實跑確認長 s、無點 i 的網址原本都會比對通過,`isascii()` 為 False 才擋得下來。
  - 兩支時限測試(S9 H、S9 I)在修後綠燈。
- **保留(沒有退步)**:`spawn` 的 `except BaseException` 路徑,我用 SIGALRM 送出 `SystemExit` 實測。`sh` 子程序與它背景起的 `sleep` 都已經死掉。
- **未判定**:25 處改壞統計在 r1-mutation.txt,我沒有重跑。
- **修前版本的行為差異**:我沒有跑整支測試對照修前。上面只有 finding 1 做過兩版對照。

## manifest 判定

- 第 1 條(`open(`,資源,48138 行):誤報。該行是 `build_opener(...).open(req)`,包在 `with ... as resp` 裡,正常離開與提早 `return` 都會關閉。HTTPError 分支有 `e.close()`。
- 第 2 條(`threading.`,併發,48156 行):誤報,依規定併發類在這個 repo 算範圍外。共享的 `box` 只有背景執行緒寫、主執行緒在 `join` 之後才讀。但它旁邊的 `is_alive` 竟態是真的,已列為 finding 1。

## 圖譜鏡頭

- 部署後驗收.md:本次 diff 只改了 WHY 行的文字與說明字樣,沒有動到宣稱的行為。其中有兩條外部 FACT,diff 沒有碰,我也沒有重驗。
- bound-tests-gate、guard-kill、lumos-cli-lifecycle、測試假綠形態、lumos-cli-read、design-loop 這幾篇的 ★INVARIANT★:diff 只動 deploy-verify 相關函式與其測試,沒有碰這些合約綁定的路徑。我判定不破壞。
- 測試假綠形態那條要求「修 bug 的還原翻紅釘要有前置斷言證明現場成立」。S9 H 用 `seen` 長度加數值範圍,S10 K 逐個例外型別斷言,結構符合。
- pitfalls-code-loop 的 ★RISK★ 與其餘「超出上限只列名」的節點:我判定沒有牽連。
- 殘留那題:`git diff 44174e3..b520d6d --stat -- governance/residual-index.json` 輸出為空,這條分支沒有改它。沒有新增殘留,也沒有換編號或改字重問的問答。

## 特定鏡頭

1. **八項全卡會不會超過 90 秒**:不會。
   - `az` 的逾時是 `min(20, left)`,每次開呼叫前要求 `left >= 5`,逾時整組 SIGKILL。
   - 我把總時限縮成 14 秒、`az` 換成睡 60 秒的假程式,連呼叫 8 次:第 1 次在 14.0 秒逾時,其餘 7 次都回 short,總共 14.0 秒。
   - HTTP 讀取同樣取 `min(10, left)`。理論上的超出量只有 `_dv_reap` 的 2 秒等待,另加 `close()` 時 port-forward 的 2 秒等待。
   - 設計上的取捨:剩 5 到 10 秒時開的 `az` 呼叫,冷啟動可能不夠,會誤判逾時而結束碼 2。這是 5 秒餘額下限的取捨,算規格內。
2. **兩支時限測試**:量的東西對。
   - S9 H 紀錄傳給 `_dv_http_get` 的 `total`,斷言 `5 <= total <= 7.01`。把 `min(...)` 改回固定 10 就會紅。
   - S9 I 斷言整案 `took < 15`。拿掉 `min(_DV_CALL_TIMEOUT, self.left())` 後 `az` 會等滿 20 秒,案例時間超過 15 秒就紅。
   - 忙碌機器上有兩個不穩的來源:
     - H 要求送出查詢前 `left >= 5`,場地準備或查詢前耗掉超過 2 秒就會回 NO_TIME,測試誤紅。
     - I 的 `took` 把場地建立與 start 算進去,15 秒預算只留約 8 秒給它們。
   - 本機單跑 `t_deploy_observe_combined` 是 10 項全綠,測試全程 29.7 秒。
3. **誰先寫結果、會不會兩種說法**:會,見 finding 1。除了那個窗口,「底層逾時」與「整段上限」兩條路徑現在都產生同一句「逾時(超過 N 秒還沒送完)」。放棄的執行緒之後只會 `append` 進函式內的區域 `box` 然後結束,不會寫檔、不會印輸出,最壞存活到 `total` 加一次 socket 逾時(約兩倍 `total`)。
4. **Ctrl-C 與 SIGTERM**:收得掉。
   - 我實測 `spawn` 在 `communicate` 中途被 SIGALRM 觸發 `SystemExit`:`sh` 與它的子 `sleep` 都已死亡。
   - HTTP 讀取中途的中斷會從 `th.join` 往外傳,`step_observe` 的 `except Exception` 接不到 `KeyboardInterrupt` 與 `SystemExit`,走到 `finally: run.close()`,會收掉 port-forward 的程序群組。
   - 唯一沒收到的是 `Popen` 回傳到 `self.forwards[key] = ...` 之間的微秒窗口,以及 `_dv_reap` 內 `killpg` 之前再被打斷的窗口。我沒有為它們另標 finding。
5. **S1 換清單重跑後的污染**:我沒有看到污染。
   - 壞案每輪 `set_checklist` 加 `lab.clear()`,而且都在 start 驗格式時就退出,不寫基準。
   - 好案的 start 每次都重寫基準。斷言 `rc == 3 and "格式錯" not in out`,不依賴上一案留下的狀態。
   - 清單是每個子程序重新讀的,沒有進程內快取。

總結:最高等級 minor
