severity: major

沒有附加段。

我在複本裡逐項試過:`_lens_spec_code_files` 回傳值改成五個,呼叫端(`cmd_dispatch_lens_spec` 與測試)都跟上了。單模組、非 Gradle 專案的找測試資料夾行為沒找到回歸。開頭正規式在 1MB 輸入下沒有效能問題(約 0.5 秒),資料夾名含正規式符號、較短名字吃較長名字都處理對了。NFD 資料夾名、頂層符號連結指到專案外這兩種漏抽,計劃〈實務隱患〉已承認,不另列。

### F1 提交寫法的候選清單沒帶開頭清單,測試照綠
severity: major
blocking: 是,我改壞一處(提交寫法不傳開頭清單)後三支新測試全綠,而輸出已經錯了。

- 位置:`_lens_spec_commit_cands`,以及 `cmd_dispatch_lens_spec` 呼叫它的那一行。
- 我改壞的地方:把 `_lens_spec_commit_cands` 裡的 `_lens_spec_code_cands(text, dirs)` 改回 `_lens_spec_code_cands(text)`。
- 測試結果:`t_spec_path_top_dirs`、`t_spec_path_shared`、`t_spec_path_skipped_said` 全部 passed。
- 實際的錯:提交寫法下,計劃提到的 `core/only_late.kt` 只在凍結提交裡、會談目錄沒有。
  - 正確版輸出 `only_in_commit=['core/only_late.kt']`,改壞後變成 `only_in_commit=[]`。
  - 原因是「提交裡有沒有」的批次查詢只問候選清單,新模組底下的檔不在清單裡,整支被安靜漏掉。
- 為什麼測試沒抓到:`t_spec_path_skipped_said` 的提交寫法案例只用固定六種開頭的 `src/`,沒有任何測試用新模組開頭走提交寫法。
- 重現:我在複本臨時加了一支探針測試,用 `_lr_repo`、`_lr_commit` 建一份提交寫法的計劃,並在 `core/` 底下放一支只存在於提交的檔。
引句:「[sp for _k, sps in _lens_spec_code_cands(text, dirs) for sp in sps]」
file: `scripts/lumos:88522` 候選清單那一行。
file: `scripts/lumos:88758` 提交寫法呼叫端。

### F2 「超過上限」那一行的「至少」與新增的 JSON 欄位沒有測試守
severity: major
blocking: 是,下面四處我各改壞一處,新測試照綠,而輸出語意已經變了。

- 改壞 1:`cmd_dispatch_lens_spec` 呼叫 `_lens_spec_notes` 時把 `over_more=over_more` 改成 `over_more=False`。
  - 結果:記滿 200 支或時間預算用完時,輸出會寫「另有 200 支」而不是「至少 200 支」,三支測試仍 passed。
  - 原因:測試只在函式層驗 `_spec_path_over_line(..., True)`,從指令入口到那一行的串接沒有案例。
- 改壞 2:輸出 JSON 的 `"over_cap_more": over_more` 改成 `False`。測試只斷言 `over_cap_files`,新欄位 `over_cap_more` 沒人看,三支測試仍 passed。
- 改壞 3:`_spec_path_unknown` 去重用的 `unicodedata.normalize("NFC", body)` 改成 `key = body`。
  - 結果:同一條路徑的 NFC 與 NFD 兩種寫法會被各列一次,輸出也不再統一成 NFC;沒有案例覆蓋,測試仍 passed。
- 改壞 4:`_SPEC_PATH_GLOB_CHARS` 拿掉 `?`、`[`、`]`。
  - 結果:`zz/a?.kt` 這種含萬用字元的寫法會被列進「認不得」那一行;測試只用 `*`、`{`,仍 passed。
- 另外,把 `_spec_path_dirs` 裡的 `if p.is_dir():` 改成不算符號連結,測試也照綠。計劃明寫「指到資料夾的符號連結算資料夾」,但沒有案例守。
引句:「"over_cap_more": over_more, "unknown_prefix_files": unknown_files}」
引句:「_SPEC_PATH_GLOB_CHARS = frozenset("*?[]{}")」
引句:「key = unicodedata.normalize("NFC", body)」
file: `scripts/lumos:88129` 附近,`_spec_path_unknown`。

### F3 `./<認得的開頭>/…` 的檔安靜漏掉,認不得那一行也不列
severity: minor
blocking: 否,改之前就漏,這次只是補的那一行沒蓋到;影響限於寫法帶 `./` 的路徑。

- 重現:專案根有 `app/src/main/X.kt`,計劃寫 `` `./app/src/main/X.kt` `` 或 `./app/src/main/X.kt`。
- `_lens_spec_code_cands` 與 `_lens_spec_code_files` 都回空,`_spec_path_unknown` 也回 `[]`。
  - 裸路徑的正規式因前面是 `/` 而不匹配。
  - 反引號那條要求反引號後直接接 `app/`。
  - 認不得的判斷又因為「第一段含 `.`」把它當成「目前資料夾」排除。
- 這個排除理由對 `./<專案根真有的資料夾>/…` 不成立:檔存在、也沒被算進鏡頭或接手視圖,等於這次要補的「略過的要講」少了一類。
- 我用 `_lens_spec_code_files` 與 `_spec_path_unknown` 實跑確認。
引句:「if (not head or head in known or head[0] in "$~" or "." in head or ":" in head or head in CODE_SKIP_DIRS」

### F4 整行截斷會把名字的收尾標記截掉
severity: minor
blocking: 否,只在名字被跳脫後超過 1500 字時發生,內容仍在注入框內、不含可執行字元。

- 重現:20 支名字各含 110 個 ESC,呼叫 `_spec_path_unknown_line`。
  - 輸出 1501 字,結尾停在 `\u001b\…`,跳脫序列被切一半。
  - 開標記 `‹` 出現 3 次、收標記 `›` 只有 2 次,最後一個名字沒收尾。
- 前面幾處「名字包在一對固定標記裡」的約定,在這一行被打破。
- 現有測試只檢查長度與「…」結尾。
引句:「return line if len(line) <= _SPEC_PATH_LINE_MAX else line[:_SPEC_PATH_LINE_MAX] + "…"」

### 備註(⚠ 交編排者,計劃已承認、不列發現)
- 測試骨架「只有一個候選就不看列管的檔」:被測檔在沒有測試資料夾的 `core`、全專案只有 `app/src/test` 時,骨架安靜寫進 `app`。
  - 這是計劃〈不做〉與〈實務隱患〉明寫的取捨,測試也釘了(`S5 只有一個候選`)。
  - 但它正是「寫進錯的模組而不出聲」那一類,而 `near` 的資訊程式手上已有。要不要翻案由編排者裁。

最嚴重等級:major;blocking 共 2 條(F1、F2)。

審查用的複本與暫存已刪;被審 repo 我沒改任何檔。我跑 `git status` 時看到它有別人留下的未提交改動(`docs/.governance-log.jsonl` 與新的審查卷證資料夾),不是我造成的。
