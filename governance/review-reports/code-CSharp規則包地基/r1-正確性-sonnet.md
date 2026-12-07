severity: major

我讀完 r1-pack-C.patch 全部 1005 行,並在臨時目錄實跑了自檢、四條規則、白名單和幾個改壞實驗。repo 沒動:`docs/.governance-log.jsonl` 的修改和 `governance/review-reports/` 底下的未追蹤檔在我開始前就在。臨時目錄與我留下的 `gctl-run-*` 現場已刪。

## c1 規則層 ignores 的 glob 會比對絕對路徑的每一層祖先目錄,repo 放在名為 bin 或 obj 的目錄底下時,接閘規則整條失效

severity: major
blocking: 是
引句:「ignores: ["**/obj/**", "**/bin/**", "**/*.g.cs", "**/*.Designer.cs"]   # 建置產物與產生碼不送掃(每條 C# 規則都帶;--require-ignores 守)」
file: `scripts/lumos:46606`(工作樹模式把檔寫到 `<repo>/.lumos/lintbase-*/head/<路徑>`,再用絕對路徑傳給 ast-grep)

- 回合結束檢查傳給 ast-grep 的是絕對路徑。`**/bin/**` 對絕對路徑比對時,任何一層祖先目錄叫 `bin` 或 `obj` 就整支檔被忽略。
- 失敗場景:專案放在 `~/bin/shop/` 或 `/x/obj/shop/`。`catch { }` 寫在 `src/Z.cs` 裡,規則一筆都不報。閘靜默放行,自檢也看不出來,因為自檢用的是規則包自己的路徑。
- 重現(同一份檔、同一份 config,只差祖先目錄名):
  ```
  cd host/bin/app && ast-grep scan --config <csharp/sgconfig.yml> --json=stream $PWD/.lumos/lintbase-x/head/src/Z.cs | wc -l   -> 0
  cd host/ok      && 同上                                                                                              -> 1
  ```
  `host/obj/app2` 同樣是 0。把路徑改成相對路徑再跑,三處都是 1 筆。
- 嚴重度說明:佈局不常見,但結果是接閘的唯一規則靜默失效。要降級可以降到 minor。
- 可行修法:在 SKILL.md 與規則註解寫明這個限制,或讓 `{LINT_FILES}` 傳相對路徑。這一項要動 scripts/lumos,算範圍外,留給作者裁。

## c2 --alert-pack 的樣本命中門檻只要 1 處,比 Kotlin 整套的 2 處寬

severity: minor
blocking: 否
引句:「elif not any(h[0] == rid for h in got):」
file: `configs/ast-grep/kotlin-android/check.py:2247`(Kotlin 是 `if n < 2`,另有 `if good_cases(good) < 2`)

- 我把 `cs-empty-catch` 改成只認沒寫型別的 `catch { }`,拿掉 Exception 與 System.Exception 分支,`--alert-pack --fp-must-hit --require-ignores` 照樣印「通過」、rc 0。壞例樣本明明有三種形狀。
- 計劃 S1 與 161 行明寫「至少命中一次」,所以是刻意的。形狀回歸改由 `t_csharp_rulepack_empty_catch_shape` 擋。我在複本跑它,結果是紅的(`[3, 8, 9, 10]`)。
- 因此只當成自檢弱於 Kotlin 的提醒,不要求處理。

## c3 --skill 路徑打錯或型錄節名打錯時,自檢仍印「通過」、rc 0

severity: minor
blocking: 否
引句:「print("(技能文件不在:代號對技能文件沒比對)")」
file: `configs/ast-grep/kotlin-android/check.py:2330`(`_alert_report`)

- `--skill nope.md` 的輸出是「(技能文件不在…沒比對)」加「告警規則包自檢通過」,rc 0。
- `--catalog-section 告警型録`(錄打成了型錄的「錄」)同樣 rc 0。
- `--json` 的 `compared:{skill:false}` 也是 rc 0。
- 型錄節缺失是 S11 明寫的行為。技能文件不在檔案系統上,計劃沒寫,而型錄檔不在卻會算問題,兩者不一致。
- 在 CI 或測試裡寫錯路徑,「文件對規則」這半邊檢查會靜默消失。

## c4 --catalog / --skill 讀到非 UTF-8 檔會丟 traceback

severity: minor
blocking: 否
引句:「cp = alert_catalog_problems(rules, Path(catalog).read_text(encoding="utf-8"), section, code_prefix)」
file: `configs/ast-grep/kotlin-android/check.py:2027`(同檔 `template_problems` 有接 UnicodeDecodeError)

- 在 SKILL.md 或 checks-catalog.md 尾端加兩個位元組 `\xff\xfe`,自檢直接 `UnicodeDecodeError` traceback。rc 恰好是 1,但沒有「誰: 問題」的輸出。
- `Path(skill).read_text(encoding="utf-8")` 同樣沒接。

## c5 型錄的「規則 id」「級別」欄沒有跟規則檔比對

severity: minor
blocking: 否
引句:「| SGC-1 | `cs-empty-catch` | 接閘 | 接住所有例外(沒寫型別,或型別是 `Exception`、`System.Exception`)又沒有 `when` 篩選的空 catch,區塊只有空白或註解 |」
file: `configs/ast-grep/kotlin-android/check.py:2297`(`alert_catalog_problems` 只依「代號」「出處」取欄)

- 把這一列改成 `| SGC-1 | \`cs-nonexistent\` | 停放 |`,自檢仍通過、rc 0。
- 規則實際在 `rules/` 接閘,型錄卻寫成停放,文件說謊也驗不出來。
- 另外,技能文件那半邊可以整段拿掉 `(型錄代號 SGC-1)` 標註,自檢也照過,因為檢查只比有標註的。

## c6 cs-transactionscope-suppress-in-async 漏掉 static async lambda 與 async delegate

severity: minor
blocking: 否
引句:「      - kind: lambda_expression」
file: `configs/ast-grep/csharp/rules-unwired/cs-transactionscope-suppress-in-async.yml`(`regex: '^async\b'`)

- 輸入:`System.Func<Task> f = static async () => { var s = new TransactionScope(TransactionScopeAsyncFlowOption.Suppress); await Task.Delay(1); };`
- lambda 文字以 `static` 開頭,`^async\b` 不成立,0 筆。`async delegate { ... }` 是 `anonymous_method_expression`,不在 any 清單,也是 0 筆。
- 規則註解和型錄都寫「async lambda」,沒提這兩個漏。這條是停放級、不接閘,所以只列 minor。

## c7 自檢對規則數是平方成長

severity: minor
blocking: 否
引句:「        got = alert_scan(sg, pack, cfg, bad / rid) if _alert_files(bad / rid) else False」
file: `configs/ast-grep/kotlin-android/check.py:2421`

- 我把 `cs-empty-catch` 複製成 300 條規則,各帶樣本。`--alert-pack` 跑了 39 秒,真包 4 條只要 0.17 秒。
- 原因:每條規則各開一次 ast-grep 子程序,每次又載入同級全部規則。
- 逾時有守:單次掃描 `SCAN_TIMEOUT=120`,逾時後 `_TIMED_OUT` 讓後面都回「跑不起來」,不會卡死。總時間沒有上限。
- 目前 4 條規則沒有影響,幾百條以上才會變慢。

## 已驗、不報問題的項目

- **Kotlin 路徑沒被動到**:舊版放在複製的 configs 樹裡跑,舊新版的 `check.py` 純文字輸出與 `--json` 逐字相同(rc 0,227 條規則、問題 0 個)。`--choice-pack` 的 C# 型錄呼叫也逐字相同(選擇點表 69 列、乾節點 3 列)。
- **規則包自檢**:真包 `--alert-pack` 全參數通過(4 條規則,接閘 1、覆核 0、停放 3)。缺 `--rules`、前綴組合等於 Kotlin 預設、沒裝 ast-grep(`--sg /nonexistent`)、`--sg` 沒給值,都回 2 並印用法。
- **五處一致性改壞**:訊息代號改成 SGC-9、檔名≠id、刪型錄列、技能文件標註改成 SGC-2,自檢都抓得到。
- **白名單**:SKILL.md 的 `lint.json` 範本通過 `_lint_wt_allow`。`$HOME/…` 展開正確,`{LINT_FILES}` 與 `{LINT_SARIF_OUT}` 與程式認的字串一致。兩支檔會展開成兩個獨立詞。
- **cs-empty-catch**:我用 34 種寫法實跑,命中與不命中都符合計劃,連 `/* a * / b */`、`/*/ weird /*/`、`// a }`、`/* } */`、`catch(Exception)when(true)` 都對。規則層 ignores 對 `obj/`、`bin/`、`*.g.cs`、`*.Designer.cs` 在相對路徑、絕對路徑、整個目錄三種方式下都生效(祖先目錄名衝突見 c1)。唯一我找到的額外漏是 `catch (global::System.Exception)`,但這罕見,所以不另立 finding。
- **cs-async-void 與 cs-task-result**:實跑結果符合註解的已知漏與誤報。
- **ignores 與 .gitignore**:在 `.gitignore` 含 `.lumos/` 的 repo 裡,ast-grep 對明給的檔路徑照掃,不受 .gitignore 影響。
- **圖譜固定席節點**:本包沒有改 `scripts/lumos`,也沒有動 INVARIANT 綁定的測試。bound-tests-gate 與授權兩篇 INVARIANT 不受影響。測試假綠形態那條要求還原翻紅釘配前置斷言,`t_csharp_rulepack_empty_catch_shape` 的翻紅釘我實際翻紅過一次。殘留索引在鏡頭檔裡沒算出來,我沒有看到新增殘留的證據。

未驗範圍:我只審 pack-C。pack-T 的 22 支測試只跑了 `-k csharp_rulepack_empty_catch` 這一支(複本上,加改壞)。`lint-new`、Stop 鉤子的端到端沒有跑。
