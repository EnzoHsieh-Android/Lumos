severity: major

## F1 推送掛鉤把 git status 的警告當成「簽章檔沒提交」,乾淨的 repo 被擋

severity: major
blocking: 是
依據: repro: `git -C <乾淨 repo> config core.fsyncObjectFiles true && git -C <乾淨 repo> status --porcelain --untracked-files=all -- governance/anchor-baseline.json 2>&1`

```
git version 2.54.0 (Apple Git-157)
rc=0 [warning: core.fsyncObjectFiles is deprecated; use core.fsync instead]

用測試的 _ppc_repo 建 repo(簽章全部已提交),設好上面那個設定後跑真掛鉤:
clean rc 0                                  (設定前)
porcelain: ''                               (設定後,工作目錄仍乾淨)
new rc 1 blocked-unsaved: True              (646ff807 的 pre-push)
old rc 0 blocked-unsaved: False             (3f5c3539 的 pre-push)
```

引句:「if ! _BASELINE_DIRTY="$(git -C "$REPO_ROOT" status --porcelain --untracked-files=all -- $_BASELINE 2>&1)"; then」

位置是 `scripts/hooks/pre-push:502`。

- 修補前寫的是 `2>/dev/null | head -1`。修補後成功時也把 stderr 併進 `_BASELINE_DIRTY`,離開碼 0 但只要有任何警告,變數就不是空的。
- 走到的結果是印「擋下:簽名檔改過了但沒提交」。照它印的 `git add … && git commit` 做,沒有東西可提交,每次推送都被擋。
- 觸發來源不只上面那一個。簽章資料夾下有讀不到的子目錄時,同樣是 rc=0 加 `warning: could not open directory … Permission denied`(實跑確認)。
- 這支掛鉤會裝進消費專案,那裡的單檔清單模式也走這一行。
- 改法:只在失敗時取 stderr,例如把 stderr 導到暫存檔,或失敗後再跑一次取訊息。
- 歸因:有證據的修復回歸。同一個案例修前 rc0、修後 rc1,輸出如上。
- 新測試 `t_tsplit_prepush_unsaved_signature` 在修後是 5 passed,它只注入「失敗」的情形,沒有「成功但有警告」的案例。

## F2 git status 失敗時,同一道閘先記擋下、又記通過

severity: minor
blocking: 否
依據: file: `scripts/hooks/pre-push:520`

引句:「pp_record_block anchor-baseline "" "查不出簽名檔有沒有提交,git status 失敗"」

- 失敗分支記完擋下後把 `_BASELINE_DIRTY` 清空。
- 接著走到 `elif [[ -f …anchor-baseline.json ]]`,呼叫 `pp_record_gate anchor-baseline "" passed "簽名檔跟提交的一樣"`。
- 推送仍然會擋,因為 `_PP_BLOCKED=1`。但彙總檔裡同一道閘同時有擋下與通過兩行,而「簽名檔跟提交的一樣」是沒查到的事。
- 歸因:修補引入的新分支。依讀程式判定,沒有另外實跑看彙總輸出。

## F3 已登記的掛鉤只是缺簽章,驗簽卻說它沒登記、叫人寫進 ANCHOR_FILES

severity: minor
blocking: 否
依據: repro: `刪掉 governance/anchors/scripts/hooks/pre-push.json 後跑 lumos anchor verify(用 _ts_repo 建的臨時 repo)`

```
✗ anchor verify 失敗——驗證器(測試/檢查腳本)跟核可過的簽章對不上:
  沒簽過的檔:scripts/hooks/pre-push
  scripts/hooks 底下多了 1 支沒登記的檔:scripts/hooks/pre-push
  掛鉤是自己加的 → 先寫進 scripts/lumos 的 ANCHOR_FILES 再核可
  簽章不見了:scripts/hooks/pre-push(以前簽過,刪檔也要核可)
```

引句:「msgs += more + extra + (["掛鉤是自己加的 → 先寫進 scripts/lumos 的 ANCHOR_FILES 再核可"] if extra else [])」

位置是 `scripts/lumos:48018`。

- 傳給 `_anchor_hook_roster` 的「已登記」集合是 `live`(有簽章指紋的檔),不是 `ANCHOR_FILES`。
- 缺簽章或簽章留著衝突標記的掛鉤,本來就在 `ANCHOR_FILES` 裡,仍被報成「沒登記」,指示也做不了。
- 離開碼與是否擋下正確,只有訊息誤導。
- 改法:名單集合併上 `_anchor_scope` 裡的掛鉤。
- 歸因:修補引入的訊息。修前沒有這道名單檢查(讀 r2-repair.patch),修前版本沒有實跑。

## F4 carry 用逐行比對找入口測試,字串裡的假定義讓它拒絕搬移

severity: minor
blocking: 否
依據: repro: `分支在入口的共用輔助函式 mkvault 裡加一段三引號字串(行首為 def t_fixture():),合併主線後跑 carry,再跑 carry --new-file mine`

```
B  (1, '✗ 測試 t_fixture 會落在入口,入口不放測試;重跑 carry 加 --new-file <主題>,…')
B2 (1, '✗ 測試 t_fixture 會落在入口,入口不放測試;重跑 carry 加 --new-file <主題>,…')
```

引句:「names = lambda t: set(re.findall(r"(?m)^def (t_\w+)", t))      # noqa: E731」

位置是 `scripts/suite_split.py:274`。

- 字串裡的行被當成測試。
- `--new-file` 只搬新加的單位,改過的既有輔助函式搬不走,所以照提示做仍被擋,`carry` 這條路走不通,只能手接。
- 同一輪修補剛把 `_ts_module_names` 與 `merge_replay.owners` 從逐行比對改成語法樹,這裡又寫了一份逐行比對。改用 `test_names(units(...))` 即可。
- 觸發要在入口輔助函式的字串裡有行首的 `def t_`,少見。
- 歸因:修補新增的檢查。修前版本沒有 `_entry_strays`(讀 patch),修前沒有實跑。

## 三問

1. **原問題的修復效果有何行為證據**
   - 在修後版本(`git clone --shared`)各跑一支:
     - `t_tsplit_prepush_unsaved_signature`:5 passed。
     - `t_tsplit_carry_writes_checked`:8 passed。
     - `t_tsplit_tamper_each_blocked`:35 passed。
   - 這三支沒有拿到修前版本上跑,所以「這些案例修前會紅」未判定。
   - `r1-fix.json` 其餘案例沒有跑。
2. **正常、錯誤與相鄰路徑是否仍成立**
   - 推送掛鉤的正常路徑在 stderr 有警告時不成立(F1)。沒有警告時 rc0(探針的 clean rc 0)。
   - 其餘部分:
     - `_write_all` 的還原、`_anchor_write_sig` 的越界檢查、`_anchor_is_split` 多認分檔資料夾、`merge_replay` 改用語法樹,讀碼沒有再找到可重現的錯。
     - `_write_all` 在 `update-index` 那一步失敗時的還原沒有案例,未驗。
3. **新發現的同一案例修前、修後結果**
   - F1:修前 rc0,修後 rc1,已實跑。
   - F2、F3、F4:修前沒有對應的程式分支,沒有實跑修前版本。

沒有跑全套,所以不下整體無回歸的結論。py 五題的表態(eventloop、parallel、external、memory、hotpath)在這次修補差異裡沒有找到可反駁的地方。

## 固定席

- **code-loop 守衛 main-direct 盲區**:不影響。修補只動簽章檔那段,沒碰 code-loop 的範圍計算。F1 是另一道閘。
- **anchor-integrity**:分檔資料夾強制走一檔一份、掛鉤名單檢查、寫檔越界檢查,都是收緊。訊息誤導見 F3。節點新增的兩條 PITFALL 與程式一致。
- **lumos-cli-lifecycle**:不影響。修補沒有碰 re-inject,哨兵外內容保留那條合約不受影響。推送掛鉤會裝進消費專案,F1 因此波及消費端。
- **測試執行器**:`_keys_suite_select` 改用主程式的收檔規則,沒有分檔時回空清單,行為不變。
- **bound-tests-gate**:不影響。修補沒有改 code-loop check 的合約測試執行。
- **guard-kill**:不影響。修補沒有碰 rc 優先序與 `--json` 輸出。
- **lumos-cli-read**:不影響。修補沒有碰 search。
- **pitfalls-code-loop**:不影響。修補沒有改分級;`_sc_judge` 多認分檔前綴,是小改動閘變嚴。
- **只列名的其餘節點**:沒有逐篇讀,未判定。
- **殘留問答**:範圍 `837ae934..646ff807` 對 `governance/residual-index.json` 沒有改動,`docs/.ledger` 的新增行裡 `residual-ask` 是 0 筆。所以沒有換編號、改字重問或第二代理的問題可核對。
- **證據包**:五筆都是棧別表態題,沒有機械命中的位置;資安秘密掃描標為未檢查。

臨時目錄 `/tmp/lumos-seat-work/code-拆測試總檔/通才-sonnet` 已刪除。

最高等級:major(F1)。
