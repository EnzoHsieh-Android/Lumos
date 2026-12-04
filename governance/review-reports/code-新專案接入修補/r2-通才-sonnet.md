severity: minor

我逐 hunk 讀完 r2-snapshot.patch,並在自己的 clone 上跑了相關測試和實際指令。沒有發現 major 或 blocker。以下 5 條都是 minor,全部不擋推送。

## Findings

1. 第一次 init 若專案已有同路徑的檔,會退回「補齊缺的」說法,而且悄悄覆蓋使用者自己的 hook
severity: minor
blocking: 否
引句:「fresh = not any((root / rel).exists() for rel in _VENDORED_ALL)   # 專案裡一支工具檔都沒有=第一次裝」
file: `scripts/lumos:37845`
失敗場景:
- 全新 git repo 已有自己的 `scripts/hooks/pre-commit`(慣用路徑),執行 `lumos init --no-pull`。
- `fresh` 被判成 False。實測輸出「補齊缺的 33 支工具檔 → scripts/lumos, …」和「換新 1 支工具檔 → scripts/hooks/pre-commit」。
- 這等於 Issue T3 要消除的狀況(第一次裝卻像在補洞)在這種專案仍然存在。
- 使用者原本的 pre-commit 內容已被來源版覆蓋。
- 覆蓋本身是舊行為,新訊息至少點名了它。
- 判「第一次裝」比較準的訊號是工具檔指紋清單還不存在,而不是任一路徑存在。

歸屬:有證據的修復不完整。
- 修前(ef8f2072)沒有分「裝入」或「補齊」,一律印「補齊 installer 漏的 N 檔」,所以第一次裝也被唸成補洞。
- 修後(2f7378c2)同一現場印「補齊缺的 33 支」。
- 乾淨 repo 的現場,修後印「裝入工具檔 3 支」(測試 `t_vendor_message_first_init_vs_refill` 通過),所以只有路徑撞名的情況沒修到。

2. 新專案開 session 時的全域入口 hook 仍叫人跑 `lumos install --force`
severity: minor
blocking: 否
引句:「細節與修法:lumos enforcement(多半是在專案根跑 lumos install --force)」
file: `scripts/hooks/claude/lumos-entry-hook.py:191`
失敗場景:
- 這支 hook 在全域 hook 清單內(`_GLOBAL_CLAUDE_HOOKS`),所以每個新專案一開 session 就會看到這句。
- 這句正是 Issue T2「install --force 照做仍接不上」的同一句話。
- 本次只改了 `cmd_enforcement` 和 `cmd_install`,入口提醒沒改。使用者第一眼看到的仍是舊建議。
- 它同時指向 `lumos enforcement` 看細節,所以只算誤導,不算錯。

歸屬:有證據的原有漏查(上輪沒人看的角落)。
- 查證命令:`git grep -n "多半是在專案根跑 lumos install --force" <commit> -- scripts/hooks/claude/lumos-entry-hook.py`。
- ef8f2072 和 2f7378c2 兩版都在第 191 行,結果相同。

3. enforcement 的「兩道掛鉤都 inactive」條件,拿掉 pre-commit 那半邊測試照綠
severity: minor
blocking: 否
引句:「if _cmd and _st.get("git-pre-commit") == "inactive" and _st.get("git-pre-push") == "inactive":」
file: `scripts/lumos:41774`
失敗場景:
- 我在複本上把條件改成只看 `git-pre-push`,跑 `enforcement_suggest`、`install_hints`、`wire_suggestion` 三組,結果 12、6、5 全過。
- `t_enforcement_suggestion_follows_each_condition` 的對照組只拆掉 pre-commit(pre-push active)。這只能抓到「去掉 pre-push 子句」,抓不到「去掉 pre-commit 子句」。
- 缺的案例是 pre-push inactive、pre-commit active、同時專案層沒接上。
- 這是覆蓋面缺口,所以不升級。

歸屬:有證據的修復補測試時留下的缺口。
- 修前沒有這個條件。
- 修後有條件,但單邊拿掉沒有測試紅。

4. 「來源 repo 本身不提示」的排除分支是死碼,而且被配對案例宣稱已測、實際沒測
severity: minor
blocking: 否
引句:「if root.resolve() == Path(__file__).resolve().parent.parent:」
file: `scripts/lumos:36567`
失敗場景:
- 我把這個分支改成 `if False:`,`install_hints` 的 6 個測試照綠。
- 在來源 clone 內跑 `lumos install`,改前改後「還沒接上」都是 0 次。
- 原因是來源 repo 自己就有圖譜、`scripts/lumos`、`CLAUDE.md`,`_project_wire_cmd` 本來就回 None。
- `r2-behavior-cases.json` 的 preserve 案例寫著「工具來源 repo 本身不提示」,但 `t_install_hints_init_in_uninit_repo` 只造了 raw、wired、plain、half 四種現場,沒有來源 repo。
- 代價是多一個永遠沒被測到的分支,以及一則靠不住的測試聲明。

歸屬:有證據的修復新增(r1 修補引入),修前版本已有此段,r2 未動它。

5. 新增的筆記行把「代碼審 r1」這種審查輪次寫進筆記
severity: minor
blocking: 否
引句:「只建圖譜的專案照做會原地打轉,代碼審 r1)」
file: `docs/lumos-toolchain-knowledge/Systems/lumos-cli-lifecycle.md:50`
失敗場景:
- 專案 CLAUDE.md 寫「過程紀錄(哪天做了什麼、第幾輪折了什麼)不寫進筆記,留在 git 與審查卷證」。
- 這行(以及 Issue 修法段的「代碼審 r1 抓到」)正是第幾輪折了什麼的過程紀錄。
- 後續讀者得不到「這條規則為什麼成立」,只會多一個過期的輪次代號。
- 既有筆記裡這類寫法很多,但新增行仍字面違反那條規則。

歸屬:未判定(只有修後版本的新增行可看,與修復效果無關)。

## 三問

**① 原問題的修復效果有何行為證據?**

案例一:只建圖譜的專案,enforcement 該給哪句指令。
- claim:只建了圖譜(沒有 `scripts/lumos`、沒有 `CLAUDE.md`)的專案,enforcement 要指到真的接得上的那句。
- input:空 git repo 加 `docs/h-knowledge/Systems/`。
- expected:給 `lumos init --force`。
- case_source:`r2-behavior-cases.json` G1 repair,`t_wire_suggestion_actually_wires_half_project`。
- before(ef8f2072):`lumos enforcement` 印「…沒有圖譜或 CLAUDE.md…」並建議 `lumos init`。不帶 --force 的 init 在既有圖譜上只刷紀律區塊,所以接不上。
- after(2f7378c2):印「沒有工具檔 scripts/lumos、沒有 CLAUDE.md…」並建議 `lumos init --force`。
- 測試:`t_wire_suggestion_actually_wires_half_project` 5 個檢查全過,照建議跑完後 `scripts/lumos` 真的裝進來。

案例二:安裝訊息分第一次、補檔、一致三種。
- 乾淨 repo 第一次 init,印「裝入工具檔 3 支」,`t_vendor_message_first_init_vs_refill` 8 個檢查過。
- 對已接上的專案再跑一次 `init --force`,印「工具檔都跟來源一致」。
- 路徑撞名的例外見 finding 1。

案例三:install 在未接上的專案根印提示。
- 我在 raw git repo 的子目錄跑 `lumos install`(用拋棄式 HOME),stderr 出現「⚠ 這個專案還沒接上(…,沒有圖譜):… lumos init」,stdout 沒有,rc=0。

**② 修補處的正常、錯誤與相鄰呼叫路徑是否仍成立?**
- 我跑過的測試子集都過:`install_hints`、`wire_suggestion`、`enforcement`(80 過)、`anchor`(74 過)、`nodehome_new`(16 過)、`newsys`、`vendor_message`、`doctor_stack_skips`、`lint_new_no_config`。
- 修改的 5 篇筆記和 `Issues/新專案跑install不會提示要init` 跑 `lumos lint` 都是 0 問題。
- `anchor verify` 讀的是基準線檔裡的條目,所以只動清單的 `anchor approve` 不影響它。
- `_VENDORED_ALL` 與 `ANCHOR_FILES` 差集只有 `scripts/test_autonomous_loop.py`,消費專案的錨點集合只少掉這一支。
- 沒有程式去解析被改掉的安裝訊息字串(我搜過全 repo,只剩測試和說明文件)。
- 相鄰路徑的缺口只有 finding 1(路徑撞名)和 finding 2(入口 hook 沒跟上)。

**③ 新發現的同一案例,修前、修後各是什麼結果?**
- finding 1:修前印「補齊 installer 漏的 N 檔」,修後印「補齊缺的 33 支」加「換新 1 支 → scripts/hooks/pre-commit」。兩版都覆蓋使用者的 hook。
- finding 2:兩版入口 hook 第 191 行完全相同,行為相同。
- finding 3、4:兩版都沒有案例抓到;我的變異只在修後版本做,所以只能證明修後測試抓不到。
- finding 5:只存在修後版本。

## 圖譜鏡頭
- 固定席的 7 條 `★INVARIANT★`(lifecycle、cli-read、bound-tests-gate、guard-kill、design-loop)和 3 條 `★RISK★`(pitfalls-code-loop、loop-convergence-recording、reversibility-governance-ledger)逐條判。
- 本次沒有動到它們的約束對象:re-inject 區塊邊界、search 預設排除 superseded、bound-tests rc、guard kill rc、處置閘、帳本寫入。
- `init --force` 會走既有的 `_reinject_all`,`t_reinject_preserves_outside` 保護的 sentinel 外內容沒被改。
- 被刪掉的 lifecycle `KEY:vendor 結尾 diff 自癒…(installer 漏檔的安全網)` 已由新的 WHY 行(訊息分三種)接手,沒有遺失的行為約束。

## pitfalls manifest
- 表態記錄裡的 `py-*` 全標 `na`。我看到的新增程式碼確實都是同步、單次執行,只多了一次 `git rev-parse`(帶 10 秒逾時),宣稱成立。
- 我沒有重跑 ruff。

## 未驗範圍
- Windows 路徑、`install` 在真實家目錄的寫入(我只用拋棄式 HOME)、併發(題目範圍外)。
- 沒跑不帶 -k 的全套,也沒跑 `doctor` 全套。
- `_nodehome_is_skeleton` 的邊界(CRLF、BOM)我只讀沒變異,沒有實測。

severity: minor
