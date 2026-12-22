severity: minor

這一席替極端輸入發聲。逐節讀完整份 spec,並對掛鉤、`scripts/lumos`、測試總檔實跑查證。第 1 輪已折掉的不重報。沒有 blocker 或 major,下面 9 條都是 minor。

## Finding

### F1 〈範圍〉1 逐 ref 跑的閘數寫錯,漏記一道會靜默變成「沒留下結果」
severity: minor
blocking: 否:實作者照字面少記一道,後果是彙總多一行錯標,不會放行或擋錯。
引句:「逐 ref 的八道各記一筆」
file: `scripts/hooks/pre-push:542` 加上 `:548-:881`
- `[[ -z "$_EMPTY_TREE" ]] && continue` 之後被跳過的閘有 home、note-shape、spec-gate、code-loop、drift、room-guard、secret-scan、contract-diff、reread,共九道。12 道減掉 anchor、anchor-baseline、doctor,正好 9。
- 輸入是 `git hash-object` 失敗(`_EMPTY_TREE` 為空)的推送。實作者照「八道」會漏掉其中一道。
- S8 守衛只核對閘名集合,抓不到「這個分支漏記」。那一道會在彙總裡顯示「沒留下結果」。

### F2 〈範圍〉2 沒說 N 與 lost 只數 block 行,照字面實作筆數會算錯
severity: minor
blocking: 否:S1 第一列的預期值會當場紅,但 spec 沒寫修法。
引句:「照今天印「這次推送共有 N 筆擋下(M 道閘)」與逐筆一行」
file: `scripts/lumos:87017` 是 `n = max(count, len(rows))`,`:87019` 是 `lost = n - len(rows)`
- 四欄檔現在含 pass、skip 行,一次推送至少 12 行。
- 只擋 1 筆時,`n` 會變 12,彙總印「共有 12 筆擋下」。
- block 行寫失敗(S1「暫存資料夾寫不進去」那一類)時,pass 行還在,`lost` 變 0,「有幾筆沒寫進暫存檔」那句消失。
- spec 只寫「閘數 M 也只數 `block` 的行」,N 和 lost 沒寫。

### F3a 舊掛鉤配新 lumos:「其他閘」一段會對每道沒擋的閘印「沒留下結果」
severity: minor
blocking: 否:只是誤導的雜訊,擋不擋不受影響。
引句:「表上有但擋下檔沒有任何一筆的寫」
- 輸入是舊掛鉤(主目錄落後主線,spec 自己說常見)寫的三欄檔,在擋下時叫新 `push-summary`。
- 舊掛鉤只寫 block 行。「其他閘」一段會對表上約 11 道有跑過、也沒擋的閘,全印「? <中文名>:沒留下結果」。
- 這跟「那一道其實跑過且沒擋」相反。spec 沒說三欄檔要省略這一段,S1 的三欄相容列只驗那一筆照列。

### F3b 〈範圍〉2 與〈範圍〉3 對舊掛鉤的 code-loop 三欄行互相矛盾
severity: minor
blocking: 否:只損失一句話的資訊。
引句:「三欄的行(舊掛鉤寫的,見〈為什麼〉反方向那一點)當成 `block` 照收、句子照印」
引句:「一句若是 `_CL_KIND_SAY` 表上的種類就換成表上的句子」
- 輸入是舊掛鉤寫的 `code-loop<tab>ref<tab>受波及合約的測試沒過(或證不出跑過)`。
- 〈範圍〉3 規則是「閘名是 `code-loop`、一句不在表上就換通用句」。舊掛鉤寫的是翻好的句子,不是種類,不在表上。
- 結果兩條規則各說各話:照〈範圍〉2 要照印,照〈範圍〉3 會被通用句蓋掉。

### F4 〈範圍〉9 漏列一支會紅的測試,而且實作前的子集抓不到它
severity: minor
blocking: 否:全套或 CI 會抓到,但實作前的對帳步驟沒抓到。
引句:「實作前先跑一次 `-k prepush`、`-k push_summary`、`-k contract_diff`、`-k secret_scan` 子集」
file: `scripts/test_lumos.py:135922` 起的 `t_secev_r1_hook_tags_same_commit_once`
- 這支測試在 `:135946` 斷言「舊版 lumos 略過 tag 判定 → 印一行提醒」,內容是 `"安全證據那一道沒判" in out`。
- 〈範圍〉4 正好把這句提醒拿掉,而且探針拆掉後 tag 一律叫 `--security-only`,這條斷言必紅。
- 測試名不含 prepush、push_summary、contract_diff、secret_scan 任一關鍵字,所以〈範圍〉9 最後一行的對帳步驟抓不到它。
- 它也不在〈範圍〉9 的刪、改清單裡。

### F5 〈範圍〉5 的前提「握手後非零就是工具錯誤」對 spec-gate 不成立
severity: minor
blocking: 否:只是放行時多印一句。
引句:「那時參數一定認得,非零就是工具錯誤或逾時」
- 實跑:在沒有 `docs/*-knowledge` 的 repo 裡跑 `lumos spec-gate --push-check HEAD~1..HEAD --repo .`,回 2,印「擋下:找不到知識圖譜(docs/*-knowledge),用 --vault 指定」。
- 同一個 repo 裡 `home check` 與 `note-shape` 回 0 並印「沒有圖譜,跳過」。
- 套用〈範圍〉1 後,每個沒有圖譜的專案每次推送都會印「規格閘這次沒檢查(離開碼 2),放行。」,彙總也記一筆 `skip`。
- 這是正常的沒開閘情形,被寫成像工具故障。spec 只替 doctor 寫了「沒有知識庫」的 skip 原因,spec-gate 沒寫。

### F6 〈範圍〉5 握手失敗訊息:真實舊 lumos 的診斷欄是空的,修法句對消費專案可能不對
severity: minor
blocking: 否:訊息可讀,只是診斷資訊少、修法可能不準。
引句:「lumos 回:<印出的第一行,截 120 字、去控制字元>」
引句:「標準錯誤丟掉(`2>/dev/null`),判法只看回傳碼與標準輸出那一行」
file: `scripts/lumos:108474` 是 `print(f"擋下:沒有「{bad}」這個指令。", file=sys.stderr)`
- 實跑 `lumos nosuchcmd`,「擋下:沒有…這個指令」整段走 stderr,rc=2,stdout 是空的。
- 標準錯誤丟掉後,真實舊 lumos 的第一行是空字串,訊息變成「lumos 回:)」。
- S5 第一列的預期值是假 lumos 把這句印在 stdout,測試測不到真實形狀。訊息也沒帶回傳碼。
- 修法句寫「`lumos update` 救不了它」。⚠ 消費專案的 `scripts/lumos` 是 vendored 副本,我沒驗 `lumos update` 能不能更新它,這句對消費專案可能不成立。

### F7 〈範圍〉5 握手對只推刪除的推送也整次擋下,擋下的內容跟閘用到的新旗標無關
severity: minor
blocking: 否:這是 spec 自己的取捨,但這個極端輸入沒被點名。
引句:「掛鉤自己印兩行就 `exit 1`,不跑任何閘、不叫 `push-summary`、不記治理帳」
- 輸入是在停在舊主線的工作樹裡跑 `git push origin --delete <分支>`,即只有刪除行的推送。
- 今天這種推送只會走 anchor 與 doctor 兩道。新旗標的探針都在逐 ref 迴圈裡,刪除行在 `:538` 就被 `continue` 跳過。
- 照 spec,握手會讓這種推送被擋,需要的新旗標卻一個都沒用到。〈實務隱患〉只寫「每次推送都被擋」,沒把刪除推送列為受影響。
- 修法句也不適用:刪除遠端分支的人不一定要合主線。

### F8 「新 lumos 認舊掛鉤」的承諾靠 lumos 原始碼字樣,沒有守衛釘住
severity: minor
blocking: 否:壞法是舊掛鉤靜默降級,不是擋人。
引句:「lumos 只增旗標不刪,本來就認」
file: `scripts/hooks/pre-push:474-534` 是舊掛鉤讀 lumos 原始碼找的字樣:`"--capped"`、`"--keep-going"`、`dest="pf_pushed_ref"`、`dest="sg_push_remote"`、`dest="sg_pushed_ref"`、`dest="cl_push_old"`
- 舊掛鉤是靠 `grep -q` 這些原始碼字樣才帶旗標,不是靠旗標本身。
- 實查測試總檔:`dest="cl_push_old"` 零處被測試引用。其他幾個只被這次要刪、要改的探針測試引用,〈範圍〉9 做完後也不再有人釘。
- 之後 `scripts/lumos` 只要改名或重構掉這些字樣,舊掛鉤會無聲退成不帶旗標。例如 `--push-old` 不帶,合併提交的比較起點就退回舊算法。
- 這正是〈為什麼〉反方向要保的情形,spec 沒有對應的守衛。

### F9 〈範圍〉8 的同步清單漏了仍提到被刪名字的筆記
severity: minor
blocking: 否:`lumos lint` 與 doctor 會抓到,但清單不全會讓實作者以為做完了。
引句:「已完成計劃綁到要刪或改語意的測試,改綁新測試並在條款旁註一句」
- `Projects/代碼審通過前自動跑選擇點_計劃.md:48` 提到 `t_prepush_cl_reason_table_matches_lumos`,狀態是 doing。
- `Projects/安全主張驗收閘_計劃.md:599` 與 `:955` 提到 `t_prepush_cl_reason_sentences_match_plan`,狀態是 doing。
- `Systems/bound-tests-gate.md:52`、`:186`、`:190`、`:192`、`:196` 的 WHY 行仍綁或提到被刪的測試與 `pp_cl_reason`、簡版彙總。其中 `:52` 是 `pp_cl_reason` 加第六種、`:186` 是簡版彙總、`:190` 是句子表、`:192` 是句子只存在 `pp_cl_reason`、`:196` 是簡版彙總錨點句。
- 〈範圍〉8 只列了 S42、S43、S11、S8 四處與「推送前彙總與混用那幾段」。其他行沒逐行點名。
- 這些 doing 計劃寫的「實作時照表補一句」「先改計劃那一行再改常數」,在句子表搬進 lumos 之後都失效。

## 實務隱患逐類
- **混用(新舊版)**:有。握手把「新掛鉤配舊 lumos」收乾淨。「舊掛鉤配新 lumos」見 F3a、F3b、F8。
- **刪除與標籤推送**:有。見 F7。標籤路徑的 `code-loop` 一律走 `--security-only`,沒有 skip 出口,沒新問題。
- **暫存目錄寫不進去**:無新問題。握手在 `mktemp` 之後,建不出來照舊先擋。`pp_record_gate` 沿用同一組重導向吞錯。唯一牽連是 F2 的 lost 計算。
- **多 ref**:「取最重」的規則清楚。同一道閘在不同 ref 的 skip 原因不同時,顯示哪一句沒寫,不影響擋不擋。
- **欄位含 tab、換行、奇怪字元**:無。分隔符處理照 `pp_record_block`。第四欄空字串時 `split("\t")` 仍是 4 欄,三欄與四欄用欄數區分沒歧義。
- **lumos 印出很長或奇怪的錯誤**:輸出已被截 120 字並去控制字元。bash 3.2 非 UTF-8 語系截字可能切在中文字中間,影響極小。
- **效能與資源**:每次推送多兩次 python 啟動,實測約 1.1 秒一次,可接受。
- **金流、對外送出、不可逆**:無,與 spec 自己的排除一致。
- **固定席節點**:
  - `Systems/bound-tests-gate` 的 INVARIANT 只管合約綁的測試真跑與懸空、偽證據,這份設計不碰,不影響。
  - `Systems/secret-scan`、`Systems/contract-diff` 的 WHY 因前提(配舊 lumos)消失而作廢,spec 已列。
  - `Systems/pitfalls-code-loop`:`reason_kind` 與 `LUMOS-BLOCKS:` 輸出契約不變,只搬句子表的位置,不影響。

最嚴重 severity 是 minor,blocking 共 0 條。
