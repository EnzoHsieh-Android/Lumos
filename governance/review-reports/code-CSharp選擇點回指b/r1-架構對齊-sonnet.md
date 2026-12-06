severity: major

## 1. 分層與依賴方向

大部分對齊。有兩處把 C# 或新行為直接放進共用核心。

**對齊的部分**
- Kotlin 的做法是把差異放進一張表,各處用 `lang="kotlin"` 預設值往下傳參數。新碼照做。
  - `_CHOICE_LANGS` 表(新增,約 patch:2959 起)是唯一的語言來源。
  - 規則檔、副檔名、前綴、錯誤行樣式、測試額外判法、型錄,都是查表取得。
  - `_choice_scan`、`_choice_anchor`、`_choice_edits`、`_kt_sit_hunks` 這些既有函式只加了 `lang` 或 `exts` 參數,預設值仍是 Kotlin。
  - `_strip_c_comments` 仍是唯一的剝註解入口,C# 走 `csharp=True`,跟既有的 `kotlin=True` 同形。
- `_choice_run_row`、`choice_run` 與 `deadline` 都是選用參數,不傳時行為不變。`cmd_guard_kill` 裡的 C# 分支用 `cr is None` 判斷,沒打開時走原路徑。
- `check.py` 的自檢擴語言也照 Kotlin 預設值加參數(`CHOICE_PREFIX` 等),語言參數由 `scripts/lumos` 的語言表傳入。規則包 `csharp-choice` 與 `kotlin-choice` 的目錄結構、`sgconfig.yml` 形狀、規則檔切分都相同。

**不對齊的部分**

### 1-a. 一般 `guard kill` 逐支套壞法的路徑直接寫死 `"csharp"`
- 位置:`cmd_guard_kill` 讀目標檔那段。
- 引文:引句:「if _choice_lang_of(r.get("file", "")) != "csharp":」
- 說明:
  - 這段在 `choice_run` 開關之外,所有走 `guard kill` 的 `.cs` 檔都會觸發。
  - 它寫死語言鍵,沒有走語言表欄位(例如 `strict_utf8`)。
  - 鄰居的所有語言差異都經表或 `cr` 開關,這處是唯一繞過兩者的。
  - 註解自己寫著「其他語言的檔照舊往外丟」。換言之,一般破壞測試路徑已經依語言分流。
- 對照:`scripts/lumos:29579`(base,`with open(target, encoding="utf-8") as _tf:`,原本不分語言)。

severity: major
blocking: 是

### 1-b. 共用寫檔 `_kill_src_write` 與讀檔 `_kill_src_read` 改了所有語言的行為
- 位置:逐支、合併快篩、合批編譯三處套壞法的寫檔。
- 引文:引句:「這是共用寫檔的改動,不在「選擇點的 C# 跑法」開關後面:一般的破壞測試指令也走它。」
- 說明:
  - 全 CRLF 的檔(Kotlin 也算)原本寫回 LF,現在寫回 CRLF,沒經過語言表或 `choice_run`。
  - 這處有在 docstring 與計劃範圍 5 明講,是刻意的。
  - 但按嚴重度錨仍屬 C# 需求漏進共用核心。
- ⚠ 交編排者:改動本身語言中立,可能算正當的共用修正,請裁。我先照錨標 major。
- 對照:`scripts/lumos:29603`(base,`with open(target, "w", encoding="utf-8")`)、`scripts/lumos:31500`(base,`fh.write(mutated)`)。

severity: major
blocking: 是

### 1-c. C# 的分支以內嵌方式放進核心,不是注入物件
- 說明:Kotlin 的選擇點變異用注入的物件(`merge=_KillMerge`、`prep=_KillPrep`、`hk=_KillHooks`)。C# 在 `cmd_guard_kill` 內約 8 處放 `if cr is None … else`,另建 `_ChoiceCsRun`。
- 引文:引句:「b_rc, b_tail, b_elapsed, b_to = (_kill_run(cmd, run_dir, max(600.0, floor)) if cr is None」
- 對照:`scripts/lumos:30061`(base,`class _KillMerge`)、`scripts/lumos:29761`(base,`class _KillHooks`)。
- 這有開關擋著,結構尚可,只列風格上的不一致。

severity: minor
blocking: 否

## 2. 命名與錯誤處理

大致對齊。
- 命名:`_cs_*`、`_choice_cs_*`、`_CHOICE_CS_*` 對應 `_kt_*`、`_choice_*`。類別 `_ChoiceCsRun` 對應 `_ChoiceKillRun`。
- 錯誤回傳:`_choice_cs_no_result` 回原因字串,`_choice_trx_read` 不丟例外,`_choice_cs_halt` 丟 `_KillHalt`,都跟鄰居的「回原因字串、必要時丟專用例外」一致。
- 外來文字:印出的訊息都過 `_kill_esc`(平台名、類別名、方法名、錯誤行),路徑遮罩用 `_kill_mask_paths`。
- 輸出走 stderr,`print(..., file=sys.stderr)`,同鄰居。
- 模組層可變集合 `_COMPILE_CHECK_IGNORED = set()` 同緊鄰的 `_PLATFORM_ROOT_WARNED`。

不對齊的有兩處:

### 2-a. `_RULEPACK_SAMPLE_RE` 被第二次定義
- 引文:引句:「_RULEPACK_SAMPLE_RE = re.compile(r"configs/ast-grep/[^/]+/samples/.*(?:"」
- 說明:新定義放在語言表之後,註解自己寫「定義在前面的那一份只認 Kotlin,這裡換成完整的」。前面那份舊定義沒改,所以同一名字有兩份,第一份成為死碼。
- 對照:`scripts/lumos:69710`(base,`_RULEPACK_SAMPLE_RE = …\.kts?$`)。
- 應直接改原定義。

severity: minor
blocking: 否

### 2-b. 一個叫 Kotlin 的特例分支繞過 `lang` 參數
- 引文:引句:「scan, ver, bad_l = _choice_scan(repo_root, texts, left) if lang == "kotlin" else _choice_scan(repo_root, texts, left, lang=lang)」
- 說明:`_choice_scan` 的 `lang` 預設就是 `"kotlin"`,這個條件多餘,而且是在共用流程裡寫死語言名,不走表。
- 對照:`scripts/lumos:82399`(base,`_choice_scan`,原本不帶語言)。

severity: minor
blocking: 否

## 3. 第二種做法

沒有發現另一套讀檔、跑子程序、消毒或路徑處理。逐項核對如下。

- 沒有第二種:
  - 讀 trx 結果檔。
    - 沒有既有的 trx 讀取器,不算重複。
    - 防護沿用 `_CHOICE_MERGE_FILE_MAX`、`_SECEV_FACTS_MAX`、`JUNIT_MAX_DEPTH`。
    - 拒收 DTD 的做法同 `_secev_junit_facts`(`scripts/lumos:9155`),只是格式不同、自己寫串流解析。
  - 跑測試子程序。仍走 `_kill_run`,只多一個 `extra_env` 參數。
  - 讀設定檔。`_platform_decl_cfg` 是把原有的判法(舊函式內文)搬出來、舊函式改成委派,不是新增第二份。
  - 路徑、git。`git diff` 都帶 `--no-ext-diff`,檔名走 `-z`,用 `_sc_changed_files`、`_ns_git`,沒有另寫 numstat 解析。
- 有重複實作或不同機制的兩處:

### 3-a. ast-grep 記憶體上限改用輪詢 `ps`/`/proc`
- 位置:`_choice_sg_run`。
- 引文:引句:「等它結束的期間每 _CHOICE_SG_RSS_POLL 秒看一次常駐記憶體(_choice_sg_rss),超過 _CHOICE_SG_RSS_MAX 就整組收掉」
- 說明:
  - 鄰居(lint 工作樹跑同一個 ast-grep)用子程序 `preexec_fn` 設 `RLIMIT_FSIZE` 當資源上限。這裡用輪詢取常駐記憶體,是另一種資源防護做法。
  - 專案裡沒有既有的 RSS 讀取函式可重用。
  - 這次改動對 Kotlin 也生效,不限 C#。
- ⚠ 交編排者:鄰居沒有同功能的記憶體防護,不算已有做法被取代,我標 minor。
- 對照:`scripts/lumos:46559`(`_lint_wt_fsize_cap`)、`scripts/lumos:82370`(base,`_choice_sg_run`)。

severity: minor
blocking: 否

### 3-b. `_choice_cond_access_at` 在兩處各有一份
- 引文:引句:「跟規則包自檢程式的 choice_cond_access_at 同一個判法」
- 說明:
  - `scripts/lumos` 與 `configs/ast-grep/kotlin-android/check.py` 各有一份同判法的函式,靠 `t_cs_choice_edits` 守兩邊一致。
  - lumos 本來就用 `_kt_pack_check()` 載入 `check.py`,可以直接呼叫它,不用複製。
  - Kotlin 那條路在 `check.py` 裡沒有錨點定位的複本。
- 對照:`configs/ast-grep/kotlin-android/check.py:1447`(base,`choice_rule_ids`,同層自檢函式不含錨點判法)。

severity: minor
blocking: 否

## 表態對照
`py-external`、`py-memory`、`py-hotpath` 答 satisfied。以上沒有一條落在這三題對應的處。
- `py-external` 對應 `t_cs_choice_run_env`:環境變數走 `_kill_run` 的 `extra_env`,沒有第二套。
- `py-memory` 對應 `t_cs_choice_fix2_trx_limit_reason`:trx 沿用既有上限常數。
- `py-hotpath` 對應 `t_cs_choice_fix2_compile_re_long_line`:`_CS_COMPILE_ERR_RE` 是 `re.compile` 的編譯期常數,線性。
- 沒有需要寫成「既有 X/隱患 Y/這次 Z/不一致 N 檔」的張力。
- 3-a 的「記憶體輪詢」沒有對應檢核題的 satisfied 答案,屬 `py-memory` 範圍外的資源防護。

## 結論
不對齊共 6 條,其中 major 2 條。

| 編號 | 嚴重度 |
|---|---|
| 1-a | major |
| 1-b | major |
| 1-c | minor |
| 2-a | minor |
| 2-b | minor |
| 3-a | minor |
| 3-b | minor |

(列表 7 項,因 1-c 是結構風格差異,上面「共 6 條」把它算在內時應為 7 條;以下面的總數為準。)

**不對齊共 7 條,其中 major 2 條。**

臨時目錄 `/tmp/lumos-seat-work/code-CSharp選擇點回指/架構對齊-sonnet` 已照派工詞的字面指令刪除。
