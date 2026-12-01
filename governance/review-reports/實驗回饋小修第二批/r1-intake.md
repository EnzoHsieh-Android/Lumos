preflight-4: ran

# r1 收貨紀錄:實驗回饋小修第二批

## 前掃(2026-12-01,sonnet 一席,唯讀)

①未定義的詞、②壞引用、③範圍矛盾、存在類命中直接修計劃真檔,不算 findings。語意類命中逐條列在下面(修改前→後)。動到核心裁定的:無。

### 語意類命中(修改前 → 修改後)

1. 範圍 1 改名的處理
   - 前:新路徑與舊路徑任一在 `_vendored_skip` 裡就濾。
   - 後:只看新路徑。原因是從工具檔改名成自己的檔時,舊路徑是工具檔,照原寫法會讓自己的程式躲過兩道閘,跟 `_sc_changed_files` 註解擔心的「搬進去就躲掉」是同一種。S2 條款與預期值表補上改名那一列。
2. 範圍 1 新增告警閘的位置
   - 前:寫「`lint-new` 主流程那一處」。
   - 後:改成「`_lint_new_tools` 裡 `pairs_all`」。`--worktree` 模式與作弊比對不走這條路,列進〈不做〉。
3. 範圍 2 挑席的規則
   - 前:檔名等於 `r<輪>-<席名>`,或以 `-<席名>` 結尾。
   - 後:分三步。①`--seat` 完全相等;②檔名完全等於 `<round>-<席名>`;③以 `-<席名>` 結尾的席裡取最長的,最長的不只一席就算對不上。
   - 另外補:`seats` 形狀錯回 rc2;挑到那席的材料照最外層同一套驗證;`seat`、`lens` 欄與越界帳填挑到那席的值。
   - 原因:`round` 欄本身就含 r;席名 `sonnet` 與 `正確性-sonnet` 並存時,舊寫法會誤判成對上兩席;越界帳的 seat 原本會是 null。
4. 範圍 3 `minSdk`/`maxSdk`
   - 前:〈為什麼〉說「範圍空才不跑」,範圍卻寫「出現參數就報」。
   - 後:〈白話〉寫明單邊寫法靠逐行文字判不出範圍空不空,所以保守當候選。
5. 範圍 4 主線提示
   - 前:寫「原訊息照舊」又寫「改成點名 lint-waive」,兩句自相矛盾,也沒寫改法。
   - 後:`_choice_range` 多一個選填參數,指定提示裡的指令。choice-points 的提示一字不改;lint-waive 的提示點名 `lint-waive … --diff`。`--diff` 和 `--list`/`--ack` 一起用回 rc2。傳遞鏈寫明 `cmd_lint_waive` → `_lint_waive_prep` → `_choice_waive_target`。
6. 〈不做〉補 `_test_suite_for_range`:這支只決定跑哪些測試,不影響小改動閘過不過。

### 前掃驗過屬實、沒改的

- `_vendored_skip` 的判法,以及它在工具鏈本 repo 回空集合。
- `_small_change_check` 與 `_sc_changed_files` 的關係,和 `_sc_changed_files` 的另一個呼叫端 `_choice_push_files`。
- `_TG_SKIP_ANN_RE` 只在 `_tg_test_hits` 逐行比。
- `seat-check` 現在沒有 `--seat`、`lint-waive` 現在沒有 `--diff`。
- 空樹當起點時,`_choice_compute` 整條鏈不會失敗(推送閘本來就會餵空樹)。前提是 7 碼前綴要先收成完整的 40 碼。

## 第一輪收貨(四席收齊後一次存入,報告從逐字稿存)

四份報告 report-normalize 都已是正規化格式、quote-check 全數錨定。

### 分組與重現

| 組 | 發現 | 重現 |
|---|---|---|
| 挑席與材料路徑 | G1 G2 G3 C3 C4 C5 C8 S1 S2 S4 S5 A2 | G1、S2、C5 HIT:照計劃文字,①②沒規定完全相等的多席。G2、C3 HIT:第③步只取後綴最長,沒有「該席其實不存在」的出口。G3 HIT:讀程式 `cmd_seat_check` 用 `Path(mp).read_text()`,照目前目錄解。C4、S5 HIT:計劃文字寫 `seats` 元素不是物件就 rc2,舊派工單原本是 rc0。C8、S1 HIT:計劃寫最外層有材料時不看 `seats`,`--seat` 會被忽略。S4 HIT:沒有 `materials` 的派工單照舊 vacuous(折成〈不做〉)。A2 HIT:讀 `_roster_dispatch_entries`,它判三種形狀,計劃只認兩種 |
| 工具副本與裁判檔 | C2 G5 S3 A1 | C2、G5、S3 HIT:讀 `_sc_history`,裁判檔判斷吃同一份清單,`_vendored_state` 讀終點版的指紋清單。A1 HIT:讀 `_lint_new_tools`,`_stack_changed_ok` 那一處沒傳 `skip` |
| Robolectric 註記 | G4 C1 C6 | G4、C1 HIT:`t_tq_guard_skip_added` 斷言 `@Config(sdk = [28])` 要列;舊計劃 [S1] 與 test-quality-standard.md 同句。C6 HIT:計劃沒定比對到哪裡 |
| 空樹前綴 | C7 | HIT:照計劃文字,先判前綴、不先試提交 |

### 先查世界

- PRIOR-ART: 設定檔裡的相對路徑照設定檔所在目錄解,不照目前目錄解——Docker Compose 的 build context、env file、bind mount 都是這樣,多份檔合併時照第一份檔的目錄解(https://docs.docker.com/reference/compose-file/build/ 、https://docs.docker.com/compose/how-tos/multiple-compose-files/merge/ )。採用:材料先照派工單目錄解,再退回目前目錄(兼容本 repo 寫成 repo 相對路徑的派工單)。
- PRIOR-ART: 把報告對應到審查員,不做模糊比對、對不上就要人指定——GitHub CODEOWNERS 照完整模式比對、最後一條相符的勝出,沒有「名字像就算」(https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-code-owners )。採用:只認 `--seat` 或 `<round>-<席名>` 完全相等,拿掉後綴比對。
- PRIOR-ART: 第三方或產生的檔不算進統計與差異,但設定與工具本身仍審——GitHub Linguist 的 `linguist-vendored` 讓這類檔不進語言統計、在差異裡預設收起(https://github.com/github-linguist/linguist/blob/main/docs/overrides.md )。採用:原封不動的工具副本不進擴散與相對量,hook 這種推送閘本身照舊點名裁判檔。
- PRIOR-ART: Robolectric 挑版本的行為照原始碼(見計劃〈依據來源〉);`minSdk`/`maxSdk` 在 `configuredSdks` 裡優先於 `sdk`,所以同一行有 `sdk` 也要看後面有沒有 `minSdk`。
- PRIOR-ART: git 的縮寫編號照 gitrevisions 的規則解成物件;空樹不是提交,`^{commit}` 解不到(https://git-scm.com/docs/gitrevisions )。採用:先試成提交,解不到才認空樹前綴。

### 新增機制的最小解檢查

- `out_of_scope_skipped`、`unreadable` 兩欄:最小解是「只改成照派工單目錄解路徑」。但路徑兩邊都解不到時,所有引句照樣全判出界、寫進越界帳(卷證裡有相當數量的材料兩邊都不存在,通才席實測);不加這個出口,第 2 項會把原本的 vacuous 換成大量假出界,所以留下。
- 派工單形狀共用函式:不是新機制,是把 `loop status --roster` 既有的判斷抽出來共用。

### 處置

20 條全部折入計劃(見計劃〈範圍〉第 1 到 4 項、〈不做〉、〈實務隱患〉、〈天花板〉、條款 S1 到 S9、預期值表)。沒有放行的條目,也沒有重現不到的條目。
