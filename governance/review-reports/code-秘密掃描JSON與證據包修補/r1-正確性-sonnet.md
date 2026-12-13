severity: minor

我逐 hunk 讀完 `scripts/lumos` 的差異,也在臨時 clone 實跑過。八種狀態、靜音出口、二分截斷、分岔點設定的退路都沒找到會出錯的輸入。只有下面一條 minor。

**1. 範圍裡有合併提交時,`--json` 看不出合併內容沒掃,證據包照記「有檢查」**
severity: minor
blocking: 否
引句:「ctx["status"] = "nothing"      # 工具沒東西可看;合併解衝突的內容沒掃這件事人讀輸出照講,--json 只有狀態」
- 位置:`scripts/lumos` 的 `_ss_scan`,`n_content == 0` 那一支。同函式的 `ctx["status"], ctx["groups"] = "scanned", groups` 也有同樣問題。
- 場景:分支把 main 合進來並手動解衝突,衝突內容裡放了秘密。
  - 若範圍只剩合併提交,狀態是 `nothing`,證據包寫「沒有要掃的提交」,來源記為有檢查。
  - 若範圍還有一般提交,狀態是 `scanned`,證據包寫「掃完,0 筆命中」。
  - 「這 N 筆合併沒掃」的提醒只在人讀模式(`merge_line`)才印,`--json` 不帶。審查員因此看不到合併內容沒掃。
- 依據:`Systems/secret-scan.md` 摘要與計劃範圍 6 都明寫「只有合併提交算 nothing」,是規格選的。「沒掃不寫乾淨」的原則在這裡沒做到,已知限制則掛在計劃〈要人裁〉第 5 項。
- 重現:未跑到真實合併提交解衝突的案例,這條只是依程式路徑推出來的。

**逐項核對結果**
- **八種狀態**:用真 gitleaks 加假 gitleaks(放在 PATH 前面)跑過。
  - scanned、nothing(同一個提交的範圍,和只有空提交的範圍都是)、skipped-env、not-installed(PATH 沒有 gitleaks)、用法錯(回 2、不印物件),都對。
  - 版本印垃圾得 error,版本 8.18 得 too-old。
  - 離開碼 7 得 error,126 得 too-old,版本 8.30 搭配離開碼 0(工具沒印掃了幾筆)得 error。
  - 逾時狀態我沒實跑,只從程式讀到:`_SsNotScanned` 帶 `timed_out` 或 `slow` 才記 timeout,問版本逾時走 `_SsUnchecked(kind="timeout")`。off 也只是讀程式,沒實跑。
  - 離開碼恆為 0,治理帳不動。
- **靜音開關**:
  - 沿 `_ss_*` 呼叫鏈查過,寫帳與印字的出口只有 `_ss_say`、`_ss_say_head`、`_ss_record`、`_ss_record_unchecked`、`_ss_record_passed`、`_ss_state_save` 六處,全有開關。
  - 其餘 `print` 都是用法錯,在進入 `--json` 之前。
  - 我逐一拿掉這六道守衛跑 `-k t_secret_scan_json`,每次都紅,測試抓得到。
  - 例外與 Ctrl-C 都會經 `finally` 把 `_SS_QUIET` 設回原值。
- **二分截斷**:
  - 我用 300 筆 lint、40 筆 pitfalls、5 筆密鑰,對上限逐步掃過,結果都沒超上限。
  - 「條目越多位元組越大」恆成立:多一筆至少多幾十位元組,`omitted` 位數少一位最多省 1 位元組。
  - 截斷後 `st` 停在最後一次試的筆數,但呼叫端只會在放得進時停手,不會再用到它。
  - 3 筆以上撞號的尾碼是 `-2`、`-3`、`-4`、`-5`。
  - 100000 筆的案例 3.4 秒跑完。
- **分岔點設定**:
  - ref 是 None、那一版沒有該檔、git 讀不出、JSON 壞、值看不懂,各有退路,不會拋例外。
  - `.lumos` 整個資料夾是捷徑時改成不警告,這是 Issue 檔明寫的行為差異。計劃預期值表 S19 那一列仍寫「捷徑檔各一行警告」,措辭沒跟上,算 minor 文件不一致。
- **訊號遮罩**:
  - `_lint_spawn_preexec` 在 `_lint_spawn` 兩種開法與 `_ss_touched` 都用上,`t_lint_spawn_child_mask_clean` 通過。
  - 連 shell 開法現在也走 `preexec_fn`,這在多執行緒下理論上不算最安全,但裡面只有一次 C 呼叫,看不出問題。
- **`--out` 與 spec-freeze 共用寫入**:`_review_reports_write` 和原本兩份複製的行為一致。
- **超長路徑段**:`ENAMETOOLONG` 當不存在,下游寫檔時 `mkdir` 失敗會走「寫不進去」,沒有問題。
- **去重鍵加指紋**:指紋由規則、檔、命中行內容算出,所以同一行同規則的兩把密鑰指紋會相同,這個修補在實務上很少生效。程式沒錯。

**pitfalls manifest**:1 條,是併發類「共享狀態有沒有鎖保護」,指向 `scripts/lumos` 的 `global _SS_QUIET`。這個 repo 判範圍外,標誤報。`_ss_json_run` 是單執行緒,進出都用 try/finally 設回原值。

**圖譜固定席**:這次沒附,不逐條答。

**清理**:我的臨時目錄與 6 個測試留下的 `gctl-run-*` 現場都已用字面路徑刪除。

整份最高嚴重度:minor
