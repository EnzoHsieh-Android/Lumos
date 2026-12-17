severity: clean

整體結論:沒有找到 finding。本輪修補(第三格 `kmp_exts`,加上「以 Test 結尾」那一半要有跨平台正式碼旁證)我走過具體輸入,行為與設計一致。

## 已驗主張

我從 git 取出三版 `scripts/lumos` 用 python3.14 載入:基底 19c545887、修前 fd39e07f、修後 f6bfb1d7。對每個輸入都呼叫 `_nodehome_layout(paths)` 與 `_nodehome_is_test(path, layout)`,表中三欄依序是基底、修前、修後。

| 輸入(路徑 + 同樹的其他檔) | 預期 | 基底 | 修前 | 修後 |
|---|---|---|---|---|
| `app/src/abTest/kotlin/a/Pay.kt` + `app/src/main/kotlin/a/A.kt` | 要家(產品風味正式碼) | 要家 | 免家 | 要家 |
| `shared/src/commonTest/kotlin/a/T.kt` + `shared/src/commonMain/kotlin/a/C.kt` | 免家(測試) | 要家 | 免家 | 免家 |
| `shared/src/commonTest/...T.kt` + `shared/src/main/kotlin/a/C.kt` | 要家(沒有跨平台旁證) | 要家 | 免家 | 要家 |
| `app/src/testDebug/kotlin/a/T.kt` + `app/src/main/kotlin/a/A.kt` | 免家(有官方保證的前綴) | 要家 | 免家 | 免家 |
| `app/src/testDebug/...` + 只有 `app/src/commonMain/kotlin/a/A.kt` | 免家 | 要家 | 免家 | 免家 |
| `s/src/androidUnitTest/kotlin/a/T.kt` + `s/src/androidMain/kotlin/a/A.kt` | 免家 | 要家 | 免家 | 免家 |
| `s/src/jvmTest/...T.kt` + `src/main/*.kt` + `src/jvmMain/*.java`(副檔名不同) | 要家 | 要家 | 免家 | 要家 |
| 巢狀 `src/app/src/commonTest/kotlin/T.kt` + `src/app/src/commonMain/kotlin/A.kt` | 免家 | 要家 | 免家 | 免家 |
| 頂層 `src/commonTest/...` + `src/commonMain/...` | 免家 | 要家 | 免家 | 免家 |
| `src/test/kotlin/T.kt` + `src/main/kotlin/A.kt` | 免家 | 免家 | 免家 | 免家 |
| `app/src/abTest/java/a/P.java` + `src/main/*.java` + 別種副檔名的 commonMain(`.kt`) | 要家 | 要家 | 免家 | 要家 |

- **問題一(abTest 正式碼被免家)的修復效果**:abTest 只有 `src/main` 旁證的兩種輸入,修前免家,修後回到基底的「要家」。「以 Test 結尾」這一半只憑名字就放掉擋人判定的路徑,修後在這兩種輸入上是關上的。
- **旁證的副檔名也要對上**:`kmp_exts` 按副檔名分開記。jvmTest 的 `.kt` 旁證不會被 `jvmMain` 的 `.java` 借用,表中第 7 列與第 11 列已驗。
- **鏡頭 4 的反向問題(收窄有沒有把基底認成測試的東西變成要家)**:沒有。基底只認 `src/test`、`src/androidTest` 配同模組 `src/main`,而修後這兩類的旁證集合是超集,見表中第 10 列,以及 `test`、`androidTest` 開頭走 `_SRCSET_SURE_TEST_NAME_RE` 時任何正式碼原始碼集都算。
- **舊版面相容**:`_nodehome_is_test` 的預設版面 `({}, {})`、`_choice_is_test` 的 `({}, {})`,以及函式內 `layout[2] if len(layout) > 2 else {}` 都吃兩格版面。我 grep 過 `scripts/lumos`:只有 `_nodehome_in_stack_test_dir` 內部讀版面各格,沒有別處照兩格解包。
- **其他版面使用者**(`_DriftProbeTree`、`scan["layout"]`、`pr["layout"]`)只把整個版面往下傳,不受影響。
- **測試強度**:新增案例能各自抓到對應改壞。
  - 拿掉 kmp 條件,`abTest` 與 `integrationTest` 兩列會紅。
  - 拿掉 sure 前綴捷徑,`testDebug` 只有 `src/main` 那列會紅。
  - 拿掉 `len(layout) > 2` 的防呆,舊形狀兩格那列會紅。
  - 我用行為推演判斷,沒有逐一翻紅。
- **快取修補**:`_srcset_scan_results` 改成全部建完才 `update` 進快取,這是正確的資源處理。建到一半拋例外時,不會留半份給下一支測試當完整結果。
- 引句(我讀過的位置):
  - 引句:「跨平台正式碼原始碼集當旁證(_nodehome_in_stack_test_dir)。會改變風險分級的(逐行掃風險型樣)只用字面樣式。」
  - 引句:「if _SRCSET_SURE_TEST_NAME_RE.fullmatch(parts[i]) or ext in kmp_exts.get(src, ()):」

## 三問回答

1. **原問題的修復效果**:有行為證據,見上表。同一輸入修前免家、修後要家。
2. **修補處的正常、錯誤與相鄰路徑**:
   - 正常:`src/test` 配 `src/main`、`commonTest` 配 `commonMain`,都仍免家。
   - 錯誤與相鄰:空版面、兩格舊版面、副檔名不同、巢狀 `src` 與頂層 `src`,結果都符合設計。
3. **新發現**:沒有,所以沒有需要修前修後對照的案例。

## 已知且文件已承認的殘餘(不報)

同一個跨平台模組又有 `abTest` 這種風味名時,正式碼仍會被認成測試。守檔筆記「認不出與會認錯」一節已寫明,屬於已記錄的代價。

## 未驗範圍

- 我沒跑 `test_lumos.py` 任何子集,依派工詞限制。語料測試 `t_android_layout_corpus` 的 S1「格子數」與 known 清單新增的「每支檔有家」兩列(`screenshotTest`、`sharedTest`)是否與實際 wrong 集合吻合,我只靠讀碼判斷,沒有執行驗證。未判定。
- 筆記與圖譜部分(docs patch、守檔筆記內容是否與程式一致)沒讀。
- 我沒收到固定席節點(派工詞說鏡頭計算超時),所以沒有逐條答圖譜鏡頭。角色卡有宣告 `on`,但我沒看到附上的卡,略過。

## 暫存清理

我的暫存目錄 `/tmp/lumos-seat-work/code-原始碼集分類統一判測試/正確性-sonnet` 已照字面指令刪除。

最高嚴重度:clean
