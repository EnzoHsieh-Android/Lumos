# 第二輪修補差異的兩端版本去哪取

推送前本機提交會壓成一個,第二輪修補差異比較的兩個提交之後不在分支歷史上。

- 修前 604e032090fcad2f134124e1a4ed98a7bd959bbd:本機保留在 `refs/keep/choice-subclause-fix/r1-before`
- 修後 9c267905071a34ddde42e956ae406c92d9711342:本機保留在 `refs/keep/choice-subclause-fix/r1-after`
- 這兩個是只在做這件事的那台機器、那個 repo 的本機參照,沒有推到遠端;別的機器取不到。取不到時,兩版之間的差異以同資料夾的 `r2-repair.patch`(指紋記在 `r2-repair-binding.json`)為準,只能讀差異、不能重跑修前版本。
- 壓成一個提交之後的內容跟修後那個提交的樹相同(另加卷證與帳檔)。
