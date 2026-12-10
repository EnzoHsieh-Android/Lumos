# r1 收貨紀錄(code-CSharp測試屬性共用清單)

分級 standard(`pitfalls --diff` 判;沒命中風險型樣),派一位審查員(正確性)加一席架構對齊,兩席全新、全部 sonnet;外家未派,結論是「只有同一家模型審過」。

## 席位收貨(兩席全部交回後一次寫入)

審材:`r1-snapshot.patch`(sha256 6b91d12d463d03ff4c9603f74df3c6c5cfbc48e000a9b8d6af4af96e71b86427,789 行),範圍 `7b82c331d..b7ad4689f`(只含程式那個提交;分支上另有三份計劃的設計審文件提交,不在本輪審材)。

圖譜鏡頭:自動鏡頭算整個分支範圍(`ed6994847..b7ad4689f`,含約 13.5 萬行設計卷證)兩次都要 63 秒以上,超過派工掛鉤 45 秒時限,快取也沒接上;改由編排者手動附 `lumos impact --diff 7b82c331d..HEAD` 原文,並指定 8 篇必答固定席(bound-tests-gate、guard-kill、測試假綠形態、規格閘、test-profile-multiplatform、check-t-sentinel、lumos-cli-read、pitfalls-code-loop)。兩席都逐篇作答,判不影響並附理由。

機械查:`lint-new` rc0、狀態 clean(派審前先修掉 8 處註解長破折號);表態 0 題(沒有適用的棧別題)。

收貨四道:
- report-normalize:兩份都已是正規化格式。
- quote-check:兩份全數錨定。
- refcheck:正確性 ok 2、missing 0;架構對齊 ok 23、missing 0。
- seat-check:派工單沒列材料清單,vacuous 豁免(只觀測)。

臨時目錄:兩席交齊後確認迴圈臨時目錄是空的、`lsof +D` 沒有程序開著,用字面路徑刪掉 `/tmp/lumos-seat-work/code-CSharp測試屬性共用清單`。

編號:C=正確性,A=架構對齊;數字照各席報告的條目序號。

## 判讀

- C1(minor):專案自設 `test.method_regex` 被採用後,`attr_hint` 沒跟著換,推送閘偽證據訊息仍列內建屬性清單(含 `[Test]`、`[TestCase]`),跟這個專案實際認得的不符。編排者重現:在 `t_bound_tests_cs_custom_regex_keeps_strings` 加⑤(自設正則只認 `[MyTest]`,檔裡 `[Test] public void NuCase()`),修前紅(訊息含 `[TestCase]`),HIT。判定與擋放行沒變,只是說明誤導。
- A1(minor):測試輔助函式 `_cs3_repo`/`_cs3_discover`/`_cs3_rm` 另起一組,沒擴充鄰居 `_fs_discover`。觀察成立;差異有理由(要讀設定覆蓋、照位元組寫檔、用完刪暫存,`_fs_discover` 三樣都沒有),改它會動既有呼叫端;判準:寫明不擴充的理由即可。
- 架構對齊席另附兩點 ⚠ 交編排者、不編號:建構函式以 `_pattern` 結尾回傳字串(鄰居兩種都有,專案無先例,不改);推送閘多印的 `attr_hint` 沒過 `_kill_esc`(內建常數或自設正則被採用時的固定字樣,設定檔改不到內容,不改)。另提鄰居 `t_comment_strip_big_string_memory` 註解「tracemalloc 看不到正規式引擎的狀態堆疊」在 3.14 不成立——不在本次 diff 內,不處理。

## 先查世界

本輪沒有 major,沒有連兩輪出現的組;repo 內查證,沒有對外查。

## 處置

兩條 minor 全折:
- C1:`_apply_test_overrides` 在自設正則被採用時把 `attr_hint` 改成指向自設正則(所有平台;推送閘偽證據訊息與 doctor Check T 都讀它);測試⑤守著。寫回 `Systems/test-profile-multiplatform`。
- A1:`_cs3_repo` 說明補不擴充 `_fs_discover` 的理由(只動說明文字)。

改了 `scripts/test_lumos.py`,錨點已重簽(編排者依使用者「無人值守，你代簽」授權代簽(2026-12-07),待使用者複核)。折入有程式改動,照規定派 r2 全新席審修正差異。
