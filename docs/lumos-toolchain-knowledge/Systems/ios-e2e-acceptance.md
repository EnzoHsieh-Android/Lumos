---
type: system
status: doing
created: 2026-12-26
updated: 2026-12-29
responsibility: 負責 iOS 端到端驗收的執行腳本:在一台開著的模擬器上挑機、建置、安裝、算 App 套件夾雜湊、跑 Maestro 流程與截圖、寫 steps.json,以及 iOS 的使用說明。不負責判定、查證紀錄、設定檢查與推送前那一道(Systems/android-e2e-acceptance,兩個平台共用)、截圖比對的實作(使用者的 maestro-visual-toolkit)、記憶體與效能(要實體 iPhone,還沒做)
aliases: []
about_code:
  - scripts/templates/ios-e2e-run.sh
  - skills/lumos-android-evidence/ios-e2e.md
  - scripts/lumos_tests/test_ios_e2e.py
tags:
  - type/system
  - status/doing
  - scope/stack-knowledge
summary: |-
  WHY:操作流程與截圖在模擬器上驗就算數,Android 照舊一律實機 [出處:使用者 2026-12-26「IOS ok 推」;[[Projects/iOS端到端驗收_計劃]]] [因:手上沒有實體 iPhone,Maestro 在 iOS 只支援模擬器] [代價:只在真機才出現的問題驗不到;記憶體與效能不驗,設定寫了就擋]
  PITFALL:真的 Xcode 專案裝到模擬器後,App 套件夾的雜湊永遠跟建出來的不同,整套驗收判不過 [出處:2026-12-26 用自造的 Xcode 專案真跑] [根因:simctl install 會拿掉動態函式庫的可執行權限,原本的雜湊把權限算進去] [觸發:App 裡有動態函式庫或內嵌框架] [不適用:測試抓到真 bug——檔案內容、檔名或連結指向不同照樣算不同] [修法:雜湊只記路徑、內容與連結指向] [test:t_ios_e2e_app_identity]
  WHY:挑模擬器時前一項有給就只看那一項,對不到不往下退 [出處:[[Projects/iOS端到端驗收_計劃]] 設計審 r1] [因:設定寫 iPhone 17、只開著 iPad 時退下去會拿 iPad 來跑,截圖與版面驗的是別的機型] [test:t_ios_e2e_pick_simulator_refused]
  WHY:識別碼跟設定不同或找不到建出的 App 時,安裝算失敗、後面的流程一支都不跑 [出處:[[Projects/iOS端到端驗收_計劃]] 設計審 r1] [因:模擬器上可能留著舊的 App,跑下去會驗到它] [test:t_ios_e2e_app_identity]
  PITFALL:建置指令回 0、其實沒建出來時,拿上次留下的舊 App 驗過並記成通過 [出處:2026-12-27 代碼審 r1 執行腳本席] [根因:指令接了管線會吃掉失敗,或產物放到別處;只看回傳碼與「App 在不在」分不出是不是這次建的] [觸發:build 接了 xcbeautify 這類管線,或改了 derivedDataPath 沒改 app] [不適用:建置指令真的回非 0——那本來就停在建置] [修法:建置前先刪掉 app 指的套件夾;它要是 git 忽略的產物、底下沒有進版控的檔,不是就不開跑] [test:t_ios_e2e_stale_app]
  WHY:流程開頭寫死的 appId 跟 bundle_id 不同就不開跑 [出處:2026-12-27 代碼審 r1 執行腳本席] [因:三份雜湊只證明裝上的是這次建的,流程開別的 App 時照樣通過] [代價:流程中途要開別的 App 只能寫在那一步的 launchApp] [test:t_ios_e2e_preflight_target]
  WHY:跟 Android 那支共用的函式照抄,用測試比兩邊語法樹相同 [出處:[[Projects/iOS端到端驗收_計劃]]] [因:兩支都是單檔、專案照抄就能用] [不選:抽成共用模組(要動已經在實機上驗過的 Android 腳本)] [代價:改共用函式要兩邊一起改] [test:t_ios_e2e_shared_helpers_same]
  WHY:截圖時明著把這支腳本用的 Xcode 交給截圖工具包 [出處:[[Projects/iOS端到端驗收_計劃]]] [因:工具包沒收到時固定用預設位置的 Xcode,裝了兩套會用到不同套] [test:t_ios_e2e_pick_simulator_ok]
  SEE:[[Systems/android-e2e-acceptance]]
  SEE:[[Projects/iOS端到端驗收_計劃]]
  PITFALL:驗收判定的測試本機綠、線上紅 [出處:2026-12-27 合併請求的線上檢查] [根因:環境裡有 CI 標記時,判定回「在雲端裡不判」就結束,測試直接呼叫判定函式、沒先拿掉標記] [觸發:測試在行程內直接呼叫驗收的判定函式] [不適用:測的就是線上環境該怎麼回] [修法:走共用的 _ie_eval,它會先拿掉標記;要判別的提交就給它提交編號] [test:t_ios_e2e_gate_no_record]
  WHY:看過紅就把同一版先前的通過作廢,規則與理由跟 Android 同一條 [出處:[[Projects/Android端到端驗收_計劃]] 決策 d2] [因:兩邊各寫一條會走樣] [test:t_ios_e2e_red_voids_pass]
verified_by:
  - "[[Verification/2026-12-27_iOS端到端驗收在模擬器上實跑]]"
---
# ios-e2e-acceptance

白話:iOS App 推送前,在模擬器上走一遍操作流程、比對截圖的那支腳本。它只負責碰模擬器、把每一步的結果寫成一份檔;過不過由 lumos 判,那一半跟 Android 共用,見 [[Systems/android-e2e-acceptance]]。

## 怎麼跑

```
sh scripts/templates/ios-e2e-run.sh --preflight
sh scripts/templates/ios-e2e-run.sh
```

第一行只做開跑前檢查、不碰 App(設定、模擬器、工具,還有工作目錄乾不乾淨、產物目錄與 App 套件夾有沒有被 git 忽略、流程開的是不是這個 App、截圖素材齊不齊);第二行整套跑。設定怎麼寫、第一次怎麼接、擋下怎麼辦,都在 `skills/lumos-android-evidence/ios-e2e.md`。

## 只有真跑才驗得到的

測試用的是假的模擬器工具。真的 Xcode 專案、模擬器與 Maestro 整套跑過一次(通過、沒過、沒紀錄被擋、中斷),輸出在 `governance/review-reports/code-iOS端到端驗收/s16-真跑輸出.txt`。改到安裝、雜湊或呼叫 Maestro 的那幾段時,要再真跑一次:假工具照不出安裝會改權限這種事。
