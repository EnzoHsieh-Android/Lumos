severity: major

最嚴重的是 F1:接主線時撞到「檔案對資料夾同名」,主線或分支的內容被刪掉,工具仍判「都看過」,`code-loop pass` 照樣通過。實跑版本是 bae61490d,git 2.54.0(macOS)。

## F1
severity: major
blocking: 是

引句:「main = [f for f in changes if f not in in_box and f not in clash]」

**依據:**
- git 官方文件 https://git-scm.com/docs/git-merge-tree :檔案/資料夾撞名屬於衝突標記表達不出的衝突,衝突清單和邏輯衝突也不是一對一。
- Gerrit 的做法是三方合併只要有衝突就一律算 REWORK,不沿用核可:https://raw.githubusercontent.com/GerritCodeReview/gerrit/master/java/com/google/gerrit/server/change/ChangeKindCacheImpl.java
- 我們的函式:`Tree.expected` / `Judge.since` / `Tree.clash_sides`。

**重現:**
1. main 上只有 `app.py`。feat 改 `app.py`,再新增 `cfg/a.py`。凍結並記一輪乾淨的審查。
2. main 新增檔案 `cfg`,內容是一支腳本。
3. `git merge main`,衝突檔叫 `cfg~main`。用 `git rm cfg~main` 解掉再提交。

**實跑輸出**(用測試檔的 `_Cov` 走到真的 `code-loop pass`):
```
diff main..HEAD:  cfg | 2 --      ← 合併後會把主線的 cfg 刪掉
judge: ('seen', {}, '')
pass rc 0
✅ code-loop passed:審查通過,已留痕
```
直接呼叫模組時:
- `since()` 回 `({}, {'cfg~155c796d…'})`。
- `freeze --from <看過的版本>` 回「沒有任何改動要看,不用凍」。

**同一個洞的另一個方向:** feat 修改無副檔名的 `scripts/tool`。main 把它刪掉,改成資料夾 `scripts/tool/main.py`(內容不同,不會被認成改名)。解衝突時 `git rm scripts/tool~HEAD`,審過的修正整個消失。`since()` 回空清單,凍結同樣說沒東西要看。

**原因:** `merge-tree` 給這種衝突的檔名是 `原名~<提交編號>`,這個路徑在看過的版本、分岔點、現在這版裡通常都不存在。`since` 先用 `- clash` 把它從「改過的檔」扣掉。`clash_sides` 只收兩版之間有差異的路徑,所以它兩邊都不列,就這樣消失了。

**失敗情境:** 主線新增的檔被合併請求刪掉,沒有任何審查員看過,留痕卻寫審查通過。違反 S5(撞到而手動解應列出)。

**建議:** 撞到的路徑如果在現在這版和各個左邊都找不到,不能靜靜丟掉。可以剝掉 `~<編號>` 後列原名,或直接列成沒人看過。修完替兩個方向各寫一支測試。檔案對捷徑同名(兩邊各改成 `y~…`)應屬同一類,我沒實測。

**歸因:** 原本就有(衝突清單的處理方式不是這次修補引入的)。

## F2
severity: minor
blocking: 否

引句:「step = len(names) if names and names is shown and renames else PATHS」

**依據:**
- git 的路徑寫法,`literal` 只關掉萬用字元,資料夾前綴比對照樣有效:https://git-scm.com/docs/gitglossary
- 函式:`Tree._print`。

**重現:** main 有文字檔 `assets`。feat 刪掉它,改成資料夾,裡面放 3 MB 隨機位元組的 `assets/model.bin` 和 `assets/n.txt`,然後整份凍結。

**實跑輸出:**
```
bytes 6911108  name_only ['assets/model.bin']
diff --git a/assets b/assets
diff --git a/assets/model.bin b/assets/model.bin   ← --text 倒出整包二進位
diff --git a/assets/n.txt b/assets/n.txt
diff --git a/assets/model.bin b/assets/model.bin
Binary files /dev/null and b/assets/model.bin differ
```

**原因:** `shown` 裡的 `assets`(舊檔被刪)被當成前綴,把本來該只列檔名的 `assets/model.bin` 一起用 `--text` 印出來。被扣掉的紀錄檔或撞到的檔,理論上也會這樣被帶進來(未實測)。

**失敗情境:** 材料灌進幾 MB 亂碼,切包後審不完。計劃寫的「不把另一邊的大二進位倒進材料」和「每支檔只出現一次」都不成立。方向是多印,不會漏看,而且檔案換資料夾同名很少見,所以我評 minor;嚴格照條款字面可以升 major。

**歸因:** 這次修補弄壞的(原本用排除寫法,這次改成一律點名)。

## F3
severity: minor
blocking: 否

引句:「NAMES_MAX = 600_000             # 檔名合計不超過這麼多位元組就一次印完」

**依據:**
- Windows `CreateProcessW` 的命令列上限是 32,767 字元:https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessw
- 本專案 README 有寫 Windows 安裝方式。
- 函式:`Tree._print`、`Tree._marked`。

**未能重現**(手邊只有 macOS),原本會評 major,所以降一級。

**失敗情境:** 現在每支檔都放進命令列。改動約 350 到 500 支、路徑平均 60 到 80 字元時,在 Windows 上一次呼叫就超過上限。`_lens_git` 遇到 `OSError` 回 None,使用者看到的是「git 跑太久或跑不起來」,照提示重跑永遠不會好。`PATHS=500` 那一批同樣會超。

**歸因:** 這次修補弄壞的(原本一般情況走排除寫法,命令列很短)。

## F4
severity: minor
blocking: 否

引句:「_VIDEO = ((0, 188), (4, 192))」

**依據:**
- ffmpeg 的傳輸串流封包長度有 188、192、204 三種(204 帶糾錯碼):https://ffmpeg.org/doxygen/7.0/mpegts_8h_source.html
- 函式:`_is_video`。

**重現:** 新增 `v.ts`,內容是 `(b'G' + b'\xff'*203) * 6000`,約 1.2 MB。

**實跑輸出:** `diff --git a/v.ts b/v.ts` 整支印出,同一份材料共 4,878,515 位元組。

**失敗情境:** 廣播用的 204 位元組影片沒被認出,因為 `.ts` 算程式檔,整支倒進材料。和 S7「副檔名像程式的影片應只列檔名」不合。只是雜訊,不會漏看。

**歸因:** 原本就有。

## 查了、沒發現問題的
以下除註明外都有實跑:
- **改名加改權限:** 相似度 100% 時仍印出 `old mode 100644`、`new mode 100755`。
- **只差大小寫:** `A.py` 與 `a.py` 同時在樹裡(`core.ignorecase=true`),兩支各印一次。
- **特殊檔名:** `st*r.py`、`:(x).py`、`-dash.py`、含反斜線、`[a].py` 都有印出,沒有漏。
- **git 判二進位只看開頭:** 空字元在開頭之後的檔會被當文字,用 `--text` 印出,方向是多印(讀程式推得,未實跑)。
- **沒有開頭記號的 UTF-16:** 含中文的 `App.csproj`(UTF-16LE)只列檔名,也沒有轉檔提示。檔名看得到,且計劃只承諾認開頭記號,所以不列發現;要收的話可以另議。
- **UTF-32 與 UTF-16 記號順序:** 先比 UTF-32,正確(讀程式)。
- **影片誤判程式:** 要超過 1 MiB、解不開 UTF-8,且每一包開頭都是 `G`,實務上碰不到(讀程式)。
- **衝突離開碼:** 官方文件說有衝突但清單空白的情況存在(某些資料夾改名衝突),我們不看離開碼。推斷自動合併結果沒有多出新內容,未實測。
- **拿空樹當一邊、子模組指標:** 讀程式沒看到漏印,子模組沒實跑。
- **partial clone、sparse checkout:** 樹對樹的比較不受 sparse 影響;partial clone 缺物件且抓不到時 git 會失敗,走「判不出」。兩者都未實測。
- **GitHub、Reviewable、Phabricator:** 除計劃已引用的內容外沒有另外重查,本輪只重讀了 Gerrit。

實驗目錄 `/tmp/lumos-seat-work/code-記通過認看過的內容/世界-sonnet` 已刪。受審工作目錄沒有改動。

相關檔案:
- `/Users/enzo/orca/workspaces/lumos-toolchain/review-covers-final/scripts/review_cover.py`
- `/Users/enzo/orca/workspaces/lumos-toolchain/review-covers-final/docs/lumos-toolchain-knowledge/Projects/記通過認看過的內容_計劃.md`
