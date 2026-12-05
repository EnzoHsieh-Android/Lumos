severity: major

## 發現

### F1 新結構守衛漏掉 `scripts/lumos` 裡兩個真實取用點,舊守衛抓得到、新守衛照綠
severity: major
blocking: 是
引句:「        elif isinstance(n, (_ast.For, _ast.AsyncFor)):」
file: `scripts/lumos:76301`(`cmd_dispatch_lens` 內的 `_lens_review_graph...` 一帶)與 `scripts/lumos:76331`

引句取自 diff 裡的 `_gp_binds`。壞在 `_gp_assign_binds` 只認「指派的右邊本身就是帶路徑旗標的呼叫」,或 `x or y` 的 x。它不認條件運算式(`a if c else b`)。

repo 裡有兩處正好是這個寫法:
- `r = _lens_git(Path(repo) if repo else Path.cwd(), "rev-parse", "--show-toplevel") if parts else None`
- 下一行起接 `root = Path(_git_line(r.stdout))`

走一遍:
1. 這行的右邊是 `IfExp`,`_gp_flag_call(IfExp)` 回 False,所以 `r` 不算路徑綁定。
2. 之後有人把 `_git_line(r.stdout)` 改回 `r.stdout.strip()`。
3. `_gp_hit` 找不到「路徑綁定」,不點。

最小重現:
- 在 `/tmp` 臨時 clone(`scripts/lumos`)把這兩處的 `root = Path(_git_line(r.stdout))` 都換成 `root = Path(r.stdout.strip())`。
- 跑 `python3.14 scripts/test_lumos.py -k git_toplevel_keeps`,輸出 `12 passed, 0 failed`。
- 跑 `-k git_path_strip`,輸出 `21 passed, 0 failed`。
- 直接呼叫 `_git_path_strip_sites` 掃同一份改壞的原始碼,回 `[]`。
- 對照組:`scripts/lumos:60050` 的普通綁定改成 `strip()`,守衛點到 `lumos:60051: r.stdout.strip()`。

歸因:有證據的修復回歸。守衛重寫(舊正則版換成 ast 版)造成。
- 修前(2263c81cf 的舊逐行正則守衛),對同一個改壞檔:`['76301->76304: root = Path(r.stdout.strip())', '76331->76334: root = Path(r.stdout.strip())']`。
- 修後(fcc5be04b 的 ast 版):`[]`。
- 這輪 r3 修補只改筆記、程式沒動,所以這是整份 diff 的守衛,不是 r3 修補造成。
- 我把兩版守衛邏輯各抽出來,餵同一份改壞的 `scripts/lumos` 字串跑。

被保護的是這個 diff 宣稱的「結構守衛涵蓋 scripts/lumos 全部路徑旗標取用點」。`t_git_path_strip_guard_cases` 的紅綠案例沒有條件運算式綁定的案例,所以補不到。

### F2 筆記對 scenario_probe 的行為描述不對
severity: minor
blocking: 否
引句:「目錄名以換行結尾的來源只會讓它拒絕執行,沒改」
file: `scripts/scenario_probe.py:708`

這句出自 `Issues/取git路徑去尾寫法剩餘不一致.md〈進度〉`(repair 差異內)。我在目錄名為 `h\n` 的 repo 實跑第 708 行那一步:
- `git rev-parse --absolute-git-dir` 印 `'.../h\n/.git\n'`。
- `strip()` 只吃最後的換行,結果是 `'.../h\n/.git'`。
- 後面的 `startswith(real_src + os.sep)` 判斷為 True。

所以不會拒絕執行,而是正常往下跑。「沒改」的結論成立(沒有行為差),但理由寫錯。第 745 行的 `splitlines()` 讀的是工具自建的副本 `tmp/repo`,也沒換行。這是文件精度問題。

### F3 shell 掛鉤 Issue 漏列 post-commit
severity: minor
blocking: 否
引句:「scripts/hooks/ 底下的 pre-push、pre-commit)開頭用命令替換取根,再 cd 進去,cd 失敗就 exit 0」
file: `scripts/hooks/post-commit:40`

`post-commit` 第 40 行是同一寫法:`REPO_ROOT="$(git rev-parse --show-toplevel)"`,接著 `cd "$REPO_ROOT" || exit 0`。我在目錄名為 `h\n` 的 repo 實跑,三支都印出 `cd: ...: No such file or directory`。

- Issue 的 `about_code` 與症狀只列 pre-push 與 pre-commit,漏了 post-commit。
- 該篇的「修好條件」寫「所有用命令替換取 git 路徑的 shell 掛鉤一起改」,沒有點名的人可能漏掉這支。
- 「靜默放行」也不精確:cd 失敗時 stderr 有訊息,只是流程照放行。

## 第 4 點逐題答

**a. 四支掛鉤取根(附實跑)**

做法:在臨時目錄真建 git repo,載入每支掛鉤、從子目錄呼叫。結果是呼叫函式後 `got` 等於 `os.path.realpath(目錄)` 才算對。

| 情境 | 修後 fcc5be04b | 修前 2263c81cf |
|---|---|---|
| `h\n` | 四支都對 | 四支都少一個換行(`.../h`) |
| `h\n\n` | 四支都對 | 未跑(本輪只跑修前的 `h\n`、`h `) |
| `h `(結尾空白) | 四支都對 | entry、ci、`_hookevent` 錯(吃掉空白);check-graph-sync 因本來就是 `rstrip("\n")` 所以對 |
| `h \n` | 四支都對 | 未跑 |
| 一般目錄 `plain` | 四支都對 | 四支都對 |
| 不在 git repo | entry、ci、`_hookevent` 回 None;check-graph-sync 的 `_repo_top` 回 `project_root`,這是它既有設計,不是回歸 | 未跑 |
| 目錄名以 `\r` 結尾 | 四支都少了 `\r` | 未跑 |

- 目錄名以 `\r` 結尾:文字模式把 `\r` 吞掉,這是已另開的 `Issues/取git路徑文字模式吃掉CR`,不歸這個 diff。
- 在 `.git` 裡面或裸庫執行:git 回非零、stdout 為空,四支都走 fail-open。
- impact-hook 的 `_common`:跑 `-k impact_hook_sibling_worktree_common`,4 passed。
- 變異驗證:把五處 `removesuffix("\n")` 各自改回 `strip()`,對應行為測試各自翻紅。
  - 四支取根翻紅的是 `t_hooks_git_root_keeps_dir_name_trailing_newline`。
  - impact-hook 翻紅的是 `t_impact_hook_sibling_worktree_common_dir_keeps_trailing_newline`,斷言是「只差結尾換行的另一個裸庫」那條,got 回了 wx。
  - check-graph-sync 那處另外被 `t_git_toplevel_keeps_dir_name_trailing_newline` 的結構守衛點到。

**b. `_wt_changed_nofilter` 兩份複本**

- 我抽出兩份整段函式文字比對,長度都是 6538,`True`,仍一字不差。
- `-k lwt_r3_nofilter_verbatim`:7 passed。
- 該測試用 ast 取兩邊的函式原文比全文,另外驗各自恰好一個定義、鉤子有呼叫它、沒有 status 與 diff 子命令。比的是真的全文,不是摘要。
- `--git-path index` 兩份同步改成 `removesuffix(b"\n")`。這處輸出結尾固定是 `index`,沒有可觀察的行為差,只有逐字守衛與結構守衛在管。

**c. 新守衛召回與誤報**

- repo 真實取用點:
  - 我另寫一個帶資料流傳遞的掃描(名字從路徑旗標呼叫傳遞出去,再看 strip 類呼叫),掃 `scripts/lumos`、`scripts/hooks/claude/*.py`、`scripts/scenario_probe.py`。
  - 除了 F1 的兩處(綁定形狀)和已知的 `scenario_probe`、`_git_out`、shell 掛鉤,沒有找到別的漏網取用點。
  - 掃描結果裡的 `lumos:71438` 等是我這份掃描沒有做流程感知造成的誤判,不是守衛問題。
- 假想寫法(repo 裡不存在,各判 minor):
  - 漏:`str.strip(r.stdout)`、`.partition("\n")[0]`、無條件 `[:-1]`、`re.sub`、`out = r.stdout` 再 `out.strip()`、旗標放在變數或 list 裡傳入、f-string 或 `shell=True` 字串形式、`self.r` 屬性、把結果經另一個函式回傳再 strip、`if/else` 兩邊各綁一次(取最後一次綁定)。
  - 抓得到:`check_output` 直接接、try 內、類別方法、walrus、`Path(...)` 包、lambda、推導式、`.decode()`、`[0]` 下標、tuple 解包、f-string 內、`--path-format=absolute` 排列。
- 誤報:repo 目前全綠,沒有找到會誤報的真實寫法。

## 修補鏡頭三問

1. 原問題修復效果:四支取根在 `h\n`、`h `、`h \n`、`h\n\n` 修前錯、修後對(表見上);兩版同一輸入,證據在 a 題。
2. 正常、錯誤與相鄰路徑:一般目錄、不在 repo、git 失敗在修前修後一致(a 題表);`-k git_toplevel_keeps` 12 passed、`-k hooks_git_root` 5 passed、`-k impact_hook_sibling_worktree_common` 4 passed。未驗:`scripts/lumos` 裡 `_events_root`、`_lint_wt_unready`、`_note_reread_git`、`cmd_spec_freeze` 四處,只做了讀碼與推演。它們的輸出結尾固定是 `.git`、狀態檔名或 `/`,新舊寫法結果一致,只有結構守衛在管。
3. 新發現同案例前後:F1 在修前舊守衛抓得到、修後新守衛抓不到(上面);F2、F3 是文件問題,兩版沒有程式差異。

shell 掛鉤新 Issue 的症狀與實況一致:目錄名以 `h\n` 結尾時,pre-push 與 pre-commit 的取根兩行都印出 `cd: ...: No such file or directory`,pre-push 走 `exit 0`,pre-commit 也是 `|| exit 0` 的設計。我的實測確認症狀、根因屬實。

## 圖譜固定席逐條判

- `Systems/lumos-cli-lifecycle` ★INVARIANT★(re-inject 只動 sentinel 之間):不影響。diff 沒碰 re-inject 與 CLAUDE.md 寫入。該節點新增的 WHY 行寫「守衛涵蓋掛鉤 .py」,F1 說明這句對條件運算式綁定不成立。
- `Systems/lumos-cli-read` ★INVARIANT★(search 排除 superseded):不影響。diff 沒碰 search 與狀態濾網。
- `Systems/測試假綠形態` ★INVARIANT★(還原翻紅釘要有前置斷言):新增兩個行為測試都有 ★前置★ 斷言(git 印出的根確實以換行結尾、worktree 確實建起來),五處變異都翻紅,符合。結構守衛部分見 F1。
- `Systems/CI回流開場提醒`、`Systems/掛鉤存活事件`、`Systems/改檔前推播`、`Systems/graph-sync-coverage`、`Systems/codex-harness`、`Systems/graph-sync-coverage`:不影響行為。改的是取根函式的去尾寫法,新增的 PITFALL 行與程式一致,測試綁定在。
- 其餘「超出上限只列名」的節點:這次 diff 不碰它們的主題,未逐篇讀。
- 殘留段「算不出來」:我沒有翻治理帳。本輪 diff 沒有增改席位問答列,不涉及換編號或換代理;未驗證。

## manifest 判定

只附 py 效能題與架構對齊題,沒有命中位置。併發類題目依規定判範圍外。py 效能題:這次 hook 取根多一次 `removesuffix`,沒有迴圈或新增外呼,無需表態。

## 角色卡

- be-api-compat:四支取根函式的簽名與回傳型態(`Path | None`)沒變;只有目錄名結尾是換行或空白的 repo 回值從錯的變對的,舊呼叫端沒有依賴舊錯值的地方。不影響。
- be-authz:本次沒有新增或改動端點。不影響。

## 未驗範圍

- 沒有跑不帶 `-k` 的全套。
- 沒有查 `git config --get core.hooksPath` 這類路徑值的 strip,不在 rev-parse 範圍。
- 沒有讀 r1、r2 席報告。

## 暫存

- 我的臨時目錄 `/tmp/lumos-seat-work/code-取git路徑只去一個換行/正確性-sonnet` 已照派工詞刪除。
- 變異測試翻紅時留下的系統暫存現場:
  - `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-bu9sq4id`
  - `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-87nw94eu`
  - `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-9reajyn4`
  - `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-6qp6dx3w`
  - `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-9ybs7yjl`
  - `gctl-run-mwifq8ef`(同目錄,時間吻合 `git_toplevel_keeps` 那次翻紅,未逐一確認內容,可能是我的)
- 同目錄還有大量其他 `gctl-run-*`(共約 520 個),不是我的,沒碰。

全份最高:major
