<div align="center">
  <img src="../static/logo.svg" width="64" alt="ProjectBrain" />
  <h1>ProjectBrain · 项目大脑</h1>
  <p><strong>粘贴一段客户需求，在自己的电脑里找回做过的项目、文档和交付材料。</strong></p>
  <p>Windows x64 · 中文 / English · 本地检索 · MIT</p>
  <p><a href="https://github.com/huxinchen/ProjectBrain/releases/download/v1.0.0/ProjectBrain-1.0.0-Windows-x64.zip"><strong>下载 Windows 便携版（122 MB）</strong></a>　·　<a href="README.en.md">English</a>　·　<a href="../使用说明.txt">使用说明</a>　·　<a href="../README.md">从源码运行</a></p>
</div>

**“上次做的那个商品图比对项目放哪了？”** 就算忘了文件名，也可以输入“核对商品颜色和型号，导出 Excel”，再从匹配结果打开项目、查看原文和定位文件。

![项目库中的六组演示资料，包含图核、单据复核、羽迹等](media/projects.png)

## 一分钟试用

1. [下载 Windows x64 版](https://github.com/huxinchen/ProjectBrain/releases/latest)，完整解压后双击 `ProjectBrain.exe`，保留旁边的 `_internal` 文件夹。无需安装 Python，也不需要账号或 API 密钥。可执行文件尚未数字签名。
2. 在内置示例库按 **Ctrl K** 搜索“运动动作复盘”。点开羽迹，查看技术栈、版本号来源和资料摘要。
3. 进入「需求匹配」，试试「商品核图」。查看哪些能力有资料支持、哪些要求还要核实，再编辑介绍草稿。
4. 点「添加目录」选择本地文件夹，扫描完成后自动进入个人库。资料有变化时点击「更新索引」。关闭启动窗口即可退出。

![以整理商品图为例，显示相关项目、匹配线索和需要核实的事项](media/match.png)

## 可以查什么

| 场景 | 结果 |
| --- | --- |
| 找旧项目 | 从 Git、项目配置和常见入口文件识别项目，整理技术栈与 GitHub 链接 |
| 找文档 | 用中文或英文查文件名、路径和文本节选，支持常见代码、PDF、Word、Excel 和 PowerPoint 文件 |
| 核实版本 | 并列展示本地 Git 标签、配置文件和文件名里的版本线索，不请求远端仓库 |
| 检查副本 | 先比较大小，再用 SHA-256 核验内容相同的文件，保留原件 |
| 准备接单材料 | 根据需求整理相关案例和文件，生成可编辑的介绍草稿，由你确认后使用 |

## 数据和限制

- 便携版已包含多语言 E5 模型。应用只在本机运行，默认展示示例资料。选择目录后才建立个人索引，不会自动移动、覆盖或删除源文件。
- 路径、正文节选和向量以未加密形式保存到 `%LOCALAPPDATA%\ProjectBrain`。请避开敏感目录。可在「索引设置」中清空个人索引。
- 单库最多 5 万个文件、1,500 个项目。语义索引最多覆盖 500 个项目和 2,400 个优先文件的开头。图片与视频只按名称和路径检索。版本和匹配结果需要人工核实。
- [开发、测试及第三方组件](../README.md) · [发布包和校验值](https://github.com/huxinchen/ProjectBrain/releases/tag/v1.0.0) · [MIT 许可](../LICENSE)

如果它帮你找回了一个旧项目，欢迎点右上角的 **Star**。如果有没搜到的资料，欢迎[提交脱敏案例](https://github.com/huxinchen/ProjectBrain/issues/new)，请隐去客户信息和个人路径。
