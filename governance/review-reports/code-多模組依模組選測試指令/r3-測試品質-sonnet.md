severity: clean

我在 `f4371c0546c6c8d53c79a31a76392bceff10497f` 的副本上做了 38 處改壞,每處改完都還原並確認副本與原版相同。原版五支測試全綠:`t_module_cmds_config` 109 條,`t_module_cmd_targets` 48,`t_bound_tests_module_cmd` 42,`t_bound_prechecks_module_cmd` 46,`t_guard_kill_module_cmd` 25,`t_platform_cmd_key` 32 都是 0 失敗。36 處翻紅,2 處存活,兩處判等價。

## 1. 統計表

欄位:編號|函式|改法|跑哪支|結果。「紅」後面貼第一條紅的斷言。

| 編號 | 函式 | 改法 | 測試 | 結果 |
|---|---|---|---|---|
| M1 | `_module_cmds_blanks` | `c != " " and category=="Zs"` → 拿掉 `c != " "` | config | 紅:「S1 ★對照★ 一般空白 U+0020 不轉寫」 |
| M2 | 同上 | `c != " "` → `c != "\u00a0"` | config | 紅:「S1 像一般空白的字 U+00A0…」 |
| M55 | 同上 | 回傳換成 `""` | config | 紅:「S1 像一般空白的字 U+00A0…」 |
| M3 | `_module_cmds_show` | 拿掉 `extra_chars=` | config | 紅:U+00A0 與 U+3000 兩列 |
| M4 | 同上 | 拿掉 `wide=True` | config | 紅:「標籤字元 U+E0041 後面接 1…」;「最壞長度 801」得 561 |
| M5 | 同上 | 拿掉 `hidden=True` | config | 紅:韓文填充字 U+3164 一列 |
| M6 | 同上 | `blanks(t)` → `blanks(str(v))` | config | **存活**(等價,見下) |
| M50 | 同上 | 先跳脫再截短(順序反) | config | 紅:「100 個零寬空白…不會切在一半」 |
| M7 | `_MODULE_CMDS_SHOW` | 80 → 81 | config | 紅:「鍵是 200 個 a…只出現前 80 個字」 |
| M8 | `_module_cmds_dir_probe` | 拿掉 `errno.ELOOP` | config | 紅:「只有指向自己的連結、沒有真的建置檔…不講讀不到」 |
| M9 | 同上 | 拿掉 `ENAMETOOLONG` | config | 紅:「名字長到檔案系統建不出來(300 個字)」 |
| M10 | 同上 | 只接 `FileNotFoundError` | config | 紅:「路徑中間是一支檔」 |
| M11 | 同上 | 只接 `NotADirectoryError` | config | 紅:「鍵 core 的資料夾沒有建置檔」等多列 |
| M12 | 同上 | `_GRADLE_BUILD_NAMES[0]` → `[1]` | config | **存活**(等價,見下) |
| M13 | 同上 | `os.stat` → `os.lstat` | config | 紅:「查建置檔狀態時丟別種錯(輸入輸出錯誤)」 |
| M14 | 同上 | `raise` → `return` | config | 紅:EIO 一列與「上層資料夾 a 權限是 0」 |
| M15 | 同上 | `not in` → `in` | config | 紅:300 個字一列與連結繞圈一列 |
| M42 | 同上 | 加回 `os.listdir(mdir)` | config | 紅:「g/m 可以進、不能列(權限 311)、裡面沒有建置檔」 |
| M16 | `_module_cmds_key_issue` | 拿掉探測呼叫 | config | 紅:EIO 一列與「上層資料夾 a 權限是 0」 |
| M17 | 同上 | 探測移回 `_gradle_has_build` 之前、無條件叫 | config | 紅:「第一個建置檔名連到進不去的資料夾、另有真的 build.gradle」 |
| M46 | 同上 | M17 加 M42(修前行為) | config | 紅:b/m(權限 300)、e/m(311)、f/m(100)、h/m 共四列 |
| M18 | `_module_cmd_items` | 索引鍵的 `os.path.abspath` 拿掉 | targets | 紅:「平台根是相對路徑 .、工作目錄先後在兩個專案」 |
| M19 | 同上 | 索引鍵的平台名換成 `""` | targets | 紅:先查 k 再查 j、先查 j 再查 k 各一列 |
| M20 | `_BtTails.__init__` | `self.mc_cache = None` | prechecks | 紅:「修正關卡整段 → 索引建兩次」得 3 |
| M21 | `_spec_gate_judge_items` | `_BtTails(cache)` → `_BtTails()` | prechecks | 紅:同上,另有「索引只建一次」得 2 |
| M35 | `cmd_loop_fix_check` | 判前置改每支新建快取 | prechecks | 紅:「紀錄裡同樣三支…只建一次索引」 |
| M36 | 同上 | `_spec_gate_judge_items` 最後一個參數 `_mc_cache` → `None` | prechecks | 紅:「索引建兩次」得 3 |
| M24 | `_module_cmds_check` | `len(odd)` → `1` | config | 紅:鍵 `{("a",): "x", 2: "y"}` 與 `{1: "x", 2: "y"}` 兩列 |
| M25 | 同上 | `odd[0]` → `odd[-1]` | config | 紅:`{("a",):…}` 一列與五鍵混合一列 |
| M26 | `_module_cmds_warn_once` | 記號拿掉 `msg` | config | 紅:「先 :a 錯、再 :b 錯 → 兩句都印」 |
| M27 | `_module_cmds_disk_issue` | `sorted(names)` → `names` | config | 紅:「磁碟同一層有 Core 與 CORE…排序在前的 CORE」 |
| M28 | 同上 | `sorted(names, reverse=True)` | config | 紅:同上 |
| M29 | `_module_cmds_some` | `[:MAX]` → `[:MAX+1]` | bound_tests | 紅:「列項數的小函式…恰好五項全列」 |
| M30 | 同上 | `>` → `>=` | bound_tests | 紅:同上,得「等 0 處」 |
| M31 | `_bt_multi_detail` | `>` → `>=` | bound_tests | 紅:「同名測試恰好在五個模組」 |
| M32 | 同上 | 排序鍵拿掉負號 | bound_tests | 紅:「最差的五項先列」與「六個模組」兩列 |
| M33 | `_MODULE_CMDS_LIST_MAX` | 5 → 6 | bound_tests | 紅:「只列五項、寫等 295 處」與「列項數的小函式」 |
| M34 | 同上 | 5 → 4 | bound_tests | 紅:同上 |

## 2. 存活的逐條判

- **M6,等價。**`t` 是截短後的字串,`str(v)` 只多出被截掉的尾段,`_kill_esc` 只用 `extra_chars` 去比 `t` 裡出現的字。尾端加的「…」不是 Zs。兩種寫法的輸出逐字相同,沒有能區分的輸入。
- **M12,行為上等價。**探測要的是「進不進得去」,對哪個建置檔名問都一樣:沒有進入權限時任何名字都丟 `EACCES`,名字不在就丟 `FileNotFoundError`。唯一會因檔名不同而不同的是連結繞圈那一列,而那一列在 `only` 資料夾裡,只有 `build.gradle.kts` 是繞圈連結。改成 `[1]` 後它變成「檔不存在」,輸出仍是「沒有建置檔」。這處守的是 ELOOP 分支有沒有被走到,M8 已證明那個分支有測試守住。

沒有真的測試缺口。

## 3. 弱測試檢查

- **①預期值自己算自己:沒有。**
  - `zs16` 的預期是從字面常數串用 `ord` 組出來,不是呼叫 `_module_cmds_blanks`。
  - 801、160、`n_odd`、`"CORE"` 都是字面值。
  - `fixed` 是用同一函式量鍵 `/` 的訊息長度再減 1,但它只量固定字數,801 另用字面值釘住,函式出錯不會被它抵銷(M4 的得數 561 就是例證)。
  - `sep_k`、`sep_j` 兩個平台的基準先用字面值驗過(「★前置★」那條),再拿來比共用快取的結果。
- **②「不應」類沒走到路徑:沒有。**
  - 每條 `"讀不到" not in msg` 都配了同列的正向斷言(「指的資料夾裡沒有 Gradle 建置檔」或 `msg == ""` 且 `derived in pp`)。
  - 轉寫類配有一般空白 U+0020 的對照列(`my module`)與 `ch not in msg`,對照樹也有(磁碟上真的是 `my module`)。
  - 權限列最後用 `ok6` 驗權限改回來後六個鍵都過,排除樹本身有問題。
- **③假輸入形狀不同於真實輸入:沒發現。**
  - 繞圈連結是真的 `os.symlink("build.gradle.kts", …)`,實際得到 ELOOP(M8 證實)。
  - 權限列是真的 `chmod`,並確認不是 root。
  - EIO 是替換 `os.stat` 丟 `OSError(EIO)`,是模擬;但錯誤種類與實際一致,而且只動 `g/m/build.gradle*` 兩個路徑。
- **④只改一列(權限 300)改對了。**
  - 權限 300 的 b/m 本來預期「讀不到」,新版移到「裡面有建置檔、照過」。
  - 這樣改合理:300 是 `-wx`,有進入權限,建置檔拿得到。
  - 這一列確實有牙:M46(修前行為)讓 b/m、e/m、f/m、h/m 全紅;修前的探測會把 300 當成讀不到,新測試擋得住。
  - c/m(400,可列不可進)與 d/m(000)仍預期「讀不到」,M16 和 M14 也讓 a/m 一列紅,證明這組沒被放寬。

## 4. 被刪或改的既有斷言

測試那一包以 `-` 開頭的行只有這幾處:

- **函式 docstring 末行**:只是續寫,沒有守的東西。
- **鍵不是字串那組**:
  - 舊版守:不丟例外、前綴是「鍵要是字串」、含「第一個是 {tname}」、`derived` 不在、`module_cmds` 不在。
  - 新版守:前綴不變,把子句換成更嚴的 `現在有 {n_odd} 個鍵不是字串(第一個是 {tname})`,`derived`、`module_cmds` 兩條原樣保留,並新增五鍵混合列。M24 與 M25 證明是收緊,不是放寬。
- **權限組**:
  - 舊版守:a/m(000)、c/m(400)講「讀不到」,b/m(300)也講「讀不到」,`ok3` 對照三個鍵。
  - 新版守:a/m、c/m 照舊,另加 d/m(000);b/m 改到「照過」組並加 e/m(311)、f/m(100)、h/m;`ok3` 擴成 `ok6`。這是預期值的改動,不是放寬,理由見第 3 點④。
  - 被取代的舊斷言(`msg, pp, _e = …`)整段包進 `with_mode`,逻辑相同。
- **root 略過那行的 print 文字**:只改了文字。
- **`t_bound_tests_module_cmd`、`t_bound_prechecks_module_cmd` 的 docstring**:只是續寫。

## 三問

1. **修復效果的行為證據**:
   - 「能進不能列」的資料夾不再被拒:b/m(300)、e/m(311)、f/m(100)現在 `msg == ""` 且 `derived in pp`。
   - 把探測改回修前寫法(M46)後這幾列翻紅。
   - 8 碼跳脫、Zs 轉寫、abspath 索引鍵、`_BtTails(cache)` 帶快取都各有翻紅的測試。
2. **相鄰路徑仍成立**:
   - 資料夾不存在、路徑中間是檔案、名字太長、繞圈連結這幾條走「沒有建置檔」的路,M8、M9、M10、M11、M14、M15 都證明有測試守。
   - 沒有進入權限(a/m 的 000、c/m 的 400、d/m 的 000)與上層 311 仍講「讀不到資料夾」。
   - 建置檔拿得到時不會再問別的檔名(h/m 一列,M17 翻紅)。
3. **同一案例修前與修後**:
   - 我沒有直接 checkout 修前提交去跑新測試,只用 M46 模擬修前行為(無條件先列目錄再 stat)。
   - 這個模擬在 300、311、100、h/m 共四列翻紅。
   - 修後原版五支測試全綠。
   - 修前提交本身未跑,這點未驗。

本輪最高等級:clean,0 條 finding。

臨時目錄 `/tmp/lumos-seat-work/code-多模組依模組選測試指令/測試品質-sonnet` 已刪。
