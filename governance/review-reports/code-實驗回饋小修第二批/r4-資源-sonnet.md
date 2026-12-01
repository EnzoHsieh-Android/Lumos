severity: minor

派工詞附的鎖 `0e202e42…json.warming` 內容是 PID 85414 加時間戳。我查它時,該程序還在跑 `lumos dispatch-lens`(已跑 12 秒)。我沒動這個鎖。

**量測環境**:`git clone --shared` 複本,第四輪改完的版本(36148b01b)對第三輪版本(b909ea3cc)。Python 3.14,macOS。

| 項目 | b909ea3cc | 36148b01b | 變化 |
|---|---|---|---|
| seat-check 大輸出,`--json` | 52.9s、442MB | 52.2s、444MB | 耗時與記憶體持平 |
| seat-check 大輸出,文字 | 52.6s、446MB | 52.5s、445MB | 耗時與記憶體持平 |
| `--json` 輸出大小 | 2.47MB | 4.90MB | 約 2.0 倍 |
| `--ledger` 帳檔大小 | 3.40MB | 6.16MB | 約 1.8 倍 |
| 文字輸出大小 | 2.46MB | 2.46MB | 不變 |
| `_sc_changed_files`,3 萬檔、路徑含 TAB | 1.5s、414MB | 1.6s、411MB | 持平 |

- **seat-check 輸入**:材料 14.8MB,報告 2 萬條引句,其中一萬條出界,中文與孤立代理字元混合。
- **`_sc_changed_files`**:第三輪版本把含 TAB 的路徑全丟掉(得 0 筆),新版得 30000 筆,耗時沒有多出來。
- **耗時瓶頸**:52 秒都花在引句錨定比對,那段兩版相同、這次沒動。
- **新改測試**:`t_small_change_skips_vendored` 從 27.7s 到 28.6s,新增三條案例約多 1 秒。
- **其他新改測試**:`t_s1_seat_check_surrogateescape_dispatch` 3.5s,`t_roster_flat_without_auditor_skipped` 4.5s,`t_seat_check_pick_error_only` 2.7s,`t_s1_seat_check_preflight_order` 6.6s。
- **seat-check 整組**:223 案例 96.7s,全過。

## R1 `--json` 與 `--ledger` 改用預設 ensure_ascii,中文輸出與帳檔約變兩倍
severity: minor
blocking: 否
scripts/lumos `cmd_seat_check` 末尾,帳檔寫入與 `--json` 輸出各一處。純中文引句每字從 3 位元組變 6 位元組,非基本多文種平面字元從 4 變 12。上面 2 萬條引句的實測帳檔從 3.4MB 變 6.2MB。這個帳是只增不減的追加檔,但實際用法是每輪幾條到幾十條,不會出問題。因為這是第四輪主動換的取捨(讀回不失真、一行一筆),所以只留記錄。
引句:`print(json.dumps(out))`

沒有 blocking 以上的資源問題。

最嚴重 severity:minor;blocking 共 0 條

暫存目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r4-資源-sonnet` 已用字面絕對路徑刪除,我的背景程序都已等到結束。
