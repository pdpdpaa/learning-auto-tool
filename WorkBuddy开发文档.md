# 继续教育自动学习工具 · WorkBuddy 使用与适配开发文档

> 版本 1.0 · 2026-12-23
> 用途：把这份文档交给任意一位老师的 WorkBuddy，WorkBuddy **不安装、不运行任何学习软件**，直接用自己的浏览器操作/自动化能力帮老师完成继续教育学习；登录后先自检，平台改版或跨年度自动探测、自动适配，并把结果记下来供下次复用。
> 范围：潍坊市公需课/专业课（ylxue 插件平台）、教师教育网（qlteacher）、国家中小学智慧教育平台暑期研修（smartedu）。
> 声明：仅供本人完成继续教育学习使用，不得用于营利；不代填账号密码、不绕过验证码/人脸/监考/付费。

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
1) 用一句话问我：这次学哪个模块（① 公需课/专业课 ylxue　② 教师教育网 qlteacher　③ 暑期研修 smartedu）、学习网址是什么（不知道就给默认网址）、界面语言/偏好（如是否静音、遇到考试选自动还是暂停等我）。
2) 打开 Edge 或 Chrome 进入该网址，把浏览器窗口留给我，提醒我在窗口里手动登录（我不需要告诉你密码，你也不要索取或填写账号密码）。
3) 我登录后你说「已检测到登录」，然后执行文档 §7 的【登录后自检】，把自检报告先发我一份。
4) 自检通过后按对应模块流程（§4/§5/§6）开始学习；每完成一门/一个活动或每 5 分钟汇报一次进度。
5) 全部完成后按 §10 输出完成报告，并保存学习记录与适配记录（§8.4）。

硬性规则：手动登录；固定 1.0× 静音播放（绝不倍速）；不得重复提交试卷/重复上传；遇到人脸识别、监考、作业/资源下载等人工项就停下来告诉我；浏览器窗口保持打开；平台状态以网站显示为准。
```

### 1.2 继续上次 / 每年再用

```text
请阅读《WorkBuddy开发文档.md》和我的学习记录文件（若存在：学习记录/适配记录.md 与 学习记录/进度.md），按上次记录的网址、规则和进度继续。先做【登录后自检】（§7），确认平台有没有改版/换年度；有变化按 §8 自主适配并告诉我改了什么；然后继续未完成的部分。
```

---

## 2. 三个模块速查

| 模块 | 默认/常用网址 | 学时/完成判定（以平台为准） | 典型节奏 |
|---|---|---|---|
| ① 公需课 / 专业课（ylxue 插件平台） | 昌邑 `http://www.wfgyxx.cn/`；坊子 `https://www.fzqwdx.net/`；潍坊其它区县同类站点 | 培训班进度 100% / 课时列表标「已学完」 | 极速模式可几秒到几分钟学完 1 课时（平台记为已学完才有效）；失败自动回退 1× 原速 |
| ② 教师教育网（qlteacher） | `https://yxjc.qlteacher.com/project/{项目编号}/lesson/learn`（每年项目编号会变，如 `cz2026`） | 课程列表状态 `lessonLearnStatus.status ∈ {1,2}`（1 已完成 / 2 超时完成） | 视频按视频本身时长 1× 播放；图文/文档/链接由页面组件计时上报；考试自动/人工 |
| ③ 暑期研修（smartedu） | `https://basic.smartedu.cn/training/2026jjsqpx`（短名 `{年份}jjsqpx`，换年换网址） | 每个模块「已认定学时 ≥ 模块上限」（2026 年 5 模块共 10 学时） | 只播凑够学时缺口的视频片段，1× 原速，约 40~50 分钟/学时 |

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

### 10.1 完成标准（三模块分别判定）

| 模块 | 完成标准 |
|---|---|
| 公需课 / 专业课 | 所有已选培训班进度 100%；或老师指定目标课时全部显示「已学完」；如有考试/问卷，提醒老师人工完成 |
| 教师教育网 | `lessons/my` 全部课程 `lessonLearnStatus.status ∈ {1,2}`；或每门 `course` 所有必学活动已完成（`finished`/活动状态达标）；如开「监测新课」则持续轮询直到老师叫停 |
| 暑期研修 | 每个模块 `已认定学时 ≥ 模块上限 - 0.005`（2026 年即总认定 10/10 学时）；或达到老师指定的学时目标（如只学某几个模块） |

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
