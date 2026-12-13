# 码笺 · Snipress

[下载 Snipress.html](https://raw.githubusercontent.com/zhijunio/snipress/main/Snipress.html) 并用浏览器打开，替换示例代码和文件名，选择背景、字号和行号，点“导出 PNG”。应用无需安装、登录或联网。若手机的文件预览器禁用了脚本，请在支持 JavaScript 和 Intl.Segmenter 的浏览器中打开。

![Snipress 默认主题导出示例](Snipress-example.png)

## 使用边界

- 适合博客里的短代码。输出宽 1440 像素，高度随换行变化，最高 4096 像素。过长时请缩小字号或分段导出。
- 代码最多 4000 个 UTF-16 代码单元，文件名最多 60 个且需放得下标题栏。部分表情占多个单元。留空文件名时下载为 snipress.png。
- 行号对应原始行。长行续行不重复编号。制表符展开为四个空格。支持常见关键字、数字、引号与双斜线注释的简单着色，不做完整语法解析。
- 只将代码当文本绘制。应用不保存草稿，刷新或关闭页面前请另存源码。字体和表情字形取决于设备字体。

## 开发文档

- [需求澄清产物](docs/brainstorming/snipress-intent.md)
- [技术设计产物](docs/technical-design/snipress-design.md)
- [开发计划与完成情况](docs/planning/snipress-plan.md)
- [代码评审报告](docs/code-review/snipress-review.md)

## 运行测试

仅复测时需要 Python、Playwright、Pillow 和 Chromium。在项目根目录执行以下命令。

```sh
python3 -m pip install playwright pillow
python3 -m playwright install chromium
python3 -m unittest discover -s tests -v
```

若已有兼容的浏览器，可跳过浏览器安装，运行 `CHROMIUM=/path/to/chromium python3 -m unittest discover -s tests -v`。每项测试使用独立浏览器上下文和本地 HTML。测试只在临时目录下载图片。

[开发验证记录](Verification.md) 汇总了首版发布前的需求范围、技术决策、代码评审和修复过程。另见 [11 项浏览器测试的原始输出](test-results.txt)。
