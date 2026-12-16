severity: minor

## 發現

### W1:路徑中間是繞圈符號連結時,訊息改講「沒有建置檔」
severity: minor
blocking: 否
依據: repro: 在專案根放 `loopA -> loopA`(自己指自己的符號連結),對鍵 `loopA/x` 呼叫 `_module_cmds_key_issue`,同一份腳本分別載入修前版(503e2e8)與修後版

```
loopA/x old (None, ':讀不到資料夾 …/proj/loopA/x,無法核對鍵的寫法')
loopA/x new (None, '指的資料夾裡沒有 Gradle 建置檔(build.gradle.kts、build.gradle);鍵要寫模組自己的資料夾(相對平台根)')
```

引句:「資料夾不存在、路徑中間是檔案、名字長到檔案系統建不出來、那個檔名是繞圈的符號連結(資料夾本身進得去)」
失敗場景:修補把 `errno.ELOOP` 一律當成「沒有建置檔」,理由只寫「那個檔名是繞圈的符號連結」。但 ELOOP 也會在路徑中間的資料夾繞圈時出現(上面的 `loopA/x`)。這時資料夾本身進不去,訊息卻叫使用者去改「鍵要寫模組自己的資料夾」,而不是去修符號連結。
來源:POSIX 基本定義 4.16 Pathname Resolution(https://pubs.opengroup.org/onlinepubs/9799919799/basedefs/V1_chap04.html):"If the system detects a loop in the pathname resolution process, pathname resolution shall fail with functions reporting an [ELOOP] error"。規格沒有按「中間或最後一段」分 errno,所以不能只靠 errno 區分。
歸因:有證據的修復回歸(修前版對同一鍵講「讀不到資料夾」,修後版講「沒有建置檔」)。影響很小:使用者照訊息改鍵,鍵還是不通,多繞一圈。

其餘的 minor 都併進下面「對照紀錄」,沒有另開 finding。

## 對照紀錄

**題 1 像空白的字。**
- UCD PropList.txt(https://www.unicode.org/Public/UCD/latest/ucd/PropList.txt)的 White_Space 共 25 個碼位:`0009..000D`、`0020`、`0085`、`00A0`、`1680`、`2000..200A`、`2028`、`2029`、`202F`、`205F`、`3000`。
- 其中 Zs 是 `0020`、`00A0`、`1680`、`2000..200A`、`202F`、`205F`、`3000`。White_Space 比 Zs 多出 `09–0D`、`0085`、`2028`、`2029`,這些是控制字元、Zl、Zp。
- 我對 `_module_cmds_show("a"+c+"b")` 實跑,結果如下。
  - 控制字元、Zl、Zp(`0009`、`0085`、`2028`、`2029`)、方向控制字(`200E`、`202E`、`2066`)、`FEFF` 與孤立代理(`D800`)都被 `_out_clean` 先換成一般空白,沒有原樣漏出。
  - 其餘各碼位都被跳脫成可見的 `\uXXXX`:Zs 全部、`2800`、`3164`、`115F`、`1160`、`FFA0`、`17B4`、`17B5`、`034F`、`180E`(現在是 Cf)、`200B`、`200C`、`200D`、`2060–2064`、`00AD`、`061C`。
  - 基本平面外的字用 8 碼:`1D159` 輸出 `\U0001d159`,`E0020` 輸出 `\U000e0020`,`1BCA0` 輸出 `\U0001bca0`。
- 結論:只加 Zs 加上既有的看不見判定,這批碼位沒有漏網。我沒有逐一枚舉全部碼位,只驗了上面這些。
- 業界的 Trojan Source、TR36、TR39 做法我沒開原文,這題判不準(沒有搜尋這個詞)。

**題 2 跳脫寫法。**
- `\uXXXX` 與 `\UXXXXXXXX` 都是固定位數(Python、C 都是),所以 4 碼和 8 碼混用不會有歧義:後面接十六進位字元時,讀法仍然固定。
- 孤立代理已被 `_out_clean` 換成空白,實測 `D800` 輸出 `a b`。
- 這題我只用實跑佐證,沒有開規格原文。

**題 3 權限。**
- POSIX 4.7 的原文是 "If read, write, or directory search permission is requested, access shall be granted."(對有權限的程序而言)。我只拿到這個 4.7 的摘要,沒有逐字確認「讀取管列名字、搜尋管經過」那句。
- 實跑結果:
  - 權限 `311` 且有建置檔的資料夾,修前講「讀不到」,修後正確通過(`modC` 回 `('modC', None)`)。
  - 上層權限 `000`,修前與修後都講「讀不到」。
  - 資料夾權限 `644`(可列、不能進),新舊都講「讀不到」。
- macOS 的 TCC 回 EPERM、ACL、FUSE 的 errno 我沒有查到來源,也沒有實測。這題判不準。
- Python 的 `PermissionError` 在 3.3 以後同時涵蓋 EACCES 與 EPERM。這是我的既有知識,沒有重新查證。程式對這些 errno 的處理走 `raise`,不受影響。
- 另外查到:當資料夾進不去時,`build.gradle.kts` 本身才是第一個 stat 的名字;`_GRADLE_BUILD_NAMES[0]` 若不存在回 ENOENT,仍符合程式的預期。

**題 4 `os.path.abspath` 當索引鍵。**
- `abspath` 不解符號連結。同一個根經符號連結(例如 macOS 的 `/tmp` 指向 `/private/tmp`)進來,只會多建一次索引,不會出錯。其他工具(Gradle、Bazel、git)的快取鍵我沒有查,判不準。

**題 5 Gradle。**
- `TestFilter.isFailOnNoMatchingTests` 預設為 true,從 Gradle 2.6 起:"Returns whether the task should fail if no matching tests where found. The default is true."(https://docs.gradle.org/current/kotlin-dsl/gradle/org.gradle.api.tasks.testing/-test-filter/is-fail-on-no-matching-tests.html)。
- 多專案建置在根目錄帶 `--tests`,會對每個有 `test` 任務的子專案套用,找不到的子專案就失敗(討論串 https://discuss.gradle.org/t/multi-module-build-fails-with-tests-filter/25835)。
- `buildFileName` 確實可以在設定檔改:`project(":project-a").buildFileName = "project-a.gradle.kts"`(https://docs.gradle.org/current/userguide/multi_project_builds.html)。該頁也確認「巢狀子專案」是 Gradle 的概念,連結沒有失效。
- 「整套跑上層模組的指令,巢狀模組的測試判綠而沒跑到」這句:若上層指令是 `:core:money:test` 這種帶專案路徑的,只跑那個專案本身的 test,巢狀子專案的測試確實不會被跑到。官方頁面沒有直接寫這件事,我查到的只是 `test` 任務屬於該專案,所以這句是合理推論。若上層指令是不帶專案路徑的 `./gradlew test`,巢狀模組的測試反而會被跑到。筆記沒有分這兩種情況,屬於引得不夠精確的範圍(minor,不另開 finding)。
- 筆記說的「出口」是「改回預設建置檔名,或不要把它的上層列進表」,與上述 Gradle 行為相符。

**題 6 引用核對。**
- D145 的公式 NFD(toCasefold(NFD(X))) 與程式相符,"U+1E9B U+0323 與 U+1E69" 的例子我沒有開規格原文核對,判不準。
- Python `os.path.isfile` 對沒有權限也回 False:我沒開文件,判不準。
- Gradle multi_project_builds 連結有效。POSIX 連結有效。

## 三問

① 原問題的修復效果:
- 權限 `311`、建置檔查得到的資料夾,修前被講成「讀不到」,修後正常通過(`modC`)。
- 超出基本平面的字改用 8 碼跳脫,實測 `1D159` 等都輸出 `\U0001d159` 這種寫法。
- Zs 的空白字(`00A0`、`3000`、`2000–200A`、`202F`、`205F`、`1680`)都被跳脫成可見的 `\uXXXX`。

② 相鄰路徑:
- 「上層權限 `000`」「資料夾 `644`」兩種「進不去」仍講「讀不到」,與修前一致。
- 資料夾不存在、路徑中間是檔案、名字太長,這些情形我沒有逐一實跑,只靠讀程式推論,仍講「沒有建置檔」。
- 路徑中間繞圈符號連結這條相鄰路徑改變了結果,見 W1。

③ 新發現案例(W1)的修前與修後:
- 修前:`:讀不到資料夾 …/proj/loopA/x,無法核對鍵的寫法`
- 修後:`指的資料夾裡沒有 Gradle 建置檔…;鍵要寫模組自己的資料夾`

最高等級 minor,共 1 條 finding(W1)。

我的臨時目錄 `/tmp/lumos-seat-work/code-多模組依模組選測試指令/世界-sonnet` 已刪。
