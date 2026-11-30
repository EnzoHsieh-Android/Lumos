severity: major

我走完了橫幅、盲判步驟示範、測試改名與 `_kill_merge_need` 說明四塊。在 /tmp 複本(5c76f2a96)逐點改壞後,各跑對應的 `-k` 測試,結果見下。

固定席(fx-lens-r2.txt 的 38 個節點加 top 8)逐條判。這次改動只動 `cmd_guard_kill` 的橫幅輸出、`_kill_merge_*` 的估時、`_kt_bj_howto` 與其餘份提示的字串。choice-kill 的判定、治理帳、殺傷力帳本寫入、回傳碼都沒動(`src_tag != _CHOICE_KILL_GATE` 的帳本分支原本就存在)。唯一輸出面的變化是兩句配方層橫幅不再出現在 choice-kill 的 stderr。全專案搜尋,沒有程式讀取這兩句橫幅的字串,只有被審的測試與 `skills/lumos-project-notes/reference.md:531` 提到。因此判「不影響」該節點宣稱的行為與合約,包括 `Systems/guard-kill.md`、`Systems/棧別提問表態閘.md` 與其他列出的守衛節點。

## 發現

1. 盲判其餘份提示的「模式旗標」與「`--branch`」沒有測試守住。
severity: major
blocking: 是
file: `scripts/lumos:77848-77850`(`_cmd_codeloop_bj_template` 的 `flag = {...}.get(mode, "")`);`scripts/lumos:77447-77453`(`_kt_bj_howto` 的 `+ br`)
失敗場景:`--template --disagreements` 分份時,stderr 的「其餘用」必須是 `--disagreements --part 2`。`t_blind_judge_steps_use_missing` 與其他 146 支 blind_judge 測試只驗了 `--missing` 與不帶旗標兩案。我把 `flag` 字典拿掉 `"disagreements"` 鍵,146 案全綠。另把 `howto` 步驟①其餘份的 `+ br` 拿掉,推 `HEAD:別名` 時第 2 份會漏 `--branch`,同樣 146 案全綠。這兩個都是修補宣稱要擋的錯,不是只缺覆蓋。
重現:M5 把 `{"missing": "--missing ", "disagreements": "--disagreements "}` 改成 `{"missing": "--missing "}`;M4 把 `"其餘每份寫到各自的檔:`--missing --part 2" + br` 的 `+ br` 刪掉。兩者執行 `python3.14 scripts/test_lumos.py -k blind_judge`,輸出都是 `146 passed, 0 failed`。
引句:「flag = {"missing": "--missing ", "disagreements": "--disagreements "}.get(mode, "")」
歸因:未判定。這是新測試的覆蓋缺口,修前版本沒有這段功能,沒法兩版對照;只見測試通過不能證明問題解決。

2. 缺第一盲判與缺仲裁兩條路徑對輸出檔名處理不一致。
severity: major
blocking: 是
file: `scripts/lumos:77607`
失敗場景:`code-loop check` 只缺仲裁時,`scripts/lumos:77607` 印出的是 `blind-judge --template --disagreements{br} > /tmp/bj-arb.json`。仲裁格超過 30 段分兩份時,stderr 會叫人另外印第 2 份,但這行示範仍是同一個檔名,而且沒說先把每一份都印出來再寫回。r1 c3 修的是「同一檔名讓後一份蓋掉前一份」,這條同族路徑沒修。`_kt_bj_howto` 步驟④已改成 `bj-arb-1.json`、`bj-arb-2.json`,同一支檔裡兩處示範互相不一致。
引句:「> /tmp/bj-arb-1.json`(分份時同樣先把每一份都印出來,其餘每份各自的檔」
歸因:有證據的原有漏查。`git -C /Users/enzo/harness/lumos-lab-fixes show f5e8711f5:scripts/lumos` 的同一行在修前就是 `/tmp/bj-arb.json`,修補只改了 `_kt_bj_howto`。修後該行未變,是修補沒掃到的同族路徑。
我沒有實跑出一個超過 30 段的缺仲裁現場(未能重現),所以嚴重度自降一級,按 major 交。

3. 示範指令不能照抄,skill 文件與程式字面也不一致。
severity: minor
blocking: 否
file: `scripts/lumos:77448`;`skills/lumos-code-loop/SKILL.md:27`
失敗場景:程式印的第 2 份示範是 `--missing --part 2 > /tmp/bj-2.json`,前面缺 `lumos code-loop blind-judge --template`,照抄會跑不起來。第 3 份以後只有 `…`。兩份 skill 文件寫 `/tmp/<分支>-bj-1.json`,程式印 `/tmp/bj-1.json`。我只能指出字面不同,沒有跑出實際錯誤。
引句:「其餘每份寫到各自的檔:`--missing --part 2」
歸因:未判定。

## 已驗主張與證據(含未驗範圍)

- 橫幅條件:在 /tmp 複本逐一改壞後跑 `-k choice_kill_no_recipe`。
  - 改成一律印出:壞法記 killed 與全部弱證據兩案紅。
  - 改成 `not src_tag`:situation-rule 兩個對照案紅(明寫 source 與經 `recipes_override` 推成)。
  - 改成 `src_tag is None`:同樣兩案紅。
  - 結論:新拆的兩個對照案確實抓得到「橫幅條件改寬」。
  - 不帶 source 的直接 `guard kill` 對照案(印 SURVIVED 並回 1)本來就會過。
  - `--json` 模式下橫幅原本就寫 stderr、rc 不變。我沒有另寫 `--json` 的 choice-kill 測試,這部分只讀碼、沒實跑。
- `_kill_merge_need`:
  - 把 `known` 一律改用單價,`-k choice_kill_merge_need` 8 支紅。
  - 把量基準收手時的基準快照改成即時的 `c.baselines`,`t_choice_kill_merge_need_message_missing` 紅。
  - 把時限提示的缺支數改成 `len(uniq)`,2 支紅。
  - 說明:`_choice_merge_base_cap` 實際是 `min(max(total*2, floor), remaining)`,與 docstring 的「耗時總和 × 2、夾在下限與剩下時限之間」一致,兩者確為不同算法。
  - `_kill_merge_ready` 的指令鍵用 `sorted(set(methods))`,`_kill_merge_base` 的鍵用 `dict.fromkeys(methods)`,集合相同,鍵可對上。
  - 唯一的 `_kill_merge_ready` 呼叫端是 `scripts/lumos:30336`,所有構造 `SimpleNamespace` 的測試都補了 `baselines`。
- 測試改名:
  - 計劃、`guard-kill.md`、`棧別提問表態閘.md` 的 `[test:]` 全指到存在的測試名(`t_choice_kill_merge_need_counts_uncached`、`t_choice_kill_merge_need_message_missing`、`t_blind_judge_steps_use_missing`、`t_choice_kill_no_recipe_survived_banner`)。
  - 舊名 `t_kill_merge_need_*`、`t_bj_steps_use_missing` 在 docs、skills、scripts 都沒有殘留(只在 governance 卷證裡)。
  - `test_lumos.py:106851` 的 `_retro_redirect` 正則只比對 `loop retro`,新字串不會被誤判。
- 未驗:整個 `choice_kill` 全套與兩份 skill 文件以外的其他消費者,沒有跑全套(依專案規定留給推送前的閘)。

## 三問

1. 原問題的修復效果:時限門與提示數字、橫幅抑制、`--missing` 其餘份提示、檔名各自分開這四塊,都有上述改壞後會紅的測試證據。`--disagreements` 模式與 `--branch` 帶入沒有。
2. 修補處的相鄰呼叫路徑:缺仲裁分支(`scripts/lumos:77607`)沒有跟上同一套修法,見發現 2。
3. 同一案例修前修後:修前版 `_kt_bj_howto` 與 `77607` 都是固定 `/tmp/bj.json` 或 `/tmp/bj-arb.json`。修後 `_kt_bj_howto` 改成各份各自的檔,`77607` 維持原樣。

最嚴重 severity:major;blocking 共 2 條
