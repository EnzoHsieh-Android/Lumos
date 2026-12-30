severity: major

## F1
severity: major
blocking: 是
引句:「那條式子等於 git 自己挑函式標頭的規則。釘不了的只剩 .git/info/attributes」

**問題:** 在 `scripts/lumos` 的 `_REVIEW_COVER_GIT` 裡,釘 `diff.default.xfuncname=^([A-Za-z_$].*)$` 並不等於 git 內建的 `def_ff`。
- `def_ff` 只看第一個位元組是不是 ASCII 字母、`_` 或 `$`,跟區域設定無關。
- 自訂式子走系統的 `regexec`,在 UTF-8 區域設定下,`.` 配不到不合法的 UTF-8 位元組。所以 Big5 或 latin1 的那一行整行配不上 `$`,函式標頭會跳到更前面的行。
- 同一份提交,在 `C.UTF-8` 與 `C` 底下產出的材料因此不同。
- 這次釘之前,兩種區域設定的輸出是一致的。

**依據:**
- git 原始碼:`def_ff` 見 https://raw.githubusercontent.com/git/git/master/xdiff/xemit.c ;自訂式子走 `ff_regexp`,見 https://raw.githubusercontent.com/git/git/master/xdiff-interface.c
- 重現輸入:`b.py` 內容是 `def outer():`、`    pass`、空行、`def transfer(): # <位元組 BC 66>`,接著 30 行 `    xN = N`;feat 分支把 `x20 = 20` 改成 `99`。
- 端到端實跑(複本上的臨時測試):用 `LC_ALL=C.UTF-8` 凍材料並記一輪,再分別判定:
```
SEAT utf8 ('seen', {}, '')
SEAT C    ('redo', {'b.py': 'none', 'app.py': 'none'}, 'regen')
```
- 直接跑 `code-loop freeze` 的兩份材料也只差這一行:
```
< @@ -15,20 +15,20 @@ def outer():
> @@ -15,20 +15,20 @@ def transfer_funds(): # 
```
- 逐類比對(NUL、CR、CRLF、換頁、超長行、多位元組截斷、不合法 UTF-8):只有不合法 UTF-8 的四類不同(Big5、latin1、代理字元、過長編碼)。在 `LC_ALL=C` 下,釘式子與不釘的結果全部一致。

**失敗情境:** 審查在有 `LANG` 的終端凍材料、記帳。之後在沒設 `LANG` 的環境(ssh、排程、部分代理的 shell)跑 `code-loop pass`,材料重新產生對不上,整輪審查不算數。提示會說內容變了,實際上一個字都沒改。方向是誤擋,不是漏放。這正是「換一台機器一字不差」要保證的事。

**建議:** 產材料與判定的 git 呼叫固定帶 `LC_ALL=C`。只改式子沒用,因為部分匹配在 UTF-8 下仍會把標頭截短。補一支帶不合法 UTF-8 函式行、換區域設定的測試。

**歸因:** 這次修補弄壞的

## F2
severity: minor
blocking: 否
引句:「釘不了的只剩 .git/info/attributes(git 沒有關掉它的辦法)」

**問題:** 系統層的屬性檔 `$(prefix)/etc/gitattributes` 沒有被關掉。`core.attributesFile=/dev/null` 與 `attr.tree` 都管不到它。本機 `git var GIT_ATTR_SYSTEM` 印出 `/etc/gitattributes`,Sourcetree 內附的 git 則是 `/usr/local/git/etc/gitattributes`。同一台機器換一個 git 執行檔,讀的檔就不同。`GIT_ATTR_NOSYSTEM=1` 可以關掉它,但 `scripts/lumos` 裡沒有任何地方設這個變數(grep 0 筆)。

**依據:**
- https://git-scm.com/docs/gitattributes 寫明全系統屬性放在 `$(prefix)/etc/gitattributes`。
- 系統層的實際效果**未能重現**:我沒有寫 `/etc`。
- 改用 `.git/info/attributes` 放同樣內容代替,`merge-tree` 的樹編號確實改變:
  - 沒有屬性:`4ae69e65…`
  - `* conflict-marker-size=20`:`6e8744bc…`
  - `* merge=binary`:`d2515829…`

**失敗情境:** 某台機器的系統屬性檔設了 `merge`、`conflict-marker-size` 或 `diff=<驅動>`,別台沒有,材料就重新產生不出同一份,那一輪不算數。記號長度被改時,`_merged` 也認不出衝突記號,會退回跟每一邊各比,這個方向只是多印。

**建議:** 產材料的環境加 `GIT_ATTR_NOSYSTEM=1`,並改正註解與計劃裡「只剩 info/attributes」那句。原本判 minor,因未能重現,本應再降一級;因為「只剩」這句話與 git 文件不符,我仍列 minor。

**歸因:** 原本就有(「只剩」這個宣稱是這次新寫的)

## 查了、沒發現問題的
- **`merge.default=text`:** 跟不設相比,二進位檔(前段含 NUL)、NUL 在 8000 位元組之後的檔、一般文字檔,`merge-tree` 的樹編號與衝突清單完全相同。二進位檔仍印 `Cannot merge binary files`,沒有被硬合。與文件「unspecified 時預設用內建三方合併」一致。
- **`diff.default.binary=auto`:** 跟不設相比,`--numstat` 輸出相同,二進位仍是 `- -`。
- **`def_ff` 對照的其他輸入:** NUL 行、CR、CRLF、換頁與垂直定位、超過 80 位元組(含多位元組截斷、尾端空白)、20 萬位元組長行、非 ASCII 開頭行,兩種區域設定下都一致。檔尾沒換行這一項沒有單獨測。
- **分岔點不只一個(只讀程式推演,沒另造情境實跑):** `merged` 設為空集合後,撞到的檔都跟合出來的版本、看過的版本、各分岔點比。內容相同的左邊去重;跟某一左邊相同時,那份內容就是現在這版。沒找到「內容不見又沒有說明」的路徑。
- **分岔點:** `merge-base` 仍會吃已淘汰的 `.git/info/grafts`。這是本機檔,我沒實測,不列發現。
- **其他設定與環境變數:** 只讀 `_REVIEW_COVER_GIT`、`_REVIEW_COVER_DIFF`、`_REVIEW_COVER_UNSET` 對照,沒有重跑那約 70 種設定的盤點。除上面兩條外沒找到新的。
- **表態記錄:** 本次沒有逐條複核。

## 狀態
- 我自己的實驗目錄 `/tmp/lumos-seat-work/code-記通過認看過的內容/世界-sonnet` 已刪,別席的目錄沒動。
- 被審工作樹沒有改動。

Sources:
- [git xdiff/xemit.c](https://raw.githubusercontent.com/git/git/master/xdiff/xemit.c)
- [git xdiff-interface.c](https://raw.githubusercontent.com/git/git/master/xdiff-interface.c)
- [git userdiff.c](https://raw.githubusercontent.com/git/git/master/userdiff.c)
- [gitattributes 文件](https://git-scm.com/docs/gitattributes)
- [git 文件](https://git-scm.com/docs/git)
