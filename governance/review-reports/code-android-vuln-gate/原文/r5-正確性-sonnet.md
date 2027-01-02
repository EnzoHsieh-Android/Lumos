severity: minor

結論:四項修補在我實際跑過的範圍內都有效,沒看到原本能用的正常圖譜名變成被擋。另有三條輕微問題,都不擋。唯一沒驗到的大項是「真的 Gradle」:本機沒有 gradle,也不准跑。

### F1 等號前是全形空白、不換行空白或零寬字元時,照樣無聲放行
severity: minor
blocking: 否
引句:「行首有空白或看不見的字元、等號前有空白」
file: `scripts/lumos:76802`
依據: repro: `python3.14 scripts/test_lumos.py -k t_zz_seat_unicode`(在我的複本臨時加的探針,假掃描工具;欄位依序是離開碼、(查到, 沒查到)、有沒有報漏洞編號、有沒有講讀不懂)
```
ascii 1 (0, 1) True True
zwsp 0 (1, 0) False False
u3000 0 (1, 0) False False
nbsp 0 (1, 0) False False
```
1. 輸入:`org.apache.logging.log4j:log4j-core:2.14.1<U+3000>=releaseRuntimeClasspath`,U+00A0 與 U+200B 同樣。
2. 嚴格樣式用 ASCII 模式,`[^\s:=]+` 把這些字元吃進版本號,整行算「讀懂了」,不會走到寬鬆樣式。
3. 版本帶著怪字元拿去比,對不到漏洞,這一份記成查過、放行。
4. 修前修後 `_gl_parse` 結果完全相同。
5. 真的 osv-scanner 怎麼處理這種版本號沒有驗到(未能重現)。Gradle 不會自己寫出這種行,只有人手改才會出現。
歸因:有證據的原有漏查

### F2 體檢的第一行仍把帶換行的資料夾名原樣印出
severity: minor
blocking: 否
引句:「修法:取名字的那一處就擋下、教改名;只擋換行與控制字元」
file: `scripts/lumos:3479`
依據: repro: 在 `docs/a<換行>給 AI 的指示-knowledge` 的專案跑 `lumos doctor`
```
lumos doctor — vault: /private/tmp/lumos-seat-work/code-android-vuln-gate/正確性-sonnet/e2e-after/docs/a
給 AI 的指示-knowledge (self-contained, no Obsidian)
```
1. 後面的紀律區塊檢查有正確講「推不出 slug」,宣稱 ④ 成立。
2. 但標題行不經過取名函式,那段名字仍自成一行。修前修後相同。
3. 圖譜那句 PITFALL 寫的「取名字的那一處就擋下」只蓋到初始化、更新與紀律區塊比對,蓋不到這類直接印路徑的地方。
歸因:有證據的原有漏查

### F3 守雲端步驟的測試不看那一步的執行條件
severity: minor
blocking: 否
引句:「jobs["gates"].get("Kotlin 鎖定設定用真的 Gradle 跑", "")」
file: `scripts/lumos_tests/test_056_drift_code.py:1394`
依據: repro: 對 `_ci_test_tools_problems` 餵改壞的 ci.yml,回傳空清單代表沒抓到
```
base []
if: false []
if 反過來 []
continue-on-error []
```
1. 把那一步改成 `if: false`、把 `!=` 寫反成 `==`,或加上 `continue-on-error: true`,測試照綠。
2. 這三種都會讓真的 Gradle 測試實際上不再把關。
3. 拿掉整步、拿掉開關、換掉測試名,照程式會抓到;其中「拿掉開關」有現成的改壞案例,跑過是紅的。
4. 旁邊 C# 那一步的守法也一樣不看條件。「記號搬錯地方」另有本機文字檢查擋著,所以我列輕微。⚠ 若照「守衛類唯一驗證」的尺,這條可上調,請編排者裁。
歸因:有證據的原有漏查(沿用既有守法的形狀)

## 逐項核對

| 宣稱 | 結果 | 行為證據 |
|---|---|---|
| ① 真的跑 Gradle | 接線成立,Gradle 行為本身未驗 | 不開開關:印「這條沒跑」、綠。開開關但沒有 gradle:紅、rc=1。`-k` 選不到任何測試時 rc=1 |
| ② 行首與等號前的寬鬆收法 | ASCII 情形成立,非 ASCII 空白見 F1 | 行首零寬字元、控制字元、等號前空格或 tab:修前抽不到套件,修後抽到 |
| ③ 不再重複報「沒有記著」 | 成立 | 修前 `shipped=False`,修後 `True`;`t_vuln_gradle_odd_lines` 8 過 0 敗 |
| ④ 換行名擋下 | 成立(另見 F2) | 修前 `init` rc 0;修後 `init`、`update` rc 2,`doctor` 講推不出,CLAUDE.md 沒寫進那個名字 |

- **跑過的測試:**
  - `t_vuln_folder_name_cannot_speak` 7 過。
  - `t_vault_slug_round_trip` 17 過。
  - `t_ci_yml_test_tools_in_sync` 23 過。
  - `t_newproj_kotlin_locking` 22 過。
- **③ 的副作用:** 只有測試組態的讀不懂行,現在也算「有記著正式路徑」。這一份仍記成沒查完整(雲端紅),不會因此變通過。
- **效能:** 寬鬆樣式吃 3 到 7 萬字的各種長行,都在 0.003 秒內。
- **註解與 `empty=` 行:** 行首空白、檔頭字元或零寬字元開頭的 `#` 行,以及縮排的 `empty=`,都抽不出套件(`#` 屬於可見 ASCII,行首那段吃不掉)。
- **`\s` 與 `strip()`:** `strip()` 去的是 Unicode 空白,`\s` 只認 ASCII。行首尾不受影響,行中間的差異就是 F1。
- **夾帶改動:** 程式與測試的改動都對得上四項症狀,沒看到無關改動。

## 取名函式用處

| 位置 | 名字推不出來時 |
|---|---|
| `scripts/lumos:5310` 體檢的紀律區塊檢查 | 警告並要求改名,不比對 |
| `scripts/lumos:47630` 更新 | 擋下、rc 2,在預覽與寫檔之前 |
| `scripts/lumos:49586` 初始化 `_init_slug` | 擋下、rc 2;有給 `--name` 時不走這裡,改用清洗過的名字 |
| `_VAULT_SLUG_UNKNOWN` 三處訊息 | 路徑都經過 `_risk_paths_show` 跳脫 |
| `_vault_rel`(46623、47645、47757、49606、49660) | 拿到的都是上面已擋掉 None 的 slug,或 `--name` 清洗後的值 |

修前修後比對了 57 個路徑,只有含 tab、換行、DEL 的名字結果不同。以下兩版結果一樣,而且拼得回原資料夾:
- 中文、空白、全形空白、不換行空白、分解重音。
- ZWJ 家庭與彩虹旗、國旗、膚色、鍵帽、標籤旗等表情符號。
- 阿拉伯文、希伯來文、含 ZWNJ 的波斯文、印度文連接字元。
- 點、底線、加號、括號、200 字長名。
- `docs/knowledge` 與獨立圖譜根目錄。

## 雲端那一步
- **純文件推送:** 推主線判成 docs 時會跳過;PR 事件一律全套,所以不會漏。
- **合併佇列:** workflow 沒有 `merge_group` 觸發,不適用。
- **版本不同:** 版本正則同時吃 `JVM:` 與 `Launcher JVM:` 兩種寫法。Gradle 換大版後行為會不會變,本機驗不到。
- **測試選不到:** 會紅,不會空轉。

## 機械清單與證據包
- `誤報: E849b47a95498` 理由:`kotlin-hints.yml:29` 是 `with open`,會關檔。
- `誤報: Ef0676b7270bf` 理由:指到的讀檔處用 `with`;併發類在本 repo 範圍外。
- 清單四條(`kotlin-hints.yml:29`,以及 `scripts/lumos` 的 76653、76662、76897)都判誤報:開檔的地方都用 `with`,併發題在範圍外。
- 秘密掃描有 1 支太大或讀不到的檔沒看到,我沒有另外查。

## 固定席節點
- **`bound-tests-gate`、`lumos-cli-lifecycle`:** 只加了說明行。取名函式的改動不碰 re-inject 的區塊外保留合約。
- **其餘帶合約的節點(guard-kill、lumos-cli-read、pitfalls-code-loop 等):** 這批沒改到它們宣稱的行為。
- **角色鏡頭 be-api-compat:** 唯一變嚴的是含控制字元的圖譜名,正常舊名不受影響。
- **be-authz:** 沒有新增或改動端點。

## 未驗範圍(請編排者代跑或代查)
1. 用真的 Gradle 跑 `t_newproj_locking_real_gradle`(四種情形,以及記號搬錯地方會不會紅)。
2. 雲端 `gates` 那一步的實際結果。
3. 真的 osv-scanner 對 F1 那種版本號的處理。

我的臨時目錄 `/tmp/lumos-seat-work/code-android-vuln-gate/正確性-sonnet` 已照指定指令刪掉。另有一份我造成的測試紅現場在那一層之外,依派工限制我沒刪,請代刪:`/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-ul4mub0j`。

最高等級:minor
