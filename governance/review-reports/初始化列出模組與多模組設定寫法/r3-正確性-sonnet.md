severity: minor

這一版的修補我都實跑過。判適不適用的五步、設定讀不了與宣告不成立、表有錯那一行、b 的判定、c 的前提、單元測試資料夾的判法、截長,對 S3 平台根各列與 S5 健檢各列推算,結果跟預期值表一致。沒有「照規則算出來跟表上不一樣」的列,也沒有修補把原本對的東西改壞。

實跑對象:
- 設定檔判讀:`_platform_decl_cfg`、`_platform_declares`、`load_platforms`,餵 20 種設定檔(`{}`、壞 JSON、`[]`、`null`、`test_profile` 打錯或寫成清單、`platforms` 兩個 `csharp-xunit` 缺預設、`kotlin` 加 `web`、`root` 寫成 123、深層巢狀)。
- 表有錯那一行:`_module_cmds_error_why`。
- 單元測試資料夾:`_srcset_name_kind` 加 `_SRCSET_SURE_TEST_NAME_RE` 對 21 個名字。
- 截長:`_esc_clean`。

以下 3 條都是文件精度與歧義,不會讓照字面實作做出錯的行為。

### c1 b 的候選路徑要「從 repo 根算起」,但沒說平台根的相對路徑從哪來
severity: minor
blocking: 否
引句:「候選寫成從 repo 根算起的路徑:平台根不是 `.` 時前面接上平台根,因為 `root` 這個設定是從 repo 根寫起的」
問題:`load_platforms` 回來的平台資料裡,`root` 是已解析的絕對路徑(`(repo_root / root_str).resolve()`),原字串不留。實驗結果如下。
- `root: "./apps/"` 回 `/private/tmp/.../apps`,而 `repo_root` 是 `/tmp/...`。macOS 的暫存目錄是符號連結,兩者差一層。
- 若實作者拿平台資料的 `root` 去 `os.path.relpath(…, repo_root)`,得到 `../../private/tmp/.../apps/android`,跟 S5 預期的 `apps/android` 不同。
- 若改拿設定檔原字串,`"apps/"` 會接成 `apps//android`。

單平台時 `root` 就是 `repo_root` 本身,不受影響。
證據:實跑 `load_platforms` 印 `p["platforms"]["k"]["root"]`,在 macOS 暫存目錄下重現。
建議:補一句「相對路徑用 `平台根.relative_to(repo_root.resolve())` 算,算不出來(指到 repo 外)時改印設定檔裡 `root` 的原字串」。

### c2 步驟 3 與步驟 4 對「profile 不是字串」的處理互相打架
severity: minor
blocking: 否
引句:「其餘(最外層不是物件、profile 名字不認得或不是字串、平台那一格不是物件)→ 回一行「設定檔的測試平台宣告不成立」」
問題:`test_profile: ["x"]` 或 `platforms.a.profile: ["x"]`(清單或物件)會讓 `_platform_decl_cfg` 丟 `TypeError`,所以先落在步驟 3,印「設定讀不了(TypeError)」。步驟 4 把「不是字串」也寫成印「宣告不成立」。照步驟順序走結果是確定的(步驟 3 贏),但步驟 4 的括號會讓人以為清單型的 profile 印的是另一句。真正落在步驟 4 的「不是字串」只有數字、布林這類。
證據:實跑 `probe("tp list")` 與 `probe("platform profile list")`,兩者都回 `('EXC', 'TypeError')`;`test_profile: 123` 這類不丟例外,回 `None`。
建議:步驟 4 的括號改成「profile 名字不認得(含數字、布林這類不丟例外的非字串)」,並註明清單、物件型的 profile 走步驟 3。

### c3 `platforms` 寫了但不是物件、以及 `run_cmd` 全是空白,兩種輸入規則沒講到
severity: minor
blocking: 否
引句:「設定檔最外層是物件、`platforms` 沒寫或是空的、`test_profile` 也沒寫(或是 null)→ `None`」
問題:
- `{"platforms": ["x"]}` 或 `{"platforms": "x"}`,沒寫 `test_profile`。`_platform_decl_cfg` 回 `None`,`load_platforms` 當 C# 預設。`platforms` 不是「沒寫或空的」,所以落進步驟 4 的「其餘」,但那串括號沒列到這種形狀。實作者可能印「不成立」,也可能回 `None`,預期值表沒涵蓋。
- c 的前提寫「`run_cmd` 是非空字串」。`"  "`(全空白)算非空字串,但 `_module_cmds_check` 用 `.strip()` 判空。含空白的 `run_cmd` 沒有表時,c 照判,表有寫時載入已記成表有錯。兩處的「空」口徑不同。
證據:實跑 `probe("platforms list")` 與 `probe("platforms str")`,兩者都回 `decl` 為 False;`load_platforms` 讀 `run_cmd: "  "` 照單全收。
建議:步驟 4 的括號加上「`platforms` 不是物件」;c 的前提改成「`run_cmd` 去掉空白後非空」。

總結:共 3 條,blocking 0 條。

暫存目錄 `/tmp/lumos-seat-work/初始化列出模組與多模組設定寫法/r3-正確性` 已刪。
