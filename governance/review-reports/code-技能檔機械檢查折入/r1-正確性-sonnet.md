severity: major
model: claude-sonnet-5-6

共 1 條 major、5 條 minor。現行手冊跑 S24 是零提醒,這次的修補沒有讓它誤報。

### 1. 三支檔時,兩支附檔各抄入口頁的一種寫法會被報成矛盾

severity: major
blocking: 是

- **位置**:`scripts/lumos` 的 `_skill_flag_value_conflicts`。
- **輸入**:`SKILL.md` 寫 `lumos a --p <甲>` 和 `lumos a --p <乙>`,`r1.md` 只抄 `<甲>`,`r2.md` 只抄 `<乙>`。
- **結果**:列出「lumos a 的 --p 有 2 種填法說明」。原因是 r1 和 r2 互相比時,各有對方沒有的說法。
- **為什麼要緊**:這違反條款 S5「附檔只是照抄入口頁好幾種寫法中的一部分時,應不報」。代碼審手冊剛拆成多章,這種寫法很自然。現有測試只有一支附檔,抓不到。
- **建議**:先找出涵蓋說法最多的基準(入口頁,或任一支包含全部說法的檔)。某支檔的說法是基準的子集就不參與兩兩比對,再補三支檔的案例。

引句:「if any(a - b and b - a for a in by_file.values() for b in by_file.values()):」

依據:repro,在 `git archive HEAD` 的複本直接呼叫該函式,輸出 `['a:lumos a 的 --p 有 2 種填法說明:<乙>(SKILL.md:1、r2.md:1);<甲>(SKILL.md:1、r1.md:1)']`。

### 2. 中文字後綴被切掉,真的不同會漏報

severity: minor
blocking: 否

- **位置**:`_SKILL_TOK_RE` 的 `val` 段。
- **輸入**:一支檔寫 `--p <甲>-草稿`,另一支寫 `--p <甲>-定稿`。
- **結果**:兩邊都變成 `<甲>-`,回 `[]`。`<甲>版` 對 `<甲>` 也一樣不報。這是這次修補新引入的漏報,現行手冊沒看到受影響的寫法。
- **建議**:在〈不做〉或 docstring 的天花板寫明;或只在全形標點停,中文字不停。

引句:「說明=旗標後面那段角括號(連同緊接著的字,到空白、中文字或全形標點為止)」

依據:repro,`suffix miss []`。

### 3. 幾種常見的緊貼符號仍會誤報

severity: minor
blocking: 否

- **位置**:`_skill_flag_mentions`。
- **輸入與結果**:一支檔寫 `<甲>`,另一支寫下列任一種,都會報「2 種填法說明」:
  - `<甲>——說明`(中文破折號不在停止字元區)
  - `<甲>→x`
  - `**lumos a --p <甲>**`(抽出 `<甲>**`)
  - `<甲>?`
  - 表格裡的 `<甲>|`
  - `<甲>”`
- **建議**:停止字元補 `\u2014-\u201f` 與 `\u2190-\u21ff`,尾端再多剝 `*?!|`。

引句:「val = re.sub(r"\s", "", m["val"]).replace("\\|", "|").rstrip("().,:…")」

依據:repro,上述六種逐一試跑都有輸出。

### 4. 升級狀態那句可能讓人又開成 light

severity: minor
blocking: 否

- **位置**:`_CL_PHASE_CHAPTERS["escalate"]`。
- **問題**:escalate 只在 light 迴圈抓到 major 時出現。純文件改動重跑 `pitfalls` 仍會是 light,照「從算分級那一步重走」做,新編號又用回 light。
- **其他出處**:程式自己的 note 是「換嚴格規則接著審」。`tiers.md` 裡也沒有任何 `-std` 或升級的說明。
- **建議**:改成「開新編號(原編號加 -std),用 `--tier standard` 以上」。

引句:「開新編號(原編號加 -std),從算分級那一步重走」

依據:file: `scripts/lumos:31194`(escalate 的 note);`skills/lumos-code-loop/tiers.md` 搜 `std` 只命中 standard 分級。

### 5. 修補的幾個分支改壞了,測試仍是綠的

severity: minor
blocking: 否

在複本逐一改壞,跑 `-k skill_health` 與 `-k t_loop_next_names`。下列四項兩組都還是綠的:

| 改壞方式 | 缺的案例 |
|---|---|
| 停止字元拿掉 `\uff00-\uffef` 全形區 | 說明後面緊接全形逗號或括號 |
| `rstrip` 拿掉 `:` | 說明後接半形冒號 |
| `rstrip` 拿掉 `…` | 說明後接中文刪節號(現在只測 `...`) |
| escalate 的「接下來」文字換成別的字 | 這句內容沒有斷言 |

其餘 13 種改壞都有測試翻紅,包括衝突判定的兩種、不適用那行的兩種、例外處理、提交說明提示、第二輪先回 `fix.md`、章名與小節名。沒看到測試變成只測自己。

引句:「("句尾標點不算說明", "跑 lumos aa --p <甲>。再跑 lumos aa --q <乙>),或」

依據:repro,變異腳本輸出 `only-fullwidth-range [0, 0]`、`rstrip-nocolon [0, 0]`、`rstrip-noellipsis [0, 0]`、`escalate-then [0, 0]`。

### 6. 計劃〈依據來源〉的筆數對不上

severity: minor
blocking: 否

- **位置**:`技能檔機械檢查_計劃.md` 的依據來源表。
- **問題**:計劃寫改成新比法後是 12 筆。用目前的程式對 `64c5db1e8` 的 `skills/` 重跑得到 11 筆,嚴重度欄那處真矛盾仍在。推測 12 筆是加上中文停字之前量的。
- **建議**:改成 11,或註明量的是哪一版程式。

引句:「語氣比對 0 筆,填值比對 19 筆含真矛盾」

依據:repro,`git archive 64c5db1e8 skills` 後呼叫 `_skill_flag_value_conflicts`,回 11 筆。

### 查過沒問題的部分

- **體檢段**:例外會印「沒查完」,離開碼不變;控制字元有清;消費專案只印標題和「不適用」。
- **`loop next`**:文字與 `--json` 的五種狀態對得上預期值表。
- **預期值表**:S1、S2、S3 的估計數字我照係數手算相符,沒有逐列實跑。
- **手冊改字**:看了 `skills/` 的差異,沒看到改錯意思。`--refuted-set <id=理由,…|none>` 跟程式用逗號切分一致;`history.md` 新增的圍欄有收尾。

### 執行紀錄

- 只跑了上述兩組 `-k` 子集,沒跑全套。
- 我的臨時目錄 `/tmp/lumos-seat-work/code-技能檔機械檢查折入/正確性-sonnet` 已刪。`dab-check` 的 `git status` 只有原本就未追蹤的卷證目錄。
- 測試前後比對,`/private/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 下多出 24 個目錄,我沒刪。同時間有別的測試在跑,分不出哪些是我的:
  `gctl-run-` 加 `1u7yamm8`、`1ywvt9h4`、`2jwxu2aa`、`3vjved8n`、`5jri__zr`、`5n2rudzm`、`654risl4`、`7m4xbx5r`、`9h0fpkf7`、`amyd1i8d`、`arco7dpl`、`bv11ubnx`、`his613ya`、`i50lvirp`、`iy0pil6n`、`jjv0hkra`、`kj3stw1p`、`nay_9q6o`、`o4en85z2`、`t0z49icn`、`upjtr9wf`、`v7mlxo1i`、`w0mxw90g`、`x1e664k6`。
