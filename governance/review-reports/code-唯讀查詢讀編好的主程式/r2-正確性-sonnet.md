severity: major

**改名漏改一處,S9「擺環境時丟例外」那格測試現在抓不到錯**

severity: major

blocking: 是

引句:「("擺環境時丟例外", shared, shared.read_text(encoding="utf-8") + "\n_Runpy._run_module_as_main = lambda *a: 1/0\n")):」

依據: repro: 取 ef1e09c65 的 scripts、skills 到臨時目錄,把入口範本改壞成「`run()` 開始後的例外一律往外丟」,再跑 `lockf -k /private/tmp/sharedbuild.WL6d/seat.lock python3.14 <副本>/scripts/test_lumos.py -k t_query_launch_broken_falls_back`;然後只把測試裡的 `_Runpy.` 改成 `Runpy.`,重跑一次

```
(入口改壞,測試照現在的寫法)
  ✓ S9 共用模組丟例外:改跑原檔、只跑一次
  ✓ S9 擺環境時丟例外:改跑原檔、只跑一次
9 passed, 0 failed
(入口改壞,測試裡的名字改成 Runpy)
  ✗ S9 擺環境時丟例外:改跑原檔、只跑一次  ((1, '', 'Traceback ... return run() ... Runpy._run_module_as_main = lambda *a: 1/0 ... ZeroDivisionError: division by zero'), 0, 1)
8 passed, 1 failed
```

位置:`scripts/lumos_tests/test_query_launch.py:423`。

- **原因:** 修補把 `shared_build.py` 的 `_Runpy` 改名成 `Runpy`,這支測試附加在共用模組尾端的那行仍叫舊名。
- **結果:** 載入共用模組時就丟 `NameError`,這格實際上只是重複上一格「共用模組丟例外」。它根本沒走到 `run()`,而入口照樣改跑原檔,所以是綠的。
- **抓不到的改壞:** 入口把擺環境階段的錯當成主程式自己的錯,往外丟而不改跑原檔。使用者會看到查詢直接失敗。這是 S9 與承諾④要保護的行為。
- **文字不符:** 同一支測試的說明已改寫成「`Runpy` 那格紅」,實際上不會紅。
- **改法:** 把那個字串改成 `Runpy.`。最好再加一個前置斷言,確認那格的例外真的是在 `run()` 裡丟的。固定席筆記 `Systems/測試假綠形態` 的合約要求的正是這一點。

歸因:有證據的修復回歸。兩版查證用同一支小實驗:假主程式加 `entry_bytes` 產生的入口,分別套「改壞/沒改壞」,共用模組尾端附 `_Runpy.` 或 `Runpy.`。

```
before(b7f713b00) append=_Runpy entry_mutated=True  rc=1 err='ZeroDivisionError: division by zero'   ← 測試寫法抓得到
after (ef1e09c65) append=_Runpy entry_mutated=True  rc=0 out='START'                                  ← 抓不到
after (ef1e09c65) append=Runpy  entry_mutated=True  rc=1 err='ZeroDivisionError: division by zero'
```

### 三問

兩版都用 `git archive <提交> scripts skills | tar -x` 取到臨時目錄。安裝類一律用 `env -i HOME=<臨時目錄> PATH=/usr/bin:/bin`。

**① 原問題有沒有修好**

| 症狀 | 指令 | 修前 → 修後 | 判定 |
|---|---|---|---|
| 2 遮罩 002、沒有 `.local` | `umask 002; lumos install` | 「share/lumos 或它的上層別人能寫」,捷徑停在原檔 → 捷徑指到 `entry.py` | 已修復 |
| 3 入口檔資料夾 0500 時解除安裝 | `lumos uninstall` | rc=1 `PermissionError`,skills 剩 15 個 → rc=0,剩 0 個 | 已修復 |
| 3 第三行是 `{[]}` | `lumos uninstall` | rc=1 `TypeError` → rc=0 | 已修復 |
| 4 遞迴上限 | 小假主程式往下呼叫到撞上限 | 直接跑 999、經入口 995 → 兩者都 999 | 已修復 |
| 5 `.cache` 是 0777 | `lumos install` | 沒講快取不能用 → 多印「~/.cache/lumos/build 建不起來,或…」 | 已修復 |
| 5 捷徑換不上去 | 直接呼叫 `_swap_symlink`,目標是資料夾 | 留下 `.tmp` → 沒有殘留 | 已修復 |
| 5 不帶 `--force` 的提示 | 指到別處的入口再跑 `install` | 修後 rc=2,印出實際的主程式路徑(修前這一格我的實驗步驟沒建出情境) | 修後正確,修前未判定 |
| 6 `HOME` 是相對路徑 | `trusted_box(".cache","lumos","build")` | 在目前資料夾建出 `.cache` → 回 `None`,什麼都沒建 | 已修復 |
| 1 解除安裝兩道判斷與換回原檔的測試 | 只讀了新增的斷言 | 邏輯上拿掉判斷會刪到使用者的檔而轉紅 | 未實跑改壞,未判定 |
| 7 改名與文件 | `grep -rnE "_Runpy\|\b_pick\(" scripts skills docs/...` | 只剩 `test_query_launch.py:423` 一處指舊物(其餘同名是別支檔自己的函式) | 改名沒改完,見上面發現;讀過的文件段落沒看到新的不符 |

**② 修補處的其他路徑**

- **遞迴上限:** 不帶參數、`-P`、`-O`、`-X utf8`、`-X frozen_modules=off`、`-I`、`PYTHONSAFEPATH=1` 七種下,直接跑、剛編好、讀編好的、清單外改跑原檔都是 999。清單外改跑原檔時上限仍是 1000,沒有被加高。正常路徑成立。
- **安裝提早建資料夾:** 乾淨家目錄與重裝(既有 `~/.local`)正常;一般的解除安裝有收掉 `build/`。
- **Windows:** 沒有機器可跑,未判定。讀碼看到 Windows 上新建的 `~/.local`、`~/.local/bin` 現在以 0700 建立,我沒有找到會因此出錯的情境。
- **沒有啟動檔的複本:** 只讀碼,`_install_entry` 提早回 0;這次沒實跑。
- **舊名字:** 正式程式沒有人再叫舊名,只有上面那支測試。

**③ 新發現在兩版的結果**

修前抓得到這個改壞,修後抓不到,輸出見發現本文。

### 固定席與證據包

**固定席筆記**
- `Systems/測試假綠形態`:受影響。上面那格正是「現場走不到被測分支」。
- `Systems/lumos-cli-lifecycle`:重新注入 CLAUDE.md 的那段程式沒被改到,不影響。
- `Systems/lumos-cli-read`:`search` 預設排除作廢節點的邏輯沒改,編好的那份與原檔同源,不影響。
- `Systems/guard-kill`、`Systems/bound-tests-gate`:判定與閘的程式沒改,掛鉤仍改叫原檔,不影響。
- `Systems/codex-harness`、`Systems/測試共用主程式`、`Systems/測試執行器`:只有改名與入口相關改動。除上面那一格外不影響。

**pitfalls 檔案 handle 各筆**

誤報: Efc62553a2758, E35805813d576, Ecf3266f0d298, Ed10063f2b906, E062413a3e973, E5eb564a6d5e0, Eb06dd8b772a0, Ee1438cfa5832, E370eac291cd3, E59d869762c47, E0bc078ca3419, E209c026ea311 理由:開檔都在 `with` 裡,`os.open` 拿到的描述子隨即交給 `with open(fd)`。

**棧別題與角色卡**
- 事件迴圈、並行、外呼三題不適用。
- 記憶體那題的表態(編好的那份超過 64 MB 就不讀)與程式相符。
- be-api-compat:改名的兩支函式與呼叫端在同一個目錄一起更新,舊掛鉤沒有新增相容問題。
- be-authz:這次沒有端點。

### 執行紀錄

- 實測前等到負載 55 才跑,`t_query_launch_broken_falls_back` 共跑兩次,都是一次一份、套 `lockf`。
- 沒有跑整套,也沒有改 repo。
- 臨時目錄與那次紅測試留下的 `gctl-run-zbjifumk` 現場都已刪掉。
