severity: major

## c1 預期值表 S7 第二、三組斷言的證據包段開頭,程式實際印的正好相反
severity: major
blocking: 是 照表寫出的測試在正確實作下會紅,實作者得自己猜該改程式還是改預期值
- spec 段落:預期值表 S7
引句:「第二、三組 `evidence_fail` 是 `range_mismatch`、`evidence_text` 不以「[證據包]」開頭」
- 具體輸入:S7 第二組(派工範圍 A..D)與第三組(派工範圍 M..C),配同一份 B..C 證據包。
- 照字面會怎樣:兩組都會得到 `range_mismatch`,這部分對。但 `_dispatch_lens_evidence` 讀失敗時回的是 `_lens_evidence_fail_text(code)`,字串固定是「[證據包] 證據包沒附上:…」。`_cmd_dispatch_lens_impl` 把它原樣放進 `evidence_text`,所以 `evidence_text` 一定以「[證據包]」開頭。「不以[證據包]開頭」永遠不成立。要分辨附上與沒附上,得改看 `evidence_fail` 有沒有值,或看「證據包沒附上」這幾個字。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:87864-87869`、`/Users/enzo/harness/lumos-evidence-base/scripts/lumos:88001-88002`

## c2 〈範圍〉3 的理由句說「起點不在派工範圍裡」,跟 S7 第三組矛盾
severity: minor
blocking: 否 判定規則本身清楚(祖先判斷),只是理由句跟測試輸入對不上
- spec 段落:〈範圍〉3
引句:「同一個終點、起點不在派工範圍裡的也擋。」
- 具體輸入:S7 第三組,主線上 A 之後有 M,派工範圍 M..C,證據包 B..C。
- 照字面會怎樣:B 在 M..C 這段裡。B 從 C 走得到,從 M 走不到,所以以提交集合來看 B..C 完全落在 M..C 裡面。規則是保守的「派工起點必須是證據包起點的祖先」,不是「證據包落在派工範圍內」。這會擋掉一個其實被涵蓋的證據包,而理由句講成它「不在範圍裡」。實作不會錯。但〈範圍〉3 的理由句與〈依據來源〉那列「證據包範圍落在派工範圍內就附」,跟實際判準不同。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:87899-87911`

## c3 S9 的淺層複製造法沒寫,照字面做不出測試輸入
severity: minor
blocking: 否 輸入造得出來,但要多幾個旗標
- spec 段落:預期值表 S9
引句:「把 S1 的 repo 用深度 1 複製出來(本機 main 只剩頂端一個提交),在複製裡從抓得到的分支提交建範圍」
- 具體輸入:`git clone --depth 1`。
  - 預設會連帶 `--single-branch`,只抓主線頂端,抓不到側分支的提交。
  - 用本機路徑(不是 `file://`)複製時,git 會忽略 `--depth`。
- 照字面會怎樣:實作者要用 `file://` 加 `--depth 1 --no-single-branch` 才造得出「側分支頂端是被截斷的根提交、跟 main 頂端 merge-base 回 1」。屆時 `_git_is_shallow` 為真,「淺層」訊息成立。這點應寫進預期值表的輸入欄。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:13196-13205`、`/Users/enzo/harness/lumos-evidence-base/scripts/lumos:79691-79696`

## c4 「短編號」長度沒定,與預期值表的前 12 碼可能對不上
severity: minor
blocking: 否 不影響行為對錯,只影響測試能不能過
- spec 段落:〈範圍〉2、〈範圍〉3
引句:「這份證據包只涵蓋哪一段(兩端短編號)、比派工範圍窄」
- 具體輸入:S4、S7 的預期值寫「含 A 的前 12 碼」「含 B 的前 12 碼與 C 的前 12 碼」,〈範圍〉文字只寫「短編號」。
- 照字面會怎樣:本檔別處的短編號常用 8 碼(例如 `str(rec.get('head_sha'))[:8]`)。實作者若照慣例取 8 碼,「含前 12 碼」的斷言會紅。〈範圍〉2、3 應直接寫 12 碼。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:87875-87878`

## c5 〈範圍〉3 的祖先判斷沒說證據包檔頭的 base 要先驗形狀
severity: minor
blocking: 否 證據包由工具產生,要手造才會踩到
- spec 段落:〈範圍〉3
引句:「祖先判斷回 1 或 git 失敗都照舊記 `range_mismatch`、不附。」
- 具體輸入:手造一份 sha256 對得上、`base` 欄是 `-x` 開頭字串或非字串的證據包。
- 照字面會怎樣:現在的比較用 `doc.get("base") != b`,任何形狀都安全。改成把 `doc["base"]` 傳給 `git merge-base --is-ancestor` 之後:
  - 以 `-` 開頭的值可能被當成選項。
  - 非字串會在 subprocess 丟 TypeError,被外層吞成 `internal`,不是設計說的 `range_mismatch`。
- 記帳端已經有 `[0-9a-f]{40}` 的形狀檢查。派工端應比照,不符形狀直接記 `range_mismatch`。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:24744-24751`、`/Users/enzo/harness/lumos-evidence-base/scripts/lumos:88004-88007`

## c6 「所有擋下判斷都過了之後才印」與函式切分對不上
severity: minor
blocking: 否 S4 只測成功路徑,不會被這點卡住
- spec 段落:〈範圍〉2
引句:「這一行在所有擋下判斷都過了之後才印(空範圍回 2 時不印)。」
- 具體輸入:範圍通過,但 `--out` 位置不合法(`out_outside_repo`、`out_too_long`、`out_conflict`)。
- 照字面會怎樣:分岔點是在 `_evidence_pack_range` 裡算出來的。`_evidence_pack_out_check` 與 `_evidence_pack_write` 的擋下發生在它之後。若提醒印在 `_evidence_pack_range` 裡(括號只講空範圍),輸出位置被擋時仍印「提醒:」,跟「所有擋下判斷」字面不符。要符合字面,得把分岔點回傳,等寫檔成功才印。設計應講清楚印在哪個階段,以及 `_evidence_pack_range` 的回傳型別要不要多帶分岔點。
- 佐證:file: `/Users/enzo/harness/lumos-evidence-base/scripts/lumos:89984-90010`

## 已查過、無發現
- `_lens_trusted_ref`:
  - 起點是空樹回 `no-base`。但 `_git_commit_exists` 用 `^{commit}`,空樹在更前面的「提交不存在」就被擋掉,`no-base` 在證據包這條路走不到。這跟設計說法一致。
  - `merge-base` 回 1 才記 `no-common-ancestor`,其他非零記 `git-failed`,與〈範圍〉1 對得上。
  - 起點在主線上時 merge-base 等於起點本身。
- `_mainline_ref`:候選順序是 `main@{upstream}`、`master@{upstream}`、本機 main、本機 master,只有遠端主線時回 None,與設計描述一致。
- 判斷順序:
  - 改寫後的判斷順序「提交不存在、分岔點、空範圍」說得通。
  - S3 第一組(B..B,B 在分支上)回 2。
  - S3 第二組(孤兒 X..X)回 4。
  - S2、S3 的三種原因碼能對應到四句說明。
- `_git_is_shallow`:只在 `rev-parse --is-shallow-repository` 為 true 時回真,可用來分辨淺層與真的沒有共同祖先。
- S5:
  - `_cmd_dispatch_lens_impl` 先算證據包段,再叫圖譜段。圖譜段回 4 時,JSON 仍帶 `evidence_text`,掛鉤也照附。
  - `_evidence_pack_config` 讀的是派工起點與主線的分岔點那一版,對照組(主線 off、分支改回 on)確實讀到 off,回空字串、鍵不存在。
- 記帳端 `_review_basis_pack_range` 自己做範圍核對,不呼叫 `_lens_evidence_read`,放寬派工端不影響記帳端。
- 派工起點是證據包起點的祖先時,證據包範圍的提交集合一定落在派工範圍內(只有 tree diff 層級可能出現被還原的改動,屬已承認的「窄於派工範圍」)。起點相同時 `--is-ancestor` 回 0,與「起點相同」合併後行為一致。
- S1、S4 對照組、S6 的輸入造得出來:A 在主線,B、C 在 side 上,範圍 A..C 的分岔點就是 A。
