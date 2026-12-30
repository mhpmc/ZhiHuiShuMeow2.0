# ZhiHuiShuMeow2.0

智慧树/知到 智慧课程/翻转课自动刷课脚本

**当前版本：2.2** — 下载 [release](https://github.com/mhpmc/ZhiHuiShuMeow2.0/releases) 里的压缩包，解压后直接启动 `run.bat` 即可。

是 [ZhiHuiShuMeow] Sonamiの智慧树智慧课程刷课脚本，[LemSonami/FxxkZhiHuiShuMeow](https://github.com/LemSonami/FxxkZhiHuiShuMeow) 的 2.x 版本，主要更新了对翻转课的依赖。
目前还有基于前端共享课支持的 4.0 版本：https://github.com/Liang1jp/zhihuishu4.0

## 2.2 更新

- 适配智慧树前端改版：请求桥按函数名识别，登录后不再卡住；找不到桥会明确报错
- 终端菜单新增 `[6] 一键刷课`、`[7] 一键作业`
- DeepSeek 默认使用 `deepseek-flash` + 最高档思考（`reasoning_effort: max`）+ 官方联网搜索（`deepseek_web_search`，题目涉及时事会先搜再答）
- UI 换成水蓝色二次元猫娘主题：猫娘图做不透明背景层，UI 窗口半透明，背景图从面板后透出
- 文档、登录超时、接口异常等场景都会打印明确提示，不再默默等待

## 前置依赖

需要 Windows 和 Python 3.11+（安装 Python 时勾选 “Add Python to PATH”）。默认使用系统自带的 Edge，不需要额外下载浏览器。

首次运行 `run.bat` 会自动检查并安装 `script/requirements.txt` 里的 Playwright；如果自动安装失败，双击 `install.bat` 单独装依赖，或者手动执行：

```powershell
python -m pip install -r script/requirements.txt
```

## 运行

双击根目录的 `run.bat`，会先让你选运行方式喵：

```
[1] 终端：菜单选课、刷课、AI 答题，日志实时滚喵～
[2] 界面：窗口里选课、AI 答题喵～
```

回车默认走终端；在项目根目录执行 `.\run.bat` 也一样。

选择终端后会进一个小菜单：`[1] 读取课程 → [2] 选课 → [3] 刷课 → [4] 读作业 → [5] AI 答题 → [6] 一键刷课 → [7] 一键作业`。`[6]` 读完课程自动全选开刷；`[7]` 遍历全部课程找出未完成作业/测验，确认一次后全部用 AI 做完并提交（会先检查 DeepSeek Key 是否可用）；单项 AI 答案会在终端里列出来，输入 `y` 提交、`s` 只存草稿、回车取消。登录超时/接口报错都会打印喵喵提示，不会默默卡住。

带参数时跳过选择、直接走命令行，参数会原样传给 `script/run.py`，比如只处理指定翻转课：

```powershell
.\run.bat --flip-course 11542857
```

之后也可以直接运行 `python script/run.py`；默认使用系统 Edge，用 Chrome 时加 `--channel chrome`。

在打开的浏览器中，自行使用 `知到APP` 扫码登录。

**⚠WARNING 不要同时运行多个脚本 ⚠**

## 智慧树喵

之后，脚本便会**自动开始刷课**：

后台保持运行，可以直接最小化窗口后去干别的事。<br>
*注：但是**不要**把脚本终端界面或打开的浏览器关掉*

可以定期打开脚本窗口观赏猫猫的工作日志。<br>
如果遇到界面报错，就类似下面这样的：

```error
喵qwq 本次运行已停止：xxxxx。结果已经保存到xxxxx
```

直接关掉脚本，过段时间后重新打开即可。

## 界面（UI）

![界面预览](script/assets/ui_preview.png)

水蓝色二次元主题：背景是一张不透明的猫娘图（`script/assets/bg.png`，用独立底层窗口显示，不会透出桌面）；前面的 UI 窗口整体半透明（`-alpha 0.85`，可在 `ui.py` 里改数值），背景图会从面板后面透出来，顶部没有横幅。想换背景直接替换 `bg.png` 即可。窗口图标和状态栏小猫来自 [FreeGameSprites](https://freegamesprites.com/en/assets/catgirl-adventurer) 的 CC0 像素猫娘。

双击 `run.bat` 打开的小屋分四块：

1. **DeepSeek 官方 API**：填 API Key（默认 `https://api.deepseek.com`、模型 `deepseek-flash`），点“保存”写进 `script/config.json`，点“测试”看看猫猫能不能连上。做题默认开启 **联网搜索**（`deepseek_web_search` 服务端工具，搜索不计费、只算 token）和 **最高档思考**（`reasoning_effort: max`）；界面里可以勾选联网搜索、切换思考强度，也可以改 `config.json` 的 `web_search` / `reasoning_effort`。联网工具要求 `deepseek-flash` 模型。
2. **课程表**：点“读取课程”，智慧课程和翻转课都列出来；点“刷课 / 测验作业”两列切换勾选。
3. **作业 / 测验表**：给勾了“测验作业”的课点“读取作业/测验”，作业和章测试就都出来了；勾选要处理的条目。
4. **日志**：猫猫干活的全过程，实时刷。

要换成别人的账号，点 **“切换账号”**：会清掉旧登录态、打开扫码页，登录成功后列的就是新账号的课（换回来也一样点它）。

- “开始刷课”只处理课程表里勾了“刷课”的课；
- “AI 答题（选中）”只处理作业表里勾选的条目，全程只发数据包、不点页面：抓题 → DeepSeek 出答案 → **弹出确认窗口**（绿色=把握高、黄色=中等、红色=偏低，选中某题还能自己改答案），然后三个按钮：**仅保存草稿** / **确认提交** / **取消**，不点“确认提交”就不会交卷喵；
- 单选、多选、判断和问答类文字题都能做；填空题猫猫不猜，会写进日志；
- 带人脸识别 / 身份验证的正式考试会自动跳过，猫猫不做绕过；
- 只勾你想处理的条目，不勾的猫猫一根毛都不碰。

> `script/config.json` 里是 API Key，**打包发送前请删掉**；`script/.session`（登录缓存）和 `script/output`（运行报告）也是本机数据，不要一起发出去。

## 翻转课学习资源

登录后脚本还会自动读取账号下的翻转课，按“学习资源”逐条处理：

- 视频：每 30 秒一批上报 `saveStuStudyRecord`，每 5 批读回一次进度；
- 文档 / PPT / PDF：调用一次 `stuViewFile`，再把 0/1 读回来核验；
- 作业 / 测验：命令行模式下不处理，脚本不会替你作答；要用 AI 答作业 / 测验，请走上面的界面；
- 压缩包（zip/rar）：网页只提供下载，脚本不猜它的完成方式，会留在“未完成”计数里。

只处理指定翻转课（课程 ID 或 `studyResource` 网址，可重复）：

```powershell
python script/run.py --flip-course 11542857
```

跳过翻转课，只刷智慧课程：

```powershell
python script/run.py --no-flip
```

## 一些附加功能（不重要）

`--interval 2` 调整批次间隔，支持 0.5～60 秒；<br>
`--login-timeout 1800` 调整等待登录时间；<br>
`--course 11542857` 只刷指定智慧课程（可重复）；<br>
`--no-smart` 跳过智慧课程，只留翻转课；<br>
`--profile .session-other` 用指定账号档案目录（换人刷时用，默认 `.session`）。

按 `Ctrl+C` 可以强制停止命令行运行。

已在脚本中登陆过一次后，后续重新打开脚本会免登录**直接登入**；<br>
想登出请运行：

```powershell
python script/run.py --fresh-login
```

脚本来源于suda，为vibe coding作品

## 都给我去看超时空辉夜姬喵