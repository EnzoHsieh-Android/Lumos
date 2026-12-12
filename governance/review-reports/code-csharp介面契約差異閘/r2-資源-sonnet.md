severity: clean

資源鏡頭審完,沒找到會耗盡資源的問題,也沒有需要擋下的發現。

## 修補驗證

修補只有兩處程式改動:
- `scripts/lumos` 的 `_cd_is_oas3`:去行尾註解從 `find(" #")` 改成 `re.search(r"[ \t]#", val)`。
- `scripts/lumos` 新增 `_cd_oas3_why`,並在 `_cd_main` 的 `ctx.update` 加上 `push=push`。

**問題一:原問題的修復效果有什麼行為證據?**
- 我在 `git clone --shared` 的複本上,對每一處修補各改壞一次,測試都會翻紅。
  - 把 `_cd_one` 裡的 `rss=True` 改成 `rss=False`,`t_contract_diff_tool_memory_cap` 紅 2 條:訊息不含「記憶體超過」、耗時 21.3 秒,超過 15 秒的上限。
  - 把 regex 改回 `r" #"`,`t_contract_diff_yaml_tab_comment` 紅(3 過 1 紅)。
  - 把 `_cd_oas3_why` 的 `if ctx.get("push"):` 分支停掉,`t_contract_diff_upgrade_push_hint` 紅 3 條。
- 在真 repo 根帶 oasdiff 跑 `-k contract_diff`,337 過 0 紅。

**問題二:修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- 相鄰路徑照舊:
  - 被推那一版不是 OpenAPI 3、或兩版都不是時,`not wb or wt` 會回 `wb or wt`,走原句。
  - 沒有空白的 `openapi: 3.0.0#x` 行為不變。
  - 手動 `--diff` 的原因句是另一句。
  - 這三條都有對照案例涵蓋。
- 唯一的行為差是 `_cd_oas3_why` 不再短路,基準那一版不是 OpenAPI 3 時,終點那一版也會判一次(`_cd_is_oas3` 兩個檔都跑一次)。這是線性的小檔工作,上限 2 MiB。
- regex 是單一字元類加字面 `#`,沒有回溯風險。

**問題三:新發現同一案例在修前、修後各是什麼結果?**
- 沒有新發現。

## 本案資源鏡頭實量

臨時 repo 放在 `/tmp/lumos-seat-work/code-csharp介面契約差異閘/資源-sonnet/`,做完已刪。

- **①上限在讀進記憶體之前擋住**:我造了 50 支各 2,092,972 位元組(接近 2 MiB 上限)的 JSON 文件,每支改一個版本號。
  - 結果:比了 16 支,34 支報「合計超過 64 MiB,這支沒讀」,離開碼 1。
  - 總耗時約 18.8 到 25 秒,低於 60 秒預算。
  - lumos 主程序尖峰常駐約 555 MB。`lumos --help` 單獨就是 458 MB,所以讀文件只多出約 100 MB,與 64 MiB 的讀取上限相符。
  - oasdiff 子程序尖峰約 446 MB。
- **②時間與記憶體預算**:`_cd_one` 的 `limit = min(20, deadline - now)`,叫工具時帶 `rss=True`,輸出與錯誤輸出都是有上限的讀取(`fh.read(_SS_REPORT_MAX + 1)`、`_ss_read_text(err_path, …)`)。逾時、記憶體超過、暫存清理與工具程序消失,都有測試守著。記憶體上限把關已證明:拿掉 `rss=True` 測試會紅。
- **③二次方工作**:迴圈是逐支線性,每支一次 `_cd_one`;git 讀檔是一次批次的 `_nodehome_cat_blobs_capped`,沒看到二次方工作。我沒有對放行筆數做實量,這一點未驗。
- **④訊號與例外路徑**:`_cd_one` 的 `finally` 一定刪掉兩個輸入檔。記憶體超過與逾時路徑的暫存資料夾清理,有測試驗。我沒有對 SIGINT 或 SIGTERM 實際送訊號,這一點未驗。
- **⑤沒開閘的專案**:`contract-diff --diff HEAD~1..HEAD --push-remote … --push-state …` 實量約 1.5 秒,三次分別是 1.52、1.63、1.55 秒,幾乎都是載入 lumos 本體的時間。推送多個 ref 就乘以 ref 數。這是原有設計(掛鉤每個 ref 叫一次),不是這次修補造成。

## 未驗範圍
- 惡意或超大的 oasdiff 輸出、孫程序殘留,我沒有造假工具實跑,只讀了 `_ss_spawn_wait` 與既有測試的斷言。
- 沒有對放行檔做大量筆數壓測。
- 沒有實際送訊號。
- 沒有實跑 pre-push 掛鉤。

最高等級:clean
