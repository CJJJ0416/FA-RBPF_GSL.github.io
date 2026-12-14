# RBM 网站内容管理

后台入口是 [内容管理](https://cjjj0416.github.io/FA-RBPF_GSL.github.io/admin/)。团队动态、个人进展和调研任务的正文与列表资料存放于 `content/`。已有双语网址沿用当前地址。新条目的固定网址标识由小写英文、数字和短横线组成。

## 内容层与发布接口

| 内容 | 后台记录 |
| --- | --- |
| 团队动态 | `content/news/<slug>.json` |
| 个人进展 | `content/individual/<slug>.json` |
| 调研任务 | `content/research/<slug>.json` |

每条记录用同一个 `slug` 保存中文和英文。Decap 表单和代管操作写入同一组记录，配图、GIF 和附件放在网站素材目录。需要新增、修订或撤下内容时，修改对应的后台记录。记录合并到 `main` 后，构建脚本生成中英文详情页、栏目列表和首页数据。

构建时将最近三条动态直接写入首页，浏览器再通过 [`updates.json`](https://cjjj0416.github.io/FA-RBPF_GSL.github.io/updates.json) 刷新已发布的动态。该接口按语言提供日期、分类、标题、摘要和链接，顺序与团队动态列表一致。个人进展或调研任务设为同步并填写动态日期后，由同一条记录生成该栏目内容和首页条目。

交给 Codex 代管时，把素材、要修改的条目和发布意图发给 Codex 即可。要求先审阅时，按草稿或 Pull Request 处理。要求发布时，构建预览并核对中英文和附件，发布后验证详情页及首页。界面、导航结构或交互需求变更时，再调整前端模板。

## 编辑和发布

1. 使用对项目仓库有写权限的 GitHub 账号登录。选择对应栏目，填写中英文标题、列表摘要及正文。
2. 新闻可使用 Markdown 正文、图片或 GIF 区块。原有 Go2 预览、试验表格和其他网页组件位于「原有页面组件」区块。若要编辑调研任务首页，打开调研任务栏目下标识为 `index` 的条目。
3. 若要把个人进展或调研任务同步到最近动态，打开「同步到团队动态及首页」并填写本次动态日期。团队动态栏目发布后直接进入归档。
4. 保存草稿后，Decap 在 GitHub 建立审核分支和 Pull Request。提交审核时查看 GitHub 差异及构建结果，再在 Decap 发布或合并相应 PR。合并到 `main` 后，GitHub Actions 生成并部署中英文网页。首页打开或重新获得焦点时读取最新动态接口，停留页面时每分钟检查一次。

草稿保存在公开仓库的审核分支中，能访问公开仓库的人也可以看到这些分支。需保密的材料应放在团队的私有工作区。Decap 的待审核状态用于编辑流程。如团队需要由另一人批准才能合并，在 GitHub 对 `main` 启用要求 Pull Request 审批的规则。

[Decap Editorial Workflow](https://decapcms.org/docs/editorial-workflows/) · [GitHub 分支保护](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)

## 接通 Cloudflare Worker 登录

1. 从 [Sveltia CMS Authenticator](https://github.com/sveltia/sveltia-cms-auth#step-1-deploy-this-project-to-cloudflare-workers) 部署 Worker。这一服务兼容 Decap 的 GitHub 登录回调。记下分配的 HTTPS 地址。
2. 在 GitHub 创建并安装 GitHub App。主页填当前后台地址，回调填 Worker 的 HTTPS 地址加 `/callback`。应用仅安装到 `CJJJ0416/FA-RBPF_GSL.github.io`，授予 Contents 和 Pull requests 读写权限，Metadata 保留默认只读。登录使用编辑者自己的 GitHub 账号。
3. 在 Cloudflare Worker 的运行变量中配置 `GITHUB_CLIENT_ID` 和 `ALLOWED_DOMAINS=cjjj0416.github.io`，将 `GITHUB_CLIENT_SECRET` 保存为 Cloudflare Secret。
4. 在 GitHub 仓库的 Actions Variables 设置 `DECAP_OAUTH_BASE_URL`，填 Worker 的 HTTPS 地址本身，并运行 Pages 工作流。部署后先登录，保存一篇草稿、打开对应 PR，再验证合并后首页能显示新条目。

变量尚未配置时，后台会显示登录等待接入的状态。按上述方式运行，App 密钥只供 Worker 在服务端使用。

[Authenticator 的 GitHub App 与 Worker 配置](https://github.com/sveltia/sveltia-cms-auth#how-to-use-it)

## 本地构建

```bash
python3 -m pip install -r tools/requirements-site.txt
python3 tools/build_site.py --output /tmp/rbm-site-preview
python3 -m http.server 8080 --bind 127.0.0.1 --directory /tmp/rbm-site-preview
```

输出目录应为空。访问 `http://localhost:8080/` 查看构建结果。要测试本地的编辑表单，可加 `--local-cms` 重新构建到空目录，并在仓库根目录的另一个终端启动 `npx decap-server`。编辑数据会直接写回当前工作区，GitHub 的草稿和审核流程由线上 GitHub 后端提供。

[Decap 本地代理文档](https://decapcms.org/docs/decap-proxy/)
