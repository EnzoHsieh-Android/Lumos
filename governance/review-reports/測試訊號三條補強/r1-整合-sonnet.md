severity: major

整合與知識同步鏡頭。已逐節讀完整份 spec,對照 repo 現況查證。〈白話〉〈需求原話〉〈為什麼〉〈用詞〉〈不做〉〈回退〉〈天花板〉已讀,無 finding。〈範圍〉〈實務隱患〉〈驗收條款〉〈預期值表〉的 finding 如下。前掃已修的 6 條沒重報。

1. **型錄〈統計〉有寫死數字的既有測試,範圍沒列,S7 說「統計測試仍綠」也不成立**
severity: major
   blocking: 是,範圍漏列一支一定變紅的既有測試。
   引句:「〈統計〉的數字照改;`t_tq_catalog_rows_wired` 寫死的列表(TEST-27、39–42)補 TEST-43」
   - 段落:〈範圍〉第 2 項、S7。
   - 問題:範圍只列 `t_tq_catalog_rows_wired` 的寫死列表要補 TEST-43,〈統計〉只說「數字照改」。
   - 佐證:file: `scripts/test_lumos.py:145700`。`_KT_STATS_LINES` 把〈統計〉每個數字寫死:總列數 539、TEST 42、各級 A 242 / B 232 / B 202 以及級的組合、情境形狀類 432、逐列查證 538。
   - 影響:型錄補一列、統計改了,這張表沒跟著改,測試就紅,必須連帶改。
   - 缺口一:spec 沒說 TEST-43 的級與情境。這兩項決定要動哪幾個數。
   - 缺口二:spec 沒說這一列的來源欄要補〔查證 日期:網址〕。沒有的話「逐列查證」不能 +1。
   - 缺口三:〈統計〉總列數那行括號裡「2026-12-02 新增 4 列:TEST-39~42」的累計說明也要補一筆。
   - 該怎麼改:把 `_KT_STATS_LINES` 的連帶修改寫進範圍第 2 項,S7 改成「`_KT_STATS_LINES` 同步後仍綠」。

2. **新的覆蓋門檻跟範本〈使用前提〉教人調小 `Iter` 的建議互相衝突**
severity: major
   blocking: 是,spec 自己宣稱「正確產生器不偶發紅」,照現有文件操作卻會紅。
   引句:「每種情況在一次測試裡至少撞到 20 次(絕對次數,不跟著總次數比例調)」
   - 段落:〈用詞〉門檻(固定 20 次、不跟總次數調)、〈範圍〉第 6 項。
   - 問題:既有範本〈使用前提〉寫「打到真資料庫會慢很多,這時把 `Iter` 調小並寫進表態的 reason」。
   - 佐證:file: `skills/csharp-idioms/test-templates.md:547`。spec 用 2000 輪換算期望次數:C01 重送沖正約 712 次、C02 約 1000 到 1435 次。
   - 走一遍:`Iter` 調到 50,重送沖正期望只剩約 18,低於 20,C01 在正確版上也會紅。調到 20 以下,C01 與 C02 幾乎一定紅。
   - spec 沒寫:調小 `Iter` 時 `MinHits` 怎麼辦、〈使用前提〉那句要不要改、T4 兩條覆蓋統計能不能照樣跟著 `Iter` 縮。
   - 後果:接手的人照文件調小 `Iter`,得到一個看不出原因的紅燈。
   - 該怎麼改:補一條規則,例如「`Iter` 低於 N 時 `MinHits` 改為 `Iter` 的 1%」,或明寫「覆蓋統計不隨 `Iter` 縮、要縮就連 `MinHits` 一起調」。

3. **實跑驗證沒有掛回計劃的步驟,範本檔頭的「每一格實跑過」宣稱會失真**
severity: major
   blocking: 是,使用者的家規明寫「Kotlin 範本每一格要實跑過、驗證紀錄掛回計劃」。
   引句:「照 Kotlin 範本〈實驗專案骨架〉組專案實跑,結果寫進驗證紀錄」
   - 段落:〈範圍〉第 6、7 項、S9、S10、S13。
   - 問題一:S13 是 `[manual:…結果寫進驗證紀錄]`,但範圍和〈回退〉都沒有建驗證節點的步驟(沒有 `lumos new verification … --plan … --systems …`),也沒有把紀錄連回本計劃。
   - 問題二:`skills/kotlin-idioms/test-templates.md:3` 寫「T0–T5 每一格都在純 JVM Gradle 專案實跑過(結果見驗證紀錄 …)」。新增〈並行請求每筆回應都要歸類〉小節的實跑結果不在那份紀錄裡,這句宣稱對新小節不成立。spec 沒要求改這句或補進紀錄。
   - 問題三:新小節的「正確綠、拒絕改回例外紅」沒有進 T4〈紅綠矩陣〉。既有守衛只強制「好寫法:/壞寫法:」開頭的小節進矩陣(見 file: `scripts/test_lumos.py:143576`),新小節名稱不是這個開頭,所以過得了守衛,但實跑證據落不進矩陣。
   - 問題四:S9、S10 要設 `LUMOS_RECON_DOTNET=1` 或 `LUMOS_T5_DOTNET=1` 才實跑,CI 和推送前沒設(查 `.github` 與 `scripts/lumos` 都找不到這個變數)。正式來說這兩條 C# 實跑只存在於那次手動紀錄,沒有紀錄就沒有證據。
   - 該怎麼改:範圍加一項,列出要建的驗證節點(Kotlin 實跑、C# T4 十條與 T5 實跑)、掛回本計劃,並改範本檔頭的宣稱。

4. **S4 的測試殺不到「忘了把規則 id 加進 `_TG_SINGLE_VERSION_RULES`」**
severity: minor
   blocking: 否,這個遺漏不改變任何執行結果,只是 S4 的驗收宣稱是空的。
   引句:「紅燈版鏈呼叫 `_tg_fn_cands` 時本來就帶 `single=False` 不算單一版本規則,這個常數是第二道過濾」
   - 段落:〈範圍〉第 1 項、S4、預期值表 S4 列。
   - 問題:S4 想用 `t_tq_guard_conditional_assert_gate` 釘住「規則 id 在 `_TG_SINGLE_VERSION_RULES` 裡」。
   - 佐證:file: `scripts/lumos:70487`。紅燈版鏈呼叫 `_tg_fn_cands(..., single=False)`,單一版本規則本來就不會產出。70490 行的過濾拿不到任何 `tq/conditional-assert` 候選。
   - 佐證:`_TG_SINGLE_VERSION_RULES` 在 `scripts/test_lumos.py` 完全沒被引用。把 id 從常數拿掉,S4 描述的情境照綠。
   - 該怎麼改:S4 要嘛直接斷言常數含該 id,要嘛承認它沒有殺傷力、在條款註明。

5. **既有 T4 形狀測試要連帶改的地方,spec 只列了一部分**
severity: minor
   blocking: 否,一跑就紅、容易補,但連帶改清單不完整。
   引句:「連帶改的既有測試:`t_csharp_t4_recon_shape` 的 Sample 個數 8 改 10、名稱清單加兩條」
   - 段落:〈範圍〉第 6 項「連帶改的既有測試」。
   - 佐證:file: `scripts/test_lumos.py:128590`。改壞案例「多一個 Sample 呼叫」的預期字樣是寫死的 `"Sample 9"`。改成 10 條後,訊息變成「Sample 11」,這個案例會紅。spec 只寫「Sample 個數 8 改 10」,沒提這個字面。
   - 佐證:file: `scripts/test_lumos.py:128661`。`passed == 8 - len(want)` 的 8 spec 有提。但 `_t4_shape_problems` 內寫死的錯誤訊息「八個 Sample 呼叫…」、`t_csharp_t4_recon_shape` 與 `t_csharp_t4_recon_dotnet` 的 docstring「八條」沒提。
   - spec 也沒寫:〈兩條覆蓋統計〉小節不能帶程式碼圍欄(`opens != 3` 會直接回報「圍欄要恰好三個」)。

6. **`06-代碼審與推送.md` 也列了 test-guard 的候選種類,範圍沒列**
severity: minor
   blocking: 否,不影響程式,只是指引文件少一個入口。
   引句:「`lumos test-guard` 指令說明列規則的兩處(指令簡介表與子指令說明)同步」
   - 段落:〈範圍〉第 1、3 項。
   - 佐證:file: `skills/lumos-project-notes/commands/06-代碼審與推送.md:31`。這一格是 AI 在新增告警閘列出 `tq/` 候選時的操作指引,逐項列「沒斷言的新測試、try 沒 fail…」,沒有「斷言全在條件或回呼裡」。
   - 缺口:`lumos --help` 的兩處和 03、標準都在範圍內,這份漏了。S12 的文件檢查也沒涵蓋它。三個月後有人看到 `tq/conditional-assert` 候選,指引裡查不到它。

7. **C# 範本 T5 沒有發現入口,規格也不完整**
severity: minor
   blocking: 否,是文件可發現性與可執行性,不影響既有守衛。
   引句:「同步起跑(`Barrier` 或 `TaskCompletionSource`)送 N 個請求、每筆歸類、斷言成功數、拒絕數、歸不了類 = 0 與最終狀態」
   - 段落:〈範圍〉第 6 項、S10、S11。
   - 佐證:file: `skills/csharp-idioms/SKILL.md:112`。SKILL.md 只指到 T4,沒指到 T5;新範本不在 SKILL.md 與 reference.md 的指路內,寫並行測試的人讀不到。
   - 佐證:Kotlin 範本的 T5 是〈序列化契約〉,C# 的 T5 變成〈並行請求〉,同編號跨語言指不同東西。
   - 規格缺口:T5 要實跑,但 spec 沒寫它的 csproj 或套件圍欄放哪、夾具(帶鎖版與壞法開關)長什麼樣、「對照測試」放進範本還是只放夾具。S11 禁用 `Assert.True` 也沒寫規則寫在哪一支函式。

8. **「要等 C# 測試防竄改」是不帶回頭條件的散文承認**
severity: minor
   blocking: 否,是治理慣例沒照。
   引句:「測試品質標準與 [[Systems/test-guard]] 各寫一句」
   - 段落:〈範圍〉第 8 項、〈天花板〉5、`RETIRE-IF`。
   - 問題:要寫進標準與 `Systems/test-guard` 的是「這條要等 C# 測試防竄改做好才接」,屬「還沒有 X」這類會過期的承認。
   - 佐證:`CLAUDE.md` 鐵則 4 要求附 `REVISIT:` 回頭條件。
   - 佐證:file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md`。這份 `status: todo`,沒有日期。
   - 佐證:`Systems/test-guard.md:31` 已經有 `REVISIT:` 的寫法可照抄。
   - spec 只寫「寫一句」,沒要求 `REVISIT:[when-file:…][by:…]`。

9. **被改的文件的「家」沒對上**
severity: minor
   blocking: 否,這些 `.md` 沒有家的情況先前計劃也一樣,不會擋提交;但「說明該寫在哪」沒交代。
   引句:「(`skills/lumos-design-loop/templates.md` §3 代碼審派工詞,第 1 點」
   - 段落:frontmatter `lands_in`、〈範圍〉第 3 到 5 項。
   - 佐證:`skills/lumos-design-loop/templates.md` 的 `about_code` 在 `Systems/每輪修補差異派工`,但該節點管的是 §3.1 差異派工,不是 §3 派工詞的審查問題。
   - 佐證:`test-quality-standard.md`、`reference.md`、`03-寫回圖譜.md` 沒有任何 Systems 節點掛。
   - 後果:`lands_in` 只列 `test-guard`、`kotlin規則包`、`csharp規則包`。審查題與標準的脈絡(為什麼加這兩問、為什麼門檻 20)沒有可落地的節點,三個月後找不到理由。

**實務隱患鏡頭:**
- **誤報、效能、金流、對外送出、不可逆:** 這些 spec 的〈實務隱患〉已逐項處理,查證與程式碼一致(`_TG_MAX_STMT_CHARS`、`_rg_bracket_map`、`_TG_MAX_LINE_CHARS`、`_tg_statement_spans` 都存在);沒有新增隱患。
- **文件漂移:** 見 finding 1、2、5、6、7。
- **既有守衛因新規則誤紅:** 我掃了 `scripts/test_lumos.py` 裡含 `@Test` 的 Kotlin 夾具,沒有任何夾具會被 `tq/conditional-assert` 新列到而讓既有斷言變紅。唯一接近的是 `q9`(`if (c) assertThat(x)…`,在 `t_tq_guard_not_run`),它只檢查 `tq/not-run` 不列,多一條規則不影響。無新增紅燈風險。

最嚴重 severity 是 major,blocking 共 3 條(finding 1、2、3)。
