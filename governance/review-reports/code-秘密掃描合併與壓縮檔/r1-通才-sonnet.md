severity: major

## F1 分批中途送出時,「碰到的位置」還是空的,沒動到的舊秘密被當成這次的命中
severity: major
blocking: 是
引句:「self.touched = _ss_ml_add(batches, self._touch, self.files, self.blobs)」
依據: repro: 在臨時目錄開小專案,檔案第 11 行起放一段執行時才組出的假私鑰(在要掃的範圍之前就提交了),之後 9 筆提交只改第 101 行,再跑 `lumos secret-scan --diff s..HEAD --even-if-off`
```
# 產檔:lines=["x"]*N;lines[10:24]=假私鑰(開頭字樣分段接起來);lines[100]="v%d"%n
== small (20000 lines x 9 versions)
秘密掃描:乾淨——這次要掃的 9 筆提交(有內容的 9 筆、工具說掃了 9 筆)
== big (1000000 lines x 9 versions)
擋下:秘密掃描——這次要掃的 9 筆提交裡有 1 筆命中還沒放行
  - f.txt 第 11 到 24 行 [private-key] 提交 112082c0、34cca8ba、5d55082f、6bc75869、87b0270c 等 7 筆
```

`_ss_ml_add` 要等所有窗口都放完才回傳 `touched`,`self.touched` 到那時才有值。放的途中 `batches.file` → `_room` 一超過 `BATCH_LINES` 或 `BATCH_BYTES`,就立刻 `_flush` → `_found` → `_ss_ml_hits(..., self.touched, ...)`,這時它還是 `{}`。`_ss_touched_at` 查不到就當整檔都碰到,所以第一批以後送出的窗口裡,改動點前後 256 行內的舊多行秘密全部重報。

- **觸發條件**:窗口的行數是照整支檔算的,一批累計超過 800 萬行就會中途送出。例如幾萬行的帳本在一次推送裡改了很多版;排在前面的合併替身也佔同一批的額度。
- **後果**:破壞「沒動到的既有秘密不重報」,推送被誤擋。
- **修法**:放窗口之前就先把 `touched` 交給 `self`。
- **測試缺口**:上面的重現要跨批才會出現,只測單批抓不到。

## F2 第二次掃描把 HOME 換成空資料夾,靠 HOME 找本體的 gitleaks 轉接腳本會跑不起來
severity: major
blocking: 是
引句:「add = {"GIT_DIR": root, "HOME": home, "XDG_CONFIG_HOME": home, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_SYSTEM": os.devnull,」
依據: repro: PATH 上放一支 `gitleaks` 腳本,內容是 `exec "$HOME/.tools/gitleaks" "$@"`,HOME 指到有該檔的目錄,對一筆乾淨的提交跑 `lumos secret-scan`
```
--- shim with HOME
擋下:秘密掃描——沒掃:這一版工具不認得這道閘用的旗標(離開碼 126)(這次要掃的 1 筆提交)
rc=1
--- direct
秘密掃描:乾淨——這次要掃的 1 筆提交(有內容的 1 筆、工具說掃了 1 筆)
rc=0
```

`box_env` 原本是給 git 隔離用的,同一份環境也被 `_SsSecond._tool` 拿來啟動 gitleaks 本身。問版本和第一次掃描用的是正常的 HOME,只有第二次換掉。

- **誰會中**:用 asdf、mise 這類版本管理器裝 gitleaks 的機器,轉接腳本要靠 HOME 找到版本設定。我用自造的腳本重現,沒有拿真的 asdf 或 mise 驗過。
- **後果**:每次推送都擋。訊息說「不認得旗標」,把人帶去升級工具,只能整道略過。
- **改動前**:舊的看資料夾補掃沿用使用者的 HOME,不會這樣。
- **修法方向**:工具本體保留原本的 HOME,只用 `GIT_CONFIG_GLOBAL` 等變數隔離 git 設定;或者先把轉接腳本解成真正的執行檔。

## F3 磁碟滿這類環境錯誤會變成可以永久放行的「打不開的壓縮檔」
severity: minor
blocking: 否
引句:「except Exception as e:      # 見上面那段;原文可能帶檔案內容,只講種類」
依據: repro: 用寫入時丟 `OSError(ENOSPC)` 的 spool 呼叫 `leak_scan_guard.unpack`,餵一支完好的 gz
```
Unscannable 解不開,檔案可能截斷或壞掉(OSError)
```

暫存區寫滿時,完好的壓縮檔會被記成 `lumos-unscannable-archive` 命中,還附放行指令。指紋只看規則、檔名和內容,照指令放行之後,這支檔以後永遠不再打開。xz 那條路也一樣,`_evidence_xz_stream` 把 `OSError` 當成讀不到。寫 spool 的 `OSError` 應該往外丟,走「寫不進暫存」的沒掃。

## F4 zip 的檔尾註解和各項目註解沒看,也沒當成看不完
severity: minor
blocking: 否
引句:「fh.seek(-22 - len(z.comment), os.SEEK_END)」
依據: file: `scripts/leak_scan_guard.py:172`

`z.comment` 只用來核對結尾位置,`ZipInfo.comment` 完全沒讀。用 `zip -z` 把金鑰寫進註解,這道閘會回乾淨。計劃的〈照實講的限制〉沒有列這一項。這一條是讀碼判定,沒有實跑。修法是把註解也當一段內容交給工具,或補進限制清單。

## 證據包判讀
- 誤報: E6abc85572530, Ee0ae6b47a537, E116ac14d1678, E5b998905b84d, Ebab2f7b2186e, E514dc636a16b, Eff3526d1dd11, Eef2165b690e6, E6b431b73f293, E8170c37f1cfb, E6747f1a545e5, E1ac4793ac8c0, E267c14cc8833 理由:指到的行不是一般函式呼叫,就是用 `with` 開的檔;唯一長開的 `Batches.fh` 由 `_flush` 和 `close` 收掉。
- 誤報: Efd5da2dd1c6e 理由:這份改動沒有事件迴圈。
- E876b46d7022a(外部程序):新增的 git 與 gitleaks 呼叫都帶截止時間,沒找到問題。
- Ef346573f6e5f、Eec3e726527a6(熱路徑、記憶體):分批與解壓上限都在;分批本身的錯見 F1。
- 誤報: Ec13ee3166176 理由:沒有新增併行。

## 範圍與沒做到的
- 合併替身我實跑了四種(二進位選另一邊、文字衝突選自己這邊、只改權限、合併時新增二進位檔),都沒出現筆數對不上。
- 派工詞沒附固定席筆記,所以沒有逐條判。
- `r1-測試.patch` 沒有逐段讀,被刪或放寬的舊測試我沒核對。
- 沒有跑任何測試函式。
- 我的臨時目錄已照指定指令刪掉。

模型:claude-sonnet-5-6。總結:兩條 major(分批中途送出時誤報舊秘密、換掉 HOME 讓轉接腳本版的 gitleaks 每次都擋),兩條 minor。
