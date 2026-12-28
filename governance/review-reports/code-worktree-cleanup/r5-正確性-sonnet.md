severity: major

修補只動了一支測試檔和兩篇筆記,`scripts/lumos` 沒改。點名的漏考題大多補上了,但新寫的移除規則和另外幾條規則仍然改壞照綠。

下面的重現指令都先用這段載入器(只讀,不改 repo):

```
# /tmp/x.py
import ast,re,time
s=open("/Users/enzo/orca/workspaces/lumos-toolchain/safe-worktree-cleanup/scripts/lumos_tests/test_worktree_cleanup.py",encoding="utf-8").read()
def load(old=None,new=None):
    code=s[s.index("_WTC_OK = {"):s.index("def _wtc_files")]
    if old: assert old in code; code=code.replace(old,new,1)
    g={"_wtc_re":re,"_wtc_ast":ast}; exec(code,g); return g
N=load()
```

### F1 移除規則新加的多行旗標沒有考題,拿掉後整條規則在真檔案裡失效,守衛測試照綠
severity: major
blocking: 是
依據: repro: `M=load(r'(?m)^(?=', r'^(?=')`,再比 `N["_wtc_scan_text"]('set -e\n$G worktree remove x\n')` 與 `M[...]`
```
now [(2, '$G worktree remove')]   mutated []
同一改壞套進複本的測試檔:
t_wtclean_guard_cases        9 passed, 0 failed
t_wtclean_guard_repo_is_clean 2 passed, 0 failed
```
引句:「_WTC_TEXT_RM = _wtc_re.compile(r"(?m)^(?=[^\n]*\bworktree\s+(?:remove|move)\b)[^\n]*?」

- **壞在哪**:`(?m)` 一拿掉,`^` 只認檔案開頭。shell、流程檔、JS 從第二行起的 `worktree remove/move` 全部抓不到。
- **為什麼考題看不出來**:每一題 shell 考題都是單獨一條指令,目標永遠在開頭那個邏輯行。
- **位置**:`scripts/lumos_tests/test_worktree_cleanup.py:522`。
- 歸因:有證據的修補回歸(這個錨點是本次新加的,沒有配考題)。

### F2 還有多條規則改壞照綠,筆記與提交說「每條規則都有考題」不成立
severity: major
blocking: 是
依據: repro: 逐一 `load(舊片段, 新片段)`,比改壞前後的掃描結果;同一組改壞用改壞後的原始碼跑 `t_wtclean_guard_cases` 的內容,全部零失敗
```
拿掉 ARG2 的 "-c"     run(["git","-c","gc.auto=0","gc"])     now 抓到  mutated []
JS 規則拿掉 maintenance  execFile(bin, ['maintenance','run'])   now 抓到  mutated []
拿掉反引號接續(PowerShell) "& $git `\n  gc"                  now 抓到  mutated []
拿掉單引號值            git -C 'a b' gc                          now 抓到  mutated []
拿掉 git 後的引號       "/usr/bin/git" gc                        now 抓到  mutated []
移除規則拿掉 move       git worktree move a b                    now 抓到  mutated []
```
引句:「第四輪再指出三處規則沒有考題,補齊後對最後一版的守衛改壞 24 處,全部會紅。」

- **其他同樣照綠的改壞**:`_WTC_GIT` 拿掉 `(?i)`;移除規則改成可跨行(上一行的變數配下一行的 `worktree remove`,也就是 (丁) 在這條規則上沒有防回歸考題);`$(…)` 的 `{0,200}` 改回無上限(計時那一例只造了 `${`)。
- **影響**:`git -c … gc` 與 JS 的 maintenance 都是很平常的寫法,規則壞了沒有東西會紅。
- 歸因:有證據的原有漏查(這些分支修前就在,本次宣稱補齊)。

### F3 移除規則的行號改成回報接續指令的第一行
severity: minor
blocking: 否
依據: repro: `N["_wtc_scan_text"]('echo start \\\n && echo b \\\n && $G worktree remove x\n')`,舊版用 `git show 2263a969:scripts/lumos_tests/test_worktree_cleanup.py` 載入
```
old [(3, '$G worktree remove')]
new [(1, 'echo start && echo b && $G worktree remove')]
```
引句:「return sorted((1 + len(_wtc_re.findall(r"[\n\v]", text[:h.start()]))」

比對現在從邏輯行開頭起算,所以指到接續鏈的第一行,訊息也帶上整段前綴。CI 流程檔裡長串接續的指令會指錯行。「行號算到接續的下一條」那題只驗了 `gc`,沒驗移除規則。
歸因:有證據的修補回歸。

### F4 改成逐行看之後,跨行但其實是同一條指令的寫法漏了
severity: minor
blocking: 否
依據: repro: `_wtc_scan_text('- run: >\n    git -C x\n    gc\n')`
```
folded old [(2, 'git -C x gc')] new []
'git -c "a=b\nc" gc' old 抓到 new []
'git -c core.x="$(a\nb)" gc' old 抓到 new []
```
引句:「# 逐行看(空白不含換行):上一行結尾的變數不能配到下一行開頭的字。」

YAML 的 `run: >` 會把多行摺成一條指令,引號內換行也是同一條,修前抓得到,現在抓不到。目前 repo 的 `.github` 沒有 `run: >`。
歸因:有證據的修補回歸。

### F5 仍有平方時間的輸入,註解寫的「先往前看一眼」擋不住
severity: minor
blocking: 否
依據: repro: `time.process_time` 量 `N["_wtc_scan_text"](s)`,n=2000 / 4000 / 8000
```
"worktree remove " + "$ "*n     0.046 / 0.188 / 0.74 秒
"worktree remove " + "git "*n   0.078 / 0.342 / 1.32
"-git "*n                       0.33  / 1.35  / 5.39
"-$a "*n                        0.26  / 1.06  / 4.29
"x " + "-C $a "*n               0.61  / 2.43  / 9.71
```
引句:「{0,200} 與先往前看一眼,是不讓很長的一行變成平方時間。」

那一行真的有 `worktree remove` 時,往前看一眼會通過,後面照樣是平方。`_WTC_TEXT` 在連續的 `-git`、`-$a` 上也是平方。現有檔案整庫掃描約 14.5 秒,沒踩到。
歸因:有證據的原有漏查(舊版同樣輸入一樣是平方)。

**與這次修補無關**:`_WTC_TEXT` 對 `"git " + "-c "*n + "x"` 是指數時間(n=28 要 0.23 秒,n=32 要 1.6 秒,新舊版相同),嚴重度 minor。

## (甲)到(戊)

| 題 | 判定 | 憑據 |
|---|---|---|
| 甲 | **點名的四項修好,同一類問題沒修完** | 改壞 `$` 變數名只認小寫、`render` 的 `$X`、`git.exe`、JS 的 list/lock/unlock,考題都紅;其他缺口見 F1、F2 |
| 乙 | **修好** | 在 repo 裡搜 `wtclean-ok`、`_wtc_unexcused`、`_WTC_WHY`,只剩審查卷證;垂直定位字元行號那題會紅 |
| 丙 | **部分修好** | `"git "*8000`、`"$("*8000`、`"${"*8000` 降到 0.02 秒以下;其他輸入仍是平方(F5) |
| 丁 | **修好** | `echo "$name"\nmaintenance`、`cd $d\ngc`、JS 隔多行的兩種寫法都回空;移除規則這部分沒考題(F2) |
| 戊 | **修好** | `/usr/bin/git`、`git.exe`、`C:\Git\cmd\git.exe` 放在清單裡的 gc,以及完整路徑的 `worktree prune` 都抓到 |

## 其他核對
- **CRLF**:`git \`\r\n worktree prune` 與反斜線接續的 CRLF 都抓得到,行號和舊版一致。
- **計時那一例**:56 萬字實測 0.31 到 0.32 秒 CPU,當時負載約 206,離 5 秒上限約 16 倍,不會不穩。
- **筆記數字**:掃描檔數 537(113 / 157 / 87 / 180)、考題數 37 / 12 / 7 都和程式對得上。耗時我量到 14.5 秒。「改壞 24 處」沒有清單,無法重算。
- **已拿掉的機制**:兩篇筆記沒有殘留「在那一行寫理由就放行」的說法。
- **單支測試**:`t_wtclean_guard_cases` 9 項通過,`t_wtclean_guard_repo_is_clean` 2 項通過。

## 證據包
Ef699fedc6d8b(併發,`scripts/lumos:36252`):這段本次沒改,共用規則列為範圍外,與這次修補無關,我沒有另外判真假。

## 固定席筆記
- **guard-kill、lumos-cli-read、lumos-cli-lifecycle、bound-tests-gate、design-loop 的合約**:不會破壞,`scripts/lumos` 在這段沒有改。
- **pitfalls-code-loop 與只列名的各篇**:同上,不受影響。
- **測試執行器**:不受影響。
- **測試假綠形態**:合約本身沒被違反;但 F1、F2 正是它講的「現場走不到被測分支」那一型。

故意改壞的實驗沒有留下需要交給編排者的 `gctl-run-*` 現場:套進複本的那次改壞兩支都是綠的。系統暫存裡現有的 `gctl-run-*` 我無法認定是自己的,沒有動。我自己的臨時目錄已刪除;上面的 `/tmp/x.py` 只是給你重現用的寫法,我沒有建立這個檔。
