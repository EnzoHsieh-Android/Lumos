severity: minor

鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/904d33d44d4197f2d583554d3d1492764695dc4aef66ccf6e67296ed7e739707.json.warming` 不存在,我沒有刪也沒有改任何鎖。

我在 `/tmp/lumos-seat-work/code-條款回指範圍b/邊界-sonnet-r4/` 實跑,做完已刪。repo 沒動,`git status` 乾淨。`python3.14 scripts/test_lumos.py -k scope` 結果是 581 passed, 0 failed。

## 逐列驗收〈修補配對案例〉
- **G1 反引號夾 `[noclause:]` 三種位置:屬實。** 頭 `[noclause`:…`、尾 `…`]`、詞中 `[no`c`lause:…]` 都不算免條款,印疑似變體。實跑 `1. 範圍項 [noclause:手冊措辭調整不需條款`]` 得 `spans=[] VAR=[(7,'noclause')]`。
- **G1 理由內部夾反引號:屬實。** `[noclause:`碼` 只改手冊措辭]` 得 reason「只改手冊措辭」、合格、不報變體。
- **G1 同位置只報一行:屬實。** 變體與錯位共用 `_scope_mark_spans`。
- **G2 範圍項規則:屬實。**
  - `2026. x`、`1000. x` 不算項,`0. 零` 算編號 0 並報「編號有 0」。
  - `100.`、`999.` 算項。
  - `[test:t_a [scope:1]]` 得 `read=([],[])`,錯位印 ⚠。
  - 孤兒與疑似變體各最多 5 行。
  - 值最多 6 位:`[scope:1000000]` 得 `bad`。
- **G4 線性:屬實。** 我測了 14 種病態行:2 萬個 `[scope:1]`、2 萬個不收尾的 `[scope:1 `、2 萬個 `[test:t_a ` 加 `[scope:1]`、2 萬個 `[noclause:`、4 萬個反引號等。對 spans、variants、read、strip 四個函式,最慢 0.057 秒。整份 `_scope_cover` 在 1 萬條款時 0.65 秒,在 2000 項加每行 50 段反引號噪音時 0.8 秒左右。
- **G5 生效日覆寫:屬實。** 23 種值的結果:
  - 退回預設並講一次:空字串(靜默、當沒設)、全形數字、`2026-02-30`、`2026-2-5`、`20261215`、`0000-01-01`、`2026-W50-1`、`2026-12-15T00:00`、`+2026-12-15`、`abc`、`2026-13-01`、帶尾字。
  - 前後空白被 strip 後採用:`" 2026-12-15 "`、帶換行的值。
  - 採用並講被覆寫:`2099-01-01`、`0001-01-01`、`9999-12-31`、`2026-12-16`。
  - NUL 進不了環境變數(`ValueError: embedded null byte`),與本程式無關。
- **G5 疑似變體:屬實。** `[scope 1]`、`[sc`o`pe:1]`、`[Scope:1]`、`［scope:1］`、`[scope =1]` 都印 ⚠。`[scope of work]`、`[scope 一]` 不報。`[scope:]`、`[scope:１]`、`[scope:0]` 走 `scope_bad`。
- **拆函式行為不變:沒找到差異。** 我對 `_scope_pick_section`、`_scope_item_new`、`_choice_scope_route1`、`_choice_scope_route2` 手造了交錯散文、子項、全形空白、CRLF、BOM、`##<tab>範圍` 等輸入,輸出都合理。
- **機械式一致性模糊測試:沒找到不一致。**
  - 2 萬行隨機組合下,`_scope_mark_spans`、`_scope_mark_variants`、`_scope_marks_strip`、`_scope_marks_read` 沒有出現重疊、位置互相包含或例外。
  - 6 萬行隨機組合下,「看得見、帶半形或全形冒號的 `[scope`/`[noclause`」都會被收成合格標記或疑似變體,沒有被靜默吞掉的。

## 圖譜鏡頭逐條答(固定席)
這份 diff 不碰下列合約的受保護行為。依據是我讀了 `scripts/lumos` 相關函式,並跑了 `-k scope` 全綠。
1. **lumos-cli-read(search 排除 superseded)**:不影響。改動只在規格閘、spec-trace、選擇點提示,沒碰 search 濾網。
2. **guard-kill(rc 優先序、`--json` 純度)**:不影響。選擇點提示只加一行文字,`_choice_scope_fill` 出例外一律當查不到,不改 rc。`_choice_kill_survivor_list` 只多印一行。
3. **bound-tests-gate**:不影響。範圍覆蓋不經過綁定測試的真跑,`scope-missing` 另寫帳。
4. **lumos-cli-lifecycle(re-inject 保留 sentinel 外內容)**:不影響,沒碰注入。
5. **測試假綠形態(還原翻紅釘需前置斷言)**:不影響。新測試多帶前置檢查,例如 S16 的 `len(line)==280000`。
6. **design-loop 處置閘第五步**:不影響。計劃「不做」明寫不碰共用的 `_clause_check`。
7. **pitfalls-code-loop、loop-convergence-recording(★RISK★)**:不影響。我沒看到改動走到這兩個節點的行為。
8. **殘留題**:殘留清單「算不出來」(時間預算用完),我沒有能力逐條答,**⚠ 沒答**。我沒有看到本包 diff 改到殘留索引。

## E1 `_scope_visible` 是新增後沒人呼叫的死函式
severity: minor
blocking: 否
file: `/Users/enzo/harness/lumos-scope-trace/scripts/lumos:14022`
實跑:`grep -n "_scope_visible" scripts/lumos scripts/test_lumos.py` 只出現定義那一行。基準 `a6074273a` 有 0 處,頂端 `d94e4e5d4` 有 1 處,所以是本次新增、也沒有測試引用。
場景:它是修補把標記改走 `_scope_mark_spans` 後留下的舊判法,讀的人會以為還有一條「辨認標記用」的路徑。刪掉也不會有測試紅。維護風險小。
引句:「def _scope_visible(line):」

## E2 選擇點範圍提示會列出範圍裡不存在的項
severity: minor
blocking: 否
file: `/Users/enzo/harness/lumos-scope-trace/scripts/lumos:15 路一(_choice_scope_route1)`,對應 r4-A.patch 1642 行附近
場景:條款 `S1` 帶 `[scope:999,1]`,範圍只有 1 項。用假 ctx 跑 `_choice_scope_hint` 得:
`範圍項:Projects/p_計劃 第 1 項(條款 S1);Projects/p_計劃 第 999 項(條款 S1)`
規格閘會把 999 判成「指到範圍項 999,範圍沒有這一項」,但選擇點提示照列。只是提示,不影響擋與不擋。路一只驗條款還在、帶合格的 `[scope:]`,沒驗範圍項存在,這跟計劃〈範圍〉5 字面一致,所以只標 minor。
引句:「for n in (v.get("scope") or {}).get(cid) or []:」

## E3 範圍項整行只有標記時,訊息裡的 `first` 帶出編號「1.」
severity: minor
blocking: 否
file: `/Users/enzo/harness/lumos-scope-trace/scripts/lumos:15436`(`_scope_item_new`)
實跑:
- `1. [scope:3]` 得 `first='1.'`。
- `1. [noclause:`x`]` 得 `first='1.'`。
- `1. `未收尾` 得 `first=''`。
- 對應問題訊息是 `範圍項 1 沒有條款回指…:「1.」`,理由格式不合格那條也一樣。

原因是 `_scope_marks_strip` 連標記前的空白一起拿掉,留下的 `"1."` 後面不再有 `\s`,`_SCOPE_ITEM_RE.match(shown)` 失敗,走 `shown.strip()` 分支。判定與擋不擋都不受影響,只有顯示的字不對。
引句:「"first": shown[_SCOPE_ITEM_RE.match(shown).end():].strip() if _SCOPE_ITEM_RE.match(shown) else shown.strip(),」

## 判為不報的邊界(附實跑結論,供收貨對照)
- 標記頭中間夾 NUL(`[noclause\0:四個字啊啊]`)既不是合格標記也不報疑似變體,範圍項照判沒條款。新計劃會被擋,原因不明。單人工具、markdown 裡出現 NUL 近乎不可能,且 fail-closed,所以不當 finding。
- `[noclause:```四個字啊啊```]`(三個反引號)印疑似變體,屬已放行的「反引號判法跟 CommonMark 不同」天花板,不重報。
- 範圍項編號 1000 以上不算項(`[0-9]{1,3}`)。造 2000 項會讓整節被判「混雜」、全部條款變懸空,但範圍項超過 999 項不是真實場景,且計劃已明寫最多 3 位。
- 規格閘 ✗ 時逐條列出全部問題,沒有上限(推送前才限 5 條)。1 萬個懸空條款會印 1 萬行,實際計劃不會到這個量,給不出真實失敗場景所以不報。
- `LUMOS_SCOPE_COVER_SINCE` 設成未來日期會讓所有計劃變「舊計劃」而不擋,但 stderr 會講被覆寫,屬計劃明寫的緊急覆寫,不報。
- `.lumos/lint-waivers.json` 裡 `6556e58da58da203` 那筆 C901 放行已自述「目前沒有對應告警」,是無害的殘留,只是文件現況與放行檔多了一筆死放行。

最嚴重 severity:minor;blocking 共 0 條
