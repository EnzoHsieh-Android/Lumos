severity: minor

## 1. 分層與依賴方向:對齊

- 新函式 `_dotnet_build_log_line`、`_dotnet_build_log_items`、`_dotnet_build_sarif_doc`、`_dotnet_sarif_listing`、`_dotnet_sarif_known`、`_dotnet_build_synth`、`_dotnet_sarif_prepare` 都放在 `cmd_dotnet_sarif` 上方。它們只被這支轉接指令呼叫,沒有跨層直呼。
- 讀報告用既有的 `_lint_sarif_claims`,路徑換算用既有的 `_lint_rel_to_root`。擺法跟 `cmd_dart_sarif`(`scripts/lumos:70767`)一樣,轉接指令只管「寫檔進報告資料夾」。
- 閘端 `_lint_project_run_one`(`scripts/lumos:47747`)讀報告時沒有改。合成報告跟編譯器報告走同一條讀法。
- 我實跑了方案的轉接指令。方案有兩個專案,A 在編譯前丟 `<Error>`,B 正常。
  - 資料夾裡有 B 的 `.sarif` 與 `.covered`、`lumos-build-errors.log`、`lumos-build-errors.sarif`。
  - 合成報告裡是 `MSBUILD`、`startLine 1`、指向 `Directory.Build.targets` 的 error。閘會把它讀成連帶編譯錯誤。
  - `-flp9` 沒有搭配 `-fl9` 也真的寫出紀錄檔。
- 風險掃描逐條行抽成 `_pitfall_diff_print_claims`,放在 `_pitfall_diff_mode` 上方,是單一出口,沒有問題。

## 2. 命名與錯誤處理:大致對齊,一處不一致(a1)

- **命名**:`_DOTNET_*` 常數與 `_dotnet_*` 函式的前綴沿用既有的 `_DOTNET_SARIF_*`。
- **失敗輸出**:「擋下:…」寫到 stderr、離開碼回 2,跟 `cmd_dart_sarif` 的慣例一致。
- **函式內 `import json`**:與鄰居一致。
- **輸出消毒**:`_cl_say_lint_guard_notes` 與 `_pitfall_diff_print_claims` 改走 `_lint_show`,跟 `_lint_show_item`(`scripts/lumos:44926`)同一支。
  - 同函式裡 `scripts/lumos:70369` 的 `_kill_esc(c['file'])` 只印檔名與固定字,沒有報告文字,不算漏。
- **暫存目錄**:測試用 `tempfile.mkdtemp(prefix="gctl-csg-…")`,跟專案測試的 `gctl-*` 慣例一致。

### a1 讀編譯器報告時只接 `OSError`、`ValueError`,閘端接的是 `Exception`
severity: minor
blocking: 否
引句:「        except (OSError, ValueError):」
file: `scripts/lumos:47742`(閘端的對照:`except Exception:   # 讀不了、不是合法 JSON、形狀怪到解析丟例外:都算這份報告解析不了`)
- 歸因:未判定。這是新加的 `_dotnet_sarif_known`,修前版沒有這支函式,所以沒有「修前」可比。
- 失敗場景:報告資料夾裡有一份合法 JSON、但形狀怪的 `.sarif`,例如 `{"runs":5}`。`_dotnet_sarif_known` 直接丟 `TypeError: 'int' object is not iterable`,轉接指令以 Python 追蹤訊息收場、離開碼 1,不是約定的 2 加「擋下:」。
- 實測:修後版 `_dotnet_sarif_known(dir, ['a.sarif'], cwd)` 餵 `{"runs":5}` 得到 `EXC TypeError`。同樣的報告餵 `[1]`、`{"runs":[{"results":[5]}]}` 都回空集合。
- 修前沒有這支函式,只能說修前對同一份報告不會崩。
- 影響很小。閘不看這支指令的離開碼,同一份報告在閘端也會被判「解析不了」並記環境類,最終判定不變。真的編譯器也不會寫出這種形狀。
- 這條只是跟鄰居的寫法不一致。要對齊的話,把例外型別改成 `Exception` 就行。

## 3. 第二種做法:沒有

- MSBuild 文字紀錄的解析(三條正則)在專案裡原本沒有同類函式。我搜過 `error CS`、`MSBuild`、`(error|warning)`,只有 SARIF 路線,沒有鄰居可對,不算第二種做法。
- 「這次有沒有寫出報告」用(修改時間、大小)簽名比較。同檔 `scripts/lumos:74228` 也用 `(st_mtime_ns, st_size)` 的簽名比法,沒有新發明。
- 開子程序沿用 `cmd_dart_sarif` 家族的 `subprocess.run`。整專案閘端用 `_kill_run`。這兩處前三輪已放行,我沒有新的失敗場景。
- 寫合成報告用直接 `open(..., "w")`,跟 `cmd_dart_sarif` 寫結果檔的做法一致。
- 路徑跳脫:寫端用 `urllib.parse.quote`,讀端 `_lint_rel_to_root` 用 `unquote`,成對。
- 路徑相對化、檔案 URI、報告讀取、訊息消毒都用既有函式,沒有自創同功能的新工具。

## 順帶的行為驗證(重點是第 4 項)

1. **多專案方案的建置前失敗**:實跑如上,有合成報告,沒有被判乾淨。
2. **紀錄檔格式**:真 dotnet 9 寫出的行首是「BOM 加空白加 `2:6>`」。`utf-8-sig` 讀入、`strip()`、行首節點編號正則三者合起來能解析,去重鍵不含節點編號。
3. **正則效能**:我用 3.2 萬重複段的長行測,耗時不到 0.05 秒,沒有災難性回溯。
4. **要回答「紀錄檔路徑含特殊字元、逾時砍一半」**:
   - 路徑含逗號、分號、百分號時,`cmd_dotnet_sarif` 一開始就擋下,在紀錄檔路徑組出來之前。
   - 逾時由閘端 `_kill_run` 整組強殺,閘端判逾時環境類,不讀半份紀錄檔。
   - 這兩項我是讀程式判斷,沒有另外實跑。
5. **未驗範圍**(沒做這幾項,不能說無回歸):
   - 多目標框架在真 dotnet 上的行為。
   - 方案篩選檔。
   - 使用者額外參數覆蓋紀錄器的情況。
   - 兩邊同一個錯誤因暫存路徑不同而對不起來。我只讀到閘端 `_lint_sarif_text` 會拿掉取出樹字首,沒有在真樹上雙邊實跑。

不對齊共 1 條,其中 major 0 條。

我的暫存目錄已刪;`/Users/enzo/harness/lumos-csharp-port` 沒有改動。
