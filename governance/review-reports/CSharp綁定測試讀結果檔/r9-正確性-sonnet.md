severity: minor

### `not-executed` 補的那句「泛型類別或參數化夾具不適用,改綁只有方法名」教的修法是繞圈子,預期值表新增的那一列跑出來會自相矛盾
severity: minor
blocking: 否,不影響判綠或判紅,只是給人的修法無效,而且同一則說明裡兩句修法互相打架。
引句:「沒證據、原因碼 `not-executed`;說明含「泛型類別或參數化夾具不適用,改綁只有方法名」」
file: `scripts/lumos:29784`(`_choice_cs_no_result` 的命中判斷;綁定名只有方法名時用 `name == bound` 比,所以 `Foo<Int32>` 與 `Foo<String>` 都命中)
file: `scripts/lumos:29790`(有跑到也有被跳過時,走「分不出」那句,修法固定寫「改綁 `類別.方法`」)

我照現行程式跑了預期值表新增的第二列(`ns.Foo<Int32>` 的 `G` Passed、`ns.Foo<String>` 的 `G` NotExecuted、只綁 `G`)。結果有三點:

- **原因碼走得到。** 兩個類別名字串不同,所以算成 2 個類別。Passed 加 NotExecuted 使 `all()` 為假,`k=1 < 2`,走「分不出綁定的測試有沒有被執行」那句。判定表第 7 列也寫了這型用同一句,所以原因碼 `not-executed` 沒錯。
- **說明裡有兩條修法互相矛盾。** 程式寫死的修法是「改綁 `類別.方法`」,計劃在 `not-executed` 後面又補「改綁只有方法名」。這一列的綁定名本來就只有 `G`。新補的修法是叫人改成他已經在用的寫法。
- **叫人改綁 `類別.方法` 也沒用。** 泛型類別名帶括號,綁 `Foo.G` 會落 `no-match`。這一列沒有一種寫法能指到其中一個實例,真正的出口只有 `--skip --note`。

這句補充另外有個死角。計劃自己說泛型類別或參數化夾具綁了類別段會落 `no-match`,不會落 `not-executed`。能走到 `not-executed` 的只有「綁定名只有方法名」的情況,那時這句修法一定已經照做過。

- **建議收斂方式:** 這句補充只留在 `no-match` 那一格,`not-executed` 那一格拿掉,或改成「同名的泛型實例分不出時只能 `--skip --note`」。
- **S11 新列的期望字樣:** 若要保留,就把期望說明含的那句也一併改掉。

### 總結

共 1 條 minor,沒有 major。

我實際做了這幾件事:

- **讀資料:**
  - 讀完差異全文。
  - 讀了快照裡判定表第 1 至 8 列與 `no-match`、`not-executed` 兩格的說明。
  - 讀了 `_choice_cs_no_result`、`_choice_cs_bound_hit`、`_choice_cs_seen`。
- **逐列對照:** 把 S11 六列依現行函式逐列走了一遍,走的是讀碼加手算,沒有真的造結果檔跑腳本。
  - `Param(1)`、`Param(2)` 綁 `Param`:沒有命中,落 `no-match`。
  - `Foo<Int32>` 綁 `Foo.G`:沒有命中,落 `no-match`。
  - `Fx(1)` 綁 `Fx.F`:沒有命中,落 `no-match`。
  - `Plain` 與 `Param(1)` 並存、綁 `Plain`:命中,綠。
  - 只綁 `G`、類別是 `Foo<Int32>`:命中,綠。
  - `Foo<Int32>` 的 `G` Passed、`Foo<String>` 的 `G` NotExecuted:原因碼對,說明有上面那個問題。
- **其他條款:** 差異裡其他條款互相對得上。
  - 「括號在沒被比到的外層段」例子:`ns.Outer<Int32>+Inner` 綁 `Inner.G`,用 `.` 與 `+` 切段後尾段等於 `Inner`,比得中。
  - 〈實務隱患〉r8 c5 的天花板(類別 A 的 `Param(1)` Failed、類別 B 的 `Param` Passed,只綁 `Param`):只命中 B 那筆,判綠。
  - 結束碼被吞時只有 `Param(1)` Failed:沒有命中,落 `no-match`。
  - 範圍 1、S10、S11、判定表說明這四處,固定句的措辭與位置(排在「核對綁定名」之後、「結果檔不完整」之前)一致。

沒驗到的部分:

- 沒用真的 NUnit 結果檔跑過新判定表函式。計劃的判定表函式還沒實作,我只用現行的 `_choice_cs_*` 兩支函式當基礎推演。
- 沒驗 200 字截斷後這句固定句還看不看得到。差異自己已承認可能被截。

我已把自己那層暫存目錄刪掉(`rm -rf /tmp/lumos-seat-work/CSharp綁定測試讀結果檔/正確性-sonnet`),審材與工作樹沒動。
