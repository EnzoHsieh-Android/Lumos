severity: clean

我讀過 scripts/lumos、check.py 的程式部分,以及測試檔裡會執行到的程式碼。筆記和設計審卷證只掃過有沒有寫進密鑰、信箱或可執行的指令。本案特別注意的五項各有一段對照紀錄,都沒有找到可利用的洞。

## 對照紀錄(不是發現)

**① 提示注入:已看,無。**
- 新增的 `CHOICE_KILL_HINTS` 是程式裡寫死的每類一句。lumos 讀它的路徑跟既有的 `CHOICE_TIERS` 是同一條,並由 `choice_tables` 自檢鍵和非空字串。
- 讀表用的是照 lumos 真實位置找的那份規則包,不是被審專案裡的複本。引句:「CHOICE = Path(__file__).resolve().parent.parent / "kotlin-choice"」。
- 感染觀測的結果欄位(`infect_why`)是封閉集合,對不上的記「套不上」。引句:「c["infect_why"][_CHOICE_INFECT_WHY.get(str(ck.get("infect_why") or ""), "套不上")] += 1」。
- 觀測檔讀回後只取 `R` 或 `D` 加編號的兩欄行,其餘略過。這些內容不會進給 AI 的文字,只用來判 same、infected 或 unreached。
- 印給 AI 的檔名已經過 `_kill_esc`。

**② 讀寫與執行越界:已看,無。**
- **`_kotlin_str_lit`**
  - 做法是 JSON 編碼(跳脫引號、反斜線、控制字元),再把 `$` 跳脫成 `\$`。引號跳脫了,所以字串跳不出字面值。
  - `\\$` 的組合順序也對。
  - 路徑來源是 lumos 自己建的暫存資料夾加固定檔名,不是外來輸入。
  - JSON 的 `\f` 在 Kotlin 不合法,只會編不過,記 unobserved,不是注入。
  - 引句:「return _j.dumps(str(text), ensure_ascii=False).replace("$", "\\$")」。
- **隔離樹寫檔**
  - 目標檔先過 `_kill_target`(防逃出工作樹和 `.git`),再寫入。
  - `restore` 先用 git checkout 還原,內容比對不符就直接寫回原文,再不符丟 `_KillPrepAbort`。
  - 寫檔、編譯、還原全包在 try/finally 裡,`keep` 時由 `release` 收尾。
  - 引句:「target, _why = _kill_target(c.wt, c.wt_real, it["file"])」。
- **觀測檔**
  - 開頭先 `unlink` 再重建,位置在 `mctx.scratch` 底下。
  - 讀時先判 `isfile` 和大小上限,再用 `errors="replace"` 讀。
- **`_kill_merge_pre`**
  - 這是從 `_kill_merge_ready` 原樣拆出來的。測試名的 `_test_name_ok`、`_name_collision_reason`、指令長度檢查順序和判斷都沒變。
  - 感染觀測呼叫它時,測試名來自 `_kill_method_name(n, c.pdata)`,再經同一道檢查才進 shell 指令。
  - 沒有新的 shell 插值,也沒有新的 shell 展開面。
  - 引句:「if not _test_name_ok(m) or _name_collision_reason(m, c.pentry, c.pentry["root"], c.coll_cache):」。
- **執行不可信位置的檔**:新程式沒有新增 hook、安裝腳本或 CI 的執行點。編譯和測試走既有的 Gradle 路徑,執行對象仍是使用者自己的專案。
- **密鑰與信箱**:diff 的程式、測試與筆記裡沒有。

**③ 非刻意、一步就能繞過的守衛:已看,無。**
- `--no-infect` 和 `LUMOS_SKIP_CHOICE_INFECT` 只關掉觀測。計劃與程式註解都說觀測不判殺掉、不改擋不擋,也不寫 infect 事件。
- 這個環境變數只認恰好等於 `1`。引句:「kr.infect_on = not no_infect and os.environ.get("LUMOS_SKIP_CHOICE_INFECT") != "1"」。
- 殘留的環境變數頂多讓觀測少一筆,擋不擋照舊。攻擊路徑四件裡的「拿到什麼」填不出被繞過的守衛,所以不報。
- Ctrl-C:被第一個訊號收掉時,先還原再丟 `_KillHalt`,run 記 `infect_state` 為 interrupted。
- 帶 `LUMOS_SKIP_CHOICE_INFECT=1` 的測試環境只影響測試本身。

**測試檔:已看,無。**
- `_ck_env` 預設帶 `LUMOS_SKIP_CHOICE_INFECT=1`,避免觀測改變既有斷言。
- 測試用的 gradlew 是測試自己寫的假腳本,沒有外部輸入拼進命令。
- `shutil.rmtree(root, ignore_errors=True)` 的 `root` 是測試自建的暫存目錄。

最嚴重 severity:clean;blocking 共 0 條

收尾的刪除指令已跑完。
