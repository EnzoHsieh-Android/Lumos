severity: minor

四個鏡頭查完。沒有 major 以上的問題,有兩條 minor。

我在 `/Users/enzo/harness/lumos-fx2-cifix` 的 afce6bd12 上跑了 `-k` 子集:`t_lint_waive_choice_with_diff_on_main`(15 過)、`t_nogo_shared_helpers_used`(5 過)、`t_lumos_content_diffs_all_disable_external_drivers`(2 過)、`t_seat_check`(64 過)。

鏡頭①(候選路徑):新舊寫法沒有行為差異。我用 `/Users/enzo/harness/lumos-fx2-cifix` 的 `_under_root` 原樣重現兩種寫法。派工單用 `a/d.json`、`d.json`、`/x/d.json` 三種,材料路徑用 `/a/b`、`a`、`./x`、`../x`、空字串、`x/../y`、`//a`、`a/` 八種。舊清單去重後和新清單完全一樣,順序也相同。派工單在目前目錄(parent 是 `.`)時,舊寫法會產生兩個相同候選,新寫法去重成一個。後面的迴圈在第一個讀得到的候選就 break,讀不到的路徑多試一次也一樣讀不到,所以結果沒變。

鏡頭②(舊鍵 `diff`):在 `scripts/`、`hooks`、`.github`、`docs` 裡沒有讀端用 `get("diff")` 或 `["diff"]` 讀放行事件。已經沒有 `diff` 讀端要改。只有文件字面還留著舊名,見 C2。

鏡頭③(其他被 PR #245 弄紅的測試):我只對照了測試裡讀 `diff` 鍵的地方,沒有逐個比對那份 stat 內的 118 個檔案。除了下面的 C1,沒找到另一處漏修。

## C1 沒帶 --diff 的放行事件「不帶 diff 欄」的負向斷言變成永遠為真
severity: minor
blocking: 否
引句:「check("S8 沒帶 --diff 的放行事件不帶 diff 欄(帶 --diff 才記)", all("diff" not in e for e in ev2[1:]), str(ev2)[:400])」
這條斷言原本是在擋 `if choice and diff is not None` 的條件被拿掉。欄位改名成 `diff_range` 後,事件裡根本不會有 `diff` 鍵,所以這條永遠過。若有人把條件改壞,讓沒帶 `--diff` 時也寫出 `diff_range: None`,測試不會紅。正向那條斷言(`ev[0].get("diff_range")`)有改,負向這條漏改。這等於守衛被弱化了。修法是把 `"diff"` 改成 `"diff_range"`。
file: `scripts/test_lumos.py:145556`

## C2 筆記與 docstring 仍寫放行事件記 `diff`
severity: minor
blocking: 否
引句:「lint-waive choice: 加 --diff、放行事件記 diff」
這是 `規格閘.md` 那條 WHY 裡的話。補丁只改了計劃筆記 S8 和預期值表,這條 WHY 沒改,對照 `scripts/lumos` 的實際欄位名 `diff_range` 已經過時。`t_lint_waive_choice_with_diff_on_main` 的 docstring 也寫「放行事件記 diff」,同樣沒改。依專案規則,筆記與程式對不上時以程式為準,所以屬 minor。
file: `docs/lumos-toolchain-knowledge/Systems/規格閘.md:139`、`scripts/test_lumos.py:145508`
