# AI 剪輯工具庫

用 AI 代理（Claude Code、Codex 等）剪影片的工作流程、可呼叫的技能、風格規格和本機工具。內容以繁體中文撰寫。

## 目錄

| 路徑 | 內容 |
|---|---|
| `workflows/` | 工作流：開工協作、口播、旁白配畫面、字幕版面、素材個資、配樂音效、剪映草稿、特效、質檢交付 |
| `skills/video-planning` | 剪片前規劃 |
| `skills/watch-video` | 本機看影片（抽畫面＋中文轉寫） |
| `skills/effect-cards` | 用圖卡挑特效並製作 |
| `skills/ai-short-drama` | AI 短劇流程與本機檢查、剪輯腳本（不含 API 串接） |
| `skills/talking-head-edit` | 口播剪輯：三步流程到剪映草稿 |
| `skills/long-video-edit` | 口播長片剪輯 |
| `effects/` | 83 個直式動畫特效（Python）與綠幕疊加效果庫 |
| `tools/jianying-draft-check` | 剪映草稿檢查與閃爍偵測 |
| `tools/audio` | 分段轉寫、去人聲 |
| `styles/` | 剪輯風格規格 |
| `prompts/`、`records/` | 提示詞與剪輯紀錄範本 |
| `CHANGELOG.md` | 和上一版的比較 |

## 安裝技能

```powershell
./install.ps1 -Target claude
```

`-Target codex` 或 `all` 亦可。技能裡的 `effects/`、`tools/`、`workflows/` 路徑以本倉庫根目錄為準。

## 環境

Windows 11、PowerShell、FFmpeg、Python 3。依工具另需 faster-whisper、av、Pillow、numpy、scipy、onnxruntime、OpenCV、torch／torchaudio、pyJianYingDraft、opencc。模型權重與素材不含在倉庫裡。

## 限制

- 部分腳本是從實際案子整理出來的，整理後沒有全部重跑；第一次用先小量測試。
- 剪映相關做法只在特定版本實測過。
- 風格規格多半來自畫面觀察，字型、色碼、秒數是估計。
- 配樂清單與參考作法的授權未確認，使用前自行查證。
- 本倉庫未附授權條款。
