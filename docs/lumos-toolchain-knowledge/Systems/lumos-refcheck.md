---
type: system
status: done
created: 2026-07-02
updated: 2026-12-28
self_audit: sonnet/2026-07-24
about_code_stamp: batch-2026-08-23/2026-08-23/20313a52aa84
tags:
  - type/system
  - status/done
  - risk/守衛面
  - scope/loop-engineering
verified_by:
  - "[[Verification/2026-07-02_lumos-refcheck]]"
  - "[[Verification/2026-10-06_引用座標依實際換行_驗證]]"
  - "[[Verification/2026-10-06_引用座標修復主線CI]]"
  - "[[Verification/查一支檔的筆記加速_2026-12-29]]"
summary: |-
  KEY:vault-free(pre-Env 分流,同 install/bootstrap);--repo 省略時 cwd 逐層向上找 .git,無則 rc2
  KEY:去重粒度=(token,line) tuple,刻意不沿用 doctor Check P 的 token 級(同檔多行號不塌;manifest 粒度掛行號)——抽取 step1-2 同款、複製非共用
  KEY:只驗 spec→repo 指涉、不驗 spec 內部一致性(§ref/旗標/常數)——canary 保留地,refcheck 抓走=test-the-tester 防線報廢;(d)型 canary 靠裸檔名(無/)天然在抽取域外(散文規範非機械強制)
  KEY:誠實天花板——存在≠語意正確;行號漂移半盲(內容換掉仍 ok,excerpt 供目視);只收 inline-code 宣稱(散文路徑/fenced/頂層檔案/top-dir typo 皆域外);manifest 錨定效應要 prompt 明示「非宣稱全集」
  DEP:[[canary-audit]]｜doctor Check P(抽取規則同源)
  TEST:t_refcheck 14 checks(missing/ok+excerpt/out_of_range/範圍行號/同檔多行號不塌/目錄型/跳過規則/rc語意)
  VERIFY:[[2026-07-02_lumos-refcheck]]
  WHY:[2026-10-15 [[Projects/筆記指令健檢與規格閘小修_計劃]]]refcheck 認三種不是真不存在的路徑:反引號後面緊接(新增)的列 planned、被 git 忽略的執行期檔列 ignored,兩種都不算 missing、不讓回傳碼變 1;一行指令(第一個詞是存在的路徑、第二個詞不像路徑——不含 / 也沒有副檔名,代碼審 r2)只核對第一個詞,帶空白的路徑照整串核對(_node_code_ref_tokens 的 cmdline 選項,預設關;改檔前推筆記走 refcheck 的抽取段,一樣會開,每支檔有家不受影響);doctor P 段用同一組 _planned_ref_tokens、_ref_cmdline_token、_git_ignored [出處:web 示範前端新專案每個路徑都是新的,每輪派工要手動說明] [因:refcheck 只核對存在,分不出打錯字與還沒建] [test:t_refcheck_planned_path]
  WHY:[2026-10-15 代碼審 code-筆記指令健檢與規格閘小修 r3]一行指令的判法再收:第一個詞要是存在的檔案(資料夾開頭的帶空白路徑照整串核對),大寫開頭接小寫的限定名(Env.run)不算副檔名路徑、全大寫的 README.md 照算檔名 [出處:代碼審 r3 正確性、邊界席:src/app notes 被截成存在的資料夾] [因:資料夾不會是指令] [test:t_ref_path_dir_first_word_is_path]
  PITFALL:效能測試用牆鐘時間配絕對門檻,在 CI 16 份切片同時跑時被排隊時間拉長而誤判紅(t_refcheck_planned_many_paths_linear 牆鐘 8.27 秒、本機同一版三次都在 4 秒內) [出處:2026-11-08 #183 合併後主線 CI 切片 5/6] [根因:牆鐘時間含機器忙時的排隊,不只程式自己用掉的時間] [修法:改量子程序 CPU 時間(resource.getrusage RUSAGE_CHILDREN 前後相減),門檻照舊;每 20 個缺檔重算一次集合的改壞量到 10.27 秒會紅] [test:t_refcheck_planned_many_paths_linear] [同族:測試總檔另有約 120 處牆鐘時間配絕對門檻的斷言,多數在同一程序內量,2026-11-08 前沒見過 CI 誤判,這次只改實際紅的這支]
  REVISIT:2026-12-08 數主線 CI 一個月內因牆鐘時間門檻判紅的測試,出現第二支就把同族整批改成量 CPU 時間或比較放大輸入後的倍數 [closed:2026-12-25 整批改完並加了守衛,見 [[Systems/測試執行器]]]
  WHY:引用檢查拆成「抽路徑」與「核對」兩段,改檔前推筆記的反查只用前一段 [出處:[[Projects/查一支檔的筆記加速_計劃]]] [因:核對只決定存在或過期,反查用不到,卻佔掉大半時間] [不選:另寫一套較快的抽取(兩套一定分岔,而分岔時沒有東西會翻紅)] [test:t_refcheck_split_same_output] [test:t_nodehome_foreign_ref_uses_impact_extraction]
decisions:
  - content: 抽取邏輯從 Check P 複製而非抽共用 helper;去重粒度 (token,line) 與 Check P 的 token 級刻意分歧
    id: d1
    context: spec r3-F1:Check P token 級去重會把同檔多行號引用塌成一條,refcheck 的 line_out_of_range/excerpt 都掛行號上;spec 明示共用方式留實作決定
    why_chosen: 兩者粒度不同,硬共用要帶 mode 參數反而耦合;複製段小(~30 行)且各自有測試鎖行為
    decided: 2026-07-02
    valid: true
  - content: refcheck 刻意不驗 spec 內部一致性,rc 不進 loop status 收斂判準
    id: d2
    context: canary a/b/c 全是 spec 內部瑕疵,refcheck 機械抓掉=auditor 看 manifest 就能「抓到」canary,test-the-tester 失效;它是 pre-audit 修正器不是第五道 gate
    why_chosen: canary 相容性是 spec 標明「不可違反」的設計約束
    decided: 2026-07-02
    valid: true
about_code:
  - scripts/lumos
---
# lumos-refcheck

`scripts/lumos` 的 `refcheck` 子指令——spec 指涉宣稱的**確定性核對 + 證據 manifest**(vault-free)。

## 動機
design-loop/跨家族複核最吃重的「地面事實查證」恰是 LLM 最不可靠的能力(<55%);放行本 spec 時 qwen disputed 的 5 條 ≥major 指控被 python/sed 秒級全反證,即現場實證。refcheck 把「檔在不在、行號在不在範圍」機械化,LLM 只判 grep 查不到的語意。

## 三個消費端
- 自動 loop:`governance/autonomous_loop/orchestrator-prompt.md` §2 步驟 2.8(植 canary 後、spawn auditor 前對工作副本跑;missing/超界=機械 finding 修原稿留痕)+ auditor/judge prompt 附 manifest + §2.5a ground_truth 機械底座(不得刪減,散文規範)。
- 手動 loop:`skills/lumos-design-loop/SKILL.md` 步驟 2.5 同款 + (d) 型 canary 裸檔名校準規則。
- 方法論:`docs/methodology/圖譜即合約.md` 設計前審計 loop 表「機械 refcheck」列。

## 相關
- 設計稿:`docs/design/2026-07-02-spec-refcheck.md`(design-loop 3 輪收斂;qwen disputed 經人裁機械反證後放行)。
- 實作計畫:`docs/superpowers/plans/2026-07-02-spec-refcheck.md`。

WHY:來源行座標沿讀取層正規化後的 LF 計數，Unicode／控制分隔符是來源內容；只移除末尾換行的分割哨兵，保留空檔與真空白行。既有BOM／CR處理與只驗存在性決策不擴張 [出處:引用座標依實際換行設計審r1與官方Python str.splitlines] 防回歸：t_refcheck_physical_unicode、t_refcheck_physical_cli、t_refcheck_physical_legacy；固定源碼反向控制回舊讀法時71紅。 [因:Unicode字串分隔符不該製造不存在的來源行]

WHY:引用座標反例需先證實來源有效、兩個 LF 與真 Git 提交，再驗正確最後一行和不存在下一行；來源 fixture 另隔離使用者 hooks／簽章與 Git 配置，避免環境紅燈引出錯修法 [出處:source-coordinates 設計審 r1-resources、r1-defense 与 r1-intake] 防回歸：t_refcheck_physical_unicode、t_refcheck_physical_fixture_isolated。 [因:避免無效來源或使用者Git設定把紅燈導向錯修法]
