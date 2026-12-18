severity: minor

沒有附加段(派工詞沒有 lumos 自動附加的圖譜節點段)。鎖檔 `…22e7.json.warming` 在 `~/.cache/lumos/dispatch-lens/` 不存在,沒有東西可刪。

## F1 出口移到名單前面只在 4000 字上限成立,使用者實際看到的「擋下:」那行 2000 字上限照樣把它截掉
severity: minor
blocking: 否 判準:使用者看不到那一句,但「接下來」段另印同一句出口,不會做出錯的行為。

- **位置**:`_e2e_gate_uncovered_block` 的 `parts.append(f"其中這幾支的檔名或路徑設定不收…")`,以及測試 `t_e2e_gate_say_build_files` 的「S4 路徑很長」那條斷言。
- **問題**:修補只考慮 `_e2e_gate_out` 對 `reason` 的 4000 字截斷(`_out_clean` 預設值)。但 `_cl_say_e2e_block` 印出來時又呼叫 `_say_block`,那裡上限是 2000(`_out_clean(msg, 2000)`)。
- **為什麼出口還是被截**:「出口」是第二段,排在第一段的 `bfiles` 名單(最多 10 支完整路徑)後面。名單本身就超過 2000 字,出口排在它前面也沒用。
- **重現**:在 `a902ab61f` 的複本裡,用 `scripts/lumos` 載入後呼叫 `m._e2e_gate_uncovered_block({}, 10 支 "very-long-folder-name-00/…/very-long-folder-name-11/f{i}[1].gradle", "c0ffee")`,再把結果交給 `m._cl_say_e2e_block`。實際輸出:
  - `reason len 4001`,出口句在 reason 裡(`True`)。
  - 印出的「擋下:」那行長 2004 字。出口句在那行裡是 `False`,「寫不進去」那一段也是 `False`。
  - 出口句在「接下來」段裡是 `True`。
  - 那行結尾是 `…very-long-folder-name…`。
- **測試缺口**:該斷言只驗 `d["reason"]`(4000 字那層),沒驗 `say`(使用者看到的 2000 字那層)。這個斷言保證不了「截到的是名單、不是出口」這個目的。
- **截斷點**:Python 字串按字元切,沒有斷在多位元組字中間。ESC 在截斷前已被換成空格,沒有切到跳脫序列。只有 ZWJ 表情符號可能被切開,純外觀問題。
- **世界對照**:
  - file: `https://clig.dev/` 寫「Put the most important information at the end of the output.」,另建議長輸出另存檔案或用 pager。
  - 這和「出口放最前」的做法方向相反,但兩種放法都救不了「前面有一段不受控的長名單」。
  - 較穩的做法是把名單超長時的完整清單放到結果欄位(已有 `unlistable_build_files`),印出的句子把出口放在所有名單之前。或者名單按總長截,不只按支數(`E2E_UNCOVERED_SHOW`=10)。

引句:「其中這幾支的檔名或路徑設定不收(或收了也比不到)、兩張清單都寫不進去」
引句:「deep = "/".join(f"very-long-folder-name-{i:02d}" for i in range(12))」

## 項目(2):測試替身
- **還原**:`patch.object(m, "_e2e_gate_block", lambda …)` 用 `with` 包住。
  - file: `https://docs.python.org/3/library/unittest.mock.html` 寫「They automatically handle the unpatching for you, even if exceptions are raised.」
  - 這比舊版手動 `try/finally` 多一層保證。我沒找到替身沒還原的路徑。
- **「where to patch」原則**:該文件寫「you patch where an object is looked up」。`_e2e_gate_uncovered_block` 在同一模組裡用全域名稱找 `_e2e_gate_block`,所以 `patch.object(m, …)` 打的位置正確。
- **替身的資料**:`a`、`a-b`、`zz` 的排序和例檔順序確實相反,能分辨照模組名排與照例檔排。
- **走真實判定的提交斷言**:`heads` 在 `run` 裡取自真實 `rev-parse HEAD`,和 `d.get("commit")` 比對,長度也驗 40。這條走的是真實路徑。我沒試出它走不到真實路徑的輸入,所以不算發現。

引句:「with patch.object(m, "_e2e_gate_block", lambda reason, **kw: got.update(reason=reason, **kw)):」

## 給編排者的觀察
- 那條 clig 的「重要資訊放最後」跟這次「出口放前面」的取捨,是設計取向差異,不構成缺陷。
- `_e2e_shown` 的說明寫「點名的路徑…不能截」。實際上單一路徑超過 4000 字仍會被 `_out_clean` 截斷。路徑深度有上限,要造到這麼長我沒驗,所以不列為發現。

臨時目錄 `/tmp/lumos-seat-work/code-影響全部的建置檔改了要講/世界-sonnet` 已刪。

最嚴重等級 minor,blocking 共 0 條。
