severity: minor

我只審了資源鏡頭,沒審圖譜鏡頭。這次沒附固定席節點,所以圖譜鏡頭的固定席必答和「這次新增的殘留」都沒有可答的內容。

我也沒跑 repo 內的測試。`FAKE_INT_CMD` 那類中斷測試是否真驗到停下,這次沒核對(沒讀 `scripts/test_lumos.py`、沒讀〈實作測試品質〉)。

我讀了 `r2-repair-code.patch` 全文,另用 `git show 47285af…` 取了修後版本的 `scripts/hooks/pre-push` 和 `scripts/lumos` 對照上下文。實測用的是修後版本的 `scripts/lumos`。

**1. 握手與 `push-summary` 各多一次 python 啟動,耗時可接受**

severity: minor
blocking: 否
依據: repro: `time python3.14 <修後 lumos> hook-api`
```
LUMOS-HOOK-API: 1
1.09s user 0.07s system 99% cpu 1.164 total   (第二次 1.274 total)
```
- `scripts/lumos` 約 110821 行,以腳本主程式執行不會有 pyc 快取,每次都要重新解析。
- 握手加 `push-summary` 每次推送約多 2.3 秒,相對全套 8 分鐘不影響時間預算。
- 這個成本和註解寫的「約 1.2 秒」一致。
- 握手那一次的 `$(...)` 沒有逾時;這是跟其他閘一樣的既有做法,不是這次造成的。
- 歸因:未判定,因為握手和 `push-summary` 的多一次呼叫都是這次新增,沒有修前版本可比。

引句:「_ha_out="$("$PY" "$GRAPHCTL" hook-api 2>/dev/null)" || ha_rc=$?」(這行在修後的 `scripts/hooks/pre-push` 約 386 行,不在你給的 `r2-repair-code.patch` 裡,所以這條引句不是從那份 diff 逐字複製的)

file: `scripts/hooks/pre-push:386`

**2. `_push_summary_gate_status` 的 `w not in cur[1]` 是線性查找,實務上走不到二次方**

severity: minor
blocking: 否
依據: repro: 在臨時 repo 對 300000 行四欄擋下檔跑 `push-summary --count 0 --refs 300000`
- 原因句只有 `離開碼 0/1/2` 三種時:
  ```
  1.44s user 0.11s system 98% cpu 1.579 total
  ```
- 原因句每行都不同(300000 種)時,120 秒沒跑完,我停掉了。
- 掛鉤寫的原因句是寫死字串加離開碼,不同值很少,所以 `cur[1]` 實務上很短。

引句:「if st == "skipped" and w and w not in cur[1]:」(出自修後 `scripts/lumos` 的 `_push_summary_gate_status`,不在這份 diff 的新增行裡)

file: `scripts/lumos:87042`

- 這是原有程式,不是這次修補造成的,歸因「有證據的原有漏查」。
- 原因句的種類有限,所以我沒升級。
- 要擋住的話,把 `cur[1]` 換成集合加有序清單,或限制原因句筆數。

**其餘各項沒有發現問題**

- **逾時、Ctrl-C、訊號殺掉**:
  - 兩支新增的子程序呼叫(握手、`push-summary`)後面都接了 `pp_stop_if_signaled`,128 以上會停下。
  - 握手那段在 `trap` 之後(掛鉤約 348 到 353 行設定,握手約 386 行),握手時被中斷也會清暫存目錄。
- **握手失敗**:
  - 握手失敗時直接 `exit 1`。
  - 這時還沒跑任何閘,也沒叫 `push-summary`,所以不會開閘子程序、也不會寫治理帳。
- **暫存目錄**:`trap 'impact_done; rm -rf "$_PP_TMP"' EXIT` 涵蓋擋下的 `exit 1` 和正常結束。
- **`push-summary` 讀檔**:
  - `OSError` 已接住,不會丟例外。
  - 修補新增的「沒有閘留下結果」分支不會把沒結果講成沒擋下。
  - 它一次讀整份檔案。擋下檔是掛鉤逐閘逐 ref 寫的,不是使用者的輸入,三十萬行也在 1.6 秒內處理完。
- **`have_vault` 的判斷**:只多了兩個 `-d` 檢查,沒有子程序和資源問題。

總結:max severity: minor

臨時目錄 `/tmp/lumos-seat-work/code-拆掉推送掛鉤配舊版lumos的相容/資源-sonnet` 已照字面指令刪除。
