# r1 收貨紀錄

preflight-4: ran

## 前掃(派審前,claude-sonnet-5-6 唯讀)

語意類命中,修改前 → 修改後:

- `_Runpy` 不擺 `sys.argv[0]`、要先放替身 → 做法第 7 步寫明由啟動檔自己做。
- 帶 `-P` 時 `_Runpy` 會刪到標準庫那格 → 啟動檔先放一個給它刪的空格;S12 加 `-P`、`PYTHONSAFEPATH`、`-O`。
- 可信檢查原寫成跟 `_trusted_private_dir` 相同,但那支只查最後一層的擁有者與權限 → 改成比照 `_mkdir_trusted_under_home`(每層都查)。
- `_pick` 遇到檔不見或名字不合格式會丟例外 → 寫明當作沒找到;S6 加「`code` 不見」。
- 舊版掛鉤只看得到新入口的權限,等於變鬆 → 掛鉤同步成功才寫新入口;S13 加一項;殘留情況寫進隱患。

其他:S3 的快取資料夾例外、來源欄對錯句、手冊沒有條款(加 S18)、完成條件沒有收進需求原話(加 Q10、Q11)、「協調者」與「第二段」沒解釋。

## 收貨

六席到齊後才存檔,內容取自逐字稿原文,一字未改;模型都是 claude-sonnet-5-6。引句全部錨得到。沒有重現不到的,也沒有放行的,44 條全部折入。
編號:c 正確性、b 邊界、i 整合、r 資源、k 回滾、a 架構對齊,數字是報告裡的 F 編號。

| 根因 | 發現 | 重現 | 去向 |
|---|---|---|---|
| 壞掉的那份佔住名字,永遠重編 | c2 b1 r1 | HIT,三席各自做出 | 折:換 `code` 檔、不換資料夾;S6 加「再下一次用得到」 |
| 擺環境時出錯不改跑原檔 | c1 r3 k7 | HIT,正確性席附重現;讀 `_Runpy` 確認擺環境與執行同一支 | 折:用追蹤裡有沒有原檔那一層分辨;約定寫死;S9 加兩種 |
| 權限、暫存、開檔順序 | b2 b5 b6 r2 | HIT,邊界席量 umask 與管線 | 折:明給 0600、先看屬性、失敗刪暫存;S6、S7 加案例 |
| 入口怎麼寫、路徑跳脫 | b3 c3 r5 k5 c5 | HIT,邊界席實測引號與換行;其餘讀 `cmd_install` | 折:`ascii()` 寫、`literal_eval` 讀、整個換上去;入口檔自己一個資料夾,搜尋路徑開頭不再是 `~/.local/bin`;S14 加案例 |
| 舊版安裝、解除安裝認不得新入口 | k1 i9 | HIT,回滾席實跑 | 折:`~/.local/bin/lumos` 仍是捷徑,指到入口檔;回退寫明要 `--force` |
| 掛鉤同步成功沒定義 | r4 b8 k2 i5 | HIT,讀 `_sync_global_hooks`,複製失敗是丟例外 | 折:先有捷徑、再同步、沒丟例外才換新入口 |
| `python3` 是舊版就完全沒用到 | i1 b4 k4 | HIT,整合席用 3.9.6 實跑 | 折:記下安裝時的 Python;S15 加案例 |
| 瘦身過的工作區會寫檔、會問 git | i2 c4 | HIT,整合席實跑;讀 `_evidence_gate` 確認 | 折:指到 `review-reports` 的跑原檔;S2、S3 加案例;清單寫明例外 |
| 看有沒有在用的方法、搬家訊息、慢的情況、解除安裝時還在跑 | k3 k6 r6 r7 | HIT,讀計劃 | 折 |
| 條款範圍與量法 | i3 i7 b7 r8 r9 | HIT,讀計劃與 `scripts/cloud_run.py` | 折 |
| 文件、落點、簽章清單、共用函式 | i4 i6 i8 a1 a2 a3 a4 a5 a6 | HIT,讀碼 | 折 |

## 先查世界

- 壞掉的快取。PRIOR-ART: haz-cache 的原始碼註明改名到有東西的資料夾會失敗,所以不能拿暫存資料夾去換(https://docs.rs/haz-cache/0.1.0/src/haz_cache/store.rs.html );cacache 讀到指紋不符就不給用(https://classic.yarnpkg.com/en/package/cacache );dnx 移掉壞的重做(https://docs.rs/dnx-core/0.1.2/src/dnx_core/cache.rs.html )。採用「讀時驗、換檔取代」。排除:ccache 舊版那種壞了照給(https://lists.samba.org/archive/ccache/2013q4/001139.html )。
- 入口裡的路徑。PRIOR-ART: Python 打包工具把路徑塞進第一行,遇到空白或引號就壞(https://mail.python.org/archives/list/distutils-sig@python.org/thread/IGQTCJBDXWCM4DCFTWC4EJOAWNKNKYPK/ )。採用寫成程式裡的字面值。
- 其他幾組是跟專案現有程式沒對齊,不是外面有現成解的題目,沒有另外查。

引用檢查:整合席報告裡 `governance/review-reports/L1/a.md` 對不上,那是它在臨時 repo 示範用的檔名,不是引用。
