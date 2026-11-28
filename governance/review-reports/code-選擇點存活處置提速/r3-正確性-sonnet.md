severity: minor

(鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/f518de75…json.warming` 不存在,沒有鎖需要處理。)

## C1 `_trusted_decl_ref` 的「沒有主線時,預設那份說明照舊不出聲」沒有任何測試守
severity: minor
blocking: 否,行為目前正確,只是這次修補新增的保持性主張沒有測試釘住。
引句:「不讀起點時,why_text 有 no-mainline 那句就附上(choice.skip_dirs 用,代碼審 r2:主線不叫 main/master 時要看得到原因);預設那份沒有,照舊不出聲。」

1. 狀態:repo 沒有 main 或 master,只有 develop。`_trusted_decl_ref(..., no_mainline_reads_base=False)` 不帶 `why_text`。這是派工鏡頭目標架構段的呼叫端,在 `scripts/lumos:73324`。
2. 目前行為是回 `(None, None)`,整段回空字串,不出聲,與修前一致。
3. 翻紅重現:在複本裡替 `_TRUSTED_REF_WHY` 加一行 `"no-mainline": "找不到主線 X"`。派工鏡頭目標段就會多印「(目標架構)⚠ 找不到主線 X」,跟修前的不出聲不同。
4. 跑 `-k arch_target`,181 支全綠。單跑 `t_arch_target_no_mainline_or_fork_not_silent` 也 5 條全過,因為它只檢查「分支寫的規則沒附上」,沒檢查「沒有說明句」。
5. 建議:在該測試的 ① 補一條斷言,要求 `arch_text` 沒有「找不到主線」。
6. 歸因:有證據的原有漏查,這是新補的測試缺的那一條,不是行為回歸。
   - 修前 ac3c5dd1f:`_trusted_decl_ref(root, base, False)` 回 `(None, None)`。
   - 修後 1248edb59:同樣回 `(None, None)`,行為相同。
   - 上面的翻紅只有在修後版才能做,因為修前版沒有這條分支。

## 三問的答案

### ① 原問題的修復效果(新測試是否真的抓得到,逐項在複本改壞驗過)

| 改壞內容 | 被抓到的測試 |
|---|---|
| `_trusted_decl_ref` 沒有主線時照讀起點 | 紅:`S1 沒有主線(只有 develop、範圍起點帶設定)` 一條 |
| 可信版本改讀範圍起點(不算分叉點) | 紅:`S1 增量推送` 一條 |
| 拿掉 no-mainline 說明常數 | 紅:`t_choice_skip_dirs_no_mainline_note` 一條 |
| 拿掉「工作目錄原文提到 skip_dirs」的過濾 | 紅:「工作目錄沒設」一條 |
| glob 字元只擋 `*` | 紅:`de[bug]`、`deb?g` 兩條 |
| 拿掉「以 Main 結尾」判斷 | 紅:commonMain、androidMain、整條路徑共三條 |
| 段數下限 3 改 2 | 紅:`src/debug` 一條 |

- 修前 ac3c5dd1f 沒有這些測試,所以「修前紅、修後綠」的案例無從取得。修前行為只靠程式碼比對,這部分未判定。
- 在修後版用上述改壞逐項驗過,測試都抓得到。

### ② 修補處的正常、錯誤與相鄰呼叫路徑
在 `git init -b develop` 的 repo 裡,兩版各呼叫 `_trusted_decl_ref` 四種形狀,結果如下:

| 呼叫形狀 | 修前 | 修後 |
|---|---|---|
| 預設(分級、推送檢查) | `(起點, None)` | `(起點, None)`,相同 |
| `False`(派工鏡頭目標) | `(None, None)` | `(None, None)`,相同 |
| 角色鏡頭 `why_text=_TRUSTED_REF_WHY_ROLE` | `(起點, None)` | `(起點, None)`,相同 |
| `False` 加 `_TRUSTED_REF_WHY_SKIP` | `(None, None)` | `(None, 「找不到主線…」)`,這是唯一新增的行為 |

- 其他呼叫端:`scripts/lumos:41875`(角色)、`66532`(分級)、`67668`(推送檢查)、`73324`(目標架構),全部不變。
- `-k no_mainline` 7 條綠,`-k choice_points_skip_dirs` 29 條綠。
- 說明句只在有主線以外的原因時印,已用「develop 且工作目錄設了 skip_dirs」與「沒設」兩案驗過。
- 沒有主線時的說明句與全挑結果成立。

### ③ 新發現在兩版的結果
只有 C1 一條。修前沒有這條分支,所以對照只能看上面 `(None, None)` 兩版相同。

## 已讀、無 finding

- **設定讀法與可信版本**:`_choice_skip_dirs_at` 讀 `merge-base(範圍起點, 主線)` 那一版,首推與全零起點直接當沒設,git 失敗與讀不懂各有路徑。
  - 增量推送、無主線、孤兒分支(無共同祖先)、分叉點算不出,都走全挑。
  - 以上只會多挑、不會少挑。分支才加的設定不生效,已用增量案例驗過。
- **三處是否同一判法**:choice-points、choice-kill、推送前都經過 `_choice_changed`(`scripts/lumos:78958`),範圍都來自 `_choice_range`,判法相同。
- **形狀與比對**:`_choice_skip_dir_ok` 擋掉 glob 字元 `* ? [ ]`、空段、`.`、`..`、`./` 與 `/` 開頭、反斜線,也擋 main、`*Main` 與測試 source set。`<dir>/**` 配 `fnmatch`,不吃 `debugger`。
  - `fnmatch` 在 POSIX 區分大小寫。
  - 「每項只准 `dir` 與 `why`」與「src 前至少一段模組」跟計劃的〈做法〉一致,屬作者比計劃嚴的部分。

## 未驗範圍(也列出以供編排者參考)

- **本機沒有 main 或 master 分支的環境**(例如 CI 的 detached checkout,只有 `origin/main`):`_mainline_ref` 只認 main、master 與它們的 upstream,不認 `origin/main`。這時 skip_dirs 不生效、全挑。
  - 方向是安全的,現在會附說明句。
  - 本機放行後 CI 是否重判選擇點閘,我沒查。
- **本機 main 已含被審分支提交**:例如先本機合併再推分支,`merge-base` 會落在分支自己的提交。這時分支上較早推過的設定會被當成可信版本。
  - 這是 `_lens_trusted_ref` 對所有呼叫端的既有語意,不是這次新增的行為。
  - 我沒動手驗,只憑讀碼。
- 分支在設定進主線之前分出、之後沒合主線的情況:會全挑,屬保守方向,不算錯。

臨時目錄(複本與探針)已用字面絕對路徑刪除。

最嚴重:minor
blocking 條數:0
