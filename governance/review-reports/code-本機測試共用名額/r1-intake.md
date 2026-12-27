# 第 1 輪收貨

兩席都交回,報告原樣存檔,引句全部對得上。八條全部折入,沒有放行、沒有駁回。

## 重現

| 發現 | 重現 | 怎麼重現 |
|---|---|---|
| 正確性 F1、架構 A2 | HIT | 新測試 `t_slots_broken_queue_never_blocks` 修前 6 條全紅(語法錯、少了函式、丟例外,各配上層領過與沒領過) |
| 正確性 F2 | HIT | 照它說的改壞兩行,修前的測試沒紅;補兩支後改壞會紅(程式本身原本就對) |
| 正確性 F3 | HIT | `t_slots_paused_waiter_steps_aside` 修前紅:前面的被暫停,後面的 30 秒內拿不到空出來的名額 |
| 正確性 F4 | HIT | 讀測試確認倒數從啟動指令前就開始;沒有實際等到假紅 |
| 架構 A1 | HIT | `_load_hook_file` 的說明寫明載入只有一種做法 |
| 架構 A3 | HIT | `_is_toolchain_repo` 已存在 |
| 架構 A4 | HIT | 主程式呼叫時沒給 `load_lumos` |

## 依根因分組與出處清單

- 組一,主程式怎麼載入與呼叫排隊程式(F1、A1、A2、A3、A4):出處只有 `_TestSlot` 一處;執行器那條 `_full_suite_queue` 原本就有接住例外,不改。保留案例:別的專案不領、領到幾張跑幾支(`t_slots_other_projects_untouched`)。
- 組二,名額真的照領到的跑、真的還(F2):出處是 `_run_bound_tests` 與 `_TestSlot.close`。只補測試。
- 組三,被暫停的排隊者(F3):出處是 `_Line._live`,`ahead` 與 `waiting` 都經過它。保留案例:先來後到、硬砍接回原位。
- 組四,測試從啟動就倒數(F4):出處是兩支測試,改成共用 `_slot_run_behind`,看到「在等」才倒數。

修後改壞 7 處(不還名額、不照張數跑、不看多久沒動、不看上層標記、不接例外、不設標記、不扣排隊秒數)全部在斷言上紅。

## 先查世界

- PRIOR-ART:組三。查「排隊者被暫停、心跳過期」;Gerrit 的鎖說明用心跳時間太舊判過期、別人可以接手。採用同一個想法,但只用在先後;名額本身由核心鎖守,所以不需要它的換牌檢查。https://gerrit.googlesource.com/plugins/spanner-refdb/+show/5abeaeaa8106da9e781802a630ec2c94bfe82fa4/src/main/resources/Documentation/locks.md
- 組一、二、四是照本專案既有做法改,沒有新機制,沒另外查。

