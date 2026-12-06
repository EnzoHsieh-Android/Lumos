severity: major

我在臨時目錄用系統的 `sg` 自造規則包和樣本跑了 tg-constraint。計劃只在規則清單表上寫了一列,沒給規則 YAML,所以我照表上的字面意思做了兩種實作來試。其餘部分是對照程式碼與逐節讀文的結果,記憶體和輸出量用 `sg` 實跑量過。

1. tg-constraint 帶回的內容裡沒有鏈式約束的期望值,也漏收以屬性結尾的約束
severity: major
blocking: 是 — 不改,實作者要嘛寫正則從呼叫頭文字回頭挖期望值(違反「拿掉 NU_EQ 正則」),要嘛漏判 `Is.EqualTo("a").IgnoreCase` 這類常見約束,擋三類的第一類就失效。
引句:「約束式的呼叫由規則包的 `tg-constraint` 帶回(範圍 2)」
- 做法:規則取「`Assert.That` 的直接引數裡的 `invocation_expression`」,變數是呼叫頭加引數清單,照表上字面做。
- `Assert.That(x, Is.EqualTo(5).Within(0.01))` 只命中最外層。它的引數清單是 `[0.01]`,呼叫頭文字是 `Is.EqualTo(5).Within`。期望值 `5` 在呼叫頭文字裡,不在帶回的任何變數裡。
- `Assert.That(s, Is.EqualTo("a").IgnoreCase)`、`Is.EqualTo(5).Within(1).Percent` 完全沒有命中。最外層是 `member_access_expression`,不是呼叫。範圍 3 點名的分組鍵例子 `.IgnoreCase` 正是這種。
- `Is.EqualTo(1) | Is.EqualTo(2)` 和括號包住的 `(Is.EqualTo(1))` 也沒命中。
- 計劃沒說約束式要怎麼從鏈裡取。實作者要嘛重新引入正則,要嘛靜默漏掉。

2. 「引數裡的呼叫」沒限定範圍,放寬到任意深度時輸出量對鏈長是平方
severity: major
blocking: 是 — 這就是 r2 在 `tg-call` 抓到的同一個坑,放寬收窄都會壞,計劃卻只在 `tg-call` 修了。
引句:「NUnit 約束式在 `Assert.That` 的引數裡,另由 `tg-constraint` 收(約束鏈在實務上很短,極端輸入由輸出上限擋,歸 `cs-scan-timeout` 子類 `output`)」
- 把規則寫成「`Assert.That` 內任意深度的呼叫」(`stopBy: end`),跑 `Assert.That(a.M0(x).M1(x)…M1499(x), Is.EqualTo(1))`。
- 這串約 9KB,輸出 55.7MB。同一檔用「只收直接引數」的版本,輸出只有 129KB。
- 64MB 的 `_LINT_SARIF_MAX_BYTES` 大約在 10KB 的鏈就爆。爆的是「實際值」那邊的鏈,不是約束鏈。計劃說的「約束鏈很短」擋不到這個。
- 補救寫法:用 `pattern: Is.$M($$$A)` 這類只收約束工廠頭(`Is.`、`Has.`、`Does.`…)的規則,再加 `inside` 限在 `Assert.That`/`Assume.That` 引數內。計劃沒寫這個限定,也沒列認哪些約束頭。
- 這個寫法同時能解第 1 條,因為它會收到最內層的 `Is.EqualTo(5)`。

3. `Assert.That` 的認法沒規定,實際值的呼叫也會被收進來
severity: minor
blocking: 否 — 實作者可以自己補,但現在寫法不明,測試也釘不住。
引句:「NUnit 約束式 `Assert.That(x, Is.EqualTo(y))`:**期望值是約束頭的第一個引數**」
- 我用「函式文字完全等於 `Assert.That`」的寫法驗過:
  - `NUnit.Framework.Assert.That(...)`、`global::NUnit.Framework.Assert.That(...)`、`Assert.That<int>(...)`、`using static` 後的裸 `That(...)` 都沒命中。
  - `Assert.That(Compute(3), Is.True)` 的 `Compute(3)` 會被當約束收進來。
- 範圍 3 說斷言頭「去泛型」,但沒說 `NUnit.Framework.` 前綴要不要認。
- 預期值表和 S 條款也沒有一列鎖這些寫法。

4. 放行率的撤回條件在某一條規則樣本不足時沒定義
severity: minor
blocking: 否 — 人工複核時可自行判,但三條都超過八成就整個撤回的條件實質上可能永遠到不了。
引句:「`tq/expected-changed`、`tq/skip-added`、`tq/not-run` 三條都超過八成 → 照〈回退〉比對那一半的逐項清單把 C# 這一段整個撤回」
- 最小樣本「去重後擋下至少 20 個指紋、至少 2 個專案」沒說是逐規則還是合計。
- 逐規則算的話,稀有規則(例如 `tq/not-run`)幾乎永遠湊不到 20 個,「三條都超過」就沒法判。
- 其他兩條 95% 時,計劃沒說怎麼處理,只能一直「延到下一個到期日」。

5. 大批擋下時,事件清單被截斷,分母會隨重跑次數膨脹,放行率偏低
severity: minor
blocking: 否 — 計劃自己承認方向偏低,影響的是 12 週後的一次人工判斷。
引句:「截斷的事件以筆數計入 RETIRE-IF 的分母、不去重(限制,見 RETIRE-IF)。」
- 場景:一次大改名產生 100 筆誤報候選。
- 事件整行上限 4096 位元組,每筆約 100 位元組以上,實際只能列約 25 筆(`file: scripts/lumos:1935-1957`,`_gate_event_fit` 二分截斷)。
- pre-push、`--keep-going`、`code-loop pass` 每跑一次,截掉的 75 筆就再計一次進分母。
- 結果是誤報最集中、最該撤的情境,放行率被壓得最低,八成門檻最難達到。
- 可以改記「同一範圍(`range_start`、`range_end` 相同)的截斷數取最大值」,不要累加。

6. 放行率的八成門檻跟引用的依據不是同一個數,出處網址我也沒驗到
severity: minor
blocking: 否 — 只影響依據是否可信,不影響實作。
引句:「Tricorder 以使用者點「沒用」的比例當有效誤報率,超過一成就要改或撤」
- 〈依據來源〉引的是「超過一成」。RETIRE-IF 用的是「超過八成」。
- 只有「升降級門檻(八成、三成)」那列標了「推定:設計者定、沒有量測依據」。RETIRE-IF 裡的八成沒標。
- 兩個網址我沒查,因為只准查指定的四個官方站。cs.umd.edu 那個是課程鏡像,不是 Google 或 ACM 原站。實作前該有人驗一次。

已讀,無 finding 的部分:

- 暫存前綴與兩次推送同時跑:
  - 各程序用 `tempfile` 隨機目錄,互不相撞。
  - 單槽 `work` 是各程序自己的模組全域,沒有跨程序共用。
  - 治理帳走 `_ledger_write_once`,用 O_APPEND 一次寫入。
  - 放行檔寫入有 `_vault_write_lock`。
  - 殘骸分支放在「沒有 `.lumos` 就 return」之前,我認同。
- `git grep -F -f` 預篩:
  - 在 Sonarr(3013 支 `.cs`)上量,固定字串版 0.056 秒,原本的 `-E` 版 0.144 秒。
  - 命中數兩者相同(4 支)。
  - 不再受 macOS 系統正則不認 `\b`、`\s` 影響,這處改得對。
- 讀取分批與記憶體:兩倍批量加已保留內容的算法,對照 `_nodehome_cat_blobs_capped` 與 `_nodehome_cat_blobs` 的實作吻合。
- 輸出上限:
  - 約 1MB 的測試檔輸出就達 60MB,比計劃算的更緊。
  - 整批掃約 1.3MB 就退回逐檔。
  - S28 的「500 支每支 4KB」兩版加起來也會退回逐檔。
  - 逐檔每支約 15 毫秒,1000 支約 15 秒,在預算內。
  - 計劃已寫明這是常態,磁碟寫入也有 RLIMIT_FSIZE 擋,沒新洞。
- 程式現況交叉核對:`_cl_say_lint_guard_notes`、`_cl_say_lint_block`、`_unseen_files`、`_unseen_guard_lines`、`_codeloop_unseen_step`、`_gate_event_fit`、`_GOV_TAIL_CAP`、`_GOV_LOCAL_PAIRS`、`_lint_new_clean_stale` 在主線都存在。`_choice_lang_exts` 只在選擇點那批(`csharp-l2b`),計劃已標明。
- 實務隱患的「金流、對外送出、不可逆」三類:排除理由成立,沒有金流和對外送出,暫存只寫自己的目錄,帳只增不刪。
- 子一範圍:無。

最嚴重 severity:major;blocking 共 2 條(第 1、2 條)。

臨時目錄已用字面指令刪除。
