severity: minor

總覽:我讀完整份程式包差異、修補差異與派工詞,把修補前(51f9d24)和最終版(531d1bb)各 clone 一份實跑。找到兩條 minor,沒有 major 和 blocker。實驗目錄已用編排者給的字面指令刪除,子程序都已收乾淨。

## 發現

### F1 中斷訊號「先 SIGTERM、再 Ctrl-C」混送時,整專案檢查的暫存樹會漏掉
severity: minor
blocking: 否
引句:「    with _situation_rule_signals(hint=_EVIDENCE_PACK_HINT, force_msg=_EVIDENCE_PACK_FORCE, force_rc=130) as st:」

- 位置:`scripts/lumos` 的 `_evidence_pack_run`,外層處理器。內層是 `_lint_new_run_projects` 裡的 `_situation_rule_signals(..., debounce=2.0)`。
- 失敗場景:整專案檢查階段(`.lumos/lint-project.json`)被巢狀裝了兩層處理器。內層接 SIGTERM 和 SIGHUP。SIGINT 只有進來前是 Python 預設才接手,所以這時是外層接。兩層各自計數,「第二個訊號強制結束」的規則就被拆開。
- 實測:先 SIGTERM、0.3 秒後 SIGINT,內層清理(`git worktree remove`、刪暫存)被外層的第一次 KeyboardInterrupt 打斷,系統暫存區留下 `lumos-lintproj-*/sarif-base-0`。
- 沒有造成孤兒程序,`lintbase-*` 也刪掉了。殘留是一個幾乎空的資料夾,一天後的清殘骸會收。所以我只標 minor。
- 同一種訊號連送兩次時,debounce 2 秒會把第二個吞掉,看不到這個現象。
- 現有 `t_evidence_pack_sigterm_reaps` 只在檔案命令階段送訊號,沒覆蓋整專案階段,也沒覆蓋混合訊號。
- 重現與結果(`exp1` 是我的臨時 repo,命令是 `sh -c 'echo $$ >> pids; sleep 120' {LINT_SARIF_DIR}`):

| 版本 | 命令 | 結果 |
|---|---|---|
| 修前 51f9d24 | `drv.py … SIGTERM,SIGINT proj 2.0 0.3`,跑 2 次 | rc130,第 1 次就留下 `lumos-lintproj-n_1cqvo6` |
| 修後 531d1bb | 同一命令,跑 2 次 | rc130,第 2 次留下 `lumos-lintproj-_0di6ia8` |

- 歸因:有證據的原有漏查。兩版都有,而且是隨時機出現,不是每次都漏,不能算修補造成的回歸。

### F2 截斷估算偏小,條目很多時會多刪,超過約 11 萬筆時整批清空
severity: minor
blocking: 否
引句:「        acc += len(_evidence_pack_dump(items[n])) + 4」

- 位置:`_evidence_cut_tail`。單筆條目獨立序列化,比放在整份文件裡短約 9%,所以估算偏小,實際刪的筆數比需要的多。
- 失敗場景:原始條目很多時,多刪的量是整份大小的 9%,可能比 1 MB 預算還大。
  - 6 萬筆 lint:只留 1768 筆、約 291 KB,預算本來可留約 6 千筆。
  - 20 萬筆 lint:條目全刪,檔案只剩 547 位元組,`omitted` 記 200000。
  - 2 萬 lint、2 萬 pitfalls、3 千密鑰:1.0 MB 內,耗時 2.4 秒、記憶體約 190 MB,正常。
- 這不是資源失控:時間和記憶體都有界(20 萬筆約 6 秒、440 MB)。問題是證據品質。檔頭有記 omitted,所以不會謊報,只是比預算該留的少。
- 重現:`python3.14 bench.py <lumos> 200000 0 0`,呼叫 `_evidence_pack_build`。
- 修前 51f9d24 同一輸入也是 0 筆(60000 筆時留 1553 筆),修後 60000 筆留 1768 筆。
- 歸因:有證據的原有漏查。修補只改了序列化(ASCII 改 UTF-8),沒有改估算法。

## manifest 判定

`scripts/lumos:81627` 命中的是 `fd = os.open(path, os.O_RDONLY | ...)`,在 `_read_nofollow_capped` 裡,不是內建 `open(`。判定:誤報。

- `os.fdopen` 失敗時有 `os.close(fd)`,成功後立刻進 `with fh:`,讀完會關。
- 開檔前 `_repo_file_lstat_why` 已用 lstat 確認是一般檔,擋掉 FIFO 這類會卡住的檔。
- 最多讀 cap+1 位元組,記憶體有界。

## 本案三問

1. **原問題修復效果**
   - 截斷改量 UTF-8 位元組:實測中文長檔名的 3 千筆密鑰命中仍能收進 1 MB 以內(1040077 位元組,0.18 秒)。
   - 密鑰列最後也可刪:已驗到(2 萬 lint、2 萬 pitfalls、3 千密鑰,密鑰只留 2000 筆)。
   - 其他組的修復我沒有逐個重跑,標未判定。
2. **修補處的正常、錯誤與相鄰路徑**
   - 檔案命令階段的 SIGTERM、SIGINT、SIGHUP 各一次:從程式讀來已收掉程序群組並刪暫存,測試也斷言了這點。
   - 整專案階段的 SIGTERM、SIGINT、SIGHUP 各一次:實測 rc130,程序已死,`lintbase` 和暫存都乾淨。
   - 兩次 SIGINT:走強制結束,留下 `lintbase-*` 和 `lumos-lintproj-*`,與程式註解記載的設計一致。
   - 兩次 SIGTERM:被內層 debounce 擋成一次,不是強制結束。
3. **新發現的同一案例修前修後**:見 F1、F2,兩版相同。

## 其他鏡頭

- **執行緒與孤兒程序**:evidence-pack 開的子程序有新增告警閘宣告的命令(登記在 `_LINT_WT_REG`,第一次訊號由 `_lint_wt_end`/`_lint_wt_reap` 收,第二次由 `on_force` 收)、整專案命令(在 `_KILL_RUN_LIVE`,兩階段都收得到)、`git show`/`git worktree add`(`subprocess.run` 被中斷時會殺子程序)。
- **未重現的疑慮**:`_lint_spawn_mask` 只擋 SIGTERM,`handler=False` 時 `hup_prev` 為 None,所以 SIGHUP 和 SIGINT 沒擋。理論上它們落在 `Popen` fork 之後、`_lint_wt_register` 之前的窗口時,那條檢查命令會變孤兒。窗口是毫秒級,我沒能重現,不計入 finding。
- **時間預算**
  - 派工掛鉤重叫:舊版 lumos 不認 `--evidence=` 時是 argparse 立即 rc2,重叫總時間遠小於 `_cap`。
  - 讀端時間:新版 lumos 在讀證據包前就起算 `_t0`,圖譜段的 deadline 有扣掉讀包的時間。
  - 讀端記憶體:1 MB 讀上限正常。6 千筆 lint 加 2 千筆密鑰組字只花 0.025 秒。
  - 未驗:來源狀態列沒有筆數上限(3 千列 detail 會組出 1 MB 的文字),但實際只有工具自己寫的 4 列左右,不構成場景。
- **evidence-pack 本身的時間**:全程沒有總時限。新增告警閘是專案預算(預設 300 秒),`git show` 逐檔取出沒有逾時,這是原有行為,且派工詞要求放背景跑。

## 圖譜固定席

- `pitfalls-code-loop`(RISK):不受影響。掛鉤只多一個選配參數,範圍判定、消毒、快取仍在 lumos 端。
- `guard-kill`(INVARIANT):不受影響。`_situation_rule_force_exit` 新增的 `on_force` 用 `getattr(st, "on_force", None)`,guard kill 沒設時行為不變;rc 優先序和 `--json` 純度的路徑沒被碰。
- `lumos-cli-read`(INVARIANT):不受影響。search 的 superseded 濾網沒被改動。
- `bound-tests-gate`(INVARIANT):不受影響。diff 只新增測試,沒改 `code-loop check` 的跑法。
- `loop-convergence-recording`(RISK):不受影響。差異沒碰收斂記錄與帳本寫入。
- `lumos-cli-lifecycle`(INVARIANT):不受影響。改的是 hook 與 `HELP_WHEN` 新增 `evidence-pack`,沒動 sentinel 注入。hook 在 `ANCHOR_FILES`,要走 anchor approve,不是行為破壞。
- `design-loop`(INVARIANT):不受影響。`--spec` 路徑只多一行「不理 --evidence」的提醒,處置閘沒動。
- `reversibility-governance-ledger`(RISK):不受影響。

「這次新增的殘留」:`17c72e58..531d1bb3` 內 `governance/residual-index.json` 與 `docs/.governance-log.jsonl` 都沒有 residual-ask 變動,所以沒有新增殘留需要逐條答。

## 修補回歸對照

| 項目 | 結果 |
|---|---|
| 修復:UTF-8 位元組量截斷,中文密鑰不撐破 1 MB | 已驗(修後 1040077 位元組);修前沒有同一案例的行為證據,歸未判定 |
| 保留:正常路徑未超上限時 | 已驗 1 萬筆 lint(998334 位元組,僅 omitted 3861)走截斷以內的路徑;逐位元相同性沒驗 |
| 修復:`bad_range` 代碼 | 只讀程式,沒跑,未判定 |
| 保留:`spec-freeze` 的 `--out` 與讀檔(拆成共用函式後) | 沒跑 `-k spec_freeze`,未判定 |
| 保留:證據包寫檔、路徑防護 | 沒驗(整合席範圍) |
| 修復:中斷與暫存清理 | 已驗(見上) |

最高嚴重度:minor
