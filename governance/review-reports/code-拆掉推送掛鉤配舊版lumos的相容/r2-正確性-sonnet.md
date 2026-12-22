severity: clean

這一包 diff 只動三處:`scripts/hooks/pre-push` 的知識庫判法、`scripts/lumos` 的 `cmd_push_summary` 空結果分支、各種註解與說明文字。我沒有找到會出錯的輸入。以下只靠讀固定版 47285af5 的程式追過,沒有另外重跑測試。

1. 知識庫判法(原問題:根目錄本身就是知識庫的專案,圖譜健檢與規格閘不會被叫)
severity: clean
   - blocking: 否
   - 依據: file: `scripts/hooks/pre-push:487-493`
   - 引句:「if [[ $have_vault -eq 0 && -d MOC && ( -d Verification || -d Systems ) ]]; then」
   - 正常路徑:掛鉤開頭 `cd "$REPO_ROOT"`(第 39 行),所以相對路徑 `MOC` 指的是專案根目錄。條件跟 `scripts/lumos` 裡 `_vault_in` 的 standalone 分支(`MOC/` 加 `Verification/` 或 `Systems/`)逐字同義。
   - 相鄰路徑:`have_vault` 之後用在圖譜健檢(第 501 行)、規格閘(第 648 行)和「沒有知識庫」那一筆跳過紀錄(第 679 行)。三處都讀同一個變數,判法分岔不會出現。
   - 保留案例:只有 `MOC/` 沒有 `Systems/` 與 `Verification/` 時仍是 0。`docs/*-knowledge` 型(含沒有符合項時 glob 保持原字串、`-d` 為假)行為不變。
   - 兩處的差別:Python 的 `endswith("-knowledge")` 會收隱藏資料夾,bash glob 不會。實務上沒有這種資料夾,而且 `_vault_in` 的 standalone 分支與這裡完全對得上,所以不報。

2. `push-summary` 擋下檔空、讀不到或沒有四欄行時(原問題:印「12 道閘沒有擋下」,把沒結果講成沒擋)
severity: clean
   - blocking: 否
   - 依據: file: `scripts/lumos:87122-87127`
   - 引句:「print("全套測試之前沒有閘留下結果(擋下暫存檔讀不到,或裡面沒有一行認得的結果)", file=sys.stderr)」
   - 進入條件:`n == 0` 而且 `not any4`。`n = max(count, len(blocked))`,所以 `n == 0` 表示 `--count 0` 而且沒有任何 blocked 行。
   - 擋下檔混三欄與四欄:三欄行一律算 blocked,會讓 `n > 0`,走不到這條分支。所以舊掛鉤寫的三欄檔不會被誤判成沒結果。
   - 有擋下但檔讀不到:`count > 0` 時 `n > 0`,走原本的擋下彙總,遺失筆數用 `lost` 算,不受影響。
   - 沒擋下而且有四欄行:照舊印一行(`_push_summary_quiet_line`)。
   - 掛鉤端:`--count 0` 只會在 `_PP_NREFS>0` 且沒擋下時叫到。此時九道逐 ref 閘各記一筆,檔一定有四欄行,新分支只會在暫存檔寫壞時觸發。
   - 回 0、不記帳、輸出走 stderr,跟另一個分支一致。
   - 空輸入、全是 `\r` 的行、多餘空行:在 `_push_summary_rows` 裡都被丟掉,最後落到這個分支,不會丟例外。

3. 握手註解、探針註解、`_HOOK_API_VERSION` 註解與 `HELP_WHEN` 文字
severity: clean
   - blocking: 否
   - 依據: file: `scripts/hooks/pre-push:1076`
   - 引句:「為什麼不併進開頭跟 lumos 的握手(lumos hook-api):握手管的是「這台機器的 lumos 跟掛鉤對不對得上」」
   - 這幾處只改註解與說明字串,沒有可執行行為的改動。握手判讀本身(第 386-407 行)這包沒動。我順手讀了:
     - `\r` 先用 `tr -d '\r'` 去掉,只取第一行。
     - regex 限 1 到 9 位數,用 `10#` 強制十進位,所以 `08`、`00` 都能正確判斷。
     - 空輸出時 `_ha_first` 為空,regex 不符,走對不上那條。
     - 回 0 或 2 算「版本對不上」,其他非零算「lumos 跑不起來」,兩種說法分開。
   - 說明字串的內容與 `scripts/hooks/pre-push:946-947` 的叫法一致(有擋下一律叫,沒擋下而且 `_PP_NREFS>0` 才叫)。

4. 圖譜鏡頭
   - 這次沒附固定席節點,沒有「新增的殘留」段,沒有逐條要答的題。
   - 這份 diff 沒有破壞推送閘、握手合約或彙總的已知行為。新增的行為只有把根目錄型知識庫納入判法、以及空結果時不再說「沒擋下」,兩者都是計劃〈範圍〉1、2 的內容。

5. 角色卡與測試:派工尾端沒有角色卡;對應測試(`t_prepush_standalone_vault_runs_gates`、`t_push_summary_no_rows_says_no_result`)這包沒附,我沒有另外讀。

歸因:全部 clean,沒有需要歸因的發現。修前版本沒有另外 clone 重跑,案例表裡修前結果是作者回報的,我這邊算未判定。

我沒有建臨時目錄,也沒有設任何環境變數或跑 git 寫入。審查中另在 `/private/tmp/claude-501/s/958628525410/scratchpad/` 存過一份 `scripts/lumos` 的唯讀副本,跟 `/tmp/lumos-seat-work/.../正確性-sonnet` 無關。

severity: clean
