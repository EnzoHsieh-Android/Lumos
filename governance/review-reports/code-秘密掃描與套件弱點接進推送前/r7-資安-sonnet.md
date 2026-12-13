severity: minor

## 總覽

這一輪的修補差異很小,動到的程式只有三處:`_ss_swapped`、`_ss_leaned_on_others`、`_ss_ml_ranges`。我沒找到可直接利用的洞。下面三條都是縱深類,等級 minor。

## 發現

### C1 過期的別條追蹤分支仍讓秘密提交被排除,畫面只多一句提醒,沒有擋
severity: minor
blocking: 否
引句:「這只是講、不是擋。一般增量推送」
- 攻擊路徑
  - 誰:使用者本人或照常操作的 AI。
  - 從哪裡:本機 `origin/h` 沒抓取,還指著遠端已清掉的秘密提交。
  - 送什麼:從 `h` 切新分支 `h2`,加一筆乾淨提交再推。
  - 拿到什麼:秘密提交被當成「origin 已有」而排除,掃描判乾淨(離開碼 0),秘密被重新推上遠端。
- 這個秘密以前上過同一個遠端,所以多半已被撤換,實際增加的暴露有限。
- 實測:我用本機裸倉庫重現,秘密提交 C 在 `h`,遠端 `h` 被指回 main,本機 `origin/h` 沒抓取,再從 `h` 切 `h2` 加一筆乾淨提交。
  - 修前版本(`fd9ac4ba` 的 `scripts/lumos`):`排除了 2 筆 origin 已有的`,離開碼 0,畫面是乾淨,沒有提醒。
  - 修後版本:同樣離開碼 0、同樣排除 2 筆,乾淨那一行尾端多了 `範圍照本機的遠端追蹤資料算;很久沒抓取就先 git fetch --prune。`
- 歸因:有證據的原有漏查。修補沒改判定,只加了提醒。

### C2 shell 裡殘留 `LUMOS_SKIP_SECRET_SCAN=1` 時,整道閘只剩一行 stderr 就放行
severity: minor
blocking: 否
引句:「秘密掃描:{_SS_SKIP_ENV} 設了,這次略過(已記進治理帳)」
- 攻擊路徑
  - 誰:使用者本人。
  - 從哪裡:曾用 `export LUMOS_SKIP_SECRET_SCAN=1` 而不是行首前綴,之後那個 shell 的每次 `git push`。
  - 送什麼:含 token 的提交。
  - 拿到什麼:`secret-scan` 回 0,只印一行,秘密推上遠端。計劃寫明 CI 不接這道閘,沒有事後補掃。
- 實測:設環境變數後,命中 3 筆的輸入回 0,只印那一行。`LUMOS_SKIP_SECRET_SCAN=true` 不認,照常擋。
- 這是設計好的逃生口,而且畫面有講、有記帳,所以不升級。
- 歸因:有證據的原有漏查。這一輪沒動到這段。

### C3 指紋是沒加鹽的 16 碼 SHA-256,放行檔會提交進版控(推論)
severity: minor
blocking: 否
引句:「return _SS_WAIVE_PREFIX + h.hexdigest()[:16]」
- 推論,四件沒填齊:要有人放行一筆真的、低熵、還沒撤換的密碼。
  - 誰:能讀 repo 的人。
  - 從哪裡:`.lumos/lint-waivers.json` 裡的指紋,加上同檔的 `rule` 與 `file`。
  - 送什麼:離線猜那一行內容的字典。
  - 拿到什麼:還原出那一行裡的低熵密碼。
- 輸出訊息已寫「秘密要先撤銷或換掉再放行」,所以只在使用者違反這句時才成立。
- 歸因:有證據的原有漏查。

## 三問回答

1. 原問題的修復效果
   - G1:跑上面的真實場景,修後乾淨那一行接上提醒,修前沒有。`t_secret_scan_stale_other_tracking_clean_note` 25 筆全過。
   - G2:`t_secret_scan_adjacent_swap_key_hint` 32 筆全過。
   - G3:`t_secret_scan_ml_window_ranges_dedup` 4 筆全過。
   - 讀程式確認 `_ss_ml_ranges` 是對 `_ss_touched_at` 串接結果取集合再排序,區間內容不變、只去重,不會少掃。
2. 修補處的正常、錯誤與相鄰呼叫路徑
   - `_ss_leaned_on_others` 在 git 查詢失敗、逾時、舊值格式不對時都回「有」,只多印提醒,不影響判定。
   - `scope["old"]` 與 `scope["extra"]` 只在信追蹤分支那條路徑有。呼叫端用 `scope.get("excluded_of") and ...` 短路,不信的路徑不會碰到,沒有 KeyError。
   - 舊值全零而且排除了任何一筆(新分支從 main 切出來就是)時,提醒一律會印。這是多印,不會少印。
   - `_ss_swapped` 要求長度相同、恰好兩個相鄰位置不同且互換相同。同一個設定物件裡的 `secret_scan` 本名(平台鍵)會走既有的相同判斷,行為不變。
3. 新發現在修前、修後的結果:C1 兩版都乾淨放行(修後多提醒),C2、C3 不在修補範圍,兩版相同。

## 其他已驗

- **檔名帶空白、中文、開頭 `-`、含換行**:真 gitleaks 全部命中,離開碼 1。
  - 放行指令對含換行的檔名會把換行拿掉(`nl\nname.env` 印成 `nlname.env`)。放行是看指紋,不看檔名,所以只是顯示不一致,無攻擊路徑。
- **掛鉤接線**:`pre-push` 的逐 ref 迴圈裡,從開頭到 `secret-scan` 這一段只有「刪除 ref」與「空樹算不出」兩處 `continue`,沒有別的條件把這道閘跳過。
  - 掛鉤對 `secret-scan` 離開碼 2 或 3 照實講「沒檢查」並放行。要走到 2,需要遠端名以 `-` 開頭(argparse 會當成旗標)。這要刻意設定,不屬於非刻意。
- **工具與環境**
  - 找工具走 `_lint_wt_resolve_tool`,拒絕 repo 內或相對路徑的 PATH 項。
  - 掃描前拿掉 `GITLEAKS_CONFIG` 與 `GITLEAKS_CONFIG_TOML`。
  - 叫工具帶 `--ignore-gitleaks-allow`、空的忽略檔、`--redact`。
  - `git log` 的釘住參數含 `--no-textconv`,沒帶 `--ext-diff`,git 的 log 預設不跑外部差異程式。
  - 暫存資料夾用 `mkdtemp`,在 `finally` 清掉。
- **提示注入類**:檔名經 `_out_clean` 消毒、長度截斷,放行指令由既有函式加殼層引號。我看不出外來文字能讓它變成可執行的指令。
- **工具內建放行路徑**(`node_modules/`、`.pdf` 等):計劃已寫明是掃不到的範圍。我沒有重驗。
- **未驗範圍**:CI 工作流、`gitleaks` 對各規則的偵測品質、SHA-256 專案(掛鉤的 `_ZERO` 寫死 40 碼)、多 ref 同次推送的狀態檔交互,以及 `r1` 到 `r6` 的席報告(依指示沒讀)。

實驗資料夾已刪掉。`/tmp/lumos-seat-work/code-秘密掃描與套件弱點接進推送前/資安-sonnet/` 底下只剩修前版 `lumos-before.py` 一個檔案,留給編排者用整行指令收掉。跑那三組測試時指定的暫存位置也是這個資料夾。

severity: minor
