severity: major

### F1 新加的「一行塞很多宣告」計時斷言太貼近門檻,機器忙時會無故轉紅
severity: major
blocking: no
引句:「check("S8 一行塞很多宣告:時間照長度走", n == 6000 and b / max(a, 1e-6) < 9, f"{b / max(a, 1e-6):.1f} 倍")」
依據: repro: 對修後的 `_so_decls` 用跟測試完全一樣的量法(1500 與 6000 個宣告,各取三次最短),重複 12 次
```
空載(負載約 15):[8.5, 8.3, 8.3, 8.4, 8.5, 8.5, 8.5, 8.6, 8.6, 8.5, 8.6, 8.6]
再開 6 個自己的忙迴圈:[15.8, 11.6, 11.7, 8.8, 12.2, 5.6, 22.7, 8.4, 18.8, 8.2, 8.5, 15.9]   (9 以上的有 8 次)
```
- 輸入變 4 倍,正常就量到 8.3 到 8.6 倍,門檻 9 只剩約 6% 的餘裕。原因是 `_so_decls` 每個宣告都用 `find("\n")` 掃到行尾,單行很長時時間不是線性。這支測試的輸入有 8 萬多字,超過程式自己的單行上限 20000 字,所以產品本身沒事,有問題的是測試。
- 我改壞別處(`_SO_GRACE`、`deadline` 重設、`setitimer` 清除、`_so_hard_limit` 不設限)再跑 `-k spec_origin_hard_stop`,過程中這條在沒動 `_so_decls` 的情況下自己紅過 3 次(9.5、9.1 倍,另一次在 `I-itimer0` 那輪)。
- 推送前的閘會把全套切成 4 片同時跑,正好是這種搶 CPU 的條件。會無故擋推送,讀的人又看不出是不是真的壞了。
- 歸因:有證據的修復回歸。這支測試是第 3 輪修補新加的。對修前程式跑同一支測試 `_so_decls`:1500 個要 0.774 秒、6000 個要 10.9 秒,約 14 倍,所以這條斷言能抓回歸,只是門檻設得太貼。
- 建議:門檻改成 16 以下比較沒意義,改量絕對時間(例如 24000 個宣告要小於幾秒),或像 `t_spec_origin_outer_limits` 那樣用 `grow` 並放寬到 12 以上。

### F2 「硬上限中斷後重設時限、只查計劃裡的值」那一行拿掉,測試照綠
severity: minor
blocking: no
引句:「deadline = deadline if got else _so_deadline()      # 時間到還沒算完:測試那一半放掉,只算計劃裡的值」
依據: file: `scripts/lumos:20030`
- 計劃〈範圍〉3 寫「超過再 3 秒就整段中斷,改成只查計劃裡的值並講明」。程式靠這一行讓中斷後的 15 秒限時重新算起。
- `t_spec_origin_hard_stop` 的「整段被中斷」那條,把 `_so_hard_limit` 換成立刻回 None,所以時限根本沒過期,這一行有沒有都綠。
- 改壞:把那行換成 `deadline = deadline`,`-k spec_origin_hard_stop` 只剩 F1 那條計時斷言紅,其餘照綠。
- 模擬中斷後時限已過(`_SO_BUDGET=0.3`,硬上限替身先睡 0.4 秒再回 None),同一份計劃的輸出:
```
現行:      有「動工前先問人這 1 題 … v-116c2a3d 「E9x」」,且有「改動前那一版是 f2c99c3c8c96」
刪掉那行:  「E9x」那題不見,也沒有改動前那一版
```
- 歸因:有證據的修復回歸(硬上限是第 3 輪新加的)。修前沒有這條路,`old_lumos` 沒有 `_so_hard_limit`。

### F3 其他改壞照綠的小缺口(都在第 3 輪新增的路徑)
severity: minor
blocking: no
引句:「_SO_KT_VERIFY_RE = re.compile(r"(?:co)?[vV]erify\w*")」
依據: file: `scripts/lumos:19490`
- 改成只認 `verify`(`(?:co)?` 拿掉),`-k spec_origin_call_shapes` 11 條全過。測試只用了 `verify(exactly = 31) { … }`。實測 `coVerify(exactly = 32) { repo.save(4343) }` 現行會查到 32 與 4343,改壞後 4343 與 32 都會消失。
- 同一類的存活改壞(`-k` 後面是各自對應的測試,全過):
  - `_SO_CSV_SAFE` 拿掉 `emptyValue`、`maxCharsPerColumn`:`call_shapes` 過。
  - `_SO_NAMED_TEST_RE` 的 `Specs?` 改成只認 `Tests?`:`plan_wording` 過,測試只用 `CalcTest.kt`,計劃寫的 `Spec` 結尾沒人測。
  - `_SO_GRACE` 改成 300:`hard_stop` 過,因為測試把 `_so_hard_limit` 換掉,傳進去的秒數沒人看。
  - `_so_hard_limit` 開頭的「別人已經在用 SIGALRM 就不設」那個條件拿掉:`hard_stop` 過。
  - `_so_old_blobs` 的 `room -= …`(舊檔總量 200 MB 上限)拿掉:`hard_stop` 過。
  - `_SO_PLAIN_NUM_RE` 的 `(?=.{1,20}$)` 長度上限拿掉:`odd_numbers` 過。
- 歸因:有證據的修復回歸(這些都是第 3 輪新加的程式)。

## 三問

① 原本的問題修好了嗎:自己造輸入跑,修前修後比對。
- `.7z`:修前 `_so_atoms` 丟 IndexError,修後切成 `7z` 英數詞。
- `f(1e1000000, 7)` 加減:修前丟 Overflow,修後照原樣列、其他值照比。
- 引用行裡的 `<!-- 分隔 -->`:修前被吃掉變成「輸出要包  這個標記」,修後原樣保留,註解掉的 Q2 逐筆講出來。
- 分隔列 `|-|-|-|-|`:修前被誤報成少了分隔列,修後照讀。
- 手冊把「付款、刪除」當高風險字:用 `_door_keyword_hits` 驗,付款與刪除都是空的,退款與寄送才會命中,所以改成退款、寄送是對的。

② 修補處的正常、錯誤與相鄰路徑:我照 05 手冊的範例原樣放進臨時 repo 跑一遍(讀得出 S1 人說的、S3 原本就這樣),`--answer` 也照寫回,結果跟手冊一致。
- 手冊說 S2 條款要另外寫一列才算人說的,實測不寫就是 AI 補的,一致。
- 題號不存在回 2、原話不到 2 個實字回 2、`--quote "-5 度的蛋"` 能記進去。
- 計劃本身跑 `spec-origin` 與 `spec-gate --no-run`,都只多印一段,沒有例外。
- 計劃與手冊裡的 `_so_*` 函式名、`t_spec_origin_*` 測試名、36 支、111 個指令都對得上。
- 手冊的 `INDEX.md` 為了塞進長度上限,另外縮了 spec-gate、spec-trace、handoff、delguard 那幾列。我沒找到會讓人做錯的地方,所以沒報。

③ 新發現的同一個案例,修前與修後:
- F1:修前同一支 `_so_decls` 要 0.774 → 10.9 秒(約 14 倍,會紅),修後 0.003 → 0.039 秒(8.5 倍,貼著門檻)。
- F2、F3:修前沒有這些路徑。

第 3 輪的「只提示、不改回傳碼」我沒找到反例:
- 對 demo 計劃跑 `spec-gate --no-run`,寫入含 `<!-- ` 的原話前後回傳碼都是 1(原本就有別的未過關項),`依據來源` 那段仍是「✓ 1 列」。
- `--answer` 只改計劃文字,`signoff --expected` 只對預期值表算指紋,不受影響。

公開資訊:材料、夾具是點餐與額度的通用例子,沒看到真實專案名稱或個人資訊。Verification 筆記也寫明真實專案片段沒放進來。

我用 grep 搜「付款」時,結果意外帶出前幾輪報告的幾行(`r3-intake.md`、`r1-整合-sonnet.md` 等)。我沒有用那些內容,上面的結論都是自己重新跑出來的。

## 固定席

- `lumos-cli-read.md`、`pitfalls-code-loop.md`、`loop-convergence-recording.md`、`lumos-cli-lifecycle.md`、`design-loop.md`:這份改動只動 `_so_` 開頭函式與三處呼叫,沒碰 search、code-loop、re-inject、處置閘,不受影響。
- `guard-kill.md`:不受影響,沒動 `guard kill`。
- `bound-tests-gate.md`:有間接關係,計劃新加測試 `t_spec_origin_rc_zero_stays_zero`、`hard_stop` 等沒有綁在條款上(S12、S8 仍綁舊測試),所以綁定測試閘不會跑到它們。F1 的計時斷言也因此不在閘的綁定名單裡。
- `測試假綠形態.md`:相關,F2 與 F3 正是「改壞還原也照綠」的例子;前置斷言證明現場成立這條,硬上限那條測試用替身讓現場走不到真正中斷後的路徑。

最高等級:major
