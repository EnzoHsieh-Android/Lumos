severity: major

## i1 派工鏡頭的 S5 預期值寫的東西,現行證據包段根本不印
severity: major
blocking: 是,這條預期值照字面寫完測試不可能過,實作者要嘛偷偷改證據包段的輸出格式,要嘛把驗收條款改掉。
- spec 段落:〈預期值表〉S5,連同〈驗收條款〉S5。
引句:「`evidence_text` 不是空的而且含證據包檔頭的終點編號」
- 具體情境:分段審查產出 B..C 的證據包後,測試跑 `lumos dispatch-lens --json`,要在 `evidence_text` 裡找到 C 的完整編號。
- 照字面會怎樣:`_lens_evidence_text` 只印來源狀態列、密鑰命中、其他證據三部分,完全不印檔頭的 base 或 head。測試只能靠「某條證據剛好帶了提交編號」才過,而且密鑰以外的條目沒有 commit 欄。
- 連帶問題:審查席從派工詞看不出這份證據包涵蓋哪個範圍。要讓 S5 成立就得改證據包段的格式,而證據包段的格式已有許多既有測試綁著。spec 沒把這件事列進範圍,也沒講這是不是想要的修法。
- 佐證:
  - file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:87946` 的 `_lens_evidence_text` 全函式沒有讀 `doc["head"]`、`doc["base"]`。
  - file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:87899` 的 `_lens_evidence_read` 只拿檔頭做 `range_mismatch` 核對,核對完不外露。

## i2 派工詞只有一個範圍欄:要分段證據包,就拿不到圖譜固定席
severity: major
blocking: 是,spec 沒講編排者要怎麼選。照字面做完,三個月後接手的人在每個分段審查都得二選一,而且選了證據包就無聲地丟掉合約筆記。
- spec 段落:〈實務隱患〉第一條,以及〈範圍〉3 的文件清單。
引句:「起點不在主線上的範圍,派工鏡頭自己照舊擋(它要讀筆記);鏡頭回 4 時回傳裡仍帶證據包段、掛鉤照附,這是既有行為。」
- 具體情境:
  - 編排者在派工詞寫 `LUMOS-IMPACT: B..C`,並貼 B..C 的證據包。證據包段附得上,但鏡頭回 4,整段固定席節點(★INVARIANT★ 合約行、出過事故的節點)沒有了。
  - 編排者改寫 `LUMOS-IMPACT: <分岔點>..C` 想拿固定席,證據包檔頭的 base 是 B,與派工範圍不同,`_lens_evidence_read` 回 `range_mismatch`,證據包整段沒附上,只剩一行「沒附上」。
  - 兩個機制共用同一個範圍欄,分段審查拿不到兩者並存的組合。
- 為什麼這是做出壞系統的風險:舊的繞法(用分岔點當起點出證據包)至少能與固定席並存。新設計讓「分段的證據包」與「合約筆記」互斥,而這份 spec 說鏡頭仍回 4 是「既有行為」,沒有把這個取捨寫進手冊。手冊目前教編排者寫 `<base>..<head 完整提交編號>`、並把同一個範圍用在兩處,沒有分段怎麼寫的指引。
- 佐證:
  - file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:88127` 到 `88138`,鏡頭範圍檢查回 4 之後直接結束,不讀 impact。
  - file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:87909`,`doc.get("base") != b` 就回 `range_mismatch`。
  - file: `/Users/enzo/harness/lumos-evidence-base/skills/lumos-project-notes/commands/06-代碼審與推送.md:7` 只教一種寫法。
- 該補的決定:分段審查時 `LUMOS-IMPACT` 與 `LUMOS-EVIDENCE` 各寫哪個範圍。如果要讓兩者並存,證據包的核對得改成「證據包範圍落在派工範圍內」。如果不並存,要寫明「選分段證據包就沒有固定席」。

## i3 鏡頭回 4 時審查席收到「範圍算不出來」的說明,而且證據包排在說明後面
severity: minor
blocking: 否,審查席仍拿得到證據包,影響只在誤讀與文件措辭。
- spec 段落:同 i2 引的〈實務隱患〉那一條。
- 具體情境:掛鉤在 rc 不為 0 時,先附 `FAIL_NOTE`,再附 `evidence_text`。審查席看到的是兩段:
  - 前一段是「LUMOS-LENS:這次沒附固定席節點(範圍 … 算不出來:base 不在這個專案的主線歷史上)」,後面還有教人去跑 `impact --diff` 手貼的尾巴。
  - 後一段才是證據包。
- 回答你問的問題:會收到那句「算不出來」。它的前半句限定在「固定席節點」,但「範圍算不出來」這個說法對只讀字面的審查席容易讀成整個範圍都不可信。沒有任何一句講「證據包仍有效、涵蓋 B..C」,證據包段本身也不印範圍(見 i1)。
- 文件對不上:`Systems/證據包.md` 與手冊都寫「證據包段放在派工附加內容最前面」,rc 非 0 時實際上說明在前。spec 把這叫「既有行為」,但沒要求同步這句。
- 佐證:
  - file: `/Users/enzo/harness/lumos-evidence-base/scripts/hooks/claude/dispatch-lens-hook.py:624`,`_note = _fail_note(...)`,後面用 `"\n\n".join(x for x in (_note, _extra) if x)`,說明在前。
  - file: `/Users/enzo/harness/lumos-evidence-base/scripts/hooks/claude/dispatch-lens-hook.py:87`,`FAIL_NOTE` 的字面。
- 這個說明有一個不影響證據包的好處:掛鉤在 rc 4 時仍會讀 `evidence_text`,所以 S5 的走法本身通得過。

## i4 起點在分支上時新增告警的提醒只印在標準錯誤,審查席與證據包檔都看不到
severity: minor
blocking: 否,spec 已承認這個風險並說明證據包不產生放行,影響是漏看,不是壞系統。
- spec 段落:〈範圍〉2、〈實務隱患〉第四條。
引句:「新增告警那一欄在分段範圍下拿起點那版當比較基準(見〈為什麼〉);放行時的提醒行會講。」
- 具體情境:手冊與 `Systems/證據包.md` 都教編排者把 `evidence-pack` 放背景跑。「提醒:」那一行落在背景工作的標準錯誤,多半沒人讀。檔格式「不變」(〈範圍〉2 明寫),所以審查席無從知道這份證據包是分段版、新增告警那欄的比較基準是分支自己的版本。
- 具體後果:分支在 B 之前把 `lint_new.gate` 放寬成 `off`,B..C 的證據包 lint 那列就記成沒檢查,與整條分支的版本不同。編排者沒看到提醒,審查席也看不到。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:55315` 的 `_lint_new_verdict` 從範圍起點算「放寬前」。
- 該補的決定:至少讓提醒進證據包來源狀態列的詳情(那一列本來就會顯示給審查席),或在派工詞的標記行旁多一行。

## i5 〈範圍〉3 列的是不存在的句子,真正互相矛盾的句子沒列
severity: minor
blocking: 否,屬說明同步,推送前的筆記檢查與回頭重讀會再擋。
- spec 段落:〈範圍〉3。
引句:「[[Systems/證據包]] 的說明與指令說明(lumos-project-notes 的代碼審與推送那一份、lumos-code-loop 手冊)裡「起點不在主線回 4」的句子改成新的說法」
- 查證:`Systems/證據包.md`、`commands/06-代碼審與推送.md`、`skills/lumos-code-loop/` 底下沒有任何「證據包起點不在主線回 4」的句子。真正寫死這件事的地方只有:舊計劃的 S3 條款與預期值表那格、舊計劃〈範圍〉1、`cmd_evidence_pack` 與 `_evidence_pack_range` 的 docstring。
  - file: `/Users/enzo/harness/lumos-evidence-base/docs/lumos-toolchain-knowledge/Projects/證據包產生與派工注入_計劃.md:38`,寫的是「範圍跟那一輪凍結 patch 相同(代碼審是 merge-base..HEAD 的完整範圍,不是修補差異)。範圍檢查照 `dispatch-lens`:…base 不在主線回 4」。這是〈範圍〉1,不是 spec 說要補的 S3 與預期值那格,spec 沒列到。
  - file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:89975` 與 `90012`,兩個 docstring 寫著「範圍檢查照 dispatch-lens」。
- 真正跟新設計矛盾的句子反而沒列進〈範圍〉3:
  - file: `/Users/enzo/harness/lumos-evidence-base/docs/lumos-toolchain-knowledge/Systems/證據包.md:49`,「範圍跟那一輪凍結 patch 相同」。
  - file: `/Users/enzo/harness/lumos-evidence-base/skills/lumos-code-loop/SKILL.md:45`,凍結 patch 固定寫 `<merge-base>..HEAD`,沒有分段怎麼凍結的說明。
- 還需要同步的:`Issues/起點不在主線時證據包產不出來.md` 的〈現在怎麼繞〉段。

## i6 測試綁定有洞:S3 的「其餘不動」做不到,S6 的綁定測試驗不到它宣稱的事
severity: minor
blocking: 否,屬測試品質,實作時會自己踩到並修,不影響設計走向。
- spec 段落:〈驗收條款〉S3 的括號說明與 S6。
引句:「這兩條斷言照新規則改寫,其餘不動。」
- S3 部分:現有 `t_evidence_pack_range_edges` 只有「從主線分出去的 side」那一組。S3 新增的「兩端同一個跟主線沒有共同祖先的提交回 4」現有測試沒有,要新增孤兒分支案例。另外 `side..head` 改成回 0 後會寫出 `_EVP_OUT`,後面「只改 README」那段用同一個 `_EVP_OUT` 重跑,內容不同就會撞 `out_conflict`,測試得換輸出檔名。
- S6 部分:`t_evidence_pack_fields_no_snippet` 驗的是檔內欄位,沒斷言標準錯誤沒有提醒,也沒斷言與改前輸出相同。S4 的對照組(A..C 沒有「不在主線」字樣)才真正守住這件事。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/test_lumos.py:198550` 到 `198590`、`198523` 到 `198547`。

## 已讀,無發現
- 〈範圍〉1 的程式改法:`_lens_trusted_ref` 的原因碼(no-mainline、no-common-ancestor、git-failed)正好對上 S2 兩組輸入。空樹起點在更前面的 `_git_commit_exists` 就擋掉。
- 開關讀分岔點那一版:`_evidence_pack_config` 已是這樣,放寬後「被審分支自己關不掉證據包」仍成立(S5 對照組的邏輯正確)。
- 記帳端 `--evidence`:`_review_basis_pack_range` 只要求 head 等於派工單的 base_commit、base 是 40 碼且為 head 的祖先,不要求 base 在主線,分段證據包過得了。依據判讀拿 `doc["base"]..head` 判「這行有沒有被改」,分段下語意合理。
- 沒有別的呼叫端依賴「證據包起點在主線上」。
- 舊計劃沒有簽核或預期值簽名,改它的 S3 與預期值格不會讓簽章失效。舊計劃 S3 與新計劃 S3 綁同一支測試,重跑規格閘時,測試改寫後會是綠的。
- 自動附加的節點:
  - `Systems/證據包`:派工鏡頭核對檔頭與範圍相同的 WHY 不受影響,因為分段證據包檔頭本來就等於派工範圍。
  - `Systems/證據包`:開關讀可信版本的 WHY 不受影響,S5 反而驗證它。
  - `Systems/證據包`:「範圍跟凍結 patch 相同」那句受影響,見 i5。
  - `Issues/起點不在主線時證據包產不出來`:本設計正是它的修法,條件「筆記仍從主線版讀、範圍照給」相符。

最嚴重的等級是 major,blocking 共 2 條(i1、i2)。
