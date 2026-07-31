# 离线字体说明

本目录只保存桌面应用实际加载的 WOFF2 字体，不保存完整 TTF 中间文件。

- `LXGWWenKai-UI.woff2`：从霞鹜文楷 Regular 裁剪，覆盖 GB2312 常用简体中文、项目实际用字、数字和标点；仅用于页面一级标题、首页主标语和“沿途一语”。
- `NotoSansSC-Common.woff2`：从 Noto Sans SC Variable 裁剪，覆盖 GB2312 常用简体中文、项目实际用字、数字和标点，并保留可变字重轴；用于正文、导航、操作控件和动态数据。
- 两份字体合计约 3.48 MB；未包含的生僻字由 CSS 中的系统字体兜底，不会显示为空框。

原始字体来源：

- https://github.com/lxgw/LxgwWenKai
- https://github.com/notofonts/noto-cjk

两套字体均使用 SIL Open Font License 1.1。许可证文件位于项目根目录的 `licenses/fonts`。
