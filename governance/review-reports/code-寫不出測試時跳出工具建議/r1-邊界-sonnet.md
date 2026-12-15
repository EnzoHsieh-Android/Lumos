severity: major

我實際跑過的輸入:
- 建議表格式:空檔、只有檔頭、CRLF、BOM、tab 分隔的塊頭、鍵值前後空白、代號含 `/`、全形與阿拉伯數字日期、含 NUL、單行 10MB、剛好 512KiB 和多 1 位元組、目錄當路徑、工具塊排在情境之前。
- `--file` 參數:`-x.kt`、帶空白與單引號、帶 ESC、帶換行、非 UTF-8、空檔、指到 `/etc/hosts` 的連結、目錄、`../x.kt`、絕對路徑、不存在、空字串、同檔兩次、`./A.kt`。
- `--repo` 參數:非 git、剛 `git init` 沒有 HEAD、裸倉庫、子目錄、不存在的路徑、指到檔案。
- 專案規模:2 萬支 `.kt` 加 250 支建置檔,不帶參數與帶 `--file` 各約 2.2 秒。建置檔 201 支(含版本目錄檔)。
- 批次讀取 `_test_tools_blobs`:`..`、`.`、空字串、NUL、10 萬字元的名字,以及含 `../` 的路徑。
- 測試:在 repo 外複製一份,改壞四處後各跑 `-k test_tools`。

## F1 C# 棧的「專案已經有」判斷沒有任何測試守住
severity: major
blocking: 是
引句:「return any(h.lower() in text for h in tool["have"])」
file: `scripts/lumos:75727`(diff 檔裡 `_TestToolsScan.has`);另一處是同檔 `_test_tools_is_build` 的 glob 分支 `base.endswith(q[1:]) if q.startswith("*") else base == q`

新測試的建置檔夾具全是 Kotlin 的 `build.gradle.kts`,所以有兩條邏輯沒人守:
- 建置檔 glob(`*.csproj`)。
- `have` 比對不分大小寫(表裡 C# 的 `Testcontainers`、`Microsoft.AspNetCore.Mvc.Testing` 都帶大寫)。

我改壞了兩處,`-k test_tools` 都是 95 passed、0 failed:
- 把 glob 分支改成 `base == q`。
- 把 `h.lower()` 改成 `h`。

行為上的差別,用 C# 專案重現:
```
# cs/T/T.csproj 含 Testcontainers.MsSql;cs/A.cs 含 SqlConnection
python3.14 <原版>/scripts/lumos test-tools --repo cs --file A.cs | grep Testcontainers
  ▸ Testcontainers(…) [專案已經有;…]
python3.14 mut_glob/scripts/lumos test-tools --repo cs --file A.cs | grep Testcontainers
  ▸ Testcontainers(…) [專案還沒有;…]
(mut_hlower 的輸出同 mut_glob)
```
後果:C# 專案已經裝了工具,choice-kill 結尾仍會印「缺這類工具」的短建議。這是 C# 整條「已經有就不印」的驗收路徑,現有測試只守到 Kotlin。

## F2 複製貼上的指令在檔名以 `-` 開頭時不能用,含控制字元時指到另一個檔
severity: minor
blocking: 否
引句:「shown = " ".join(f"--file {_sh_quote(_kill_esc(f))}" for f in list(files)[:3])」
file: `scripts/lumos:75840`(diff 檔裡 `_test_tools_brief`)

走到的行:`_sh_quote` 對 `-x.kt` 不加引號,印出 `lumos test-tools --file -x.kt`。實際照貼:
```
python3.14 scripts/lumos test-tools --file -x.kt
擋下:argument --file: expected one argument
```
改寫成 `--file=-x.kt` 就能跑。

檔名含 ESC 時,`_kill_esc` 把它換成字面的 `\u001b`,所以印出的指令指向不存在的檔,貼了會得到「提交(HEAD)裡讀不到」。

這是只做提示的指令,所以不擋,但文字寫的是「可以照抄」。

## F3 建置檔上限 200 支,版本目錄檔排在後面時會被切掉,被誤報成「專案還沒有」
severity: minor
blocking: 否
引句:「picked = [n for n in self.names() if _test_tools_is_build(n, pats)][:_TEST_TOOLS_MAX_BUILD_FILES]」
file: `scripts/lumos:75793`(diff 檔裡 `_TestToolsScan.build_text`)

重現:`a1`~`a200` 各一支 `build.gradle.kts`,加 `gradle/libs.versions.toml` 寫了 `robolectric`。依路徑排序,`gradle/libs.versions.toml` 是第 201 支。結果:
```
python3.14 scripts/lumos test-tools --file S.kt | sed -n 2p
  ▸ Robolectric 加 Compose UI test(…) [專案還沒有;…]
```
Kotlin 專案的相依通常宣告在這份版本目錄檔。200 是計劃寫明的上限,所以只標 minor。截斷時印不出任何跡象,讀的人會當成真的沒有。

另外,`git ls-tree` 或批次讀取失敗(沒有 HEAD、逾時)時,`names()` 回 `[]`、`build_text` 回空字串,也會標「專案還沒有」。剛 `git init` 時 `test-tools --repo fresh --stack csharp` 就印出 `[專案還沒有]`。

## F4 另外兩個改壞測試照綠的點
severity: minor
blocking: 否
引句:「shown = " ".join(f"--file {_sh_quote(_kill_esc(f))}" for f in list(files)[:3])」
file: `scripts/lumos:75840`,以及 `scripts/lumos:90021` 的 `and not r0.get("weak")`(situation-rule 守衛)

- 把 `[:3]` 的上限拿掉:95 條全綠。測試只有單一檔案的夾具,「超過 3 支檔」沒人驗。
- 把 `situation-rule` 裡 `and not r0.get("weak")` 整句拿掉:也全綠。測試的弱證據列是 `{"verdict":"killed","weak":True}`,本來就不在 `_TEST_TOOLS_STUCK`,所以這句守衛沒被單獨驗到。是否真有「survived 且 weak」的列我沒查到,標 minor。

## 其他檢查結論
- 批次讀取 `_test_tools_blobs` 的毒化:`HEAD:../p1/A.kt` 這種路徑會讓整批 git 回非零,所有結果變 `None`。但實際呼叫端只有三種,都走不到:單檔呼叫、`ls-tree` 給的名字、choice-kill 給的 repo 相對路徑。我沒找到真的觸發點,不報。
- 建議表剖析:BOM 緊貼第一個塊頭時,錯誤訊息會說成「要剛好一個 meta 塊」(沒指出是 BOM)。隨附的表以 `#` 開頭,不會中。
- 參數與規模:非 git、無提交、裸倉庫、不存在的 `--repo`、`..`、絕對路徑、目錄、符號連結、非 UTF-8、空檔,都有明確的擋下訊息或「沒有認到」,rc 符合文件(0 或 2),沒有 traceback。
- 規模:2 萬支檔不帶參數約 2.3 秒,未見效能問題。

## pitfalls manifest
`scripts/lumos:75751 [資源] 檔案 handle 有沒有 with/確定 close?`:誤報。該行是 `with open(p, "rb") as fh:`,離開區塊就關閉,且只讀 `_TEST_TOOLS_MAX_BYTES + 1` 位元組。

## 圖譜鏡頭
派工詞寫的是「這次沒附固定席節點」,沒有逐條必答的清單。鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/669b017f915a262e7fc35e5a2513fa907bf43edaddfec09151e6d65454660a00.json.warming` 不存在(`cat` 回 No such file),沒有鎖要處理。
這份 diff 沒有新增殘留決策。

臨時目錄 `/tmp/lumos-seat-work/code-寫不出測試時跳出工具建議/邊界-sonnet` 已照字面指令刪除。

severity: major
