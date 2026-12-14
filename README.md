# Jianan Yang · Personal Homepage

[Mathematics-Yang](https://github.com/Mathematics-Yang) 的个人学术主页，展示研究、论文、教育经历与开源项目。使用 Flask、Jinja、原生 CSS 和 JavaScript，支持动态服务和静态导出。

每次打开或刷新都以英文显示。页眉的 EN 和中文按钮只切换当前页面的语言，切换时尽量保留阅读位置。配色默认跟随系统，浏览器会记住手动选择的深浅色。论文配图支持放大，引用可以复制为 BibTeX。点击头像或页面底部的壁纸链接可查看原来的个人壁纸。

页面结构参考 [Rongsheng Wang 的学术主页](https://github.com/w-r-s/w-r-s.github.io)。本站的[秦岭日夜背景](assets/qinling.md)分别为横屏和竖屏设计，滚动时保持固定。

## 本地预览

预览和导出只需要 Python 3.10 至 3.13。

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

**macOS 和 Linux**

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/python app.py
```

打开 [本地主页](http://localhost:5000) 或 [Star 趋势](http://localhost:5000/#github)。下文的 `python` 指虚拟环境里的解释器。

## 更新内容

| 内容 | 修改位置 |
| --- | --- |
| 中英文简介 | [Introduction.zh.md](content/Introduction.zh.md) 和 [Introduction.md](content/Introduction.md) |
| 联系方式、动态、论文、教育、实习、项目说明、工具箱和主题 | [content/profile.json](content/profile.json) |
| 页面布局、通用组件、论文与开源项目 | [templates/](templates/) |
| 页面样式、字体和图标映射 | [public/styles.css](public/styles.css) |
| 语言切换、导航、Star 图表、图片查看和复制 | [public/homepage.js](public/homepage.js) |
| 可编辑的头像和个人壁纸原图 | [assets/source/](assets/source/) |
| 页面使用的 WebP 图片与字体 | [public/media/](public/media/) 和 [public/fonts/](public/fonts/) |
| 自动生成的 GitHub 数据 | [content/github_stats.json](content/github_stats.json) |

[profile.json](content/profile.json) 是唯一的个人配置文件。修改后重新启动 Flask 或重新导出静态页面。

- `github_url` 决定页眉的账号和统计来源。学术署名使用 `name`，可选的 `name_zh` 显示在英文姓名旁。页脚日期由 `updated` 控制。
- `news` 只记录论文发布和教育、实习等经历，按月份倒序排列。中英文正文支持 Markdown，超过四条时可展开。课程资料和教学仓库在开源项目区展示。
- `selected_articles` 的作者顺序、日期和 arXiv 信息同时用于页面与 BibTeX。动态可以用论文的 `id` 作为页内链接。配图使用 `public/media/` 下的 `{figure}.webp` 和 `{figure}-preview.webp`。
- `featured_projects` 指定首批项目及顺序。项目中英文说明在 `project_descriptions` 中修改。若更换了尚未收录的项目，请刷新快照。
- `personal` 用于页末的个人随笔。`toolkit` 每组有两个语言的标题和一份共享工具列表。

样式写在一份 CSS 文件中，无需编译。更换头像或个人壁纸时，在 [assets/source/](assets/source/) 保留原图，再更新 [avatar.webp](public/media/avatar.webp) 或 [background.webp](public/media/background.webp)。Flask 会把旧的根路径重定向到新地址。静态页面直接引用新路径。

## GitHub 数据

[开源项目](templates/projects.html)上方显示所有公开仓库当前获得的 Star 总数、最新月份的新增数和累计曲线。鼠标悬停、触摸或聚焦后使用方向键都可以查看历史月份。图表支持近半年、近一年和全部时间。旁边列出收录项目中 Star 最多的三个仓库。

[刷新脚本](scripts/update_github_stats.py)将当前保留的 Star 按 `starred_at` 的 UTC 月份汇总。因此，取消 Star 后，刷新会相应调整历史月份。最后一个月只统计到快照生成时。没有新增记录的月份沿用上月累计数。仓库列表最多收录 12 个项目，排除个人资料仓库、本站、归档仓库和 fork。

```bash
python scripts/update_github_stats.py
```

[GitHub Actions](.github/workflows/update-github-stats.yml) 每六小时执行一次，也可手动运行。请求失败或数量不符时，脚本保留已有快照。刷新数据不变时不会改写时间戳。Flask 和静态导出优先使用匹配账号的本地快照，缺失时再请求 GitHub。

可通过 `GH_TOKEN` 或 `GITHUB_TOKEN` 提供凭据。本地也支持根目录的 `github_token.txt`，已从 Git、Vercel 和 Docker 构建上下文排除。请勿将凭据写入公开配置。

## 测试和部署

```bash
python -m unittest discover -s tests -v
python app.py generate_static
```

- **静态站点**可将 `static_build/` 的完整内容发布到 GitHub Pages 等服务。导出使用相对路径，支持子目录部署。导出时先在临时目录生成完整页面和资源，准备成功后再更新站点。重复导出会清理输出目录顶层及 `media/`、`fonts/` 下已从 `public/` 移除的样式、脚本、图片和字体。`CNAME`、`.nojekyll` 等托管配置会保留。需要长期发布的自定义资源请放在 `public/`。
- **Vercel** 使用 [api/index.py](api/index.py) 和 [vercel.json](vercel.json)。首页可在 CDN 缓存一小时，带版本号的资源和带哈希的字体支持长期缓存。
- **Docker** 使用 [Dockerfile](Dockerfile)。在项目根目录运行 `docker build -t personal-homepage .` 和 `docker run --rm -p 5000:5000 personal-homepage`。
- **Bash** 用户还可以运行 `bash scripts/deploy.sh help` 查看[辅助脚本](scripts/deploy.sh)的安装、启动和构建命令。

## 维护 Python 依赖

在 [pyproject.toml](pyproject.toml) 中修改依赖，用 uv 更新 [uv.lock](uv.lock)，再导出 pip、Docker 和自动更新任务使用的 [requirements.txt](requirements.txt)。普通预览和静态导出无需安装 uv。

```bash
uv lock
uv export --offline --locked --no-dev --no-emit-project --no-hashes --no-annotate --output-file requirements.txt
```

## 许可证

项目代码采用 [MIT License](LICENSE)。字体、论文配图和机构标志的来源见[字体许可](public/fonts/NOTICE.md)及[图片说明](public/media/NOTICE.md)。
