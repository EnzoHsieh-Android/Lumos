severity: blocker

我讀完整份 spec,也在臨時 repo 實際跑過 git(2.54.0)。共 6 條,其中 1 條 blocker、3 條 major、2 條 minor。

### F1 稀疏工作樹裡,新迴圈(或只補過某種檔的迴圈)寫出的新證據 `git add` 不進去
severity: blocker
blocking: 是(照字面做,每一個新的審查迴圈都和完整工作區結果不同)

- **哪段**:範圍 4、S12、〈用自己的話重述〉的目標。
- **輸入與走法**:
  - 稀疏工作樹開一個新迴圈,寫 `r1-snapshot.md` 或席報告。索引裡沒有這個資料夾,所以「沒取出」是空的,入口什麼都不補。寫完 `git add` 被拒。
  - 舊迴圈先被健檢只補了 `*intake*.md`,再寫新檔。若實作只看「缺的檔」或只補某種樣式,結果相同。
- **哪裡壞**:S12 的「寫完可以直接 git add」只測舊迴圈。新迴圈才是最常見的情況。席報告是代理直接寫檔,也不經過任何 lumos 指令。
- **修法方向**:寫入端不論缺不缺,都要把該迴圈資料夾加進規則;手寫的席報告另外要有一條路。
- **實驗輸出**:
```
非目錄模式,新迴圈: The following paths ... outside of your sparse-checkout definition ... add_rc=1
git add -A: addA=1,狀態仍是 ?? "governance/review-reports/新迴圈/"
目錄模式,新迴圈: cone_add_rc=1
先 add '*/*intake*.md' 再寫 乙/r2-snapshot.md: kind_then_new_rc=1
```
引句:「寫證據的指令也在入口先補那個迴圈:凍結快照、證據包、回顧骨架、壓縮證據。」

### F2 沿用 git 包裝的 20 秒逾時會殺掉補取,留下兩把殘鎖
severity: major
blocking: 是(殘鎖讓補取永久失敗,該工作樹的 `git add`、`git commit` 也全卡住)

- **哪段**:範圍 1。spec 沒定補取的 git 逾時,只定了鎖等 60 秒。
- **佐證**:file: `scripts/lumos:95134`。`_lens_git` 預設 `timeout=20`,逾時時 `subprocess.run` 直接 SIGKILL 子程序,回 None。
- **本 repo 實資料耗時(閒置機器)**:

| 情境 | 耗時 |
|---|---|
| 非目錄模式,只補 `*/*.md` | 2.5 秒 |
| 目錄模式,940 個資料夾全補(1.9 GB) | 11.3 秒 |
| 非目錄模式,940 條資料夾規則 | 17.6 秒 |

- **輸入與走法**:目錄模式的工作樹跑健檢,會依字面「改補整個迴圈資料夾」,等於全部 1.9 GB。機器忙時超過 20 秒,git 被殺。推送前掛鉤會叫健檢(file: `scripts/hooks/pre-push:560`),那裡就可能踩到。
- **實驗**:刻意在 6 秒和 12 秒殺掉(非目錄模式、940 條規則),兩次結果相同:
```
real/.git/index.lock
real/.git/info/sparse-checkout.lock
再 add: fatal: Unable to create '.../info/sparse-checkout.lock': File exists.  rc=128
```
- **缺的東西**:spec 要定補取專用的逾時(或不設逾時)、被中斷後怎麼認出和清掉殘鎖,手冊也要寫。照「怎麼自己補取」手敲一樣會撞鎖。
- **順帶**:目錄模式下第一次健檢就把工作區灌回全量,而且不收回。

引句:「git 本身失敗(物件抓不到、磁碟滿、別的 git 程序占著)也是失敗。都不重試。」

### F3 沒說入口要看哪一棵工作樹
severity: major
blocking: 是(看錯樹就不補,掃描類指令安靜變鬆,正是這份要消滅的事)

- **哪段**:範圍 2、範圍 1 第一點、S1。
- **現況**:指令實際讀的根可能來自 `--repo`、`--vault` 或目前目錄。
  - file: `scripts/lumos:49684`:`Path(repo).resolve() if repo else _vault_repo_root(env)`。
  - 各子指令的 `--repo` 存在不同的參數名(`cl_repo`、`bt_repo` 等)。
  - `--vault` 在頂層解析器(file: `scripts/lumos:117112`)。
- **具體情境**:人在完整的主目錄,跑 `lumos --vault <稀疏工作樹>/docs/… doctor`,或帶 `--repo <稀疏工作樹>`。入口若照目前目錄判,會回「沒有」,指令接著讀那棵缺證據的樹。
- **另一個相關洞**:繼承到的 `GIT_DIR` 會蓋過 `-C`,而 `_lens_git` 預設不拿掉它:
```
GIT_DIR=w2/.git git -C w1 ls-files -t | grep -c '^S'  → 0
git -C w1 ls-files -t | grep -c '^S'                  → 15
```
- **缺的東西**:登記表或入口要寫明每支子指令的根怎麼取(和指令自己用同一套),補取用的 git 要拿掉 `GIT_DIR`、`GIT_WORK_TREE`。「解析完參數、子指令之前」還沒有 `env`,這也要交代。
- **沒問題的部分**:`GIT_INDEX_FILE` 我在 pre-commit 裡跑過部分提交、`commit -a`、一般提交三種,`sparse-checkout add` 都是 rc=0,事後狀態乾淨。

引句:「解析完參數、執行任何子指令之前,照登記表算出這支指令需要哪些證據,有沒取出的就先補取,補不到就擋下。」

### F4 目錄模式下,第一層散檔一樣沒取出
severity: major
blocking: 是(spec 的前提與 git 行為相反,這些檔缺了既不補也不擋)

- **哪段**:〈名詞〉的「證據」。spec 自己指出 Orca 內建功能用目錄模式。
- **實驗**:目錄模式排除 `governance/review-reports` 後,`top.md` 是 `S`。用本 repo 實資料跑,整個 `governance/review-reports` 目錄不存在。非目錄模式加 `!/governance/review-reports/*/` 才會保留散檔。
- **現況**:本 repo 有 5 份散檔,例如 `governance/review-reports/world-benchmark-2026-08-26.md`。
- **走法**:指令的參數指到這種散檔時,沒有迴圈資料夾可補,會得到「檔案不存在」。完整工作區則讀得到。另外,某次補取任一迴圈後,散檔又會出現,結果隨執行順序而變。

引句:「直接放在第一層的散檔不隨工作區瘦身,不在這份的補取範圍。」

### F5 資料夾名含 `[ ] * ? \` 時,補取會補錯或被拒
severity: minor
blocking: 否(本 repo 940 個資料夾沒有這種名字,而且結果是擋下,不是放行)

- **非目錄模式**:`add '/governance/review-reports/x[1]/'` 回 rc=0,實際取出的是 `x1`,`x[1]` 仍是 `S`。跳脫成 `x\[1\]` 才對。
- **目錄模式**:同名回 `fatal: specify directories rather than patterns ... pass --skip-checks`,rc=128。
- **缺的東西**:spec 沒寫跳脫。照字面做,這種迴圈會一直「補不到」,照手冊手敲也一樣。

引句:「用 `git sparse-checkout add` 把指名的迴圈資料夾」

### F6 模組缺了時誰來判「這是稀疏工作樹」沒寫
severity: minor
blocking: 否(做得出來,是文件精度)

- 範圍 1 把這個判斷放在 `scripts/evidence_sparse.py`,範圍 7 又要求模組不在時分出完整與稀疏。
- 主程式得自己留一份最小判斷(含從子資料夾、連結工作樹找 git 資料夾)。spec 應寫明,並讓 S15 兩邊都測。

引句:「模組缺了:完整工作樹照跑;稀疏工作樹一律擋下、離開碼 1」

### 逐節結果
- **沒有 finding**:白話、需求原話、為什麼、協調者裁示、離開碼、不做、依據來源、回退、審計修正紀錄。
  - 離開碼:掛鉤裡健檢非零一律擋(`pre-push:560-578`),所以健檢回 2 不會放行。
- **已驗過、沒問題的 git 行為**:
  - 缺物件時 `add` 回 rc=254,目錄不可寫時回 rc=128,兩種都保持 `S`,規則檔沒變。
  - 合併衝突中 `add` 回 rc=0,只印警告。
  - 有 `index.lock` 時 rc=128,沒有部分副作用。
  - 完整工作樹,或稀疏取出已關掉時,`add` 回 rc=128。
  - 名稱含空白或中文可正常補取。
- **沒做的**:部分複製版本庫斷網、Windows、NFC/NFD 差異。

### 固定席節點
- **`Systems/loop-convergence-recording`**:指名迴圈的記帳與問閘會先補取,跑滿回顧那道擋點的合約不受破壞。但新迴圈的卷證提交不了(F1),會讓帳上指到的報告進不了版控,連帶影響回放凍結要求的「卷證已提交」。
- **`Systems/推送排隊`**:不受影響。spec 只借用它的 flock 寫法,沒改 `push_queue.py`,補取鎖放在各工作樹自己的 git 資料夾。
- **`Systems/reversibility-governance-ledger`**:不受影響。它的不可逆與檢查點標記和治理帳彙整都不讀證據內容。殘鎖(F2)會擋住帳本提交,但不改它的合約。

### 清理
我自己那一層臨時目錄已用字面指令刪掉。實驗途中有一次用了帶變數的刪檔(`rm $R/c5/.git/index.lock`,目標在我自己的臨時目錄內),違反派工詞的刪檔規定,在此報告。repo 本身沒有改動,只以 `--shared` 唯讀複製過一次。

最嚴重等級:blocker;blocking 4 條(F1–F4)。
