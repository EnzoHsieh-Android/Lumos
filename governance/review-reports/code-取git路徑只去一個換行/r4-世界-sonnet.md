severity: major

## F1 事件帳 mod 取根用 trim 加 split('\n'),掃不到也沒被登記,目錄名以換行或空白結尾時算錯

severity: major
blocking: 是
引句:「上面列的七支(五支掛鉤、兩支腳本)一起改」
file: `mods/claude/lumos-ledger/hooks/register.ts:138-143`
來源:https://git-scm.com/docs/git-rev-parse

這份差異的主題是「git rev-parse 印路徑,只能去 git 加的那一個換行」。作者宣稱 shell 議題的清單是全 repo 列舉齊全,結構守衛也宣稱涵蓋所有取用點。我自己 grep 全 repo 後發現,還有一處同族取用點既不在守衛的掃描範圍,也沒登記在任何議題裡。

這一處在 `mods/claude/lumos-ledger/hooks/register.ts`(TypeScript)。它一次呼叫 `git rev-parse --path-format=absolute --show-toplevel --git-common-dir`,再用 `r.stdout.trim().split('\n').map(s => s.trim())` 解成 `[top, common]`。我用 git 2.39.2 對兩種目錄名實測了 git 的真實輸出,再把 register.ts 的解析行逐字套上去,用 node 跑:

| 目錄名 | git 輸出 | 解析結果 |
|---|---|---|
| `h\n` | 路徑加兩個換行,第二行才是 common | `top` 少了結尾換行,是不存在的路徑;`common` 是空字串 |
| `s `(結尾空白) | 路徑加空白加換行 | `top` 的結尾空白被 trim 掉(不存在);`common` 保留了,`main` 是對的,但 `worktree: top` 是錯的 |

- `h\n` 的結果:`!common` 成立,verdict 變成 `temp`。事件帳靜默不寫,而且每 5 分鐘重試一次,永遠不會成功。
- `s ` 的結果:`main` 算對,但寫進 verdict 的 worktree 是不存在的路徑。
- 同一族還有一個形狀:兩行輸出本身用 `\n` 分隔。目錄名含換行時,`split('\n')` 會多切出行,連「只去一個換行」都救不了。要解決得改用 `-z` 之類的分隔方式,或分兩次呼叫。

重現:

```
# 臨時 repo 目錄名 "h\n",在 sub/ 裡跑 git rev-parse 同旗標,輸出存檔後
node p.js
→ out_0.txt {"top":".../t/h","common":"","main":null,"exists":false}
→ out_1.txt {"top":".../t/s","common":".../t/s /.git","main":".../t/s ","exists":false}
```

register.ts 的呼叫形狀在 Python 守衛(`_git_path_strip_sites`)的掃描範圍外,守衛也不掃 TS。

歸因:有證據的原有漏查。
- `cmp pre/mods/.../register.ts post/mods/.../register.ts` 結果相同。
- `git diff --stat 2263c81cf 2bcc74d84 -- mods` 為空。
- 起點、修前、修後三版這一處都沒動,不是修補造成。
- 這份差異在宣稱「列舉齊全」時漏了它。

## F2 結構守衛有 repo 裡未宣告的盲區

severity: minor
blocking: 否
引句:「跨函式(回傳值、參數)與物件屬性(self.x)不追。」
來源:https://semgrep.dev/docs/writing-rules/data-flow/taint-mode/overview

守衛的文件只宣告了「跨函式回傳」和「物件屬性」兩種不追。我對 `_git_path_strip_sites` 實測了下面這些寫法,全部放行(miss)。它們不在文件宣告裡,而且 repo 裡到處用閉包(`_rev`、`ok`、`in_top` 都是),所以不是不可能出現的寫法:
- 閉包:外層綁定路徑,內層 `r.stdout.strip()`。
- `.replace("\n", "")`、`.partition("\n")[0]`、`str.strip(x)`。
- 增強指派 `out += ...` 之後再 strip。
- `global` 變數、class 本體。
- 路徑旗標經變數或模組常數傳入(例:`FL = ('rev-parse','--show-toplevel')`、`['git', *FL]`)。

目前 repo 沒有這些寫法(守衛對 repo 真檔 0 筆,我逐一讀過 scripts/lumos 全部 41 個取用點確認過),所以只是 minor:守衛現在不會誤放行任何一處現有程式,但新加這類寫法時守衛不會點到。

歸因:有證據的原有漏查。
- r3 版本(fcc5be04b)的守衛對同一組案例一樣全 miss。
- r4 的修補還補上了三項:解包、星號解包、三元 else 側。這三項 r3 是 miss,r4 是 HIT。
- 這是改善,不是回歸。

## 對照

| 業界做法(來源) | 本守衛 |
|---|---|
| Semgrep taint mode:來源、傳播、清洗器、匯點四分,子運算式是來源就整個受污染(https://semgrep.dev/docs/writing-rules/data-flow/taint-mode/overview) | 對齊:來源是帶路徑旗標的呼叫,匯點是 strip 類,清洗器是 `_git_line`(在守衛裡是「不算匯點」)。 |
| Semgrep taint 預設跨函式只靠簽名摘要,`taint_assume_safe_functions` 讓一般呼叫回傳值乾淨 | 對齊:`_gp_children` 用同一個假設,實測對 repo 真檔 0 誤報。 |
| CodeQL Python dataflow:全域資料流含跨函式、屬性、容器,但需要建 DB(https://codeql.github.com/docs/codeql-language-guides/analyzing-data-flow-in-python/) | 刻意不做:零依賴家規,只做作用域內。跨函式與屬性文件已承認。 |
| Pysa:跨函式模型加 sanitizer | 刻意不做,同上。 |
| 更常見的做法是 grep 或 ast 單點規則(flake8 外掛)而不做資料流 | r4 比這高一級。 |
| git-rev-parse 官方文件:`--show-toplevel`、`--git-dir` 等印路徑加 LF,不加引號、不跳脫、不受 core.quotePath 影響(https://git-scm.com/docs/git-rev-parse) | 我實測 git 2.39.2 與文件一致:目錄名的換行原樣印出,前後不加引號。「只去一個換行」對單一路徑旗標成立。 |

我實測的其他格式(git 2.39.2):
- `--show-prefix` 在根目錄印空行(`\n`),子目錄印 `sub/\n`。`_git_line` 得到 `""`,正確。
- `--show-superproject-working-tree` 在非子模組印空字串(連換行都沒有),`_git_line` 也正確。
- `--git-dir`、`--git-path` 在子目錄印相對 cwd 的路徑(例:`../.git/index`)。目前取用點都在 `-C <根>` 下呼叫,沒問題。
- bare repo 上 `--show-toplevel` 回 rc128(`this operation must be run in a work tree`)。
- 多旗標一次呼叫會多行輸出,F1 就是這個形狀。
- `--path-format=absolute` 只影響相對路徑類旗標。
- linked worktree 的 `--absolute-git-dir` 結尾是 git 自己換成安全名字的 worktree id,目錄名換行被改成 `-`,所以 `scenario_probe.py` 的 strip 沒有具體失敗場景,作者在議題裡的說明成立。
- 本機沒有 Windows,CRLF 沒驗(Git for Windows 印 LF)。

已被議題涵蓋、不重報:
- CR:文字模式萬用換行,已有 `取git路徑文字模式吃掉CR`。
- shell 命令替換:已有 `shell掛鉤取git根吃掉結尾換行`。
- `bypass-ask-hook.py` 的 `_git_out` 包裝、`scenario_probe.py`:議題〈進度〉已逐項說明。
- 非 UTF-8 路徑:`_lens_git` 用 `errors="replace"`,會把非 UTF-8 的目錄名換成 U+FFFD,在 Linux 上形狀成立。macOS 的 APFS 無法建立這種名稱,本機重現不了,而且威脅模型只顧中英文單人使用,不列 finding。CR 議題的修法(改位元組讀取再 fsdecode)順帶會解掉。

## 三問與修補配對案例

**①原問題的修復效果:**
- 守衛對起點版本(2263c81cf)的 scripts/lumos 加 hooks/claude 抓到 14 筆(去重後涵蓋 12 個取用點,逐一對應原議題列的那些),對修後(2bcc74d84)0 筆。
- 4 支掛鉤、`impact-hook`、`check-graph-sync` 的 `--git-path`、lumos 的 4 處都已改。
- 變異驗證:把 `ci-status-hook`、`impact-hook`、`_hookevent` 改回 strip,`t_hooks_git_root_keeps_dir_name_trailing_newline` 紅 2 條、`t_impact_hook_sibling_worktree_common_dir_keeps_trailing_newline` 紅 1 條、`t_git_toplevel_keeps_dir_name_trailing_newline` 紅 1 條(點出 3 個位置)。

**②修補處的正常、錯誤與相鄰路徑:**
- 對 repo 真檔(scripts/lumos 與 hooks/claude/*.py,以及全部追蹤的 .py)守衛 0 筆誤報,只有 `scenario_probe.py` 的 2 筆,議題已說明。
- 派工鏡頭兩處條件式綁定(`76304`、`76334`)改回 `Path(r.stdout.strip())`,新守衛兩處都點到。r3 版守衛在這一案例上是照綠。
- 我跑了 `-k git_path_strip_guard`(36 過)、`hooks_git_root_keeps`(5 過)、`impact_hook_sibling`(4 過)、`git_toplevel_keeps`(12 過)。

**③同一案例修前修後:**
- 同一組 16 個守衛盲區案例(g3.py)在 r3 與 r4 兩版各跑一次:r3 有 2 個 HIT,r4 有 5 個 HIT。三項改善是解包、星號解包、三元 else 側。其餘 miss 兩版相同。
- 同一個 register.ts 在起點、修前、修後逐位元組相同,行為一樣是錯的(F1)。

未驗範圍:
- Windows。
- shell 命令替換的哨兵修法本身,議題只是記錄沒修。
- 非 UTF-8 路徑。
- TS 端沒跑 `register.ts` 本身的測試,只套用同一行解析邏輯。

本席紅燈測試留下的現場(在 `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 底下,其他 `gctl-run-*` 是別的會談的):
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-v1l_tpw7`
- `/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-vid9f24t`
- 另有 2 到 3 個(`76304` 變異那一輪與 hooks 變異的 `git_toplevel_keeps` 兩輪)名稱我沒逐一記下。

全份最高:major
