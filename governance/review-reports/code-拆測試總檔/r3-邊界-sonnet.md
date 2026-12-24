severity: minor

## F1 入口自己撞衝突時,carry 不再事先擋下落在入口的測試
severity: minor
blocking: 否
依據: file: `scripts/suite_split.py:282`
引句:「except SplitError:      # 入口自己留著衝突標記,讀不懂:解完之後 --check 會再看一次」

輸入:
- 主線拆檔時改了入口的 `mkvault`。
- 舊分支也改了同一行,另外在入口要留的段落(`def main()` 之前)加了 `t_stray`。
- `git merge main` 之後跑 `carry`。

走到的路:`_carry_merge` 回報 ENTRY 撞到,`cmd_carry` 走 `clash` 分支,只叫 `_entry_strays`。結果裡的入口帶衝突標記,`units()` 丟 `SplitError`,函式回空清單,檔案就照寫了。

同一案例兩版的實跑結果(用 `_ts_old_branch` 現場,照上面的步驟):

| 版本 | 結果 |
|---|---|
| 修前 646ff807d | `✗ 測試 t_stray 會落在入口…加 --new-file <主題>`,什麼都沒寫 |
| 修後 2c4d90c8e | `carry rc 1`,只說「兩邊改到同一段,要人解:scripts/test_lumos.py」,四個檔寫進工作目錄與索引,完全沒提 `t_stray` |

後果:使用者先手解衝突,到 `carry --check` 才被告知要 `git merge --abort` 重來,手解的內容白做。漏網仍有 `--check` 與 S15「有分檔時入口不放測試」兩道擋著,所以列低。

`t_tsplit_carry_writes_checked` 只測了「沒撞衝突」與「分檔撞衝突」,沒有「入口撞衝突又有落入口的測試」這個組合。

歸因:有證據的修復回歸。兩版是同一支重現腳本。

## F2 簽章資料夾裡出現名為 `.json` 的檔時,核可從此一直失敗
severity: minor
blocking: 否
依據: file: `scripts/lumos:48080`
引句:「if _anchor_name_unsafe(rel) or not q.resolve().is_relative_to(top):」

輸入:`governance/anchors/.json` 或 `governance/anchors/scripts/.json`,內容任意。`_anchor_sigs` 記成壞簽章,名字是 `""` 或 `"scripts/"`。`_anchor_approve_split` 把它放進 `retired`,`_anchor_write_sig` 用新的判斷拒收。

| 版本 | `approve` | 之後的 `verify` |
|---|---|---|
| 修前 646ff807d | 離開碼 0,寫成墓碑 | 離開碼 0 |
| 修後 2c4d90c8e | 離開碼 2,`擋下:這個檔名不能拿來寫簽章(…):`,第一例冒號後面是空的 | 離開碼 1,叫人「重新核可」 |

照提示重跑永遠過不了,只能自己猜出要手刪哪個檔。另外照程式讀(沒實跑),`signed` 那批會在丟例外之前先寫掉。這種檔名很少見,所以列低。

歸因:有證據的修復回歸。兩版同一支腳本。

## F3 舊清單裡超長的檔名仍然通過「能不能當檔名」的判斷
severity: minor
blocking: 否
依據: file: `scripts/lumos:47935`
引句:「指到 repo 外面(絕對路徑、往上跳)或不能當檔名的不收;寫法沒整理過的」

輸入:單檔清單的 `anchors` 裡有 `"scripts/" + "x"*300`,跑 `anchor approve --per-file`。

修前、修後結果相同:
- `approve` 離開碼 2,`[Errno 63] File name too long`。
- 此時部分簽章已寫出,指路檔還沒換。
- `verify` 離開碼 1,說「簽章不見了」。
- 再 `approve` 仍是離開碼 2,換模式永遠做不完,要手改舊清單。

正常的清單不會長出這種名字。

歸因:有證據的原有漏查。兩版同一支腳本,輸出一致。

## F4 筆記與計劃寫的模式判定,跟修補後的程式對不上
severity: minor
blocking: 否
依據: file: `docs/lumos-toolchain-knowledge/Systems/anchor-integrity.md:33`
引句:「這個 repo 是不是一檔一份簽章:簽章資料夾在、有測試分檔、或清單檔是版本 2,有一個成立就是」

- `anchor-integrity.md` 第 33 行寫「只要有測試分檔**資料夾**就照一檔一份驗」。修後,只含 `__pycache__` 或 `.DS_Store` 的資料夾不算。我實跑空資料夾案例:修前離開碼 1,修後離開碼 0。
- `Projects/拆測試總檔_計劃.md` 第 77 行只列「簽章資料夾存在,或指路檔是版本 2」兩個條件,漏了分檔這一條。

歸因:第一項是有證據的修復回歸(文字沒跟著改)。第二項在本次修補沒被動到,屬原有漏查;我只讀了現版,沒比對修前的文件內容。

## 修補的三個問題

**① 原問題的修復效果有什麼行為證據**

下列 9 支測試在 2c4d90c8e 逐支跑過,全綠:
- `t_tsplit_known_hook_message`
- `t_tsplit_parts_force_split`
- `t_tsplit_old_list_bad_names`
- `t_tsplit_prepush_unsaved_signature`
- `t_tsplit_carry_old_branch`
- `t_tsplit_carry_writes_checked`
- `t_tsplit_carry_leftover_markers`
- `t_tsplit_big_file_in_pieces`
- `t_tsplit_replay_reads_names`

另外做了這些核對:

| 組 | 同一案例的證據 | 判定 |
|---|---|---|
| G1 推送掛鉤 | 把 `2>/dev/null` 改回 `2>&1`,測試紅 1 項 | 守得住 |
| G2 放棄合併 | 乾淨搬移後 `git merge --abort`:修前離開碼 128(`not uptodate`),修後 0 且工作目錄乾淨。拿掉 refresh 那行,測試紅 2 項 | 已修復 |
| G4 空分檔資料夾 | 只有 `__pycache__`:修前驗簽離開碼 1,修後 0 | 已修復 |
| G4 名字 `.`、`a/` 底下再接一段、尾端帶換行 | 兩版都能核可、驗過、再核可 | 正常路徑仍成立 |
| G5 重演工具 | `--since 2026-12-20` 實跑 22 次合併,約 21 秒,正常印出數字 | 未拆版路徑仍成立 |

G3、G6 與 `_part_rels` 的語法錯誤路徑只有修後測試綠,沒做修前對照,效果判定為未判定。

**② 正常、錯誤與相鄰呼叫路徑是否仍成立**

F1、F2 是兩個相鄰路徑的退步。上表列的正常路徑成立。

**③ 新發現在修前、修後的結果**

見各條的歸因。

**未驗範圍**
- 沒跑整套測試。
- 沒在 Linux 或 Windows 上跑。
- 沒試淺層複本與工作樹。
- `verify`、`split` 沒做新的極端輸入。
- `merge_replay` 已拆版的對照表只靠 `t_tsplit_replay_reads_names`。

這些結果不代表整體沒有回歸。

**清理**
我的臨時目錄已刪。兩次故意改壞的測試紅了,執行器在系統暫存區留下現場,不在我那一層,我沒刪,請編排者處理:
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-at08ywx1`
- `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/gctl-run-y8gaewen`

## 固定席

**棧別表態**
- `py-eventloop`、`py-parallel`、`py-external`:同意作者的答案。重演工具是有界池,git 失敗會往外丟。
- `py-memory`:`units` 加了不設上限的快取,跟表態內容一致。峰值數字我沒量,未驗。
- `py-hotpath`:綁的測試在,跑過是綠的。

**節點逐條**
- `code-loop守衛main-direct盲區`:掛鉤這次只動簽章提交檢查那一段,不影響。
- `anchor-integrity`:驗簽的把關沒變弱。空分檔資料夾改走單檔驗,裡面本來就沒有要簽的分檔。文字落差見 F4。
- `bound-tests-gate`(合約):`code-loop check` 跑固定席測試的路徑沒被這次修補碰到,不破壞。
- `lumos-cli-lifecycle`(合約):re-inject 的 sentinel 邏輯沒改,不影響。
- `lumos-cli-read`(合約):search 的過濾沒改,不影響。
- `guard-kill`(兩條合約):離開碼順序與 `--json` 輸出沒改,不影響。
- `測試執行器`:只新增與擴充測試案例,執行器本身沒改。
- `pitfalls-code-loop`:分級與簿記邏輯沒在修補差異裡,不影響。
- 超出上限只列名的節點:修補差異的程式面只有簽章判定、掛鉤一段、切檔程式、重演程式與測試,沒有看到牽動它們宣稱的行為。這些節點我沒有逐篇打開。

**新增殘留**
`837ae9342..2c4d90c8e` 範圍內,`governance/residual-index.json` 與 `docs/.governance-log.jsonl` 都沒有改動,新增行裡也沒有 `"residual-ask"` 列。因此沒有可逐條回答的殘留問答,換編號重問與第二代理兩題不適用。

總結:最高等級為 minor,共四條,沒有擋推送的項目。
