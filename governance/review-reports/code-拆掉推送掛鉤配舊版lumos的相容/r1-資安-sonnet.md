severity: major

整份 diff 我只找到一條能用的洞(第 1 條)。其餘各類已看,無發現。

**1. 規格閘改成「沒有知識庫就不叫」,獨立型知識庫的 repo 會被整道放行**
- 誰:照常推送的使用者或 AI,在知識庫放在 repo 根目錄的專案裡推送。這種專案有 `MOC/` 加 `Systems/`,沒有 `docs/*-knowledge`,例如核心知識 repo。
- 從哪:`scripts/hooks/pre-push` 逐 ref 迴圈裡的 `if [[ $have_vault -eq 1 ]]`。`have_vault` 只認 `docs/*-knowledge` 與 `docs/knowledge`。
- 送什麼:一次普通推送,範圍裡有計劃檔或會觸發規格閘的改動。
- 拿到什麼:`spec-gate --push-check` 根本沒被叫,規格閘整道被略過。它本來會擋的雙向門留痕過期、依據來源不合格、選擇點沒處置,全部放行。
  - 彙總只印「規格閘:這次沒檢查(沒有知識庫)」,但那個知識庫其實存在。
  - 我在臨時目錄造了獨立型知識庫(`MOC/`、`Systems/`、`Projects/p.md`),用 repo 內的 `scripts/lumos` 跑 `spec-gate --push-check HEAD~1..HEAD --repo . --push-remote origin --pushed-ref refs/heads/x`。它找得到知識庫、正常跑完,離開碼 0,沒有回 2。
  - 掛鉤註解寫「叫了它會回 2,被印成工具錯誤」,這句對獨立型知識庫不成立。
  - 原本每次推送都會叫規格閘,這是這次改動新增的放行路徑。圖譜健檢(doctor)本來就用同一個 `have_vault` 判斷,所以那一道不是新問題。
  - 是否真有這種 repo 掛了這支掛鉤,我沒法確認,標 ⚠。
- 修法方向:拿掉 `have_vault` 判斷,恢復無條件叫規格閘,rc 2 照原本當「這次沒檢查」。或讓 `have_vault` 跟 lumos 的 `_vault_in` 用同一套規則。

引句:「沒有知識庫就不叫(跟圖譜健檢同一個判法;叫了它會回 2,被印成工具錯誤),記一筆這次沒檢查。」
severity: major
blocking: 是
file: `scripts/hooks/pre-push:642`(`have_vault` 的定義在 `scripts/hooks/pre-push:484`;對照 `scripts/lumos` 的 `_vault_in`)

**2. 握手本身(已看,無洞)**
- 握手輸出被污染:regex 不符就擋(離開碼 0 或 2 走版本不符那段,其他非零走「lumos 跑不起來」那段),兩條都是 `exit 1`。
- 舊 lumos 回 2、`PYTHONPATH` 殘留、輸出前面多了一行東西:全部走擋下,不會放行。
- 控制字元:顯示前會去掉 `[[:cntrl:]]` 並截成 120 字。握手輸出來自該工作樹自己的 `scripts/lumos`,那支檔本來就會被執行,沒有多出新的越界。
- 離開碼 128 以上:`pp_stop_if_signaled` 會讓掛鉤以同一個碼停下。
- 版本數字漏加:有 `t_prepush_hook_api_flags_pinned` 釘旗標指紋守住,我沒有找到繞過的路徑。

**3. 擋下檔被寫成某種形狀讓 push-summary 把擋下算成沒擋(已看,無)**
- 擋不擋只看記憶體裡的 `_PP_BLOCKED`,結尾一律 `exit 1`,不經過 push-summary 的判斷。
- `pp_record_block` 和 `pp_record_gate` 都把 tab 和換行換成空白。ref 名帶 U+2028 這類字元時,python 端只照 `\n` 切,不會被切斷。
- 狀態欄只認 `blocked|passed|skipped`。`LUMOS-BLOCKS:` 的種類字串進來只當查表的鍵,查不到就印通用句。
- push-summary 回 128 以上時掛鉤停下,回其他非零只印一行,擋下照舊。

**4. 提示注入、讀寫越界、非刻意繞過(已看,無)**
- 提示注入:沒有自由文字被送進派工詞或指令。
- 讀寫越界:沒有新的讀寫或執行路徑,暫存檔都在 `$_PP_TMP` 底下。
- 密鑰與信箱:沒有新增。
- 測試檔:沒有 `shell=True`、外部網址或真憑證;`rmtree` 只清自己的臨時目錄。

最高嚴重度:major(第 1 條)

我的臨時目錄已用編排者給的字面指令刪除。
