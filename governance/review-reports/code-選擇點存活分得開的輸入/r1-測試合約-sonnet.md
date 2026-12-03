severity: major

(`.warming` 鎖檔不存在,沒動它,照派工詞審查。實驗都在臨時目錄的 `git archive 966aaaf72` 副本上做,沒碰 repo,收尾已跑指定刪除指令。)

## T1 感染觀測式的語意沒有任何機械測試,翻掉判斷照綠
severity: major
blocking: 是
file: `scripts/lumos:30344-30357`(`_choice_infect_expr`);測試端 `scripts/test_lumos.py` 的 `_CkiFake`、beh.json `__infect__`
具體失敗場景:S10 整列(原版例外照丟、`!=` 比較語意、壞版先算、只有一版丟例外算 D)是觀測功能的核心判準,但只掛 `[manual:]`。所有 `t_choice_infect_*` 與 e2e 都用假 JVM。`_CkiFake` 和 `__infect__` 只用正規式從觀測式文字抽出編號與 node_old 的 `a<k>`,觀測檔內容全由 cfg 或 beh.json 事先指定。所以產生函式的邏輯怎麼改,測試都看不出來。計劃〈天花板〉8 也承認 S10 沒有機械驗證。
重現:把 `else if (__lumosO != __lumosM)` 改成 `else if (__lumosO == __lumosM)`,也就是 `same` 與 `infected` 全部顛倒。
```
python3.14 scripts/test_lumos.py -k choice_infect
→ 110 passed, 0 failed
```
建議改法:補一支字串層級的合約測試,直接斷言 `_choice_infect_expr` 的輸出。至少要含 R 先於壞版求值、`(node_new)` 在 `(node_old)` 之前、`!=` 比較、`!==` 哨兵判斷、`putIfAbsent` 去重、原版 catch 內 `throw __lumosE`、`$` 在路徑字面值中被跳脫。這和 `kotlinc` 無關,本機就能跑。
引句:「if (__lumosM === __lumosT) {w('D')} else if (__lumosO != __lumosM) {w('D')}; __lumosO }}")」

## T2 觀測過期的 `new_sha` 比對沒有測試
severity: major
blocking: 是
file: `scripts/lumos:80468-80480`(`_choice_infect_line`)
具體失敗場景:計劃範圍 3 與 WHY 都寫「`new_sha` 要等於現在的壞法、`tests_sha` 要等於現在算的值才印,對不上印觀測過期」。換了候選壞法後,舊觀測會被當事實印出來,例如 `same` 附在另一個壞法上,放行的人會被誤導。預期值表 S7 只列 `tests_sha` 變舊那一列。`t_choice_infect_hint_lines` 的 `_cki_append` 預設把 `new_sha` 取成帳上目前的值,永遠相等,所以這條比對從沒被測過。
重現:把 `elif ev.get("new_sha") != new_sha or tests_sha is None or ev.get("tests_sha") != tests_sha:` 改成 `elif tests_sha is None or ev.get("tests_sha") != tests_sha:`。
```
python3.14 scripts/test_lumos.py -k t_choice_infect_hint_lines
→ 21 passed, 0 failed
```
建議改法:S7 加一列「事件 `new_sha` 與現在的壞法不同、`tests_sha` 相同」,預期印觀測過期,測試用 `_cki_append(..., new_sha="0"*16)` 就能造出來。
引句:「它的 new_sha 要等於現在的壞法、tests_sha 要等於現在用 `_choice_tests_sha(guard["tests"], blobs)` 算的值才當事實」

## T3 建議邊界值的 N-1 候選沒有案例
severity: minor
blocking: 否
file: `scripts/lumos:80440-80450`(`_choice_boundary_hint`)
具體失敗場景:〈用詞〉建議邊界值與程式註解都寫「依序代入 N、N+1、N-1」。`count < 5` 壞成 `false` 時,N 與 N+1 兩版都得 false,只有 N-1 分得開,正確輸出是「建議輸入:count = 4」。S2 的案例全在 N 或 N+1 就分開,沒人走到 N-1 這條。S2 預期值表也沒有這一列。
重現:把 `for v in (n, n + 1, n - 1):` 改成 `for v in (n, n + 1):`。
```
python3.14 scripts/test_lumos.py -k t_choice_kill_hint_line
→ 22 passed, 0 failed
```
未改壞時,直接呼叫 `_choice_boundary_hint`,`count < 5` 壞成 `false` 輸出 `建議輸入:count = 4`。
建議改法:S2 與測試補 `count < 5` 壞成 `false` 一列,預期 `count = 4`。
引句:「另一邊依序代入 `N`、`N+1`、`N-1`(超出那個型別範圍的跳過)」

## T4 可觀測資格 ⑤ 與「節點不是運算式」缺案例
severity: minor
blocking: 否
file: `scripts/lumos:30342`(`_CHOICE_INFECT_EXIT_RE`)、`scripts/lumos:30387`(`_choice_infect_elig`)
具體失敗場景:
- 計劃 ⑤ 寫 C-32 右邊是 `return`、`break`、`continue` 都不收,測試只造了 `return`。
- 〈用詞〉可觀測的存活 ③「編輯落在節點外,記節點不是運算式」整條沒有案例。連 C-33 的案例都先被「不在可觀測的錨點」擋掉,走不到這一支。

重現 A:把正規式改成 `r"(?:return)(?![\w])"`,跑 `-k t_choice_infect_eligible` 得 19 passed、0 failed。
重現 B:把 `return "節點不是運算式"` 改成 `pass`,跑 `-k choice_infect_eligible` 得 19 passed、0 failed。
建議改法:加 `x ?: break` 與 `x ?: continue` 兩個案例。另外手造一個 `node_s`、`node_e` 對不上 `identity.old` 的壞法 dict,斷言它回「節點不是運算式」。
引句:「return "節點不是運算式"」

## 既有測試的調整:沒有弄鬆原本守住的東西
- `_ck_env` 預設加 `LUMOS_SKIP_CHOICE_INFECT=1`,測試可用 `""` 拿掉,S8、S9、S11、S14 都這樣做,確實驗到「預設開」。
- `t_choice_kill_merge_rollback_lines` 改成 `ln.startswith("  " + _CHOICE_MAIN)`:原斷言的「兩行都印存活(合併快篩判)」仍成立,改動有 PITFALL 對應。
- `_cks_after` 改成可略過任意個三種行,輕微放寬:三種行之間的順序不再由它把關。順序已由 S2 的 `kinds == [為什麼, 怎麼殺掉它, 範圍項]` 與 S7 的 `index` 比較另外守住。

## 條款與預期值表對照
- S1、S3、S4、S5、S6、S8、S9、S11 到 S16 都找得到對應的斷言,預期值表各列大致都被斷言到。
- S7 缺 T2 那一列。
- S10 是 `[manual:]`,見 T1。

## 合約與圖譜一致性
- guard-kill、規格閘、kotlin規則包新寫的 WHY、PITFALL 跟程式一致:類別清單、600/60/6 的常數、`--no-infect` 與環境變數、`source=choice-kill` 不寫殺傷力帳、材料不帶補法,都對得上。
- 格式符合根 CLAUDE.md 前綴表:WHY 有 `[出處][因]`,PITFALL 有 `[出處][根因][test]`。
- 唯一弱點:guard-kill 第 4 條 WHY 是純重構(拆函式),綁的 `t_choice_infect_compile_drop` 只間接覆蓋,不構成缺陷。
- 手冊 `06-代碼審與推送.md` 的新增文字跟實作一致。

## 圖譜鏡頭(LUMOS-IMPACT 範圍 4797d02..966aaaf)
- 這次沒有附固定席節點,也沒有「新增的殘留」段,所以沒有逐條必答項。
- `docs/.governance-log.jsonl` 是本席派工前就有的工作目錄改動,與本包無關。

最嚴重 severity:major;blocking 共 2 條
