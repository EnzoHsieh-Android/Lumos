severity: minor

鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/6699fcfa…json.warming` 不存在,我沒動它,照派工詞審查。圖譜鏡頭:派工詞的 `LUMOS-LENS` 段寫「沒附固定席節點」,所以沒有節點可逐條判。

## Finding

### G1 修補自稱已修的「能進不能列」資料夾,其實只修了一半
severity: minor
blocking: 否
依據: repro: 在臨時目錄造 `repo/core/money/build.gradle`,把 `core` 改成 mode 0o311 後呼叫 `_module_cmds_key_issue({"core/money":"./gradlew test"}, "core/money", root)`。修前 503e2e8d 與修後 f4371c05 各跑一次
```
== new (f4371c05)
parent 311 -> (None, ':讀不到資料夾 .../repo/core/money,無法核對鍵的寫法')
parent 111 -> (None, ':讀不到資料夾 .../repo/core/money,無法核對鍵的寫法')
normal     -> ('core/money', None)
== old (503e2e8d)
parent 311 -> (None, ':讀不到資料夾 ...')   (同上)
```
引句:「用列目錄當判準會把「能進不能列」的資料夾(權限 311、100 這類,裡面的建置檔明明拿得到)講成讀不到(代碼審 r2 通才、世界兩席)。」

失敗場景:
- 修補把 `_module_cmds_dir_probe` 的 `os.listdir` 拿掉,理由是「能進不能列的資料夾,建置檔明明拿得到」。
- 但 `_gradle_has_build(mdir)` 為真之後,`_module_cmds_key_issue` 照舊呼叫 `_module_cmds_disk_issue`。
- `_module_cmds_disk_issue` 對鍵的每一層都 `_module_cmds_listdir(here)`,這個函式就是 `os.listdir`。
- 鍵 `core/money` 的上層 `core` 若是 311,建置檔拿得到,但 `listdir(core)` 丟 `PermissionError`。
- 該錯誤被 `except OSError` 接住,仍回「讀不到資料夾」。
- 這個平台的 `module_cmds` 因此整表判錯。依 `_module_cmd_items`,該平台所有綁定測試判「證不出」。
- 修前修後結果相同。修補只改了 probe,沒處理 disk_issue 這個同形的列目錄路徑,所以 docstring 的宣稱與行為不符。

歸因:有證據的原有漏查。修補沒有造成回歸,但宣稱修好的情形仍會出錯。兩版查證命令與輸出如上。

## 三問回答

**① 原問題的修復效果**
- 消毒:`_module_cmds_show("a\u00a0b\u3000c😀 d")` 修前輸出 `'a\xa0b\u3000c😀 d'`,修後輸出 `'a\\u00a0b\\u3000c😀 d'`,NBSP 不再與一般空白同形。
- 長度上限:200 個 U+3000 截到 80 個再跳脫,輸出 481 字,與註解「一段 481」相符。
- 一併驗過 U+2800、U+3164、U+115F、U+180E、U+00AD、U+034F、U+17B4、U+FFA0、U+1680、U+202F、U+205F,全部被跳脫。
- 探測改成「查不到建置檔才問」:上層或本層沒有進入權限時會丟 `OSError`,輸出「讀不到資料夾」(原因同 G1 的 111 實測)。
- 快取鍵改絕對路徑,我只讀了程式,沒另做行為實驗。

**② 修補處的正常、錯誤與相鄰呼叫路徑**
- 正常路徑 `('core/money', None)` 修前修後相同。
- `_BtTails(cache)` 的新簽名:我搜了 `_BtTails(` 與 `.mc_cache`,沒有殘留的建好後賦值,唯一呼叫端是 `_spec_gate_judge_items`。
- `_BtReasons(_mc_cache)` 的路徑不受影響。
- `ELOOP` 與 `ENAMETOOLONG` 只在建置檔查不到之後才被吞成「沒有建置檔」,方向合理。
- 未通過的相鄰路徑只有 G1:能進不能列的上層資料夾,走到 `_module_cmds_disk_issue` 仍判讀不到。

**③ 新發現案例的修前修後**:G1 修前與修後都是「讀不到資料夾」,沒有回歸。

## 已驗與未驗
- 已驗:消毒的長度與覆蓋範圍、G1 的修前修後比較、`_BtTails` 與 `_BtReasons` 各呼叫端。
- 未驗:
  - 實際跑 `_run_bound_tests`、規格閘與修正關卡的整條路徑,以及快取鍵改絕對路徑對相對根 `.` 的行為。
  - 整個過程沒跑任何測試檔,也沒套用 repo 的 `-k` 測試。
  - 修正關卡兩份快取(`_bound_tests_check` 另建一份)的說法我沒追。
  - Windows 與 NFD 檔案系統上的行為。
- 其餘八個角度逐項找過,沒有講得出具體失敗輸入的候選。

總結:最高等級 minor,共 1 條(G1,非阻擋)。

臨時檔留在 `/tmp/lumos-seat-work/code-多模組依模組選測試指令/通才-sonnet/`,尚未清理。
