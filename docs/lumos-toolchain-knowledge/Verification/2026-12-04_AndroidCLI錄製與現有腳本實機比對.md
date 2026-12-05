---
type: verification
status: pass
date: 2026-12-04
valid_under: Samsung SM-X710 / Android 16(BP4A.251205.006)無線偵錯、android CLI 1.1.16919734、Perfetto v57.2 錄製腳本、trace_processor v58.3、macrobench-lab-e2e 量測版建置的 Compose 清單畫面
revalidate_when: android CLI 升大版、或專案改用 runtime-tracing 1.13 以上要錄 Compose 重組、或量測錄製範本 android-stability-record.pbtxt 改了錄的事件
tags:
  - type/verification
  - status/pass
  - scope/stack-knowledge
plan_refs:
  - "[[Projects/AndroidCLI效能錄製接入_計劃]]"
---
# 2026-12-04_AndroidCLI錄製與現有腳本實機比對

白話:同一個畫面、同一套滑動操作,用 Google 的 android CLI 錄一次、用我們現有的錄法錄一次,交錯各兩次,再跑同一組查詢看答案一不一樣。答案一樣;CLI 還多錄了「誰叫醒誰」和 CPU 時脈。但 CLI 錄 Compose 重組要專案先升級追蹤套件,省不掉那一步。

## 條件

- 裝置:SM-X710,Android 16,接電、Thermal Status 0、直向 1600x2560;無線偵錯連線(兩種錄法同一條連線)。
- App:macrobench-lab-e2e 實驗專案的量測版建置(跟 release 同樣編譯、profileable),Compose 清單畫面;專案沒有加 runtime-tracing。
- 操作:每次 force-stop 後重開畫面,背景用 adb input swipe 上下滑;App 起來 2 秒後開錄 12 秒。
- 分析:全部用 trace_processor v58.3。

## 系統追蹤(L1)

A 是工具鏈範本 android-stability-record.pbtxt 換上套件名與 12 秒;B 是 `android profiler systemtrace start --package <套件> --duration 12 --wait --enable compose -o <檔>`。

| 次 | 幀數 | compose | pipeline | other | xml |
|---|---|---|---|---|---|
| A1 | 1408 | 263ms(10%) | 2336ms(88%) | 55ms(2%) | 0 |
| B1 | 799 | 124ms(8%) | 1323ms(89%) | 31ms(2%) | 0 |
| A2 | 1430 | 249ms(9%) | 2382ms(89%) | 57ms(2%) | 0 |
| B2 | 1511 | 276ms(10%) | 2517ms(88%) | 58ms(2%) | 0 |

- 四類比例 A、B 之間的差跟同一錄法兩次之間的差同一個量級。
- B1 幀數少:CLI 第一次執行先下載錄製套件(紀錄第一行 Downloading profiler pack),開錄晚,錄製有一段落在滑動結束之後;B2 正常。
- `--enable compose` 被 CLI 自己拿掉,紀錄原文:Dropped options compose.composition, compose.recomposition: 'com.example.mblab' uses the legacy Compose tracing (androidx.tracing:tracing-perfetto), which isn't supported. Update to androidx.compose.runtime:runtime-tracing 1.13 or newer.;四份的 top_compose_fn 都是空的。
- 資料種類(A2 對 B2,A 用的是 2026-12-04 改版前的錄製範本;改版後範本也錄叫醒與時脈,見 [[Projects/穩定性錄製補叫醒時脈與防截斷_計劃]]):叫醒資訊(thread_state 有 waker 的列)0 對 105706;CPU 時脈計數 0 對 18115;sched 181915 對 193662;slice 427807 對 609755。
- CLI 錄完 `android profiler session list` 顯示沒有進行中的錄製,紀錄有 Restoring the device 一步。

## Java 快照(L3)

A 是 Perfetto v57.2 的 java_heap_dump;B 是 `android profiler heapdump capture --process <套件> --type=perfetto --timeout 120 -o <檔>`。每次重開畫面、滑 10 秒、停 2 秒後拍。

- 四份的類別數 33808–33809、物件總數 326161–326598;App 自己的類別 25 個、物件 324 個,四份完全相同。
- 物件數 200 以上的 62 個類別,A1 對 B1、A2 對 B2、A1 對 A2、B1 對 B2 都沒有一個差超過一成。
- 支配樹前三名(PathClassLoader、int[]、EmojiCompat 的 Class)A1、B1 相同,大小差不到 0.02%。

## 原生配置查詢(補第一段沒驗到的)

- 用範本 android-stability-heapprofd.pbtxt 錄 12 秒:檔只有 49KB,stats 有 heapprofd_buffer_overran 與 heapprofd_client_error 各 1,等於沒錄到,不算驗證。
- 共享記憶體從 8MB 加到 32MB 重錄:沒有錯誤,配置紀錄 926 筆;正式查詢因為「結束時留著至少 1MiB」的門檻 0 筆排行列,v57.2 與 v58.3 輸出相同。
- 另存一份把門檻改成 1 位元組的查詢,讓排行邏輯真的跑:47 列、其中 45 列是排行,v57.2 與 v58.3 逐字相同。

## 沒驗到的

- 只測了一台裝置、一個 Compose 畫面;XML 畫面與 runtime-tracing 1.13 以上的 Compose 重組錄製沒測。
- 範本的 8MB 共享記憶體在這次「連續滑動」情境下會溢位;[[Verification/2026-10-29_原生配置排行實機驗收]] 那次是「反覆開關畫面、每輪配 2MB」的情境,有拿到排行。是不是連續滑動的配置頻率造成溢位,沒查。
