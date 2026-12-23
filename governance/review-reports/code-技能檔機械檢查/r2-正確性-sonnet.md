severity: major
model: claude-sonnet-5-6

### F1 指令結尾認 ` | `、`;`、`&&`,同一指令後半段的旗標整個丟掉
severity: major

- **blocking**:是
- **檔案與函式**:`scripts/lumos`,`_SKILL_CMD_END_RE` 與 `_skill_line_commands`
- **失敗場景**:手冊用法寫成 `lumos guard residual <node> --add <甲> | --remove <乙>`。這裡前後有空白的 `|` 是「二選一」,不是管線,但 `--remove` 被切掉,另一檔寫 `--remove <丙>` 時體檢不報。
  - 現有手冊就有這一筆:`skills/lumos-project-notes/reference.md:665` 的 `| --remove <資料夾>/<節點>#dN`。
  - 我拿修前、修後兩版掃現有手冊(不含 `history.md`),唯一差異就是這一筆消失。
  - 引號裡的 `;` 或 `&&` 同樣會切掉後面的旗標,例如 `--desc "甲;乙" --sha <提交>`:修前抓得到 `--sha`,修後是空的。
- **建議改法**:`|` 後面接 `--` 時不當結尾;找結尾前,引號裡的字也像角括號一樣先遮掉。
引句:「_SKILL_CMD_END_RE = re.compile(r"`|&&|;|\s\|\s")」
依據: repro: 見下方指令(F1、F2 共用;兩個技能檔各寫一種說法)
```
$ (暫存目錄 skills/a/)
SKILL.md:
`lumos guard residual <node> --add <甲> | --remove <乙>`
逾時 < 5 秒時跑 `lumos loop next x --tier <t>`,> 5 秒跳過
ref.md:
`lumos guard residual <node> --remove <丙>`
`lumos loop next x --tier <別的>`
呼叫 m._skill_flag_value_conflicts(<暫存目錄>)
修前 d3996203e: ['a:lumos guard residual 的 --remove 有 2 種填法說明:<丙>(ref.md:1);<乙>(SKILL.md:1)', 'a:lumos loop next 的 --tier 有 2 種填法說明:<t>(SKILL.md:2);<別的>(ref.md:2)']
修後 1b986131b: []
```
歸因:修補造成。修前 2 筆,修後 0 筆。

### F2 遮角括號會跨過反引號,把整個 lumos 指令遮掉
severity: major

- **blocking**:是
- **檔案與函式**:`scripts/lumos`,`_skill_line_commands` 的三層遮罩迴圈
- **失敗場景**:同一行散文有比較符號,例如 ``逾時 < 5 秒時跑 `lumos loop next x --tier <t>`,> 5 秒跳過``。
  - 第一輪遮掉 `<t>` 後,第二輪把 `< 5 … >` 整段當成一個角括號,反引號與指令一起被遮掉,這行一筆都抽不到。
  - 現有手冊的 csharp、kotlin `checks-catalog.md` 已有跨反引號被遮的行(`<=`、`>` 這類),只是那些行沒有 lumos 指令,所以目前沒有實際漏報。
- **建議改法**:遮罩不准跨反引號,改用 ``<[^<>`]*>``。改完要確認說明裡本身帶反引號的寫法。
引句:「shown = re.sub(r"<[^<>]*>", lambda m: "_" * len(m[0]), shown)」
依據: repro: F1 那段指令的第二組(`--tier`),修後 0 筆、修前 1 筆
```
'逾時 < 5 秒時跑 `lumos loop next x --tier <t>`,> 5 秒跳過'
   before [('loop next', '--tier', '<t>', 1)]
   after  []
```
歸因:修補造成。遮罩是這次新加的,修前抓得到。

### F3 衝突行的清控制字元與其他幾處新行為沒有測試守著
severity: minor

- **blocking**:否
- **檔案與函式**:`scripts/test_lumos.py`,`t_skill_health_doctor_section`、`t_skill_health_flag_values`
- **失敗場景**:下列改壞跑 `-k skill_health` 都是 42 過、0 失敗。
  - 只清大小那幾行,`_skill_flag_value_conflicts` 回的衝突行不清也不截長。衝突行才是帶手冊原文的那一類。
  - 「目前放行」清單(`bigger`)不清。
  - `_skill_flag_mentions` 的 `utf-8-sig` 改回 `utf-8`。
  - 略過停用節時不重設 `carry`。
- **建議改法**:加一個案例,讓填值說明含 `\x1b`,斷言衝突行裡沒有它。
引句:「return tuple([_esc_clean(x, _DOCTOR_LINE_MAX) for x in xs] for xs in (lines + _skill_flag_value_conflicts(root), bigger))」
依據: file: `scripts/lumos:5532`
歸因:修補造成。清理搬到這一行是這次改的,新增的測試只蓋到大小那幾行的資料夾名。

### F4 續行與巢狀說明仍有抽錯、漏抽
severity: minor

- **blocking**:否
- **檔案與函式**:`scripts/lumos`,`_skill_flag_mentions`
- **失敗場景**:
  - `lumos aa x && git rebase \`,下一行 `--q <乙>`:`--q` 被算給 `lumos aa x`。修前、修後結果相同。
  - 巢狀說明 `--p <甲 | 乙;<丙>>` 整個 `--p` 不列,因為取值的正則要求第一段角括號不含巢狀。新測試的期望值只列 `--q`,等於把這個漏抽固定下來。
- **建議改法**:指令已被 `&&`、`;`、`|` 截斷時不帶 `carry`;巢狀說明用遮罩後的字串定位取值範圍。
引句:「carry = parts[-1][0] if parts and ln.rstrip().endswith("\\") else None」
依據: repro: `_skill_flag_mentions` 讀上述兩行
```
'lumos aa x && git rebase \\\n  --q <乙>'
   before [('aa x', '--q', '<乙>', 2)]
   after  [('aa x', '--q', '<乙>', 2)]
```
歸因:原有漏查。

## 三問

1. **原問題修好的行為證據**:把修後的新測試套到修前程式上是 28 過、11 失敗,紅在以下幾項;修後程式是 42 過、0 失敗。
   - BOM 與收尾行帶空白的開頭欄位。
   - 一行兩個指令時旗標算錯頭。
   - 停用節裡的圍欄。
   - 其中 `doctor_section` 有一條是回傳形狀改變造成的例外,不能算行為證據。
2. **正常、錯誤、相鄰路徑**:
   - `loop_next_names` 26 過、0 失敗。
   - 現有八支超過 5,000 的技能都在各自上限內。
   - 行號切法 `_note_lines` 與 `_h2_section_lines` 一致。
   - 不成立的是 F1、F2 兩條抽取路徑。
3. **同一案例修前、修後**:F1、F2 修前抓得到、修後漏掉;F4 兩版相同。

## 改壞實驗

全部在複本上跑 `-k skill_health`,基準 42 過、0 失敗。

| 改壞 | 結果 |
|---|---|
| 結尾正則拿掉反引號 | 紅 |
| 遮罩三層改一層 | 紅 |
| 停用節範圍少算最後一行 | 紅 |
| 體檢不印「目前放行」清單 | 紅 |
| 停用節不重設 `carry` | 沒紅 |
| 旗標讀檔改回 `utf-8` | 沒紅 |
| 「目前放行」清單不清控制字元 | 沒紅 |
| 衝突行不清控制字元 | 沒紅 |

## 暫存現場

跑紅測試造成下列五個目錄,我沒有刪(不在我那一層),請編排者處理。它們都在 `/var/folders/tc/xmllmxtn4q5704lsy80wc1kw0000gn/T/` 下:

- `gctl-run-gwm4x3dt`
- `gctl-run-4rmeaytx`
- `gctl-run-87ygqgp4`
- `gctl-run-5cxb815d`
- `gctl-run-kfck6ede`

跑測試前那次列目錄因 zsh 萬用字元對不到而失敗,沒有「前」清單;上面五個是依測試輸出印的路徑認定的。同一個暫存區還有很多別人的 `gctl-run-*`,不要整批刪。

我自己那一層 `/tmp/lumos-seat-work/code-技能檔機械檢查/正確性-sonnet` 已刪。repo `/Users/enzo/orca/workspaces/lumos-toolchain/dab-check` 我沒有寫入。
