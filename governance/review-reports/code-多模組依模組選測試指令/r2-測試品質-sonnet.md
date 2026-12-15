severity: minor

兩個無法達成的限制先說:一是沒有跑修前版本,審材裡也沒有修前的中間版本,所以「修前與修後各自的結果」只能用「還原成修前寫法的改壞」來代替;二是所有改壞都只在副本裡做,測試輸出結尾是我從每次執行的結果行節錄的。

## 統計表

每處改壞用 `scripts/lumos` 的一處替換,先刪 `scripts/__pycache__`,再一次只跑一支測試。測試簡稱:config=`t_module_cmds_config`,kill=`t_guard_kill_module_cmd`,bt=`t_bound_tests_module_cmd`,pre=`t_bound_prechecks_module_cmd`,targets=`t_module_cmd_targets`。

| 編號 | 函式 | 改法(原文→改文) | 測試 | 結果 |
|---|---|---|---|---|
| 1 | _canon_caseless | 整行→`NFC(s).casefold()`(修前寫法) | config | 紅(U+1E9B U+0323 對 U+1E69) |
| 2 | _canon_caseless | 拿掉最外層 NFD | config | 存活(等價,見 q6) |
| 3 | _canon_caseless | 內層 NFD 搬到 casefold 之外 | config | 紅(U+03B1 U+0345 U+0301 那列) |
| 4 | _module_cmds_show | `hidden=True`→`False` | config | 紅(韓文填充字 U+3164) |
| 5 | _module_cmds_show | 拿掉 `_kill_esc` | config | 紅(5 條) |
| 6 | _module_cmds_show | 先跳脫再截短 | config | 紅(100 個零寬空白) |
| 7 | _module_cmds_disk_issue | `_canon_caseless(seg)`→`seg.casefold()` | config | 紅(4 條) |
| 8 | _module_cmds_disk_issue | 比對端改 `nfc(n).casefold()` | config | 紅(5 條) |
| 9 | _module_cmds_disk_issue | `sorted(names)`→`names` | config | 存活(q5) |
| 10 | _module_cmds_disk_issue | `nfc(real)==nfc(seg)`→`!=` | config | 紅(Core/Money 列) |
| 11 | _module_cmds_disk_issue | 該式→`True` | config | 紅 |
| 12 | _module_cmds_dir_probe | 拿掉 `os.listdir` | config | 紅(b/m 權限 300) |
| 13 | _module_cmds_dir_probe | 拿掉 `os.stat` | config | 紅(c/m 權限 400) |
| 14 | _module_cmds_dir_probe | 例外只接 FileNotFoundError | config | 紅(路徑中間是一支檔) |
| 15 | _module_cmds_dir_probe | 例外只接 NotADirectoryError | config | 紅(11 條) |
| 16 | _module_cmds_dir_probe | `errno !=`→`==` | config | 紅(300 個字那列) |
| 17 | _module_cmds_dir_probe | 條件→`False`(永遠不丟) | config | 紅(權限 0 那列) |
| 18 | _module_cmds_dir_probe | 無條件 `raise` | config | 紅(300 個字那列) |
| 19 | _module_cmds_dir_probe | `_GRADLE_BUILD_NAMES[0]`→`[-1]` | config | 存活(等價,見 q6) |
| 20 | _module_cmds_key_issue | 拿掉 `_module_cmds_dir_probe(mdir)` | config | 紅(權限 0 那列) |
| 21 | _module_cmds_check | 篩選反向 `isinstance(k,str)` | config | 紅(22 條) |
| 22 | _module_cmds_check | `if odd:`→`if False:` | config | 紅(`'<' not supported` 例外) |
| 23 | _module_cmds_check | 訊息裡 `len(odd)`→`len(odd)+1` | config | 存活(q2) |
| 24 | _module_cmds_check | `odd[0]`→`odd[-1]` | config | 紅 |
| 25 | _module_cmds_check | 型別名→`str(k)` | config | 紅(4 條) |
| 26 | _module_cmds_warn_once | 記號的根拿掉絕對路徑 | config | 紅(相對路徑 . 換工作目錄那列) |
| 27 | _module_cmds_warn_once | 記號少 msg | config | 存活(q3) |
| 28 | _module_cmds_warn_once | 記號少 plat | config | 存活(等價,見 q6) |
| 29 | _module_cmds_warn_once | `key not in`→恆真 | config | 紅(同一次執行再載入不重印) |
| 30 | _module_cmds_warn_once | `_stderr_is_real()`→`True` | config | 紅(標準錯誤被收起來那列) |
| 31 | _module_cmds_warn_once | `_stderr_is_real()` 反向 | config | 紅(7 條) |
| 32 | _module_cmds_warn_once | `add(key)`→`pass` | config | 紅(再載入不重印) |
| 33 | _module_cmds_top_ignored_warn | 拿掉 `isinstance(top, dict)` | config | 紅(test 是清單時丟例外) |
| 34 | _module_cmds_top_ignored_warn | 判法改 `top.get("module_cmds")` | config | 紅(null 那列) |
| 35 | _module_cmds_top_ignored_warn | 拿掉 `!= {}` | config | 紅(空物件 `{}` 那列) |
| 36 | _module_cmds_top_ignored_warn | 拿掉 `"module_cmds" in top` | config | 紅(KeyError) |
| 37 | _module_cmds_top_ignored_warn | 呼叫換成 `pass` | config | 紅(3 條) |
| 38 | _module_cmds_top_ignored_warn | 改成直接 print | config | 紅(不重印那列) |
| 39 | load_platforms | 拿掉新加的呼叫 | config | 紅(3 條) |
| 40 | _kill_module_group | `if not pe or not pe.get("module_cmds")`→`if not pe` | kill | 存活(等價,見 q6) |
| 41 | _kill_module_group | 加回 `module_cmds_error` 子句(修前寫法) | kill | 存活(等價) |
| 42 | _kill_module_group | 拿掉共用查法錯誤句的 `_MODULE_CMDS_TAG` | kill | 紅(一半表內一半表外開頭) |
| 43 | _kill_module_group | 拿掉多項句的 `_MODULE_CMDS_TAG` | kill | 紅(2 條) |
| 44 | _kill_module_group | `len(items) > 1`→`> 2` | kill | 紅(3 條) |
| 45 | _kill_module_group | `sep=";"`→`"、"` | kill | 紅(逐字那列) |
| 46 | _kill_module_group | 回傳換成 `items[0][0]` | kill | 紅(三條配方分兩組) |
| 47 | _kill_module_group | 換成 `";".join(...,show=)` | kill | 紅(`join() takes no keyword`) |
| 48 | _kill_module_group | 逐模組清單切 `[:99]` | kill | 紅(三百模組那列) |
| 49 | _bt_mc_cache | `tails` 與 `reasons` 順序對調 | pre | 存活(等價,見 q6) |
| 50 | _bt_mc_cache | 拿掉 reasons 後備 | pre | 紅(低風險推送共用一份) |
| 51 | _bt_mc_cache | 拿掉 tails 後備 | pre | 紅(2 條) |
| 52 | _bt_mc_cache | 一律自建 | pre | 紅(3 條) |
| 53 | _BtReasons | `self.mc_cache=None` | pre | 紅 |
| 54 | _BtTails | 預設改成新建一份 | pre | 存活(等價,見 q6) |
| 55 | _spec_gate_judge_items | `tails.mc_cache = cache`→`pass` | pre | 紅(修正關卡共用一份) |
| 56 | _bound_tests_check | `_BtReasons()` 不帶快取 | pre | 紅 |
| 57 | _bound_tests_check | `_BtReasons(...)`→`{}` | pre | 紅 |
| 58 | _spec_gate_runnable | 一律自建快取 | pre | 紅(規格閘索引建兩次) |
| 59 | _spec_gate_run_clauses | 不往下傳 cache | pre | 紅 |
| 60 | _spec_gate_regress | 不往下傳 cache | pre | 紅 |
| 61 | cmd_spec_gate | 開跑前檢查不傳 `_mc_cache` | pre | 紅 |
| 62 | cmd_spec_gate | 跑條款不傳 | pre | 紅 |
| 63 | cmd_spec_gate | 相依回歸不傳 | pre | 紅 |
| 64 | cmd_loop_fix_check | 跑那一步不傳 | pre | 紅 |
| 65 | _module_cmd_items | 索引鍵 `(root, plat)`→`plat` | targets | 紅(同名不同根那列) |
| 66 | _module_cmd_items | 索引鍵少 plat,剩 `(root,)` | targets | 存活(q4) |
| 67 | _module_cmds_some | 切片 `+1` | bt | 紅(三百模組那列) |
| 68 | _module_cmds_some | `>`→`>=` | bt | 存活(q1) |
| 69 | _module_cmds_some | 「等 N 處」的 N 不減上限 | bt | 紅 |
| 70 | _module_cmds_some | `sep.join`→`"、".join` | bt | 紅(5 條) |
| 71 | _module_cmds_some | 上限 5→6 | bt | 紅 |
| 72 | _module_cmds_some | 上限 5→4 | bt | 紅 |
| 73 | _bt_multi_detail | 排序條件 `>`→`>=` | bt | 存活(q1) |
| 74 | _bt_multi_detail | 排序鍵拿掉負號 | bt | 紅(最差的先列那列) |
| 75 | _bt_multi_detail | 不排序 | bt | 紅 |
| 76 | _bt_multi_detail | `.get(..., 0)`→`9` | bt | 存活(等價,見 q6) |
| 77 | _bt_multi_detail | 逐項改用 `judged` 而非 `rows` | bt | 紅 |
| 78 | _bt_multi_detail | 改成 `";".join(parts)`(沒上限) | bt | 紅(說明長 12695 字) |
| 79 | _bt_multi_detail | 標題項數 `len(judged)`→`len(rows)` | bt | 存活(等價,見 q6;`rows` 與 `judged` 同長) |
| 80 | _bt_multi_detail | 分隔 `;`→`、` | bt | 紅(5 條) |
| 81 | _bt_multi_detail | 拿掉每項後面的「——說明」 | bt | 紅(5 條) |

**總數:改壞 81 處,紅 66 處,存活 15 處。**

存活 15 處是 2、9、19、23、27、28、40、41、49、54、66、68、73、76、79。第 79 列的結果欄我原寫「紅」,實際輸出是 `39 passed, 0 failed`,已更正為存活。

存活的判斷:
- 等價:2、19、28、40、41、49、54、76、79(共 9 處,見 q6)。
- 真正的測試缺口:9、23、27、66、68、73,併成 q1 到 q5(都是 minor)。

## Findings

### q1 恰好五項的邊界沒被測到(_module_cmds_some 與 _bt_multi_detail)
severity: minor
blocking: 否
依據: repro: 把 `if len(vals) > _MODULE_CMDS_LIST_MAX else` 改成 `>=`(#68),或把 `if len(judged) > _MODULE_CMDS_LIST_MAX:` 改成 `>=`(#73),跑 `t_bound_tests_module_cmd`。
```
68  t_bound_tests_module_cmd  39 passed, 0 failed
73  t_bound_tests_module_cmd  39 passed, 0 failed
```
引句:「shown + (f" 等 {len(vals) - _MODULE_CMDS_LIST_MAX} 處" if len(vals) > _MODULE_CMDS_LIST_MAX else "")」
失敗場景:正好五個同名模組時,#68 的改壞會多印「等 0 處」。#73 的改壞會讓正好五項時多做一次排序,改變項目順序。測試只用 300 項和 2 項,5 與 6 這個邊界沒有。
歸因:有證據的修復回歸候選(此上限是本輪新加的,#67、#71、#72 已證明守得住常數本身,只有邊界缺)。

### q2 「現在有 N 個鍵不是字串」的 N 沒被斷言(_module_cmds_check)
severity: minor
blocking: 否
依據: repro: 把 `現在有 {len(odd)} 個鍵` 改成 `{len(odd)+1}`(#23),跑 `t_module_cmds_config`。
```
23  t_module_cmds_config  86 passed, 0 failed
```
引句:「現在有 {len(odd)} 個鍵不是字串(第一個是 {_module_cmds_show(odd[0])})」
失敗場景:使用者看到的個數比實際多一個。新測試只斷言開頭與「第一個是 型別」,四組輸入裡有三組只有一個非字串鍵,也沒驗個數。
歸因:有證據的修復回歸候選(這條訊息是本輪新加的)。

### q3 警告「只講一次」的記號不含訊息本身(_module_cmds_warn_once)
severity: minor
blocking: 否
依據: repro: 把 `key = (os.path.abspath(str(root)), plat, msg)` 改成 `(os.path.abspath(str(root)), plat)`(#27),跑 `t_module_cmds_config`。
```
27  t_module_cmds_config  86 passed, 0 failed
```
引句:「key = (os.path.abspath(str(root)), plat, msg)」
失敗場景:同一個根、同一個平台先後有兩句不同的警告(例如先鍵寫錯、改完後另一個鍵又寫錯)時,第二句會被吞掉。
歸因:有證據的修復回歸候選。這個函式是本輪從舊程式抽出來的,抽出前的寫法含 msg,測試沒守到。

### q4 索引快取鍵少了平台名沒被抓到(_module_cmd_items)
severity: minor
blocking: 否
依據: repro: 把 `ik = (str(p.get("root")), plat)` 改成 `ik = (str(p.get("root")),)`(#66),跑 `t_module_cmd_targets`。
```
66  t_module_cmd_targets  44 passed, 0 failed
```
引句:「ik = (str(p.get("root")), plat)」
失敗場景:兩個平台指向同一個根、profile 不同時會互相拿到對方的索引。測試只守了「同名平台、不同根」(#65 紅),沒守「同根、不同平台」。
歸因:有證據的修復回歸候選(鍵格是本輪新加的)。

### q5 磁碟名比對時排序拿掉沒被抓到(_module_cmds_disk_issue)
severity: minor
blocking: 否
依據: repro: 把 `for n in sorted(names) if _canon_caseless(n) == want` 的 `sorted(names)` 改成 `names`(#9),跑 `t_module_cmds_config`。
```
9  t_module_cmds_config  86 passed, 0 failed
```
引句:「real = next((n for n in sorted(names) if _canon_caseless(n) == want), None)」
失敗場景:同一層有兩個不分大小寫相同的資料夾(Linux 可以)時,報出的磁碟寫法會隨 `os.listdir` 的順序變動。
歸因:有證據的原有漏查(排序是舊程式就有的,這輪只改了比對鍵)。

### q6 等價與不構成缺口的存活(合併說明)
severity: minor
blocking: 否
依據: repro: #2、#19、#28、#40、#41、#49、#54、#76、#79 各自改壞後跑對應測試,全部 0 failed。
```
2   t_module_cmds_config      86 passed, 0 failed
40  t_guard_kill_module_cmd   25 passed, 0 failed
79  t_bound_tests_module_cmd  39 passed, 0 failed
```
引句:「return unicodedata.normalize("NFD", unicodedata.normalize("NFD", s).casefold())」
等價理由:
- #2:我對 U+0000 到 U+10FFFF 全部單一碼位,加上 60 萬組隨機 1 到 4 碼位的組合,都量不到 `NFD(casefold(NFD(s)))` 與 `casefold(NFD(s))` 不同,最外層 NFD 在目前 Unicode 版本下實際上多餘。該修補的註解宣稱它必要,這點是文件上的疑義,不是測試缺口。
- #19:`os.stat` 對任一個建置檔名,權限錯誤的行為一樣。
- #28:訊息已含平台名,多平台時記號少 plat 不影響結果。
- #40、#41:表有錯的平台資料沒有 `module_cmds`,兩種寫法都走到同一個錯誤列,輸出相同。我對照過 `scripts/lumos` 約 32055 行那段,表有錯的檢查排在「同名多模組」之前,所以分組鍵不同也不影響結果。
- #49:`tails` 與 `reasons` 不會同時帶快取。
- #54:`_BtTails` 預設就算自建,也等同 `_run_bound_tests` 自建。
- #76:`_BT_VERDICT_RANK.get(..., 0)` 的預設值只對不認得的判定碼才有意義。
- #79:`rows` 與 `judged` 同長,標題項數不變。
歸因:未判定(等價,無行為差異)。

## 弱測試檢查
- 預期值由被測函式或同一常數算出:新增的測試多半寫死逐字句(例如 `"等 295 處"`、`"\\u200b" * 80 + "…"`),這類弱測試我沒看到。
- 「不應」類斷言沒被走到:`"讀不到" not in msg` 這組有對照列(權限改回來之後同三個鍵都過),所以那條路確實有走到。
- 假輸入形狀:我只讀到「鍵不是字串」那組用呼叫端自己給的字典,設定檔讀出來一定是字串,所以這個輸入形狀在實際使用中不會出現。測試有標明這點。

## 三問
1. **原問題的修復有什麼行為證據?** 權限三列與零寬字元三列各有改壞即紅的證據(#12、#13、#16 到 #20、#4 到 #6)。D145 比對規則(#1、#3、#7、#8)、最上層提醒(#33 到 #39)、快取往下傳(#50 到 #64)、殺傷力的固定開頭(#42、#43)、五項上限(#67 到 #72、#74 到 #75、#78)都被守住。證據是上面的統計表。
2. **修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?** 我用 `t_module_cmds_config`、`t_module_cmd_targets`、`t_bound_tests_module_cmd`、`t_bound_prechecks_module_cmd`、`t_guard_kill_module_cmd` 各跑過一次,原版(未改壞)全綠;`t_platform_cmd_key` 我沒有單獨跑,也沒用它抓到任何改壞。相鄰路徑裡「同根不同平台」(#66)與「恰好五項」(#68、#73)沒被測試守住。
3. **新發現的同一案例在修前、修後各是什麼結果?** 修前版本沒有保存,無法直接比較。#1 把比對換回「NFC 再去大小寫」(修前寫法)後,新增的 U+1E9B U+0323 對 U+1E69 那列變紅,可以間接證明修後的行為比修前好;#41 把殺傷力的 `module_cmds_error` 子句加回去(修前寫法)則全綠,證明那條拿掉後行為相同。其餘未判定。

總結:最高等級 minor,共 6 條(q1 至 q6)。
