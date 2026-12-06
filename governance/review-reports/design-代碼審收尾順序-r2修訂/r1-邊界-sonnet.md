severity: major

**F1 盲判逐格合併:仲裁沒有記它是對哪一張第一盲判判的,換來源分支或拿掉 `carried_from` 後,舊仲裁會悄悄配到另一張第一盲判上**
severity: major
blocking: 是(這個資料流寫進帳後就不可逆,而且正是做法 17 自己說要防的配錯對象)
spec 段落:做法 17、S25、S26、〈回滾〉「修訂後在目標分支寫進帳的仲裁……還原後不算數」。
引句:「仲裁先取目標分支的、目標分支沒有才取後備那格的」
問題:S25 讓目標分支把仲裁寫在「來源分支的第一盲判」上,寫進帳的 `role=arbiter, branch=目標` 只有票,沒有記對的是哪一張第一盲判。之後有三條路會讓這張仲裁配到別的第一盲判。
- (a) 表態重產時不帶 `--carry --branch` 或改指向別的來源分支。`--carry` 只在 `_prev.get("carried_from")` 還在時才保留該欄,否則就掉了。
- (b) 回滾:spec 自己寫「帳只追加,不用刪」,回滾後 `code-loop check` 要目標分支重判第一盲判。
- (c) 目標分支之後補寫自己的第一盲判。
上面三條路之後,fold 讀帳時只看 role,舊仲裁會自動附到新的第一盲判。目標那格有第一盲判時,規則是「整格照用目標分支的」,所以那張舊仲裁會和目標新寫的第一盲判一起被採用。做法 17 的括號講後備仲裁配到目標自己的第一盲判「意思就變了」,這條路徑照樣造出同樣的錯配。預期值表沒有涵蓋這個形狀。
佐證:
- `file: `/Users/enzo/harness/lumos-finish-order-r2/scripts/lumos:80377-80383`,`_kt_bj_fold` 只按 role 折。
- 實跑結果:`_kt_bj_fold([arbiter(適用,沒照做), first(適用,照做)])` 回 `{'S1': {'D-1': {'arbiter': {... 'followed': False}, 'first': {... 'followed': True}}}}`,先到的仲裁和後到的第一盲判被併成同一格。
- `file: `/Users/enzo/harness/lumos-finish-order-r2/scripts/lumos:88831-88847`,`_disp_carried_from_apply` 只驗來源分支有表態紀錄,沒有鎖定票。
- `file: `/Users/enzo/harness/lumos-finish-order-r2/scripts/lumos:80750-80752`,`_kt_bj_validate` 只驗該格有沒有 first,不驗配的是誰的 first。

**F2 無遠端放行出口的回傳形狀會先撞到既有的 `mb == head_sha` 分支**
severity: minor
blocking: 否(不改帳的資料,實作時依 spec 另插一條即可;風險在於照字面實作會得到 tier standard)
spec 段落:做法 15。
引句:「check(`_codeloop_guard_verdict` 不帶範圍那段)看到原因句是這個常數時」
問題:spec 讓 `_codeloop_default_range` 回 `(版本本身, None, 原因句)`,起點等於 `head_sha`。現行 `_codeloop_guard_verdict` 先判 `if mb and mb == head_sha`,直接回 `tier standard`,並用 `_dnote` 當 reason。spec 要求「不走 tier standard」,卻沒寫新判斷要插在這個分支之前。照現有結構實作,新出口永遠被舊分支吃掉,不會記 fail-open,tier 也不是 unknown。S21 的預期(`gate=code-loop kind=fail-open`、不印「merge-base == HEAD」)只能靠測試事後抓,條款沒點明順序。
佐證:`file: `/Users/enzo/harness/lumos-finish-order-r2/scripts/lumos:88263-88267`。

**F3 「沒有遠端但找得到主線,照舊從分岔點算」對沒有共同祖先的本機 main 不成立**
severity: minor
blocking: 否(只是宣稱比程式窄,不會漏擋;而且是往放行的方向)
spec 段落:〈範圍 1〉做法段「完全沒有遠端時本機放行」、S22 第 2 列。
引句:「沒有遠端但找得到主線(在功能分支上、本機有 main/master)照舊從分岔點算」
問題:在孤兒分支(與本機 main 沒有共同祖先)上,`merge-base --all` 找不到分岔點,走 `_push_no_mainline` 的全零路徑,回空樹。起點是空樹加上沒有遠端,新出口會成立,於是放行。這和「找得到主線就從分岔點算」不一致,S22 只測有共同祖先的功能分支。
佐證:無遠端、孤兒分支 `orph`、本機有 main。`_codeloop_default_range('.', tip, 'HEAD')` 回 `('4b825dc642cb6eb9a060e54bf8d69288fbee4904', '4b825dc…..HEAD', None)`,即從空樹算。
`file: `/Users/enzo/harness/lumos-finish-order-r2/scripts/lumos:74496-74505`。

**F4 沒有遠端放行後,`code-loop pass` 不會要求表態,第一次推送才整段要求,和收尾順序「表態在 pass 之前」對不上**
severity: minor
blocking: 否(使用者已裁定放行,且 pass 之後表態寫的是簿記帳,不會讓留痕過期;問題只是訊息沒接上)
spec 段落:做法 15。
引句:「推送閘第一次推送照舊從空樹算」
問題:`_codeloop_pass_mech` 用 `_codeloop_guard_verdict(mech_only=True)`,新出口放行時,新增告警與表態兩道整個空過。使用者可以在沒表態、沒盲判時記下 pass,推送時才被要求整段表態。這個擋下訊息沒有任何收尾順序提示,`_disp_expired` 為假。放行原因句只講怎麼用 `--diff` 預判,沒講「不預判就會在第 ⑧ 步回頭補第 ④ 步」。spec 的〈用詞〉順序是 ④ 先於 ⑥。
佐證:
- `file: `/Users/enzo/harness/lumos-finish-order-r2/scripts/lumos:77982-77983`。
- `file: `/Users/enzo/harness/lumos-finish-order-r2/scripts/lumos:89188-89189`,hint 只在表態過期時印。

**F5 回哪一步的單一規則只管「第 ④ 步之後」,第 ② 步之後、第 ④ 步之前再改碼沒有規則**
severity: minor
blocking: 否(推送前 `reread-check` 會擋,不會漏過,只是 hint 前後不一)
spec 段落:〈用詞〉收尾順序、做法 16。
引句:「第 ④ 步之後(含第 ⑤ 步折入)又改了非簿記檔,回第 ② 步往下走」
問題:做完第 ② 步、在第 ③ 步(解 rebase 衝突、順手改碼)或在 ② 與 ④ 之間改了非簿記檔,不在「④ 之後」,也不是「只壓提交、沒改檔」。規則沒涵蓋這個形狀。做法 16 又把兩句併成一句、刪掉原本的「第 ① 步改的那類」,等於這個邊界從文字上消失。推送時 `reread-check` 會擋並印第 2 步,文字和擋下訊息對不上。
佐證:`file: `/Users/enzo/harness/lumos-finish-order-r2/scripts/lumos:44183-44187` 現行 hint 的兩句。

**邊界逐項實測(無問題的不另編號)**
- SHA-256 repo:`_ZERO_SHA_RE` 吃 64 個 0,`_push_range_start` 回 `_EMPTY_TREE_SHA`,`_codeloop_default_range` 再換成 `_drift_empty_tree`。新條件「起點等於 `_EMPTY_TREE_SHA`」對 SHA-256 成立,S21 第 3 列可行。
- 手造殘餘 `refs/remotes/origin/main` 加 `branch.main.remote=origin`、`git remote` 為空:`_lens_default_remote` 回 None,殘餘 refs 被完全忽略,起點是空樹。判成「無遠端」符合 spec,沒有誤判有遠端。
- `branch.main.remote=.`:`main@{upstream}` 解成本機 main 自己,走「頂端已在主線」放行,不經空樹分支,新出口不受影響。
- `git remote` 跑失敗:`_lens_git` 回 None,spec 與 `_codeloop_pass_choice` 方向相反,是 spec 自己寫明的;該方向合理。
- 只有 develop:`_local_mainline_extras` 只認 main/master,找不到主線、空樹,新出口成立,與 S21 第 2 列一致。
- 分離 HEAD:`_codeloop_default_range` 先走 `_codeloop_default_base`,不到空樹分支,新出口碰不到。spec 寫「照舊」,但無遠端、分離 HEAD、沒有主線時是舊的 `merge-base == HEAD` 靜默放行,沒記 fail-open。這是既有行為,不算新洞。
- 步驟號:`_finish_order_hint(step)` 的 step 只被印出,不用來索引,spec 傳的 1、2、4、6 邊界沒問題。S24 的 `_finish_order_hint(5)` 目前沒有任何呼叫端會傳 5,屬於測試獨有的路徑。

**實務隱患逐類**
- 守衛面:F1(仲裁錯配)與 F4(pass 空過兩道)。其餘形狀無新洞,理由是放行只在「起點是空樹且 `git remote` 為空」成立,其他形狀不改。
- 效能:無。多一次 `git remote` 只在空樹時發生;逐格合併讀兩次帳,和現況的「目標加後備」同量級,沒有新增掃描。
- 回滾:有,見 F1(b)。spec 說「不用刪帳」,但追加的仲裁在回滾後還會配到新寫的第一盲判上。
- 舊帳相容:新舊帳混用只有 F1 這一個形狀。其他舊帳(沒有 `carried_from`)走原路,行為不變。

固定席節點:派工尾端只附了計劃連結與落點,沒有附固定席節點,無可逐條判的對象。

最嚴重 severity: major;blocking 共 1 條(F1)。
