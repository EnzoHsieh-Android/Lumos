severity: clean

本輪沒有 finding。我讀了完整 diff 並追了修補處的執行路徑。三支新測試我實跑過:`t_kill_run_disables_gradle_watch` 7 通過、`t_kill_nowatch_only_kill_sites` 8 通過、`t_kill_nowatch_problem_is_error` 24 通過。我沒有實際改壞程式做變異驗證。

## 三問

**① 原問題的修復效果有何行為證據?** 未判定,只驗到環境變數有沒有帶到。
- 我沒有重現 Gradle 沿用舊編譯本身,那只能靠計劃的 S5 冒煙,而計劃也自承 S5 不證明有效。
- 環境變數帶到子程序這件事有行為證據。`t_kill_nowatch_only_kill_sites` 用真的 `_kill_run` 讓測試指令把 `GRADLE_OPTS` 與 `JAVA_OPTS` 寫進檔,再比對寫下的值。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?** 成立。
- 規則二的正規式從 `[=:]["']?` 改成 `[=:]\\?["']?`。我拿四種輸入各跑修前、修後的正規式:
  - `sh -c "… =\"false\" …"`:修前取到空字串,被誤擋;修後取到 `false`,放行。
  - `=\"true\"`:修前取到空字串,修後取到 `true`;兩邊都擋,但訊息只有修後印得出實際值。
  - 兩層巢狀跳脫的 `\\\"false\\\"`:修前、修後都取到空字串,所以仍擋。這是多擋、不是漏擋。
  - 同一行先寫 `=false` 再寫 `=true`:兩版都取到兩筆,仍擋。
- `_kill_run` 呼叫端核對:
  - 傳 `nowatch=False` 的只有 4 處(`scripts/lumos` 51215、85659、85916 是 `_cs_trx_run` 的 `nowatch=False`、85917),都是跑沒改壞的程式。
  - 吃預設的有逐支基準(30889)與壞法那次(30951)、覆蓋分析(31645)、合批編譯與感染觀測(經 `self.runner`,31776 與 32133)、紅後重跑(32526)、量單支基準(32794、32851)、合併快篩(32997)。這些都是改壞後的程式,或本來就該關監看。沒有看到「跑壞法卻被傳 False」或「跑沒改壞的程式卻吃預設」。

**③ 同一案例在修前、修後各是什麼結果?** 見下面的證據表。

## 本案鏡頭

- **(a) 呼叫端:** 見②,全部對得上。AST 掃描(`_kill_nowatch_kw_sites`)只看帶 `nowatch=` 關鍵字的呼叫,所以日後新增、又忘了傳 False 的呼叫端它抓不到。這是設計上的限制,不是新洞。
- **(b) 三條規則有沒有漏擋:**
  - `--watch-fs` 是整詞比對。
  - `org.gradle.vfs.watch` 後面只要值不是 `false` 就擋,包括 `-P`、冒號、空值。
  - 只寫其中一個環境變數時,另一道還在,所以放行是對的。
  - `env -i` 與包裝腳本裡的 `export` 看不到,計劃〈實務隱患〉已寫明。
  - 我另外想到 `-Dorg.gradle.vfs.watch=false"true"` 這種拼接寫法,值只取到 `false`,會被放行。這是刻意構造的怪寫法,實務上不會出現,所以不報。
- **(c) 預期值表與測試:**
  - S4 的擋、放行案例,測試都有逐列斷言,包括新加的跳脫引號兩列與「訊息印出 true」。
  - S1、S2 由 `t_kill_run_disables_gradle_watch` 斷言。
  - S3 兩份:選擇點在合併快篩、合批編譯、覆蓋開啟時每次都帶關監看,以及合約測試閘等四處不帶,由 `t_kill_nowatch_only_kill_sites` 驗,它打真的 `_kill_run`。
  - AST 掃描另有 `fake` 字串對照,覆蓋換行寫法、`partial`、非字面值與模組層。
  - 沒有哪一列「改壞實作、測試照綠」的具體例子。
- **暫存清理(repair 三):** 三支測試跑完,我設定的 `TMPDIR` 底下沒有留下任何 `gctl-nowatch-*`。唯一留下的 `gctl-run-0h2ec5o9` 來自我自己誤跑 `-k t_kill_`、被中途停掉的那一次,不是這三支測試造成的。

## 案例證據

| claim | input | expected | case_source | before(e74dd132e) | after(0fa2e39e5) | 歸因 |
|---|---|---|---|---|---|---|
| repair:`sh -c` 裡的跳脫引號 `false` 不該擋 | `sh -c "./gradlew -Dorg.gradle.vfs.watch=\"false\" t"` | 放行 | 派工詞案例,我用正規式實跑 | 取到空字串,會擋(誤擋) | 取到 `false`,放行 | 修復有效 |
| repair:跳脫引號 `true` 要擋且印出真值 | `…=\"true\"…` | 擋,訊息含「true」 | 同上 | 擋,訊息為「設成「」」 | 擋,訊息為「設成「true」」 | 修復有效 |
| repair:新測試不留暫存 | 三支測試跑一遍 | `TMPDIR` 底下無 `gctl-nowatch-*` | 我自己跑,`TMPDIR` 設為我的臨時目錄 | 修前版本沒跑 | 無殘留 | 只有修後證據,修前未判定 |
| repair:換行寫法與 `partial` 包一層抓得到 | `_kill_nowatch_kw_sites(fake)` | 依序回 `("_a","False")`、`("_b","False")`、`("_c","flag")`、`("<模組層>","False")` | 測試內建字串 | 修前是逐行文字比對,沒跑 | 測試通過 | 只有修後證據,修前未判定 |
| preserve:既有擋、放行案例 | 原有 blocked 與 passed 清單 | 結果不變 | `t_kill_nowatch_problem_is_error` | 修前版本沒跑 | 24 通過 | 只有修後證據;diff 只在正規式加 `\\?`,放行與擋的集合只多擴到跳脫引號 |
| preserve:四處 False 與其餘吃預設 | AST 掃描 | 恰好 `_lint_project_run_one`、`_bound_tests_filter_probe`、`_run_bound_tests._one` ×2 | `t_kill_nowatch_only_kill_sites` | 修前版本沒跑 | 8 通過;我另用 grep 確認 `scripts/lumos` 的呼叫端 | 同上 |

**未驗範圍:** 沒有跑真實 Gradle(S5);沒有對測試做變異驗證,測試對改壞的敏感度只讀程式與預期值表判斷;修前版本沒有實跑,只用正規式比對。

總結:這輪最高等級是 clean
