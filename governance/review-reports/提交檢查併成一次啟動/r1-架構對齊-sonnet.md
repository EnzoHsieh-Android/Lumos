severity: major

不對齊共 5 條,其中 major 3 條。我只讀了原始碼與圖譜,沒跑實驗,沒改 repo,也沒建任何臨時檔。下面的 `scripts/lumos` 行號以目前工作樹為準。

**四問的回答**

1. **分層與依賴方向**:掛鉤只呼叫、判定留在主程式,這個方向跟現況一致。偏掉的有兩處:掛鉤多了一套「挑 3.14」的規則(F1);指令分派跑到 `main()` 外面(F3)。
2. **命名與錯誤處理**:
   - 回條 `LUMOS-COMMIT-CHECKS pass|block` 跟 `LUMOS-HOOK-API:` 的前綴式寫法一致(`scripts/lumos:94562`)。
   - 訊號編號換算成 128 加訊號編號,跟 `_lint_wt_on_term` 一致(`scripts/lumos:54494`)。
   - 「擋下:」開頭一致,但少了出口說明(F5)。
   - 訊號接法跟既有 helper 不同(F2)。
3. **第二種做法**:有三處,即 F1、F2、F3。
   - `os.fork`、`os.pipe` 在主程式裡沒有先例,屬於必要的新機制,不列。
   - 用讀原文找字樣判新舊有先例(`scripts/hooks/pre-push:1134-1153`),不列。
4. **落點**:只寫一篇不夠,建議另開一篇(F4)。

## F1 掛鉤自己用 shell 判定 3.14,是第二套挑直譯器的規則
severity: major
blocking: 是
引句:「快速問到 Python:先用既有的 `_lumos_any_python` 找到一支」
file: `docs/lumos-toolchain-knowledge/Systems/python直譯器選擇.md:16` 既有決策寫明找 3.14 只有 lumos 裡那一份,掛鉤只負責找任何版本的 python 把 lumos 叫起來。
file: `scripts/hooks/pre-commit:135-145` 現在是叫 `lumos python-path`,再用 `-c` 驗它回的那支。

1. 設計讓掛鉤自己決定 `LUMOS_PYTHON` 怎麼算數、版本夠不夠、用哪個路徑。這些規則現在在 `_py_resolve` 與 `cmd_python_path`(`scripts/lumos:116824`)。
2. 之後那邊改判準,例如下限版本或 `LUMOS_PYTHON` 的合格條件,掛鉤這份不會跟著動。
3. 計劃沒有提到它在翻這條既有決策,也沒寫為什麼這裡可以例外。
4. 建議二選一:
   - 不做 shell 端的判定,直接用 `_LUMOS_ANY_EXE` 啟動 `commit-checks`,交給既有的 `_py_floor_gate`(`scripts/lumos:246-263`)換成 3.14。要另外處理兩件事:找不到 3.14 時的訊息,以及舊版 python 會多編譯一次。
   - 保留快速問法,但在計劃與 `Systems/python直譯器選擇` 明寫這是例外與原因,版本下限加一支跟 `_PY_FLOOR` 對齊的守衛測試。

## F2 訊號處理自己寫一套,沒用既有的安裝 helper
severity: major
blocking: 是
引句:「母程序開子程序前記下 SIGINT、SIGTERM、SIGHUP 原本的處理方式,子程序先還原再跑。」
file: `scripts/lumos:104156` `_situation_rule_handlers_install` 會略過進來前就設成忽略的訊號,回傳原處理器供還原。
file: `scripts/lumos:55764` 部署驗收已直接重用它,註解寫明 nohup 那種忽略的不動。

1. 在 nohup 或背景執行下提交,SIGHUP 或 SIGINT 進來前是忽略。現在掛鉤裡的每道檢查繼承忽略,收到訊號也照跑完。
2. 照字面實作,母程序對三種訊號一律接手:轉給子程序,還原成系統預設,再殺自己。原本被忽略的訊號會讓提交中斷,跟現在不同。
3. 建議母程序直接用 `_situation_rule_handlers_install` 裝處理器,子程序照它回傳的表還原。收到訊號後「用同一個訊號結束自己」可以保留。
4. S7 與預期值表沒有進來前就忽略訊號的案例,建議補一條。

## F3 在 `_cli` 第一行分流,是指令分派的第二種接法
severity: major
blocking: 是
引句:「它在 `_cli` 的第一行就分流,不進指令解析」
file: `scripts/lumos:119283-119286` `_cli` 的說明寫明分派函式維持叫 main,精簡版產生器靠這個形狀刪指令。
file: `scripts/lumos:118661-118664` 給掛鉤用的 `python-path`、`hook-api` 都走 `add_parser` 加 `args.cmd`。
file: `scripts/slim-gen.py:74-96` 可達性的根包含模組層陳述式,所以 `_cli` 呼叫到的函式一律保留。

1. `if __name__` 那行呼叫 `_cli`,`_cli` 又呼叫 `_commit_checks_fork`,產生器因此一定保留這支函式。
2. 精簡版的保留清單沒列 `commit-checks` 時,`add_parser` 那段會被刪,但 `_cli` 裡的分流刪不掉。精簡版仍接得到這個指令,裡面再去呼叫它已經沒有的子指令。
3. 既有分派可以直接用:在 `main()` 裡照 `args.cmd == "commit-checks"` 分派,子程序換好 `sys.argv` 後再呼叫一次 `main()`。`main()` 開頭的環境清理可以重複執行。
4. 如果一定要在解析之前分流,例如為了讓母程序不載入測試品質配套,計劃要寫出理由,並讓產生器認得這個分流、把它一起刪掉,附守衛測試。

## F4 落點只寫「每支檔有家」不夠
severity: minor
blocking: 否
引句:「lands_in:
  - Systems/每支檔有家」
file: `docs/lumos-toolchain-knowledge/Systems/每支檔有家.md:6` 它的 responsibility 是程式檔歸屬與寫回落點的檢查。
file: `docs/lumos-toolchain-knowledge/Systems/cochange-guard.md` `scripts/hooks/pre-commit` 的家另外還有 `delguard`、`筆記內容閘`。

1. 併跑是五道檢查共用的啟動、隔離、回條與中斷機制,不屬於歸屬檢查的職責。
2. 寫進那篇之後,改併跑的人查 `delguard` 或筆記形狀時看不到它。
3. 建議另開一篇 Systems(例如「提交檢查啟動」),`about_code` 列 `scripts/hooks/pre-commit` 與 `scripts/lumos`,responsibility 寫明不管各道檢查的判定。`lands_in` 加上它,`每支檔有家` 只留一句連結。

## F5 新的擋下訊息沒有給出口
severity: minor
blocking: 否
引句:「離開碼與單獨重跑的指令,回 1。」
file: `scripts/hooks/pre-commit:152-156` 找不到 3.14 的擋下訊息附出口與 `--no-verify` 的後果,日期引號、格式、沒動圖譜三道也都有。

1. 檢查程式自己壞掉時,每次提交都會擋下。照字面實作,訊息只有原因和重跑指令。
2. 建議比照既有格式,補一行真的要先過時用 `git commit --no-verify`,並說明會記進跳過帳。

**固定席節點逐條判**

| 節點 | 判斷 |
|---|---|
| `python直譯器選擇` | 受影響,見 F1。 |
| `cochange-guard` | 不影響:第 1 道仍丟掉標準錯誤、不擋。 |
| `delguard` | 不影響:仍只提醒,15 秒期限在函式內起算。 |
| `筆記內容閘` | 不影響:逐次那段保留,上線點標記字樣仍在掛鉤裡。 |
| `hook信任邊界` | 不影響:母程序不叫外部指令,子程序照走 `main()` 的 PATH 清理,掛鉤的 PATH 清理段不動。 |
| `bound-tests-gate`(★INVARIANT★) | 不影響:推送掛鉤與 `code-loop check` 都不改。 |
| `vendored測試套件在消費端假紅` | 不影響:沒動 vendored 清單或測試套件的部署方式。 |
| `每支檔有家` | 判定行為不影響,落點問題見 F4。 |
| 超出上限只列名的那些 | 我沒逐篇打開,不判。 |

**總結**:最嚴重是 major,共 3 條要擋(F1 第二套直譯器規則、F2 沒用既有訊號 helper、F3 第二種指令分派);另有 2 條 minor。不對齊共 5 條,其中 major 3 條。
