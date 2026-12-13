severity: clean

我替極端輸入把修補處走了一遍,沒有發現會擋下的問題,也沒有 minor。修補範圍是 `scripts/hooks/claude/deploy-verify-hook.py` 在 b5415eed 的版本。我把它放到臨時目錄 `/tmp/lumos-seat-work/code-部署後驗收第三批/邊界-sonnet/dv.py` 實跑,腳本是同目錄的 `t.py` 和 `t2.py`。

沒有 finding。以下是我驗過的主張,每條都用同一個輸入在修前(5eed1329)和修後(b5415eed)比。

**已驗主張**

- **C1(基準剛好 2 MB 與多 1 位元組)**
  - input:把 `_FB_BASE_MAX` 設成基準的實際序列化長度 s,再設成 s-1。
  - expected:剛好等於時寫入;多 1 位元組時,舊目標先丟,這次讀到的不丟,只剩這次讀到的仍放不下才回 None。
  - case_source:`t.py`。
  - before:修前 `len(body) > _FB_BASE_MAX` 就整份不寫,基準卡住,同樣的變化每次收工重複補記。
  - after:s 時回傳 body。s-1 時,全是這次讀到的回 None(整份不寫);全是舊目標則丟到剩 `{"repos": {}}`。
  - attribution:修前行為由修補說明與修前程式字面得出,我沒有另外跑修前版本。
  - comparison:兩版在剛好等於上限時相同;多 1 位元組時修後不再卡死,符合計劃的新設計。
  - 補充:讀檔端 `_read_text` 的 `_READ_MAX` 同為 2 MB,非 tail 模式用 `read(_READ_MAX)`,所以剛好 2 MB 的檔讀得回來。
- **C2(丟最舊時兩個目標 ts 相同)**
  - input:r1 和 r2 都有 k1,ts 同為 5.0,r2 另有 fresh 的 k2。
  - expected:不丟例外,結果確定。
  - case_source:`t.py`。
  - before:修前沒有丟舊目標的邏輯,不適用。
  - after:`sorted` 的元組是 (ts, repo, k),tie 時用 repo、k 字串決定,不會去比 dict;輸出正常。
- **C3(丟完某 repo 的目標全空)**
  - input:`_FB_BASE_MAX` 比序列化長度小 5、未標 fresh,逼出整個 repo 被丟光。
  - expected:空 repo 被刪,不留 `{"targets": {}}`。
  - case_source:`t.py`。
  - after:`_fb_fit` 在 targets 空時 `del repos[repo]`,輸出 `{"repos": {}}`。排序用的是先具體化的清單,迴圈中改 dict 不會出錯。
- **C4(補記寫入失敗保留舊內容,又遇上超過上限)**
  - 讀程式:`slot[key]=prev` 且 `fresh.add` 在先,所以保留的 prev 不會被丟。
  - after:只剩 fresh 仍放不下時,`_fb_fit` 回 None,整份不寫,存活事件說明為「只算這次讀到的就超過」。這符合計劃寫的行為。
  - 這條只靠讀程式,沒有實跑。
- **C5(讀不到的目標,基準裡已過期、剛好 7 天、在未來)**
  - 讀程式:`_fb_carry` 的保留條件是 `t["ts"] <= start and start - t["ts"] < _FB_STALE`。`_fb_record` 的失效條件是 `start - ts >= STALE or ts > start`。
  - after:ts 等於 start 時保留且可比;ts 晚 1 微秒時丟掉;剛好 7 天時丟掉。兩處邊界互補,沒有間隙。
  - before:修前讀不到的目標無條件保留舊資料。修後把過期與在未來的丟掉,但這兩種下次本來就「只寫不比」,行為等價。
  - 這條只靠讀程式,沒有實跑。
- **C6(訊號與 Popen 例外)**
  - input:用假 Popen 丟 FileNotFoundError、OSError、ValueError、RuntimeError,各配 pending 為 False 和 True;另外在 Popen 期間真的對自己送 SIGTERM 加 SIGHUP。
  - expected:pending 為 True 時一律 SystemExit(0);pending 為 False 時,FileNotFoundError 回 (None, True),OSError 回 (None, False),其他例外照常往外丟。
  - case_source:`t2.py`。
  - before:修前補收寫在 `finally` 之外,Popen 丟 ValueError 或 RuntimeError 時 `_SPAWNING["sig"]` 的補收被例外略過。這是從修前原文推得,我沒有另外跑修前版本。
  - after:八種組合實跑結果與預期完全一致。連續兩個訊號時,orphan 的 `sleep 30` 被 `_kill_group` 收掉(poll 為 -9)。
  - 改名乾淨:`_SPAWNING` 在 scripts 底下已無殘留引用,`_STATE` 在該檔沒有同名衝突。

**未驗範圍(不是 finding)**

- 同一個目標被很多 repo 列,每個 repo 都有 500 個名字長 253 的 Deployment。這次讀到的部分加起來會超過 2 MB,基準整份不寫。
  - 我算過:一個目標一個 repo 約 155 KB,6 個目標乘上 3 個 repo 以上才會超過。
  - 修前也是整份不寫,修補沒有讓它變糟,計劃文字也已明寫這個殘餘。需要 14 對以上「repo 與目標」且每個都是上限規模,我認為不夠具體,不列為 finding。
- 訊號落在 `_STATE["spawning"]=False` 與 `if pending` 之間那一瞬間:處理器會直接丟 SystemExit。
  - 呼叫端 `_fb_read` 帶了 `into`,程序已登記,會被 `except BaseException` 收掉。
  - 沒帶 `into` 的呼叫端(約 1212 行那條讀指令路徑)我沒逐一確認。修前也有同樣的窗口。

**三問**

1. **原問題的修復效果**
   - 基準超過上限時不再整份卡死:C1、C2、C3 實跑證實。
   - 開程序丟任何例外時,記下的訊號都補收:C6 實跑證實。
   - 被擠出名單或讀不到的目標改成一律保留,只留 7 天內且不在未來的:C5 讀程式與邊界對照確認。
2. **修補處的正常、錯誤與相鄰呼叫路徑**:都成立。正常路徑(沒有訊號、沒有超限)回傳與修前一致;`_fb_read` 的 `into` 路徑下,SystemExit 後程序已登記並被收掉。
3. **同一案例修前修後**:沒有新發現。上述案例都沒有出現例外或判錯,也沒有修補造成的回歸。

我對 `/Users/enzo/harness/lumos-toolchain-驗收第三批` 沒有任何寫入,只在上述臨時目錄放了 `dv.py`、`t.py`、`t2.py`,未刪。

總結:最高等級 clean,會擋下的 0 條
