severity: major

我沒有建立 `/tmp/lumos-seat-work/code-記帳依據判讀/架構對齊-sonnet`,所以沒有東西要刪。行為驗證只讀了兩版的 `scripts/lumos`,沒動 repo。

### `file:` 依據的判讀另寫了一套,而專案已有「驗 repo 檔案指涉」的既有入口
severity: major
blocking: 是
引句:「    if path.startswith(("/", "\\")) or re.match(r"[A-Za-z]:", path) or ".." in path.replace("\\", "/").split("/"):」
依據: file: `scripts/lumos:44931`(`_repo_ref_token_unsafe`,註解寫明「repo 內檔案指涉的消毒…共用」)

- **另寫了什麼**:`_review_basis_file_ref`、`_review_basis_ls`、`_review_basis_blob_lines` 這一串,自己做三件事。專案各有既有的一支:
  - 路徑消毒:既有的是 `_repo_ref_token_unsafe`(`scripts/lumos:44931`),新碼自己寫了一套判法。
  - 取提交樹裡一支檔的型別(blob、symlink、目錄、子模組、不在)與模式:既有的是 `_nodehome_list(where=sha, oids=, modes=)`(`scripts/lumos:57415`),以及它的快取版 `_drift_list`(`scripts/lumos:70771`)。新碼另做一支單路徑 `ls-tree` 解碼。
  - 行數計算:既有的是 `_repo_ref_source_line_count`(`scripts/lumos:44968` 附近,註解寫「行數算法只有這一份」),新碼用 `raw.count(b"\n")`。
- **同一功能的整套入口**:`_validate_repo_ref(repo_root, token, line, at_sha)`(`scripts/lumos:44980`)就是「對某個提交的樹驗 `路徑:行號`」。它的註解寫著「同一件事同一個入口,別在 code-loop 那邊另造一套」。
- **專案對這類重複的態度**:`_plan_tree`(`scripts/lumos:15650`)的註解記著「不另寫 ls-tree」,原因是代碼審 r3 架構席指出「原本這裡是專案第四份 ls-tree 解碼」。
- **作者的理由只說了一半**:作者在 `_review_basis_ls` 的說明裡只解釋為什麼不用 `_e2e_tree_blob`,這個理由屬實。但 `_nodehome_list` 的 `files`、`modes`、`allp` 三個結果,已經分得出一般檔、非一般檔、不在三種情況。`_nodehome_list` 回 None 時就是 git 失敗,也就是判不了。作者的理由沒有涵蓋這條路。
- **行為差異,不只是重複**:
  - 輸入:`b"a\rb\rc\rd"`(只用 CR 換行的檔)。
  - 預期:跟既有行數算法一致,得 4 行。
  - 結果:`_repo_ref_source_line_count` 回 4,新碼的算法回 1。修前、修後兩版都是這個結果。
  - 影響:CR 結尾的檔,`file:` 的行號檢查會得到不同的「超出檔長」判定。
- **其他逐項比對**:`_repo_ref_token_unsafe` 對 `C:\x` 與 `a/../b` 兩版都回 True,結果跟新碼的手寫判法相同。這一項是同結果的重複實作,不是行為差異。
- **歸因:有證據的原有漏查。**
  - 查證:對修前版 `2299ada0` 與修後版 `6d817483` 各跑 `git show <版>:scripts/lumos | grep -c "def _review_basis_ls\|_review_basis_file_ref\|raw.count(b"`,兩版次數相同(`_review_basis_file_ref` 2、`def _review_basis_ls` 1、`raw.count(b` 4)。
  - 修補差異裡 `_review_basis_file_ref` 沒有變動,只有 `_review_basis_ls` 的註解多了「不用 `_e2e_tree_blob`」的說明。

### `bad_shape` 加進派工端共用的證據包失敗代碼表,記帳專用的原因卻放另一張表
severity: minor
blocking: 否
引句:「+    "bad_shape": "證據包的 items 或 sources 形狀不對(不是清單、元素不是物件,或 id、rule、source、state、omitted 型別不對)",」
依據: file: `scripts/lumos:83750`(`_LENS_EVIDENCE_FAIL_CODES`,註解寫著這是派工端代碼與原因句集中的地方)

- `bad_shape` 只有記帳端產生,派工端永遠不會出現,卻放進 `_LENS_EVIDENCE_FAIL_CODES` 與 `_LENS_EVIDENCE_FAIL_REASONS`。
- 同樣只在記帳端出現的 `git_failed`、`budget` 等,卻放在新的 `_REVIEW_BASIS_REASONS`。
- 結果是兩張表要靠 `_review_basis_after` 的 `.get(...) or .get(...)` 串起來查。
- 計劃範圍 2 白紙黑字寫明這是刻意的,所以結構是對的,只是放法不一致。
- **歸因:有證據的原有漏查。** 兩版 `bad_shape` 出現次數都是 7。

### 提交樹路徑沒有統一成 NFC,其他讀提交樹的鄰居都有
severity: minor
blocking: 否
引句:「            if tab and os.fsdecode(p) == path and len(parts) == 3:」
依據: file: `scripts/lumos:57448`(`_nodehome_list` 取路徑時做 `nfc(os.fsdecode(p))`);`_notelines_parse_added` 也對 `f["b"]` 套 `nfc`

- `_review_basis_ls` 的路徑比對,與 `_review_basis_unchanged` 查 `ch["files"].get(path)` 的鍵,都沒有 NFC 正規化。
- 鄰居讀提交樹或差異路徑時都先 `nfc`。
- 提交樹裡若有 NFD 路徑(macOS 上建立),`file:` 依據會誤記成「沒依據」。
- 這是讀程式碼的推論,我沒構造 NFD 樹來跑,所以這一條的歸因是**未判定**。兩版這段程式碼相同,看不出是修補造成。

### 證據編號的正規式在新碼裡寫了三份
severity: minor
blocking: 否
引句:「_REVIEW_BASIS_ID_RE = re.compile(r"(?<![0-9A-Za-z_])E[0-9a-f]{12}(?:-[0-9]{1,6})?(?![0-9A-Za-z_-])")」
依據: file: `scripts/lumos:83749`(`_LENS_EVIDENCE_ID_RE`)

- 既有一份 `E[0-9a-f]{12}(-[0-9]{1,6})?`。
- 新碼為了在自由文字裡找編號加了前後界,有理由。但 `_review_basis_kind` 裡又內嵌了第三份。
- 可以用 `_LENS_EVIDENCE_ID_RE.pattern` 組出來。
- **歸因:有證據的原有漏查**,修補前就有。

### 其餘比對結果,與鄰居一致,不列為不對齊
- **事件名**:`review-basis-since-overridden`、`review-basis-off`、`review-basis-secret-unresolved` 的格式,與 `finding-seat-since-overridden` 一致,都是 `<名>-<原因> loop=… id=<uuid 前 8 碼>`。
- **生效日**:判法照 `_finding_seat_since_key` 的寫法。
- **印給人的訊息**:開頭「提醒:」,都只印不擋。
- **開關讀法**:`_review_basis_config` 照 `_note_lint_config` 的形狀。工作目錄與可信版本的差異,作者在 docstring 解釋了,理由屬實,因為這個開關不是閘。`_fix_check_config`(`scripts/lumos:25677`)同樣讀工作目錄。
- **呼叫點順序**:新判讀放在 `_finding_seat_write_block` 與「代碼審從第一筆就要留痕」兩道擋人檢查之後、寫帳之前,順序合理。
- **修補內的重用**:把自寫的差異解析換成 `_notelines_parse_hunks`、單次逾時換成 `_secev_git_left`、證據包讀取前半抽成 `_lens_evidence_doc`、`_ns_git` 與 `_ns_diff` 加 `timeout` 參數,都是正確地重用既有。
- **git 呼叫包裝**:`ctx.git` 用 `_nodehome_git`,`git_rc` 用 `_lens_git`,與鄰居分工一致。

### 文件部分
- **手冊三段**:落點對。
  - `skills/lumos-code-loop/SKILL.md` 第 6 步補了一段。
  - `skills/lumos-design-loop/templates.md` 補在 §3 Code-loop reviewer 的輸出格式裡,不影響設計審。
  - `06-代碼審與推送.md` 補了一列表格,句式與同表其他列一致。
- **圖譜摘要行五條**:四條在 `Systems/loop-convergence-recording.md`,一條在 `Systems/reversibility-governance-ledger.md`。都用 `WHY:` 前綴,帶 `[出處:]` `[因:]` `[test:]`,多數帶 `[不選:]` 或 `[代價:]`,與鄰居條目欄位一致。沒有不齊的欄位。

### 三問
1. **分層與依賴方向:有一處不對齊。**
   - 新碼放在 `cmd_canary` 之前、`_finding_seat_write_block` 同一帶,與鄰居放法一致。
   - 呼叫點在 `scripts/lumos:22683`,在兩道擋人檢查之後、寫帳(`:22688`)之前。
   - 沒有跨層直呼。
   - 不對齊的是 `file:` 依據那一串另立入口,沒走 `_validate_repo_ref` 或 `_nodehome_list`(見第一條)。
2. **命名與錯誤處理:大致對齊,有兩處小不齊。**
   - 常數、函式、事件名與「提醒:」開頭都對齊。
   - 寬接例外的位置也對:判讀函式自己整段接一次、`cmd_canary` 外層再接一次,鄰居的證據包流程也是這個寫法。
   - 不對齊的是 `bad_shape` 放的位置,以及編號正規式寫了三份。
3. **第二種做法:有。**
   - 主要一處是 `file:` 的路徑消毒、提交樹解碼與行數計算(major)。
   - 次要是 NFC 沒統一。
   - 作者說明過「為什麼不用既有的」有兩處,核對結果如下。
     - 不用 `_e2e_tree_blob`:理由屬實,它不分一般檔與其他型別,也不分「不在」與「git 失敗」。
     - 不另寫差異解析:改用 `_notelines_parse_hunks`,對。

我沒有跑測試:本席只對照結構,沒有驗修補的行為,也沒用 `r2-behavior-cases.json` 的案例,所以修補本身的修復效果我留作**未判定**。

不對齊共 4 條,其中 major 1 條
