severity: minor

已驗範圍:`_module_cmds_show`、`_module_cmds_blanks`、`_module_cmds_dir_probe`、`_module_cmds_key_issue`、`_module_cmds_check`、`_module_cmd_items`(索引快取鍵)、`_BtTails`。修前 503e2e8d、修後 f4371c05 兩版都實跑。

## Finding

### B1 取絕對路徑讓「工作目錄被刪」從安靜退回變成未接住的例外
severity: minor
blocking: 否
依據: repro: `python3.14 t4.py old` 與 `python3.14 t4.py new`。這是我的臨時腳本,已隨臨時目錄刪除。腳本載入兩版 scripts/lumos,用相對根 `Path('.')` 的單平台設定載入平台,刪掉工作目錄後呼叫 `_module_cmd_items`。
```
== old  deleted cwd ([(None, './gradlew test --tests {method}', False, ())], None)
== new  deleted cwd EXC FileNotFoundError(2, 'No such file or directory')
```
引句:「ik = (os.path.abspath(str(p.get("root"))), plat)   # 根用絕對路徑」
失敗場景:平台有 module_cmds 表、根是相對路徑(單平台寫法的根是呼叫端傳的原樣),而跑到一半工作目錄被刪或換掉。`os.path.abspath` 要呼叫 `os.getcwd()`,所以 `FileNotFoundError` 會從 `ik = …` 這行丟出來。這一行在 `try/except OSError` 外面,修前的 `str(root)` 不會丟。`_run_bound_tests` 與殺傷力驗證經 `_module_cmd_items` 走到這裡,例外會直接穿出去。
備註:修前是安靜退回平台的 `run_cmd`,那本身也是錯的(表被無視)。新行為是崩出來,比較誠實,但函式沒有接。
歸因:有證據的修復回歸(兩版結果不同,差異只來自這一行)。

### B2 控制空白字被 `_out_clean` 先壓成一般空白,修補只處理了 Zs 那一半
severity: minor
blocking: 否
依據: repro: 載入修後版,對 `_module_cmds_check` 傳入 `{'module_cmds': {'a\tb': 'x'}}`,`'a\x00b'`、`'a\ud800b'`、`'a\u2028b'` 同樣各傳一次。
```
(None, '設定檔 w.module_cmds 的鍵「a b」不是合法的相對資料夾(…不含看不見的字元)')   # Tab、NUL、lone surrogate、U+2028 全部印成「a b」
(None, '設定檔 w.module_cmds 的鍵「a\\u00a0b」指的資料夾裡沒有 Gradle 建置檔…')       # NBSP 已修成看得見
(None, '設定檔 w.module_cmds 的鍵「a b」指的資料夾裡沒有 Gradle 建置檔…')            # 真的一般空白
```
引句:「訊息一律自己組,每一段來自外面的字都過 _module_cmds_show(截短再消毒)。」(`_module_cmds_check` 說明)。diff 本身的對應引句是:「t = _out_clean(str(v), _MODULE_CMDS_SHOW)」
失敗場景:鍵含 Tab、NUL、孤立代理字、U+2028 或 U+2029、BOM、方向標記時,`_out_clean` 先把它們換成 U+0020,後面的 `_module_cmds_blanks` 看不到了。使用者看到「a b」並被告知「含看不見的字元」,卻找不到是哪個字。這跟本輪要修的 NBSP 是同一個問題。
歸因:有證據的原有漏查。修前輸出同樣是「a b」(t1 的 tab、nl、nul、bom、ls、bidi 案例兩版相同)。本輪的修補沒有涵蓋到,但也沒有造成它。

### B3 探測只 stat 第一個建置檔名,建置檔是連結時原因會講錯
severity: minor
blocking: 否
依據: repro: 造 `m/build.gradle.kts` 是指向 `../hidden/b.kts` 的符號連結,`hidden` 權限設成 000,`m` 本身是 700。兩版都跑 `_module_cmds_key_issue({'m':'x'},'m',root)`。
```
old/new 皆: (None, ':讀不到資料夾 …/m,無法核對鍵的寫法')   # m 其實進得去,錯在連結目標
```
反向情形:`build.gradle` 是指向 000 資料夾的連結,`.kts` 不存在。兩版都講「沒有 Gradle 建置檔」,但建置檔其實在。
引句:「os.stat(os.path.join(mdir, _GRADLE_BUILD_NAMES[0]))」
失敗場景:建置檔本身是連結且目標在受限資料夾時,「讀不到資料夾 m」或「沒有建置檔」都指向沒錯的設定。這是少見的檔案系統狀態,所以只標 minor。
歸因:有證據的原有漏查(兩版輸出相同)。

### B4 資料夾本身是繞圈符號連結時,訊息從「讀不到」變成「沒有建置檔」
severity: minor
blocking: 否
依據: repro: 造 `a→b`、`b→a` 兩個互指的連結,key 寫 `a`,兩版都跑 `_module_cmds_key_issue`。
```
old: (None, ':讀不到資料夾 …/dloop/a,無法核對鍵的寫法')
new: (None, '指的資料夾裡沒有 Gradle 建置檔(build.gradle.kts、build.gradle);鍵要寫模組自己的資料夾(相對平台根)')
```
引句:「if e.errno not in (errno.ENAMETOOLONG, errno.ELOOP):」
失敗場景:函式說明把 ELOOP 限定成「那個檔名是繞圈的符號連結(資料夾本身進得去)」,但資料夾路徑本身繞圈也會得到 ELOOP,一併被放行。使用者被叫去改鍵,實際問題在連結。
歸因:有證據的修復回歸(兩版結果不同)。影響很小:兩句都沒錯得離譜,而且 `_module_cmds_disk_issue` 的「不能經過符號連結」檢查在建置檔查不到時本來就走不到。

## 已驗、沒問題的項目

- **G1 顯示消毒:**
  - 空字串、80 與 81 個字、全是超出基本平面的字、lone surrogate、組合字、截短落在代理對或組合字上、Tab 與換行,都沒有丟例外。
  - 修補只改變 Zs 類空白與 8 碼跳脫,其餘輸出兩版相同。
  - 長度上限實測:標籤字元 500 個 → 801,Zs 或零寬 500 個 → 481,與說明相符。
  - `None`、整數、bytes、tuple 都不丟例外。10^5000 這種整數會丟 `ValueError`,兩版相同,不可能從設定檔來。
- **G2 讀不到資料夾:**
  - 上層與模組資料夾各取 000、100、300、311、400、500、700 的 49 種組合,每組有無建置檔,共 98 格。
  - 與修前相同的有 77 格,差異全是改對的方向:能進不能列時照過或講「沒有建置檔」。
  - 上層 0、模組 400 或 000 仍講「讀不到」。
  - 建置檔是資料夾、斷掉的連結、路徑中間是檔、名字 300 與 5000 字元、相對根 `.`、`./`、`../x`、結尾斜線、根不存在、根是檔,兩版相同。
  - 第一個建置檔名是繞圈連結而另有真的建置檔時,修前講「讀不到」,修後照過(修復有效)。
  - 300 個模組的耗時:修前 0.052 秒,修後 0.046 秒。
- **G3 快取:**
  - 兩個 repo 共用一份快取、相對根 `.` 且中途換工作目錄,修前 B 拿到 A 的舊索引而退回 `base`,修後各自重建並拿到 `cmdB`(修復有效)。
  - `_BtTails(cache)` 與 `_BtReasons(cache)` 的給法,以及不給快取時,行為沒有變。修正關卡建兩次索引的註解與程式相符。
- **例外:** 根含 NUL 時兩版都丟 `ValueError`(修前來自 `listdir`,修後來自 `stat`),違反「不丟例外」的說明。根來自 repo 路徑,實務上到不了,所以不標。

## 三問

1. **原問題的修復效果:** 能進不能列的資料夾、繞圈連結排第一的建置檔名、相對根換工作目錄,三項都有修前紅、修後綠的行為證據(見上)。
2. **修補處相鄰路徑:** 權限 0 與 400 仍講「讀不到」,路徑中間是檔、名字過長與建置檔是資料夾仍講「沒有建置檔」。新退步只有 B1、B4。
3. **新發現同一案例的修前修後:** B1、B4 兩版結果不同,是修補引入的。B2、B3 兩版相同,是原有漏查。

## 圖譜鏡頭

沒附到(這次沒附固定席節點,鏡頭計算超時)。

## 未驗

- 以 root 身分跑、Linux、分大小寫的檔案系統。
- 全套測試與 `-k` 子集(派工要求不跑全套,我只實跑函式)。
- 殺傷力驗證那條路在真實 git repo 的端到端。

總結:最高等級 minor,共 4 條(B1、B4 為修補造成,B2、B3 為原有漏查)。
