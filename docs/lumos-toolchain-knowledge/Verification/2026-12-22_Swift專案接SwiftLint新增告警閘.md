---
type: verification
status: pass
date: 2026-12-22
valid_under: SwiftLint 0.65.1、Xcode 27.3、macOS 27.3;真跑 SwiftLint 的那幾支只在裝了它的 Mac 上跑過
revalidate_when: SwiftLint 升大版、它的位置寫法或排除規則改變、新增告警閘的整專案檢查改形狀、或第一個工作上的 iOS 專案接入時
tags:
  - type/verification
  - status/pass
  - scope/guards-gates
plan_refs:
  - "[[Projects/iOS新增告警接SwiftLint_計劃]]"
  - "[[Projects/閘認回少了開頭斜線的檔案位置_計劃]]"
---
# 2026-12-22_Swift專案接SwiftLint新增告警閘

## 白話

確認兩件事已經進主線而且照計劃運作:新增告警閘認得 SwiftLint 少了開頭斜線的檔案位置;Swift 專案沒宣告檢查工具時,健檢與初始化會提醒並給一段可以直接貼的整專案宣告。

## 跑了什麼、結果

| 項目 | 結果 |
|---|---|
| 真的 SwiftLint 照範本宣告跑新增告警閘(測試 `t_lint_new_swiftlint_real` 開頭那一組) | 本機 25 條斷言全過:新違規會擋、設定檔排除的不擋、調嚴規則時沒改到的檔不擋、共用設定放 repo 外時閘跟直接跑不一致 |
| 拿掉 SwiftLint 再跑 `t_lint_new_swiftlint_real_outside_config` | 每一格印「略過真跑」並跑完,只驗到靜態那半 |
| 全套測試(合併前) | PR 377 與 PR 382 的線上檢查都是 green |
| 全套測試(合併後的主線) | caf69ed0a 與 f16ff759d 的線上檢查都是 green |

真實 App 上的實跑結果寫在兩份計劃的〈實測〉,這裡不重抄。

## 過程中抓到的

- 推送前預跑擋下一個四輪代碼審都沒抓到的毛病:一支測試在沒裝 SwiftLint 時會一項檢查都沒做就結束。改成跳過那一格後通過;這一字的修改由使用者簽章,沒有再派一輪審查。

## 沒驗到的

- CI 設定裡沒有安裝 SwiftLint 的步驟,真跑那半靠本機。
- 沒有在工作上的 iOS 專案接過。
