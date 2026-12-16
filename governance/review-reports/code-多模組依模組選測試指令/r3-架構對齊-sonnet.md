severity: minor

我沒讀同資料夾的席報告與收貨紀錄。固定席筆記與「目標架構」段沒附到(LUMOS-LENS 寫鏡頭計算超時)。以下只按 patch 與 repo 現況對照。

## 問 1:分層與依賴方向——對齊

- `_module_cmds_blanks` 放在 `_module_cmds_show` 正上方,只呼叫 `unicodedata`,只被 `_module_cmds_show` 呼叫。這跟同區塊其他 `_module_cmds_*` 小工具(`_module_cmds_listdir`、`_module_cmds_disk_issue`)的位置與依賴方向一樣。file: `scripts/lumos:7059`
- `_module_cmds_show` 呼叫既有的 `_out_clean` 與 `_kill_esc`,沒有繞過去自己做。file: `scripts/lumos:7084`
- `_module_cmds_dir_probe` 改到 `_gradle_has_build` 為 False 之後才叫,仍在 `_module_cmds_key_issue` 的同一個 `try`,例外由同一個 `except OSError` 轉成「讀不到資料夾」。層次沒變,沒有跨層直呼。file: `scripts/lumos:7138`
- `_module_cmd_items` 的索引鍵改用 `os.path.abspath`,跟同一組快取裡 `dirs` 那本與警告記號的根用絕對路徑一致。file: `scripts/lumos:7218`
- `_spec_gate_judge_items` 改成 `_BtTails(cache)`。file: `scripts/lumos:17565`

## 問 2:命名與錯誤處理——大致對齊,有兩處對不上

- 命名:`_module_cmds_blanks` 沿用 `_module_cmds_` 前綴,`mc_cache` 沿用原欄位名。
- 跳脫呼叫:`_kill_esc(..., wide=True, hidden=True)` 成對帶。我另查全檔帶 `hidden=True` 的呼叫,沒有只帶 hidden 沒帶 wide 的,所以這一處跟全檔一致。file: `scripts/lumos:9456`、`scripts/lumos:16372`
- `extra_chars` 傳法:既有呼叫端傳的是常數字串(`_LENS_NAME_MARK_CHARS`),這次傳的是當場算出來的字串。參數用法一樣,只是來源不同。file: `scripts/lumos:85171`
- 探測的 errno 判法:函式內 `import errno`、用 `e.errno` 比對,寫法跟鄰居一致;不一致處見下面第二條 finding。

## 問 3:第二種做法

- `_BtTails` 與 `_BtReasons` 現在是同一種給法:都是建構時給 `mc_cache=None`。全檔沒有留下 `tails.mc_cache =` 這種建好後賦值的寫法,所以這一項已收斂。file: `scripts/lumos:88033`
- 快取鍵的組法:abspath 配 `(根, 平台)` 與同檔 `dirs` 那本(`(abspath(root), 相對資料夾)`)是同一種。file: `scripts/lumos:7218`
- `_module_cmds_blanks` 與既有「像空白」的判定:它沒有重做 `_PQ_BLANK_LOOKALIKES`,那張表照舊只列七個非 Zs 的字(盲文空白、物件替代等),兩者不重疊。它是檔內第二處「Zs 且不是 U+0020」的判定,見下面第一條 finding。

### finding:module-cmds-blanks-zs-second-site
severity: minor
blocking: 否
依據: file: `scripts/lumos:14171`
引句:「return "".join(c for c in t if c != " " and unicodedata.category(c) == "Zs")」
- 既有:`_pq_invisible_over_limit` 內聯寫 `unicodedata.category(c) == "Zs" and c not in ("\u0020", "\u3000")`,把 Zs 當「特殊空白」計數。全檔沒有共用的 Zs 判定函式。
- 這次:另開 `_module_cmds_blanks`,判法是 `category == "Zs"` 且不是 U+0020,把 U+3000 也算進去。
- 不一致在哪:現在檔內有兩處各自內聯的 Zs 判定,例外清單不同(題目檢查放行 U+3000,這裡不放行)。這個差異有理由(輸出跳脫要讓全形空白看得見,題目檢查要讓它合法),但程式裡沒有指向對方的註解,下一個人會問「該不該兩處對齊」。patch 註解只講了為什麼不併進 `_PQ_BLANK_LOOKALIKES`,沒講跟 14171 的關係。
- 歸因:有證據的修復回歸。修前版本沒有這支函式,是這一輪才新增。

### ⚠ 交編排者:probe-errno-tolerance-vs-neighbors
依據: file: `scripts/lumos:54490`、file: `scripts/lumos:85318`
引句:「if e.errno not in (errno.ENAMETOOLONG, errno.ELOOP):」
- 鄰居自己就不一致,我不判 severity。`_pa_open` 對「問不到存不存在」的處理是:非「沒有」的 OSError 一律回 block,連 ELOOP 與路徑太長也算讀不了。file: `scripts/lumos:54494`
- `_repo_walk_lstat` 系列只在讀端明確傳 `too_long_missing=True` 時,才把 ENAMETOOLONG 當不存在,ELOOP 不在其內。file: `scripts/lumos:85318`
- 這次的 `_module_cmds_dir_probe` 預設把 ENAMETOOLONG 與 ELOOP 都當「沒有建置檔」,其他 OSError 往外丟,等於第三種預設值。
- 專案沒有統一的「分辨沒有與讀不到」入口可對。這次的容忍有就地說明(繞圈的符號連結但資料夾本身進得去),所以我不判它是引入第二種做法,只標出三處語意並存。
- 歸因:有證據的原有漏查(`_pa_open` 與 `_repo_walk_lstat` 的差異修前就在)。這次的容忍清單是 r3 修補新增。

不對齊共 1 條(另有 1 條 ⚠ 交編排者),其中 major 0 條
