severity: minor

## F1:`suite_split.py` 的第三份「先寫暫存檔再餵」沒跟著同一套防漂移做法,寫下的理由也不準

severity: minor
blocking: no
引句:「這支不匯入主程式,所以自己寫一份」
依據: file: `scripts/suite_split.py:171`

- **理由不準**:`suite_split.py` 其實會匯入主程式。`_part_rels`(第 171–179 行)用延後匯入載入 `scripts/lumos`,註解寫明「用主程式那份收檔規則,不另寫一份」。`cloud_run.py`、`push_queue.py`、`ci_all_green.py` 也是這樣共用。
- **自寫一份可能仍有道理**(⚠ 交編排者):`carry` 在合併途中跑,那時 `scripts/lumos` 可能還有衝突、讀不進來(第 175–178 行有處理這種情況)。`_git` 若依賴主程式,寫暫存區那段也會跟著失敗。這是我推的,差異裡沒這樣寫;筆記應改寫成真正的理由。
- **防漂移不對齊**:
  - 主程式的 `_run_fed` 和鉤子的 `run_fed` 有行為比對測試(`t_git_fed_input_same_result`,兩份拿同一批樣本跑)。這和專案既有的 `t_dispatch_lens_hook_name_show_matches_lumos` 是同一種做法。
  - 第三份內嵌在 `_git` 裡,寫法也不同:沒資料時照樣開暫存檔,再傳 `stdin=None`。
  - 它不在那支比對測試裡,也不在逾時測試的五個入口裡,只被「不准直接用 `input=`」的原始碼掃描看著。
- **建議**:把這份納入行為比對與逾時測試,並改正那句筆記。

## 三問

**1. 分層與依賴方向:對齊。**
- 主程式和鉤子不能互相匯入,所以各有一份。
- 鉤子那份放在 `_hookshared.py`(第 171 行起)。缺了它只會讓功能退化,符合該檔開頭寫的收納條件,不屬於要逐字複本的安全邏輯。
- `impact-hook.py` 第 1038–1045 行的延後匯入,寫法同該檔匯入 `_hookevent` 的做法(第 860–861 行)。
- `check-graph-sync.py` 併進原有的 `_hookshared` 匯入清單。
- 沒有跨層直呼。

**2. 命名與錯誤處理:對齊。**
- `_run_fed` 與 `run_fed` 的底線有無,跟各自檔案的慣例一致。
- `impact-hook.py` 把匯入失敗轉成 `OSError`,沿用原本「叫不起來就放行」那條路。
- 「沒查成」的講法、`cmd_decision_amend` 丟 `ValueError`,都跟鄰近程式一致。

**3. 第二種做法:技法只有一種,沒有引入第二套。** 三處都是先寫暫存檔再接給子程序。主程式與鉤子兩份加行為比對,是既有慣例。不一致只有 F1。

## 表態 `py-eventloop`(沿用既有)四欄查核

| 欄位 | 查核結果 |
|---|---|
| existing `scripts/suite_split.py:253` | 真。該行是 `_merge3` 裡同步的 `subprocess.run(["git", "merge-file", …])` |
| hazard | 「主執行緒直接開子程序並等它結束」為真。「放進事件迴圈會卡住」是假設句,`suite_split.py` 沒有 asyncio,在這份差異裡不會發生;`reason` 欄已照實寫「沒有事件迴圈」 |
| suggestion | 技術上做得到,但對這支命令列工具沒有用處 |
| chosen=existing | 與差異一致,`_git` 仍是同步 `subprocess.run`(第 165 行),沒有新增呼叫點 |

四欄沒有查到假的,不另開發現。

不對齊共 1 條,其中 major 0 條。

我只讀了檔案,沒有執行任何測試,也沒有建臨時目錄。
