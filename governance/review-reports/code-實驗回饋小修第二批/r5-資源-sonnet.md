severity: clean

資源鏡頭沒有發現。沒有 finding,所以沒有 R 條目。

**鎖檔**:我沒碰 `.json.warming`。內容是 PID 43190、時間戳 1796106889、token 8c8f69942cd2359d。我只照派工詞審查。

**量測**:
- 版本:舊 = 36148b01b,新 = d23c34151(含 612081bbb)。
- 環境:`git clone --shared` 複本。
- 機器:Python 3.14。

**seat-check 大輸出**:
- 輸入:3 份各約 2MB 的材料,加 1500 句引句,其中一半在範圍外。
- 耗時與記憶體:
  - `--json` 舊 9.79s、新 9.95s,常駐記憶體都約 425MB。
  - 文字輸出舊 9.87s、新 9.87s,記憶體相同。
  - 輸出大小:`--json` 舊 60515B、新 46784B(中文不再展開成 `\uXXXX`),文字輸出兩版都 101458B。
- 這 10 秒是材料比對的成本,兩版相同,不是這次修補造成的。20000 句引句時,舊版要 118 秒。這是既有的二次方成本,新舊同源。
- 有材料讀不到(跳過比對)時:`--json` 舊 1.05s、新 1.15s,多的約 0.1s 是 `_json_special_re` 第一次用時掃一遍碼位表。
- `_json_text_escaped` 單獨量(5 萬條引句):
  - 純中文 0.07s,輸出 9MB。
  - 全是需跳脫的字元,輸出 47MB:2.47s。
  - 孤立代理字元,輸出 17MB:1.10s。
  - 900 層巢狀沒有 `RecursionError`。
  - 耗時隨輸出線性增加,沒有爆炸。
- 文字出口 `_seat_check_line` 加 `hidden=True, wide=True`:5MB 的單行輸入 1.7 到 1.9s,純 `_kill_esc` 是 0.6s。差約 3 倍,但是線性。實際每行都有截斷:引句 50 字、讀不到的材料 120 字、席名 80 字。只有 `unreported` 的路徑和報告檔名沒截斷,現實上不會長到有影響。

**`_sc_changed_files` 改讀位元組**:
- 輸入:3 萬 4 千個檔案的 numstat 加 3000 個改名,取三次最好值。
- 耗時:舊 3.05s、新 2.96s。
- 記憶體:舊 434MB、新 72MB。
- 結論:沒退步。

**改到的測試單支秒數**(新版,`-k` 子集整批):
- `t_roster_flat_without_auditor_skipped`:5.3s,17 支通過。
- `t_seat_check_lone_surrogate`:21.9s,29 支通過。這個關鍵字也比對到其他同前綴測試。
- `t_small_change_skips_vendored`:29.4s,18 支通過。
- `t_seat_check`(整族):52.2s,64 支通過。

臨時目錄 `/tmp/lumos-seat-work/code-實驗回饋小修第二批/r5-資源-sonnet` 已刪。量測時的背景程序都已結束或停掉。

最嚴重 severity:clean;blocking 共 0 條
