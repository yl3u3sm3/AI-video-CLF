# CLAUDE.md

規則與入口和其他代理共用，先讀 `AGENTS.md`。

- 技能安裝：`./install.ps1 -Target claude`。
- 使用者說「記住」的剪輯規範，寫進 `workflows/` 或對應技能的 `references/`。
- 長任務放背景執行並檢查輸出檔。
- 推送到遠端前先問使用者；不提交影片、音訊、模型、金鑰、個資。
