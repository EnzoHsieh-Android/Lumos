severity: clean

本輪沒有 finding。三處修補我都在修前(d1bd291b)與修後(65d54a53,程式內容同 17dd6b19)上各驗過,也各自把修補改壞確認測試會紅。實驗放在 `/tmp/lumos-seat-work/code-子資料夾裡的Gradle根/正確性-sonnet/` 的程式複本,用 `git archive` 取出,沒動 repo。做完已用指定的整行字面指令刪掉自己那一層。

## 正確性鏡頭逐項走過

**G1:`_e2e_wrong_root` 改走 `_git_line`**
- 資料夾名以換行結尾:git 輸出 `b"…/尾巴是換行\n\n"`。`_git_line` 只去最後一個換行,路徑保住,`resolve()` 後認得到 git 根。舊寫法 `rstrip("\r\n")` 會把名字裡的換行也吃掉,指到不存在的路徑,回 None。
- `_nodehome_git` 失敗回 None 或空位元組時,`if not out` 先擋,`_git_line` 不會收到 None。
- `out == b"\n"` 這種輸出會讓 `Path("")` 變成目前資料夾,但這是 git 不會產生的輸出,不是具體失敗場景,不報。
- `except (OSError, ValueError)` 仍包住整段。CRLF 在這個平台(macOS)不適用。

**G2:history 先解析路徑再檢查**
- `--last` 驗證仍在最前面。
- `root` 先 `Path(root).resolve()`,所以擋下訊息的「這裡」印實際路徑。路徑不存在時,在 `/tmp` 下用 `--repo /nonexistent/x` 跑,回「還沒有檢測紀錄」、rc 0,不丟例外。
- 在 git 根跑 history 的行為不變,由 `t_e2e_wrong_root` 的「在 git 根不擋」條覆蓋。

**G3:`_gradle_has_settings`**
- 條件與原內嵌寫法逐字相同:名單內、`isfile`、非 `islink`。
- `os.walk` 的 `filenames` 不含資料夾,所以名為 `settings.gradle.kts` 的資料夾進不了 `filenames`;具名管道會在 `filenames` 裡,被 `isfile` 擋掉。
- 壞掉的符號連結:`isfile` 為假,不算。
- 呼叫端 `nd = 0 if not depth or _gradle_has_settings(...) else up + 1` 與舊式等價:`depth == 0` 時舊式也是 0。

## 測試驗證

| 檢查 | 修前 | 修後 |
|---|---|---|
| `t_e2e_wrong_root` | 36 passed(舊測試沒有換行與「這裡」那兩條) | 43 passed |
| `t_android_build_texts_build_root` | 未跑 | 37 passed |
| `t_git_toplevel_keeps_dir_name_trailing_newline` | 未跑 | 12 passed |

三項改壞實驗(`env -u FORCE_COLOR`、`python3.14 -B`,每次都改了複本之後才跑):
- 把 `_git_line(out)` 換回 `rstrip("\r\n")`:`t_e2e_wrong_root` 紅,是「git 根的資料夾名以換行結尾」那條,觀測值 `None`。
- 拿掉 `_gradle_has_settings` 裡的 `not islink`:`t_android_build_texts_build_root` 紅,是「設定檔是符號連結」那條。
- 把 history 改回先檢查再 `resolve`:`t_e2e_wrong_root` 紅,是「站在子資料夾跑 history:『這裡』印實際路徑」那條,訊息印成 `這裡(.)`。

沒有逐一改壞 `isfile`(具名管道那條斷言獨立判準成立,但本席沒實際翻紅),也沒做修前版本的 mutation。

## 三問

1. **原問題的修復效果**:換行結尾的 git 根、history 擋下訊息印 `.`、建置根判準抽函式,三者各有同一案例的紅綠證據。修後版本上改壞修補,新增斷言各自翻紅(上面三項)。
2. **修補處的正常、錯誤與相鄰路徑**:一般路徑(含空白與中文)、不是 git 專案、git 根沒有設定檔、設定檔是資料夾、用 `--repo` 指到符號連結、路徑不存在,都在 `t_e2e_wrong_root` 的 43 條斷言內且通過。帶與不帶 `nested_roots` 的掃描由 `t_android_build_texts_build_root` 的 37 條涵蓋。
3. **新發現的同一案例修前修後**:沒有新發現,不適用。已驗主張的修前修後對照見上表。

## 圖譜與筆記鏡頭

- 派工沒附固定席節點,我自己對照 `Systems/gradle模組認法` 與計劃〈實作紀錄〉的 diff。
- `Systems/gradle模組認法` 新增的「`_gradle_has_settings`:一般檔、不是符號連結;在檔案系統上認建置根只有這一支」與程式相符。我 grep `_GRADLE_SETTINGS_NAMES` 的所有使用處,另外兩處是掃描名單與模組檔名分類,不是認建置根。
- 計劃〈實作紀錄〉三條描述(`_git_line`、history 先解析、抽函式)都與修補對得上。
- 「改壞 6 處,5 處被抓到,補了具名管道與資料夾後抓到」是作者自述。本席沒有逐一重做,只驗了符號連結與換行兩處,不作擔保。
- 未驗範圍:設定檔是裝置檔或 socket(案例檔也註明沒覆蓋)、CRLF 路徑。

共 0 條,無發現
