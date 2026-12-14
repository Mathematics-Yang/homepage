# Jianan Yang · Mathematics-Yang

[Mathematics-Yang](https://github.com/Mathematics-Yang) 的中英文学术主页，收录研究论文、教育与实习经历，以及面向初学者的开源教学项目。Flask 服务和静态站点共用一套 Jinja 模板，CSS 和 JavaScript 无需前端构建工具。

每次访问默认显示英文。页眉可切换中文和英文，深浅色默认跟随系统，也会记住手动选择。页面支持放大论文配图、复制 BibTeX 和查看 GitHub Star 趋势。点击头像或页脚的壁纸链接可查看个人壁纸。

页面结构参考 [Rongsheng Wang 的学术主页](https://github.com/w-r-s/w-r-s.github.io)。全屏背景采用为本站设计的[秦岭日夜山景](assets/qinling-prompts.md)，分别适配横屏和竖屏。

## 本地预览

使用 Python 3.10 至 3.13，在仓库根目录执行以下命令。仓库已附带 GitHub 数据快照，首次预览无需配置令牌。

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py run
```

**macOS 和 Linux**

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python app.py run
```

打开[本地主页](http://localhost:5000)或直接查看 [Star 趋势](http://localhost:5000/#github)。按 `Ctrl+C` 停止预览。

## 常用命令

下表中的 `python` 指虚拟环境的解释器。若未激活虚拟环境，可像上面一样使用完整路径。使用 Bash 时可通过 `PYTHON_BIN` 指定解释器，例如 `PYTHON_BIN=./.venv/bin/python bash scripts/homepage.sh build`。

| 操作 | Python | Bash |
| --- | --- | --- |
| 安装依赖 | `python -m pip install -r requirements.txt` | `bash scripts/homepage.sh install` |
| 本地预览 | `python app.py run` | `bash scripts/homepage.sh run` |
| 运行测试 | `python -m unittest discover -s tests -v` | `bash scripts/homepage.sh test` |
| 导出静态站点 | `python app.py build` | `bash scripts/homepage.sh build` |
| 从 GitHub 刷新数据 | `python scripts/update_github_stats.py` | `bash scripts/homepage.sh update-stats` |

[Python 入口](app.py)和 [Bash 脚本](scripts/homepage.sh)都支持 `--help`。`python app.py` 默认启动预览，原有的 `python app.py generate_static` 仍可用于导出。构建命令只写入本地的 `static_build/`，发布步骤见下文。

## 更新主页

| 要修改的内容 | 文件位置 |
| --- | --- |
| 英文与中文简介 | [introduction.en.md](content/introduction.en.md) · [introduction.zh.md](content/introduction.zh.md) |
| 个人资料、动态、论文、经历、项目说明和主题配置 | [content/profile.json](content/profile.json) |
| 页面布局、通用组件、论文和项目卡片 | [templates/](templates/) |
| 样式、字体和图标映射 | [public/styles.css](public/styles.css) |
| 语言切换、导航、图表、图片查看和复制 | [public/homepage.js](public/homepage.js) |
| 头像和个人壁纸的原图、秦岭背景生成记录 | [assets/source/](assets/source/) · [qinling-prompts.md](assets/qinling-prompts.md) |
| 发布用的 WebP 图片和字体 | [public/media/](public/media/) · [public/fonts/](public/fonts/) |
| 自动生成的 GitHub 数据快照 | [content/github-stats.json](content/github-stats.json) |

### 维护个人资料

在 [profile.json](content/profile.json) 中修改以下字段后，重启 Flask 或重新导出静态站点。

- `name` 是学术署名，`name_zh` 可在旁边显示中文名。`github_url` 决定页眉账号和统计来源，`updated` 控制页脚日期。
- `news` 只收录论文发布和教育、实习等经历，按月份倒序排列。中英文正文支持 Markdown，超过四条时可展开。教学仓库和课程资料放在开源项目区。
- `selected_articles` 中的作者顺序、日期和 arXiv 信息同时用于论文列表与 BibTeX。动态可通过论文的 `id` 链接到对应条目。每篇配图在 `public/media/` 中提供 `{figure}.webp` 和 `{figure}-preview.webp` 两个版本。
- `featured_projects` 指定优先展示的项目及顺序，`project_descriptions` 保存双语说明。若新增项目尚未收录，请刷新 GitHub 数据。
- `personal` 保存页末的个人随笔。`toolkit` 每组包含双语标题和一份共享工具列表。

更换头像或个人壁纸时，在 [assets/source/](assets/source/) 保留原图，再更新 [avatar.webp](public/media/avatar.webp) 或 [background.webp](public/media/background.webp)。Flask 会将旧的根路径重定向到新地址，静态页面直接使用新路径。

### 文件命名约定

| 文件类型 | 约定与示例 |
| --- | --- |
| Python 模块和测试 | 小写单词用下划线连接。测试文件以 `test_` 开头，如 [test_homepage.py](tests/test_homepage.py)。 |
| 双语正文 | 同一主题共享文件主名，语言代码放在扩展名前，如 `introduction.en.md` 和 `introduction.zh.md`。 |
| 其他自定义文件 | 使用小写，多词用连字符连接，如 `github-stats.json`、`phase-tree-preview.webp` 和 `update-github-stats.yml`。 |
| 第三方资源 | 来源写在所在目录的 `NOTICE.md`，随附许可命名为 `LICENSE-<名称>.txt`。字体文件保留内容哈希。 |
| 工具入口和项目文档 | 沿用 `Dockerfile`、`README.md`、`LICENSE` 等通行名称。 |

文件名和引用中的大小写须完全一致。重命名时同步更新模板、脚本、工作流和文档链接。

## GitHub 数据

[开源项目区](templates/projects.html)展示全部公开仓库的 Star 总数、最新月份新增数和累计曲线。可以切换近半年、近一年和全部时间，用鼠标、触摸或键盘方向键查看各月数据。旁边列出已收录项目中 Star 最多的三个仓库。

[刷新脚本](scripts/update_github_stats.py)读取当前仍保留的每一颗 Star 的 `starred_at` 时间，按 UTC 月份汇总。取消 Star 会影响对应历史月份，下次刷新后曲线也会调整。没有新增记录的月份沿用上月累计数，最后一个月只统计到快照生成时。项目列表最多收录 12 个项目，排除个人资料仓库、本站、归档仓库和 fork。

[GitHub Actions 工作流](.github/workflows/update-github-stats.yml)每六小时运行一次，也支持手动触发。请求失败或数量不符时保留原快照，数据不变时保留原时间戳。Flask 和静态导出优先读取与账号匹配的本地快照，缺失时再请求 GitHub。

如需提供令牌，可设置 `GH_TOKEN` 或 `GITHUB_TOKEN`。本地还支持根目录的 `github_token.txt`，该文件已从 Git、Vercel 和 Docker 构建上下文排除。请勿将凭据写入公开配置。

## 部署

- 使用 **GitHub Pages 等静态托管服务**时，运行 `python app.py build`，将 `static_build/` 的全部内容发布到站点根目录。资源使用相对路径，支持部署在子目录。导出会先在临时目录生成完整页面和资源，再更新输出目录。重复导出会清理顶层及 `media/`、`fonts/` 下已从 `public/` 移除的样式、脚本、图片和字体，并保留 `CNAME`、`.nojekyll` 等托管配置。长期发布的自定义资源请放入 `public/`。
- **Vercel** 使用 [api/index.py](api/index.py) 和 [vercel.json](vercel.json)。首页可在 CDN 缓存一小时，带版本号的资源和带哈希的字体支持长期缓存。
- **Docker** 使用 [Dockerfile](Dockerfile)。在仓库根目录运行 `docker build -t personal-homepage .`，再运行 `docker run --rm -p 5000:5000 personal-homepage`。

## 维护 Python 依赖

在 [pyproject.toml](pyproject.toml) 中修改依赖，用 uv 更新 [uv.lock](uv.lock)，再导出 pip、Docker 和自动更新任务共用的 [requirements.txt](requirements.txt)。本地预览和静态导出无需安装 uv。

```bash
uv lock
uv export --offline --locked --no-dev --no-emit-project --no-hashes --no-annotate --output-file requirements.txt
```

## 许可证

项目代码采用 [MIT License](LICENSE)。第三方资源的来源和许可见[字体许可](public/fonts/NOTICE.md)及[图片说明](public/media/NOTICE.md)。
