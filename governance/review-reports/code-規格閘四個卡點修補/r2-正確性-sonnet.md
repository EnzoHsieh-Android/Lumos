severity: major

## C1 重下指令的引號沒有測試守住:拿掉 `_sh_quote` 測試仍全綠
severity: major
blocking: 否
file: `scripts/lumos:36391`(`_cmd_new_code_blocked` 的最後一個 print;`scripts/test_lumos.py` 的 `t_sgfix_new_code_missing_teaches_order` 在 ⑤ 到 ⑤e 之間)

失敗場景:
1. 把 `" ".join(_sh_quote(str(x)) for x in redo)` 改成 `" ".join(str(x) for x in redo)`。
2. 輸入 `lumos new system 'S B' --code src/a.py --code app/n.kt --responsibility '負責 這一塊 的規則'`。
3. 輸出的重下指令變成 `lumos new system S B --code=src/a.py --responsibility=負責 這一塊 的規則`。
4. 照貼會被 shell 切成多個詞。節點名成了 `S`,`B` 成了多餘的位置參數,責任範圍只剩「負責」。這違反計劃 S1 的「重下指令照貼就跑得起來」。
5. 這個改壞下,`-k sgfix_new_code` 的 16 條檢查全過(`16 passed, 0 failed`)。原因是測試只用 `X`、`Z`、`V` 這類無空白的節點名、`src/a.py` 這類路徑,以及 `_SGFIX_RESP`,而 `_SGFIX_RESP` 與 `"-" + _SGFIX_RESP` 都沒有空白,所以 `shlex.split` 不引號也切得出同一組 token。
6. 責任範圍真實使用時常含空白、引號或換行,例如我手跑的 `含"引號" $HOME `x`` 加換行。`_sh_quote` 是這條合約唯一的守衛,沒有測試保護。

歸因:有證據的原有漏查,不是修補回歸。r1 修補才加入 `_sh_quote`(修前版本沒有 `_cmd_new_code_blocked`),而修補同時加的 ⑤c、⑤e 把 `--旗標=值` 這一半守住了,引號那一半沒守。

兩版證據:
- 修後(未改壞)手跑:輸出 `lumos new system 'S A' --code=src/a.py '--responsibility=含"引號" $HOME `x`` 換行 -x'`,照貼執行會建出節點。但多行責任範圍沒有寫進去,這是 `lumos new` 既有的行為,和重下指令無關。
- 修後(改壞):在 `/tmp/lumos-seat-work/code-規格閘四個卡點修補/正確性-sonnet/m` 的副本改壞後,上面的輸入印出不帶引號的那行,`python3.14 scripts/test_lumos.py -k sgfix_new_code` 結果 `16 passed, 0 failed`。
- 修前:`git show 2431062dd:scripts/lumos` 裡沒有 `_cmd_new_code_blocked`,這個行為修前不存在,所以沒有修前結果可比。

最小重現:改壞後執行 `python3.14 scripts/lumos --vault <vault> new system 'S B' --code src/a.py --code app/n.kt --responsibility '負責 這一塊 的規則'`。
修法方向是在 ⑤b 或 ⑤c 加一組帶空白的節點名和責任範圍,並要求 `shlex.split` 後原樣還原。

引句:「    print("    " + " ".join(_sh_quote(str(x)) for x in redo), file=sys.stderr)」

## 三問

**①修復效果的行為證據**
- claim:new 的 `--code` 多種理由一次講完,重下指令只拿掉找不到的,其餘照留。
  - input:`new system 'S A' --code src/a.py --code '空 白/文 件.py' --code ' app/新 檔.kt ' --code 'app/新 檔.kt' --code src`
  - expected:rc 2、印出三行理由(兩行找不到、一行目錄)、印先規格那句、重下指令保留 `src/a.py`、`空 白/文 件.py` 和 `src`。
  - case_source:r2-behavior-cases.md 的 G1、G2、G3。
  - after:手跑完全符合預期,重複與前後空白的寫法也都被收進 `gone`,沒有殘留。
  - before:修前版本沒有這個函式,只印第一個擋下理由就回傳,未判定細節。
  - 歸因:行為如修補宣稱,有證據。
- claim:重下指令用 `--code=-dash.py` 和 `--responsibility=-x` 能被 argparse 收下。
  - after:`--code` 是 `action="append"`,`--code=-dash.py` 通過;`-k sgfix_new_code` 的 ⑤c、⑤e 通過。

**②相鄰路徑是否仍成立**
- append:`Systems/S A`、`Systems/S A.md`、`S A` 與小寫路徑都印先規格那句;事故節點不印(測試 ④);不存在的節點照舊走「找不到筆記」路徑。
- 事故節點的 `new issue` 不印那句(測試 ⑨)。
- 目錄、絕對路徑、跑出 repo、圖譜資料夾這幾種理由不印那句(測試 ⑥、⑥b、⑦)。
- `new system` 不帶 `--code` 的空節點提醒多一行,帶存在檔案時不印(測試 S3)。
- 規格閘的 `low-after-impl` 事件:`spec-gate` 在 `_KNOWN_GATES` 內,測試 ④ 到 ⑦ 通過。已有相符留痕就提早 return 0,不記事件。弱證據擋下不記。
- 新舊互讀:舊程式讀到 kind 為 `low-after-impl` 的列,從 grep 看只有 `spec-gate-run` 和 `spec-gate` 被特別分流,我沒有發現壞掉的路徑。這一項沒有實跑舊版,**未判定**。
- 節點名開頭是 `-` 時重下指令貼不上(argparse 把它當旗標),但原本的 `new` 也建不出這種節點,不算修補造成,我沒有為它立 finding。

**③新發現在修前修後的結果**
C1 在修前沒有對應行為(函式不存在),只能比修後正常版與修後改壞版,結果如上。

## 固定席判定
- Systems/lumos-cli-read、guard-kill、測試假綠形態、bound-tests-gate、loop-convergence-recording、lumos-cli-lifecycle、design-loop:這份 diff 只動 new 與 append 的擋下訊息與空節點提醒、規格閘補法的文字與一筆治理事件、設計審手冊與範本的文字。它沒碰 search 的篩選、guard-kill 的 rc、`--json` 輸出、re-inject 的 sentinel,也沒碰處置閘第五步的判定,所以不影響這些節點的合約。
  - 測試假綠形態的合約要求「還原翻紅釘要有前置斷言」。新增的 `t_sgfix_low_not_red_stub_value_hint` 有 `★前置★` 斷言,`t_sgfix_impl_template_has_spec_gate_stop` 也有。
- Systems/pitfalls-code-loop 的 ★RISK★(牽連 `scripts/lumos`):改的是 `scripts/lumos`,但沒有動風險分級邏輯,不影響。
- 這次沒有附「新增的殘留」段,殘留問答換號或重問這一項略過。

最嚴重 severity:major;blocking 共 0 條

清理指令(請編排者照整行字面執行):`rm -rf /tmp/lumos-seat-work/code-規格閘四個卡點修補/正確性-sonnet`
