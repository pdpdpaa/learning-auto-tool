# 继续教育自动学习工具 · WorkBuddy 使用与适配开发文档

> 版本 1.0 · 2026-12-23
> 用途：把这份文档交给任意一位老师的 WorkBuddy，WorkBuddy **不安装、不运行任何学习软件**，直接用自己的浏览器操作/自动化能力帮老师完成继续教育学习；登录后先自检，平台改版或跨年度自动探测、自动适配，并把结果记下来供下次复用。
> 范围：潍坊市公需课/专业课（ylxue 插件平台）、教师教育网（qlteacher）、国家中小学智慧教育平台暑期研修（smartedu）、灯塔党建（dangjian：灯塔-党建在线在线班级）。
> 声明：仅供学习交流使用；不代填账号密码、不绕过验证码/人脸/监考/付费。

---

## 0. 先看这里（给老师，30 秒）

1. 把本文件（`WorkBuddy开发文档.md`）发给你的 WorkBuddy，再把下面的「启动指令」整段发给它。
2. WorkBuddy 会打开 Edge/Chrome（或调用它自己的浏览器），打开学习网站；**登录、勾选协议、滑块/短信/扫码由你自己在浏览器里完成一次**。
3. 登录成功后，WorkBuddy 自动：自检页面与接口 → 找到你已选/待学的课程 → 静音 1.0× 播放并处理弹窗/弹题/测验 → 学完核对平台状态 → 输出学习报告。过程中你可以正常用电脑，但**不要关掉那个浏览器窗口、不要手动切换视频进度**。
4. 前提条件：电脑已安装 Microsoft Edge 或 Google Chrome；你的账号已由你本人完成当年选课；学习内容需要真实观看，耗时较长（1 学时通常约 45 分钟左右），建议提前一天开始并保持电脑不休眠。

> 给 WorkBuddy 的一句话：**不运行「继续教育自动学习工具」软件；你只按本文件操作浏览器完成学习。** 文档中的接口都可在已登录的页面内 `fetch`（自动带 Cookie）或通过浏览器网络面板读取，不需要老师额外安装 Python 依赖；若你的环境有终端 + Python/Playwright，可选更稳的脚本方案（§9 方式 B）。

---

## 1. 启动指令（复制给 WorkBuddy）

### 1.1 首次开始（通用）

```text
你是我的继续教育学习执行助手。请先完整阅读附件《WorkBuddy开发文档.md》，然后严格按文档操作。
我不需要运行任何学习软件，你直接用你自身的浏览器自动化/电脑操作能力完成学习。

现在请按顺序：
1) 用一句话问我：这次学哪个模块（① 公需课/专业课 ylxue　② 教师教育网 qlteacher　③ 暑期研修 smartedu　④ 灯塔党建 dangjian）、学习网址是什么（不知道就给默认网址）、界面语言/偏好（如是否静音、遇到考试选自动还是暂停等我）。
2) 打开 Edge 或 Chrome 进入该网址，把浏览器窗口留给我，提醒我在窗口里手动登录（我不需要告诉你密码，你也不要索取或填写账号密码）。
3) 我登录后你说「已检测到登录」，然后执行文档 §7 的【登录后自检】，把自检报告先发我一份。
4) 自检通过后按对应模块流程（§4/§5/§6/§6B）开始学习；每完成一门/一个活动或每 5 分钟汇报一次进度。
5) 全部完成后按 §10 输出完成报告，并保存学习记录与适配记录（§8.4）。

硬性规则：手动登录；固定 1.0× 静音播放（绝不倍速）；不得重复提交试卷/重复上传；遇到人脸识别、监考、作业/资源下载等人工项就停下来告诉我；浏览器窗口保持打开；平台状态以网站显示为准。
```

### 1.2 继续上次 / 每年再用

```text
请阅读《WorkBuddy开发文档.md》和我的学习记录文件（若存在：学习记录/适配记录.md 与 学习记录/进度.md），按上次记录的网址、规则和进度继续。先做【登录后自检】（§7），确认平台有没有改版/换年度；有变化按 §8 自主适配并告诉我改了什么；然后继续未完成的部分。
```

---

## 2. 四个模块速查

| 模块 | 默认/常用网址 | 学时/完成判定（以平台为准） | 典型节奏 |
|---|---|---|---|
| ① 公需课 / 专业课（ylxue 插件平台） | 昌邑 `http://www.wfgyxx.cn/`；坊子 `https://www.fzqwdx.net/`；潍坊其它区县同类站点 | 培训班进度 100% / 课时列表标「已学完」 | 极速模式可几秒到几分钟学完 1 课时（平台记为已学完才有效）；失败自动回退 1× 原速 |
| ② 教师教育网（qlteacher） | `https://yxjc.qlteacher.com/project/{项目编号}/lesson/learn`（每年项目编号会变，如 `cz2026`） | 课程列表状态 `lessonLearnStatus.status ∈ {1,2}`（1 已完成 / 2 超时完成） | 视频按视频本身时长 1× 播放；图文/文档/链接由页面组件计时上报；考试自动/人工 |
| ③ 暑期研修（smartedu） | `https://basic.smartedu.cn/training/2026jjsqpx`（短名 `{年份}jjsqpx`，换年换网址） | 每个模块「已认定学时 ≥ 模块上限」（2026 年 5 模块共 10 学时） | 只播凑够学时缺口的视频片段，1× 原速，约 40~50 分钟/学时 |
| ④ 灯塔党建（dangjian） | 灯塔-党建在线在线班级页，如 `https://dywlxy.dtdjzx.gov.cn/online-class/class-detail?id=...` | 在线班级课程全部学完 / 平台总进度完成 | 手动登录后按课程顺序 1× 静音播放，已学课程自动跳过，断点续学 |

> 界面入口说明：教师教育网和暑期研修**没有「学习模式」**选项（不能极速），只有公需课/专业课模块才有极速/正常模式。

---

## 3. WorkBuddy 执行总则（所有模块必须遵守）

1. **手动登录**：只负责打开页面、必要时点开登录入口，账号/密码/协议勾选/滑块/短信/扫码全部由老师本人在浏览器完成；任何情况下不索取、不记录、不猜测老师的账号密码。
2. **一次只学一个模块**，同时只保持一个学习页面；不要并发开多个视频/多标签同时刷课，也不要频繁刷新提交。
3. **固定 1.0× 原速、静音**（`video.playbackRate = 1.0`、`video.muted = true`）。暑期研修有倍速反作弊（>1.2× 会被强制暂停并重置为 1×），教师教育网我们也固定按 1.0× 稳妥执行；只有 ylxue 允许按 §4.3 的极速策略。
4. **以平台状态为准**：本地只看「平台返回的完成状态/进度/已学完标记」，不要因播放器显示 ended 就当作完成。
5. **保持学习页面可见/活跃**：学习时不要最小化/关闭浏览器；不要切走页面让它休眠；可注入 §9.3 的防后台暂停脚本（若工具支持）。
6. **所有点击先看可见性与文字**：只点「可见 + 文字匹配」的元素；弹窗/遮罩先关再继续；找不到就记录原始页面快照，不要乱点。
7. **失败处理有上限**：同一步骤连续失败 3 次即停下，保留现场（当前 URL、页面文字摘要、报错）并报告老师；不要死循环重试，不要重复交卷/重复上传。
8. **留痕**：每一步关键操作写日志；结束时保存三份东西（§8.4）：`适配记录.md`、`进度.md`、完成报告。
9. **人工项不硬闯**：人脸识别、结业考试监考、作业/任务、资源下载类必学活动等，记下来告诉老师手工完成，其余自动项继续或收尾。
10. **未知页面先探测再动手**：页面结构/接口与本文档不符时，按 §8 探测适配；不要凭猜测批量点击。

---

## 4. 模块一：公需课 / 专业课（ylxue 插件平台）

### 4.1 平台特征与识别

- 主站是 Vue 单页应用（如昌邑 `www.wfgyxx.cn`、坊子 `www.fzqwdx.net` 及潍坊其它区县同类平台）。
- 「学习中心 / 我的课程 / 播放页」通常嵌在 `plugservice-v3.ylxue.net`（或含 `plugservice` + `ylxue`）的 iframe 里。
- 判定特征（满足任一即本平台）：
  1. 任意 iframe 的 URL 同时包含 `plugservice` 和 `ylxue`；
  2. 页面 URL 含 `wfgyxx` 或 `ylxue`（昌邑/坊子等；换新地区可看页面是否有同类 iframe）；
  3. 页面有登录框 iframe + 学习中心卡片「学习进度 xx%」「查看课程 / 开始选课 / 继续选课」。

### 4.2 页面与操作路径（老师已登录后）

1. 打开主站网址 → 等 iframe/登录框加载完。若未登录/登录框可见，请老师手动登录（图形验证码/短信/扫码均可）；登录成功后进入**学习中心**。
2. **学习中心**：识别培训班标签页（`专业课`、`公需课`、`选修课`…可能还有年份筛选）。若页面有年份筛选，选当前年份；不要在历史年份空点。
3. 培训班卡片：读每张卡片的「学习进度 xx%」与按钮文字：
   - `查看课程 / 进入学习 / 去学习 / 查看培训班`：已选课，可直接进入；
   - `开始选课 / 继续选课 / 去选课 / 立即选课 / 开始报名 / 继续报名`：**尚未选课**——告诉老师需要先在页面手动选课（或按老师确认后进入选课流程，选课完成后回到学习中心）。
4. 进入某个未完成培训班 → 进入「我的课程」/课时列表（页面结构常见：`#listClasses .item` 课程项，`finished` 类表示已学完；文本也可能显示「已学完 / 已完成 / 已学习」）。
5. 逐课时进入播放页（`<video>` 原生播放器）。**已学完的课时直接跳过**，不要重复播。
6. 全部已选培训班都 100%（或无未完成课时）→ 本模块完成。若老师有考试/问卷，提示老师手动完成。

### 4.3 播放策略（仅本模块有两种模式）

- **极速模式（默认）**：目的只是让平台把课时标成「已学完」，不是看内容。
  1. 进入播放页先等视频就绪；将 video 静音并 `playbackRate = 1.0`；
  2. 该平台播放器脚本 `**/MyPlayer*.js` 里有「最后 2 分钟禁止向前拖动/快进」的前端限制。原程序做法是拦截该 JS 去掉限制，然后把 `video.currentTime` 直接设到 `duration` 触发 `ended`（等待最多约 20 秒检查页面/课时列表是否显示「已学完」）；
  3. **验证**：返回课时列表或刷新，确认该课时已变为「已学完」才算成功；若 20 秒内未标记完成，说明平台校验了真实观看或脚本拦截失效——**不要反复强跳**，立刻回退该课时为 1× 原速完整播放。
  4. WorkBuddy 若无法拦截 JS（纯浏览器操作模式）：可先尝试在控制台执行 `document.querySelector('video').currentTime = document.querySelector('video').duration - 0.5;` 触发结尾，再查平台是否记录；**未记录就回退 1× 播放**。不得尝试破解计费/加密，仅做页面内正常操作。
- **正常模式**：不跳转、不改播放器，1.0× 原速静音完整播放直到平台自动标「已学完」或视频结束并记录。
- 播放期间不要重复进入同一课时；若视频停在暂停态且页面未推进，先点播放（按钮文字：`播放 / 继续播放 / 开始播放` 或视频中央大播放按钮），仍不行再刷新该课时一次。

### 4.4 登录后自检（本模块）

- [ ] URL/iframe 命中 §4.1 特征（记录实际 iframe 域名），页面出现「学习中心」或培训班卡片；
- [ ] 能看到当前年份/培训班类型标签，且至少有一个培训班卡片；记录各培训班名称、学习进度、按钮文字（查看课程/开始选课）；
- [ ] 能进入「我的课程」并看到课时列表（记录条数、已学完数量）；
- [ ] 随便点开一个**已学完**课时的播放页（或未完成课时，只要不破坏进度），确认存在 `<video>`，记录其 `duration` 与页面按钮文字（播放/暂停/进度）；
- [ ] 判断：页面结构与上文一致 → 直接用默认规则；若某一步找不到元素 → 记录快照并按 §8 适配。

### 4.5 常见异常

| 现象 | 处理 |
|---|---|
| 登录框在 iframe 内，主页面看不到 | 在 iframe 中找账号/密码/验证码输入与登录按钮；仍不显示就请老师换用扫码/短信登录，或点页面登录入口 |
| 卡片只有「开始选课」没有「查看课程」 | 本年度未选课：请老师手动选课（或确认后协助选课），选完点「继续学习/进入学习」 |
| 课时播完但列表仍是「未学完」 | 平台未记录：正常重播一次；仍不行标记该课时待人工，继续其它课时 |
| 选项/课程含「考试」「作业」「问卷」 | 提醒老师人工处理；不要自动乱选（除老师明确授权自动答题） |
| 极速强跳后未标记 | 回退 1× 原速；整个流程不要依赖极速 |

---

## 5. 模块二：教师教育网（qlteacher）

### 5.1 入口与项目编号

- 老师提供的「我的课程」页完整网址，形如 `https://yxjc.qlteacher.com/project/cz2026/lesson/learn`；**项目编号每年会变**（如 `cz2026` → 下一年的新编号），从网址路径 `/project/{projectId}/` 解析，不要写死年份；有的在 `/pre-project/{id}` 或 query `?projectId=`。
- 播放页域名通常为 `player.qlteacher.com/learning/{token}`（token 由接口动态返回，不写死）。

### 5.2 接口速查（全部在**已登录页面内** `fetch`，自动带 Cookie）

| 用途 | 方法与路径（相对当前页域名） | 说明/关键字段 |
|---|---|---|
| 我的课程 | `GET /api/lesson/lessons/my?projectId={projectId}` | 返回树/多层嵌套，递归找带 `id/name/lessonLearnStatus` 的课程对象；`lessonLearnStatus.status`：`-1` 未学习、`0` 未完成、`1` 已完成、`2` 超时完成；成功判定 `code=200`（`401` 表示未登录/失效） |
| 取学习地址 | `GET /api/lesson/learning/url?projectId={projectId}&lessonId={lessonId}` | `data` 即播放地址 `https://player.qlteacher.com/learning/{token}` |
| 课程结构 | `GET /api/learning/{token}/course` | sections/courseSessions 里含活动列表（类型、是否必学、状态、学时、弹题）；活动是否完成看返回结构中的 status/finished 字段（以接口返回为准） |
| 活动详情 | `GET /api/learning/{token}/activity/{activityId}` | `actToken`、`studyTime`（要求学时/秒）、`duration`（已学秒）、`examItems`（题目）、`actStatus` 等；**完成判定看 `actStatus`/对应完成字段，不单看 duration** |
| 计时上报 | `PUT /api/learning/{token}/duration/{video｜doc｜txt｜link}/{activityId}/{actToken}/{秒数}` | 一般由页面组件自己上报；`-1` 为结算请求（尽量让页面组件上报，WorkBuddy 不要伪造时长） |
| 交卷 | `POST /api/learning/{token}/test`，body `{token, activityId, answers:[{questionId, answer}]}` | `answer` 为选项 id（多选用英文逗号连接）；响应 `data.actStatus` 判是否通过，`data.answers` 会返还 `rightAnswer`（逗号分隔的正确选项 id） |

> 页面组件：`app-video-local`（原生 `video#local_player`）/`app-learning-video`/`app-learning-txt`/`app-learning-doc`/`app-learning-test`/`app-learning-video-question`（视频弹题）/`.ant-modal`（报错弹窗）。页面结构变化时这些是定位锚点。

### 5.3 主流程

1. 打开课程页 → 页面若跳到登录域名/接口返回 401/403：请老师手动登录（扫码/验证码/密码均可），WorkBuddy 每 2 秒检查一次登录态（`lessons/my` 返回 code=200 即已登录），登录后自动继续。
2. `lessons/my?projectId=` 拉课程清单：过滤停用/不可学（`allowLearn === false`，或 `allowView === false` 且未允许学习）后，**待学 = 状态不在 {1,2} 的课程**；打印全部课程名与状态（已完成/超时完成/未完成/未学习）。
3. 逐门进入待学课程：
   - 调 `learning/url` 拿播放地址 → 打开 → 等 `course` 接口返回（最多约 18 次×1s）。
   - 收集课程内活动，筛出**必学且未完成**的活动（若课程未设必学但课程未完成，学所有非 plus、非作业/任务的未完成活动）。做不了的活动（`homework`/`assignment`）跳过；`resource` 资源下载类通常不是必学，跳过并提示。
   - 逐个活动学习（见 5.4~5.6）；完成后刷新 `course` 状态，统计 `done/total`，全完成则本门完成，继续下一门。
4. 全部课程已完成（状态 1/2）→ 按「监测新课」：每隔设定时间（默认 10 分钟；老师可选 5/10/30 分钟/1 小时/关闭）重新拉课程列表，**出现新课程/新课次/未完成课程就继续学**；老师喊停或选择关闭才结束。

### 5.4 视频活动

- 固定 1×、静音；页面组件自行上报时长（每秒 1 次，间隔由 `updateDurationInterval` 决定），WorkBuddy 只负责：让视频持续播放、处理弹题/弹窗、周期检查完成状态。
- 页面状态读取：找 `video` 的 `currentTime / duration / paused / ended / readyState / playbackRate / muted`；若暂停/速率异常则 `muted=true; playbackRate=1; play()`。
- **视频弹题**（`app-learning-video-question` 或页面出现题目）：题目数据里通常带选项 `right: true` 标记 → 优先按 `right` 勾选并提交；失败则按轮换组合重试（单选逐次换项；多选先全选再递减）；仍失败尝试题目弹窗的关闭/跳过按钮。
- **报错/提示弹窗**（文字含「出错了 / 记录学习进度失败 / 请刷新」等，`.ant-modal`）：点弹窗里的确定/我知道了/刷新类按钮，等 2~3 秒后重查活动详情；若已达标即完成，否则重新驱动播放。
- 视频自然结束但平台未达标（要求学时 > 视频长度）：每隔约 30 秒从头重播继续累计。
- 每 6 秒查一次 `activity/{id}`；若 45 秒没有任何进展（`currentTime` 不动），重载活动页一次；累计 3 次仍不动 → 跳过该活动，下一轮再试，并在报告里说明。

### 5.5 图文 / 文档 / 链接（timed 类）

- 打开活动后保持页面在前台，让页面组件自己计时上报；每 6 秒查一次 `activity/{id}` 是否达标；
- 连续 36 秒 `duration` 不增长 → 重载该活动页（最多 4 次）；仍不增长跳过并告知；不要手动伪造上报时长。

### 5.6 考试 / 测试（可配置自动或人工）

- 老师偏好：`自动作答`（默认）或 `人工完成（遇考试暂停）`——若选人工，则打开考试页后停下等老师提交，再继续后续活动。
- 自动作答优先级（从可靠到兜底）：
  1. **上次交卷返回的 `rightAnswer`**（响应 `data.answers[questionId].rightAnswer`，逗号分隔选项 id）→ 直接按它重新提交；
  2. 题目数据自带选项 `right: true` 标记；
  3. 本地题库 / AI（若 WorkBuddy 自己作答，按你的知识判断单选/多选；不得联网搜索作弊，如平台禁止则不使用外部搜索）；
  4. 轮换猜测：单选按尝试次数轮换选项；多选先全选，后续逐次减少。
- 最多提交 **5 次**；通过后（`actStatus` 达标）再做下一活动；5 次仍未通过或接口没返回题目且页面也识别不到题目 → 转人工等待（最长等 40 分钟或老师回来），不要无限重交。
- **接口没返回题目时走页面 DOM 兜底**：在 `app-learning-test`（找不到则整页）找题目块：题干 + 单选/多选选项（通常是 `label` 包 `input[type=radio/checkbox]` 或同 `name` 分组）；勾选后点「提交 / 提交试卷 / 交卷」并处理「确定/确认」弹窗；失败时找「重新答题 / 再答一次 / 重做」重来，同样最多 3~5 次。
- 注意：平台可能返回「已考试但未通过」标记，务必以交卷响应/刷新后 `course` 的完成状态为准；不要重复提交已通过的试卷。

### 5.7 登录后自检（本模块）

- [ ] 网址含 `/project/{id}/lesson/learn`，解析出 `projectId`（记录实际值，如 `cz2026`）；
- [ ] 页面内 `GET /api/lesson/lessons/my?projectId={id}` 返回 `code=200`，能解析出课程数组；记录课程总数、每门状态（已完成/超级完成/未完成/未学习）与字段名；
- [ ] 抽查一门待学课程：`learning/url` 返回的播放地址形如 `/learning/{token}`，且 `GET /api/learning/{token}/course` 返回活动列表（记录活动类型分布：video/teletext/doc/exam…）；
- [ ] 抽查一个活动：`GET /api/learning/{token}/activity/{id}` 能读到 `studyTime`/`duration`/`actStatus`；
- [ ] 页面能找到 `<video>` 或计时/测试组件（记录实际 DOM 锚点 class）；
- [ ] 判断：以上字段都在预期内 → 用默认规则；缺失/改名字段 → 按 §8 适配并在自检报告写明。

### 5.8 异常与年度适配

| 现象 | 处理 |
|---|---|
| 换了新一年，网址是 `/project/cz2027/...` | 直接解析新 `projectId` 使用，无需改任何规则；把新网址记进适配记录 |
| `lessons/my` 404/字段变了 | 在已登录页面读取当前网络请求（或 `performance.getEntriesByType('resource')` 过滤 `/api/lesson`），找新接口/新字段；解析树里带 `id/name` + 学习状态的节点 |
| 课程状态一直是未完成，但视频播完 | 以 `activity` 的完成状态为准；检查是否还有必学活动（图文/考试/文档）未做，或视频要求学时未满需重播 |
| 图文不计时/停滞 | 保持页面前台；重载；仍不行提示老师手动打开该页停留，或用文档 §9.3 保活注入 |
| 弹题总失败 | 优先用返回的 `rightAnswer` 再提交；仍不过关闭弹题/跳过，记录题目标题给老师 |
| 接口 401/403 或跳登录 | 登录态失效：停下请老师重新登录，再继续当前课程 |

---

## 6. 模块三：暑期研修（smartedu，国家中小学智慧教育平台）

### 6.1 专题网址与短名

- 网址形如 `https://basic.smartedu.cn/training/{short}`；2026 年默认 `https://basic.smartedu.cn/training/2026jjsqpx`，短名规律 `{年份}jjsqpx`。
- 解析：截取 `/training/` 后的字母数字串即短名；只接受这种专题页网址（`/teacherTraining/courseDetail?...` 不是专题入口）。
- 每年换网址：直接把新网址给 WorkBuddy，或按 §6.9 自动探测。

### 6.2 公开静态数据（**无需登录**，公开 CDN，可先用 curl/urllib 拉；带浏览器 UA）

| 数据 | URL（基址 `https://s-file-1.ykt.cbern.com.cn`，备用 `https://s-file-2.ykt.cbern.com.cn`） | 关键字段 |
|---|---|---|
| 专题信息 | `/teach/api_static/trains/{short}.json` | `train{id,title,max_period,period_conversion_ratio,…}`、`train_phase_list[{id,title,period_hour_limit,total_period_hour,sort_number}]`、`train_course_ids`。不存在/下线返回 403 |
| 课程列表 | `/teach/api_static/trains/{short}/train_courses.json`（或 `/trains/{train_id}/train_courses.json`） | 数组：`course_id,title,status(1启用/0停用),phase_id(可空),max_period("2"/"-1"),period(秒),sort_number` |
| 课程资料 | `/teach/s_course/v2/business_courses/{courseId}/course_relative_infos/zh-CN.json` | `library_id`、`course_detail.activity_set_id` |
| 活动/视频树 | `/teach/s_course/v2/activity_sets/{activity_set_id}/fulls.json` | `nodes`（子节点 `child_nodes`）→ `node_type=="activity"` → `relations.activity.activity_resources[]`：取 `resource_type=="video"`，`resource_id`、`study_time`（秒，清单时长）、`video_extend.title`、兜底 `video_extend.files[].duration` |

### 6.3 学时认定规则（必须理解，决定要播多久）

- 独立课程：`已认定学时 = min(该课已学习学时, 课程上限 cap)`；`cap = ti`。
  - `ti` 计算：`max_period >= 0 ? max_period : floor(period / 2700 * 10) / 10`。
- 阶段（phase）：`pool = Σ min(子课已学习, 子课ti)`，`已认定 = min(pool, 阶段上限 period_hour_limit)`。
- 总上限 `total_cap = train.max_period >= 0 ? max_period : Σ cap`。
- 2026 实测：5 模块共 10 学时：大力弘扬教育家精神 2、数智素养提升 3、科学素养提升 1、心理健康教育能力提升 1、学科教学能力提升 3（阶段，含 7 门子课，子课 ti≈12.1/11.4/4.4/7.7/25.4/28.3/10.0）。
- 结论：**只学每模块「缺口 = 上限 - 已认定」所需的部分即可**，不用看完所有 841 个视频。

### 6.4 学习进度读取

- **接口法（首选）**：打开培训主页（`https://basic.smartedu.cn/training/{short}`）时，页面会发请求：
  `GET /users/{uid}/trains/{train_id}/courses_period/actions/list`（域名同 basic.smartedu.cn 或接口域，以页面实际请求为准）
  → 响应 `{code:0, data:{course_id: 已学习学时}}`（`data` 可能为空 `{}`/`[]`/`null` → 视为该课 0 学时；错误码 500 等不能当 0）。
  WorkBuddy 可直接在已登录页面内 `fetch` 该接口（需带登录 Cookie，路径从页面网络里取实际 URL），或监听页面加载时的响应。
- **DOM 兜底**：培训主页课程卡片（`div[class*="index-module_box_"]`）文本含 `已学习 x`（x 为数字，按课程标题最长匹配对应课程）。

### 6.5 学习页与播放控制

- 学习页 URL 直接构造可用：
  `https://basic.smartedu.cn/teacherTraining/courseDetail?courseId={courseId}&tag={URL编码(专题标题)}&channelId=&libraryId={libraryId}&resourceId={resourceId}`
- 若被重定向：找并点击「开始学习 / 继续学习」按钮，跟踪新打开的标签页；培训主页有「立即报名」时先点它并确认弹窗（关闭问卷类弹窗）。
- **倍速反作弊**：播放中平台每秒检测，`playbackRate > 1.2` 或实际推进速率 >1.2× → 自动暂停并重置为 1×。所以固定 `muted=true`、`playbackRate=1.0`，不要快进/改倍速。
- 播放策略：进入模块内未达标视频，选清单时长最长的开始；读取 `<video>` 状态，按缺口只观看所需片段（可计算 `planned` 秒），到点暂停并回培训主页核对学时；未入账再补。
- 进度读取时机：目标学时很小（如缺口 0.1 学时）时，不要一次播完整个视频；分段播放 → 暂停 → 回培训主页核对已认定学时 → 决定是否继续。

### 6.6 页面弹窗/提示（必须自动处理）

- 开始播放后常有学习提示弹窗，按钮文字 **「我知道了」（兼容「知道了」）**；容器常见 `.ant-modal / .ant-modal-root / .fish-modal / div[role="dialog"] / .el-dialog / .el-message-box / .layui-layer`。播放/等待期间每 0.5~1 秒检查并点击一次。
- 页面可能提示：未登录/请先登录、未解锁/暂未开放、非培训面向对象、需完善个人信息、未到开课时间、判定为异常 等：把文本原样记进日志并按下表处理（登录失效→等老师手动登录；锁定/异常→告知老师，换下一个模块或结束）。
- 原生 alert/confirm 对话框自动点「确定」；但不要点与汇款/上传/提交学习结果无关的危险按钮。

### 6.7 学习循环与看门狗（简化版，供 WorkBuddy 执行）

1. 读进度 → 计算各模块 `need = cap - 已认定`；`pending` = 未完成模块。
2. 取一个未完成模块：候选视频按列表时长降序（跳过已看完/无法播放的），进入学习页 → 等 `<video>` 就绪（`readyState>=1 && duration>1`）→ 取 `currentTime t0` 与 `duration d`：
   - 已 `ended` 或 `t0 >= d-2.5` → 跳过；
   - `want = min(d - t0 - 0.8, 计划秒数 - 已看秒数)`，若 `want < 5 秒` 跳过该视频。
3. 播放监控循环（每 ~0.65 秒）：
   - 处理「我知道了」弹窗；检查登录/锁定提示；读 video 的 `t/d/paused/ended`；
   - 正常推进累计 `advance`（只统计合理增量，跳变/拖动不计）；到达 `want` → 暂停、等 1~2 秒 → 结束本段；
   - 暂停态（非用户暂停）每 2~3 秒尝试 `play()`；暂停 75 秒不动或播放 80 秒不动 → 判 `stalled`，换下一个视频或稍后重试；
   - 总超时 `(目标秒数/1.0)*1.9 + 240` 秒。
4. 一段结束后回培训主页重读进度：若已认定增加 → 记下本次「观看秒数/入账学时」比值（约 2700 秒/学时 是常见起点），继续补缺口；若未增加，同视频重试，连续 3 次无增长 → 跳过该模块并记日志；连续 10 次整体失败 → 报告老师。
5. 所有模块 `已认定 ≥ 上限-0.005` → 完成（或达到老师要求的学时目标）。

### 6.8 登录后自检（本模块）

- [ ] 已打开 `https://basic.smartedu.cn/training/{short}` 且不在登录页（URL 不含 `/login|/sso|passport|/signin`；页面顶部无可见「登录/立即登录」按钮）；
- [ ] 专题静态数据可解析：`trains/{short}.json` 与 `train_courses.json` 返回正常；记录 `train_title`、`total_cap`、模块数、视频总数（2026jjsqpx 应为 5 模块 / 841 视频 / 10 学时）；
- [ ] 进度来源可用：能拿到 `courses_period/actions/list` 响应，或 DOM 兜底能解析出各课「已学习 x」；记录 5 个模块的「已认定 / 上限」与剩余缺口；
- [ ] 抽查 1 个视频学习页（可只进入不播放，或测 5 秒）：页面存在 `<video>` 且 `duration > 1`；学习页 URL 参数构造成功；
- [ ] 弹窗处理文案检查：记录当前页面若弹提示弹窗时的按钮文案（预期「我知道了/知道了」）；
- [ ] 判断：以上通过 → 直接用默认流程；任何一项不符 → 按 §8 探测适配/提示老师（如换年未更新网址）。

### 6.9 年度换新（每年新专题）

1. 先问老师要今年专题网址；若拿不到，按规律自动探测：
   - 候选短名：`{今年}jjsqpx` → 去年 → 明年 → 前年…
   - 探测请求：`GET https://s-file-1.ykt.cbern.com.cn/teach/api_static/trains/{short}.json`（失败再试 `s-file-2`），HTTP 200 且含 `train.id` 才算存在；返回 403 表示该年专题不存在/未发布。
2. 探测到可用短名 → 新网址 `https://basic.smartedu.cn/training/{short}` → 用新网址重复自检（§6.8）；**不要沿用旧年的缓存数据**（学时记录按专题分开保存）。
3. 若某年短名不再符合 `{年}jjsqpx`：打开 `https://basic.smartedu.cn/` 培训频道或问老师从活动页复制最新培训链接；把新短名/新规律记入 `适配记录.md`。原程序对应常量：`SHORT_NAME_PATTERNS = ("{year}jjsqpx",)`、`TRAIN_URL_TMPL = "https://basic.smartedu.cn/training/{short}"`，可据此扩展。

---

## 6B. 模块四：灯塔党建（灯塔-党建在线）

### 6B.1 平台特征与识别
- 网址域名通常是 `dtdjzx.gov.cn`（如 `dywlxy.dtdjzx.gov.cn/online-class/class-detail?id=...`），页面是在线班级课程清单与视频播放页。
- 老师需先在浏览器里手动登录；登录态按账号单独保存，下次通常免登录。

### 6B.2 学习流程
1. 打开老师给的在线班级 / 课程详情网址，请老师在浏览器里手动登录。
2. 读取班级课程清单和平台总进度，已学完的课程跳过；按课程顺序逐个播放视频，固定 1.0× 静音。
3. 每学完一门核对平台状态；全部完成后按 §10 输出完成报告。本地断点进度写入 `数据/灯塔党建/`，中断后下次从断点继续。
4. 遇到人脸/监考/作业/资源下载等人工项停下告诉老师，其余自动项继续。

### 6B.3 登录后自检
```bash
python tools/selfcheck.py --module dangjian --url "<在线班级网址>"
```
自检报告正常（退出码 0）后再开始学习；异常按 §8 与 `ai/自愈手册.md` 处理。

## 7. 登录后自检协议（统一）

**触发时机**：老师完成手动登录后、开始任何学习前；以及中断后恢复、更换年份/网址后。

**步骤**：
1. 确认登录态（各模块判定见 §4.4 / §5.7 / §6.8）；
2. 读取并解析「课程/模块清单 + 当前进度」；
3. 抽查一个学习页 + 一个进度接口/兜底；
4. 对照本文档规则逐项判定：`通过` / `需要适配` / `需要人工`；
5. 输出自检报告（下文模板），**先发老师确认再开始长任务**；发现适配项按 §8 执行。

**自检报告模板**（WorkBuddy 直接填写输出）：

```markdown
### 学习自检报告
- 时间：2026-__-__ __:__
- 模块：① 公需课/专业课（ylxue） / ② 教师教育网（qlteacher） / ③ 暑期研修（smartedu）
- 入口：<实际网址>　项目编号/专题短名：<...>
- 登录态：通过 / 未登录（等待手动登录）
- 清单：共 __ 门/__ 模块，已完成 __，待学 __（记录关键字段/实际数量）
- 进度来源：接口 / 页面 DOM 兜底　是否可用：是/否
- 学习页抽查：<video> 可用（时长 __ 秒）/ 组件类型：video/txt/doc/exam
- 页面结构：与文档一致 / 有差异（列出差异）
- 适配结论：直接可用 / 已自动适配（列出变更，见适配记录）/ 需老师处理（列出项）
- 预计剩余学习量：__（如 3 门视频约 40 分钟 / 缺口 2.3 学时）
- 接下来我将：...
```

---

## 8. 自主更新与年度适配协议（关键能力）

> 核心：**自检发现差异时，先只读取证，再小步修改，然后立即复验并记录**；任何修改都不得越过 §3 的安全与合规边界（仍是本人已登录的正常页面操作）。

### 8.1 探测手段（浏览器内即可）

| 要查什么 | 怎么做 |
|---|---|
| 当前页面/iframe 结构 | 读取 `location.href`、所有 iframe 的 `src`、`document.title`、页面可见按钮/链接文字列表（取前 100 字内的文本） |
| 页面调用的接口 | `performance.getEntriesByType('resource').map(e=>e.name).filter(n=>n.includes('/api/'))`；或看 DevTools Network（若工具支持） |
| 接口是否仍可用 | 在同一已登录页面内 `fetch(url, {credentials:'include'})`（或等价方式），比较返回码/字段结构 |
| 最新文案/选择器 | 把页面候选按钮文字收集出来，按语义匹配：登录、查看课程、开始选课、继续学习、播放、下一节、提交、确定/我知道了、重新答题、已完成、已学完、已签到 |
| 换年/新入口 | 读官网导航/培训列表中的培训链接；用候选短名探测公开静态接口（§6.9） |

### 8.2 按场景的适配决策表

| 场景 | 探测 | 适配动作 | 复验 |
|---|---|---|---|
| 暑期研修换年 | 访问新 `/training/{short}`；探测 `trains/{short}.json`（s-file-1→s-file-2） | 用新网址/新短名；不读旧年数据 | 新自检 §6.8 全项通过 |
| 研修进度接口路径/参数变化 | 在培训主页网络记录里找含 `courses_period` 或返回 `course_id→学时` 的请求 | 复用该实际 URL + 页内 fetch；字段包装按 `{data:{...}} / 列表 [{course_id, period/...}]` 灵活解析；仍不可用走 DOM「已学习 x」兜底 | 能算出 5 个模块进度 |
| 研修静态数据字段变化 | 对比 `trains/{short}.json`、`train_courses.json`、`fulls.json` 实际返回 | 按语义找 train/phase/课程/节点/`activity_resources`(resource_type=video, study_time)；找不到就保留原数据并告诉老师 | 模块数/视频数与页面一致 |
| 教师教育网换年度项目 | 读新网址 `/project/{id}/...` | 直接用新 `projectId`，无需改规则 | `lessons/my` code=200 |
| 教师教育网接口路径/字段变了 | 登录后看页面网络请求 `/api/lesson*`、`/api/learning/*` 新路径；看课程列表节点字段 | 改用实际路径；课程收集按「含 id+name+学习状态」的节点识别；活动完成判定以接口状态字段为准 | 抽一个待学课程走通到 activity 状态/视频页 |
| 公需课换地区/域名/iframe | 看 iframe 是否 `plugservice`+`ylxue`；看页面是否有培训班卡片/学习进度文案 | 按页面文字定位按钮；更新域名关键字（仅写进自己的适配记录/规则） | 能列出培训班+进入课时列表 |
| 极速模式失效（播放器脚本改名/去限制失效） | 强跳到结尾后回列表看是否标「已学完」 | 放弃极速该课时，改 1× 原速完整播放 | 课时最终变「已学完」 |
| 按钮/文案改了（如「我知道了」变「知道了」） | 收集弹窗内按钮文字 | 按语义候选文字（见下）匹配；记录实际文案 | 弹窗可关闭且视频推进 |
| 平台新增活动类型 | 读课程/活动类型字段 | 未知类型：记录类型名并跳过（不要卡死）；必学未知类型 → 报告老师 | 其余活动正常推进 |

**通用文案候选池**：
- 登录：`登录 / 登 录 / 立即登录 / 马上登录`
- 学习入口：`学习中心 / 我的课程 / 我的学习 / 继续学习 / 开始学习 / 进入学习 / 查看课程 / 去学习 / 查看培训班`
- 选课：`开始选课 / 继续选课 / 去选课 / 立即选课 / 开始报名 / 继续报名 / 立即报名`
- 播放：`播放 / 继续播放 / 开始播放 / 点击播放`
- 弹窗确认：`我知道了 / 知道了 / 确定 / 确认 / 好的 / 关闭 / 稍后再说 / 不再提示`
- 考试：`提交 / 提交答案 / 提交试卷 / 交卷 / 完成答题 / 确定 / 确认 / 重新答题 / 再答一次 / 重做 / 重考`
- 状态：`已学完 / 已完成 / 已学习 / 已观看 / 100% / 已签到 / 今日已签到 / 已完成阅读`

### 8.3 修改后复验要求

- 任何适配（新网址、新接口、新选择器、新模式）都必须：**单点验证 → 通过后才继续批量**。例如：新接口先读通 1 门课程，再学 1 个活动，确认平台状态真的变化，再继续全部。
- 适配失败 3 次 → 停止该模块，把「原始页面结构 + 已尝试的方案 + 失败信息」整理给老师（或下次给开发者/其 WorkBuddy）。
- 绝不为了绕过报错去伪造计时上报、重复交卷、修改页面之外的平台数据。

### 8.4 必须保存的本地记录（建议放桌面 `继续教育学习记录/` 或当前工作区）

1. `适配记录.md`（自主更新核心，逐年累积）：
```markdown
## 2026-12-23
- 模块：smartedu　专题：2026jjsqpx（train_id=..., 5 模块/841 视频/10 学时）
- 入口：https://basic.smartedu.cn/training/2026jjsqpx
- 进度接口：<实际请求路径>（可用）
- 视频页就绪/弹窗文案：<video> 正常；按钮「我知道了」
- 本次适配变更：无 / 列出（旧→新）
- 下次注意：...
```
2. `进度.md`：本次已学课程/活动、剩余缺口、暂停位置（防止中断后重头来）。
3. 完成报告（§10.2）。

---

## 9. WorkBuddy 执行方式（三选一，按你的工具能力）

### 方式 A：浏览器自动化 / 电脑操作（首选，零安装）
- 用你自带的浏览器操作能力打开 Edge/Chrome（不要用无痕临时窗口，否则老师每次都要重登）；打开目标网址，把窗口留给老师手动登录。
- 登录后通过页面快照/可执行 JS/网络监听读取页面与接口；按 §4/§5/§6 驱动页面（点按钮、播放/暂停视频、处理弹窗）。
- 多 iframe 页面（ylxue）：务必在对应 iframe 内操作，不要只在顶层文档找元素。
- 视频播放时保持在前台；WorkBuddy 的每一步操作之间可等待几秒再读取状态，避免高频轮询。

### 方式 B：本地 Playwright 脚本辅助（WorkBuddy 有终端 + Python/playwright 时更稳）
仅当环境已具备 Python 与 Playwright 时使用；不要求老师安装本软件。最小骨架：

```python
# 以 Edge 持久资料启动，老师手动登录一次后会话保留
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    ctx = pw.chromium.launch_persistent_context(
        user_data_dir=str(Path.home() / "Desktop" / "继续教育学习记录" / "browser_profile"),
        channel="msedge", headless=False, no_viewport=True, locale="zh-CN",
        args=["--autoplay-policy=no-user-gesture-required", "--start-maximized"],
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://basic.smartedu.cn/training/2026jjsqpx")
    page.wait_for_timeout(3000)
    # 这里留时间给老师手动登录；然后用 page.evaluate 读状态、page.locator 点按钮/视频
    # 结束后不要强关浏览器，或按需 ctx.close()
```

要点：
- 所有接口都在 `page.evaluate`（页面上下文）里 `fetch`，自动带登录 Cookie；不要自己拼 token/鉴权头。
- 传入 `add_init_script` 屏蔽页面隐藏检测（见 §9.1），避免切换窗口/最小化时视频暂停。
- 播放控制与状态读取都用 `page.evaluate`（视频可能位于主框架或 iframe，逐 frame 查找）。
- 启动前确认 playwright 已安装并已带浏览器驱动（`python -m playwright --version`）；失败则退回方式 A，不要让老师装环境。

### 方式 C：如果手头有原程序源码包（可选参考）
源码包「继续教育自动学习工具」只是**参考实现/规则来源**，任务本身不需要运行它。对应文件：
- ylxue：`core/site_ylxue.py`（页面 JS、极速模式 `MyPlayer*.js` 补丁、流程）
- qlteacher：`core/site_qlteacher.py`（接口表、弹题/考试/监测新课）、`core/engine.py`
- smartedu：`core/smartedu/discover.py`、`engine.py`、`progress.py`、`state.py`
- 规则与配置：`core/rules.py`、`core/config.py`；数据目录 `数据/`（不携带 `browser_profile`）

### 9.1 通用页面内 JS 片段（方式 A 的控制台/B 的 evaluate 均可用）

```javascript
// 1) 防后台暂停（页面注入；Playwright 用 ctx.add_init_script 对全部新页面与 iframe 生效）
(() => {
  for (const [k, v] of [['hidden', false], ['visibilityState', 'visible'],
                        ['webkitHidden', false], ['webkitVisibilityState', 'visible']]) {
    try { Object.defineProperty(document, k, { get: () => v, configurable: true }); } catch (e) {}
  }
})();

// 2) 读取页面所有 <video>（多 iframe 时在每个 frame 内执行）
Array.from(document.querySelectorAll('video')).map(v => ({
  t: v.currentTime, d: v.duration || 0, paused: v.paused, ended: v.ended,
  rate: v.playbackRate, muted: v.muted, ready: v.readyState
}));

// 3) 静音 1.0x 播放
(() => { const v = document.querySelector('video');
  if (v) { v.muted = true; v.playbackRate = 1.0; v.play().catch(() => {}); } })();

// 4) 点击可见文字匹配的弹窗按钮（优先 BUTTON）
(() => {
  const clean = s => (s || '').replace(/\s+/g, '');
  const vis = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 2 && r.height > 2 && s.display !== 'none' && s.visibility !== 'hidden'; };
  const names = new Set(['我知道了', '知道了', '确定', '确认', '好的']);
  for (const el of document.querySelectorAll('button')) {
    if (vis(el) && names.has(clean(el.innerText))) { el.click(); return clean(el.innerText); }
  }
  return null;
})();

// 5) 页面内读取进度/接口（以暑期研修进度为例，URL 用页面网络里实际抓到的完整路径替换）
// fetch(progressUrl, { credentials: 'include' }).then(r => r.json())
```

---

## 10. 完成判定与报告

### 10.1 完成标准（四模块分别判定）

| 模块 | 完成标准 |
|---|---|
| 公需课 / 专业课 | 所有已选培训班进度 100%；或老师指定目标课时全部显示「已学完」；如有考试/问卷，提醒老师人工完成 |
| 教师教育网 | `lessons/my` 全部课程 `lessonLearnStatus.status ∈ {1,2}`；或每门 `course` 所有必学活动已完成（`finished`/活动状态达标）；如开「监测新课」则持续轮询直到老师叫停 |
| 暑期研修 | 每个模块 `已认定学时 ≥ 模块上限 - 0.005`（2026 年即总认定 10/10 学时）；或达到老师指定的学时目标（如只学某几个模块） |
| 灯塔党建 | 在线班级课程全部学完（平台总进度完成，或所有课程状态已完成）；如有考试/人工项提醒老师处理 |

### 10.2 学习完成报告模板

```markdown
### 继续教育学习完成报告
- 模块：____　网址/项目编号/专题短名：____
- 开始 ~ 结束时间：____ ~ ____
- 结果：已完成 / 部分完成（原因）
- 学习明细：完成 __ 项，跳过 __ 项，需人工 __ 项
  - <课程/模块>：完成（学时 x/y 或 状态已完成）
  - ...
- 本次自适应变更：无 / （列出）
- 需老师人工处理：<人脸/监考/考试人工模式/资源下载/... 或 无>
- 本地记录已保存：适配记录.md、进度.md、完成报告
```

---

## 11. 边界与已知限制

1. **只能由本人使用**：登录、人脸、验证码、协议勾选必须本人完成；不保存账号密码到任何文件。
2. **不绕过平台反作弊**：暑期研修检测倍速（>1.2× 自动暂停并重置 1×），必须 1.0×；教师教育网也不使用倍速；不伪造计时上报、不批量重复交卷。
3. **人工项**：人脸识别、结业考试/监考、作业、资源下载类必学活动、需付费/特殊权限的课程，程序/WorkBuddy 不处理，转人工。
4. **页面改版**：自适应优先改规则/接口路径/文案，不改平台数据；适配失败要在报告里明确写出遇到的原始页面信息。
5. **耗时**：真实观看按 1× 计算，1 学时约 40~50 分钟；请保证电脑不休眠、网络稳定、学习窗口不被关闭。
6. **每年变化**：教师教育网项目编号每年从新网址自动解析；暑期研修按年度短名探测；若短名规则改变，需要老师提供最新专题网址（WorkBuddy 会记录到适配记录）。
7. **不要并发**：同一账号不要同时用本助手 + 传统软件/多设备学习，避免状态冲突或重复记录。

---

## 12. 附录

### 12.1 关键常量速查（供实现对齐/排查）

| 项目 | 值 |
|---|---|
| 统一播放速率 | 1.0×（禁止倍速；暑期研修 >1.2× 触发反作弊暂停） |
| 公需课极速 | 拦截 `**/MyPlayer*.js` 去掉「最后 120 秒禁止向前跳转」→ `currentTime=duration` → 仅「平台标记已学完」才计数，否则回退 1× |
| 教师教育网：学习活动类型 | 视频 `video`；计时类 `teletext/txt/text/doc/document/link`；考试 `exam/test/testpaper`；跳过 `homework/assignment`；资源 `resource` |
| 教师教育网：静态检查间隔 | 视频每 6 秒查活动详情、45 秒无进展重载（累计 3 次跳过）；图文每 6 秒查、36 秒无进展重载（最多 4 次） |
| 教师教育网：监测新课 | 默认 10 分钟（可选 5 分钟/10 分钟/30 分钟/1 小时/关闭） |
| 教师教育网：考试最多提交 | 5 次（失败转人工，最长等 40 分钟） |
| 暑期研修：学时换算 | 2700 秒 ≈ 1 学时（约 45 分钟）；计划时长 = max(40s, 缺口学时×2700×1.03) |
| 暑期研修：弹窗文案 | 「我知道了」/「知道了」；容器 `.ant-modal/.ant-modal-root/.fish-modal/[role=dialog]/.el-dialog/.el-message-box/.layui-layer` |
| 暑期研修：看门狗 | 暂停 75 秒不动 / 播放 80 秒不动 → stalled；单段总超时 `(目标秒数)*1.9+240` |
| 学习记录目录（建议） | `继续教育学习记录/{适配记录.md, 进度.md, 报告.md}`，浏览器资料目录单独保留以便免重登 |

### 12.2 源码对照（如老师能拿到原程序源码包）

| 文档章节 | 源码位置 |
|---|---|
| ylxue 识别/流程/极速 | `core/site_ylxue.py`（`detect_ylxue`、`_install_alook_route`、`_fast_finish`、`step_center`、`step_my_course`、`step_play`） |
| qlteacher 接口/流程/考试 | `core/site_qlteacher.py`（接口常量 `DEFAULT_CFG`、`collect_lessons`、`build_test_answers`、`parse_test_result`、`_study_video`、`_study_exam*`、`_monitor_wait`） |
| smartedu 解析/学时/引擎 | `core/smartedu/discover.py`、`core/smartedu/progress.py`、`core/smartedu/engine.py`（`_study_loop`、`_watch`、`_read_progress`） |
| 运行时规则 | `core/rules.py`、`数据/rules.json`（ylxue/qlteacher 关键字、文案、超时、监测间隔等） |
| 统一入口与配置 | `main.py`、`core/config.py`（模块默认网址、静音、余量等） |

### 12.3 快速探测命令（可选，给能跑脚本的 WorkBuddy/老师）

```bash
# 暑期研修：探测某年专题是否存在（200 且含 train.id 即存在；403/404 为不存在）
curl -A "Mozilla/5.0" -s -o /dev/null -w "%{http_code}\n" \
  https://s-file-1.ykt.cbern.com.cn/teach/api_static/trains/2026jjsqpx.json
# 备用域名：https://s-file-2.ykt.cbern.com.cn/teach/api_static/trains/2026jjsqpx.json
```

### 12.4 给老师的问题清单（WorkBuddy 首次沟通用）

1. 这次学哪个模块？（公需课/专业课、教师教育网、暑期研修）
2. 当年学习网址（或主页）是什么？账号是否已经选课/报名？
3. 有考试时：自动作答，还是遇到考试就暂停等你人工完成？
4. 是学完整年全部，还是只学某个培训班/某几个模块到指定学时？
5. 学习记录保存到哪个目录？（默认桌面 `继续教育学习记录`）


---

# 附录 A：适配与通用说明（原 适配与通用说明.md）

### 1. 整体设计：三层结构，专用优先、通用兜底

```
启动 → 打开系统浏览器（CDP 复用真实浏览器，不内置浏览器内核）
     → 自动识别平台类型
         ├─ 命中教师教育网（qlteacher.com）→ core/site_qlteacher.py：
         │     手动登录 → 我的课程 → 播放页 → 视频(弹题/报错弹窗) / 图文 / 文档 / 链接 / 考试
         │     → 学完自动监测新课程（定时刷新课程列表，出现新课自动继续）
         ├─ 命中专用适配（如 ylxue / 亿学云插件版：wfgyxx.cn 及同类地区平台）
         │     → core/site_ylxue.py：登录(含图形验证码) → 学习中心 → 培训班 → 我的课程 → 课时播放/极速模式
         └─ 未命中 → core/engine.py 通用学习流程：
               登录墙处理 → 关闭弹窗 → 章节测验(题库/AI) → 视频播放/续播 → 文章阅读
               → 每日签到 → 点击「未学完/去学习/下一节/下一页」→ 完成检测
```

> 本项目**不内置浏览器内核**：运行时查找本机 Edge / Chrome，以独立用户目录（`数据/browser_profile`）启动并通过 CDP 连接；界面不打包 exe，只维护源码。

- 所有流程都按**页面文本 + 语义**驱动，不写死课程数量、年份、培训班名称；每年换课、换培训班无需改代码。
- 日志、进度、配置全部在程序目录的 `数据/` 下（只写数据文件，不动程序）。

### 2. 登录方式（统一界面固定：手动登录 · 最通用）

程序只做三件事：**打开页面 → 自动点开登录框并等你登录 → 检测到你已登录后进入学习中心扫描并开始学习**。统一界面（`main.py`）已固定为手动登录，不再提供自动登录选项，也不需要安装 ddddocr / onnxruntime / opencv / numpy（以下自动登录说明仅作旧版记录）。

- **手动登录（推荐·最通用，默认）**：程序打开页面并自动点开「登录 / 注册」登录框，然后等待你在浏览器窗口里自己登录（账号密码 / 图形验证码 / 扫码 / 短信均可）；检测到登录成功（页面不再出现登录入口/登录框）后自动进入学习中心遍历培训班并学习。会话保存在 `数据/browser_profile`，通常无需每次登录。
- **自动登录（需安装 ddddocr，失败自动转手动）**：可选。用账号密码 + ddddocr 识别图形验证码（支持位图与 SVG 数据图验证码、真实点击刷新/提交、多站点登录入口结构）；多次失败或本机未安装 ddddocr 会自动转为手动等待。
- **依赖说明**：默认手动登录，运行只需 `customtkinter + playwright + pillow`（见 `requirements.txt`），**无需 ddddocr / onnxruntime / opencv / numpy**；当前按约定不打包 exe。

### 3. 按「使用模块」启用专用适配（下拉选择，不串平台）

统一界面顶部「使用模块」决定调用哪个引擎/适配：`公需课 / 专业课（昌邑、坊子等）`→ `LearningEngine` + 仅尝试 `YlxueSite`；`教师教育网（qlteacher）`→ `LearningEngine` + 仅尝试 `QlteacherSite`；`暑期研修（国家中小学智慧教育平台）`→ `core.smartedu.StudyEngine`。所选平台页面未被识别时写一条 warn 日志并按通用流程尝试（或由用户核对网址/模块）。旧 `module=auto` 配置仍兼容（依次尝试 qlteacher、ylxue）。

`core/site_ylxue.py: detect_ylxue(page, rules)` 判断条件（任一命中即用专用流程）：

1. 页面任意 iframe 的 URL 同时包含 `plugservice` 和 `ylxue`（ylxue 插件平台通用特征，与地区/域名无关）；
2. 页面 URL 包含 `rules.json → ylxue.url_keywords` 中的任一关键字（默认 `wfgyxx`、`ylxue`）；
3. 打开页面时先立即识别，若 iframe 加载慢，通用流程运行中每 2.5 秒复查（最多 8 次），识别到后自动切换到专用流程。

新增同类型地区平台：把其域名关键字加进 `数据/rules.json` 的 `ylxue.url_keywords` 即可，不用改代码。

### 3.1 教师教育网（qlteacher）专用适配 · 每年通用、自动监测

适用站点：`https://yxjc.qlteacher.com/project/{项目编号}/lesson/learn`（我的课程页）+ `https://player.qlteacher.com/learning/{token}`（播放页）。
识别方式：页面 URL（或任意 iframe）包含 `rules.json → qlteacher.url_keywords`（默认 `qlteacher.com`）即启用，且优先于其他适配。

#### 使用步骤
1. 界面「课程 / 学习中心网址」填**我的课程页完整网址**（例如 `https://yxjc.qlteacher.com/project/cz2026/lesson/learn`，每年的项目编号不同，直接复制浏览器地址栏即可，程序从网址里解析项目编号，不写死年份）。
2. 登录方式保持「手动登录（推荐·最通用）」。点「开始学习」后程序打开该页；若未登录会在日志提示并在浏览器窗口等你手动登录（账号密码 / 验证码 / 扫码均可），检测到登录态后自动继续。登录会话保存在 `数据/browser_profile`，下次通常免登录。
3. 程序自动列出全部课程及状态（已完成 / 超时完成 / 未完成 / 未学习），逐门进入学习：
   - **视频**：自动静音、按设置倍速驱动播放；自动处理视频内嵌弹题（题目数据里带选项 `right` 标记，优先按标记作答，失败自动换组合重试，连续失败尝试跳过）；自动点掉平台报错弹窗（"出错了 / 记录学习进度失败 / 请刷新"等）并重查状态；是否达标以平台 `activity/{id}` 的完成状态为准，视频 45 秒无进展自动重载活动页，多轮仍不动则跳过等下一轮。
   - **图文 / 文档 / 链接**：打开页面由平台组件自己计时上报，程序每 6 秒查一次完成状态，进度停滞会自动重载。
   - **考试 / 测试**（`考试处理=自动作答`）：自动交卷，答题按简单分层依次取用：上次交卷返回的 `rightAnswer` → 题目自带 `right` 标记 → 本地题库 / AI 兜底 → 轮换猜。未通过会用返回的正确答案重新提交（最多 5 次），仍不过或选择「人工完成」则改为等待——你在浏览器里手工提交后程序自动继续下一项（最长等 40 分钟）。
     - **本地题库 / AI 兜底**：题目来自接口且带题干/选项文字时，先用 `数据/题库.json` 匹配（题干相似度 ≥0.86，答案可写字母/多选字母/选项文字），未命中且界面填了完整的 OpenAI 兼容 AI 配置时再请 AI 作答；严格遵循界面「答题来源」设置（题库优先 + AI兜底 / 仅题库 / 仅AI），AI 未配置或调用失败只写一条警告日志并自动跳过，不影响其他方式。
     - **页面 DOM 兜底（接口没返回题目时）**：自动从当前页面（`app-learning-test`，找不到则整个页面）识别题目块、题干、单选/多选选项文字，能题库/AI 作答就照答，否则按"单选逐次换选项、多选先全选后续递减"的方式最多试 3 次（会点「提交」并处理「确定」确认弹窗，失败时点「重新答题」重来），仍未通过转人工。不依赖接口 `examItems`，用于平台把题目只渲染在页面上或接口字段变化的情况。
   - **资源下载类（resource）**：需逐项点击下载才计时，暂不自动处理（通常不是必学）；**作业 / 任务类**自动跳过。
   - 未知的新活动类型：日志会明确提示"未识别的活动类型「xxx」，跳过"，不影响其他活动。
4. 全部课程学完后：
   - 按界面「监测新课」间隔（默认 10 分钟，可选 5 分钟 / 10 分钟 / 30 分钟 / 1 小时 / 关闭）定时重新拉取课程列表；出现新课程/新课次/未完成课程时自动继续学习，无需重启程序；点「停止」结束。
   - 选「关闭」则学完即结束，状态标为「已完成」。

#### 平台接口（改版时对照，全部运行时动态读取，不写死课程/年份/token/活动 ID）
| 用途 | 请求 |
|---|---|
| 我的课程 | `GET /api/lesson/lessons/my?projectId={项目编号}`（未登录返回 `code=401`） |
| 取学习地址 | `GET /api/lesson/learning/url?projectId={项目编号}&lessonId={课程ID}` → `https://player.qlteacher.com/learning/{token}` |
| 课程结构 | `GET /api/learning/{token}/course`（sections → courseSessions，含活动类型/必学/状态/学时/弹题） |
| 活动详情 | `GET /api/learning/{token}/activity/{活动ID}`（actToken / studyTime / duration / examItems / 状态） |
| 计时上报 | `PUT /api/learning/{token}/duration/{video\|doc\|txt\|link}/{活动ID}/{actToken}/{秒数}`（`-1` 为结算请求） |
| 交卷 | `POST /api/learning/{token}/test`，body `{token, activityId, answers:[{questionId, answer}]}` |
| 页面组件 | `app-video-local`（原生 video#local_player）/ `app-learning-video` / `app-learning-txt` / `app-learning-doc` / `app-learning-test` / `app-learning-video-question`（弹题） / `.ant-modal`（报错弹窗） |

> 所有接口都在**页面上下文用 fetch（自动带登录 Cookie）**调用，不依赖额外鉴权头，也不需要抓包填 token。

#### 改版时怎么改（由易到难，通常第 1 步就够）
1. **只改 `数据/rules.json`（重启生效）**：

| 字段 | 默认 | 作用 |
|---|---|---|
| `qlteacher.url_keywords` | `["qlteacher.com"]` | 命中这些域名的页面走本适配（换域名/测试 mock 时改这里） |
| `qlteacher.api_lessons` | `/api/lesson/lessons/my?projectId={project_id}` | 课程列表接口路径（`{project_id}` 占位） |
| `qlteacher.api_learning_url` | `/api/lesson/learning/url?projectId={project_id}&lessonId={lesson_id}` | 取学习地址接口路径 |
| `qlteacher.api_learning` | `/api/learning` | 播放器接口前缀 |
| `qlteacher.monitor` | `true` | 全部学完后是否自动监测新课程 |
| `qlteacher.monitor_interval` | `600` | 监测间隔（秒） |
| `qlteacher.exam_mode` | `"auto"` | `auto` 自动作答 / `manual` 人工完成 |
| `qlteacher.finished_statuses` | `[1, 2]` | 课程学习状态里视为"已完成"的值（1 已完成 / 2 超时完成） |

> 取值优先级：**在 `rules.json` 里手动改过（与内置默认不同）的 `monitor / monitor_interval / exam_mode` 优先于界面下拉框**；若 `rules.json` 里保持默认值，则以界面「监测新课 / 考试处理」设置为准。`monitor_interval` 单位秒，可填任意正整数。

2. **接口字段小调整**：改 `core/site_qlteacher.py` 顶部的纯逻辑函数（`collect_lessons` 课程收集 / `lesson_status` / `act_need_learn` 必学判定 / `activity_finished` 完成判定 / `exam_questions` 与 `video_question_groups` 题目解析 / `build_test_answers` 交卷答案 / `parse_test_result` 交卷结果），并用 `tests/logic_test.py` 的 `test_qlteacher_logic` 验证。
3. **页面 DOM/文案变化**：改 `core/site_qlteacher.py` 里的注入 JS 常量：`PAGE_STATE_JS`（页面状态读取、弹题与报错弹窗文字正则）、`VIDEO_DRIVE_JS`（播放视频）、`ANSWER_VIDEO_QUESTION_JS`（点选弹题选项/提交）、`ERR_MODAL_HANDLE_JS`（点掉报错弹窗）、`DOM_EXAM_JS / DOM_ANSWER_EXAM_JS`（试卷页面 DOM 兜底读题/点选项/提交，选项按 `label` 包裹 `radio/checkbox` 或按 `name` 分组识别）、`CONFIRM_EXAM_JS / DOM_RETAKE_JS`（交卷确认弹窗、重新答题按钮，按钮文字在正则里改）。
4. **新增活动类型**：在 `TIMED_TYPES` / `EXAM_TYPES` / `RESOURCE_TYPES` / `TYPE_CN` 中登记，并在 `_study_activity` 中补一个分支即可。

#### 界面新增选项（教师教育网相关）
- **监测新课**：`5 分钟 / 10 分钟 / 30 分钟 / 1 小时 / 关闭` → 存 `ql_monitor_interval`（秒，0=关闭）与 `ql_monitor`。
- **考试处理**：`自动作答（推荐） / 人工完成（遇考试暂停）` → 存 `ql_exam_mode`（`auto` / `manual`）。

#### 通用性与已知边界
- 课程、章节、活动、题目、学时、token、活动 ID 全部运行时从接口读取，**每年换项目/换课/换年份不用改代码**，只需把界面网址换成当年课程页地址。
- 视频以平台上报的 `activity` 完成状态为准，不依赖本地进度文件；本地 `store.mark` 只用于统计展示。
- 防后台暂停：注入脚本屏蔽 `document.hidden / visibilityState / visibilitychange`，窗口最小化或切到后台时页面计时器不会停。
- 若遇人脸识别、结业考试人工监考、资源下载类必学活动、或平台把视频放进跨域 iframe / 腾讯播放器且取不到 `<video>` 元素，程序会在日志提示并在多轮重试后跳过，需人工处理。
- 试卷 DOM 兜底靠页面结构启发式识别（`label` 包 `input[type=radio/checkbox]` 或同 `name` 分组）；若真实考试页结构特殊识别不到题目，会写日志"接口未返回题目且页面也未识别到题目"并转人工等待，按日志里的页面结构补一下 `DOM_EXAM_JS` 的分组/按钮文字即可。AI 作答为同步网络请求（放在后台线程，不阻塞界面），超时 45 秒、失败自动跳过。
- **不内置浏览器内核、不打包**：复用本机 Chrome / Edge。

### 3. 通用平台可调项（数据/rules.json，改完重启生效）

`数据/rules.json` 已自动生成，可覆盖 `core/rules.py` 的默认值（只写要改的字段）：

| 字段 | 作用 |
|---|---|
| `login.username_selectors` / `submit_texts` | 登录框账号输入框选择器、登录按钮文字 |
| `video.play_texts` | 播放按钮文字 |
| `quiz.container_selectors` / `submit_texts` / `confirm_texts` | 题目块选择器（留空自动识别）、提交按钮、确认弹窗文字 |
| `reading.article_selectors` / `task_texts` | 文章容器选择器、任务提示文字 |
| `checkin.click_texts` / `done_texts` | 签到按钮文字、已签到文字 |
| `next.unfinished_texts` / `finished_texts` / `next_texts` / `pagination_texts` | 「未学完/去学习」等入口、已完成标记、下一节、翻页 |
| `next.center_texts` | 通用平台登录后停留首页时，尝试点击的「学习中心/我的课程」等入口 |
| `popup.dialog_selectors` / `dismiss_texts` | 弹窗容器与关闭按钮文字 |
| `complete_texts` | 整课完成提示文字 |
| `ylxue.url_keywords` | ylxue 平台的域名关键字 |
| `ylxue.center_tabs` | 学习中心培训班标签页兜底（页面识别不到 tab 时使用，默认「专业课」「公需课」） |
| `ylxue.view_texts` / `select_texts` | 培训班卡片按钮文字（默认已含 查看课程/进入学习/去学习/查看培训班、开始选课/继续选课/去选课/立即选课） |

专用适配也会动态发现学习中心页面上的培训班标签页（专业课 / 公需课 / 选修课 / 其它），识别不到才用 `ylxue.center_tabs`；若页面同时带年份筛选（如 全部 / 2026 / 2025…），自动切到当前年份后只遍历培训班类型，历史年份不逐个空点。

### 4. 适配一个全新平台（两种方式）

#### 方式 A：只改配置（优先尝试）
1. 用浏览器手动登录并进入学习页，F12 看页面结构；
2. 把上表中对应文字/选择器写进 `数据/rules.json`；
3. 直接点「开始学习」跑通用流程。多数普通继续教育平台（原生 `<video>` + 文本按钮）无需写代码。

#### 方式 B：加一个专用适配文件（结构复杂、iframe 嵌套、有风控时）
照 `core/site_ylxue.py` 写一个新文件 `core/site_xxx.py`：

```python
def detect_xxx(page, rules=None) -> bool:
    """检查 page.frames 的 URL / 页面特征，返回是否命中。"""

class XxxSite:
    def __init__(self, url: str, rules: dict = None): ...
    async def run(self, eng):
        """eng 提供：_current_page() / _frames(page) / _eval(frame, js, arg, default) /
        _sleep(sec) / _reload_page() / _finish_completed() / _set_status(text) / log(level, msg) /
        store(进度落盘) / settings / rules / stop_event / pause_event"""
        ...
        return "completed" | "stopped" | "error"
```

然后在 `core/engine.py` 的 `_detect_site(page)` 里按顺序判断并实例化即可（约 3 行代码）：

```python
if detect_xxx(page, self.rules):
    self.site = XxxSite(self.url, self.rules)
```

`eng` 上可直接复用的工具：`_eval`、`_frame_with_text`（ylxue 里的写法可参考）、`_sleep`（可被停止打断）、`_wait_if_paused`、`store.mark/has`、`settings`、`rules`。

### 5. 通用性相关的关键机制

- **登录**：通用流程检测可见密码框 → 自动填入并点击登录；失败/有滑块/扫码时提示手动，登录后自动继续。
- **视频**：自动播放、静音、保活、暂停恢复、卡顿恢复、完成后按签名记录不重复统计；平台锁倍速时自动按 1× 正常播。
- **章节测验**：本地题库（`数据/题库.json`，支持字母/多选/选项文字/序号）+ 可选 OpenAI 兼容 AI 兜底。
- **阅读/签到/翻页**：文本启发式；iframe 内的任务也会遍历处理；只在当前站点同域标签页操作，忽略浏览器扩展页面。
- **学习模式（界面下拉二选一，仅 ylxue 专用流程）**：`极速模式（直接拉到视频结尾）`（默认）=拦截 `**/MyPlayer*.js` 去掉「最后 2 分钟禁止快进」前端限制（Alook 模式），直接把 currentTime 设到 duration 触发 ended，只有网站把课时标成「已学完」才计数，否则自动回退原速完整播放；`正常模式（按时间原速看完）`=不改播放器、不跳转，按时间原速完整播放（平台锁 1×）。
- **断点续学**：进度存 `数据/progress/progress_*.json`（暑期研修单独存 `数据/暑期研修/进度/{short}.json`），换年度/换课程不影响（按平台网址区分文件）；更换平台只需在界面改网址。

### 6. 日志

- 每次运行自动生成 `数据/logs/学习日志_YYYYMMDD_HHMMSS.txt`（保留最近 40 份），内容与界面日志一致：启动参数、平台识别结果、每一步操作、跳过/回退原因、错误、结束状态与累计统计。
- 日志不记录密码；界面日志框随时可看，点「打开数据目录 → logs」可找到文件。
- 程序只写 `数据/`，不改浏览器和系统设置。

### 7. 测试

```bash
python tests\logic_test.py                 # 纯逻辑单元测试（不启动浏览器，约 5 秒；含教师教育网接口解析/必学判定/弹题与试卷作答/规则覆盖）
python tests\e2e_test.py                   # 本地模拟通用继续教育平台端到端测试（约 45 秒，需系统 Edge/Chrome）
python tests\e2e_qlteacher_test.py         # 本地模拟教师教育网（yxjc + player 接口/播放页组件）端到端测试（约 45 秒，需系统 Edge/Chrome）
```

> 运行需安装依赖：`pip install customtkinter playwright`（无需 ddddocr，除非启用自动登录）。
> `tests/e2e_qlteacher_test.py` 的模拟站点覆盖：手动登录态检测、课程列表（跳过已完成）、视频播放 + 视频内嵌弹题自动作答、图文计时、考试三条路径（接口题目按 `rightAnswer` 重提通过 / 接口无题目时页面 DOM 兜底读题并第 2 次猜中 / 接口题目带文字时本地题库首次命中通过）、学完后自动监测到新上线课程并继续学习、日志落盘。

合成/模拟测试用 `tests/logic_test.py`、`tests/test_unified.py`、`tests/e2e_test.py`、`tests/e2e_qlteacher_test.py` 与 `tests/smartedu/`；真实平台操作前请确认账号已选课或仅操作已学完课时。

---

# 附录 B：暑期研修技术记忆（原 暑期研修_技术记忆.md）

> 技术记忆：给很久以后回来修改的人 / AI。使用说明看根目录 `README.md`；本文件记录暑期研修核心（`core/smartedu/`）的平台规则、引擎策略与改版入口，其余两模块（公需课/专业课 ylxue、教师教育网 qlteacher）见本文附录 A。
> 2026-12-23 已合并为统一程序（`main.py` 三模块下拉；数据隔离在 `数据/暑期研修/`），以下路径均按合并后的统一工程表述。

### 1. 概览与环境

- 目标平台：国家中小学智慧教育平台「暑期教师研修」专题，当前默认 `https://basic.smartedu.cn/training/2026jjsqpx`（2026 年·基础教育，5 模块 10 学时）。
- 交付形态：已合并进统一程序「继续教育自动学习工具」（根目录 `main.py`，customtkinter 单窗口，模块下拉选「暑期研修」→ `core.smartedu.StudyEngine`）；源码运行（**不打包 exe**），**不内置浏览器内核**（Playwright `channel="msedge"/"chrome"` + 持久化资料 `数据/暑期研修/浏览器资料`）。
- 登录：**完全手动**（账号、密码、勾选同意协议、滑块/短信/扫码都由用户完成）；程序在登录阶段只做只读检测，不点登录表单、不碰滑块。
- 学习策略：固定 **1.0x** 静音播放，按模块缺口只观看凑够认定学时所需的片段，自动点学习提示弹窗，到点暂停并切下一段/下一模块，逐模块核对并校准。
- 已验证环境：Windows 11、Python 3.14（带 tkinter）/3.13、playwright 1.66.1、customtkinter 6.0.0。要求 Python ≥3.10（代码用了 `X | None` 语法）。依赖 `playwright`、`customtkinter`、`pillow`（见根 `requirements.txt`）；新电脑不需要 `playwright install`（只用系统 Edge/Chrome）。
- 运行时目录：主数据在根 `数据/`（`config.json`、`rules.json`、`progress/`、`browser_profile/`、`logs/`）；暑期研修独立隔离在 `数据/暑期研修/`：`cache/meta_{short}.json`（清单缓存）、`进度/{short}.json`（本地断点记忆：上次进度快照+校准节奏，按专题短名分文件）、`日志/smartedu_*.log`、`浏览器资料/`。`core/smartedu/paths.py` 便携定位，程序目录不可写时回退 `%LOCALAPPDATA%/继续教育自动学习工具/暑期研修`。

### 2. 运行 / 测试 / 交接

```bash
## 在统一工程根目录（继续教育自动学习工具/）
python main.py                                                  # 启动统一界面 → 使用模块选「暑期研修」
python -m unittest discover -s tests/smartedu -p "test_*.py"    # 暑期研修核心 49 用例，~60s，离线无需账号
python tests/logic_test.py                                      # 公需课/教师教育网/通用逻辑
python tests/test_unified.py                                    # 三模块配置/分流/界面切换
python tests/e2e_test.py                                        # 本地模拟通用平台全流程（约 1 分钟，需 Edge）
python tests/e2e_qlteacher_test.py                              # 本地模拟教师教育网全流程（约 1~2 分钟，需 Edge）
```

- 迁移规则：整个工程文件夹拷走即可；**不带 `数据/`**（浏览器资料与设备绑定，缓存/日志/配置新机自动重建）。
- 原独立版（`教师暑期研修自动学习/`）已合并进统一工程，`tools/`、`启动助手.bat`、`运行测试.bat`、`test_ui_smoke.py` 已不再随工程提供；真实诊断可用界面日志或自行写 Playwright 脚本。
- 变更记录：见仓库 git 提交历史；主要改动同步写入 `README.md` 与各文档。

### 3. 运行时序

> 合并后（统一 `main.py`）：选「暑期研修」→ `start_study` → `_prepare_run_ui` → `_start_smartedu` 后台线程：`resolve_meta`（解析日志进界面；期间可点停止/关闭，`_stop_requested` 生效）→ `SmStudyEngine(settings, meta, on_log/on_status/on_progress/on_finished)` → `eng.run()`；主线程 `_poll_queue` 消费 `log/status/progress/sm_result/done`：`progress` 刷新右上角学时卡片（已认定/已学习/总学时/完成进度）与状态徽标，`sm_result` 决定 `completed/stopped/partial/error` 徽标。检测按钮 `detect_summer_topic` 在后台调 `find_latest_training()`，把探测到的专题网址填回网址框。
>
> 以下为原独立版 GUI 时序（作为行为参考保留，控件与回调细节已由统一 `main.py` 的消息队列替代）：

**启动界面**：`App.__init__` → `config.load_settings()` → `discover.load_cached_meta(train_url)`（只读缓存/内置种子，不联网；拿不到则 `pending_meta` 占位）→ 建 UI（动态模块行）→ `_load_last_snapshot()`（经 `state.load(short)` → `state.snapshot_from_state`：仅当短名与模块 key 列表一致才回显该专题本地记忆，带「记录时间」）→ 启动 `_poll`（单定时器，120ms）。

**点「开始学习」**：`_on_start`：`_save_settings_from_ui()` → `parse_train_url` 校验（非法网址只记日志/状态，不建线程）→ 若 `_detecting` 则拒绝 → 生成 `数据/日志/run_YYYYmmdd_HHMMSS.log` 路径写入 `settings["log_path"]` → 启动 `_run_job(settings)` 后台线程：
1. `discover.resolve_meta(url, log=dlog)`（`dlog` 同时写 run 日志文件 + 入队显示）；
2. 失败 → `dlog("error", …)` + `("finished","error")`；
3. 成功 → `("meta", meta)` → `StudyEngine(settings, meta, …).run()`（引擎打开同一 `log_path` 追加写）。

**点「检测最新专题」**：`_on_detect`（若 running/`_detecting` 则提示并返回）→ `_detecting=True`、禁用按钮、`数据/日志/detect_*.log` → `_detect_job`：`find_latest_training(log=dlog)` → 无 → `("detect_done", None)`；有 → `resolve_meta(url, force=True, log=dlog, auto_switch=False)` → `("meta", meta)`、`("detect_done", 标题)` → 主线程 `_handle_meta` 重建行/标题，`_handle_detect_done` 写回 `var_url` 与配置、`_detecting=False`、恢复按钮。

**主线程队列** `_poll` 处理：`log (level,msg)`、`status(text)`、`progress(snap)`（渲染并 `_save_snapshot`）、`meta(meta)`（`_handle_meta`）、`detect_done(title)`、`finished(result)`（恢复按钮、`engine=None`、重置 `_stop_requested`；`completed` 弹完成框、`error` 弹警告；`_closing` 时跳过弹窗）。

### 4. 代码地图

| 文件（合并后路径） | 职责 / 关键点 |
|---|---|
| `core/__init__.py` | 统一工程 `__version__="1.0.0"`、`APP_TITLE="继续教育自动学习工具"`、`APP_DISCLAIMER="仅供学习交流"`（`main.py` 顶部标题与窗口标题使用） |
| `core/smartedu/__init__.py` | 模块说明（暑期研修，原「教师暑期研修自动学习」核心） |
| `core/smartedu/state.py` | 本地断点记忆（`数据/暑期研修/进度/{short}.json`）：`state_path/load/_update(RLock 读改写)`、`snapshot_payload(meta,snap)`、`save_snapshot(short,payload)`（写 `module_keys` 签名）、`snapshot_from_state(raw,meta)`（校验 short+key 列表，不一致返回 None）、`load_calibration/save_calibration`（默认 2700，夹 900~10800，保留 1 位）；快照与校准写同一文件互不覆盖 |
| `main.py`（统一 `App`） | 三模块统一界面：顶部副标题/免责声明、`使用模块` 下拉（`_on_module_change` 记住各模块网址并切换界面：学习模式仅 ylxue 显示；右上角 4 个统计卡片 `_update_stat_tiles`：ylxue/qlteacher 显示已看课时/完成测验/阅读文章/每日签到，smartedu 显示已认定学时/已学习学时/总学时/完成进度）、`_collect_settings/_apply_settings_to_ui`、`start_study`（smartedu 走 `_start_smartedu` 后台线程调用 `core.smartedu.StudyEngine`；ylxue/qlteacher 走 `LearningEngine`）、`toggle_pause/stop_study`（含专题解析阶段 `_stop_requested` 可取消）、`detect_summer_topic`（`find_latest_training` 探测最新专题并填网址）、`_poll_queue/_handle_progress/_handle_status/_on_worker_done/_on_close`；窗口按屏幕自适应 `min(1180, sw-40) × min(820, sh-116)`（防小屏底部按钮被遮挡） |
| `core/engine.py` | 通用/ylxue/qlteacher 引擎（`LearningEngine`，见本文附录 A）；`_detect_site` 按 `settings["module"]` 只调用对应适配 |
| `core/smartedu/discover.py` | `parse_train_url`、`pending_meta`、`_http_get`（s-file-1/2 轮询，重试）、`_get_json`、`_active_courses`（只排除 status `0/"0"/False` 与 train_id 不符）、`_num/_video_duration`、`build_meta_dict`、`_cache_path/_read_cache/_seed_meta/load_cached_meta/_save_cache`、`_fetch_raw`（并行取每课 relative_infos→fulls；单课失败 warn；空课程/0 视频报错）、`candidate_short_names/probe_training/find_latest_training`（返回 `(专题网址, short_name, train_info)`）、`resolve_meta`、常量 `SFILE_HOSTS/TRAIN_URL_TMPL/CACHE_TTL/SHORT_NAME_PATTERNS`、异常 `DiscoverError` |
| `core/smartedu/meta.py` | 数据类 `Course/Resource/Module/Meta`；`seed_path/load_meta/meta_from_dict/ti_from/course_by_id`（种子路径 `core/smartedu/seed_data.json`） |
| `core/smartedu/progress.py` | `ModuleState`（`complete = recognized >= cap-0.005`、`ratio`）、`normalize_map`、`evaluate`、`Snapshot`（`overall_recognized/overall_studied/overall_cap/states/complete`）、`snapshot` |
| `core/smartedu/engine.py` | `PLAY_RATE=1.0`；JS 常量 `HIDE_JS/LOGIN_CHECK_JS/STATE_JS/ENFORCE_JS/PLAY_JS/PAUSE_JS/CLICK_TEXT_JS/DOM_PROGRESS_JS` 与 `_PICK_VIDEO`；`StudyEngine`（回调 `on_log/on_status/on_progress/on_finished`；`log/_set_status/_emit`（同时经 `state.save_snapshot` 落盘本地快照）、`request_stop/set_paused/_wait`、`_launch`（`launch_persistent_context` 不用 CDP，`channel=msedge/chrome`）、`_initial_page/_active_page/_attach_page/_on_dialog`（自动 accept 原生对话框）、`_is_logged_in/_goto_training/_wait_for_login`、`_read_progress/_dom_progress_map/_read_progress_retry`、`_click_text/_dismiss_tip_modal/_handle_enroll`、`_study_url/_open_study/_wait_video_ready/_pause_video`、`_watch`、`_study_loop`（开头 `sec_per_unit = state.load_calibration(short)` 沿用上次校准；实测后 `state.save_calibration`）、`_cleanup/run`） |
| `core/smartedu/config.py` | 原独立版配置读写（统一界面已改用根 `core/config.py`，本文件仅保留兼容） |
| `core/smartedu/paths.py` | `app_dir/bundle_dir(_MEIPASS 兼容)/data_dir(=数据/暑期研修)/cache_dir/logs_dir/profile_dir` |
| `core/smartedu/seed_data.json` | 2026 专题固化数据（train_id `dc6d78f2-…`，short `2026jjsqpx`，library_id `bb042e69-…`，5 模块 11 课 841 视频，~233KB） |
| `tests/smartedu/` | `test_progress.py`(13) `test_state.py`(5) `test_discover.py`(22) `test_engine_mock.py`(9) = 49；`fixtures/` 真实快照（6.2MB） |
| `tests/`（根） | `logic_test.py`（ylxue/qlteacher/通用逻辑）、`test_unified.py`（三模块配置/分流/统一界面切换）、`e2e_test.py`、`e2e_qlteacher_test.py` |

### 5. 平台逆向结论（2026jjsqpx 实测；换年按同一结构推导）

1. **专题静态数据（公开 CDN，无需登录；带浏览器 UA 的普通 urllib 可访问；不存在/下线返回 403）**
   - `https://s-file-1.ykt.cbern.com.cn/teach/api_static/trains/{short}.json` → `train{id,title,max_period,period_conversion_ratio,…}`、`train_phase_list[{id,title,period_hour_limit,total_period_hour,sort_number}]`、`train_course_ids`
   - `…/teach/api_static/trains/{short}/train_courses.json`（或 `…/trains/{train_id}/train_courses.json`）→ 课程数组：`course_id,title,status(1启用/0停用),phase_id(可空),max_period("2"/"-1"),period(秒),sort_number`
   - `…/teach/s_course/v2/business_courses/{courseId}/course_relative_infos/zh-CN.json` → `library_id`、`course_detail.activity_set_id`
   - `…/teach/s_course/v2/activity_sets/{activity_set_id}/fulls.json` → `nodes`（子节点字段 `child_nodes`，不要用 `children`）→ `node_type=="activity"` → `relations.activity.activity_resources[]`：取 `resource_type=="video"`，`resource_id`、`study_time`（秒，清单时长）、`video_extend.title`（标题；没有则 activity.name / node_name）、`video_extend.files[].duration`（真实 media 时长兜底）
   - 第二个可用域名 `s-file-2.ykt.cbern.com.cn`；`teacher.ykt.eduyun.cn` 的 `/v1/trains/{id}` 是另一套接口，未用。
2. **学时认定**：独立课程 `recognized=min(已学习, cap)`，`cap=ti`；`ti = max_period>=0 ? max_period : floor(period/2700*10)/10`；阶段 `pool=Σ min(子课已学习, 子课ti)`，`recognized=min(pool, period_hour_limit)`；`total_cap = train.max_period>=0 ? max_period : Σ cap`。2026 实测：大力 2、数智 3、科学 1、心理 1、学科阶段 3（7 子课 ti 12.1/11.4/4.4/7.7/25.4/28.3/10.0）
3. **学习页 URL**：`https://basic.smartedu.cn/teacherTraining/courseDetail?courseId={cid}&tag={quote(train_title)}&channelId=&libraryId={lib}&resourceId={rid}` 直接可用（`tag` 为专题标题 URL 编码）。
4. **进度接口**：`/users/{uid}/trains/{tid}/courses_period/actions/list` → `{code:0,data:{course_id: 已学习学时}}`；新账号/无记录时 `data` 可能 `{}`、`[]`、`null` → 视为已学习 0 学时（错误码如 500 不这样处理）。DOM 兜底：培训主页卡片 `div.index-module_box_*` 文本里 `已学习 x`。
5. **倍速反作弊**：播放中每秒检测，`playbackRate>1.2` 或实际推进速率 >1.2x → `pause()` 并把 `playbackRate` 重置 1（提示“系统检测到倍速播放，已自动暂停学习”）。→ 固定 1.0x；`ENFORCE_JS` 仅保持 `muted=true`、确保 rate=1。
6. **弹窗**：开始播放后会有学习提示弹窗，按钮文本「我知道了」（也兼容「知道了」）。`CLICK_TEXT_JS` 在 `.ant-modal/.ant-modal-root/.fish-modal/div[role="dialog"]/.el-dialog/.el-message-box/.layui-layer` 内找可见、文本精确匹配的按钮（优先 BUTTON 标签）；`_wait_video_ready` 每 0.5s、`_watch` 每 0.65s 调用；`page.on("dialog")` 自动 accept 原生 alert/confirm（登录页不做自动操作，仅原生对话框会被确定）。
7. **页面隐藏暂停**：`ctx.add_init_script(HIDE_JS)` 覆写 `document.hidden/visibilityState/webkitHidden/webkitVisibilityState` → 永远可见，切窗口不暂停。
8. **登录检测** `LOGIN_CHECK_JS`：`location.hostname` 匹配 `(^|\.)smartedu\.cn$`、URL 不含 `/login|/sso|passport|/signin`、页面中可见（宽高≥2）且 top≤650 的 `a/button/div/span` 无文本「登录」「立即登录」（class 含 `un-login` 或 A/BUTTON 才算）→ `logged_in=true`。登录页可能在其它域名/标签页：`_wait_for_login` 遍历所有 page，任一满足 `logged_in && "basic.smartedu.cn" in url` 即成功；无页面且 `_active_page()` 返回 None（浏览器被全关）→ 返回 False 结束。
9. **续播与时长差异**：真实视频 `duration`（831.16s）≠ 清单 `study_time`（410s）；排序用清单值，看多少/剩余一律用页面实时 `d,t`：`want=min(d-t0-0.8, planned-acc)`。续播会跳到上次位置（如 21.2s）→ 跳变（`delta > rate*dt*1.9+3.5` 或 `delta < -0.5`）不计入 `advance`（22:26 实测 t 0→42.27、advance 20.24 ✓）。
10. **限时/未开始/未报名/异常**：`_open_study` 若被重定向则点「开始学习/继续学习」并跟踪新标签（等待最多 10×0.6s）；`_handle_enroll` 在培训主页有「立即报名」会点并按弹窗确认（关掉 wenjuan 弹窗）；`STATE_JS.flags`：`login=/请先登录|登录后方能学习|登录已失效|重新登录/ 或 sso 子域/`、`locked=/未解锁|暂未开放|请先完成|非培训面向对象|请报名后再进入学习|需完善个人信息|审核通过后|未到开课时间|培训暂未开始/`、`abnormal=/判定为异常/`（仅 warn 日志）。
11. **失败弹窗/停留**：若某视频中途停住（`paused` 且页面两秒未被自动恢复；`_watch` 每 2.2s `PLAY_JS`，首次 `big=True` 点 `.vjs-big-play-button`），暂停态 75s 不动 / 播放态 80s 不动 → `stalled`；整体 `(target/1.0)*1.9+240` → `timeout`。
12. **对话框拦截**：`page.set_default_timeout(12000)`、`navigation 60000`；`page.on("dialog")` 自动 accept 并 warn 日志（含消息前 40 字）。

### 6. 自动发现 / 缓存 / 年度探测

- **解析**：`parse_train_url` 正则 `/training/([A-Za-z0-9_-]+)`（无 scheme 自动补 `https://`；规范化 URL 截到短名末尾，去掉 query/hash/trailing slash）。非法 → `DiscoverError`（界面启动前会拦；`/teacherTraining/courseDetail?...` 不被接受）。
- **`build_meta_dict(train_url, short, train_info, courses, rels)`**（纯函数，便于测试）：
  - `_active_courses`：排除 `status in (0,"0",False,"false","False")` 与 `train_id` 不匹配的课；
  - 独立课程（`phase_id` 不在 phases 内/为空）→ 模块 key `course:{id}`，cap=`ti_from(c, ratio)`，`sort=c.sort_number`；
  - phase → 模块 key `phase:{id}`，cap=`period_hour_limit`（缺→`total_period_hour`→`period_limit/ratio`），`sort=p.sort_number`，子课=`phase_id==pid`；
  - 资源遍历：`fulls.nodes` 深度优先，`node_type=="activity"` 取 `activity_resources` 中 `resource_type=="video"`；`seconds = study_time or max(video_extend.files[].duration)`；独立模块 `order` 全模块递增、无 `sub_title`；阶段模块每门子课 `order` 重新从 1 起、`sub_title=子课标题`；`_video_duration` 取 files 里最大 duration。
  - `total_cap = train.max_period>=0 ? : Σ cap`；`library_id` 取第一门课 relative_infos 的 `library_id`。
- **`resolve_meta(url, force=False, log=None, auto_switch=True)` 顺序**：
  1. `force=False` 且缓存 `fetched_at` 距今 `< CACHE_TTL(6h)` → 用缓存；
  2. 没有缓存**文件**且 short==内置种子短名（2026jjsqpx）→ 直接返内置种子（离线快路径）；
  3. `_fetch_raw`：拉 `{short}.json`、`{short}/train_courses.json`，`ThreadPoolExecutor(6)` 逐课 `relative_infos` → `fulls`（各自 try/except，失败 warn，该课资源为空）；`active` 为空或全专题 0 视频 → `DiscoverError`（不写缓存）；成功 `_save_cache`（`write_text`，非原子，读时容错）；
  4. 失败：`stale = _read_cache(short)` 存在 → warn 并用旧缓存（`train_url` 修正为当前网址）；否则 `auto_switch` → `find_latest_training(log)`：
     - `candidate_short_names(today)`：`for yy in (y, y-1, y+1, y-2, y+2)` × `SHORT_NAME_PATTERNS=("{year}jjsqpx",)`（默认 2026-12 时顺序：2026→2025→2027→2024→2028）；
     - `probe_training(short, timeout=4.0)`：`_http_get(f"/teach/api_static/trains/{short}.json", timeout=4, retries=1)`，校验 `train.id` 存在；非 200/非 JSON/无 train → None；
     - 命中且不等于当前 → `_fetch_raw(url, short, info=探测到的 train_info)` → `_save_cache` → 返回；日志 warn `已自动切换到最新探测到的专题：{url}`；都不行 → 抛错。
- **缓存路径** `数据/cache/meta_{safe_short}.json`：与 `seed_data.json` 同构（`train_id,train_title,train_url,short_name,library_id,total_cap,period_conversion_ratio,modules[]`）+ `fetched_at`（epoch 秒）、`generated_from`。
- **界面检测**：见 §3；检测刷新时 `resolve_meta(..., auto_switch=False)`；`_handle_meta` 若同 short_name 且旧快照 key 一致则保留当前显示进度，否则重置为空快照。

### 7. 引擎策略（`_study_loop` / `_watch`）

- **恢复/前置**：`run()` 先打开日志（`settings["log_path"]` 追加；否则新建 `run_*.log`），写开场日志（专题名、short、网址、模块/视频/总学时；启动说明）；`_launch()` 按设置 browser：`自动选择`=[msedge, chrome, 内置 chromium]、`Microsoft Edge` 只 msedge、`Google Chrome` 只 chrome；`launch_persistent_context(user_data_dir=数据/浏览器资料, no_viewport, locale=zh-CN, ignore_default_args=["--enable-automation"], args=[autoplay-policy…, disable-blink-features=AutomationControlled, no-first-run, start-maximized…])` + `add_init_script(HIDE_JS)`；`_goto_training` 等 2.5s → `_is_logged_in` → 否则 `_wait_for_login`。
- **首轮读进度**：`_read_progress_retry(3)`；失败且 `login` → 重新 `_wait_for_login`；成功 → `snapshot`、`_emit`、`_handle_enroll`；`snap.complete` → `completed`（日志“检测到 … 已全部认定，无需再学习！”）。`_read_progress`：注册 `page.on("response")` 匹配 URL 含 `courses_period/actions/list`；goto 培训页；最多等 26s，每 320ms 检查已捕获响应并 `normalize_map`；无响应且 `LOGIN_CHECK_JS.logged_in is False` → `("login")`；否则 DOM 兜底 `_dom_progress_map`（`div[class*="index-module_box_"]` 文本，正则 `已学习\s*([0-9.]+)`，按课程标题最长匹配）。
- **主循环**（`while not stop_event`）：`pending=[未完成且未被 blocked]`，空 → `partial`；取第一个 `ms`：
  - `need = max(0, ms.cap - ms.recognized) + buffer`（`buffer` 设置，默认 0.10）；`planned = max(40.0, need * sec_per_unit * 1.03)`；`sec_per_unit` 初值 2700（`meta.period_conversion_ratio` 未直接用于计划，按 2700 起步再校准）。
  - 候选 `sorted(module.resources, key=lambda r: (-r.seconds, r.order))`，过滤 `skip_res`（已看完/无剩余）、`bad_res`（打开/就绪失败/异常）。
  - 对每个候选：`_open_study` → `_wait_video_ready(28)` → `STATE_JS` 取 `t0,d`：已 `ended` 或 `t0>=d-2.5` → 加入 `skip_res`；`prev=_last_pos[rid]` 且 `prev>240 and t0<prev-420` → 记 bad_res 跳过（续播位置异常）；`remaining=d-t0-0.8`，`want=min(remaining, planned-acc)`，`want<5` 跳出；`_watch(page, want, res)`。
  - 结果处理：`stopped` → 返回；`login` → 等登录后重读进度继续；`ended` → `skip_res` 并继续；`done` → `used.append`、日志“本段结束（+acc，累计）”；`stalled/timeout/no_video/error` → warn，adv≥30 计入 used，记 `bad_res`。
  - 候选耗尽：`got_login` → `_wait_for_login`后重读；`attempted==0 and acc<=0` → `blocked_modules.add(ms.key)`（日志“没有可播放的新视频，暂时跳过该模块”）→ continue；否则收尾核对：
    - `log` 本段累计、`_wait(2.0)`（可被停止打断）→ `_read_progress()`；返回 login → 等待登录；None → 稍后重试（2s）；否则 `new_snap`；`gained_pool = new_ms.raw_credit - ms.raw_credit`；`gained_rec = new_ms.recognized - ms.recognized`；
    - `gained_pool<=0.002 and acc>0` → 再等 3s 读一次；仍无 → 失败分支：`fail_streak+=1,total_fail+=1`，warn 日志，`used` 里的视频加入 `bad_res`；`fail_streak>=3` → block 该模块并清零；`total_fail>=10` → error 结束；若 `not used` 也会 block；
    - 成功（`gained_pool>0.002`）：`measured = clamp(acc/gained_pool, 900, 10800)`；`abs(measured-old) > old*0.06` → 直接 `sec_per_unit=round(measured,1)`，日志 `已校准节奏：每 1 学时约需观看 …`；否则 `0.55*old + 0.45*measured`；`fail_streak=0`；日志 `学时核对：…（本次 +x）` 与完整进度行（`_log_progress`）；
    - `snap.complete` → `completed`（日志“★ 全部 … 学时已认定完成！”）。
- **`_watch(page, target_advance, res)`**：`rate=PLAY_RATE(1.0)`、`mute=settings.mute`；每轮：停止检查 → 用户暂停（`pause_event`）→ `_pause_video`、`_set_status("已暂停")`、日志、等待恢复（重启 `last_t/last_move/last_status_adv`）→ 点弹窗「我知道了/知道了」（`modal_only=True`，点后等 0.4s）→ `STATE_JS` → `has=False` 等 22s 判 `no_video` → `flags.login` → 返回 login；`abnormal` 仅 warn（每轮会重复记，可忽略）；`ended` 或 `t>=d-0.35 且未暂停` → 计入末段增量 → 暂停 → 等 1.2s → 返回 `ended`；播放中：合法 `delta`（`<= rate*dt*1.9+3.5`）才计入 `advance`，否则视为拖动/续播跳变不计；`last_t=t,last_time=now`；`advance>=1.0` 且（首刷或 `advance-last_status_adv>=3.0`）→ `_set_status(f"播放中：{title14} 已看 {fmt(advance)} / 目标 {fmt(target)}")`；`ENFORCE_JS(rate,mute)`；`advance>=target` → 暂停、等 1.2s → `done`；暂停态每 2.2s `PLAY_JS(big=not played_since_resume)`；看门狗 paused 75s / playing 80s → `stalled`；总超时 → `timeout`；每轮 `wait_for_timeout(650)`。
- `_wait_video_ready(page, 28)`：循环 `_dismiss_tip_modal` → `STATE_JS`：`flags.login` → login；`has && d>1 && ready>=1` → ok；每 0.5s；超时后再查 flags → login/locked/timeout。
- `_open_study`：goto 学习页 URL → `_wait(1.6)` → 非 `basic` 且未登录 → login；URL 含 `courseDetail` → ok；否则尝试点「开始学习/继续学习」并跟踪新标签（bring_to_front、等 0.6×10 看 URL）；flags 判 login/locked；否则 `redirect`。`_handle_enroll` 点「立即报名」→ 等 2.5s → 弹窗点 确定/确认/立即报名 → 等 2.5s → 关闭 wenjuan 新标签。
- 日志级别：引擎自己写 `[HH:MM:SS] [level] msg` 到 `_log_fp` 并回调界面；`run()` 末尾 finally `_cleanup`（关 context、关日志）→ 若 stop_event 且非 completed/error → 结果改 `stopped`、状态“已停止”。

### 8. 已修问题清单（避免回退）

1. `_study_loop` 引用未定义 `rate`（原为 `_watch` 局部）→ 改常量 `PLAY_RATE`。
2. 平台反倍速：原设置 2.0x → 删除倍速设置项，固定 1.0x（`config.py` 不再有 `speed`）。
3. `normalize_map({})` 曾返回 None → 新账号空进度被当“解析失败/未登录”死等 → 空 `{}`/`[]`/null（响应码正常时）返回 `{}`；错误码仍 None。
4. Tk 布局：状态栏被日志卡片挤出窗口 → 状态栏先 `pack(side="bottom")` 再建 body；`🎉` 显示为方框 → 改 `★/✓/▶`（`_watch` 日志等）；日志 `Text height=7`；默认窗口 1000×880。
5. `_poll` 被直接调用时叠加 `after` 定时器、销毁后报 `invalid command name ..._poll` → 单 `_poll_after_id`、`<Destroy>` 绑定取消、`_destroyed` 守卫；测试里静默。
6. 检测与开始并发 → `_detecting` 标志 + 按钮开关；`_on_start` 先 `parse_train_url` 校验，非法网址仅记日志/状态不建线程；`_on_detect` 拒绝在运行/检测中重复触发。
7. `_detect_job` 刷新传 `auto_switch=False`（已选专题不再二次探测切换）。
8. 单门课程 relative_info/fulls 失败曾拖垮整个专题 → 逐课 try/except + warn，保留课程（0 视频）；active 为空、全部课程 0 视频 → `DiscoverError`，不写空缓存。
9. 课程 `status` 过滤过严（只认 1）→ 只排除 `0/"0"/False`。
10. 界面复用旧快照只比长度 → 比 key 列表（+ short_name）。
11. `_wait_for_login` 用户全关浏览器后死循环 → `_active_page()` 返回 None 时结束等待并 warn。
12. 日志落盘：专题解析日志曾只在界面显示 → `settings["log_path"]` 贯穿 `_on_start → _run_job dlog/检测 dlog` 与引擎 `run()` 追加写同一 `run_*.log`；检测写 `detect_*.log`；`_closing` 时 `_handle_finished` 不弹框（`messagebox` 之前会卡住关闭）。
13. 手动登录文案明确：界面说明/日志写明“账号、密码、勾选协议、滑块验证全部由你手动操作，程序只检测登录态、不代替登录”。
14. `load_cached_meta`/`_read_cache` 对缓存目录异常容错（返回 None/{}，不炸启动）。
15. 自动探测慢/无反馈 → `find_latest_training` 逐候选打 info 日志、`probe_training` timeout=4s/retries=1。
16. `discover` 单课失败隔离 + `test_empty_active_courses_raises` 等回归用例。
17. **断点续学 / 每年模块变化的本地记忆**：原先只有单个 `数据/最近进度.json`（换年覆盖旧记录，界面只在启动时读一次，切换回旧专题看不到记录）；现改为 `core/smartedu/state.py` → `数据/暑期研修/进度/{short}.json` 按专题分文件保存进度快照+实测校准节奏；`_handle_meta` 切换专题时用 `_restore_snapshot_for` 载入该专题自己的记忆并写日志「已载入本专题上次保存的本地进度」；结构不一致（模块 key 变了）自动忽略旧快照不混用；引擎 `_emit` 也写快照（控制台/tools 运行同样记住），`_study_loop` 开头 `state.load_calibration` 沿用上次节奏并在校准后 `state.save_calibration` 回写；快照与校准写同一文件经 `RLock` 读改写互不覆盖；日志「检测到全部 … 学时」「★ 全部 … 学时」改为读 `meta.total_cap`（不再写死 10，适配学年总学时变化）。

### 9. 适配指南（平台改版时改哪里）

| 变化 | 改法 |
|---|---|
| 某年换网址、短名仍形如 `xxxx` | 不改代码：界面粘新网址，或点「检测最新专题」，或旧地址 403 自动切换 |
| 年度短名规律变了（不再 `{年}jjsqpx`） | `core/discover.py` 顶部 `SHORT_NAME_PATTERNS` 加模式（`{year}` 占位）；主页域名变了改 `TRAIN_URL_TMPL` |
| 静态数据路径/字段变了 | 只改 `core/discover.py`：`_fetch_raw`（接口路径）、`build_meta_dict`（字段名：train/train_phase_list/course 字段/activity_resources 字段）。用浏览器抓包或自写脚本对照；`core/smartedu/seed_data.json`/缓存结构即目标格式|
| 平台新增非视频学习项 | `build_meta_dict.collect_resources` 只收 `resource_type=="video"`；其它类型若将来计学时需扩展引擎（`_watch` 只能播 video） |
| 学习提示弹窗按钮文案/容器变了 | `core/engine.py`：`_watch` 里的 `["我知道了","知道了"]`、`_dismiss_tip_modal` 默认 `("我知道了","知道了")`；容器选择器在 `CLICK_TEXT_JS` 的 `[".ant-modal", ".ant-modal-root", ".fish-modal", "div[role=\"dialog\"]", ".el-dialog", ".el-message-box", ".layui-layer"]`。用界面日志/截图或自写 JS 扫描现场（列出弹窗 txt 与按钮文案）|
| 进度接口变了 | `core/progress.py: normalize_map`（字段名/包装层）；DOM 兜底 `engine._dom_progress_map` + `DOM_PROGRESS_JS`（`index-module_box_`） |
| 登录检测误判 | `LOGIN_CHECK_JS`（host/URL/「登录」按钮判定）；`_wait_for_login` 只在 `st.logged_in && "basic.smartedu.cn" in url` 时通过 |
| 视频页面换了播放器/时长属性 | `STATE_JS`/`PLAY_JS`/`PAUSE_JS`/`ENFORCE_JS` 依赖 `<video>` 元素（`currentTime/duration/paused/ended/readyState/playbackRate/muted/seeking`）；`_PICK_VIDEO` 选可见面积最大 video |
| 每学时对应观看时长变化 | `sec_per_unit` 初始取本地记忆（`state.load_calibration(short)`），无记忆默认 2700（`_study_loop`），运行中按实测校准（900~10800，变化>6% 直接采用，否则 0.55/0.45 平滑）并存回；`period_conversion_ratio` 来自 train 数据，可把默认初值改为它 |
| 打包 exe（当前未做，用户要求不打包） | 见 §12 |

### 10. 测试清单（62 用例，`python -m unittest discover -s tests -p "test_*.py"`，~30s）

- `tests/smartedu/test_progress.py`（13）：`MetaTest`（模块与 cap、资源完整性、`ti_from`、阶段子课 ti、`course_by_id`）；`NormalizeTest`（各包装/列表变体、空数据 0 学时、非法/错误码）；`EvaluateTest`（截图场景 10/10 已学习 17.86 → complete；全新账号；独立课程封顶；阶段池与 cap；边界 0.005）。
- `tests/smartedu/test_state.py`（5）：本地断点记忆——快照保存/还原与文件位置 `数据/进度/{short}.json`；按专题隔离（2099 与 2026 各自文件、互不混用、校准各自独立）；快照与校准写同一文件互不覆盖；校准夹取 900~10800/非法忽略/坏 JSON 容错；模块结构 key 不一致或短名不符拒用旧快照。
- `tests/smartedu/test_discover.py`（22）：`ParseTrainUrlTest`；`BuildMetaDictTest`（**与内置种子逐条一致 841 视频** 用 `tests/fixtures`；合成 2099 年；study_time 回退 duration）；`ResolveMetaTest`（联网→缓存→离线；过期刷新/旧缓存兜底；失败抛错；单课失败隔离；全视频失败不缓存；空课程报错；旧地址 403 自动切换并缓存）；`LatestTrainingTest`；`ConfigTrainUrlTest`。
- 原独立版 `test_ui_smoke.py`（13）随旧界面移除；统一界面由 `tests/test_unified.py` 覆盖：三模块配置读写/默认网址、`LearningEngine._detect_site` 按模块分流、`App` 模块切换（网址记忆/学习模式显隐/检测按钮/设置收集）。
- `tests/smartedu/test_engine_mock.py`（9，需本机 Edge/Chrome，否则 class skip）：`WatchTest`（到点 done、advance≈target、倍速惩罚=0、被暂停自动恢复、自然 ended、实时状态“已看/目标”）；`MiscTest`（学习页 URL、DOM 卡片解析）；`LoopTest`（截图场景已完成不打开视频；部分完成只补缺口；全新账号完成 5 模块且总量≈10×2700×1.03；**校准沿用与回写**：预置 1800 秒/学时 → 首段计划 927 秒，入账后回写 2700 并保存快照；state 写入临时目录不碰真实数据）。
- 模拟/测试约定：`BrowserCase` 无头启动 Edge/Chrome（msedge→chrome→内置）；`MockPlatform` 本地 HTTP 线程服务 `/training` 与 `courses_period`（`credit` 记账）；`FastEngine._watch` 瞬间按 2700s/学时记入 `credit`；视频页用 `Object.defineProperty` 在真实 `<video>` 实例上模拟时间轴与 >1.2x 反倍速；`LoopTest` 把 `core.smartedu.paths.data_dir` 指到临时目录。

### 11. 已知限制 / 未验证项 / 下一步

1. **未线上验证（首要）**：真实「未学满账号」的学时入账与自动校准闭环。首次拿到这样的账号：用统一界面（选「暑期研修」）跑，检查 `数据/暑期研修/日志/smartedu_*.log`：是否出现 `学时核对：…（本次 +x）`、`已校准节奏：每 1 学时约需观看 …`、`本段结束（+…，累计 …）`、以及模块完成后进度行；若平台未入账，连续 3 次会跳过该模块（`连续多次未计入学时，暂时跳过该模块`），连续 10 次整体报错。
2. 若真实学习页出现**未被识别的新弹窗**：`_watch`/`_wait_video_ready` 日志不会报“关闭提示弹窗”，可能表现为长时间不动 → 看界面日志或自写脚本扫描现场弹窗的文本/按钮，把按钮文案与容器 class 补进 `core/smartedu/engine.py`（`CLICK_TEXT_JS` 选择器、两处文案元组、必要时 `_dismiss_tip_modal`）。
3. 自动探测只认 `{year}jjsqpx` 规律；规律变化需改 `SHORT_NAME_PATTERNS` 或直接粘网址。
4. 只播 `resource_type=="video"`；非视频资源（文档/测验）不计入学时也不处理。
5. `tests/fixtures/` 6.2MB 为真实快照：删掉会让 `test_build_matches_bundled_seed` 失败（先改测试再删）。
6. 缓存写入非原子（`write_text`）；中断可能留下坏 JSON，`_read_cache` 已容错为无缓存（会重取）。
7. `数据/浏览器资料` ~100MB 且与设备/系统账号绑定，不跨机拷贝；`config.json` 不含账号密码。
8. 登录动作（协议、滑块、验证码）全部依赖用户；原生 JS alert/confirm 会被自动 accept（登录页若弹出“请勾选协议”等原生提示会被自动关闭但不会替用户勾选）。
9. `_watch` 中 `abnormal` 页面提示每轮都会写 warn（频率 0.65s），若真遇到可加去重节流——不影响功能，暂未改。
10. 潜在小优化（不急）：`sec_per_unit` 初值可读取 `meta.period_conversion_ratio`；`开始学习` 在检测日志写完后（检测结束）自动接着跑，目前需要再点一次。

### 12. 打包说明（当前未做；用户明确要求不打包 exe）

如将来要打成单文件 exe：
- 在项目根建 `hooks/hook-playwright.py`：`hiddenimports = collect_submodules('playwright')`、`datas = collect_data_files('playwright', include_py_files=True)`；customtkinter 需 `collect_data_files('customtkinter')`；
- PyInstaller spec（入口统一 `main.py`）：`datas=[('core/smartedu/seed_data.json','core/smartedu')]`、`hiddenimports=['playwright.sync_api','playwright._impl._connection','playwright._impl._driver','customtkinter']`、`excludes=['numpy','pandas','matplotlib','scipy','cv2','torch',…]`；`EXE(..., name='继续教育自动学习工具', console=False)`（onefile）；
- `core/smartedu/paths.py:bundle_dir()` 已兼容 `sys._MEIPASS`（`meta.seed_path()` 读 `_MEIPASS/core/smartedu/seed_data.json`）；`数据/` 在 exe 同级目录；仍不内置浏览器（用系统 Edge/Chrome）；
- 打包前必跑 `tests/logic_test.py`、`tests/test_unified.py`、`python -m unittest discover -s tests/smartedu -p "test_*.py"`；打包后需在干净机器实测「启动→选模块→手动登录→读进度」。
- 历史经验（2026-12-22 曾起草后按用户要求删除）：PyInstaller 6.x + license 正常；体积约 ~100MB+（playwright driver 占大头）。

### 13. 关键常量与数据文件索引

- 用途声明：`core/__init__.py: DISCLAIMER = "仅供学习交流"`（主标题 `head_title`、窗口标题 `root.title`、`_handle_meta` 改标题时均保留；UI 测试 `test_initial_state` 断言）
- 播放速度 `core/engine.py: PLAY_RATE = 1.0`
- 缓存/CDN/命名 `core/discover.py: CACHE_TTL = 6*3600`、`SFILE_HOSTS`、`TRAIN_URL_TMPL = "https://basic.smartedu.cn/training/{short}"`、`SHORT_NAME_PATTERNS = ("{year}jjsqpx",)`
- 默认网址/设置 `core/config.py: DEFAULT_TRAIN_URL`、`DEFAULT_SETTINGS`（`browser, buffer, mute, train_url`）
- 认定/快照 `core/progress.py: complete = recognized >= cap-0.005`；`Snapshot.complete` 非空且全完成
- 选片 `core/engine.py: planned = max(40, need*sec_per_unit*1.03)`、`remaining = d-t0-0.8`、`want=min(remaining, planned-acc)`、`want<5` 停
- 断点记忆 `core/smartedu/state.py`：`数据/暑期研修/进度/{short}.json`；`SEC_PER_UNIT_DEFAULT=2700`、夹取 `900~10800`、保留 1 位；`RLock` 读改写；快照还原校验 `short_name` + 模块 key 列表一致
- 校准 `sec_per_unit` 初值来自 `state.load_calibration(short)` 否则 2700，夹 900~10800，阈值 6%，平滑 0.55/0.45，回写 `state.save_calibration`；失败 fail_streak 3 封模块、total_fail 10 报错
- 看门狗 `_watch`：暂停态 75s、播放态 80s → stalled；超时 `(target/1.0)*1.9+240`；轮询 650ms
- 学习提示按钮文案 `["我知道了","知道了"]`（`_watch`、`_dismiss_tip_modal`）
- 进度接口匹配 `"courses_period/actions/list"`；DOM 兜底 `index-module_box_`；`已学习` 数值正则
- 文件：`数据/config.json`（统一设置，含 `module/url_smartedu/buffer/mute`）、`数据/暑期研修/cache/meta_{short}.json`、`数据/暑期研修/进度/{short}.json`（断点记忆）、`数据/暑期研修/日志/smartedu_*.log`、`数据/暑期研修/浏览器资料/`
- 关键常量：`CACHE_TTL=21600`、超时候选 `probe_training timeout=4s`、`_wait_video_ready 28s`、`_read_progress 26s`、`_goto_training 后等 2.5s`、`_on_dialog` 自动确认

### 14. 交接检查清单

- [x] 源码、测试、夹具、`README.md`、技术记忆、requirements 均在统一工程 `继续教育自动学习工具/`（`core/smartedu/` 为暑期研修核心）。
- [x] 已删 `_probe/`、`数据/`、`__pycache__/`；`数据/` 运行时自建。
- [x] `python -m unittest discover -s tests/smartedu -p "test_*.py"` → **49 tests OK**（progress 13 + state 5 + discover 22 + engine_mock 9）；根级 `logic_test.py`、`test_unified.py`、`e2e_test.py`、`e2e_qlteacher_test.py` 全过。
- [x] 统一工程源码、测试与文档已整备（git 已提交）。
- [ ] 新电脑第一次运行：`pip install -r requirements.txt` → `python main.py` → 选「暑期研修」→ Edge 手动登录（协议 + 滑块）→ 看 `数据/暑期研修/日志/smartedu_*.log`。
- [ ] 用未学满账号跑一次真实闭环，把 §11.1 的日志证据补到本文件。
