severity: major

### F1 「接上兩次只登記一次」的測試只比對字串,把記號設錯地方照樣綠(題:行為驗證)
severity: major
blocking: 是
引句:「接上兩次只登記一次;認的是自己的記號,專案先有同名工作時不能悄悄不登記」
file: `scripts/lumos_tests/test_gradle_vuln.py:527`
歸因:未判定(這次修補新增的守衛沒有行為證據;產品碼本身讀起來沒有錯)

1. 在我的複本把 `once.set('lumosVerifyLocks', true)` 從 `configs/new-project/kotlin/dependency-locking.gradle:40` 搬進 `t.doLast {` 裡。
2. 這樣設定階段永遠沒有記號。同一支檔接上兩次時,第二次會再登記同名工作,Gradle 建置失敗,正是這次宣稱修掉的情況。
3. 測試只檢查兩段字串在不在、`names.contains` 不在,所以照綠。
4. 驗證筆記記了一次手動實跑(接上兩次、專案先有同名工作),但沒有會自動翻紅的東西。
5. 補法:至少斷言 `once.set` 出現在工作本體之後、不在 `doLast` 內;能跑 Gradle 的地方補行為測試。

依據: repro: 搬移上述那一行後跑 `python3.14 scripts/test_lumos.py -k t_newproj_kotlin_locking`
```
────────────────────────────────────────
22 passed, 0 failed
```

### F2 症狀③只修到檔頭字元,行首其他看不見的字元仍然不查
severity: minor
blocking: 否
引句:「_GL_LOOSE_RE = re.compile(r"\ufeff?([\w.\-]+:[\w.\-]+):([^\s:=]+)=.*", re.ASCII)」
file: `scripts/lumos:76803`
歸因:有證據的原有漏查(修前、修後結果相同)

1. 輸入是 `\u200b` 加上 `org.apache.logging.log4j:log4j-core:2.14.1=releaseRuntimeClasspath`,閘設成擋。
2. 寬鬆樣式只容一個 `\ufeff`。`\u200b`、`\u200e`、兩個 `\ufeff` 都抽不出套件。
3. 結果是離開碼 3、本機放行,雲端仍會紅。
4. 計劃筆記寫的是「行首有看不見的字元:照查」,比實作寬。要嘛樣式放寬,要嘛筆記改成只講檔頭字元。
5. 同類:`g:a:1.0 =releaseRuntimeClasspath`(等號前有空白)也抽不出。Gradle 產的鎖定檔不會長這樣,所以只列輕微。

依據: repro: `_gl_parse` 修前修後對照,另用假工具跑 `vuln-scan`
```
zwsp after ([], False, 1) | before ([], False, 1)
PROBE zwsp 3 0 2
```

### F3 照查照擋的那一行不算「有記著正式執行路徑」,同一畫面又說沒有鎖定檔
severity: minor
blocking: 否
引句:「讀不懂的行還看得出是哪個套件時照收、當成隨 App 出去」
file: `scripts/lumos:76825`
歸因:有證據的原有漏查(修前 `shipped` 同樣是 False);這次讓它和「當成隨 App 出去」互相矛盾

1. 輸入:`app/gradle.lockfile` 只有一行有洞套件,行尾多了 `# keep`,另有 `empty=annotationProcessor`。
2. 寬鬆抽出的套件記為隨 App 出去,但不更新 `shipped`。
3. 同一次輸出先擋下 `app/gradle.lockfile` 的公告,又說「專案根(Gradle):沒有記著正式執行路徑的鎖定檔」,並教人重新接鎖定設定。
4. 一份檔記成兩筆沒查到(`lock_undecided=2`)。使用者照第二條做會找錯方向。

依據: repro: 同上假工具
```
PROBE comment 1 0 2
  - 專案根(Gradle):沒有記著正式執行路徑的鎖定檔,不知道用了哪些套件。…
  - app/gradle.lockfile:第 1 行讀不懂,這一份沒查完整
```

## 六條症狀核對

| 項 | 結果與證據 |
|---|---|
| ① 輸出太大對半分 | 成立。`t_vuln_gradle_big_output` 6/6 通過。另用假的 `_gl_ask` 隨機跑 300 組(套件 1–40 個、上限 0–10、隨機的過大與失敗套件):都會停、沒有套件重複問成功、沒查到的集合正確。單一套件還是太大時,只有用到它的檔沒查到。修前是單次呼叫(讀 diff 得知,沒在修前實跑)。 |
| ② 超長行 | 成立。`t_vuln_gradle_odd_lines` 6/6。套件名加版本超過 1000 字的合法行,修前會收、修後不收,符合宣稱。組態清單很長但名字短的行,前後都照收。 |
| ③ 讀得出套件的行照查 | 部分成立。行尾註解、組態間空白、`\ufeff` 修前不收、修後收;其他看不見的字元見 F2。 |
| ④ 別支雲端檔有核對步驟 | 成立。`t_newproj_kotlin_locking` 22/22,`ci_texts` 回三元組、內容已去註解,取用正確。 |
| ⑤ 記號 | 讀碼成立:`extraProperties.has` 只看本專案,多模組各自一份記號。我沒跑 Gradle;守衛問題見 F1。 |
| ⑥ 圖譜資料夾名消毒 | 成立。`t_vuln_folder_name_cannot_speak` 5/5。 |

## 其他核對

- **既有行為:** `t_vuln_gradle_unknown_is_said` 29/29、`t_vuln_gradle_one_bad_file` 5/5。一般鎖定檔與 `empty=` 行的解析結果,修前修後相同,註解行也沒被誤傷。
- **寬鬆行與正常行:** 同一套件不論先後,寬鬆行的「隨 App 出去」不會被後面的行蓋掉。只標除錯版但行寫壞的套件會被擋,這是宣稱的設計。
- **未列為發現:** 對半分後若不同份因不同原因失敗,印出的是第一個原因。需要兩個故障同時發生,只讀碼得知,沒實跑。
- **無關改動:** 看到的是帳本、卷證與筆記更新,沒有夾帶的功能改動。
- **資料狀態五問:**
  - 鎖定檔格式與帳本欄位沒有新增。
  - 合併清單寫在暫存區,每次覆寫,結果是現算的。
  - 中途時間用完時,剩下的各份記為沒查到。
  - 沒有時間戳比較,也沒有新的刪除或覆寫使用者資料。
- **角色卡:** be-api-compat、be-authz 不適用,這批沒有端點或對外 API。
- **固定席節點:**
  - `套件漏洞閘`:新的 PITFALL 修法敘述與程式一致。
  - `bound-tests-gate`、`guard-kill`、`lumos-cli-read` 的合約:這批沒改到相關路徑,不影響。
  - `code-loop守衛main-direct盲區`、`回合結束寫法檢查`、`kotlin規則包`、`pitfalls-code-loop`:這批差異沒碰它們的檔或段落,不影響。
  - 超出上限只列名的節點沒有逐篇讀。
- **機械清單:**
  - 誤報: E849b47a95498, Ef0676b7270bf 理由:兩處的 `open` 都在 `with` 裡。
  - manifest 的併發那條屬範圍外,判誤報。另兩條資源類指到的行在目前版本沒有 `open` 洩漏,判誤報。
  - 秘密掃描有 1 支太大或讀不到的檔,我沒補掃。

## 未驗範圍

沒跑 Gradle、真的 osv-scanner、整套測試;設定快取下的記號行為沒有實跑。

我的臨時目錄和一份測試留下的 `gctl-run-hmmre5qy` 已刪,原工作樹沒有改動。

最高等級:major
