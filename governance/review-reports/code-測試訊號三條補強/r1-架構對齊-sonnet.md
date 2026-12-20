severity: major

我只讀了 diff 和對照檔,沒有改任何東西。派工詞要我檢查的鎖檔 `…ae25f381….json.warming` 不存在(`cat` 回 No such file),所以我沒有動鎖,直接照派工詞審查。

## 問 1:分層與依賴方向

**對齊。**
- 新碼全部放在 `scripts/lumos` 的 test-guard 單一測試判讀區,位置緊接 `_tg_not_run` 之後。
- 呼叫鏈是 `_tg_fn_findings` → `_tg_conditional` → `_tg_cond_*` 小函式。它們用的 `_tg_statement_spans`、`_tg_is_infix`、`_rg_bracket_map`、`_TG_NONSPACE`、`_TG_MAX_STMTS`、`_TG_MAX_STMT_CHARS`、`_TG_EXPECTED_ANN` 都是既有物件,沒有跨層直呼。
- 對照:
  - file: `scripts/lumos:69986`(`_tg_is_infix`)
  - file: `scripts/lumos:65888`(`_rg_bracket_map`)
  - file: `scripts/lumos:68895`(`_TG_MAX_STMTS`)
- 規則 id 有同步登進 `_TG_WHY`、`_TG_SINGLE_VERSION_RULES`、`_TG_LIMITS`、`HELP_WHEN` 和 argparse 說明,跟鄰居一致。
- 測試端 `t_tq_guard_conditional_assert` 直接呼叫 `_tqn_hits` 和 `_tqn_fn`,跟 `t_tq_guard_dangling_assert` 同一套做法。
- 只有一處分層上不一樣,見 a4:檔級旗標改走函式 dict。

## 問 2:命名與錯誤處理

**大致對齊,有兩處小差異。**
- 命名對齊:
  - 新函式用 `_tg_cond_` 前綴,常數用 `_TG_COND_` 前綴。
  - 規則 id 是 `tq/conditional-assert`,跟 `tq/dangling-assert` 同一形狀。
  - 測試名是 `t_tq_guard_conditional_assert`,對上 `t_tq_guard_dangling_assert`。
  - C# 的 `t_csharp_t5_*` 對上 `t_csharp_t4_*`。
- 錯誤回傳對齊:回傳 bool 或 `None` 表示「不判」,沒有丟例外,跟 `_tg_dangling` 等一致。
- 差異見 a3、a5、a6。

## 問 3:第二種做法

有兩條 major,另有三條 minor。見下。

---

**a1** — 測試切範本與文件段落,另寫了一套手切字串的函式
- 新增 `_tsig_between(text, start, stop)`,用 `text.find` 切字串,不看圍欄。它切 Kotlin 範本 T4 的方式是 `"## T4 "` 到 `"\n## T5 "`。
- 專案已有圍欄感知的切法:`_kt_template_sections(m, text)`(它的 docstring 寫「不另外手切字串」,出自先前一輪的架構席 F1),還有 `_cssec_md_section`。同一份 diff 的 `_t4_section` 和 `_t5_section` 就用了後者,並在測試裡釘了「框內 `##` 行不截斷」。
- 所以同一份 diff 裡有兩套切法。接手的人要猜「圍欄裡的 `## T5` 字樣會不會截斷」,新的那套會截斷。
- 範本小節的切法應統一走 `_kt_template_sections`。文件裡「- **屬性測試**」這類條目沒有標題,可以保留 `_tsig_between`,但範圍要限縮。

引句:「t4 = _tsig_between(d["kt_tpl"], "## T4 ", "\n## T5 ")」
severity: major
blocking: 是
依據: file: `scripts/test_lumos.py:143809`(`_kt_template_sections`)、file: `scripts/test_lumos.py:157108`(`_cssec_md_section`)、file: `scripts/test_lumos.py:144040`(`t_kotlin_test_templates_content_guards` 用 `_kt_template_sections` 取小節)

**a2** — Kotlin 範本把「反例」寫成一個 `### 測試:` 小節
- 新增的「`### 測試:並行請求只看最終狀態(反例)`」本身標明「反例,不要照抄」,卻放在〈測試〉命名空間,還帶完整可跑的測試類別。
- 鄰居的規則是:
  - 〈測試:<名>〉是要照抄的,檔頭步驟 3 寫「照抄〈測試〉」。
  - 不該照抄的東西只放〈好寫法〉〈壞寫法〉,檔頭寫明它們是被測程式。
- `t_kotlin_test_templates_content_guards` 把 `測試:` 開頭的小節都當成會被收證的測試,逐一過 Turbine 檢查。
- 同一個需求,C# 版把「只看最終狀態」的對照測試放進工具鏈夾具(`_T5_FIX_FINAL_ONLY`,註明「不進範本」)。Kotlin 與 C# 兩邊做法不同。
- 影響:Kotlin 範本多了一種「看起來是測試、其實不該抄」的形狀,之後接手的人要猜哪些〈測試〉能抄。

引句:「### 測試:並行請求只看最終狀態(反例)」
severity: major
blocking: 是
依據: file: `skills/kotlin-idioms/test-templates.md`(基準版 `3e2c24da3` 的 T4 各小節:〈測試:OkHttp 4〉〈測試:OkHttp 5〉〈測試:Ktor〉都是可照抄的版本,見第 3 步「照抄〈測試〉」);file: `scripts/test_lumos.py:144040`

**a3** — 失敗字樣與中綴起點各多一條新正則
- 新增的 `_TG_COND_FAIL` 認 fail、error、TODO、throw。`_TG_COND_INFIX` 另寫了一條前後環視的 `should[A-Z]`。
- 鄰居已有:
  - `_TG_FAIL_CALL`(只認 fail)。
  - `_tg_self_compare` 裡 `has_fail` 的 `\bfail\s*\(`。
  - `_TG_INFIX_RE`(`\bshould[A-Z]\w*\b(?!\s*=)`)。
- 新規則有理由要認更多字樣,但沒有跟既有兩條共用或互相指認。目前「失敗字樣」有三處定義、「should 起點」有兩處定義,之後改一處要記得改另外幾處。
- 影響:有分歧風險,但結構本身是對的,所以判 minor。

引句:「_TG_COND_INFIX = re.compile(r"(?<=[\s.])should[A-Z]\w*(?=[\s({])")」
severity: minor
blocking: 否
依據: file: `scripts/lumos:69131`(`_TG_INFIX_RE`)、file: `scripts/lumos:69402`(`_TG_FAIL_CALL`)、file: `scripts/lumos:70020`(`has_fail`)

**a4** — 「檔有超長行」這個檔級旗標走了新的通道
- 鄰居把檔級狀態放在 `test_files` 元組的 `kt` 欄位,再傳給 `_tg_fn_findings(path,k,f,kt,spans)`。
- 這份 diff 改成:
  - `_tg_test_file` 多一個 `long_line` 參數,把 `f["long_line"] = True` 寫進每支函式 dict。
  - 呼叫端 `_tg_analyze` 為此把呼叫拆成 if/else 兩行。
- 同一個「檔級旗標」有兩條傳遞路徑(`kt` 和函式 dict)。

引句:「                f["long_line"] = True」
severity: minor
blocking: 否
依據: file: `scripts/lumos:69886`(`test_files.append((path, b, h, fb, fh, kt))` 的 `kt` 通道;行號是 patch 前版本的近似位置,⚠ 編排者可再核)

**a5** — 條件斷言的候選在迴圈外單獨處理
- 鄰居四條規則走同一個 `for rule, hits in (...)` 迴圈,身分是「函式鍵 + `\x00` + 那一句原文」。
- 這條沒有進迴圈,另寫 `if _tg_conditional(...)`,身分固定為 `\x00conditional`,行號固定是測試開頭。
- 為此還加了 `spans0` 暫存。docstring 開頭仍寫「四條新規則的身分是…」,沒有一起改成五條。
- 這是合理的特例(它沒有「那一句原文」可用),所以只是形狀不一致。

引句:「if _tg_conditional(f, spans0):」
severity: minor
blocking: 否
依據: file: `scripts/lumos:70176`(`_tg_fn_findings` 內 `for rule, hits in (("tq/dangling-assert"…` 迴圈,行號為近似)

**a6** — 新〈壞寫法〉小節的標題少了前綴編號
- 鄰居的〈壞寫法〉小節帶型錄列編號,例如「壞寫法:API-21 沒加鎖」「壞寫法:API-26 204 宣告成有 body」。
- 新的是「壞寫法:庫存沒加鎖」「壞寫法:庫存售完丟例外」,沒有編號。
- 如果這組在型錄沒有對應的列,就該在小節開頭說明。

引句:「### 壞寫法:庫存售完丟例外」
severity: minor
blocking: 否
依據: file: `skills/kotlin-idioms/test-templates.md`(基準版 `3e2c24da3` 第 2849、2887、2925、2954 行的〈壞寫法:API-…〉標題)

---

**其他沒有對不齊的地方:**
- C# T5 一節的結構(使用前提 / 程式碼 / 怎麼證明它有用)和 T4 同形。
- `t_csharp_t5_concurrency_shape` 跟 `t_csharp_t4_recon_shape` 同一套寫法:用 `_cssec_md_section` 切節,圍欄用 `_kt_fence_blocks` 取,並且做了「各改壞一次」。
- dotnet 實跑也用同樣的環境變數開關門檻,預期值表也同形。
- 這些都不列。

不對齊共 6 條,其中 major 2 條。a1、a2 是我的判斷,依據是 diff 與上面引的鄰居檔案;a4、a5 的行號是近似值,已標 ⚠,請編排者再核。
