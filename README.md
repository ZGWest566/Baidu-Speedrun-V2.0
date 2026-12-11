# 百科竞速 2.0 · Baike Speedrun Desktop

用 **PyQt6 + PyQt-Fluent-Widgets + QtWebEngine** 重写的桌面版。主界面是 Fluent 原生 UI，使用实色主题背景；开始游戏后直接内嵌百度百科原页面，右侧显示目标、计时器和路径。

![首页](docs/home.png)

![对局](docs/game.png)

![胜利](docs/victory.png)

## 功能

- **Fluent 原生界面**：`FluentWindow`、深浅主题、导航栏、卡片和 Fluent 对话框。
- **内嵌百度百科**：`QWebEngineView` 直接打开 `baike.baidu.com` 原页面，不是快照。
- **内链同页跳转**：注入脚本把百度百科正文内链的 `target="_blank"` 改为当前页，并拦截点击。
- **自动计时 / 自动路径**：到达每个词条后读取 `h1`，自动记录路径、步数和分段用时。
- **路线回退**：浏览器后退或回到旧词条时，路径回退到对应节点，不新增记录。
- **随机词条池**：默认 140 篇推荐词条，抽两个不同词条；可在设置页快速编辑，支持粘贴百度百科链接。
- **固定挑战**：8 条经典路线，记录每个关卡的个人最佳。
- **成绩记录**：随机最佳、经典最佳、最近对局，本地 JSON 保存。
- **到达目标**：Fluent 胜利对话框，显示用时、步数、经过词条和完整路径。

## 运行

要求 **Windows 10/11**、Python 3.10+（本机用 3.14 测试）。

```powershell
cd v2.0
python -m pip install -r requirements.txt
python main.py
```

或者双击 `run.bat`。

依赖：

```text
PyQt6
PyQt6-WebEngine
PyQt6-Fluent-Widgets
```

## 使用

1. 首页选择「随机竞速」或「固定挑战」。
2. 点「开始游戏」，右侧会加载百度百科起点词条。
3. 只点正文里的内链；内链会在同一个网页视图里跳转。
4. 右侧栏实时显示目标、计时、步数和路径。
5. 到达目标后弹出胜利对话框，可「再来一局」或「返回首页」。

### 随机词条池

设置页 →「随机词条池」：

- 每行一个词条；
- 支持粘贴 `https://baike.baidu.com/item/...` 链接；
- 至少保留 2 个；
- 「恢复默认」回到 140 篇推荐词条；
- 保存后下一次随机开局立即生效。

### 路线回退

- 点对局页左上角返回按钮，或浏览器后退，回到上一个词条；
- 路径会回到上一个节点，步数同步减少；
- 前进或点新链接，从回退点继续记录。

## 关于背景

2.0 使用**实色 Fluent 背景**，已彻底关闭 qfluentwidgets 默认开启的 Mica / 透明效果。

原因是 `QWebEngineView` 的原生子窗口与 Mica/透明顶层窗口叠加时，在部分显卡、远程桌面和 Windows 版本上会导致页面切换后整窗变黑。为保证首页 → 对局 → 首页稳定显示，所有页面都使用不透明背景。

## 目录

```text
v2.0/
  main.py                 入口
  app/
    config.py             路径、QSettings、主题
    store.py              index.json 读取、词条池、成绩记录
    engine.py             开局、路径、计时、目标判定
    webview.py            QtWebEngine + 百度百科内链注入
    home.py               首页
    game.py               对局页（网页 + 右侧栏）
    records.py            记录页
    settings.py           设置 / 词条池
    dialogs.py            胜利对话框
    window.py             FluentWindow / 页面调度
  data/index.json         词条图 + 固定关卡（来自 v1.0）
  assets/icon.png         应用图标
  docs/                   截图
  requirements.txt
  run.bat
```

## 数据

- 词条图、固定关卡来自 `data/index.json`（140 篇，8 条关卡）。
- 成绩保存在 `%LOCALAPPDATA%\BaikeSpeedrun\records.json`。
- 百度百科 Cookie / 缓存保存在 `%LOCALAPPDATA%\BaikeSpeedrun\web_profile`。

## 限制

- 需要桌面端，不支持移动端。
- 百度百科可能有验证码 / 安全验证，需要在网页视图里手动完成。
- 通过地址栏直接输入目标词条无法防作弊，判定为荣誉制。
- Ctrl/中键点击仍可能由网页自身打开新窗口，这类操作不会记录路径。

## 打包（可选）

```powershell
python -m pip install pyinstaller
pyinstaller --noconfirm --windowed --name BaikeSpeedrun ^
  --add-data "data;data" --add-data "assets;assets" main.py
```

QtWebEngine 的运行时文件较多，打包后请在本机执行一次确认。
