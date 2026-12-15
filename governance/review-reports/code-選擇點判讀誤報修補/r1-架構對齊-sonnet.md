severity: major

## 1. 分層與依賴方向:對齊

- 新碼都放在 `scripts/lumos` 的 `_choice_layer_*` 區塊,和鄰居同層。
  - 旁證的讀取(`_choice_layer_src_of`、`_choice_layer_src_part`)走 `sc["rr"]`、`sc["rng"]`、`sc["guard"]["tenv"]`,和 `_choice_layer_code(sc["rr"], sc["at_sha"], …)`、`_choice_layer_ctx_here` 的取法一樣。
  - 判讀端的 `_ChoiceLayerCtx.src_entry` 靠建構子多收一個 `note_of`,做法和既有的 `text_of`、`doc_raw` 注入一致,沒有跨層直呼。
  - 判讀端驗引句時讀清單檔存的 `src_text`、不讀 git,這個方向和 `_choice_layer_doc_read` 讀判讀檔一致。
- 子程序一律走 `_lens_git`(`scripts/lumos:80946`),沒有自己開 `subprocess.run`,這點對齊。
- 取家節點用 `_impact_home_map` 和 `_home_systems`(`scripts/lumos:79141`、`scripts/lumos:91799`),和 `_choice_test_order`(`scripts/lumos:91807`)同一套。
- 筆記欄位讀取走 `_note_summary_entries`(`scripts/lumos:4936`)、`parse_decisions(n.fm_lines)` 和 `_slot_strip_keys`(`scripts/lumos:5445`),沒有另寫 frontmatter 解析。
- 引句比對沿用 `_choice_layer_quote_in` 和 `_kt_sit_quote_norm`;輸出消毒沿用 `_kill_esc`。
- 沒看到跨層直呼。

## 2. 命名與錯誤處理:大致對齊,有兩處小差異

- 命名對齊。`_CHOICE_LAYER_SRC_*` 常數、`_choice_layer_src_*` 函式、`_choice_layer_home_secs` 都沿用 `_CHOICE_LAYER_*`、`_choice_layer_*` 的前綴。
- 錯誤回傳對齊。`_choice_layer_src_commits` 回 `(None, 一句原因)`,和 `_choice_guard` 的 `(guard, why)` 同形。判讀端失敗用錯誤句加 `None`,和 `_choice_layer_basis_errs` 同形。
- 決策「作廢」的判法 `str(d.get("valid","true")).strip().lower()=="false"` 和 `scripts/lumos:4990`、`scripts/lumos:8376` 一致。
- 差異 A:`git log` 簽章顯示的關法,專案內本來就有兩種寫法(見下方 finding 2)。
- 差異 B:路徑字面化的寫法和專案主流不同(見下方 finding 3)。

## 3. 第二種做法:有 1 條 major,3 條 minor

### finding 1:另寫一支「條目是否已作廢」的判法

diff 為摘要條目自創了正則,專案原本已有用欄位解析判 `[status:superseded]` 的函式。

引句:「_CHOICE_LAYER_SRC_GONE_RE = re.compile(r"\[\s*status\s*[:：]\s*superseded\s*\]", re.IGNORECASE)」

對照:
- `_ns_superseded(line)`(`scripts/lumos:59644`)用 `slot_parse` 判,不會誤判引號或反引號裡的字。
- `scripts/lumos:78919` 在合約行(`IRREVERSIBLE_RE`)上的用法,和 diff 這裡處理的〈合約行〉(INVARIANT、CHECKPOINT、IRREVERSIBLE)是同一類。
- diff 的判法也處理了續行和全形冒號,這是它的理由。但 `_note_summary_entries` 已經把續行接回成一整條,所以那個理由撐不住「需要另一種判法」。
- ⚠ 鄰居本身不一致:`_COUNT_SUPERSEDED_RE`(`scripts/lumos:70393`)是另一條正則,`scripts/lumos:81190` 是字串子串比對。所以專案內已有三種做法,diff 加了第四種。
- 交編排者判:是統一改用 `_ns_superseded`,還是承認正則版是這一帶的慣例。我按錨點把「新增第二種做法」判 major。

severity: major
blocking: 是

### finding 2:`git log` 關簽章顯示的寫法,和既有包裝重複

引句:「r = _lens_git(rr, "-c", "log.showSignature=false", "log", "--no-merges", "-z"」

對照:
- `_secev_git`(`scripts/lumos:10879`)就是專門把 `-c log.showSignature=false` 包起來的包裝。
- 另一種寫法是 `--no-show-signature`(`scripts/lumos:65756`、`scripts/lumos:70760`)。
- ⚠ 鄰居本身不一致:`_secev_git` 屬秘密掃描區,與 diff 的 `_lens_git` 同底,所以我只判 minor。
- 專案裡沒有現成的「讀某檔的提交說明」函式,所以這支 `_choice_layer_src_commits` 不算重複讀 git log。

severity: minor
blocking: 否

### finding 3:路徑字面化的寫法和專案主流不同

引句:「"--", f":(literal){rel}")」

對照:
- 專案讀路徑清單的主流是全域旗標 `--literal-pathspecs`:`scripts/lumos:29469`、`scripts/lumos:53925`、`scripts/lumos:54971`、`scripts/lumos:66798`。
- `scripts/lumos:66714` 的註解明說兩種寫法併用會讓輸出變空。
- `:(literal)` 前綴只在 `scripts/lumos:32718` 的 `git checkout` 用過一次。
- diff 單獨用 `:(literal)`,效果同樣,但讓接手的人要在兩種拼法間猜。

severity: minor
blocking: 否

### finding 4:家節點路徑「去掉 .md 再補回 .md」

引句:「[h for h in sorted(f"{x}.md" for x in _home_systems(homes, rel)) if h in tenv.notes][:_CHOICE_LAYER_SRC_HOMES]」

對照:
- `_home_systems`(`scripts/lumos:91799`)回的是 `link_target` 正規化後的名稱,原本是給比對連結用。
- 要拿圖譜內路徑時,鄰居直接用 `homes.get(_nodehome_key(f), [])`,取到的已經是帶 `.md` 的路徑:`scripts/lumos:17793`、`scripts/lumos:88304`(後者接著 `env.notes.get(node)`)。
- diff 繞一圈再補 `.md`。名稱和筆記鍵的正規化若不同(例如 NFC),會被 `if h in tenv.notes` 靜默濾掉。
- ⚠ 鄰居兩種用法並存,只判 minor。

severity: minor
blocking: 否

### finding 5:`_situation_rule_test_core` 重複了 `_bind_name_problem` 內的載入平台設定那段

引句:「pd = load_platforms(repo_root) if repo_root else {}」

對照:
- `_bind_name_problem`(`scripts/lumos:28402`)已有同樣的 `try: pd = load_platforms(repo_root) except (ValueError, OSError): pd = {}`,再用 `_split_test_ref_ex` 拆前綴。
- `_situation_rule_args_problem` 現在連呼兩支,同一次呼叫載入兩次平台設定,拆前綴的判法也分在兩處。
- 它有重用 `_split_test_ref_ex` 和 `_unwrap_backticks`,結構還算對,所以只判 minor。

severity: minor
blocking: 否

不對齊共 5 條,其中 major 1 條。
