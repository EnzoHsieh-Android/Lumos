severity: major

## F1 補取寫到一半失敗,留下的半截檔之後被當成「已取出」,指令照跑

severity: major

blocking: 是

引句:「self._hidden = frozenset(n for n in names if not os.path.lexists(self.root / n))」

file: `scripts/evidence_sparse.py:83`

依據: repro: 在 8→40 MB 的暫時磁碟映像上建小型稀疏版本庫(一份 5,200,000 位元組的 `governance/review-reports/L1/big.md`),把剩餘空間壓到約 2 MB,再跑 `lumos loop status L1`

```
$ git ls-files -t governance          → S governance/review-reports/L1/big.md
$ python3.14 …/scripts/lumos loop status L1
[證據補取] 1 份審查證據原本沒取出,已從版本庫放回 …/mnt/r
⏳ 還需連續 2 輪乾淨才算收斂(L1 目前跑了 0 輪)
rc=1
$ ls -l governance/review-reports/L1  → 0 big.md
$ git status --porcelain              →  M governance/review-reports/L1/big.md
```

1. 輸入:磁碟快滿時,任何要補證據的指令。git 回報 `error: unable to write file`,但留下 0 位元組(或半截)的檔。
2. 走到 `_add`(`scripts/evidence_sparse.py:185-186`):只把 stderr 字串傳回去,不看回傳碼。
3. 第 168 行用 `_missing` 重問,而 `hidden()` 把「磁碟上存在」的檔一律當成不缺。所以 `left` 是空的,`fetch` 回報成功。
4. 結果是指令拿空檔往下算,還印「已從版本庫放回」。之後的 `git add -A` 會把空檔提交進去,等於損壞證據。
5. 指名的迴圈資料夾原本就在磁碟時(`writes` 非空),第一次會擋下,訊息是「還缺 0 份」。同一指令再跑一次就放行。我用 `refcheck <那份檔>` 實測:第二次 rc=0,檔仍是 0 位元組。
6. 這違反計劃的「補完再問一次,還缺就是失敗。git 本身失敗(物件抓不到、磁碟滿…)也是失敗」。
7. 現有 S4 測試沒有「git 失敗但檔已落地」這一型,所以照綠。
8. git 被強制終止時應該也會留半截檔,這一條我沒有重現。
9. 修法方向:git 回傳碼非 0 就失敗,並清掉或重新標記這次寫壞的檔。只看回傳碼不夠,因為第二次執行仍會放行。

## F2 稀疏工作樹裡,不需要證據的指令也做兩次全量掃描

severity: minor

blocking: 否

引句:「return tree.fetch(loops, files, (need or {}).get("each", ()), writes)」

file: `scripts/lumos:117130`

依據: file: `scripts/evidence_sparse.py:136`

1. 輸入:稀疏工作樹裡跑 `lumos search x`、`context` 或掛鉤叫的任何 `EVIDENCE_FREE` 指令。
2. `need` 是 None,仍會走 `tree.mentioned(says)`,它第一行就呼叫 `hidden()`:一次 `ls-files`,加上對 24,028 份檔各做一次 `lexists`。
3. 接著 `fetch` 在 loops、files、globs、writes 全空時,照樣呼叫 `_missing` → `hidden(fresh=True)`,整套再做一次。
4. 本機實測(負載約 180):`hidden` 0.35 秒,空的 `fetch` 再 0.42 秒,每支指令合計多約 0.9 秒。
5. 計劃寫的是「指名迴圈要讀審查帳,約 0.2 秒」,沒算到不用證據的指令。
6. `ls-files` 超過 60 秒時,連不需要證據的指令也會被擋下。
7. 修法方向:`says` 裡沒有任何證據路徑、也沒有 globs 和 writes 時直接返回;`fetch` 空手時不重掃。

## F3 閘先把 `--dispatch` 之類的管線輸入讀掉,指令拿到空內容

severity: minor

blocking: 否

引句:「says.append(Path(getattr(args, dest)).read_text(encoding="utf-8", errors="replace"))」

file: `scripts/lumos:117124`

依據: repro: `python3.14 scripts/lumos seat-check rep.md --dispatch <(cat dp.json) --seat a`(稀疏工作樹)

```
--- file
seat-check rep.md: 派工要查但報告沒碰 unreported 0 / …   rc=0
--- pipe(sparse)
擋下:審查報告或派工單讀不到: Expecting value: line 1 column 1 (char 0)   rc=2
```

1. 輸入:`seat-check` 的報告或派工單、`loop replay` 的 golden 用管線或 `/dev/stdin` 傳入。
2. 閘先整份讀完,管線只能讀一次,指令本體讀到空字串。
3. 只在稀疏工作樹發生,跟 S6「稀疏與完整的輸出、離開碼相同」不符。
4. 沒有寫端的具名管線會讓閘卡住,這一條我沒有重現。
5. 修法方向:只讀一般檔。

## F4 完整工作樹在有任何 `GIT_*` 變數時,每支指令多開一次 git

severity: minor

blocking: 否

引句:「完整的工作樹不會多開任何 git;開過稀疏取出的」

file: `scripts/lumos:117041`

依據: repro: 在沒開稀疏取出的空版本庫上呼叫 `_evidence_tree(root).sparse`,記錄子程序(環境裡只有 `GIT_EDITOR`)

```
GIT_* = ['GIT_EDITOR'] calls: [['git', 'rev-parse', '--local-env-vars']]
```

1. `_evidence_gate` 對每個根先呼叫 `_evidence_tree`,裡面立刻跑 `_ledger_inherited(root)`,之後才看 `tree.sparse`。
2. 只要環境有任一 `GIT_` 開頭的變數就開 git。掛鉤裡一定有,很多工具的 shell 也會設 `GIT_EDITOR`。
3. 這跟 S1「不開任何 git 程序」和新節點那句話不符。不會算錯,只是多付一次啟動成本。
4. `t_evsp_full_tree_no_git` 只測模組、git 是注入的,抓不到主程式入口這一段。
5. 修法方向:`unset` 改到 git 包裝第一次真的被呼叫時才算。

## 證據包逐筆判讀

- 誤報: E3506760ea913 理由:`evidence_sparse.py:236` 是等檔案鎖的 0.1 秒輪詢,有 60 秒上限。
- 誤報: E0b6483d54831 理由:命中行只是 `global _EVIDENCE_RC`,這支是單次執行的命令列程序,併發類題目也判範圍外。
- Eb67ca222e0db:`_evidence_fetch` 的複雜度警告屬實,但沒有可指出的行為錯誤,不另立發現。
- Efd5da2dd1c6e(py-eventloop):同意表態的「不適用」。
- E876b46d7022a(py-external):沒有新增網路或第三方呼叫,同意「不適用」。「補取不設上限以免留殘鎖」這個理由成立,但沒有涵蓋 F1 的半截檔。

## 固定席節點

- **bound-tests-gate**:`code-loop check` 和 `bound-tests` 列在推送掛鉤清單,補取擋下時回 1,我沒看到合約被破壞。
- **guard-kill**:`guard kill` 登記在不需要證據那張表。閘擋下時回 2、不印 JSON,落在合約已排除的早退路徑。
- **lumos-cli-read(search 排除 superseded)**:過濾邏輯沒改,只有 F2 的額外耗時。
- **lumos-cli-lifecycle**:這次沒動紀律區塊重注入,只是在自裝檔清單多一支。
- **design-loop(處置閘第五步)**:判定邏輯沒改;但 F1 的半截檔可能讓讀卷證的閘拿到錯內容。
- **pitfalls-code-loop、loop-convergence-recording 與其餘只列名節點**:沒看到行為改動。vendored 假紅事故那篇只牽到兩支掛鉤的白名單各加一項,兩邊一致。
- **逾時與中斷**:補取不設上限;部分複製的版本庫若抓物件卡住,會一直等。這一條沒有重現,不另立發現。

## 沒做的事

- 沒有跑測試子集,也沒有量完整工作樹的端到端耗時。
- 實驗用的暫時磁碟映像已卸載,我的臨時目錄已用指定的那一行刪掉。repo 本身沒有改動。

最高等級:major(F1)。

結束
