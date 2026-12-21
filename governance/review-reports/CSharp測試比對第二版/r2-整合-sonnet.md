severity: major

整合與知識同步鏡頭,第二輪。共 8 條:3 條 major(blocking),5 條 minor。

1. 第 1 項把正式碼 `.cs` 也塞進 `_tg_read` 的總量額度,第一版自己點名過的問題又回來了
   - spec 段落:〈範圍〉第 1 項 `_tg_analyze` 那條、〈實務隱患〉效能。
   - 引句:「讀兩版(同一個 `_tg_read`、同一個 `_TG_MAX_TOTAL`),兩版 `_tg_cs_is_test_text` 都不成立就不比、也不列候選」
   - 問題:規格讓每一支改動的 `.cs`(含正式碼、EF migration、產生檔)都走 `_tg_sort_changes` 進 `rows`,再整批丟進同一個 `_tg_read`。
     - 先讀進來、後判斷是不是測試檔,所以正式碼 `.cs` 的內容會佔掉 200MB 的 `_TG_MAX_TOTAL`,也計入 `consumed`,擠掉紅燈版的額度。
     - 額度用完後,同一次推送裡排在後面的 `.kt` 測試檔會被標 `TOOLARGE`。`_tg_analyze` 對它們列 `tq/too-large`,這是可放行但會擋閘的候選,Kotlin 測試無端被擋。
     - 排在後面的 `.cs` 測試檔(路徑不像測試、例如 `Specs/Foo.cs`)被標 `TOOLARGE` 時,規格要求「不列候選」,等於靜默沒比。
     - 誠實層的 `_tg_cs_compared` 是另外讀檔,不受這個額度影響,會回「比過了」。結果是「沒比過」那句消失,實際上卻沒比,兩邊矛盾。
     - 記憶體:`Systems/test-guard.md` 已記載測試檔總量接近 200MB 時峰值約 16 到 23 倍,把正式碼 `.cs` 全放進去會放大這個問題。
   - 佐證:file: `scripts/lumos:69731`(`_tg_analyze`)與 `scripts/lumos:69682`(`_tg_read`,`max_total_bytes` 是整批累計,`blobs[i] is None` 即 `TOOLARGE`)。file: `scripts/lumos:69782`(`_tg_sort_changes` 對任何非 None 種類都收進 `rows`)。file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試比對_計劃.md:340` 與 `:519`(第一版 S49「正式碼 `.cs` 不長期占讀取額度」,測試 `t_tq_guard_cs_main_code_not_in_budget`)。file: `docs/lumos-toolchain-knowledge/Systems/test-guard.md:34`。第二版的 S17、S20 只量測試檔,沒有任何條款覆蓋「大量正式碼 `.cs` 加測試檔」。
severity: major
   - blocking: 是(照字面實作會讓混合專案的 Kotlin 測試被誤擋,並讓誠實層與比對的判斷不一致)

2. 要改的既有測試漏列 `t_code_loop_block_still_says_unseen`,它照 spec 實作必紅
   - spec 段落:〈範圍〉第 7 項第 2 條。
   - 引句:「會變的既有測試(改測試總檔要先簽名):`t_honest_test_guard_names_unseen_cs`、`t_honest_test_guard_unseen_list_capped`、`t_lint_new_says_cs_tests_not_compared`,與 `_codeloop_unseen_step` 那組 guard 格的測試」
   - 問題:那組 guard 格的測試沒有列名,而漏掉的那支是確定會紅的。
     - `t_code_loop_block_still_says_unseen` 提交一支帶 `[Fact]` 的 `_HONEST_T0`(`X.Tests/FooTests.cs`),斷言放行小結含「作弊比對 1 支 .cs」且 `cells["guard"]` 非空。
     - 逐檔判「比過」之後,這支檔 `_tg_cs_is_test_text` 成立,guard 格為空,斷言必紅。
     - 它是 `Systems/pitfalls-code-loop.md:137` 那條 PITFALL 的綁定測試。
     - 改 `test_lumos.py` 要先 `anchor approve`,簽名清單少列一支,實作者會在推送前才撞到。
   - 佐證:file: `scripts/test_lumos.py:216417`(`t_code_loop_block_still_says_unseen`)與 `scripts/test_lumos.py:216435`(斷言「作弊比對 1 支 .cs」)。file: `scripts/test_lumos.py:193681`(`_HONEST_T0` 含 `[Fact]`)。file: `docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:137`。第一版〈範圍〉第 9 項把會變的測試逐支列出(第一版 `CSharp測試比對_計劃.md:263`),第二版縮成三支加一句籠統的話。
   - 我另外核對過其餘 `.cs` 的誠實層測試:`t_honest_code_loop_ok_names_unseen`、`t_honest_unseen_step_edges`、`t_honest_prepush_filter_passes_unchecked` 用的 `_HONEST_CS0`、`_HONEST_CS1` 沒有測試屬性,仍列「沒比過」,不受影響。`t_srcset_decl_none_same` 只檢查 `_unseen_files` 簽名不含 `srcset_decl`,多一個選填參數 `compared` 不會讓它紅。
severity: major
   - blocking: 是(簽名清單漏列、測試會紅)

3. 〈範圍〉第 8 項要加的結案標記寫法不合法,共用清單那條回頭行會一直留著
   - spec 段落:〈範圍〉第 8 項,第一版作廢連帶那一條。
   - 引句:「那行綁 `sgconfig.yml` 的 REVISIT 加 `[closed:第二版不做 ast-grep 預篩]`」
   - 問題:`_revisit_closed` 要求結案標記是 `[closed:YYYY-MM-DD 理由]`,日期不合就報「結案標記寫錯」。spec 這一條沒有日期,「第二版不做」被當成日期欄,結案標記判無效。
     - 後果一:note-shape 檢查會對這行報違規,提交時擋。
     - 後果二:無效的標記不算結案,`CSharp測試屬性共用清單_計劃.md:46`(`[by:2027-01-31]`,離今天只有 41 天)到期仍被 doctor 點名,S26 驗收會失敗。
     - 同一節裡第一版那條有寫 `[closed:日期 第一版作廢,改走第二版]`,這條的寫法跟它不一致。
   - 佐證:file: `scripts/lumos:74866`(`_revisit_closed`:日期要 `\d{4}-\d{2}-\d{2}`、理由至少 4 個實字)與 `scripts/lumos:63936`(`_ns_revisit_closed_viol`)。file: `docs/lumos-toolchain-knowledge/Projects/CSharp測試屬性共用清單_計劃.md:46`。
severity: major
   - blocking: 是(照字面寫會讓 S26 做不到、提交被擋)

4. 抓不到清單「每一句都有語言前綴」的「句」單位沒定義
   - spec 段落:S19、〈範圍〉第 7 項 `_TG_LIMITS`、〈天花板〉。
   - 引句:「當 `_TG_LIMITS` 改寫後,它應跟測試品質標準〈推送前的防竄改檢查〉的」
   - 問題:`t_tq_guard_cli_contract` 比的是用 `;` 接起來的整串。現有 `_TG_LIMITS` 元素本身就有內含 `;` 的(「建置檔與 CI…這一版不比(之後另做);把測試檔搬進 Gradle…」等),〈天花板〉第 2、3、8 項也有。
     - 如果 S19 的前綴檢查是依 `;` 在標準文件那一行切段,這些元素的後半段沒有前綴,測試必紅。
     - 如果是依元組元素檢查,標準文件那邊(一個項目符號、全是 `;` 串)就驗不到。
     - spec 沒說用哪一種,也沒說〈天花板〉第 2 項那種句中的 `;` 要不要換成 `,`。
   - 佐證:file: `scripts/test_lumos.py:140423`(比較邏輯:標準的「抓不到」那段等於 `";".join(m._TG_LIMITS)`)。file: `scripts/lumos:70748`(`_TG_LIMITS`)。⚠ 要看實作怎麼寫那個前綴斷言才知道會不會紅。
severity: minor
   - blocking: 否(措辭層級,實作者問一句就能定)

5. 被同一個舊句子綁住的筆記與計劃,spec 沒列全
   - spec 段落:〈範圍〉第 7、8 項。
   - 引句:「把那行等 C# 的 REVISIT 加 `[closed:]`」
   - 問題:這幾處的文字改完後會跟現況不符,或被測試釘死,spec 都沒點名。
     - (甲)`t_test_signal_docs_wired`(`test_lumos.py:140042`)要求 `Systems/test-guard.md` 有一行同時含 `tq/conditional-assert` 與 `C# 測試防竄改`,只有第 54 行那條 REVISIT 符合。
       - 照 spec 只加 `[closed:]` 的話,該行括號裡的「這次只判 Kotlin/Java,C# 測試整支還不進比對」會變成假話。
       - 改寫它又會碰到這支測試。spec 兩邊都沒提。
     - (乙)`Projects/測試訊號三條補強_計劃.md:136` 的 S6 與預期值表第 187 行,明寫抓不到清單要含「C# 版要等 C# 測試防竄改」。第二版把這句拿掉,那份計劃的條款沒同步。
     - (丙)`Systems/pitfalls-lint-adapter.md:53` 的 PITFALL(綁 `t_lint_new_says_cs_tests_not_compared`)寫「作弊比對只看 Kotlin/Java,沒比過它們」。
       - `lands_in` 列了這篇,卻沒有任何一條要它改。
       - 〈範圍〉第 7 項只有它是「誠實層那幾支的家」的括號說明。
     - (丁)誠實層計劃的 S2 條款(`CSharp誠實層_沒檢查要講_計劃.md:127`)寫「把 `_TG_SRC_EXTS` 換成含 `.cs` 時不再唸」。spec 說那支測試要改寫,第 183 行那句有點名,但 S2/S3 條款本身沒點名。
     - (戊)`Projects/Android測試防竄改檢查_計劃.md:222` 的 `REVISIT:2026-12-15` 寫「C# 的同類規則還沒有」。
   - 引句(誠實層那條):
     - 引句:「同步改 [[Projects/CSharp誠實層_沒檢查要講_計劃]] 那句」
severity: minor
   - blocking: 否(文件精度,都是舊句子變假,不影響程式行為)

6. 「判讀文字」那行的函式呼叫少寫 `blank_strings=True`
   - spec 段落:〈用詞〉判讀文字。
   - 引句:「原文經 `_strip_c_comments(…, csharp=True, keep_length=True)` 剝掉註解與字串」
   - 問題:`_strip_c_comments` 在 `csharp=True` 時只有 `kind == "comment"` 會被抹掉,字串區段要 `blank_strings=True` 才抹。照這個呼叫字面寫,字串內容完整留著。
     - 字串裡的 `{`、`(`、`[Fact]`、`Assert.` 會進括號表和斷言掃描。
     - 字串裡的括號不成對,會讓正常的檔列成 `tq/unparsable`。
     - spec 文字說「剝掉註解與字串」,簽名卻漏旗標,兩處不一致。
   - 佐證:file: `scripts/lumos:7907`(`out.append(_strip_fill(...) if (kind == "comment" or blank_strings) else seg)`)。
severity: minor
   - blocking: 否(文字意圖清楚,是漏寫旗標)

7. 誠實層 `_tg_cs_compared` 對「那一版不存在」和「讀不到」沒分開
   - spec 段落:〈範圍〉第 7 項第 1 條。
   - 引句:「讀那支檔兩版、`_tg_cs_is_test_text` 任一版成立才算比過;讀不到、逾時(共用 `_UNSEEN_BUDGET`)都算沒比過」
   - 問題:新增的測試檔沒有舊版,刪除的沒有新版,新分支首推時起點是空樹(`cmd_test_guard` 傳 `used..tip`,`used` 可能是 `_EMPTY_TREE_SHA`)。`_tg_read` 已經區分「那一端不在表裡」和 `UNREADABLE`。
     - spec 沒說 `_tg_cs_compared` 也要區分。
     - 實作者若把「那一版讀不到」一律當「讀不到」,所有新增的 C# 測試檔都會被列成「沒比過」,而新增測試正是 `tq/no-assertion`、`tq/presence-only` 的主要目標。
     - 三個呼叫端各自從 `rng` 拆出 base、head(`cmd_test_guard` 用 `used..tip`;`cmd_lint_new` 用使用者給的 `diff_range`,不經 `_tg_start` 換分岔點;`_codeloop_unseen_step` 用 `_lens_range_ok(rng)`),spec 沒寫。
     - lint-new 的範圍起點跟比對真正用的起點可以不同,「比過」的判斷依據因此不一致。
   - 佐證:file: `scripts/lumos:69682`(`_tg_read` 的 slots 邏輯與 `rev != _EMPTY_TREE_SHA`)。file: `scripts/lumos:70803`、`scripts/lumos:51727`、`scripts/lumos:106373`(三個呼叫端的範圍字串來源各不相同)。⚠ 實作時才看得出走哪條路。
severity: minor
   - blocking: 否(實作者看到 `_tg_read` 的慣例應能對齊,但 spec 缺一句話)

8. C# 快照候選的說明選不到 C# 版
   - spec 段落:〈範圍〉第 6、7 項。
   - 引句:「`_tg_cand` 加選填參數 `lang`,C# 候選帶 `cs` 時取 C# 版」
   - 問題:`.verified.` 的快照候選走 `_tg_image_cands(images)`,這支函式只拿到「按目錄分的狀態字串」,沒有語言資訊,裡面直接 `_tg_cand("tq/snapshot-changed", …)`,不帶 `lang`。
     - spec 沒列 `_tg_image_cands` 要改,所以 `_TG_WHY_CS` 裡「看 `.verified.` 前後差異」那條實際上選不到,C# 專案看到的還是「截圖基準圖或比對門檻有變」。
     - 同一目錄混了 `.png` 與 `.verified.txt` 時也無法分語言。
     - S16 只驗是否列出候選,不驗說明文字,測試不會發現。
   - 佐證:file: `scripts/lumos:69826`(`_tg_image_cands`)與 `scripts/lumos:69611`(`_TG_WHY["tq/snapshot-changed"]`)。
severity: minor
   - blocking: 否(說明文字精度,不影響擋不擋)

## 已讀,無 finding 的部分

- **第一版作廢與回頭行**(〈範圍〉第 8 項、S26):已逐篇核對。
  - 第一版的 `when-status` 自指行(第 277 行)、約束式判讀第 51 行、總路線第 95 行,spec 都點到了。
  - 第一版那二十幾條 `when-file:…sgconfig.yml` 或帶日期的 REVISIT,「每一行」的寫法涵蓋。
  - 總路線第 3 層那格(第 67 行)改現況、第 95 行改帶日期,可行。
- **第五篇**:`Systems/test-guard.md:54` 的 `when-status:…比對_計劃=done`。它只認 `done`,第一版標 `superseded` 時不會觸發,到 `by:2027-06-30` 才會被唸。
  - 〈範圍〉第 8 項的 test-guard 那一條有補 `[closed:]`,涵蓋了。
  - S26 的人工驗收只列四篇、沒列它,屬於漏寫在驗收條款而非漏處理,不算 finding。
  - `CSharp測試守衛_計劃.md:106` 已有結案標記,`CSharp檢查閘真的擋_計劃.md:187` 綁的是總路線 `done`,都不受影響。
- **四個拆 `test_files` 元組的地方**:`_tg_test_rules` 兩處、`_tg_renames`、`_tg_rb_compare` 我核對過,數量對。
  - `_tg_hit_cands` 沒解包元組,`_tg_redbase_cands` 只轉傳 `test_files`。
  - `_tg_pairs`、`_tg_call_parts` 加選填參數、預設照舊的做法沒碰到既有呼叫端(`scripts/lumos:20141` 的 `_tg_call_parts(stmt)` 不受影響)。
- **`tq_wiring_problems`**:`configs/ast-grep/kotlin-android/check.py` 只檢查型錄指到的代號在 `_TG_WHY` 裡,不受新增 `_TG_WHY_CS` 影響,spec 說的「方向相反、不用改」成立。
- **`t_tq_guard_skip_added`(S23 的 keeps 測試)**:`.cs` 不進 `_TG_SRC_EXTS`、新增 `cs` 種類不碰 Kotlin 路徑。`t_honest_tg_rb_entry_reads_src_exts` 照綠。
- **上一輪 blocking 的修補狀況**:
  - 斷言判讀改自寫、切方法改線性掃描器、抓不到逐句標語言,這三組在整合面的方向都對;唯一的缺口是上面第 4 條講的「句」單位。
  - 誠實層改逐檔判的方向對,但落地細節有第 1、2、7 條的缺口。
  - 第一版作廢連帶:第 3 條的標記寫法錯,其餘涵蓋。
- **hook 附帶的合約節點**:
  - ★INVARIANT★ `re-inject`、`guard kill`、`bound-tests` 三條都不在這份改寫的路徑上,不影響。
  - `Systems/pitfalls-code-loop.md` 的 ★RISK★ 沒有綁定到這次改的程式碼。

最嚴重 severity:major,blocking 共 3 條(第 1、2、3 條)。
