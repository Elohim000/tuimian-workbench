<div align="center">
  <img src="./frontend/src/assets/app-icon.png" width="112" alt="推免申请工作台图标" />
  <h1>推免申请工作台</h1>
  <p>把分散的推免通知、申请进度和本地材料，整理成一套清晰可执行的个人工作流。</p>

  [![Release](https://img.shields.io/github/v/release/Elohim000/tuimian-workbench?display_name=tag&sort=semver)](https://github.com/Elohim000/tuimian-workbench/releases/latest)
  [![Windows](https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4?logo=windows11&logoColor=white)](https://github.com/Elohim000/tuimian-workbench/releases/latest)
  [![Vue 3](https://img.shields.io/badge/Vue-3-42B883?logo=vuedotjs&logoColor=white)](https://vuejs.org/)
  [![License](https://img.shields.io/github/license/Elohim000/tuimian-workbench)](./LICENSE)
</div>

## 简介

推免申请工作台是一款面向推免申请者的本地优先 Windows 桌面应用。它将公开的夏令营、预推免通知转化为可搜索、可收藏、可追踪的个人申请行动，并在同一个工作台中管理个人档案、截止日期和申请材料。

```text
同步公开通知 → 搜索与收藏 → 查看高校官网 → 加入我的申请
      → 跟踪截止日期和状态 → 管理个人档案与本地材料
```

所有个人档案、申请记录和上传材料默认保存在本机，不需要单独安装 SQLite，也不会上传到通知数据仓库。

## 界面预览

| 今日总览 | 保研通知 |
|---|---|
| ![今日总览](./演示截图/01-今日总览.png) | ![保研通知](./演示截图/02-保研通知检索.png) |

| 我的申请 | 个人档案 |
|---|---|
| ![我的申请](./演示截图/03-申请进度管理.png) | ![个人档案](./演示截图/04-个人档案.png) |

| 材料清单 | 数据与备份 |
|---|---|
| ![材料清单](./演示截图/05-材料版本管理.png) | ![数据与备份](./演示截图/06-数据与备份.png) |

## 功能

- 聚合并分页检索公开的夏令营与预推免通知；
- 支持关键词、学科、截止状态、收藏和时间排序组合筛选；
- 收藏候选通知，确认后再加入个人申请；
- 使用时间线、状态看板和详情抽屉推进申请；
- 集中查看今日、三日内、七日内、日期未确认和逾期事项；
- 维护手机号、邮箱、GPA、排名、英语成绩和目标方向；
- 上传 PDF、Word、Excel、文本、图片和 ZIP，保留材料历史版本；
- 在内置文档工作区预览 PDF、DOCX、表格、文本和图片；
- 旧版 DOC、XLS 和 ZIP 可继续使用本机默认程序打开或在资源管理器中定位；
- 备份和恢复 SQLite 数据库及所有上传材料；
- 通知同步暂时失败时继续使用已经载入的本地数据；同步时合并两个公开来源并保留原始发布链接。

## 下载安装

前往 [Releases](https://github.com/Elohim000/tuimian-workbench/releases/latest) 下载：

```text
tuimian-workbench-setup-1.3.0.exe
```

运行安装程序并选择安装位置即可。应用使用独立桌面窗口，不显示浏览器地址栏；无需安装 Python、Node.js 或 SQLite。

支持 Windows 10/11 x64。程序依赖 Microsoft Edge WebView2 Runtime，主流 Windows 10/11 系统通常已预装。

## 本地数据

程序数据位于所选安装目录的 `data` 文件夹：

```text
<安装目录>/
├─ 推免申请工作台.exe
└─ data/
   ├─ baoyan.db
   ├─ uploads/
   └─ backups/
```

- `baoyan.db` 保存档案、收藏、申请进度和材料索引；
- `uploads` 保存实际上传的材料文件；
- `backups` 保存应用创建的完整备份；
- 覆盖安装不会主动覆盖 `data`；
- 卸载时可以选择保留或删除个人数据。

高校招生政策、材料要求和截止日期可能发生变化，请始终以通知链接指向的高校官网为准。

## 技术栈

| 模块 | 技术 |
|---|---|
| 桌面窗口 | pywebview |
| 前端 | Vue 3、Pinia、Vue Router、Vite |
| 文档工作区 | PDF.js、docx-preview、SheetJS CE |
| 后端 | FastAPI、Uvicorn、Pydantic |
| 数据库 | SQLite |
| 桌面构建 | PyInstaller |
| Windows 安装包 | Inno Setup 6 |
| 自动化测试 | pytest、Vitest |

界面正文使用 Noto Sans SC，一级标题和品牌短句使用霞鹜文楷。两套字体均以 WOFF2 子集随应用离线加载，许可证位于 [`licenses/fonts`](./licenses/fonts)。

## 源码运行

需要 Python 3.10+、Node.js 20+。

```powershell
# 后端
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8848
```

另开终端启动前端：

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

打开 <http://127.0.0.1:5173>。也可以在项目根目录运行 `start-dev.ps1` 自动检查依赖并启动开发环境。

## 测试

```powershell
# 后端
.\backend\.venv\Scripts\python.exe -m pytest

# 前端
cd frontend
npm.cmd test -- --run
npm.cmd run build
```

## 构建 Windows 安装包

先安装后端构建依赖和 Inno Setup 6：

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r .\backend\requirements-build.txt
.\build-desktop.ps1
```

构建结果位于：

```text
installer/output/tuimian-workbench-setup-1.3.0.exe
```

## 项目结构

```text
tuimian-workbench/
├─ assets/                  应用图标源图与 Windows ICO
├─ backend/
│  ├─ app/                 API、SQLite、通知同步与备份
│  └─ tests/               后端测试
├─ frontend/
│  └─ src/                 Vue 页面、组件和前端测试
├─ installer/              Inno Setup 安装脚本
├─ licenses/fonts/         离线字体许可证
├─ 演示截图/
├─ desktop.py              桌面程序入口
├─ desktop.spec            PyInstaller 配置
├─ build-desktop.ps1       一键构建脚本
├─ RELEASE_NOTES.md
└─ README.md
```

## 数据来源

- [星刻保研网](https://xingkebaoyan.com/index.html)公开结构化数据；
- [shenyanpai/awesome-summer-camp-2026](https://github.com/shenyanpai/awesome-summer-camp-2026) 的理工、经管、文法、医农四类 Markdown 数据；
- 每次同步会统一解析两个来源，按原始通知链接或“学校 + 标题 + 截止日期”去重，保留星刻记录作为重叠条目的主记录；任一来源暂时不可用时，另一来源仍可正常更新，失败来源的本地缓存不会被清理。
- 产品参考：[BlairCode/baoyan_workbench](https://github.com/BlairCode/baoyan_workbench)
- 霞鹜文楷：[lxgw/LxgwWenKai](https://github.com/lxgw/LxgwWenKai)
- Noto Sans CJK：[notofonts/noto-cjk](https://github.com/notofonts/noto-cjk)

## License

项目源码使用 [MIT License](./LICENSE)。随项目分发的字体分别遵循其目录中的 SIL Open Font License 1.1；文档工作区依赖的开源声明见 [`licenses/THIRD_PARTY_NOTICES.md`](./licenses/THIRD_PARTY_NOTICES.md)。
