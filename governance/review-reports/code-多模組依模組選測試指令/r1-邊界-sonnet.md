severity: minor

我用 `python3.14` 載入真實的 `scripts/lumos`,在臨時目錄造假專案實跑。涵蓋 module_cmds 的各種寫壞值、鍵的各種怪寫法、同名測試的各種分布、真跑假指令的 `_run_bound_tests`,以及 `_bound_tests_check`(替換掉範圍與波及計算,其餘照真跑)。沒找到 major 以上的問題,只有兩條 minor。

### b1 資料夾讀不到時,訊息講成「沒有建置檔」,不是「讀不到資料夾」
鍵指到的資料夾(或它的上層)沒有讀取或進入權限時,`_gradle_has_build` 用 `os.path.isfile`,而它會吞掉 `OSError`,直接回 False。所以 `_module_cmds_key_issue` 走進「沒有 Gradle 建置檔」那句,叫使用者「鍵要寫模組自己的資料夾」。程式裡接 `OSError`、回「:讀不到資料夾」的分支,對建置檔這一步走不到。

結果沒有安靜放行:這個平台的綁定測試一律判證不出,只是原因講錯,使用者會去改本來沒錯的鍵。把上層資料夾權限設成 0 再載入,實際輸出如下。

引句:「if not _gradle_has_build(mdir):」
severity: minor
blocking: 否
依據: repro: 在臨時專案建 `a/m/build.gradle.kts`、設定 `module_cmds={"a/m":"x"}`,把 `a` 的權限改成 0 後 `load_platforms`
```
chmod000 parent (None, "設定檔 platforms['android'].module_cmds 的鍵「a/m」指的資料夾裡沒有 Gradle 建置檔(build.gradle.kts、build.gradle);鍵要寫模組自己的資料夾(相對平台根)")
```

### b2 鍵裡的零寬字元被拒絕時,訊息把它原樣印出來,看不出是哪個字
鍵含 U+200B 時,`_e2e_relpath_err` 正確拒絕,訊息也寫「不含看不見的字元」。但訊息裡的鍵經 `_module_cmds_show`(底層 `_out_clean`)後,U+200B 沒被換成可見的記號,終端上整串看起來跟合法的鍵一樣。使用者只被告知有看不見的字,卻看不出在哪。控制字元、ESC、換行、U+2028、雙向控制字元都已被換成空白,不受影響。

引句:「return _out_clean(str(v), _MODULE_CMDS_SHOW)」
severity: minor
blocking: 否
依據: repro: `L._module_cmds_show("a\u200bb")`
```
'a\u200bb'
```

### 其餘邊界的實跑結論(沒找到問題)
- **設定值**:module_cmds 為 null、空字串、0、`[]`、false、巢狀物件,鍵為空字串、純空白、`.`、`./`、含 `..`、絕對路徑、反斜線、冒號、`*`、`?`、`%` 轉義、孤立代理字元、NUL、5000 字長鍵、深度 64 與 65 的鍵,值為空字串、null、數字,全都記成 `module_cmds_error`,不丟例外,也沒有帶入換行或控制字元。
- **鍵的比對**:`core/money//` 與 `core/money` 重複、大小寫不同、NFC/NFD 不同、經符號連結(中間層與最後一層)都被點名。`./core/money`、頭尾空白、NBSP 會被正規化後接受。
- **同名測試**:全在表外、全在表內(同指令與不同指令)、三份、一半表內一半表外(包含八份時的「等 N 處」)、buildSrc、點開頭資料夾、巢狀模組都符合設計。`_run_bound_tests` 一半一半時判 unproven 並填 `module-cmds` 旁路碼;兩個表內模組有一個紅時取最差,說明列出各模組。
- **沒有表**:`_platform_name_files` 呼叫 0 次,回傳沒有 `derived`,結果與改之前一致。
- **其他呼叫端**:`_spec_gate_runnable` 與 `_bound_tests_split_by_filterable` 對表有錯、未知平台、混合平台的行為符合註解。`_bound_tests_check` 端到端的表有錯、一半表內一半表外、模組指令整套跑(advisory 時延後)、模組指令紅、過濾探針,全部走對分流,也沒有讓 module-cmds 碼漏進 C# 專用旁路。`_kill_module_group` 對 test 欄為 None、數字、清單、空字串、帶前綴或反引號都不丟例外。
- **範圍外,不列為發現**:
  - `test.module_cmds` 與 `platforms` 並存時被忽略,計劃〈不做〉已明講。
  - 設 500 個鍵、父資料夾 3500 項時,一次 `load_platforms` 約 0.8 秒,實際專案規模可忽略。

固定席筆記:派工詞說這次沒附,鏡頭計算超時,所以沒有逐條判定。

共 2 條,blocking 0 條,最高等級 minor

臨時目錄已用指定的字面指令刪除。
