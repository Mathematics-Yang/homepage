# 主页维护与部署

[在线主页](https://homepage-mathematics-yang.vercel.app/) · [返回仓库首页](../README.md)

[Flask 应用](../app.py)和静态导出共用一套 Jinja 模板。字体、图片和 GitHub 数据快照随仓库提供，预览时无需配置 GitHub 令牌或安装前端构建工具。

## 本地环境

使用 Python 3.10 至 3.13，在仓库根目录创建虚拟环境。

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

打开[本地主页](http://localhost:5000/)。按 `Ctrl+C` 停止预览。

下表中的 `python` 指虚拟环境里的解释器。使用 [Bash 脚本](../scripts/homepage.sh)时，可通过 `PYTHON_BIN` 指定解释器路径。

| 操作 | Python | Bash |
| --- | --- | --- |
| 安装依赖 | `python -m pip install -r requirements.txt` | `bash scripts/homepage.sh install` |
| 本地预览 | `python app.py run` | `bash scripts/homepage.sh run` |
| 运行测试 | `python -m unittest discover -s tests -v` | `bash scripts/homepage.sh test` |
| 导出静态站点 | `python app.py build` | `bash scripts/homepage.sh build` |
| 刷新 GitHub 数据 | `python scripts/update_github_stats.py` | `bash scripts/homepage.sh update-stats` |

`python app.py` 默认启动预览。`python app.py generate_static` 与 `python app.py build` 等效。

## 更新内容

| 内容 | 文件 |
| --- | --- |
| 双语简介 | [introduction.en.md](../content/introduction.en.md) · [introduction.zh.md](../content/introduction.zh.md) |
| 个人资料、论文、动态、经历、项目说明和站点地址 | [content/profile.json](../content/profile.json) |
| 页面结构和组件 | [templates/](../templates/) |
| 样式和交互 | [styles.css](../public/styles.css) · [homepage.js](../public/homepage.js) |
| 头像与个人壁纸原图 | [assets/source/](../assets/source/) |
| 页面使用的图片和字体 | [public/media/](../public/media/) · [public/fonts/](../public/fonts/) |
| 自动生成的 GitHub 快照 | [content/github-stats.json](../content/github-stats.json) |

修改个人资料后，重启 Flask 或重新导出静态站点。

- `site_url` 是对外分享和搜索引擎使用的正式网址。迁移域名时，同步更新 README、本文档和 GitHub 仓库的 Website 字段。
- `github_url` 决定页眉账号和统计来源。`name` 是学术署名，`name_zh` 可补充中文名。`updated` 控制页脚更新日期。
- `news` 按月份倒序收录论文发布和教育、实习等经历。中英文正文支持 Markdown，可用论文的 `id` 作为页内链接。
- `education` 和 `experience` 的 `start`、`end` 使用 `YYYY-MM` 格式。省略 `end` 表示至今，`expected` 用于标记预计结束时间。
- `selected_articles` 中的作者顺序、日期和 arXiv 信息同时用于论文列表和 BibTeX。每篇论文在 `public/media/` 中提供 `{figure}.webp` 和 `{figure}-preview.webp`。
- `featured_projects` 决定优先展示的项目和顺序。`project_descriptions` 保存双语说明。新增项目尚未收录时，运行刷新脚本。
- `personal` 保存页末随笔。`toolkit` 每组包含双语标题和一份共享工具列表。

使用下划线分隔 Python 模块名中的单词，测试文件以 `test_` 开头。双语正文使用 `主题.en.md` 和 `主题.zh.md`。其他自定义文件名使用小写字母和连字符。第三方许可统一命名为 `LICENSE-<名称>.txt`，来源记录在同目录的 `NOTICE.md`。文件名和引用的大小写须一致。

## GitHub 数据

[刷新脚本](../scripts/update_github_stats.py)按 UTC 月份汇总公开仓库中现有 Star 的标记时间。用户取消 Star 后，相应月份的累计值会随下次刷新调整。最新月份只统计到快照生成时。项目列表最多收录 12 个仓库，排除个人资料仓库、本站、已归档仓库和 fork。

[GitHub Actions 工作流](../.github/workflows/update-github-stats.yml)每六小时运行一次，也支持手动触发。请求失败或数量不符时保留原快照，数据不变时保留原时间戳。预览与导出优先读取匹配账号的快照，缺失时再请求 GitHub。需要身份验证时，可通过环境变量 `GH_TOKEN` 或 `GITHUB_TOKEN` 提供凭据。

## 部署

- **Vercel** 使用 [api/index.py](../api/index.py) 和 [vercel.json](../vercel.json)。`includeFiles` 让 Python 函数也能读取 `public/`，用于定位头像和壁纸、预加载字体并计算资源版本。首页可在 CDN 缓存一小时。
- **静态托管**可使用 GitHub Pages 等服务。运行 `python app.py build`，发布 `static_build/` 下的完整内容。资源使用相对路径，支持部署在子目录。
- **Docker** 使用 [Dockerfile](../Dockerfile)。在仓库根目录运行 `docker build -t personal-homepage .`，再执行 `docker run --rm -p 5000:5000 personal-homepage`。

导出先在临时目录生成完整站点，再更新输出目录。重复导出会清理顶层及 `media/`、`fonts/` 下已从 `public/` 移除的样式、脚本、图片和字体，并保留 `CNAME`、`.nojekyll` 等托管配置。长期发布的自定义资源应放入 `public/`。

## 更新依赖

在 [pyproject.toml](../pyproject.toml) 中修改依赖，用 uv 更新 [uv.lock](../uv.lock)，再导出 pip、Docker 和自动更新任务共用的 [requirements.txt](../requirements.txt)。

```bash
uv lock
uv export --offline --locked --no-dev --no-emit-project --no-hashes --no-annotate --output-file requirements.txt
```
