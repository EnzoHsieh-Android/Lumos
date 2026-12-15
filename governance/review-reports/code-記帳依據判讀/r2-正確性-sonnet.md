severity: minor

審查全程以我自己的重現為準,沒讀上輪席報告、r1-intake、r1-fix.json 與 r2-intake.md。我逐 hunk 讀完程式與文件那一包和修補差異,另用測試總檔的 `_rbj_*` 工具在臨時 repo 實跑:檔名帶空白、帶雙引號、無結尾換行、CRLF、符號連結、目錄、改名、一次 3 萬條 repro 的案例,並做修前(2299ada0)與修後的並排比較。

### `file:` 依據寫成 `./路徑` 或 `//` 時,真實存在的檔被記成沒依據
severity: minor
blocking: 否
引句:「out = ctx.git("--literal-pathspecs", "ls-tree", "-z", commit, "--", path)」
依據: repro: 臨時 repo 內呼叫 `_review_basis_file` 一族(`/tmp/lumos-seat-work/code-記帳依據判讀/正確性-sonnet/p2.py`),用 `_rbj_inproc` 記帳
```
./src/pay.py:1   none  head 樹裡沒有這支檔:./src/pay.py
src//old.py:3    none  head 樹裡沒有這支檔:src//old.py
src/pay.py:1     has
src/old.py:3     has
```
失敗場景:席位把依據寫成 `` file: `./src/pay.py:1` ``,檔其實在 head 樹裡,也不是改動行。`_review_basis_file_ref` 放行這種寫法,但 `_review_basis_ls` 逐字比對 ls-tree 輸出,對不上就回 `"absent"`,最後記成沒依據。同理,`file:` 的行號寫成 `100-120` 這種範圍時,行號驗證不過,也記成沒依據。
後果:偏向多印提示(對 major 會要求先重現),不會漏提示,不擋記帳,所以只列 minor。
歸因:未判定。這是原有寫法,修補前後的 ls-tree 判法都一樣;我沒有在修前版本重跑同一案例。

### 其餘逐項核對:沒找到會出錯的路徑
- **邊界輸入**:空報告、只有一條 clean、沒有 severity 行、依據行在檔尾沒換行、BOM、CRLF、200 萬字元的超長行,都沒丟例外,解析時間不超過 0.3 秒。10 萬條發現約 1 秒。
- **判讀不擋記帳**:`_review_basis_record` 與 `_review_basis_after` 各有一層 `except Exception`,寫帳在兩者之間。判讀中途的例外會讓還沒判完的條目記 `internal`。`rec` 在例外時被清掉新欄位,所以不會留下半筆資料。回傳碼在我跑過的所有案例都是 0。
- **冪等與去重**:同席同報告記兩筆帳,`gov --stats` 的誤報段只算 1 筆(`p5.py` 實跑)。
- **時間比較**:生效日用 epoch 秒比較,台北 00:00 邊界與 UTC 寫法一致。沒帶時區或壞時間的帳列走「當生效前」那支。環境變數推遲時才留事件。
- **外來字串**:證據包來的編號與 source、`why`、`why` 帶的路徑、跳過的報告路徑,都先過 `_esc_clean` 或長度上限。`file:` 與 `rule:Projects/…` 只讀 git 物件,`--literal-pathspecs` 擋住 pathspec 魔法字,`..` 與絕對路徑被擋,讀不到 repo 外的東西。`--evidence` 沿用既有的逐段 lstat 與 `O_NOFOLLOW` 讀檔。
- **計劃對照**:200/500/20/60 秒/32 MB/20 MB 這些上限、保留順序(major 以上且非「有」的優先)、提示三種情況、`sha_mismatch` 與 `missing` 的分流、`waived` 排除,都跟 S1–S14 字面一致。
- **已知取捨**:diff 裡只要有一支檔名被 git 加引號,所有沒改動檔的 `file:` 依據都記判不了(`path_quoted`),`src/old.py:3` 實測如此。計劃〈實務隱患〉已明寫,所以不列 finding。

### 修補鏡頭三問
1. **原問題修好了嗎?**
   - **G1(檔名帶空白,已修)**:
     - 輸入:`src/空 白.py` 與 `src/s p.py` 第 2 行是改動行,另有 `src/old.py:3`(沒動)。
     - 預期:改動行記沒依據,沒動的行記有。
     - 修前(`old/lumos_old.py` 載入,`g1.py`):四條全記「有」,改動行被誤判成有依據。
     - 修後:兩條改動行記「none」,其餘仍是「有」。同一案例可比較,修補造成改善。
   - **G7(repro 加圍欄的規模)**:
     - 輸入:3 萬條,每條 `repro:` 後接圍欄。
     - 修前 7.7 秒,修後 1.2 秒(`g7.py`)。可比較,是改善。
   - **G6(`gov --stats --since 7`)**:
     - 輸入:一筆 60 天前、一筆 2 天前的誤報(`g6.py`)。
     - 修前修後都只印 1 筆。我重現不出修前的錯,原因多半是 gov 載入時已先照 cutoff 濾過。結論是未判定,但沒有回歸。
   - **G2、G3、G4、G5、G9**:只做了程式閱讀與間接實跑,沒有逐項修前修後比對,未判定。
2. **修補處的正常、錯誤與相鄰呼叫路徑仍成立嗎?**
   - 實跑 `p2.py`、`p3.py`,涵蓋:符號連結、目錄、改名檔、改動行、超出檔長、行號 0、`nonl.py` 無結尾換行、CRLF。
   - 結果都符合預期:改名檔裡沒動的行記「有」,CRLF 與無結尾換行的行數算得對。
   - 派工端的 `_lens_evidence_read` 重構後,失敗代碼與順序跟舊版一致(逐 hunk 比對)。派工端遇到遞迴爆掉仍照舊往外丟,記帳端記 `bad_json`。
   - `_ns_diff` 與 `_ns_git` 多了 `timeout` 關鍵字,既有位置參數呼叫不受影響。
3. **新發現的同一案例,修前修後各是什麼結果?** 上面唯一的 minor(`./src/pay.py:1` 記沒依據),我只在修後版本重現,沒在修前版本重跑,歸因為未判定。

### 未驗範圍與保留
- 我另起了 `python3.14 scripts/test_lumos.py -k t_basis` 當檢查。到我收筆時還沒跑完(輸出被緩衝),所以測試是否全綠沒有證據,也不能當作已驗。
- 我沒做:20 MB 差異的記憶體實測、真正的 3000 檔 git 逾時預算案例(沿用計劃自述)、載體跨輪的密鑰清單多輪實跑(只讀了程式)。
- 臨時資料夾 `/tmp/lumos-seat-work/code-記帳依據判讀/正確性-sonnet` 還沒刪,等背景的 `t_basis` 跑完、請編排者照原定整行指令清。我沒有記下那個背景程序的 pid。

severity: minor
