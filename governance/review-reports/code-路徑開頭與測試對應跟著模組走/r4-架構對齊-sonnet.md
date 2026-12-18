severity: minor

沒有附加段(派工詞尾端沒有固定席節點段,也沒有目標架構段)。

## F1
severity: minor
blocking: 否 排序鍵對路徑物件還是對字串,跟鄰居不是同一套,但結構沒有引入第二種做法。

- 位置:`scripts/lumos` 的 `_detect_test_dir_srcset` 內層函式 `_first`,`key=lambda c: (c[0], str(c[2]))`。
- 鄰居:同檔 `_detect_test_dir` 舊路徑對候選用 `sorted(d for d in repo_root.rglob(p) ...)`,排的是 `Path` 物件。`Path` 逐段比,字串逐字元比,兩者在名字帶 `-` 時順序不同。
- 重現:模組 `app` 與別名 `app-x` 的路徑 `app/src/test`、`app-x/src/test`。
  - `Path` 順序是 `app` 在 `app-x` 前,因為段 "app" 小於 "app-x"。
  - 字串順序是 `app-x/...` 在 `app/...` 前,因為 `-` 是 45,小於 `/` 的 47。
  - 新測試的別名 `app-x` 案例正是靠這點,期望 `app-x/src/test`。
- 為什麼只列 minor:
  - 同一函式尾端的 `names_all = sorted(str(c[2].relative_to(repo_root)) ...)` 本來就用字串,同函式內已有字串鍵。
  - 說明與計劃都寫明「照路徑字串排序」。
  - 這是舊路徑沒有的情境(同一模組同名字的符號連結別名),不是換了一套選法。

引句:「同一個模組同一個名字可以有兩個候選(符號連結的別名解出來落在同一個模組):先比名字順位、再比路徑字串,不靠磁碟列出的順序」

## 四問

**1. 分層與依賴方向:對齊。**
- 修補沒有新增呼叫關係,只改 `_srcset_test_dir_cands` 的回傳形狀和 `_first` 的取法,且都在 `_detect_test_dir_srcset` 這一層內部。
- `_detect_test_dir` 仍是先走 srcset、回 `_DETECT_TEST_DIR_OLD` 才走舊路,方向沒變。
- 佐證 file: `scripts/lumos:30975` 與 `scripts/lumos:31008`。

**2. 命名與錯誤處理:大致對齊,一處 minor(見 F1)。**
- 回傳三元組用 `c[0]`、`c[1]`、`c[2]` 位置取值。鄰近的 `_srcset_near_mods` 回兩值且呼叫端解包(`near_mods, any_in = ...`),所以位置取三值和鄰居的解包寫法略有出入。
- 不列 finding 的理由:原本就是 `c[0]`、`c[1]` 位置取值,只是多一格;函式說明已寫明三個值各是什麼。純風格偏好不列。
- `_spec_path_said` 的內層函式叫 `line(k)`,鄰居 `scripts/lumos:26557` 的 `_line(r)` 帶底線,同檔其他內層函式如 `whole`、`trigrams` 不帶,命名在專案裡兩種都有。與 `_lens_spec_cap_lines` 一帶的縮短寫法同為「先算整行、太長就少列」,結構一致。
- 引句:「行尾寫實際支數、不照鄰近兩行「(只列前 20 篇)」寫常數:這裡整行上限會讓實際列的少於 20,寫常數會跟看到的對不起來。」(原文含「」,僅作說明引述,不當逐字引句。)

**3. 有沒有第二種做法:沒有。**
- 「不靠檔案系統列出順序」的做法與舊路徑 `sorted(...)` 目的相同。只是這裡因為要先比名字順位,改成在 `min` 的鍵裡處理,而不是排序整份清單。
- 理由寫在 `_first` 內的註解和 `_srcset_test_dir_cands` 的說明裡(「順序不保證(挑的時候呼叫端自己比)」)。
- 理由成立:要比「名字在設定裡的順位」就沒辦法只靠路徑排序。

**4. 落點:合理。**
- 改動只在 `scripts/lumos` 的這兩個函式、`scripts/test_lumos.py` 的 `t_guard_scaffold_module_dir` 與 `t_spec_path_skipped_said`、計劃筆記、`Systems/派工鏡頭.md`。
- 說明文字都放在各自家裡。
- 新測試的符號連結用 `_os.symlink(...)`,與同函式 `test_lumos.py:23137` 同一寫法;檢查點名稱延續 "S5 …"、"S3 …" 前綴,與鄰居一致。

引句:「行尾那句也算進整行上限:名字剛好放滿、還要加行尾那句時再少列一支」
引句:「同模組同名字有兩個候選(別名 {alias}):照路徑字串排序取第一個,不看磁碟列出的順序」

不對齊共 1 條,其中 major 0 條。

最嚴重等級 minor,blocking 共 0 條。

我沒有建臨時目錄,也沒有改被審 repo 的任何檔,所以 `rm -rf /tmp/lumos-seat-work/code-路徑開頭與測試對應跟著模組走/架構對齊-sonnet` 沒有東西可刪。
