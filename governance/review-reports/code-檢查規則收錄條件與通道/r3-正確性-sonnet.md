severity: major

## F1 同一專案的兩份工作樹,只要一邊併過別的歷史,就被當成兩個專案:來源多算、不收不生效

severity: major
blocking: 是
引句:「return ("root", *ids)」
依據: repro: 下面這串指令(在全新暫存資料夾裡跑;`$D` 是 `mktemp -d`,`L` 是 repo 的 `scripts/lumos`)
```
export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@e.invalid GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@e.invalid
git init -q -b main $D/p && git -C $D/p commit -q --allow-empty -m root && git -C $D/p worktree add -q $D/w -b feat && git -C $D/w merge -q --allow-unrelated-histories -m m $(git -C $D/p commit-tree $(git -C $D/p mktree </dev/null) -m lib)
for x in p w; do python3.14 $L finding-rules note lifecycle --lang kotlin --ref 同一件事 --from 糾正 --bad A --good B --by 甲 --repo $D/$x >/dev/null; done
python3.14 $L finding-rules candidates --lang kotlin --repo $D/p --also $D/w | sed -n 2,3p

輸出:
登記候選(用 finding-rules note 記下、符合條件、還沒人決定;1 組):
  kotlin lifecycle(生命週期):登記 2 筆、來源 2 個,符合:2 個不同來源
```
歸因:有證據的修復回歸
- **修前**:結果看根提交雜湊的排序,大約一半機率是對的。6 個夾具中,新根排在原根後面的 3 個正確顯示「還沒到條件」(1 個來源),排在前面的 3 個錯成 2 個來源。
- **修後**:4 個夾具全部錯成 2 個來源,新根排前排後都一樣。
- **不收的影響**:接著在 `p` 記 `note --skip`,修後 `w` 那筆仍然算數,顯示「登記 1 筆、來源 1 個」。修前在新根排後面的情況下,兩筆都會撤掉。

**失敗場景**:本機兩份工作樹或兩個 clone,其中一份的分支做過 subtree add,或併過 orphan 分支;或一份已經拉到那個合併、另一份還沒。同一件事記兩次就變成假候選,`decide --accept` 也會放行。

這違反計劃〈用詞〉的「同一個 repo 的工作樹與各自 clone 出來的都算同一個專案」,也違反 S10 的「同一專案另一份 clone 仍算 1 個來源」。新測試只蓋了「兩個專案併過同一段歷史」這個反方向。

**建議**:改成只沿第一父線找根,即 `git rev-list --first-parent --max-parents=0 HEAD`。我在上述夾具試過,`p` 與 `w` 得到同一個根;新測試那種「兩個專案併過共用歷史」的構造,第一父線的根仍然不同(這點是照它的父提交順序推的,沒實跑)。資安證據那支不用跟著改。另補一個「同專案兩份工作樹、一邊併過別的歷史」的案例。

## F2 `stats --repo` 印的 `finding-rules note` 指路沒有接 --repo

severity: minor
blocking: 否
引句:「要進候選,再用 lumos finding-rules note 補語言與例子」
依據: file: `scripts/lumos:55678`
歸因:有證據的原有漏查。在別的專案目錄執行 `finding-rules stats --repo <b>`,修前、修後印的都是同一行「…再用 lumos finding-rules note 補語言與例子」,沒有 `--repo`。

**場景**:使用者照這句補上參數打 `note`,會寫進目前目錄那個專案的帳。本次修補宣稱印給人照抄的指令一律接回 `--repo`,漏了這一處。建議接上 `_fr_repo_flag(repo_root)`。

`note --from 上線|CI` 之後的「另記一筆漏網:lumos loop escape」也沒有指明專案。`loop escape` 手動記帳的專案怎麼決定,我沒查,所以不另立一條。

## F3 `--repo` 的新斷言假設路徑沒有空白,引號與「全部讀不出」那句沒有測試守著

severity: minor
blocking: 否
引句:「flag = " --repo " + str(b)」
依據: repro: `TMPDIR="<含空白的資料夾>" python3.14 scripts/test_lumos.py -k finding_rules_three_gates_cli`(`-k finding_rules_pass_hint` 同樣)
```
✗ S13 candidates --repo 印的 5 條指令都接回 --repo
✗ S13 pending --repo 印的 3 條指令都接回 --repo
✗ S13 decide 擋下時指路的指令也接回 --repo
78 passed, 5 failed
✗ S8 目前目錄不在那個專案時,三條指令都接回 --repo
6 passed, 1 failed
```
歸因:未判定。修後如上。修前版沒在含空白的 TMPDIR 下跑過;其中兩條 `--also` 斷言是先前就有的同一種寫法。

- **會紅**:產品行為是對的,它印的是加了引號的 `--repo '…'`;是斷言拿沒加引號的字串比。
- **抓不到**:把 `_sh_quote(str(repo_root))` 改成 `str(repo_root)`,83 條全綠。
- **也抓不到**:拿掉 `pending`「一份都讀不出」那句後面的 `+ flag`,同樣全綠。

建議斷言改比 `_sh_quote` 後的字串,夾具路徑刻意帶一個空白,再補一個全部讀不出的 `pending --repo` 案例。

---

## 修補三問

**① 原問題修好了嗎**
- **長空白**:修好。四萬字內的舊格式報告,修前要 3 到 11.5 秒,修後約 0 秒;標準格式的 `Finding`、`發現` 也修好(見 M15)。
- **沒抽到幾行**:照新定義正確。本 repo 全部卷證抽出 14301 條,修前修後完全相同;沒抽到行數 14734 → 14736,多的兩行在 `node-restore-sop` 與 `折入去重留痕`。
- **全形只套審查出處、寫法錯誤先於 `--from`、tab 印法**:改壞後各有測試翻紅。
- **接回 `--repo`**:`pending` 印出的 `stats` 指令在含空白、中文、全形空白、emoji、單引號的路徑下,絕對與相對路徑各照抄一次,rc 全是 0;非 git 目錄裡也會正確帶出。漏網的一處見 F2。
- **專案身分**:原問題(兩個專案被併成一本)修好,但帶出 F1。

**② 相鄰路徑**
- **沒有提交的空 repo**:`note`、`candidates`、`--also` 都是 rc 0,身分退回看 git 資料夾。
- **資安證據抽函式**:我造的各個夾具上,`_secev_project_id` 修前修後結果相同;`-k secev` 為 655 通過、0 失敗、4 略過。
- **同專案不同分支**:有問題,見 F1。

**③ 同一案例修前修後**:寫在各條的歸因裡。

**測試穩定性**:`t_finding_rules_three_gates_cli` 單跑修後約 70 秒、修前約 61 秒,上限 180 秒,執行器標「餘裕不足 3 倍」。這多半是原本就慢,本次加了約 10 秒。造提交那段固定了作者與日期,我沒看到會受時區影響。基準 `-k finding_rules` 是 616 通過、0 失敗。

## 改壞實驗表

| 編號 | 改壞處 | 結果 |
|---|---|---|
| M1 | 拿掉長空白縮短 | 紅(5 條) |
| M2 | 長空白縮成 1 個 | 紅 |
| M3 | 檔級判定改回只認編號標題 | 紅 |
| M4 | 自由文字也換成半形 | 紅 |
| M5 | 審查出處帶 `--from` 不擋 | 紅 |
| M6 | 壞例拿掉 `expandtabs` | 紅 |
| M7 | 好例拿掉 `expandtabs` | 紅 |
| M8 | 專案身分只取一個根 | 紅 |
| M9 | `--repo` 不加引號 | **綠**(F3) |
| M10 | 比對目前專案時不做 `resolve` | **綠**(後果只是多印 `--repo`,不列發現) |
| M11 | `decide` 擋下訊息不接 `--repo` | 紅 |
| M12 | 登記候選的 `decide` 不接 `--repo` | 紅 |
| M13 | 收尾提醒「全部列出」不接 | 紅 |
| M14 | `pending`「一份都讀不出」不接 | **綠**(F3) |
| M15 | 編號標題樣式改回 `\s*#?\s*` | 紅 |
| M16 | 資安證據識別改取最後一個根 | **綠**(修補前就沒有多根案例守著,行為沒改,不列發現) |

## 圖譜筆記判定

鏡頭計算超時,這次沒有附固定席節點。以下是我對差異碰到的筆記的判斷,Systems 節點只看了差異裡的段落,沒讀全文。
- **`Systems/審查發現收成規則`**:新增的 PITFALL(只取一個根會把兩個專案併成一個)本身成立。照它改成取全部根,造成反方向的 F1,建議在同一條補上邊界。
- **`Projects/檢查規則收錄條件與通道_計劃`**:「專案身分」那一段的前後兩句在 F1 的情境下互相衝突。
- **`Systems/pitfalls-code-loop`**:不影響。收尾提醒只多接了旗標,仍在原本的例外保護內。
- **資安證據的專案識別**:不影響,理由見修補三問 ②。

## 環境備註

- 改壞實驗的背景工作在 M13 後碰到背景時限被停,M14–M16 已另外補跑完。
- repo 裡沒有改任何程式。`docs/.governance-log.jsonl` 顯示已修改,最後一筆是 20:31 的 `fix-check` 紀錄,不是我寫的。
- 我自己的暫存資料夾已照指定指令刪掉。同一根目錄下還有別席的程序在跑,我沒有動。
===報告結束===
