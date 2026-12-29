severity: major

上一輪三組的新測試都通過。但第一組的修法帶出一個回歸(F1),改測試名帶出一個會擋下推送的壞引用(F2)。

## F1
severity: major
blocking: 是
位置:`scripts/review_cover.py:241`(`_opaque`)

引句:「if not (coded or "text" in kinds or (f in code and "bin" in kinds)):」

依據: repro: 在臨時 repo 裡,分支把三支非程式檔換成 3 MB 隨機位元組或 LFS 指標,再跑 `lumos code-loop freeze`(修前 0cf9a4f、修後 47b2651 各一次)
```
修後:(34948 行) bytes 20740357  BinaryFiles 0
  a/asset.png 6913457 bytes   (3MB 二進位 → LFS 指標文字)
  a/data.dat  6915637 bytes   (小文字檔 → 3MB 二進位)
  a/empty.db  6911113 bytes   (空檔 → 3MB 二進位)
修前:(10 行) bytes 646  BinaryFiles 3
  這些檔席只看得到「有變」(圖檔這類,或太大):asset.png、data.dat、empty.db
```

**失敗情境**
- 舊版與新版只要有一邊解得成文字(空檔也算),另一邊再大的二進位都會用 `--text` 整支印出來。大到不讀(`unread`)的也一樣。
- 典型例子是「把大圖檔搬進 LFS」,或把佔位檔換成真的資料檔。換成 40 MB 的檔,材料會到數百 MB、幾十個分包。
- 判定要求每一包都派給算人數的席,等於審不完。
- git 輸出是整段讀進記憶體再解碼,記憶體用量跟著檔案大小走。
- 這違反計劃明寫的「超過 1 MiB 又被 git 當成二進位的檔…不讀內容、直接算,席只看得到「有變」」。
- 同一條件下,大於 32 MiB 的程式檔配一個小的解不開版本(`unread` + `bin`),也會整支印出。這一點只讀了程式,沒有實跑。

歸因:有證據的修復回歸(同一份腳本,修前只列檔名,修後印出 20 MB)。
建議:非程式檔只要任一邊是大的非文字(`unread`,或超過 `BLOB_MAX` 的 `bin`/`video`)就照舊藏。程式檔只要有一邊是 `unread` 也藏。補「文字↔大二進位」兩個方向的案例。

## F2
severity: major
blocking: 是
位置:`docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:86`

引句:「def t_cover_grace_window():」

依據: repro: `python3.14 scripts/lumos note-shape --diff 9870f81708a6f50460d88a890e96ed71c1cafff2..47b26517e5facf246bb3f356dec661133091dc0a`
```
擋下:這次推送碰到的筆記裡有指不到真測試的綁定(碰到的筆記整篇要乾淨,舊行上的也算)——
  docs/lumos-toolchain-knowledge/Systems/pitfalls-code-loop.md:86  指不到真測試(fake) t_cover_grace:改成真的測試名;…
rc=1
```

**失敗情境**
- 這次把 `t_cover_grace` 改名成 `t_cover_grace_window`,計劃與 `Systems/審過的內容` 跟著改了。
- `pitfalls-code-loop` 那條 RULE 仍寫著 `[test:t_cover_grace]`。
- 本 repo 的 `note_shape.test_refs` 是 `block`,所以推送前掛鉤和 CI 會擋下。
- `lumos lint` 對這篇是 0 問題,只靠 lint 看不出來。

歸因:有證據的修復回歸。同一指令跑到 `..0cf9a4f` 是 rc=0;0cf9a4f 的測試檔第 1646 行還有 `def t_cover_grace():`。

## F3
severity: minor
blocking: 否
位置:`scripts/review_cover.py:633`(`freeze_from`)、`:646`(`freeze_cmd`)

引句:「seen = oldest_seen(res) if res is not None and res.state in ("seen", "unseen") else None」

依據: repro: 用測試檔的 `_Cov` 夾具:先把 feat 併回 main、直接在主線上工作;`look("--base","root", sev="major", folded=1)`;只提交一個帳本檔;跑 `loop next` 後照抄它印的指令
```
修後 PRINTED: lumos code-loop freeze --out …/r2-snapshot.patch --repo '…'
     RC 2 這一版已經在主線上,算不出起點:自己給 --base <…>,從第一個提交開始就給 --base root
修前 PRINTED: … --from da4e2c3c…
     RC 2 沒有任何改動要看,不用凍
```

**失敗情境**
- 狀態是 `seen` 時 `res.start` 一直是 None。
- 算不出分岔點時(已在主線上,或沒有主線),退回整份凍結的指令缺 `--base`,照抄一定被拒。
- 錯誤訊息有教怎麼補,所以人救得回來。
- 第二組宣稱的「照抄就走得通」在這條路上不成立;新案例只測了有分岔點的分支。

歸因:有證據的原有漏查(修前修後都是 rc=2,只是理由不同)。

## F4
severity: minor
blocking: 否
位置:`scripts/review_cover.py:284`(`_TS_PACKET`、`_kind`)

引句:「_TS_PACKET = 188      # MPEG 傳輸串流的影片每 188 位元組一包」

依據: repro: 分支新增 `cam.mts`,內容是 192 位元組一包(AVCHD/M2TS 格式)共 11000 包,再跑 freeze
```
修後:7392330 bytes、9 行、沒有 Binary files
修前:302 bytes、5 行、Binary files(只列檔名)
```

**失敗情境**
- `.mts` 被 `_nodehome_code_kind` 認成程式檔(TypeScript 模組),而攝影機的 AVCHD 影片也用 `.mts`。
- 192 位元組一包的格式認不出是影片,整支會印進材料,每行極長。
- 程式 repo 裡放這種檔很少見。

歸因:有證據的修復回歸(範圍很窄)。

## 證據包逐筆
- 誤報: E7e13cb93ef52 理由:`scripts/lumos:102340` 是 `with open(...)` 讀前 4096 位元組,會自動關閉,`break` 與例外路徑也一樣。
- E876b46d7022a(py-external):git 呼叫都帶截止時間,逾時轉成 `Stop`。新加的 `freeze_from` 試凍共用同一個截止時間,`Stop` 有接住。未見問題。
- Eec3e726527a6(py-memory):表態的 `satisfied` 只涵蓋分類時的分批讀取。差異輸出本身沒有上限,見 F1。
- Ef346573f6e5f(py-hotpath):那個索引迴圈輪數很少,同意保留。另外,狀態為 `seen` 時,每次判定現在都多做一次試凍,即使指令不會印出來;量很小,不另列發現。
- Efd5da2dd1c6e、Ec13ee3166176(eventloop、parallel):沒有 async 或執行緒,不適用。

## 固定席節點(分組)
- `pitfalls-code-loop`:受影響,見 F2。
- `design-loop` 的處置閘合約、`loop-convergence-recording`:這次沒改記帳欄位與處置閘邏輯,不影響。
- `lumos-cli-read` 的搜尋合約:沒動 search,不影響。
- `測試假綠形態`:新增案例是真的跑指令、看輸出;F1 那個方向沒有案例守著。
- `測試執行器`、兩篇 Issue 與其餘只列名的節點:這份材料沒改到它們描述的行為,不影響。

## 角色卡
- be-api-compat:`_kinds` 回傳形狀改了,呼叫端只有 `_opaque`。`freeze_cmd` 與 `freeze_from` 簽名改了,呼叫端已同步。材料仍標 `v1` 但產生規則變了,用舊規則凍、含紀錄捷徑或大檔的材料會判 `regen`。此功能還沒進主線,不列發現。
- be-authz:沒有端點,不適用。

## 三問
1. **原問題的修復效果**(都只有修後的行為證據,我沒有在修前版本上跑新測試)
   - 第一組(大程式檔被藏):`-k t_cover_freeze_shows` 26 passed,含 `shows_big_code`。
   - 第二組(只多了帳本時印出空指令):`-k t_cover_recheck_names_files` 9 passed;但主線情境仍失敗,見 F3。
   - 第三組(紀錄檔名的捷徑與可執行檔沒印):`-k t_cover_freeze_skips_records` 10 passed。
   - `--repo` 寫相對路徑:`-k t_cover_record_needs_spec` 用 `TMPDIR=/tmp` 是 19 passed。
2. **正常與相鄰路徑**:`-k t_cover_grace` 18 passed。F1、F2 兩條相鄰路徑不成立。其餘 `t_cover_*` 沒有逐支跑,未判定。
3. **同一案例修前修後**:見 F1 到 F4 各自的輸出。

## 其他
- 用含中文的 `TMPDIR`(派工詞指定的位置)跑 `t_cover_record_needs_spec` 會紅 2 條。原因是測試用 `.split()` 拆指令,引號留在路徑裡;換成 `/tmp` 就全綠。這是測試本身的環境脆弱,與這次修補無關。
- 我的臨時目錄 `/tmp/lumos-seat-work/code-記通過認看過的內容/正確性-sonnet` 已刪。原工作目錄沒有改動。
