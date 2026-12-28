severity: major

### F1 Python 字串裡沒出現小寫 git 時整段放行,修前抓得到的整批清理變成漏
severity: major
blocking: 是
引句:「if isinstance(n, (_wtc_ast.Constant, _wtc_ast.JoinedStr)) and not _wtc_re.search(r"\bgit\b|\$X", said):」
依據: repro: `_wtc_scan_py` 分別跑修前(f0e22aa0)與修後(21f10fd8)
```
'os.system("$GIT gc")'                                   new [] old [(1,'$GIT gc')]
'run(["bash","-c","$GIT worktree prune"])'               new [] old [(1,'worktree prune')]
'os.system("""\ncd "$1"\n$GIT worktree prune\n""")'      new [] old [(1,'worktree prune')]
'run(base + "worktree prune".split())'                   new [] old [(1,'worktree prune')]
'_git(r, *"worktree prune".split())'                     new [] old [(1,'worktree prune')]
'run([GIT, *"worktree prune".split()])'                  new [] old [(1,'worktree prune')]
```
- 執行檔放在 shell 變數(大寫 `$GIT` 不符 `\bgit\b`),或子指令字串交給 `.split()`,指令字樣明明寫在原文裡,守衛卻不紅。
- 筆記的盲點寫的是「子指令本身是變數、那一段又看不到 git」。這幾例的子指令是字面值,跟筆記對不上。
- 同篇 WHY 寫「不讓規則猜是不是 git 指令」,而這一行就是在猜。
- 限定:repo 目前沒有這幾種寫法(我 grep 過包裝函式接 `.split()` 與 `bash -c`)。
- 歸因:有證據的修補回歸

### F2 重導向或句點緊貼在 gc、maintenance 後面就漏
severity: minor
blocking: 否
引句:「# 引號與標點都當空白,一個字換一個字,位置不變」
依據: repro: `_wtc_find` 對修前的 `_wtc_scan_text`
```
'git gc>/dev/null 2>&1'     new []  old [(1,'git gc')]
'git maintenance>>log'      new []  old [(1,'git maintenance')]
'print("請跑 git gc。")'    new []  old [(1,'git gc')]
```
- `_WTC_FLAT` 沒收 `<`、`>`,全形標點與句點也沒收,而 `(?!\S)` 要求後面一定是空白。`prune` 那條用 `\b`,不受影響。
- ⚠ 不留空白的重導向是合法 shell,但少見,所以我沒列重大。若要算平常寫法,這條應升級。
- 歸因:有證據的修補回歸

### F3 逐筆移除那條規則改成只看第一行,考題仍全綠
severity: minor
blocking: 否
引句:「_WTC_RM = _wtc_re.compile(r"\bworktree\s+(?:remove|move)\b")」
依據: repro: 把它改成 `r"\A.*?\bworktree\s+(?:remove|move)\b"`(我實跑的版本之一是 `\A[^\n]*?…`),再跑 `-k t_wtclean_guard_cases`
```
8 passed, 0 failed
```
- 考題裡的 remove、move 全在第一行。改壞後,`# 說明\ngit worktree remove x` 這種平常的 shell 腳本會漏。
- 另外這幾處改壞也照綠:
  - 同一條的 `worktree\s+` 改成單一空白。
  - `rmtree` 名單砍到只剩 `rmtree`。
  - 說明文字閘把 `JoinedStr` 拿掉。
- 筆記寫「逐條規則、逐個標點各改壞一次…全部會紅」,這幾例是反例。
- ⚠ 目前規則沒有 `^` 錨,要有人特地加錨才會壞,所以列次要。照「改壞後漏掉平常寫法」的字面判準,協調者可以升級。
- 歸因:有證據的原有漏查

### F4 Python 多行字串裡的指令,行號仍指到字串開頭
severity: minor
blocking: 否
引句:「self.bad += [(n.lineno, why) for _ln, why in self.why(n, (self.name, fn) in _WTC_OWN)]」
依據: repro: `_wtc_scan_py('x = 1\ncmd = """\nset -e\ncd r\ngit gc\n"""\n')`
```
[(2, 'gc')]          # gc 實際在第 5 行
```
- `_wtc_find` 算出的行位移 `_ln` 被丟掉。shell、流程檔、JS 的行號是對的。
- 歸因:有證據的原有漏查(修前同樣用 `n.lineno`)

### F5 命中很多時仍是平方時間
severity: minor
blocking: 否
引句:「return sorted((1 + flat.count("\n", 0, h.start()), " ".join(h.group(0).split()))」
依據: repro: `_wtc_find("git worktree remove "*n)` 量 CPU 秒
```
5000 0.1 / 10000 0.38 / 20000 1.42 / 40000 5.58
```
- 每個命中都從檔頭重數一次換行。要一個檔裡有上萬處違規才感覺得到,實際不會發生。
- Python 路徑對長串加號也是每個節點重算整棵子樹:100 行、每行 300 項,修後 2.5 秒,修前 0.06 秒。掃主程式實測約 13 秒 CPU,可接受。
- 歸因:有證據的原有漏查(行號那段);Python 子樹重算那段是修補回歸

### F6 技能檔掃描:新的 `git … worktree $` 分支會吞掉同一行前面的 prune
severity: minor
blocking: 否
引句:「return [(ln, why) for ln, why in _wtc_find(src, own=True) if why.endswith("prune")]」
依據: repro: `_wtc_scan_skill('git worktree prune; git worktree $x\n')`
```
修後 []    修前 [(1, 'worktree prune')]
```
- 這個分支從 `git` 一路配到後面的 `worktree $`,結果不是以 prune 結尾,被過濾掉。寫法很少見。
- 歸因:有證據的修補回歸

## (甲)到(己)
| 題 | 判定 | 憑據 |
|---|---|---|
| 甲 | 原本的結構原因沒了,考題缺口還在 | 新規則沒有 `^`;但改成只看第一行仍 8 綠(F3) |
| 乙 | 修好 | `git -c a=b maintenance`、`-c a="b c" gc`、單引號值、反引號接續都命中。拿掉 `move`、`maintenance`、`$*`、`git…$`、單引號、反引號,各自都紅 |
| 丙 | shell、流程檔、JS 修好;Python 多行字串沒有 | `a \\\n b \\\n git gc` 回第 3 行;F4 |
| 丁 | 修好 | `run: >` 下 `git worktree` 換行 `prune` 回 `(2,'worktree prune')`,拆成三行的 remove 也命中 |
| 戊 | 原本列的重複輸入已是線性或很快;命中很多時仍平方 | 十種各兩萬次共 1.4 秒,門檻 15 秒;F5 |
| 己 | 修好 | 考題含 `/usr/bin/git`、`[git,"gc"]`;現在不看執行檔;拿掉 `cwd` 判斷考題會紅 |

## 其他核對
- **改版前主程式(4dbaab915)**:36255(包一層)、36278(逐筆移除)、36282(prune)三處都抓到,另多抓 101988 那句訊息。現在的主程式 0 處。
- **無法提交而沒出路**:沒找到。`t_wtclean_guard_repo_is_clean` 實跑 2 passed。誤擋都能換字解決。
- **計時穩定性**:用 `process_time`,實測約為門檻的十分之一。全 repo 那支在負載 60–140 下花 40 秒,上限 180 秒。
- **被改的訊息**:`scripts`、`skills`、`slim` 裡只剩一處 docstring 寫「gc 會清」,沒有測試或程式依賴舊句子,錯誤碼沒變。
- **筆記數字**:42/8、shell 類 18 種與程式相符。535 檔、21 秒 CPU 我沒有重新量。說法不符處見 F1、F3。
- **固定席筆記**:產品碼只改 `cmd_spec_freeze` 一句訊息。guard kill 兩條、search、re-inject、bound-tests、處置閘、假綠釘那幾條合約都沒碰到。其餘只列名的節點同理。
- **Ef699fedc6d8b**:併發類,依共用規則判範圍外,與這次修補無關。

## 留下的現場(交編排者)
下面三個是我故意改紅考題留下的,我沒刪:
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-uyt1ycxf`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-1_2mfjc5`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-ddhbx_jk`

我自己的席位目錄 `/tmp/lumos-seat-work/code-worktree-cleanup/正確性-sonnet` 已刪。
