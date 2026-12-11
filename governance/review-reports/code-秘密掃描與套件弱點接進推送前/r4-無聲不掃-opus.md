severity: major

## 推送形狀實跑結果(修後 b873ec7,真 gitleaks 8.30.1,掛鉤與 lumos 複製進拋棄式 repo,遠端是本機裸 repo)

| # | 形狀 | 掛鉤離開碼 | 印了什麼 | 秘密有沒有到遠端 |
|---|---|---|---|---|
| S1 | 新分支首推 | 1 | 擋下,k.txt [aws-access-token] | 沒有 |
| S2 | 一次推兩個分支(f1 乾淨、f2 有秘密) | 1 | f1「乾淨」;f2 擋下,說明寫「排除了 1 筆 origin 已有的或這次推送前面已經掃過的」 | 沒有(整次被拒) |
| S3a/b | 推輕量 tag、推附註 tag(秘密提交不在任何分支上) | 1 / 1 | 兩種都擋下 | 沒有 |
| S4 | 強推,把已推過的乾淨提交改寫成帶秘密 | 1 | 擋下 c.txt 第 2 行 | 沒有 |
| S5 | 秘密只在合併解衝突那一步出現 | 0 | 「乾淨」,下一行「這 1 筆合併提交…沒掃」 | 有。計劃明寫這是限制,畫面也照實講,不算 |
| S6a | 秘密在 UTF-16 檔 | 0 | 「乾淨」加 UTF-16 提醒 | 有。照實講了,不算 |
| S6b | 秘密在含 NUL 的二進位檔 | 1 | 擋下,同時印「看不到裡面的字」(見 C4) | 沒有 |
| S7 | 推送目標直接寫網址 | 1 | 「這個遠端沒有追蹤分支可比,掃了整段歷史」,擋下 | 沒有 |
| S8 | 推到另一個遠端 backup(秘密已在 origin;`feat:main` 與 `feat` 兩種) | 1 / 1 | 擋下,只排除 backup 已有的 | 沒有 |
| S9 | `<遠端> <提交>:refs/heads/x` | 1 | 擋下 | 沒有 |
| S10 | 刪除分支 `:old` 同時推 feat | 1 | 擋下 | 沒有 |
| S11 | 遠端已有部分提交,只推剩下的 | 1 | 擋下,排除了 2 筆 | 沒有 |
| G | 遠端名含萬用字元:`o*`、`or?gin`、`o[r]igin`;另測遠端名 `refs/remotes/origin` | 全部 1 | 修後都印「含萬用字元…沒拿遠端追蹤分支排除」並擋下;`refs/remotes/origin` 沒排除任何東西,照掃照擋 | 沒有 |
| X | 跨行規則只改一行(見下) | 1 | 修後抓到 6 筆 | 沒有 |
| D | 同一次推送裡只刪掉夾在鍵與值中間的一行 | 0 | 「乾淨」 | **有**(C1) |
| T | 設定鍵寫成 `secret_scanning` | 0 | 一個字都沒印 | **有**(C2) |

真跑 gitleaks 的超過 15 種。

## 修補鏡頭

**補掃拿掉外層預篩之後,其他跨行規則抓不抓得到**:我從工具執行檔裡抽出內建規則,222 條裡有 162 條的樣式能跨行(大多是「鍵名、可跨行的空白、等號或冒號、值」這種共用形狀)。每支檔都只改一行來實測:

- 修後抓到 6 筆:generic-api-key(a.py 第 2 到 3 行)、kubernetes-secret-yaml、curl-auth-header(run.sh 第 2 到 3 行,只改 `-H` 那一行)、private-key(只換中間一行)、hashicorp-tf-password(main.tf 第 2 到 3 行),另加 s.yaml 一筆單行的 generic-api-key。
- 修前(28822d5)只抓到 2 筆:s.yaml 那筆單行的 generic-api-key 與 private-key。
- twitter 那一例連工具自己的資料夾模式都沒命中,是我造的樣本不對,不計。

**時間預算拆兩種**:照掛鉤的叫法,同一支狀態檔先跑 40 個指到遠端已有提交的 tag,再跑一條帶秘密的分支,`budget_sec` 設 1,提交 300 筆。

- 修前:40 個 tag 裡多半被判「時間已經用完」(畫面只看得到最後幾個,從第幾個開始沒留下來),狀態檔記 12.97 秒、標了逾時;分支沒掃、被擋。
- 修後:跑完 tag 時狀態檔是 used 0.0;分支照掃、命中、擋下,狀態檔記 0.22 秒。

我沒找到「叫了工具、卻沒記進預算」的路:從開始算預算那一刻到存狀態檔,每條出口都會記;S121 的測試也守著。git 查詢那一段,每個會讓結果變少的查詢逾時都會丟「沒掃」;只有數總筆數那一次逾時會被略過,但它只影響說明文字。

**變異驗證**(在 /tmp 的副本上,清過 __pycache__):

- 把 PEM 預篩加回去 → `t_secret_scan_multiline_real_generic_key`、`_k8s_secret` 翻紅。
- 拿掉萬用字元判斷 → `t_secret_scan_remote_name_glob` 紅 5 條。
- 讓預算記帳永遠回 0 → `t_secret_scan_tool_refs_share_budget` 紅 6 條。

---

### C1 同一次推送裡「只刪一行」就湊成的跨行秘密,補掃不看,畫面說乾淨
severity: major
blocking: 是
引句:「而且範圍要碰到那筆提交新增的行(沒動到的既有秘密不重報)」

- **壞在哪**:補掃只認「範圍碰到那筆提交新增的行」的命中(`scripts/lumos:59751`)。算新增的行時,只有刪除、沒有新增的區塊整個被濾掉(`scripts/lumos:59625`,`if adds`)。
- **失敗場景**:
  - 提交 A 新增 conf.py,三行是 `api_token =`、`# fill in below`、`"Qz7xK2mP9vL4nR8tW3yB6cF1"`。中間那行註解擋住了樣式,提交模式不命中。
  - 提交 B 只用 `sed -i '' '/fill in below/d' conf.py` 刪掉註解,鍵與值變成相鄰。
  - 同一次 `git push origin main` 推上去。
- **重現**:照上面造 A、B 兩筆,遠端先有一筆基準提交。
  - `gitleaks dir conf.py` 對最終內容報 1 筆。
  - `lumos secret-scan --diff <基準>..<B> --push-remote origin --pushed-ref refs/heads/main` 修前、修後都回 0,印「秘密掃描:乾淨——這次要推的 2 筆提交(有內容的 2 筆、工具說掃了 2 筆…)」。
  - 帶掛鉤真推:push rc=0,遠端 `main:conf.py` 就是那兩行鍵與值。
- **跟原本的設計理由對不上**:「既有秘密不重報」的前提是值已經在遠端;這裡的值是這次推送的提交 A 才加的。
- **改法**:只刪不增的區塊,把刪除點在新檔裡相鄰的兩行也算「碰到」。
- ⚠ 交編排者:這個形狀不常見(刪掉鍵與值中間的一行註解),但能完整重現,而且畫面說乾淨。
- 歸因:有證據的原有漏查。修前 28822d5 與修後 b873ec7 用同一個輸入都回 rc=0「乾淨」。

### C2 設定鍵寫成 secret_scanning 時,修後完全不出聲,秘密照推上去
severity: minor
blocking: 否
引句:「用 lint 開頭欄位鍵打錯那一支 _levenshtein_le1(只差一個字)」

- **壞在哪**:近名判斷改成「只差一個字」之後(`scripts/lumos:59148`),`secret_scanning`、`secret-scanning`、`secretscanning`、`secrets-scan` 都差兩個字以上,不再提醒。
- **重現**:主線與分支的 `.lumos/config.json` 都是 `{"secret_scanning": {"gate": "block"}}`,feat 分支帶 AWS 假金鑰。
  - 修前:rc=0,印「提醒:.lumos/config.json 有一個鍵叫 secret_scanning,是不是要寫 secret_scan?…」。
  - 修後:rc=0,一個字都沒印。
  - 帶掛鉤真推:push rc=0,遠端有 feat。
- **為什麼只算 minor**:計劃〈照實講的限制〉明寫「差兩個字以上…照樣無聲」,而且這是設定寫錯、閘本來就沒開。但 `secret_scanning` 正是 GitHub 那個功能的名稱,很容易被寫成這樣。
- 歸因:有證據的修復回歸。修前出聲、修後無聲,上面兩版同一個輸入。

### C3 計劃內部矛盾:近名提醒一處寫「差一兩個字、budget 會提醒」,條款寫「budget 不提醒」
severity: minor
blocking: 否
引句:「大小寫、底線、連字號不同,或只差一兩個字」

- **矛盾在哪**:計劃〈設定〉那段(`docs/lumos-toolchain-knowledge/Projects/秘密掃描與套件弱點接進推送前_計劃.md:363`)在修補差異裡是沒動的上下文,仍舉 `budget` 為會提醒的例子;同一份計劃的 S119(第 822 行)寫「鍵名差兩個字以上(`security_scan`、`budget`)時,它 應 不印那一行」,第 553 行也寫只差一個字才出聲。
- **後果**:照第 363 行寫的測試會期待 `budget` 出聲,跟條款相反。另外同一行說 `budget_sec` 是「一次推送的時間上限」,沒跟著改成第 423 行「叫工具的合計上限」的新語意。
- 歸因:有證據的修復回歸(文件)。r4 修補改了 S119 與第 553 行,沒改第 363 行。

### C4 二進位檔裡抓到命中,同一畫面卻說「看不到裡面的字」
severity: minor
blocking: 否
引句:「含 NUL 位元組(二進位檔,或不帶記號的 UTF-16)」

- **重現(S6b)**:提交 `printf 'X\0\0\0aws_key = "AKIA…"\0\0' > b.bin2`。擋下訊息列了 `b.bin2 第 1 行 [aws-access-token]`,緊接著又印「提醒:這 1 支檔含 NUL 位元組…秘密掃描看不到裡面的字;裡面有金鑰的話這道閘不會講話:b.bin2」,兩句互相矛盾。
- **出處**:`scripts/lumos:59612` 判含 NUL 的檔時,不看這支檔有沒有命中。
- 歸因:有證據的原有漏查。這段不在 r4 修補範圍;修前沒有另外跑。

---

## pitfalls 與圖譜鏡頭

- **pitfalls**:共 4320 條,其中 7 條是內建題「檔案 handle 有沒有 with/確定 close」,全部是誤報。59475、59700、59705、59763、59826、60217 都是 `with open`;47599 是既有程式、不在這次範圍。其餘 4313 條是 ruff 告警(複雜度等),不涉及會無聲不掃的行為。
- **固定席節點**(逐條判,改動只碰 secret-scan 的函式與掛鉤裡秘密掃描那一段):
  - bound-tests-gate:不影響。`t_bound_tests_gate` 16 條全綠。
  - guard-kill:不影響。`t_guard_kill_rc_precedence` 4 條、`t_guard_kill_json_purity` 6 條全綠。
  - 測試假綠形態:不影響。兩支綁定測試各 5 條全綠;新的真工具測試也帶「★前置★」斷言,證明測試現場真的成立。
  - lumos-cli-read:不影響。`t_search_forget_superseded` 19 條全綠。
  - lumos-cli-lifecycle:不影響。`t_reinject_preserves_outside` 3 條全綠。
  - Issues/code-loop守衛main-direct盲區:不影響。掛鉤裡代碼審那一段沒改。
  - pitfalls-code-loop、loop-convergence-recording(★RISK★):這次修補沒動到它們的程式路徑。
- **這次新增的殘留**:沒有。從起點到頂端,`governance/residual-index.json` 沒變;`docs/.governance-log.jsonl` 新增 72 行,裡面沒有任何 residual 列。所以不存在「換編號重問」或「第二個代理」的問題。

## 三問

1. **原問題修好的行為證據**:
   - 跨行規則:修前只抓到 2 筆,修後 6 筆,同一個 repo 兩版各跑一次。
   - 時間預算:修前 40 個沒東西要掃的 tag 就耗掉預算,秘密分支被判沒掃;修後 used 0.0,分支照掃照擋。
   - 萬用字元遠端名:遠端名 `o*` 修前「沒有要掃的」rc=0,秘密會推上去;修後擋下。
   - 三處修補各自改壞一次,對應的測試都翻紅。
2. **修補處的正常、錯誤與相鄰呼叫路徑**:上表 S1 到 S11 全部照擋或照實講。合併提交與 UTF-16 的提醒都還在。沒東西要掃的 ref 不吃預算;要叫工具的 ref 時間累計正確。
3. **新發現在修前與修後各是什麼結果**:
   - C1:修前、修後都是「乾淨」rc=0。
   - C2:修前提醒,修後無聲。
   - C3:文件,修後才出現矛盾。
   - C4:修後實測;修前沒跑(屬既有段落)。

## 沒驗到的範圍

- `-k secret_scan` 整組只在副本上跑,只有 scripts 兩支檔,沒有 docs 與 skills。讀文件的 S11 系列因此失敗,屬環境不同;輸出被截斷,整組的通過總數沒看到,其餘結果未判定。
- 真工具測試、預算測試與固定席綁定測試都另外跑過,全綠。
- `git remote set-url` 換倉庫後推新分支的那種:計劃已列為限制。我注意到「乾淨」那一行不印「先 git fetch --prune」的提醒,這跟計劃第 299 行的寫法一致,沒另外立案。
- 沒驗到的形狀:從工具內建放行路徑(例如 vendor)原封改名搬出來;Linux 環境;git 查詢真的卡住超過 20 秒(只讀了程式,沒造慢的 git)。

自己那一層暫存已照字面指令 `rm -rf /tmp/lumos-seat-work/code-秘密掃描與套件弱點接進推送前/無聲不掃-opus` 刪除;被審 repo 沒有任何已追蹤檔被改動。

最高等級:major
