severity: major

整合與知識同步鏡頭,第二輪。讀完整份快照、delta、r1 收貨,對照 `scripts/lumos`、`scripts/test_lumos.py`、手冊、README、家節點、舊計劃查證。

附帶一件事:`scripts/test_lumos.py` 工作樹有一份別的會談未提交的改動(+82 行,新增 `t_choice_layer_manual_clause`、`t_situation_rule_test_name_shared_rule`),我沒動它。

## (a) r1 的 major 核對

- r1 C1:已解決(第 2 層引提交說明時,處置句與確認畫面都講先問人;但它牽出下面 F2、F3)。
- r1 C2、I1:已解決(驗證紀錄整類不收;家節點摘要原文照收,已在〈實務隱患〉與第五條 WHY 明文接受)。
- r1 C3、B1、I4:已解決(每份 16KB、每支檔 3 篇家節點、每份材料 48KB;但 S5 的算術有洞,見 F4)。
- r1 C4:已解決(每個存活有「- 旁證:」行與 `sources`)。
- r1 B2:已解決(驗證紀錄拿掉,date 問題隨之消失)。
- r1 B3:已解決(補擋三種;我確認 `_unwrap_backticks` 要求整串剛好一對,所以「`a``b`」會落進第三種擋)。
- r1 B4:已解決(單一條目)。
- r1 I2:大致解決(範圍 8 補上手冊、help、README、家節點;漏 `README.en.md`,見 F6)。
- r1 I3:已解決(提交說明當快照、讀端不讀 git;但記錄端怎麼取原文沒寫,見 F7)。
- r1 I5:只解決一半,見 F1、F2、F8。
- r1 I6:已解決(已撤除的人工驗條款排除。我確認 `scripts/lumos:60531` 同一條判法)。
- r1 I7:大致解決(範圍 9 列了五類;`t_choice_survivor_hints_mention_parent` 沒列,見 F8)。

## (b) 新發現

severity: major
blocking: 是
範圍 7(舊計劃同步)寫的改字串對不上要翻的預期值表那一列。
引句:「的 S14 定義行與預期值表那一列把」
問題:spec 要在「S14 定義行與預期值表那一列」把「或那條是 manual」改掉。實際只有定義行帶這句,預期值表那一列根本沒有。
- file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活回指條款_計劃.md:242`:定義行有「第 3 層引句不在那條條款或那條是 manual」。
- file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活回指條款_計劃.md:277`:預期值表那列寫「第 3 層,`where` 是 manual 條款 S9 | 整份拒收 rc2」,字面沒有「或那條是 manual」。
這份改動上線後 manual 條款 S9 會被收,這一列變假,而 spec 的改法對它「找不到字串」。
- 同一句話也還在 file: `scripts/test_lumos.py:169086`,是 `t_choice_layer_record_validate` 的 docstring。
- 同一份舊計劃 `:137` 的範圍 9 第 3 層「(不是 `[manual:]` 或 `[keeps]`)」靠「加指路」處理,沒有改字;這點可接受。
撞牆的人:重簽舊計劃預期值表的人,簽下去的是一張仍寫著「manual 條款拒收」的表。

severity: major
blocking: 是
範圍 7 漏掉「第 2 層不問人」那組使用者裁定的舊句子,而這份把它收窄成「提交說明的先問人」。
引句:「範圍 9 第 3 層那一句、範圍 8 講材料內容那一句、範圍 11 第 3 層處置句各加同一個指路」
問題:舊計劃 `選擇點存活回指條款_計劃` 還有三處寫死第 2 層「不用問人」。
- file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活回指條款_計劃.md:31`:「照正文補子條款與一支邊界測試,不用問人」。
- file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活回指條款_計劃.md:59`:WHY「判成第 2、3 層的存活不問人」,出處是使用者 2026-11-24 的裁定。
- file: `docs/lumos-toolchain-knowledge/Projects/選擇點存活回指條款_計劃.md:165`:範圍 11 第 2 層處置句「不用問人」。
`選擇點存活寫回成子條款_計劃` 的 `:50`、`:52`、`:216` 也引用同一條裁定,表格 `:216` 的來源欄直接寫「使用者裁定」。
spec 只列了範圍 11 的「第 3 層處置句」,第 2 層那句(`:165`)和 WHY(`:59`)沒列。
也沒有任何地方記「使用者 2026-11-24 的『第 2 層不問人』在提交說明這一支被收窄」。
〈為什麼〉只引 12-13 的「合、照建議」,而它沒講到第 2 層要先問人。
後果:程式與舊計劃的 WHY 互相矛盾,而那條 WHY 的出處是使用者裁定,依專案 CLAUDE.md 只有 `decisions:` 與翻案紀錄才能推翻它。

severity: major
blocking: 是
「出處是提交說明」只看第一個通過驗證的項,混合 basis 時警示可被排序繞過。
引句:「寫回指令遇第 2 層而出處是提交說明時,確認畫面多印一行」
問題:`_choice_layer_cite(2, …)` 取第一項「只在正文」的段(file: `scripts/lumos:94073`),判讀檔的 `cite` 只記一個序號。
〈用詞〉只替第 3 層定義「引的那一條」(basis 照順序第一項),第 2 層沒定義。
走法一:basis = [計劃正文某一句, 提交說明那句]。
- 兩項都通過驗證,`cite` 指到第一項(計劃正文)。
- 顯示與「先問人」都不出現,但真正撐起「需求存在」的是低可信度的提交說明。
判讀代理只要把一句不相干、合格的計劃正文引句排在前面,警示就消失。
走法二:順序反過來,同一份證據會被警示。
spec 自己的安全論證(〈實務隱患〉守衛面「處置句與確認畫面都講先問人」)就靠這個判斷。
要補的是「第 2 層的出處取 basis 裡最低可信度的一項」,或「任一項是提交說明就警示」,以及對應的 S2、S4 案例。

severity: major
blocking: 是
S5 的 48KB 總量案例算不出預期結果,單位也沒定。
引句:「當一份材料的旁證合計超過 48KB 時,超過的那幾份 應 不附」
問題:〈用詞〉規定每份旁證至多 16KB,所以三份旁證加起來至多 48KB,不會「超過」。
S5 與預期值表的夾具是「三個存活各在不同檔、各自家節點約 20KB」。每份先被截到 16KB,合計剛好 ≤48KB,「那份不附」不會發生。
- 除非把〈旁證〉段的標題與圍欄位元組也算進 48KB,但 spec 沒說算不算。
- KB 是 1000 還是 1024 也沒寫;既有常數 `_CHOICE_LAYER_PART_BYTES = 200 * 1024`(file: `scripts/lumos:93272`)是 1024。
實作者會寫出一支怎麼寫都紅(或恆綠)的測試。要改成「四個存活各自 16KB」,並寫明 48KB 是算純原文還是含標題、KB 取 1024。
另外,上限的取捨順序是「照存活順序」。前幾個存活的旁證會吃光額度,後面的存活整批沒旁證,等於退回改動前的誤報。這點 spec 只留 REVISIT。

severity: minor
blocking: 否
`README.en.md` 沒列進範圍 8。
引句:「`README.md` 講第 2 層那一句」
問題:file: `README.en.md:338` 有同一句的英文版:「the plan text says it but no acceptance clause covers it」。
範圍 8 說同一個提交同步文件,只列中文 README。英文版第 2 層的描述會停在舊意思(只講計劃正文)。
`t_cs_choice_b3_docs_synced` 等測試證明這個 repo 把兩份 README 當成要同步的一對。

severity: minor
blocking: 否
記錄端怎麼取「材料裡附上的文字」沒寫,而讀端不准讀 git。
引句:「quote 要逐字落在那一段的單一條目裡(比對照材料裡附上的文字)」
問題:清單檔只存 `sources` 編號,不存附上的原文。
- 記錄時要驗引句,必須重算「家節點在 16KB 截斷後附了什麼」、「提交說明是哪一筆」。
- 提交那筆只能記錄端再叫一次 `git log`/`git show`,而範圍 5 只講「讀端不讀提交」,沒講記錄端。
- 若記錄端重跑 `git log -n 5`,在 `--template` 之後多了新提交,5 筆的視窗會位移;spec 沒說靠 `sources` 清單固定編號再個別取。
- `_ChoiceLayerCtx` 只有 `text_of`、`doc_raw`、`tidx`、`blob_of`(file: `scripts/lumos:93378`),沒有家節點對照與 `decisions` 解析的入口。
範圍 9 提到「三個位置參數建 ctx」會改,但〈範圍〉從沒寫 ctx 要加什麼。

severity: minor
blocking: 否
手冊與測試同步清單漏一支會綁文字的測試。
引句:「會因這份改動翻紅或要跟著改的既有測試」
問題:file: `scripts/test_lumos.py:160255` 的 `t_choice_survivor_hints_mention_parent` 讀手冊 06 的兩列,斷言都含 `--parent`。
它也讀 `situation-rule --help`,斷言含「〈需求缺口〉」「不再一律寫成最後一條」「單獨統計」。
範圍 8 要改這兩列和 `--gap` help,改寫時漏掉任一詞就紅。
範圍 9 沒列它。這支現在不會紅,但改寫時會成為雷。

severity: minor
blocking: 否
改到 status:done 的舊計劃會讓它在推送閘變成進行中,spec 只提重簽。
引句:「舊計劃是 done,改定義行與預期值表會讓它的簽核過期,照閘的提示重簽。」
問題:`_plan_live` 對「這次改到計劃檔本身」的 done 計劃算進行中(file: `scripts/lumos:91700` 一帶,`_plan_live` 與 `_spec_gate_touched_plans`)。
後果有三條。
- 兩份舊計劃(回指條款、寫回成子條款)的條款綁的測試,全部進推送閘要跑的留痕測試。
- 它們也進 `_choice_guard` 的 `live`,也就是這個推送範圍裡所有存活的守的測試與判讀材料「涉及的計劃」。
- 不做清單會被重判。⚠ 重判後是否要求一筆輕量設計審,我沒有跑到那一步,判不準。
這是程式行為,不是文字同步,但範圍 7 的 `[noclause:…]` 只說「只改文字」。要在〈實務隱患〉或範圍 7 補一句,並確認推送時間與重簽的人。

severity: minor
blocking: 否
合約行的認法是新寫了一份,沒用既有的合約擷取。
引句:「〈合約行〉(摘要裡以 `KEY:★` 起頭的行,可信度高)」
問題:既有的 `INVARIANT_RE`(file: `scripts/lumos:6461`)允許 `KEY:` 後帶括號前綴再接 `★INVARIANT★`(`KEY:(…)★`),`CHECKPOINT_RE`、`IRREVERSIBLE_RE` 同樣。
- 本 repo 目前 35 行是 `KEY:★INVARIANT★` 形式,但帶括號前綴的合法寫法會被降成〈摘要〉(中)。
- `KEY:★COMBO★` 這類不是合約的★行會被當成合約(高)。
建議對齊 `extract_contracts` 的前綴規則,或明寫「只認字面 `KEY:★`」並給案例。

severity: minor
blocking: 否
提交說明讀不到時的行為沒寫,會靜默少一整節旁證。
引句:「走既有的 `_lens_git`,逾時照它的預設」
問題:`_lens_git` 逾時、`git` 不在 PATH、淺複製找不到範圍起點,都回 `None` 或非零(file: `scripts/lumos:80946`)。
spec 沒說這時〈旁證〉要印一行「提交說明讀不到」,還是整節省略。
省略的話,判讀代理看不到任何提示,會把「沒有提交說明」當成「提交裡沒寫需求」,退回改動前的誤報。「沒附」那行只列超過上限。

severity: minor
blocking: 否
旁證項出現在第 3 層(或第 1、4 層)的 basis 時,依據指紋怎麼算沒寫。
引句:「basis 另外帶的旁證項只驗格式與出處、不影響第 3 層判不判得過。」
問題:`_choice_layer_deps` 的第 3 層分支對 basis 每一項呼叫 `ctx.view(plan)`(file: `scripts/lumos:93442`)。
旁證編號指到家節點時,`ctx.view` 會把一篇 Systems 筆記當計劃讀,跑 `clause_bindings`,得到空條款;指到 `commit:` 時回 None。
範圍 4 說「旁證的 view 不走計劃那一支」,但只描述第 2 層的算法,沒定義第 3 層(與第 1、4 層)basis 裡夾旁證項時是跳過還是算進去。
會出現「第 3 層判讀帶了一項旁證,旁證那段改了卻不待複核」或反過來的不確定行為。S4 只測「第 3 層只引旁證」被拒。

severity: minor
blocking: 否
`basis_src` 沒有大小上限,可把整份結果檔弄成被拒。
引句:「判讀檔對引旁證的項多記那個條目的原文(`basis_src`,依序對應 basis;引計劃的項記 null)」
問題:一個條目最多 16KB(第一個條目超過時截到 16KB),basis 最多 5 項,`basis_src` 可到約 80KB,而判讀檔上限是 `_CHOICE_LAYER_DOC_MAX = 64 * 1024`(file: `scripts/lumos:93279`)。
`_choice_layer_write` 的預檢會「整份拒收」(file: `scripts/lumos:94175`),同一份結果檔裡其他存活的判讀也一起被擋。
讀端 `_choice_layer_doc_read` 超過上限一律當沒有判讀。
spec 沒說 `basis_src` 要截,也沒講超過時怎麼處理。

severity: minor
blocking: 否
範圍 6 沒交代 `_bind_name_problem` 需要的 repo 根與去空白後的名稱怎麼往下傳。
引句:「先去頭尾空白;另外擋三種:」
問題:`_situation_rule_args_problem(clause, test, file, old, new, consent, parent, gap)` 沒有 env 或 repo 根(file: `scripts/lumos:88914`),而 `_bind_name_problem(repo_root, method, platform)` 要它(file: `scripts/lumos:28402`)。
- 兩個呼叫端(`:89642`、`:96274`)都得改簽名,spec 沒寫。
- 它只回問題句,「去頭尾空白」的結果不會傳到後面的 `_situation_rule_insert`、`_situation_rule_same_clause`、`_situation_rule_test_platform`。` 名稱 ` 會通過檢查、卻以含空白的原樣寫進 `[test:]`。
- 多平台冒號前綴檢查(範圍 6 說會進來)沒有 S7 案例,預期值表也沒有。

## 各節確認

- 〈白話〉〈為什麼〉〈PRIOR-ART〉〈RETIRE-IF〉〈REVISIT〉〈實測〉:已讀,無 finding。內部交叉引用(第五、六、七條 WHY、〈範圍〉6、S9)目標都在,r1 報告檔也都存在。
- 〈不做〉、gov --stats:已讀,無 finding。放行前綴與統計留給 REVISIT 是明文取捨。
  - `gov --stats` 的人裁事件只有 `gap_via`、`gap_layer`,不記旁證種類,spec 已寫明不加。
  - 放行沿用「不適用」標籤,file: `scripts/lumos:91239` 的 `_CHOICE_WAIVE_LABELS` 接受,`lint-waive` 的理由格式也吻合。
- 撤回、放行檔、推送閘判層、子原因計數:已讀,無 finding。
  - `_choice_push_extra` 用 `.split(":", 1)[-1]` 取尾巴,第一個冒號在層名後,`commit:<sha>` 不會被誤切。
  - 計劃 / 判讀依據都從 `_choice_layer_ctx_here` 與 `_choice_layer_ctx_at` 單點建立,home 節點讀端只需在那一處加。
- 〈回退〉:已讀,無 finding。我確認舊讀端對 `commit:` 與 Systems 編號會讀不到計劃而變待複核,與 spec 描述一致。
- 實務隱患逐類:守衛面有(F2、F3);盲判污染有(已接受);相容(舊判讀檔)有(S8 涵蓋);效能有(F4 的順序吃額度);金流、對外送出、不可逆無,理由與 spec 一致(只產材料、不連網、判讀檔在版控可撤回)。

最嚴重 severity: major,blocking 4 條(F1 預期值表對不上、F2 第 2 層不問人的舊裁定漏同步、F3 第 2 層出處可被排序繞過、F4 S5 總量案例算不出預期);minor 9 條。
