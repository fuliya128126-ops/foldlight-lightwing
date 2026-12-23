# 折住一束光 · 光蝶

**折叠屏手机产品广告**　｜　10 秒 · 1920 × 1080 · 24 fps · Blender 4.5.17 LTS · Cycles

光从合缝亮起，两侧机身展开，沿着铰链拼出一只完整的蝶。手机在 105° 悬停，光蝶振翅离开屏幕。合盖前，双翼收回一线，机背的蝶纹随之亮起。

[播放有声成片](https://raw.githubusercontent.com/fuliya128126-ops/foldlight-lightwing/main/07_output/FoldLight.mp4) · [低码率小样](https://raw.githubusercontent.com/fuliya128126-ops/foldlight-lightwing/main/08_preview/SH010_preview.mp4) · [完整工程 ZIP](https://github.com/fuliya128126-ops/foldlight-lightwing/archive/refs/heads/main.zip) · [权利文件](02_assets/rights) · [交付说明](交付说明.md)

![展开、悬停和闭合关键画面](08_preview/SH010_action.jpg)

## 看片与工程复核

| 复核点 | 位置与结果 |
|---|---|
| 展开、悬停、合上 | 第 82 帧平展 180°，第 114–151 帧保持 105°，第 223 帧合盖。[逐帧读数](03_cache/SH010/motion.csv) · [正侧视图](08_preview/SH010_ortho.jpg) |
| 可编辑场景 | [主工程](01_project/FoldLight.blend)保留机身、镜组、材质、灯光、单轴骨骼、可弯折内屏、光蝶和动画相机。所有三维场景资源随工程保存，无外链贴图或第三方插件 |
| 烘焙及缓存 | 烘焙轨道包含 240 个采样点，未启用的备份轨道处于静音状态。光蝶及光尘使用关键帧，无外部仿真求解器。[缓存说明](03_cache/SH010/说明.md) |
| 逐帧与剪辑 | [SH010 全量 16 位 PNG](04_render/SH010) · [剪辑工程](05_edit/FoldLight_Edit.blend) · [三条分轨与混音](06_audio) · [分镜表](shotlist.csv) |
| 独立复核 | [验收实测](08_preview/验收实测.md) · [首中尾联系表](08_preview/SH010_contact.jpg) · [同帧复渲](08_preview/SH010_compare.jpg) · [媒体记录](08_preview/Media_QA.json) |

请下载完整仓库并解压，保留 01_project 至 08_preview 的相对位置。在根目录运行 `python verify.py` 可按 [manifest.json](manifest.json) 核对其中列明的文件、字节数和 SHA-256。建议在副本中打开和修改。主工程及剪辑工程已在同一台电脑的独立目录下复核，尚未在第二台物理设备实测。

## 权利文件与署名

[创作及权属链](02_assets/rights/01_创作与权属链说明.md) · [第三方素材 BOM、许可来源与署名说明](02_assets/rights/02_素材与工具清单.md) · [文件与授权附件核对稿](02_assets/rights/03_文件与授权附件-待签.md) · [Blender 许可说明](02_assets/rights/Blender-copyright.txt)

本片为 AI 辅助制作的无品牌概念广告。未使用外购模型、图库、现成录音或第三方音轨。三维场景、程序化光蝶与合成声音均为本单制作。校验图的文字已栅格化，未分发字体文件。

**专门授权待签。** 附件按实际交付文件列出校验值，供双方核对。授权主体、具体用途、范围、署名及签署方式待确认。公开仓库用于交付核验，未随附通用开源许可，也未代任何一方签名。验收以客户看片并复核工程后的答复为准。