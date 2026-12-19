severity: minor

## i1 說明同步清單漏列幾處跟新行為矛盾的句子
severity: minor
blocking: 否 這些句子寫的是舊規則,漏改只會讓筆記跟程式對不上,不會讓實作做錯。
- spec 段落:〈範圍〉4
引句:「`cmd_evidence_pack` 與 `_evidence_pack_range` 的說明文字、指令說明」
- 清單只點名 [[Systems/證據包]] 的兩句,加上兩個函式的說明文字和「指令說明」。我搜了「範圍跟」「最前面」「兩端」「貼錯輪」這幾個字,下面這些地方還講著舊規則,清單沒列:
  - [[Systems/證據包]] 第 19 行那條 WHY,寫「核對證據包檔頭的 base 與 head 跟這次範圍相同」,綁著 `t_lens_evidence_pack_missing_note`。這條是帶測試的結構化行,比清單點名的兩句更重要。
  - [[Systems/派工鏡頭]] 第 51 行,同樣寫「檔頭 base 與 head 跟這次範圍兩端相同」,又寫證據包段「排在最前面」。鏡頭回 4 時掛鉤先放「沒附固定席」的說明,所以「最前面」在這條路上也不成立。
  - [[Systems/codex-harness]] 第 197 行,寫「檔頭 base 與 head 跟這次派工範圍兩端都對上才附」。
  - 舊計劃 [[Projects/證據包產生與派工注入_計劃]] 的 S12、S14。S12 寫「範圍兩端都對得上」,S14 寫「檔頭 base 與 head 跟派工範圍不同」。〈範圍〉4 只說補〈範圍〉1、S3 和預期值表。
  - `dispatch-lens --evidence` 的 help 寫「核對 sha256 與範圍兩端」。「指令說明」四個字可能涵蓋它,但沒點名。
  - `_lens_evidence_read` 的 docstring 寫「核對檔頭 base、head 跟這次派工範圍兩端相同」。
  - 手冊 lumos-code-loop 第 45 行寫「(範圍跟這一輪凍結 patch 相同)」。〈範圍〉4 只說「補」分段審查的寫法,沒說要把這句矛盾的舊句改掉。
  - 清單點名的「範圍跟凍結 patch 相同」不是原文。原文是「範圍跟那一輪凍結 patch 相同」,在 [[Systems/證據包]] 的〈怎麼用〉1。
- 佐證:
  - file: `/Users/enzo/harness/lumos-evidence-base/docs/lumos-toolchain-knowledge/Systems/證據包.md:19`
  - file: `/Users/enzo/harness/lumos-evidence-base/docs/lumos-toolchain-knowledge/Systems/派工鏡頭.md:51`
  - file: `/Users/enzo/harness/lumos-evidence-base/docs/lumos-toolchain-knowledge/Systems/codex-harness.md:197`
  - file: `/Users/enzo/harness/lumos-evidence-base/docs/lumos-toolchain-knowledge/Projects/證據包產生與派工注入_計劃.md:63`
  - file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:107585`
  - file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:87902`
  - file: `/Users/enzo/harness/lumos-evidence-base/skills/lumos-code-loop/SKILL.md:45`

## i2 range_mismatch 的原因句兩個讀者共用,改寫不能只顧派工端
severity: minor
blocking: 否 只是文字誤導,不影響判定。
- spec 段落:〈範圍〉3
引句:「祖先判斷回 1 或 git 失敗都照舊記 `range_mismatch`、不附」
- `_LENS_EVIDENCE_FAIL_REASONS["range_mismatch"]` 寫「證據包檔頭的 base、head 跟這次派工的範圍不同(貼錯輪,或沿用了上一輪的標記行)」。放寬之後有一種新情形它說不準。證據包比派工範圍寬(派工寫分段範圍 B..C、證據包是 A..C),或派工起點不是證據包起點的祖先時,這句講的「base、head 不同」看不出要怎麼改。
- 這張表的另一個讀者是記帳端。`_review_basis_after` 用 `_LENS_EVIDENCE_FAIL_REASONS.get(code)` 印「證據包判不了」。記帳端的規則是 head 等於派工單的 base_commit、base 是它的祖先,跟派工端的規則不同。
- 〈範圍〉4 沒有把這張表列進同步項。實作若只照派工端的新規則改寫這句,記帳端印出來的說明會跟它的判法對不上。
- 佐證:
  - file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:87849`
  - file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:25121`(`_review_basis_after` 引用同一張表)

## i3 祖先判斷沒要求先驗證證據包檔裡的 base,也沒要求它是終點的祖先
severity: minor
blocking: 否 在單人自用的威脅模型下風險低,但照字面實作容易做歪。
- spec 段落:〈範圍〉3
引句:「終點相同,而且起點相同、或派工範圍的起點是證據包起點的祖先」
- 現行 `_lens_evidence_read` 只做字串相等比對,檔頭的 base 不會碰到 git。新規則要把檔頭的 base 當 git 引數去跑 `merge-base --is-ancestor`。
- 記帳端的 `_review_basis_pack_range` 先檢查 base 是 40 碼十六進位、不等於 head、是 head 的祖先。派工端的新規則沒寫這幾道。
  - 檔頭 base 不是十六進位字串(清單、整數、`HEAD~3`、`--` 開頭的字)時,照字面會變成 git 引數或型別錯誤,落到 `internal`,而不是 `range_mismatch`。
  - 「多一行」要印證據包兩端的短編號,檔頭的值沒驗過就印進派工詞。
  - 只檢查「派工起點是證據包起點的祖先」,沒檢查證據包起點是終點的祖先。〈範圍〉1 自己說反向範圍不處理,所以 `C'..C`(起點比終點新)的證據包產得出來。只要派工起點是它的祖先就會被附上,附上的是顛倒的差異。
- 佐證:
  - file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:87899`
  - file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:24743`

## i4 「提醒:」那一行的印出時機,在實際呼叫順序下做不到
severity: minor
blocking: 否 只是實作時機沒寫清楚。
- spec 段落:〈範圍〉2
引句:「這一行在所有擋下判斷都過了之後才印(空範圍回 2 時不印)」
- 範圍檢查在 `_evidence_pack_range`,`--out` 的檢查(`out_too_long`、`out_outside_repo`、`out_conflict`)在它之後的 `_evidence_pack_out_check`。收集時還可能被中斷或出 `internal`。
- 提醒若放在 `_evidence_pack_range` 裡印,`--out` 不合格時照樣會印,但這時沒有任何證據包產出,跟「所有擋下判斷都過了之後」矛盾。
- 要印的分岔點短編號是 `_evidence_pack_range` 內部算的,它現在只回 `(b, h)`,所以要多回一格或另算一次。〈範圍〉2 沒寫印在哪裡,也沒寫分岔點怎麼傳出來。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:89975`(`_evidence_pack_run` 先範圍、再 `--out`、才收集)

## i5 證據包起點變窄後,記帳端 `file:` 依據的「沒被改過」判法會跟著變
severity: minor
blocking: 否 記帳依據判讀本來就只提示、不擋。
- spec 段落:〈範圍〉3 說明為什麼要放寬
引句:「放寬之後寫分岔點起算的範圍,兩樣都拿得到。」
- 記帳端的 `file:` 依據用證據包的 `doc["base"]..head` 當「改動表」,判斷引用的行有沒有被新增或修改。分段證據包的 base 是 B,第一段(A..B)新增的行會被當成「沒改過的既有碼」,審查員引它當依據也算成立。
- 派工範圍明明是 A..C,審查的是整條分支。設計沒提這個語意變化。〈實務隱患〉只講了新增告警那一欄拿起點那版當基準,沒講到記帳端的 `file:` 判法。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:24875`

## i6 分段審查時凍結 patch 的範圍沒定義,手冊現有步驟跟新寫法對不上
severity: minor
blocking: 否 流程走得通,但編排者會不知道 patch 該切哪一段。
- spec 段落:〈範圍〉4
引句:「證據包用分段範圍產、`LUMOS-IMPACT` 寫分岔點起算的範圍、產證據包時的提醒行要看」
- 手冊第 1 步的凍結 patch 是 `git diff <merge-base>..HEAD`,也就是整條分支(A..C)。分段審查時要不要改成 B..C,設計沒說,同時還要把「範圍跟凍結 patch 相同」那句拿掉。
  - 若 patch 維持 A..C:審查席讀得到第一段的碼,但證據包(密鑰逐條必答、新增告警)只涵蓋第二段。唯一的警告是產證據包時印在 stderr 的提醒,放背景跑時編排者要自己去看。
  - 若 patch 改成 B..C:`LUMOS-IMPACT` 的 A..C 就比 patch 寬,圖譜固定席會帶進第一段的節點。
- 兩種都能走通,沒有擋下或誤判,但手冊該明講是哪一種,不然兩個範圍的關係全靠編排者自己猜。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/skills/lumos-code-loop/SKILL.md:45`

## 已查過、無發現
- 派工掛鉤那一端(對照 i3 的原因表與順序描述)
  - `_lens_evidence_read` 只有 `_dispatch_lens_evidence` 一個呼叫端。記帳端 `_review_basis_pack` 只共用 `_lens_evidence_doc` 前半,有自己的範圍核對,不受放寬影響。
  - Codex 的 `dispatch-lens-arm` 路徑不帶 `--evidence`,不受影響。
  - 證據包段是在圖譜段之外另算、再用 prefix 併入,不進圖譜快取。快取鍵只含 base、head 與表態指紋,所以多一行不會被快取弄丟或重複。
  - 多出來的一行是證據包段內的短句,不受 `_LENS_TEXT_MAX` 的一半上限管(那只管「其他證據」小節),被截斷的風險低。
  - 鏡頭回 4 時順序是「沒附固定席的說明在前、證據包段在後」。掛鉤的 `_fail_note` 先、`_extra_text` 後,〈實務隱患〉1 的描述正確。
  - 回 4 時 `_lens_emit_with_extra` 把 `evidence_text` 放進 `lens_fail` 的 JSON,掛鉤 `_extra_text` 讀得到,所以 S5 成立。
- 範圍檢查改用 `_lens_trusted_ref`:它回的是 `merge-base(起點, 主線)`,起點在主線上時就是起點本身,所以「起點在主線上」的判斷可以用 `merge-base 等於起點` 取代,S6 的對照組不會變。
- 記帳端範圍規則(head 等於派工單的 base_commit、base 是它的祖先):分段證據包 B..C 配派工單 head C 是放行的,不會被擋下或誤判。
- 開關 `evidence_pack.gate` 在派工端讀的是派工範圍起點的分岔點(`_dispatch_lens_evidence`),分段時寫 A..C 讀到的是 A,被審分支關不掉,跟〈守衛面〉一致。
- 臨時目錄:這輪沒建臨時目錄,不需要刪。
