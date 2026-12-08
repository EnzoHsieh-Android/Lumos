severity: minor

**一、分層與依賴方向:對齊**
- 這份設計只改文件、範本和讀原文的測試,沒碰 `scripts/lumos`,所以沒有新函式跨層直呼。
- 技能檔本體放配方,測試範本放在參考檔,型錄放「誰抓」的對照。三者的分工跟既有一致。
  - 本體放配方:file: `skills/csharp-idioms/SKILL.md:180`、`:193`、`:256`、`:306`、`:354`、`:606`
  - 範本放參考檔:file: `skills/csharp-idioms/test-templates.md:149`(T2 與既有的 `:7` T1 同層)
  - 型錄補列:file: `skills/csharp-idioms/checks-catalog.md:173`(〈資安涵蓋〉)
- 本體變長不算第二種做法。主線已有同樣先例:`〈效能證據怎麼留〉` 在主線是 `skills/csharp-idioms/SKILL.md:252` 到 `:380`,約 130 行,長範例也放本體。主線整檔 475 行,現在 854 行。
- 新增的 `t_csharp_idioms_gate_constants_in_sync` 讀的是 `_load_lumos_inproc()` 和 `_SECEV_*` 常數。這是測試呼叫工具、不是文件去呼叫工具,方向正確:file: `scripts/test_lumos.py:147249`。

**二、命名與錯誤處理:大致對齊,有兩處小偏離**
- 測試命名 `t_csharp_idioms_*` 與既有一致:file: `scripts/test_lumos.py:146720`、`:146853`。
- 檢查寫法也一致:先 `check("★前置★ …")`,再逐項斷言。
- 偏離一:`t_csharp_idioms_security_seat_lens_wired` 自己寫 `if not p.exists(): raise _SrcOnly(...)`,沒有用既有的 `_need_src(...)`:file: `scripts/test_lumos.py:147286`。既有守門函式在 file: `scripts/test_lumos.py:146`。結果相同,但兩處不一樣。
- 偏離二:`t_csharp_idioms_gate_constants_in_sync` 同一支測試裡混用兩種找根目錄的寫法。技能檔用 `_cspack_repo()`,`test_quality.py` 用 `Path(GRAPHCTL).resolve().parent`:file: `scripts/test_lumos.py:147249`、`:143845`。
- 資安席派工範本那一行只列章節名(〈個資與外洩〉的三個小節、〈審查鏡頭〉的個資兩問),其他棧列 R 編號,例如 `python-idioms 的 R15`:file: `skills/lumos-design-loop/templates.md:452`。C# 的個資節沒有 R 編號,所以這樣寫講得通。結構對,只是寫法跟鄰居不同。

**三、第二種做法:沒有 major,有一條 minor**
- 登記證據用的是既有通則。技能檔寫「登記的通則見 lumos-project-notes 的 `commands/10-資安護欄.md`」,只補 C# 專屬填法:file: `skills/csharp-idioms/SKILL.md:258`。
- 核可流程也沒另立一套。「每個工具要用之前都由使用者核可,AI 不自行安裝」原本在 file: `skills/lumos-project-notes/commands/10-資安護欄.md:94`。新文字照用,CodeQL 段是 file: `skills/csharp-idioms/SKILL.md:362`。
- 不另立核可流程的理由是 `commands/10-資安護欄.md` 的通則沒變。CodeQL 段只多講了一件事:把「授權有沒有」交給使用者親口確認。
- 不對齊(minor):新測試另立一組輔助,而既有的放得下。
  - `_cssecdoc_section` 只是 `_cssec_md_section(...) or ""` 的包裝。
  - `_cssecdoc_fences` 只是 `_kt_fence_blocks` 的包裝。
  - `_cssecdoc_skill` 重讀一次 `_CSSKILL_REL`。
  - 既有的 `_csperf_skill_section` 和 `_csperf_blocks` 做同一件事:file: `scripts/test_lumos.py:146707`、`:146712`。
  - 新輔助在 file: `scripts/test_lumos.py:146808`、`:146813`、`:146818`。
  - 建議把 `_csperf_*` 泛化成帶標題參數,或讓兩邊共用同一個。
  - 它們都建在共用函式上,算不上第二種做法,所以不判 major。
- 沒有多開一節而既有那節管得了的情形。〈套件弱點稽核〉、〈秘密掃描〉、〈污點分析〉、〈個資與外洩〉在主線都沒有對應節,是新內容。
- 派工範本只在原有的一行加 C# 條款,沒有另開一套。

**四、落點:合理**
- `Systems/csharp規則包` 已管 40 支檔、掛 0 份計劃。主線的 `〈效能證據怎麼留〉`WHY 與 PITFALL 同樣寫在這篇,見 file: `docs/lumos-toolchain-knowledge/Systems/csharp規則包.md:87`。這次續寫在同一篇,對齊。
- `Systems/每輪修補差異派工` 管 4 支檔,about_code 已列 `skills/lumos-design-loop/templates.md`。派工範本那一行的 WHY 寫在這篇是對的。
- 所以不需要另開一篇。

**不對齊清單**

1. 測試另立一組讀原文輔助 `_cssecdoc_*`,既有 `_csperf_skill_section` 與 `_csperf_blocks` 放得下。
severity: minor
blocking: 否
引句:「加一支漂移守衛測試,守技能檔抄下來的閘常數」

2. `t_csharp_idioms_security_seat_lens_wired` 手寫 `raise _SrcOnly`,既有的 `_need_src` 沒用。`gate_constants_in_sync` 也混用 `_cspack_repo()` 與 `Path(GRAPHCTL)` 兩種根目錄寫法。
severity: minor
blocking: 否
引句:「點名 csharp-idioms 的〈個資與外洩〉三個小節與〈審查鏡頭〉的個資兩問」

3. 資安席派工範本那一行對 C# 列章節名,其他棧列 R 編號,寫法不一。
severity: minor
blocking: 否
引句:「代碼審資安席派工範本「資安條款」那一行加 C#」

⚠ 交編排者:CodeQL 授權把關要求「在決策紀錄寫明依據是哪一種」,file: `skills/csharp-idioms/SKILL.md:362`。我沒找到 `commands/10-資安護欄.md` 或 `Systems/安全證據閘.md` 有同樣的「授權依據寫進決策」要求。它也可能只是把既有「來源決策」機制套到 CodeQL 上,既有做法本身沒有可對的前例,我不硬判。

不對齊共 3 條,其中 major 0 條
