# AI 換背景（口播）

- 來源：一支公開教學短片（畫面字幕），整理於 2026-11。
- 狀態：**本機未實測**。

## 效果

只換背景和光線；人、衣服、嘴型、手勢維持原樣。

## 教學的做法

1. **做背景圖**：從原片截一張畫面，用生圖模型換成層次分明的背景。三項都過才算及格：臉比背景亮、人和背景拉開距離、背景壓暗不搶臉。
2. **換影片背景**：原影片和背景圖一起交給影片編輯模型（教學用 Kling O3 Video Edit）。

兩個注意：原片背景要乾淨；提示詞要寫明嘴型、手勢照原片。

## 提示詞（依教學意思改寫，未實測）

```text
Use image 1 as the reference for the person's appearance. Swap the background of the source video for the static scene shown in image 2. Preserve the original lip movement, speech timing, gestures and motion.
```

```text
Change only the background and lighting of this frame: a dim, warm study with clear depth. Keep the face brighter than the background and leave visible distance behind the person. Do not alter the person, clothing or pose.
```

## 限制與費用

- 第三方平台標示影片編輯輸入約 3–10 秒一段（未確認）；長口播要在句子間切段，用同一組參考圖，接起來檢查一致性。
- 費用依平台，用前查最新價格。

## 套用前檢查

- 背景乾淨、人物邊緣清楚
- 出鏡者同意上傳；畫面沒有個資或他人臉孔
- 費用講明並同意；帳號和付款由使用者處理
- 先做 10 秒內樣片：嘴型對得上、手指正常、髮絲衣服邊緣完整、背景不跳

## 免上傳替代（只測過單張）

本機人像去背後合成靜態背景，不會重新打光。
