severity: major

## F1 補取記錄檔寫壞時,使用者改短的證據檔會被刪掉再還原
severity: major
blocking: 是
引句:「names = None             # 記錄本身寫到一半:不知道是哪幾份,全部看一遍」
file: `scripts/evidence_sparse.py:160`
依據: repro: 見下方圍欄
歸因:有證據的修復回歸

1. **輸入**:`.git/lumos-evidence.pending` 是空檔或半截。`scripts/evidence_sparse.py:232` 的 `write_text` 不是原子寫入,磁碟滿或在寫入中被終止就會留下這種檔。同時某份已取出的證據檔有未提交的改動,且改完的內容是原版的開頭一段(刪掉尾段,或清空)。
2. **路徑**:`_undo_half` 讀 JSON 失敗,於是 `names=None`,對全部證據做比對。`_half_written` 認定這份是寫了一半,接著設 skip-worktree 並刪檔,同一支指令再把原版補回來。
3. **壞在哪**:使用者的改動無聲消失,訊息還說這份「原本沒取出」。這違反本次要守的「自己改過的檔不能動」。
4. **前提偏窄**:要記錄檔寫壞和改短同時發生,但結果是丟資料。
5. **可行的改法**:記錄檔是在 `_add` 之前寫的,記錄本身壞掉代表 git 還沒動過任何檔,直接刪掉記錄即可。記錄檔也應改成原子寫入。
6. **附帶**:`write_text` 的 `OSError` 沒有接,會直接噴例外,不走「擋下」那條路。這點只讀了碼,沒實跑。

在瘦身複本裡,先跑一次 `loop status about-code-impl` 取出檔案,把 `r1-s1.md` 截成一半,再執行 `: > .git/lumos-evidence.pending` 後重跑:
```
修後 77e6006f:
   10689 …/about-code-impl/r1-s1.md        ← 使用者改短
[證據補取] 1 份審查證據原本沒取出,已從版本庫放回 …
21378 …/r1-s1.md;git ls-files -t 為 H     ← 改動消失
修前 2a4f9855(同一步驟):
   10689 …/about-code-impl/r1-s1.md
 M governance/review-reports/about-code-impl/r1-s1.md   ← 改動保留
```

## F2 派工掛鉤只認「審查證據」四個字,好幾種擋下訊息沒有這四個字,證據包段仍整段不見
severity: major
blocking: 是
引句:「and "審查證據" in (r.stderr or ""):」
file: `scripts/hooks/claude/dispatch-lens-hook.py:614`
依據: repro: 見下方圍欄
歸因:有證據的原有漏查(上一輪那條沒修完整)

1. **沒有這四個字的擋下訊息**:
   - 鎖檔開不了(`evidence_sparse.py:296`)
   - 等鎖逾時
   - 目錄模式補不了單一檔(`:247`)
   - 上一次補取沒做完(`:174`)
   - git 設定或 ls-files 問不到(這兩句寫的是「證據沒取出」,沒有「審查」)
2. **路徑**:第一次呼叫回 rc2、沒有輸出,新分支不成立,落到舊版相容那條,拿掉 `--evidence=` 重叫。重叫的那次成功,證據包段連「沒附上」一行都沒有。這正是新註解說「不能走」的那條路。
3. **更糟的情況**:上次補取被中斷,留下 pending 和半截檔,`.git/index.lock` 也還在(a12 要處理的正是這個情境)。兩次呼叫都 rc2,掛鉤輸出長度 0,圖譜段和角色卡一起消失。
4. **比對方式本身不可靠**:訊息裡帶 repo 路徑,路徑剛好含「審查證據」就會誤判成功。我第一次實驗就因為席目錄名含這四個字而假過,下面的結果是把 stderr 裡的路徑換成 `/x/repo` 後跑的。
5. **建議**:用固定的機器標記或專用離開碼判斷,不要比對中文片段。

用驅動程式載入掛鉤、指向複本的 `scripts/lumos`、跑 `h.main()`;先 `mkdir .git/lumos-evidence.lock` 讓鎖檔開不了:
```
修後 77e6006f:
  呼叫:帶 --evidence= True  rc=2 stderr=擋下:補取證據的鎖檔開不了:/x/repo/.git/lumos-evidence.lock
  呼叫:帶 --evidence= False rc=0
  含證據包段: False | 含「沒附上」: False
修前 2a4f9855:結果相同(rc=2 → rc=0,兩者皆 False)
修後,pending + 半截檔 + index.lock:
  帶 --evidence= True  rc=2 擋下:上一次補取證據沒做完:… git 索引改不了
  帶 --evidence= False rc=2 同上
  輸出長度 0
```
最後那個子情境修前沒跑(修前沒有 pending 機制),歸因未判定。

## F3 換行轉換打開時,寫一半的檔認不出來,記錄還被刪掉
severity: minor
blocking: 否
引句:「.startswith((self.root / n).read_bytes())]」
file: `scripts/evidence_sparse.py:186`
依據: repro: `git config core.autocrlf true`,在瘦身複本放一份 CRLF 版的前 3000 位元組與 pending,再跑 `python3.14 scripts/lumos loop status about-code-impl`
歸因:未判定(修前沒跑;修前根本沒有認半截檔的機制)

1. 比對拿版本庫的 LF 原文對磁碟上的 CRLF 位元組,一定不是開頭一段。
2. 半截檔被當成完整,pending 也被刪掉,之後不會再補。
```
    3000 governance/review-reports/about-code-impl/r1-s1.md
ls: .git/lumos-evidence.pending: No such file or directory
H governance/review-reports/about-code-impl/r1-s1.md
```
這是手工擺出的半截檔,不是真的讓 git 寫到一半失敗。只影響開了換行轉換的工作樹(多半是 Windows)。

## 修補鏡頭三問

**①原問題修復效果的行為證據**(只有修後的測試通過,我沒跑修前的對照,所以不能單憑這些證明問題解決):

| 案例 | 修後結果 | 判定 |
|---|---|---|
| a1、a2 | `-k evsp_dispatch` 4 過 | 修後行為成立 |
| a4 | `-k evsp_presence` 12 過 | 修後行為成立 |
| a5 | `-k evsp_written` 2 過 | 修後行為成立 |
| a8 | `-k evsp_hook` 2 過 | **沒修完整**(F2) |
| a12 | `-k evsp_half` 6 過 | **有新缺口**(F1、F3) |
| a3、a10、a11、a15、a16 | a15、a16 只讀碼,其餘沒跑 | 未判定 |

整組 `-k evsp` 在 290 秒上限內沒跑完,沒有結果。

**②修補處的正常、錯誤與相鄰路徑:**
- 鎖目錄唯讀(讓 git 建不出檔):`loop status about-code-impl` 有擋下,三份仍是 `S`,pending 已清,正常。
- 補取記錄加 `index.lock`:有擋下。訊息沒附 git 的原因,使用者不會知道要刪 `index.lock`。這點併在 F2 情境裡,不另列。

**③新發現在修前、修後的結果**:見各條。

## pitfalls 與證據包

- **誤報**: E367ae32cb0db 理由:併發鎖與交易類在本 repo 判範圍外。
- **誤報**: Ee95af1fd280d 理由:`evidence_sparse.py:306` 是等鎖輪詢的 `sleep`,有 60 秒上限,一次性命令列工具沒有效能問題。
- **py-eventloop、py-parallel、py-hotpath、py-memory**(Efd5da2dd1c6e、Ec13ee3166176、Ef346573f6e5f、Eec3e726527a6):表態的 na 我沒找到反例。`_half_written` 在記錄壞掉時會掃全部證據,我沒量耗時。
- **py-external**(E876b46d7022a):沒有網路呼叫,na 成立。
- **secret-scan**:證據包標明沒掃,我也沒做資安掃描。

## 固定席、角色卡、殘留

- **lumos-cli-read、design-loop、guard-kill、lumos-cli-lifecycle 的合約**:修補差異沒改 search 濾網、處置閘、guard kill 的離開碼與 JSON、re-inject,判不影響。
- **pitfalls-code-loop、loop-convergence-recording**:只多了派工單內文的二次補取,沒改分級與記帳判定。
- **slim-gen 與 vendored 事故節點**:修補只在入口加剝除標記。我沒跑 `-k slim_gen`,未判定。
- **be-api-compat**:`_evidence_index_text` 改成回位元組的 `_evidence_index_bytes`,差異裡唯一看到的呼叫端 `_validate_repo_ref` 已跟著改。
- **be-authz**:不適用,本機命令列工具,沒有端點。
- **新增殘留**:鏡頭說算不出來。我查 `deb3f665..77e6006f`,`docs/.governance-log.jsonl` 的差異裡沒有 `residual-ask` 列,`residual-index.json` 沒有變動,所以沒有要逐條答的殘留。

實驗複本 `/tmp/lumos-seat-work/code-審查證據補取/正確性-sonnet` 已刪除,repo 本身沒有改動。

結束
