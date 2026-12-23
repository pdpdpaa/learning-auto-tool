# 继续教育自动学习工具（仅供学习交流）

一个界面、三个模块，全部代码在一起（不打包 exe，系统需装 Edge 或 Chrome）。

## 一、怎么运行（Windows）

```bat
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python main.py
```

首次运行自动生成 `数据/`；浏览器用系统 Edge/Chrome 的独立资料目录，不影响日常浏览器。

## 二、三个模块（界面「使用模块」下拉选择，改网址 + 点「▶ 开始学习」即可）

| 使用模块 | 网址填什么 | 程序做什么 |
|---|---|---|
| **公需课 / 专业课（昌邑、坊子等）** | 默认昌邑 `http://www.wfgyxx.cn/`；坊子 `https://www.fzqwdx.net/`；同类 ylxue 插件平台粘贴对应网址 | 自动点开登录框，你手动登录 → 进学习中心（自动切当前年份，扫「专业课 / 公需课 / 选修课」）→ 已选未学课时自动学。仅本模块显示「学习模式」：`极速模式（直接拉到视频结尾）` / `正常模式（按时间原速看完）` |
| **教师教育网（qlteacher）** | 当年「我的课程」页完整网址，如 `https://yxjc.qlteacher.com/project/cz2026/lesson/learn`（项目编号自动从网址解析，每年换网址即可） | 手动登录 → 接口读课程/章节/活动 → 视频（自动答视频弹题）/图文/文档/链接/考试（`考试处理`：自动作答或人工完成）→ 学完后按 `监测新课` 间隔查新课程 |
| **暑期研修（国家中小学智慧教育平台）** | 默认 `https://basic.smartedu.cn/training/2026jjsqpx`（换年粘新网址，或点「检测研修专题」自动探测最新） | 手动登录（账号/密码/协议/滑块全由你操作）→ 读各模块已认定学时 → 1.0× 静音只播放凑够学时所需的片段 → 逐模块校准。`学时余量` 默认 0.10 |

## 三、界面说明

- 顶部：`仅供学习交流` + 工具名 + 副标题。
- 学习任务：使用模块 / 网址（默认网址按钮按模块给昌邑、教师教育网示例、研修专题）/「检测研修专题」（仅暑期研修可用）。
- 学习设置：静音、监测新课（教师教育网）、考试处理（教师教育网）、学时余量（暑期研修）。**「学习模式」（极速/正常）只在选择「公需课 / 专业课」模块时显示**，教师教育网与暑期研修模块不提供该功能；无关设置项对其它模块自动忽略。
- 账号密码不保存、不用填：开始后都在弹出的 Edge 里手动登录一次（登录态由浏览器资料目录记住）。
- 运行日志：界面实时显示，同时写 `数据/logs/学习日志_*.txt`（公需课/教师教育网）与 `数据/暑期研修/日志/`（暑期研修）。数据分布：主数据 `数据/`；暑期研修独立隔离在 `数据/暑期研修/`（配置、缓存、进度、浏览器资料）。
- 右上角统计卡片随模块切换：公需课/专业课与教师教育网显示 `已看课时 / 完成测验 / 阅读文章 / 每日签到`；暑期研修显示 `已认定学时 / 已学习学时 / 总学时 / 完成进度`（实时随学时核对刷新）。
- 窗口大小按屏幕自动收缩（最高 1180×820），小屏笔记本（如 1366×768）底部「开始学习」等按钮不会被任务栏遮挡；左侧配置区可滚动。

## 四、目录

```
继续教育自动学习工具/
├─ main.py                 统一 GUI（模块下拉 + 后台调度）
├─ core/
│   ├─ engine.py           通用引擎 + 按模块调用 ylxue / qlteacher 适配
│   ├─ site_ylxue.py       公需课/专业课（ylxue 插件）适配：学习中心/课程/课时/极速(Alook)模式
│   ├─ site_qlteacher.py   教师教育网适配：接口驱动课程/视频/图文/考试/监测新课
│   ├─ smartedu/           暑期研修模块（原「教师暑期研修自动学习」核心：discover/meta/engine/progress/state/seed_data.json）
│   ├─ config.py / rules.py / browser.py / progress.py / quiz.py / runlog.py / paths.py
├─ tests/                  逻辑 + 模拟平台测试（见下）
├─ 数据/                   config.json（默认 module=ylxue、网址/开关，不存账号密码）、rules.json、题库.json、日志/进度…
├─ 资源/app.ico
├─ requirements.txt、README.md
```

## 四点五、给其他老师用 WorkBuddy 直接学习（不运行本软件）

- 把 `WorkBuddy开发文档.md` 发给对方，再由对方转给其 WorkBuddy：包含三模块操作/接口/弹窗/考试/工时规则、登录后自检协议、平台改版与每年换新的自主探测适配流程、能力边界与完成报告模板。
- **项目内会话（推荐）**：在 WorkBuddy 左侧「项目」→「＋ 新建项目」名称填「自动学习」；进入项目后在任务输入框粘贴 `00_先读我_AI启动.md` §G 的启动话术，WorkBuddy 会自动下载仓库并按五步流程执行；以后继续学习都在「自动学习」项目里新建任务发「继续学习」。若已本地解压文件夹，选为分组/工作空间时项目指令 `.codebuddy/CODEBUDDY.md`、`CODEBUDDY.md`、`AGENTS.md` 会自动加载，发送「开始学习」即可。

## 五、测试（本地模拟，不碰真实账号）

```bat
.venv\Scripts\python tests\logic_test.py                 :: 公需课/教师教育网/通用逻辑（13 项）
.venv\Scripts\python tests\test_unified.py               :: 三模块配置/分流/界面切换
.venv\Scripts\python tests\smartedu\test_discover.py     :: 暑期研修专题解析（22 项）
.venv\Scripts\python tests\smartedu\test_progress.py     :: 暑期研修学时计算（13 项）
.venv\Scripts\python tests\smartedu\test_state.py        :: 暑期研修本地记忆（5 项）
.venv\Scripts\python tests\smartedu\test_engine_mock.py  :: 暑期研修引擎模拟（9 项，约 30 秒）
.venv\Scripts\python tests\e2e_test.py                   :: 通用平台模拟站点全流程（约 50 秒，需要 Edge）
.venv\Scripts\python tests\e2e_qlteacher_test.py         :: 教师教育网模拟平台全流程（约 45 秒，需要 Edge）
```

## 六、注意事项

- 只保留源码，不打包 exe；`数据/` 下的配置/进度首次运行可自动重建（迁移电脑时不要拷 `数据/browser_profile` 与 `数据/暑期研修/浏览器资料`，重新登录即可）。
- 极速模式（公需课/专业课）：仅当网站把课时标成「已学完」才计数，未记录会自动回退 1× 原速完整播放。
- 网站改版时优先改 `数据/rules.json`（`ylxue` / `qlteacher` 段）；详细适配说明见开发过程文档与代码注释。
