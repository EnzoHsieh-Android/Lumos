severity: major

**F1 入口在舊版 Python 上改用安裝時記下的那支,`LUMOS_PYTHON` 從此被靜默忽略**

severity: major

blocking: 是

引句:「版本低於 3.14、`PYTHON` 那支還在、而且這次還沒換過:用它重跑自己。」

- **輸入**:PATH 上的 `python3` 低於 3.14,使用者設了 `LUMOS_PYTHON`。值可以是另一支 3.14、相對路徑,或一支不合格的直譯器。
- **走到哪**:入口先用記下的 `PYTHON` 重跑自己,之後不管指令在不在清單上,都在 3.14 上跑原檔。主程式的 `_py_floor_gate` 看到版本夠,就直接 return,不會再讀 `LUMOS_PYTHON`。
- **壞在哪**:
  - 現在的合約是「有設就只認它,不合格就停下,不該被默默換成別支」。
  - 照設計,指定的那支 3.14 會被換掉,不合格的設定也不再擋。
  - 這影響所有指令,不只清單上的查詢,跟用詞定義的「跟沒有這個功能時一樣」矛盾。
- file: `scripts/lumos:203-212`(`_py_resolve` 的說明與 pinned 分支)
- file: `scripts/lumos:248-253`(版本夠就直接 return)
- **最小重現**:用第二版原型的入口與啟動檔,配 repo 現在的 `scripts/lumos`,HOME 指到臨時目錄,系統 `/usr/bin/python3` 是 3.9.6,跑 `--help`:

| `LUMOS_PYTHON` | 直接跑原檔 | 走入口 |
|---|---|---|
| `/nonexistent/py` | rc=2,印「擋下:需要 Python 3.14 以上」 | rc=0 |
| `relative/py` | rc=2 | rc=0 |
| `/usr/bin/python3` | rc=2 | rc=0 |

- 沒列在清單的 `--version` 配 `LUMOS_PYTHON=/nonexistent`,走入口同樣 rc=0。
- 驗收條款沒有一條涵蓋這個情況;S15 只測「改用記下的那支」和「記下的不在」。

**F2 掛鉤「先換新、入口才切換」只在安裝那一刻成立,之後會被舊來源蓋回去**

severity: minor

blocking: 否

引句:「所以安裝時掛鉤檔都換新了才改用新入口」

- **情境**:已經裝好新入口,之後主目錄切到舊版(正是入口要支援的情境)。接著在某個消費專案跑 `lumos update` 或 `init`。
- **走到哪**:入口改跑舊原檔。舊原檔把舊工具檔複製進專案,再從專案副本同步全域掛鉤。
- **壞在哪**:
  - 全域掛鉤退回舊版,入口卻還是新的。
  - 舊版 `_trusted_lumos` 只查入口檔和 `~/.local/bin`,不查原檔,就是設計自己說的「等於變鬆」。
  - 同一狀態下,舊原檔的 `lumos install`(不帶 `--force`)會把入口當成別人的東西,回 2;現在是回「已安裝」。
- file: `scripts/lumos:48093-48103`(`_sync_global_from_project` 從專案副本同步)
- file: `scripts/lumos:46404`(呼叫點)
- 這條是讀程式推得的,沒有實跑舊版。

**F3 S3「不開任何程序」跟瘦身工作區的現況互相矛盾**

severity: minor

blocking: 否

引句:「清單上每個指令配上每個允許的參數,應不寫任何檔、不開任何程序」

- **情境**:在瘦身過的工作區打任一清單查詢。
- **壞在哪**:〈查詢清單〉自己寫了「沒有事要補時只問 git」,問 git 就是開程序。S3 照字面在這種工作區會紅。測試如果只用完整的 fixture,就永遠碰不到這條路。條款應限定為「完整工作區」,或改成「除了證據補取問 git」。
- file: `scripts/lumos` 的 `_evidence_gate` 與 `_evidence_tree`(第一次要跑 git 才問)

**查過、沒發現問題的部分**

- **「追蹤裡有沒有一層屬於原檔」**:主程式模組層一旦開始執行,往外丟的例外一定經過它那一層;編譯期的 `SyntaxError` 沒有原檔層。`find` 裡沒包住的 `lstat` 遇到別的程序同時清舊,只會退回跑原檔,結果仍正確。
- **清舊的 3 份**:剛存的那份修改時間最新,而且程式物件已經在記憶體裡。3 次不同 `PYTHONHASHSEED` 編出來的指紋相同,同時第一次跑不會分裂成多份。
- **重跑記號**:3.14 上的主程式會把 `LUMOS_REEXEC_PYTHON` 拿掉,子程序不繼承;改跑原檔前入口也會拿掉。沒找到無限重跑的路。
- **管線與離開碼**:`--help | head -c 1` 兩邊離開碼相同,`--help` 輸出剛編好與讀快取兩次都跟原檔相同。
- **掛鉤呼叫的指令**:看到的有 `impact`、`deploy-verify`、`dispatch-lens`、`lint-new`、`enforcement`,都不在清單上。只認第二行不會誤認主程式自己。
- **固定席筆記**:
  - `lumos-cli-lifecycle` 的 re-inject 合約:這份設計不動紀律區塊注入,不影響。
  - `bound-tests-gate`:只在簽章清單多一行,閘的判定不變。
  - `測試共用主程式`:抽出編譯共用函式是行為不變的重構,由原型之外的既有測試把關,我沒有跑。
  - `hook信任邊界`:影響見 F2。

實驗用的臨時目錄 `/tmp/lumos-seat-work/唯讀查詢讀編好的主程式/正確性-sonnet` 已刪。中途有一支我自己開的分析指令跑太久轉到背景,已停掉。

總結:最嚴重是 major(F1,`LUMOS_PYTHON` 被靜默忽略),blocking 1 條。
