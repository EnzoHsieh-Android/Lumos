severity: minor

審查範圍是 `scripts/shared_build.py`、`scripts/test_lumos.py`、`scripts/lumos` 的簽章清單和新測試分檔,只判跟既有做法一不一致。下面兩條都是 minor,沒有引入第二種做法,也沒有跨層直呼。

## 第一問:分層與依賴方向

**對齊。**

- 執行器用檔案路徑載入主程式旁的兄弟檔。原本的 `_load_push_queue` 抽成 `_load_sibling`,舊名保留當薄包裝,沒有另起一套載入法(`scripts/test_lumos.py:799`、`:808`)。
- `_share_build` 的守門(只在工具鏈本體、而且有那支檔)和出錯不擋測試的寫法,跟 `_full_suite_queue` 同一種(`scripts/test_lumos.py:778-796`、`:815-828`)。
- `shared_build.py` 不匯入主程式,也不匯入執行器,依賴方向是單向的。
- 加進 `ANCHOR_FILES`、不進 `_VENDORED_TOOLKIT`,跟 `push_queue.py` 一樣(`scripts/lumos:48506`、`:45584`)。
- 新測試分檔叫 `test_shared_build.py`(不帶編號),符合分檔檔頭寫的規定(`scripts/suite_split.py:34`)。

## 第二問:命名與錯誤處理

**大致對齊,兩處不一致。** 檔頭授權行、環境變數 `LUMOS_TEST_*` 的命名、`subprocess.run(..., check=False, encoding="utf-8", timeout=…)`、測試暫存的 `gctl-` 前綴、`_SrcOnly` 略過法,都和鄰居一致。

### 1. 命令列進入點不照鄰居的形狀

`push_queue.py`、`suite_split.py`、`cloud_run.py` 都是 `main(argv=None)` 加 `argparse`,檔尾用回傳值當離開碼。`shared_build.py` 沒有 `main`,直接拆 `sys.argv` 傳進 `_build`,失敗靠函式裡的 `raise SystemExit("訊息")`。它是只給自己叫的子程序入口,而且同一支檔還要當 `usercustomize` 載入,啟動成本要低,所以影響小。

引句:「print(_build(*sys.argv[1:]))」
file: `scripts/shared_build.py:166`
對照 file: `scripts/push_queue.py:196`
severity: minor
blocking: 否
依據: file: `scripts/cloud_run.py:876`

### 2. 有沒有共用,靠訊息開頭的中文字判

`start()` 和 `_share_build` 回一句人話,彙總端再用開頭幾個字判斷是不是沒共用。產生端分在 `shared_build.py`(149、153 行)和 `test_lumos.py`(822、824、828 行),判斷端在 `test_lumos.py:1012`。改了任何一邊的措辭,彙總就會安靜地不印。鄰居是用回傳值本身表示狀態(`acquire` 回鎖或 `None`)或丟專屬例外(`SplitError`),訊息只給人看。

引句:「if why.startswith("不共用"):」
file: `scripts/test_lumos.py:1012`
對照 file: `scripts/push_queue.py:137`
severity: minor
blocking: 否
依據: file: `scripts/suite_split.py:38`

## 第三問:第二種做法

**對齊。**

- 全 `scripts/` 找不到既有的編譯結果共用、`usercustomize` 或 `PYTHONUSERBASE` 做法,所以這是新機制,不是跟舊做法並存的第二套。
- 測試裡既有的 `_load_lumos_inproc` 和 `_CHILD_BODY_DRV` 是「把主程式載成模組」,用途不同,沒有被取代或複製(`scripts/test_lumos.py:379`、`:413`)。
- `shared_build.py` 用 `open(...).read()` 而不是鄰居的 `read_bytes()`。這支檔會在每支子程序啟動時載入,不匯入 `pathlib` 合理,不算另一套做法。表態記錄附的 `.read()` 候選張力我不另開發現。
- 表態記錄沒有 `status=tension` 的題,沒有四欄要核對。

不對齊共 2 條,其中 major 0 條。

本席唯讀,沒有改被審 repo,沒有建臨時目錄,也沒有跑測試。
