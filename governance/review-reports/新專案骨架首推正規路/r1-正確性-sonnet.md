severity: minor

我假設實作後會在某個輸入下出錯,結果只找到三條 minor。範圍 1 的程式路徑核對後成立:`guard["live"]` 為空那一支確實在 `_choice_push_read` 之前,放行檔讀取時限也夠用。

**Finding 1**
severity: minor
blocking: 否(判準:誤排除只造成漏報,spec 已有同類殘留的回頭條件,擋不擋的判定不變)
- 位置:範圍 2「誤排除真分支怎麼守」第②點,與第二支排除(`setContent`、`setContentView`、`enableEdgeToEdge`)。
- 問題:②宣稱「覆寫加名稱兩個條件同時成立才排除」,但這句只對 `super.on…` 那支成立。第二支只看名稱、沒有接收者,不要求在 override 或 Activity 裡。
- 失敗輸入:
  - 普通類別裡的 `setContent(item.text)` 加上後面另一個陳述。
  - `ComposeView(ctx).apply { setContent { Foo() } ... }`。
  - 這兩個刪掉都會讓畫面少一塊,卻會被排除,不再產生壞法。
- 實測:我在暫存區把 spec 描述的兩支排除寫進 `sbr.yml` 的 `not: any:`,用 ast-grep 0.51.2 掃。原版 C-18 命中這兩行;改後都不命中。
- 同一份實測還顯示:`override fun onFoo()` 裡的匿名物件、其非 override 的 `helper()` 裡的 `super.onBar()` 也被排除。原因是 `inside` 加 `stopBy: end` 會穿過函式邊界去找外層的 override。這與樣本計劃的「不是覆寫的函式裡 `super.onCreate(null)` HIT」相衝。
- 〈實務隱患〉與 REVISIT 只寫了「自家基底類別的 `super.onXxx`」,沒提這兩種殘留。
- 引句:「覆寫加名稱兩個條件同時成立才排除(樣本 MISS/HIT 對照行釘住)」
- file: `configs/ast-grep/kotlin-choice/rules-choice/sbr.yml:1` 現行規則沒有任何框架呼叫排除,spec 要新增的兩支都是在這裡。

**Finding 2**
severity: minor
blocking: 否(判準:範圍 1 的放行路仍可用,只是 S7 的涵蓋面比宣稱窄)
- 位置:S7 與預期值表 S7、白話 2、〈什麼條件算修好〉的「框架樣板不產生選擇點」。
- 問題:S7 只測 `MainActivity.kt` 一支,但標題寫「新專案的 Android Studio 空白 Activity 骨架整支是新增」。
- 實測:我把目前 Compose 範本常見的 `ui/theme/Theme.kt` 寫入暫存區再掃。
  - 內容含 `dynamicColor && Build.VERSION.SDK_INT >= Build.VERSION_CODES.S`、`if (darkTheme)`、`MaterialTheme(...)`。
  - 即使套用 spec 的兩支排除,仍命中 C-9、C-3、C-17 和 C-18(`MaterialTheme(...)` 前面有 `val`,不在不刪清單)。
- 後果:首推仍會有幾行選擇點,要逐行放行,只是現在放得掉(範圍 1)。
- ⚠ 2026-12-03 的實驗只記到 2 行,可能當時的骨架沒有 Theme.kt,我無法重現。
- 引句:「`lumos choice-points` 應沒有任何狀態為 mutant 或 not_unique 的行」
- file: `docs/lumos-toolchain-knowledge/Issues/新專案骨架提交與首推沒有正規路.md` 在凍結提交 `cc69cb680fa` 裡,症狀只寫「2 行」。

**Finding 3**
severity: minor
blocking: 否(判準:只影響候選家的建議是否貼切,不影響判定)
- 位置:範圍 3 第一個子項「快照裡有任何建置腳本已經有家 → 候選家列那幾篇」。
- 問題一:`homes` 由 `about_code` 建成(`_nodehome_homes` 只靠 `side.notes`),不核對那支檔現在還在不在快照樹裡。節點 `about_code` 列了已刪或已改名的 `build.gradle.kts` 時,候選家仍會列它。spec 沒說要與 `N.files` 取交集;問題二的條件從缺。
- 問題二:一旦出現任何一組候選家,就只印 `lumos append`,不再印 `lumos new system`。若該候選是大型產品節點,使用者在這則訊息裡看不到另開節點的路。
- 引句:「候選家列那幾篇(最多 3 篇,同 `_nodehome_candidates` 上限),每支檔一行 `lumos append <那篇真名> about_code <檔>`」
- file: `scripts/lumos:52983` `_nodehome_homes` 只看 `side.notes`。
- file: `scripts/lumos:53636` `_nodehome_candidates` 現行寫法。

**逐節結果**
- 白話、既有刻意決定、根因 1 到 5、做法的範圍 1、範圍 4、不做、驗收條款、預期值表、回退、依據來源:已讀,無 finding。
- 交叉引用與函式名:逐項核對過,都存在。
  - 函式與常數:`_choice_push_round`、`_choice_push_waivers`、`_choice_push_read`、`_choice_push_judge`、`_choice_waived_keys`、`_nodehome_render`、`_nodehome_candidates`、`_nodehome_evaluate`、`_nodehome_resp_ok`、`_NODEHOME_MSG_CAP`、`_CHOICE_GOV_BUDGET`、`_CB2_S7_PIN`、`_STACK_QUESTION_SPECS`。
  - 既有測試:`t_spec_gate_push_choice_no_plan`、`t_choice_points_batch2_stable`、`t_nodehome_check_message_groups_and_truncates`。
  - 型錄的〈選擇點表〉與〈乾節點規則〉兩節。
  - 手冊第 22 列的「新專案第一次推送」。
  - 表態訊息「推 HEAD:別名 時表態要帶 --branch」。
  - `.lumos/config.json` 的 `node_home.ignore` 已含 `configs/ast-grep/*/samples/*.kt`,所以新增的樣本檔不需要家,spec 沒提也不出錯。
- 範圍 1 的反證嘗試:
  - 時限用完才走 unverified:`_residual_blob_at` 單次上限 20 秒小於 `_CHOICE_GOV_BUDGET` 的 29 秒,實務上走不到。
  - 放行檔缺檔回 `set()`,仍擋無規格,與 S5 一致。
  - 事件去重只含名稱、不含行數,但 head sha 變了就會重記。
  - 結論:承認它對。

**資料狀態五問**
- 新舊互讀:放行檔格式與 `_choice_waived_keys` 都沒改,舊放行檔照讀。新版 lumos 讀舊消費專案的帳,行為只多一個提早讀取。
- 寫一半:放行檔寫了沒提交時,推送端讀被推版本,該行仍算沒放行,擋「無規格」。手冊的先提交再放行順序有寫,擋下訊息本身沒提這個原因,但不構成錯判。
- 衍生資料:放行鍵是 `(檔, 行指紋)`,改了那一行就失效,這是設計本意。M 與 N 都由同一次掃描算出,不另存。
- 時間:放行檔讀取共用 30 秒時限,見上方反證。
- 不可逆:不新增帳欄位,範圍 1 全放行時不記事件,還原提交即可。

**實務隱患逐類**
- 守衛面:範圍 1 讓「全部逐行放行」可繞過無規格。spec 已揭露,且有 `lint-waive --ack` 的待看清單可查(`scripts/lumos:46088` 附近)。
- 效能:無。範圍 1 多一次單檔 `git show`,範圍 3 只多一次檔名比對,範圍 2 只在規則裡加條件。
- 相容:有影響,即 Finding 1 和 3。範圍 3 的判定不變,既有專案只受訊息排版影響。
- 資安:無。全部本機執行,放行理由仍需至少 10 個實字。

最嚴重 severity: minor;blocking 共 0 條。
