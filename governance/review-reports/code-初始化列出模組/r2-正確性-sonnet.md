severity: minor

我找不到會做出錯行為的洞。唯一的發現是健檢口徑跟載入程式在 `[]`、`{}` 上仍有落差,屬 minor。

### F1 健檢的「沒設測試平台」口徑對 `[]`、`{}` 仍跟載入程式不一致
severity: minor
blocking: 否
依據: repro: 在臨時 repo 放 `settings.gradle`、`build.gradle`,`.lumos/config.json` 寫 `{"test_profile": X}`,對修前與修後的 `scripts/lumos` 各跑 `_doctor_android_setup_lines` 與 `load_test_profile`。
引句:「return (plats is None or (isinstance(plats, dict) and not plats)) and not cfg.get("test_profile")」
歸因:有證據的原有漏查。這個落差在修前版就存在,修補沒有引入,也沒有擴大。修補只把空字串、False、0 對齊到載入程式。

輸入與結果(修前 eb75b6154 → 修後 fd51202bd):

| X | 修前健檢 | 修後健檢 | 載入程式 |
|---|---|---|---|
| `""` | 宣告不成立 | 不適用 | 走預設,無警告 |
| `false` | 宣告不成立 | 不適用 | 走預設,無警告 |
| `0` | 宣告不成立 | 不適用 | 走預設,無警告 |
| `null` | 不適用 | 不適用 | 走預設,無警告 |
| `[]` | 設定讀不了(TypeError) | 設定讀不了(TypeError) | 走預設,無警告 |
| `{}` | 設定讀不了(TypeError) | 設定讀不了(TypeError) | 走預設,無警告 |
| `"  "`、`"kotln-junit"`、`123` | 宣告不成立 | 宣告不成立 | 警告未知 test_profile |
| `["kotlin-junit"]` | 設定讀不了 | 設定讀不了 | 丟 TypeError |

- 走到哪一行:`_platform_decl_cfg` 的 `cfg.get("test_profile") in TEST_PROFILES` 先對 `[]` 或 `{}` 丟 TypeError(不可雜湊)。`_doctor_android_setup_load` 接到後回「設定讀不了」,根本走不到 `_platform_decl_unset`。載入程式的 `cfg.get("test_profile") or "csharp-xunit"` 則把它們當沒設。
- 修補的註解與計劃筆記寫「口徑跟載入一致」,對 `[]`、`{}` 這兩種寫法並不成立。實際影響只是健檢多印一行誤導的「設定讀不了」,不阻擋任何動作,所以給 minor。
- 這輪新增的測試沒有涵蓋 `False`、`0`、`[]`、`{}`。

### 三問

①原問題的修復效果:G1(空字串骨架被講成寫錯)已修復,G3(符號連結路徑)已修復。
- claim:init 在偵測不到技術棧時產的空白骨架,健檢不再叫它寫錯。
  - input:`{"test_profile": ""}` 加根目錄的 `settings.gradle`。
  - expected:不適用(None)。
  - before:印「設定檔的測試平台宣告不成立…」。
  - after:`None`。
  - comparison:`-k t_doctor_android_setup` 在修後 57 條全過。我把 `not cfg.get(...)` 手動改回 `is None` 的測試複本,新增的空白骨架那一條會紅;改壞複本未留存,這點是我另行確認的。
- claim:單平台專案從符號連結路徑進 repo,平台根印成相對的 `.`。
  - 修後測試那一條綠。我沒有另行重現修前的紅。程式面讀得通:`proot.resolve().relative_to(repo.resolve())` 對兩邊都先解析。repo 外的符號連結解析後觸發 ValueError,走回印絕對路徑的分支(G3 preserve),這點我靠讀程式確認,沒另跑。

②修補處的正常、錯誤與相鄰呼叫路徑:正常路徑仍成立。
- 打錯字、`"  "`、`123` 仍回「宣告不成立」。`platforms: {}` 加 `test_profile: null` 回「不適用」。
- 壞 JSON、清單形狀仍回「設定讀不了」(見上表)。
- 載入程式本身沒被改動。

③新發現(F1)的同一案例:修前、修後的結果相同,見 F1 表。

#### 本案特定鏡頭
- `_InitGradleScan` 的快取語意跟改前的閉包等價。
  - 只在第一次叫 `gradle_root()` 時掃,`layout_of` 以字典快取,所以只掃一次。`_init_gradle_root` 一律回字串,不會回 None,所以用 `_groot is not None` 判 scanned 與改前的 `bool(groot)` 等價。
  - 沒有舊名殘留:`_init_gradle_scan`、`_init_skeleton_done_lines`、`_gradle_nearest_root` 在 `scripts` 與知識庫都 grep 不到。
  - 改壞驗證:把 `scanned` 恆回 True,`t_init` 紅 1 條;把 `gradle_root` 的快取拿掉,`t_init` 紅 15 條。
- `_gradle_root_of` 換掉自寫函式後,tops 與模組歸屬不變。
  - `_gradle_dir_prefixes` 不含 rel 自己,深度上限 64 遠大於走訪上限 6。
  - 起點自己是建置根:改前 `""` 讓所有路徑都命中、tops 只剩 `""`;改後靠 `"" not in roots` 守住。
  - 起點不是建置根:改前探測「父層/x」,改後直接問 r 的祖先,兩者都只認嚴格祖先。
  - 模組歸屬:模組 m 找最近祖先建置根,沒有就歸 `""`,兩版一致。
  - 改壞驗證:拿掉 `"" not in roots and`,`t_gradle_layout_fs` 紅 1 條,測試抓得到。
- `test_profile` 的 false、0 現在判不適用,跟載入程式一致。`[]`、`{}` 不一致,見 F1。

#### 測試結果
`t_doctor_android_setup` 57 條、`t_gradle_layout_fs` 16 條都在修後全過。`t_init` 修後共 111 條全過,這是我對「修後 111 條綠」的核對。

### 圖譜鏡頭
這次沒附固定席筆記(鏡頭計算超時)。我只讀了修補差異裡的計劃筆記、驗證筆記、linter 精選目錄與 kotlin-idioms 的變更文字,沒有逐節點對照合約。
- 計劃筆記和驗證筆記的文字修正跟程式一致(小類別名稱、`_gradle_root_of`、`_init_skeleton_done` 直接印、空字串算沒設、只有空白算寫錯)。
- 計劃筆記寫「空字串算沒設」,沒提 `[]`、`{}`,對應 F1。
- 驗證筆記把「七列」改成「六列」,措辭與表是否相符我沒有核對,不影響行為。
- linter 精選目錄對基準檔變體後綴的補充屬文字更正,不涉及程式行為。

總結:全份最高 minor
