# 印刷规格与工艺建议 / PRINT SPEC

**项目**：会员空间平台 · 上线开放日 / OPEN DAY（演示样例，人物与企业均为虚构）
**交付文件**：`print/card.pdf`、`print/envelope.pdf`
**印前检查**：`python tools/preflight.py` → `print/preflight.log` 末行 `PREFLIGHT_OK`

## 1. 成品与页面尺寸

| 物料 | 成品（trim） | 含出血页面 | 出血 | 折线 |
|---|---|---|---|---|
| 对折卡（展开） | 297 × 210 mm | 303 × 216 mm | 3 mm 四边 | 148.5 mm（成品中线） |
| 对折卡（折后） | 148.5 × 210 mm | — | — | 竖向对折 |
| DL 信封 | 220 × 110 mm | 226 × 116 mm | 3 mm 四边 | — |

- 对折卡为 **2 页 PDF**：第 1 页外页（封面 + 封底），第 2 页内页（左致辞 / 右议程）。
- TrimBox 已按成品尺寸居中写入；BleedBox / MediaBox / CropBox 为含出血页面。
- 重要文字与二维码距成品边 ≥ 4 mm；背景与主视觉延伸至出血边。

## 2. 色彩与图像

- 全文件 **DeviceCMYK**；预检确认内容流无 `rg/RG/g/G/sc/SC/scn/SCN`，位图色彩空间为 `/DeviceCMYK`。
- 设计令牌：
  - 深蓝 `#1F2A44` ≈ C85 M65 Y35 K60
  - 米色 `#E8DCC8` ≈ C4 M6 Y14 K2
  - 珊瑚橙 `#E4572E` ≈ C0 M72 Y80 K2
- 背景位图为 300 dpi CMYK JPEG（quality 95，4:4:4）；正文与标题为 **矢量文字**，不是整页栅格。
- 字体：Noto Sans SC Regular / Bold（SIL Open Font License 1.1），TTF 子集嵌入；预检记录 2/2（卡）、1/1（信封）已嵌入。
- 黑色文字使用单黑 K100；避免四色黑糊版。

## 3. 纸张与工艺建议

| 物料 | 建议纸张 | 表面/后道 |
|---|---|---|
| 对折卡封面 | 250 g 哑粉纸 | 双面 4C；表面哑膜；局部烫哑金或击凸（建议落在 "OPEN DAY" 与圆环，不大面积烫印） |
| 对折卡内页 | 250 g 哑粉纸（与封面同纸） | 双面 4C；**不覆膜**，便于书写与盖章；先压痕后对折 |
| DL 信封 | 120 g 胶版纸 | 正面 4C、背面空；无开窗；收件人框为印刷占位框；可做水性环保胶 |

- 折卡建议展开印刷、压痕、对折；折线位置 148.5 mm，压痕线宽按印厂标准。
- 封面深蓝大面积实地，建议控制总墨量 ≤ 300%；如印厂有 G7 / ISO 12647-2 条件，请按涂布纸标准打样。
- 局部烫印/UV 需另出专版文件；本 PDF 不含专色版，烫印区域请以 `card-297x210-fold.svg` 的 "OPEN DAY" 与圆环为参考。
- 信封为 DL 长边开口或短边开口由印厂按糊袋工艺确认；本文件只提供正面印刷图文与 3 mm 出血。

## 4. 预检结果（2026-12-12，本机实测）

```
print/card.pdf
  page 1/2  MediaBox 303.00x216.00 mm  TrimBox 297.00x210.00 mm  bleed 3.00/3.00/3.00/3.00 mm
    color   CMYK ops k/K=16  RGB/gray ops=0
    image   /DeviceCMYK 3579x2551 px  placed 303.00x216.00 mm  effective 300.0/300.0 dpi
    fonts   2/2 embedded: NotoSansSC-Regular, NotoSansSC-Bold
    text    vector text operators=143
  page 2/2  ...  effective 300.0/300.0 dpi ... 2/2 embedded ... vector text operators=369
  RESULT  OK

print/envelope.pdf
  page 1/1  MediaBox 226.00x116.00 mm  TrimBox 220.00x110.00 mm  bleed 3.00/3.00/3.00/3.00 mm
    color   CMYK ops k/K=14  RGB/gray ops=0
    image   /DeviceCMYK 2669x1370 px  placed 226.00x116.00 mm  effective 300.0/300.0 dpi
    fonts   1/1 embedded: NotoSansSC-Regular
    text    vector text operators=70
  RESULT  OK

PREFLIGHT_OK
```

- 完整日志：[preflight.log](preflight.log)；控制台截图：[preflight-screenshot.png](preflight-screenshot.png)。
- 复跑命令：
  ```powershell
  .\.venv\Scripts\python.exe tools\build_print.py
  .\.venv\Scripts\python.exe tools\preflight.py
  ```

## 5. 交付与免责声明

- 本件为演示样例：活动名称、日期、地点、人名、企业名均为虚构或占位；不包含真实客户名称、真实地址、电话或真实品牌。
- 二维码为装饰性占位图形，不可扫描；正式使用前请替换为真实报名链接与可扫码点。
- 印刷前请以本 PDF + 本 spec 打数码样/传统打样确认颜色与纸张；不同印厂的 ICC、网点扩大与纸张白度会造成色差。
