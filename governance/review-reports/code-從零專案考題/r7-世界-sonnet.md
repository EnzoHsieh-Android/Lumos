severity: major

先講結論:改過**已追蹤**的檔,現在會標出來,上一輪那個小問題的主要情形修好了。但「只加了新檔、還沒 `git add`」和「跑到一半提交」兩種情形,分數仍會掛在一個沒改動的提交名下。

## 逐項實跑結果

環境是 git 2.54.0(Apple Git-157),直接呼叫現行的 `run.tool_version` 與 `run.version_text`,跑在臨時 repo 上。

| 情境 | 印出 | 判定 |
|---|---|---|
| 乾淨 | 編號(顯示 9 碼) | 對 |
| 改過已追蹤的檔、刪檔 | 編號(有沒提交的改動) | 對 |
| 暫存沒提交(改檔、新檔) | 有標 | 對 |
| 只有未追蹤的檔 | 沒標 | **錯,見 F1** |
| 只有被忽略的檔 | 沒標 | 一般可接受 |
| 有標籤(附註與輕量),乾淨與改過 | 仍是 40 碼編號,改過有標 | 對 |
| 淺層複製,乾淨與改過 | 同上 | 對 |
| git worktree | 改過的那棵有標,主樹沒被牽連 | 對 |
| 不是 git 目錄、還沒有任何提交、索引壞掉 | 不明 | 對,不會冒充某個提交 |
| `--tool` 指到子資料夾,外面有改 | 有標 | 偏保守,可接受 |
| repo 內未追蹤或被忽略的 lumos 副本 | 外層 repo 的編號,沒標 | **錯,見 F3** |
| 只有檔案時間變了 | 沒標 | 對 |
| `chmod +x` | 有標;`core.fileMode=false` 時沒標 | 對 |
| 合併到一半(有衝突) | 有標 | 對 |
| 合併到一半(`-s ours`,內容與 HEAD 相同) | 沒標 | 對,量到的內容就是 HEAD |
| `assume-unchanged`、`skip-worktree` 的檔被改 | 沒標 | git 刻意不看,要手動設才會碰到,不列發現 |
| 子模組只有新檔,或設了 `ignore=all` | 沒標 | 本次沒查到本工具用子模組的跡象,不列發現 |

## 發現

### F1 新增但沒 `git add` 的規則檔會改變分數,版本卻顯示成乾淨的提交
severity: major

引句:「r = stacks.finish(["git", "-C", str(tool), "describe", "--always", "--dirty", "--abbrev=40", "--exclude=*"], env=_git_env())」

- **檔與行**:`governance/eval/route-benchmark/run.py:71`
- **失敗場景**:
  1. 在 `configs/ast-grep/csharp/rules/` 新寫一條規則,還沒 `git add`,就跑考題看它抓不抓得到。這正是這把量尺的典型用法。
  2. `stacks.wire` 讓考題專案指向 `%TOOL%/configs/ast-grep/…/sgconfig.yml`,而這份設定用 `ruleDirs` 載入整個資料夾,新規則會生效。
  3. 抓到數因此增加,報告與結果檔卻寫舊提交的編號,沒有「有沒提交的改動」。
- **外部做法**:
  - 來源 https://git-scm.com/docs/git-describe ,原文:"If the working tree has local modification, `-dirty` is appended to it." 文件沒說未追蹤檔算不算,實跑結果是不算。
  - 來源 https://raw.githubusercontent.com/golang/go/master/src/cmd/go/internal/vcs/vcs.go (`gitStatus`):Go 蓋版本章用 `status --porcelain`,原文:`uncommitted := len(out) > 0`,未追蹤檔也算改動。
  - 來源 https://git-scm.com/docs/git-status ,原文:"When `-u` option is not used, untracked files and directories are shown"。
- **建議**:
  - 加查 `git status --porcelain --untracked-files=normal -- scripts configs skills`,有輸出就標。
  - 要限定路徑,因為這個工作樹平常就有未追蹤的帳本與卷證,不限定會永遠標成改過。
  - `t_changed_tool_is_named` 目前只試「改已追蹤檔」,要補一個未追蹤新檔的案例。
- **歸因**:有證據的原有漏查。修前(`4ce051608`)用 `git log -1 --format=%H`,修後用 `describe --dirty`,兩版對未追蹤檔都只印乾淨編號。修後已實跑;修前是讀程式判定,`git log` 本來就不看工作目錄。

依據: repro: 把 `configs/ast-grep/csharp` 複製進臨時 repo 並提交,掃一支含 `Console.WriteLine` 的檔,再放入未追蹤的 `rules/zz-new.yml` 重掃
```
before ([], '') 3d86d88be
after (['zz-new-untracked-rule'], '') 3d86d88be
?? configs/ast-grep/csharp/rules/zz-new.yml
```

### F2 公開題在量完才查版本,跑到一半提交,分數會記到新提交名下
severity: major

引句:「提交編號;有改過沒提交的檔就在後面標 -dirty。」

- **檔與行**:`governance/eval/route-benchmark/run.py:210`。`measure()` 組結果時才呼叫 `tool_version(a.tool)`。
- **失敗場景**:
  1. 帶著沒提交的改動開跑,整趟要建置、推送、跑審查席,時間很長。
  2. 途中把改動提交了,或同一個 repo 的另一個會談提交、切了分支。
  3. 結果寫成結束當下的乾淨提交,但前面各段是用舊內容量的。
- **保留題那條路**:第 220 行在開跑前就查,不會記到新提交名下。途中才改檔則同樣看不出來,這一點是讀程式判定,沒實跑。
- **外部做法**:來源 https://git-scm.com/docs/git-describe ,原文:"Describe the state of the working tree." 它只描述呼叫那一刻的工作目錄,所以要在量之前取。
- **建議**:開跑前查一次、跑完再查一次,兩次不同就不給分,或兩個都印出來並標明途中有變。
- **歸因**:有證據的原有漏查。修前版同樣在 `measure()` 結尾呼叫(修前檔第 205 行)。

依據: repro: 臨時 repo 先改一支已追蹤的檔並查版本(開跑時),`git commit -qam c` 後再查(量完時)
```
start cdc26b0985dac5d84ad383ea396c576a6110fce5-dirty
end   16940fa2441ef5e6e0fe6eff943134e55a849440
```

### F3 `--tool` 指到某個 repo 裡的未追蹤副本,會印出外層 repo 的提交
severity: minor

引句:「量的是改過、沒提交的 lumos 時,版本要講出來,不能冒充成那個提交。」

- **檔與行**:`governance/eval/route-benchmark/run.py:71`
- **失敗場景**:
  1. 把一份 lumos 用複製檔案的方式(不帶 `.git`)放到某個 repo 底下的未追蹤或被忽略資料夾。
  2. 用 `--tool` 指過去。
  3. git 往上找到外層 repo,印出它的乾淨編號,但量的內容跟那個提交無關。
- **外部做法**:來源同上 https://git-scm.com/docs/git-describe ,原文:"When the working tree matches `HEAD`, the output is the same as `git` `describe` `HEAD`." 它比的是外層整棵工作樹的已追蹤檔,不是 `--tool` 那個資料夾。
- **建議**:先確認 `<tool>/scripts/lumos` 是被追蹤的(`git ls-files --error-unmatch scripts/lumos`),不是就印「不明」。
- **歸因**:有證據的原有漏查。修前的 `git log -1` 一樣會往上找,這點是讀程式判定。

依據: repro: 臨時 repo 裡建未追蹤的 `copy/lumos`,以及被忽略的 `ig/copy/lumos`,分別對那個資料夾呼叫 `tool_version`
```
untracked copy inside repo         v='8728d5fa926015ef1675cb8556e570271e9fb75a'
ignored copy inside repo           v='8728d5fa926015ef1675cb8556e570271e9fb75a'
```

## 三個核對問題

1. **原問題修好了嗎**(量改過沒提交的 lumos 看不出來):
   - 改已追蹤檔、暫存、刪檔:修好了。修後實跑都有標,修前的指令只回提交編號。
   - 新增未追蹤檔:沒修好(F1)。
2. **正常與相鄰路徑**:
   - 乾淨、標籤、淺層、worktree、非 git 目錄,修後輸出符合預期。
   - `t_changed_tool_is_named` 單獨實跑三項皆過。
   - 沒跑整套 `selftest.py`、建置與 `run.py` 完整流程。
3. **同一案例修前修後**:見各條的歸因。三條都是原有漏查,在版本標示這一題上沒看到這次修補造成的回歸。

## 範圍

派工詞最後一節限定只看版本標示,所以上一輪的按停測試、保留題錯誤原文兩項,以及證據包的 E 編號與表態記錄,我都沒有逐條判定。

實驗只在自己的臨時目錄做,做完已用字面路徑刪掉;repo 檔案沒有改動。
