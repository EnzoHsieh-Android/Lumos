severity: minor

第一輪的修補大多有修前紅、修後綠的行為證據,沒有找到重大問題。找到兩個小問題,都出在新加的「逐字重複列只算一次」那一行,前提都是帳本被合併弄亂。

## F1 重複列只在決定函式去重,記通過印出的「再開一輪」在同一本帳上走不通
severity: minor
blocking: 否
引句:「逐字重複的列是合併留下的,只算一次,不算順序亂。」
佐證 file: `scripts/lumos:30804`、`scripts/lumos:47035`、`scripts/lumos:96029`
歸因:有證據的修復回歸(限印出的出口);`loop next` 與處置閘不認重複列是原本就有的行為。

重現步驟(用測試總檔的輔助函式,在我自己的臨時 repo 跑):
1. `_frc_repo` 造三輪,每輪 major、折入大於 0。
2. `_frc_freeze` 寫一份判定檔(手寫的通過判定,跟新測試同一招)。
3. 把帳本第 1 列原樣複製一份接到帳尾。
4. 依序跑 `code-loop pass`、`loop next --spec`、`loop status --disposal`。

結果:記通過叫人「再開一輪:lumos loop next …」,照做回 rc2,處置閘也回 rc2。複看輪就算記得進去,重新凍結時處置閘仍會擋。

修前這種帳回「判不了:順序亂了」,出口是把列排回來,那條走得通。修後換成走不通的出口。`loop next` 的錯誤訊息有叫人檢查寫入順序,接受風險那條出口也還在,所以不是死路。

依據: repro: `python3.14 -B exp2.py after`(腳本即上面四步)
```
pass rc 2 擋下:迴圈 code-x 最後一輪(r3)有重大問題,最後那次修補沒有人看過
    再開一輪,只看那次修補:lumos loop next code-x --spec …
next rc 2 擋下:第 'r1' 輪的記錄被別的輪次隔開後又出現(非連續重現)…檢查 .canary-log.jsonl 裡這個編號的寫入順序
gate rc 2 擋下:第 'r1' 輪的記錄被別的輪次隔開後又出現(非連續重現),帳的順序亂了,沒辦法判斷
```

## F2 重複列「留第一次出現的位置」,副本排在前面時會認錯最後一輪,沒人看過的修補被放行
severity: minor
blocking: 否
引句:「groups, err = _disposal_round_groups(list({json.dumps(r, sort_keys=True): r for r in rows}.values()))」
佐證 file: `scripts/lumos:24198`
歸因:有證據的修復回歸。

具體輸入:
- 原本的帳是 r1(major)、r2(minor)、r3(major,折 1),判定檔在這時凍結。
- 合併後變成 r1、r3 副本、r2、r3。
- 去重後的順序是 r1、r3、r2,決定函式把 r2 當最後一輪,回「不用複看」。
- 判定檔比的是指紋集合,所以不算過期,`code-loop pass` 回 rc0。

修前同一本帳回「判不了:順序亂了」並擋下。這種排列要合併把後一輪的副本放到前一輪之前,很少見,所以我列 minor。一種收法:只接受「拿掉的副本出現在原列之後,而且去掉後順序跟原帳一致」,認不出就照舊判不了。

依據: repro: `python3.14 -B exp.py before` 與 `after`(上面那組列,直接呼叫 `_fix_recheck_decide`,修後再跑 `code-loop pass`)
```
before: undecidable order None
after:  not-needed None r2
        pass rc 0
```

## 三個問題的回答

**① 原問題修好了嗎?**
做法:把修前的 `scripts/lumos` 換進修後的樹,跑 `-k t_fix_recheck`,得到 163 passed、21 failed;換回修後是 184 passed、0 failed。

| 案例 | 同一案例:修前 → 修後 | 判定 |
|---|---|---|
| A1 人裁提示同一來源 | S6「先查世界方向」紅 → 綠 | 已修復。另把 `again` 拿掉,S6 會紅 |
| B1 缺嚴重度被當乾淨 | S4 三條回 `not-needed` → `undecidable` | 已修復 |
| Q1 治理帳讀不到仍叫人接受風險 | S12 紅 → 綠 | 已修復 |
| Q2、T1 缺收斂記號 | S3 記號是空的 → 有一筆 | 已修復(只限判定通過且人裁接受這條路) |
| Q3、I1 第 5 輪仍說可多一輪 | S6 紅 → 綠 | 已修復 |
| I3、I4、T2 閘沒過卻叫人找人裁 | S9 共 12 條紅 → 綠 | 已修復 |
| T3 重複列被當順序亂 | S4 回 `('undecidable','order')` → `not-needed` | 只修了決定函式這一處,見 F1、F2 |

其餘幾條:
- **測試有效性:** 我另外做了 8 個單點改壞(兩處 `ask`、未記完條件、治理帳條件、`again`、去重、嚴重度檢查、收斂記號),對應的測試全部轉紅。
- **B3、I2(文件):** 讀過修補差異,三處手冊與指令手冊那一列都補上了;S13 在修後通過。修前版的文件我沒跑。
- **A2(併輔助函式):** 差異裡 `_frc_gov_decision` 已移除,改用 `_cr_decide_at`。
- **P1(計劃的表):** 「嚴重度缺了」那一列與「欄位壞掉一律判不了」那句都在。
- **B2、Q4(只改測試):** 新斷言在修後通過;我沒有針對它們另做改壞,殺傷力未判定。

**② 正常、錯誤與相鄰路徑仍成立嗎?** 在跑過的範圍內成立。
- `-k t_fix_recheck` 184/0,`-k t_disposal` 236/0,`-k t_codeloop_pass` 464/0。
- `-k t_cap_` 424/1。紅的是 `t_cap_world_since_parseable_and_fresh`,它看常數的 git 提交日,而我的臨時 repo 只有一個今天的提交,屬環境造成,與這次修補無關。
- 案例表的保留項目由 `t_fix_recheck` 那組涵蓋。例外是「真的順序亂照舊判不了」:一般亂序仍成立,夾著重複列的亂序見 F2。
- 沒跑全套。

**③ 新發現的案例修前修後各是什麼?** 見 F1、F2。F2 兩版都實跑了。F1 只實跑了修後;修前的行為依據是同類重複帳回「順序亂」(T3 那條紅斷言)加上讀碼,同一排列沒有端到端跑修前版。

## 圖譜固定席與殘留
- **loop-convergence-recording、pitfalls-code-loop:** 修補讓放行路徑補寫收斂記號、讓要複看時的提示分流,跟兩篇宣稱的行為方向一致,不破壞。
- **design-loop 的合約(處置閘第五步,條款綁測試):** 不影響,修補沒碰條款綁定;決定函式對非 `code-` 編號回「不適用」。
- **guard-kill、bound-tests-gate、lumos-cli-lifecycle、測試假綠形態、lumos-cli-read:** 不影響,修補沒碰 kill、固定席跑測試、CLAUDE.md 注入、解除安裝或搜尋。
- **其餘只列名的節點:** 沒逐篇讀。
- **新增殘留:** 沒有。這個範圍內 `governance/residual-index.json` 沒有改動,治理帳也沒有新增 `residual-ask` 列,所以沒有換編號重問或第二代理可核。

我的臨時資料夾已刪,測試和實驗留下、我認得名字的暫存目錄也刪了;實驗腳本另建的少數 `gctl-capretro-*` 若沒印出名字,我沒有去動。被審 repo 沒有改。

最高嚴重度:minor。
