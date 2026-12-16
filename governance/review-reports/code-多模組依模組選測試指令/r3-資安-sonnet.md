severity: clean

這輪修補的三處我都實跑或讀程式驗過,沒找到能利用的洞。

**1. 訊息消毒:已看,無**
- 我把 `_module_cmds_show` 對 U+0000 到 U+10FFFF 的每個碼位都跑了一遍(排除代理字元)。
- 輸出裡原樣留下的,只剩 1769 個組合記號,類別 Mn 1756 個、Me 13 個。其他控制字元、Cf、Zs、Zl、Zp、Co、Cn 都被換成空格或 `\uXXXX`。
- 組合記號是會疊在前一個字上的字,不是控制碼,也沒有一般空白的外觀,所以不能用來偽造新的一行。
- 我實跑 `"x\n擋下:偽造 \x1b[31m\u2028y"`,結果是 `'x 擋下:偽造  [31m y'`。換行、ESC、U+2028 都變成空格,訊息只剩一行,擋下行也無法偽造。
- 超出基本平面的字用 `wide=True` 轉成 8 碼 `\UXXXXXXXX`,「4 碼字後面接數字」與 5 碼寫法的混淆不再存在。
- U+00A0、U+3000、U+2000 到 U+200A 這類像空白的字,由 `_module_cmds_blanks` 補進 `extra_chars`,不會留成原樣。
- 順序是先截斷消毒、再跳脫,不會把一個 `\uXXXX` 從中間切斷。

**2. 探測改成查不到建置檔才問原因:已看,無**
- 我逐種資料夾狀態推過:
  - 權限 000、400、上層沒有進入權限:`os.stat` 丟 EACCES,轉成「讀不到資料夾」。
  - 資料夾不存在、路徑中間是檔案、名字太長、建置檔名是繞圈的符號連結:講「沒有建置檔」。
- 兩種結果都會設 `module_cmds_error`,那個平台的綁定測試一律判證不出。沒有任何路徑讓表有錯卻回 `(norm, None)`,閘不會安靜落回預設指令。
- 權限 311 這類能進不能列的資料夾,因為建置檔拿得到,現在照常通過。
- 上層資料夾有進入權限但沒有讀取權限時,`_module_cmds_disk_issue` 列目錄仍會丟錯,結果是多報「讀不到資料夾」。這是誤擋、不是漏擋,不算洞。
- 符號連結仍由 `_module_cmds_disk_issue` 的 `lstat` 檢查擋下,這輪沒動到。

**3. 索引快取鍵改絕對路徑:已看,無**
- 鍵是 `(abspath(root), plat)`。同一份快取只活在一次執行裡,不跨程序、不落檔,所以不會有跨專案共用索引的路徑。
- 相對根 `.` 以前會讓兩個專案撞同一個鍵,這輪反而修掉了。
- `_BtTails(cache)` 只是把賦值移進建構子。
- 我確認 `scripts/lumos` 裡的 `_BtTails` 呼叫端只有 `_spec_gate_judge_items` 一處,沒有漏掉的。

**四類逐一檢查**
- 提示注入:已看,無。外來字串進訊息前都經過消毒,見第 1 點。
- 讀寫與執行越界:已看,無。
  - 模組指令表的指令字串交給 shell,是設定檔本來就有的 `run_cmd` 信任模型。
  - `{method}` 一律經 `_posix_fill_in_quote_context` 或 `_cmd_arg_quote` 跳脫,這輪沒改。
  - 我用 grep 掃整份 patch,沒找到新增的密鑰、信箱或可被覆蓋的下載網址。
  - 筆記裡的網址只是依據引用。
- 非刻意一步繞過:已看,無,見第 2 點。
- 附加的固定席筆記:派工詞寫明沒附到。

**看過的檔**
- file: `README.en.md`:只改多模組已知問題那一行說明,無風險。
- file: `README.md`:同上,中文版。
- file: `docs/.canary-log.jsonl`:帳本新增行,含引用網址,沒有密鑰。
- file: `docs/.governance-log.jsonl`:帳本行,沒有密鑰。
- file: `docs/lumos-toolchain-knowledge/Issues/人裁run_cmd事前檢查漏擋與測試綁定的邊角.md`:筆記文字,沒有可執行內容。
- file: `docs/lumos-toolchain-knowledge/Issues/多模組專案只能設一條測試指令.md`:Issue 狀態更新。
- file: `docs/lumos-toolchain-knowledge/Projects/Android多模組支援總路線_計劃.md`:計劃文字。
- file: `docs/lumos-toolchain-knowledge/Projects/多模組依模組選測試指令_計劃.md`:計劃與依據來源表,網址都是引用,沒有密鑰。
- file: `docs/lumos-toolchain-knowledge/Systems/bound-tests-gate.md`:系統節點說明。
- file: `docs/lumos-toolchain-knowledge/Systems/gradle模組認法.md`:說明文字。
- file: `docs/lumos-toolchain-knowledge/Systems/guard-kill.md`:說明文字。
- file: `docs/lumos-toolchain-knowledge/Systems/test-profile-multiplatform.md`:說明文字。
- file: `docs/lumos-toolchain-knowledge/Systems/代碼審修正關卡.md`:說明文字。
- file: `docs/lumos-toolchain-knowledge/Systems/棧別提問表態閘.md`:說明文字。
- file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md`:說明文字。
- file: `governance/anchor-baseline.json`:雜湊基準更新,沒有可執行內容。
- file: `governance/replay/多模組依模組選測試指令/verdict.json`:判定檔,沒有可執行內容。
- file: `scripts/lumos`:本輪重點。我讀了 `_module_cmds_show`、`_module_cmds_blanks`、`_module_cmds_dir_probe`、`_module_cmds_key_issue`、`_ModuleCmdCache`、`_module_cmd_items`、`_BtTails` 與命令展開,並實跑全碼位消毒掃描。
- file: `scripts/test_lumos.py`:用 grep 掃修補差異,沒有 `os.system`、`shell=True`、`rmtree`、環境變數覆蓋或家目錄寫入;完整測試全文沒有逐行讀。
- file: `skills/lumos-project-notes/reference.md`:文件更新,沒有可執行內容。

鎖檔 `6699fcfa6e27d37a867776e9fdd48bb92434f10ccf2d8414a170b1756a637da3.json.warming` 我沒有檢查也沒有刪。我自己的臨時目錄已清掉。

最高等級 clean,共 0 條。
