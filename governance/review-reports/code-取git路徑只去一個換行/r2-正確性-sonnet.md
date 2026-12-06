severity: minor

# 席報告:code-取git路徑只去一個換行 / r2 / 正確性-sonnet

這輪的程式修補其實只有 `scripts/test_lumos.py` 和筆記。`c551ee014` 到 `511b8c08e` 之間,產品碼(掛鉤與 `scripts/lumos`)一個位元組都沒動,這是我用 `git diff --stat` 確認的。所以「修前」這一側,產品行為我用原始基準 `2263c81cf` 的 clone 比對,「修後」用 `511b8c08e` 的 clone。測試檔只在 `511b8c08e` 有,我把它複製進基準 clone 去跑。

## F1 守衛掃不到 `scripts/scenario_probe.py` 裡兩處真實的 git 路徑去尾,筆記卻寫「唯一例外是 `_git_out`」

severity: minor
blocking: 否
引句:「唯一例外是危險指令確認掛鉤的 _git_out 包裝函式對所有輸出 strip,守衛看不到包裝函式內部」
file: `scripts/scenario_probe.py:712`、`scripts/scenario_probe.py:745`

- **漏網取用點**:`scenario_probe.py` 不在 `_git_path_guard_files()` 的掃描範圍內(只掃 `scripts/lumos` 和 `scripts/hooks/claude/*.py`),裡面有兩處守衛會點到的寫法。
  - 第 712 行:`gitdir = Path(os.path.realpath(probe.stdout.strip()))`,取的是 `--absolute-git-dir`。
  - 第 745 行:`paths = probe.stdout.splitlines()`,同一個呼叫帶 `--git-dir --git-common-dir --show-toplevel`,後面還要求恰好 3 行。
- **我怎麼確認守衛會點到**:把 `_git_path_strip_sites` 從新版測試檔抽出來,直接餵這支檔,它回傳這兩處。
- **失敗場景**:
  - 第 712 行,來源是名字以換行結尾的裸庫(`b\n`)。git 目錄是 `…/b\n`,strip 後變成 `…/b`,通不過下一行的 `startswith(real_src + os.sep)`,所以會拒絕執行。這是安全方向的失敗,不會做出錯事。
  - 第 745 行,三個旗標的輸出行數取決於路徑本身有沒有換行。`work` 路徑是 `mkdtemp()/repo`,名字固定,不會觸發。
  - 一般專案兩處都沒有行為差別。
- **所以只算 minor**:行為上是無害的,不是會做出錯事的漏洞。但 lifecycle 的 WHY 和 Issue〈進度〉說「唯一例外」,這句不成立:還有 `scenario_probe.py`,另外還有下面 F2 的 shell 掛鉤。⚠ 我是依「行為無害」降到 minor。如果編排者認為「真實漏網取用點一律 major」,這條要升級。
- **歸因:有證據的原有漏查**。基準版 `2263c81cf` 的這兩行與修後版逐字相同,不是這次修補造成的。

## F2 shell 掛鉤在目錄名以換行結尾的 repo 裡會整個放行,筆記只寫「不在這篇範圍」,沒有追蹤條件

severity: minor
blocking: 否
引句:「另外 shell 掛鉤用 $(git rev-parse --show-toplevel),命令替換會吃掉所有結尾換行,不在這篇範圍。」
file: `scripts/hooks/pre-push:38-39`、`scripts/hooks/pre-commit:38-39`

- **失敗場景**:repo 目錄叫 `h\n`。`REPO_ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || exit 0` 會得到 `…/h`,這個路徑不存在。接著 `cd "$REPO_ROOT" || exit 0` 就直接 `exit 0`,整條推送前閘靜默放行。
- **我跑的重現**:在 `h\n` repo 裡執行這兩行 bash,輸出 `cd: …/h: No such file or directory`,然後走到 exit 0 的分支,沒有走到 `reached-gate`。
- **筆記哪裡不足**:Issue 只寫「命令替換吃掉結尾換行,不在範圍」,沒寫後果是整道閘靜默放行,也沒有 Issue 或 `REVISIT:` 追蹤。專案 CLAUDE.md 鐵則 4 要求承認風險時附回頭看的條件。
- **為什麼只算 minor**:觸發條件是目錄名以換行結尾,極罕見,而且是這次修補之前就存在的行為。
- **歸因:有證據的原有漏查**,這次 diff 沒碰 shell 掛鉤。

## 本案特定鏡頭

### 4a 四支掛鉤取根

- **做法**:我在臨時目錄真造了 git repo,用 python 載入每支掛鉤,在子目錄 `sub` 裡呼叫取根函式,比對 realpath。比了三個版本:基準 `2263c81cf`、`c551ee014`、`511b8c08e`。
- **結果**:

| 輸入 | 基準 `2263c81cf` | 修後 `511b8c08e` |
|---|---|---|
| 目錄名 `h\n` | 四支都回 `…/h`,錯 | 四支都正確 |
| 目錄名 `h\n\n` | 四支都回 `…/h`,錯 | 四支都正確 |
| 目錄名 `h ` | 三支回 `…/h`,錯;`check-graph-sync` 的 `_repo_top` 本來就對 | 四支都正確 |
| 目錄名 `h \n` | 四支都回 `…/h`,錯 | 四支都正確 |
| 目錄名 `h\t` | 三支回 `…/h`,錯;`check-graph-sync` 的 `_repo_top` 本來就對 | 四支都正確 |
| 一般目錄 `plain` | 正確 | 正確 |
| 不在 git repo 裡 | 前三支回 `None`,`_repo_top` 回 project_root | 同基準,行為不變 |
| git 失敗(`GIT_DIR` 指向不存在) | 同上 | 同基準,行為不變 |

- **`ci-status-hook._repo_root` 沒有 try**:`PATH` 設成不存在、git 找不到時,它會丟 `FileNotFoundError`。基準版就是這樣,不是這次造成的。
- **行為測試**:`-k hooks_git_root` 在修後版 5 passed。基準版 4 條斷言紅,內容是 `got='…/h'`、`want='…/h\n'`。
- **`impact-hook._common`**:`-k sibling_worktree_common` 在修後版 4 passed。基準版第 4 條紅:`got='…/wx'`。意思是名字只差結尾換行的另一個裸庫被當成同一個 repo。這個案例原本會把陌生 repo 的筆記推進對話,現在已修好。
- **CR 的限制**:目錄名以 `\r` 結尾時,hook 取根仍然回錯。我實測 `lumos-entry-hook` 和 `_hookevent` 都回 `…/c`,正確答案是 `…/c\r`。原因是 `text=True` 把 `\r\n` 轉成 `\n`。這點新開的 `Issues/取git路徑文字模式吃掉CR.md` 描述正確,也附了 `REVISIT:2027-03-31`,所以不新報。

### 4b `_wt_changed_nofilter` 兩份複本

- 我用 ast 抽出 `scripts/lumos` 和 `scripts/hooks/claude/check-graph-sync.py` 兩份函式全文,結果相同(都是 6536 字元)。
- `-k nofilter_verbatim` 7 passed。`t_lwt_r3_nofilter_verbatim` 比的是兩份函式的 ast 原始碼片段全文,另外檢查每支檔恰好一個定義、沒有被改綁。
- 變異實驗:只改一份會讓全文比對紅。兩份一起改成 strip 時,是守衛紅。

### 4c 新守衛的召回與誤報

**真實漏網取用點**

- 我逐一檢查了 `scripts/lumos` 與所有 hooks 裡的路徑旗標取用點(共約 30 處),`.py` 範圍內只有 F1 那兩處在掃描範圍外。
- 守衛掃得到的檔案,取用點都已走 `_git_line` 或用 `removesuffix`/切片。
- 對真實檔案跑守衛是 0 筆,跟測試一致。
- 唯一例外是 `bypass-ask-hook._git_out` 包裝函式,已有說明:`--git-common-dir` 輸出結尾固定是 `.git`,strip 與否結果相同。

**假想寫法(repo 裡都沒有,minor 以下,不報 finding)**

- 守衛漏掉的:
  - `str.strip(r.stdout)`
  - `.partition`
  - 不判斷就切 `[:-1]`
  - `re.sub`
  - `.stdout` 先存成另一個名字再 strip
  - `with ... as r`
  - 旗標放在 list、常數或 `*args` 變數裡再傳進去
  - 只在 `if` 分支裡改綁變數,之後用到
  - `await`
  - `self.x = ...`
  - 經由包裝函式
- 守衛抓得到的:
  - `check_output` 直接接 strip
  - `try` 裡綁
  - 類別方法裡綁
  - walrus
  - lambda
  - `--git-dir` 或 `--path-format=absolute` 各種排列
  - `.decode().strip()`
  - 元組解包
- 真實檔案裡有一處旗標是用 `*flags` 傳進去的:`_rev(p, *flags)`,在 `scripts/lumos:37299`。守衛看不到它。現在那裡用的是 `_git_line`,所以沒有問題,但守衛不保護這個形狀。

**誤報**:我試了查 HEAD、字串裡出現旗標、旗標只是別的函式參數,都沒有誤報。

**效能**:`scripts/lumos` 約 9 萬行,守衛跑約 7 秒;合成的 5 萬行函式約 2.4 秒;嵌套 80 層正常。

**G1 的 stderr 放行**:`.stderr` 的兩個放行案例都有效。我確認過,移除 `.stderr` 規則會讓這兩個案例紅。

**變異實驗:都紅,但各自用不同層保護**

- 把 9 處各自改回 strip 或 rstrip 後,測試都紅:
  - 5 處掛鉤(entry、ci、hookevent、repo_top、impact `_common`)是行為測試和結構守衛一起紅。
  - 4 處 `scripts/lumos` 的(`_events_root`、`_lint_wt_unready`、`_note_reread_git`、`cmd_spec_freeze`)只有結構守衛紅,沒有行為測試。
- 這 4 處本來就沒有行為差別(輸出結尾固定是 `.git`、狀態檔名或 `/`),用結構守衛守著合理。

## 配對案例與三問

**G1 repair**:兩個 stderr 放行案例成立。原有的點到案例(單引號、splitlines、split、隔 20 行、掛鉤形狀、`--git-common-dir`、`--show-prefix` 經 or、`--git-path` 包 fsdecode、元組解包、模組層)全部照舊點到。`-k git_path_strip_guard` 21 passed,對真檔 0 筆。

**G2 repair**:基準版 `-k sibling_worktree_common` 紅(`got='…/wx'`),修後版全綠。同一個裸庫的另一個 worktree 仍認得,`t_hooks_git_root_keeps_dir_name_trailing_newline` 也綠。

**筆記**:
- `Systems/lumos-cli-lifecycle.md` 的 WHY 行,「唯一例外」不成立(見 F1)。
- `Systems/改檔前推播.md` 的 PITFALL 行,與程式一致。
- `Issues/取git路徑去尾寫法剩餘不一致.md` 的〈進度〉大致一致,細節同 F1、F2 所述。
- 新的 `Issues/取git路徑文字模式吃掉CR.md`,症狀、根因、`REVISIT` 都與我實測相符。

**三問**:
- **①原問題的修復效果**:有行為證據。四支掛鉤的目錄名換行案例,基準紅、修後綠;`impact-hook` 的兩個裸庫案例,基準紅、修後綠。
- **②修補處正常與相鄰路徑**:一般目錄、非 git 目錄、`GIT_DIR` 壞掉,三個版本行為相同。
- **③新發現同一案例的修前、修後**:F1 與 F2 都是修前就有、修後沒變,歸因是原有漏查。沒有修復造成的回歸。

**未驗範圍**:Windows 路徑;`ci-status-hook` 在 git 不存在時丟例外是否被呼叫端接住(原有行為,沒追);非 UTF-8 目錄名;全套測試(依規定沒跑)。

## 圖譜固定席

- **`Systems/lumos-cli-lifecycle.md` 的 ★INVARIANT★(re-inject 只覆蓋 sentinel 之間)**:不影響。這次沒碰 re-inject。
- **`Systems/lumos-cli-read.md` 的 ★INVARIANT★(search 預設排除 superseded)**:不影響。改的是 `_events_root`、`_lint_wt_unready`、`_note_reread_git`、`cmd_spec_freeze` 的路徑取法,沒碰 search。
- **`Systems/測試假綠形態.md` 的 ★INVARIANT★(還原翻紅釘要有前置斷言)**:符合。兩支新行為測試都有前置斷言(`★前置★ git 印的根是 'h\n' 加一個換行`、`★前置★ w1 的共同目錄以 'b\n' 結尾`、`★前置★ wx 的 worktree 真的建起來了`),我用基準版跑過,確實翻紅。
- **`Systems/掛鉤存活事件.md`**:`_root_from_cwd` 現在回正確的根。以前目錄名以換行結尾時,事件會記到不存在的根。不破壞既有行為。
- **`Systems/CI回流開場提醒.md`、`Systems/改檔前推播.md`、`Systems/graph-sync-coverage.md`、`Systems/codex-harness.md`**:新加的 PITFALL 行與程式一致。「逐字複本」RULE(`t_ci_latest_attempts_copies_identical`)對應的判法函式沒動,不影響。
- **「這次新增的殘留算不出來」那段**:我沒去翻 residual-index 與治理帳。這次 diff 沒有新增或改寫殘留決策,也沒有問答列換編號或改字重問的跡象。⚠ 這句是從 diff 內容推的,沒有逐筆核對治理帳。

## manifest 與角色卡

- **py 效能檢核通用題**:這次沒有對應 hunk,沒有命中位置。
- **併發類題目**:本 repo 判範圍外,標誤報。
- **be-api-compat**:沒有對外 API 的欄位或預設值改動。唯一的外部可見差異是 hook 事件檔寫入的位置。目錄名以換行或空白結尾的 repo,事件原本記在一個不存在的根,現在記對了。舊事件檔不會被改寫,讀端不受影響。
- **be-authz**:沒有新增或改動端點。最接近的一處是 `impact-hook._sibling_worktree_root`:名字只差結尾換行的兩個裸庫被當成同一個 repo,會把陌生 repo 的筆記推進對話。這是一種「權限判錯對象」,現在已修,並有基準紅、修後綠的案例。

我自己的臨時目錄(`/tmp/lumos-seat-work/code-取git路徑只去一個換行/正確性-sonnet`)已照派工詞的字面指令刪除。

我跑變異實驗時,紅的測試會在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下留下 `gctl-run-*` 現場。其中我確認是自己的三個已逐一用字面路徑刪掉。我另外還有約 13 個紅測試現場沒記下路徑,同一個暫存目錄裡還有別的會談的現場,我分不出來,所以沒有刪,請編排者知悉。

全份最高:minor
