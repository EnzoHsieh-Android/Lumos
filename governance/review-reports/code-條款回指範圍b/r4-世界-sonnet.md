severity: clean
**

世界鏡頭三個面向對照下來都沒有「不一致而且會做錯」的情況,所以這份報告沒有列任何發現。我只做了網搜,沒有重跑 repo 的測試。

## ① 變異存活處置:一致,但有兩點限制

- **業界不要求逐一證明等價。** Google〈Practical Mutation Testing at Scale〉承認沒辦法可靠地分「等價」和「可殺」。它用的是篩選:只對審查中改到的程式變異、過濾可能無關的變異、限制每行與每次審查的變異數量。開發者最初把 85% 的回報判成「沒生產力」。這跟 r3 的做法一致:只變異改到的函式,對存活的寫理由,而且 39/40 判成等價。
  - 來源:https://arxiv.org/pdf/2102.11378 、https://research.google/pubs/practical-mutation-testing-at-scale-a-view-from-google/
- **「存活」的紀錄沒有業界格式可比。** 我沒找到 PIT、mutmut、Stryker 這幾個工具的存活處置文件。cargo-mutants `--in-diff` 在 r3-mutation.md 裡有引,我沒另外查證。這部分我不能說一致或不一致。
- **拆函式後沒重跑變異:沒有找到實證說會漏。**
  - 我沒找到文獻要求重構後重跑。
  - 差異變異的設計本來就是每次變更重跑。這等於業界做法反過來支持重跑,但不構成會做錯的證據。
  - 按派工詞(第 10 行),拆分是原行搬移,相關測試全綠。我沒看到具體的行為差異,所以不列發現。
- **一個順帶的觀察:** ICST 2018 那篇指出,等價變異有時是可以順手重構的訊號。r3 有 17 個存活處被當多餘寫法刪掉或改寫,方向一致。

## ② 生效日環境變數驗法:一致,不會誤收

- **Python 3.11 之後 `date.fromisoformat` 收得更寬。** 它收 `20261215` 這種基本格式和 `2026-W50-1` 這種週日期,但不收混用分隔符的寫法。
  - 來源:https://github.com/python/cpython/issues/80010 、https://mail.python.org/pipermail/python-checkins/2022-May/176206.html
- **`_scope_cover_since` 靠兩步擋掉這些寬格式。** 它先解析,再要求 `date.fromisoformat(v).isoformat() == v`。
  - `isoformat()` 只會輸出 `YYYY-MM-DD`,所以 `20261215` 或 `2026-W50-1` 轉回去對不上原字,會被拒。這是我讀程式推出來的,沒實跑。
  - 全形數字也一樣被逐字比對擋掉。
  - 解析失敗(含不存在的月日)走 `except ValueError`。
- **沒有誤收的路徑。** 寬鬆的是解析端,收尾那個逐字比對把格式收回唯一一種。
- **會誤拒的只有 `20261215`、`2026-W50-1` 這類原本合法的 ISO 寫法。** 這是程式註解裡有意的取捨,拒絕時會印提示並退回預設日期,所以使用者看得到,不算做錯。
- **跨版本也穩。** 3.10 以前只收 `YYYY-MM-DD`,本專案又要求 3.14 以上,結果不會因版本而變。

## ③ 免追溯標記的 4 字門檻:一致

- **我沒找到範本。** Doorstop 和 sphinx-needs 都沒有「不適用,附理由」的內建標記。
  - Doorstop 只有 `normative: false`,用來把項目當標題,不是追溯豁免。它的 `reviewed` 欄位是指紋。
  - sphinx-needs 要靠自訂欄位和 constraints 自己拼。
  - Spec Kit analyze 和 Kiro 我沒查到相關文件。
  - 來源:https://doorstop.readthedocs.io/en/latest/reference/item/ 、https://sphinx-needs.readthedocs.io/en/5.1.0/configuration.html
- **只有 NASA 軟體工程手冊提到要求。** 它要求對不可直接追溯的需求「提供理由」,沒有字數門檻,也沒說誰能標。
  - 來源:https://swehb.nasa.gov/x/7QL7
- **`[noclause:理由]` 的方向跟這個要求同向。**
  - 它沿用 `[manual:]` 的規則,要去掉首尾空白後至少 4 字且含實字。
  - 見 r4-A.patch 第 936 行附近(`>=4 字且至少一個實字`)和第 597 行附近(`_scope_noclause_ok`)。
  - 業界既沒有字數基準,也沒有「誰能標」的先例,所以 4 字門檻既不能說對,也不能說錯。
  - 這個 repo 是單人單機,不需要「誰能標」。

最嚴重 severity:clean;blocking 共 0 條

Sources:
- [Practical Mutation Testing at Scale (arXiv)](https://arxiv.org/pdf/2102.11378)
- [Google Research 頁面](https://research.google/pubs/practical-mutation-testing-at-scale-a-view-from-google/)
- [CPython issue 80010](https://github.com/python/cpython/issues/80010)
- [CPython 提交郵件](https://mail.python.org/pipermail/python-checkins/2022-May/176206.html)
- [Doorstop Item Reference](https://doorstop.readthedocs.io/en/latest/reference/item/)
- [sphinx-needs configuration](https://sphinx-needs.readthedocs.io/en/5.1.0/configuration.html)
- [NASA SWEHB Requirements](https://swehb.nasa.gov/x/7QL7)

另外,你要我檢查的鎖檔 `/Users/enzo/.cache/lumos/dispatch-lens/904d33d44d4197f2d583554d3d1492764695dc4aef66ccf6e67296ed7e739707.json.warming` 不存在(`cat` 回報 No such file),所以我沒有刪任何鎖。
