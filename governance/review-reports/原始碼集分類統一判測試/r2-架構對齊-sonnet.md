severity: minor

## 問 1 分層與依賴方向:大致對齊

對齊的部分:
- 新函式只做字串運算,放在「共用判斷、被很多道閘呼叫」這一層,擺法跟 `_gradle_module_of` 一樣。
- `_gradle_module_of` 的註解寫明檔案系統與提交樹兩種來源共用這一支。
- 風險掃描那一家與實機驗收本來就依賴它。
  - file: `scripts/lumos:55660`,新增告警閘用 `_gradle_module_of` 認模組。
  - file: `scripts/lumos:59366`,實機驗收用 `_gradle_module_of` 認模組。
  - 所以「風險掃描、實機驗收呼叫共用層」不是新方向。
- 新增的依賴只有每支檔有家(`_nodehome_in_stack_test_dir`,file: `scripts/lumos:60708`)開始呼叫 `_srcset_name_kind`。
  - 它原本只依賴 `TEST_PROFILES` 與 `_testmap_*`。
  - 這是往共用層的單向依賴,沒有閘呼叫另一道閘,所以沒有跨層直呼。
- 九處改問 `_scan_test_path`,而 `_kt_sit_path_ok`(file: `scripts/lumos:49868`)原本就是「把一串條件收成一支」的先例。
- 計劃沒寫新函式放在主程式哪裡。這不構成不對齊,實作時要記得放進 `_gradle_*` 那一帶。

不對齊的一點,見 2jg1。

## 問 2 命名與參數慣例:大致對齊

對齊的部分:
- `_CHOICE_COV_TEST_SRCSET_RE` 原本就帶 `srcset`(file: `scripts/lumos:97942`),新名 `_SRCSET_TEST_NAME_RE` 與 `_srcset_*` 一組,跟 `_gradle_*`、`_nodehome_*` 的分群前綴方式一致。
- 把私有常數升成共用並改名,有先例。
  - file: `scripts/lumos:94950`,`_gradle_module_parts` 的 docstring 寫明是從複製兩份抽出來共用的。
  - file: `scripts/lumos:7526`,`_TEST_PAT` 別名的註解自己寫「原本是一份沒跟著改的舊副本」。拿掉別名是在還同一個債。
- 不替 `_stack_changed_ok` 加參數,計劃有寫理由。
  - 它既有的 `keep_test_ext`(file: `scripts/lumos:80864`)是預設「不保留測試」、傳了才保留。
  - 再加一個預設方向相反的旗標,同一個函式就會有兩個反向旗標。
  - 這個理由站得住,但引出 2jg1。

## 問 3 第二種做法:有四個疑點,結構都沒破,各自說明

① 名字規則與測試棧對照表的關係
- 計劃的〈跟測試棧對照表的關係〉一節交代得夠:誰管「是不是測試」、誰管「骨架寫到哪」、守衛 S6 怎麼釘,接手的人不用猜。
- 但它改變了既有承諾,見 2jg3。
- 「判是不是測試靠名單、不是靠形狀」並不是新做法:`_choice_is_test`、`_nodehome_is_test` 本來就疊兩層,`_rg_is_test_path`、`_tg_kind` 本來就是形狀。

② 兩種旁證並存
- 風險掃描只有路徑,所以看語言資料夾。
- 每支檔有家有整棵樹,所以看同模組正式碼。
- 這是輸入資訊不同造成的,不是兩套規則搶同一件事。計劃也有一句話講清楚。
- 這跟 `_nodehome_is_test` 有沒有帶 layout 答案不同(file: `scripts/lumos:60740`)是同一種既有形狀。
- ⚠ 交編排者:這算不算「兩套」是詮釋題。我判不算,不計入。

③ 「直接用」與「經新函式用」並存
- 先例:`_kt_sit_path_ok` 這種「收成一支、另有幾支直接用樣式」的結構已經存在,例如 `_stack_changed_ok` 與 `_arch_code_file`(file: `scripts/lumos:79523`)。
- 計劃用 S6 把允許直接用的四支列名釘住,這比現況(15 處散用,無守衛)更收斂。
- 唯一的真問題是 `scan_ok` 的拼法,見 2jg1。

④ 「不翻裁定」站不站得住
- 站得住一半,見 2jg4。

## 問 4 落點:對齊

- `Systems/gradle模組認法` 只有約 5KB、掛 0 份計劃、0 條合約。
- 它的負責範圍是「認 Gradle 模組歸屬」,同一篇的 WHY 已經收了版型語料 `t_android_layout_corpus`,也就是七支判斷的跨閘一致性。
- 把「原始碼集名分類」收進同一篇、擴寫負責範圍,比另開一篇合理:
  - 它跟模組歸屬同屬「從路徑認 Gradle 版面」。
  - 另開一篇會多一個守檔筆記。
  - 計劃寫「規則只寫在這一篇,下面幾篇只放連結」,也符合專案的「別人的檔寫成家的連結」慣例。
- 其餘六篇(`pitfalls-code-loop` 126KB、`規格閘` 199KB、`每支檔有家` 30KB 等)只補一句或改一兩行合約,沒有往大節點塞新規則,擺放合理。

## 不對齊清單

**2jg1** 區域函式 `scan_ok` 與 `_scan_test_path` 是同一條件的兩種寫法
- 計劃把 `_kt_sit_path_ok` 寫成「不是 `_scan_test_path` 而且 `_stack_changed_ok`」,又把 `scan_ok` 寫成「`_stack_changed_ok` 為真而且 `_srcset_is_test_code` 為假」。
  - 引句:「函式開頭多一個區域函式 `scan_ok(f)`:`_stack_changed_ok(f, vend_skip)` 為真而且 `_srcset_is_test_code(f)` 為假」
  - 因為 `_stack_changed_ok` 本身已排除字面樣式,兩種寫法邏輯等價,卻是兩種拼法。
- 另外,`_pitfall_diff_collect`(file: `scripts/lumos:81470`)目前沒有任何區域函式,`scan_ok` 是第一個。
  - 最近的先例是把條件收成模組層的一支(`_kt_sit_path_ok`,file: `scripts/lumos:49868`)。
- 修法:`scan_ok` 改成 `_stack_changed_ok(f, vend_skip) and not _scan_test_path(f)`,或直接重用 `_kt_sit_path_ok` 那一類的包裝。
severity: minor
- blocking: 否(命名與擺放跟鄰居不一致,但結構對)

**2jg2** `_nodehome_*` 說明文字與依賴說法需跟著改,計劃只列文字清單、沒寫新依賴方向
- `_nodehome_in_stack_test_dir` 的 docstring 現在寫著「要認就把那一棧補進測試棧對照表,這裡自動跟著認」(file: `scripts/lumos:60708`)。
- 改成共用名字規則後,資料夾名不再從對照表推,這句承諾就不成立。
- 計劃雖然在〈同步清單〉列了「`_nodehome_in_stack_test_dir`、`_nodehome_stack_test_dirs` 的說明文字」,但沒說清楚 `_nodehome_stack_test_dirs` 的 `under_src` 名字那一半之後只剩「副檔名」用途。
- 實作時要明寫哪一半退役,否則接手的人會以為兩個來源都在判名字。
severity: minor
- blocking: 否(說明擺放不一致,結構對)

**2jg3** 判「是不是測試」的名字,由「從對照表推、不另寫清單」變成「對照表加名字規則兩個來源」
- 既有做法的原則是 `_nodehome_stack_test_dirs` 的 docstring 寫的「從測試棧對照表 TEST_PROFILES 推各棧的測試資料夾,不另寫清單」。
- 新設計對 `src/` 下的名字改成名字規則為準,對照表降為被守衛 S6 檢查的子集。
  - 引句:「判「是不是測試」:以共用名字規則為準,它是對照表那兩個名字的超集。」
- 計劃有交代理由(骨架要寫到哪個資料夾,不能把變體名塞進對照表),也有單向守衛,所以我不判成「第二種做法」。
- 但守衛只管「對照表 ⊆ 名字規則」。名字規則多認的名字(`commonTest` 等)不受對照表約束,是設計上的結果,不是漏洞。
- 這是「兩個來源各管一半」第一次出現在每支檔有家的名字判斷上。
  - 同函式第一條(頂層資料夾結尾,Swift 與 C# 版面)仍完全由對照表推,所以同一個函式內並存兩種來源。
- ⚠ 交編排者:我歸 minor,若編排者認為「同一函式內兩種來源」就是兩套,可升 major。
severity: minor
- blocking: 否

**2jg4** 「不翻『四處不共用』裁定」的說法與實際做法有落差
- 舊註解(file: `scripts/lumos:50224`):
  - 「認 e2e、測試路徑的有四處,用途不同、不共用」
- 計劃自己寫:
  - 引句:「這份不翻那個裁定:四處各自的函式都留著、各自的額外條件也留著」
  - 同一段又說「變的是其中兩處(風險掃描那一家、每支檔有家)認 Gradle 原始碼集名時改問同一支名字規則」。
- 那段註解本身只提了四處,而實際判「是不是測試」的已經有八九處(含 `_choice_is_test`、`_e2e_default_excluded`、`_rg_is_test_path`、`_tg_kind`)。
- 比較誠實的寫法是:裁定縮窄為「路徑樣式與 e2e 不共用,Gradle 原始碼集名這一層共用」。
- 否則註解寫「不共用」、程式卻有共用,會誤導下一個接手的人。
severity: minor
- blocking: 否

不對齊共 4 條,其中 major 0 條
