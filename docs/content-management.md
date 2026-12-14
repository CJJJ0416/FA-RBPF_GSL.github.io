# RBM 网站内容管理

从网站页脚进入「内容管理」。工作台右上角标明当前环境。显示「本机预览」时可以放心试传，公开网站保持不变。线上发布使用有仓库写权限的 GitHub 账号登录。

## 给 Go2 增加组件后，怎样更新整机

1. 在建模软件里装配好机器人和新增组件，导出一个 **GLB** 文件，包含网格、材质和贴图。也可使用带三角面的 PLY 网格。建议沿用当前模型的 Y 轴朝上、X 轴朝前。请将整机控制在 50 MB 以内。
2. 在工作台点「更新 Go2 模型」，选择「上传新版整机」。填一个便于区分的名称，例如「Go2 + MID-360 + 气体传感器」。
3. 拖动预览检查姿态和组件位置。确认后点「应用到本机」或「发布到网站」。系统自动生成封面，更新中英文首页和机器人平台页，保留原来的 #go2-mid360 链接。
4. 需要回退时，再次打开「更新 Go2 模型」，从下拉列表选择旧版本并应用。

新版整机默认支持旋转、缩放和复位。原版的雷达架特写和保护架开关只适用于原装配。要显示新的保护架，请在导出前把它装到整机上。网页更新只改变网站展示，仿真工程中的装配和传感器外参保持原样。

## 发动态、实验和资料

1. 点「发布动态」「上传实验」或「上传资料」。填写标题，选择类型和日期。摘要留空时会从正文提取。
2. 输入正文，用上方按钮添加小标题、加粗、列表或链接。可上传 JPG、PNG、GIF、WebP、MP4、WebM、PDF 和独立 GLB，单次附件总量上限为 50 MB。可为图片选择封面。
3. 勾选关联方向。一篇实验可以同时出现在导航和机器人平台页。实验、组会和资料也会自动归入对应栏目。上传到文章的 GLB 仅供该文章展示，替换首页整机请用「更新 Go2 模型」。
4. 可勾选「显示在最近动态」「首页精选实验」或「在动态列表置顶」。首页最多显示三条最近动态和三项精选。英文选填，仅填写中文时英文详情页会标明中文内容。
5. 点「保存草稿」或「预览」。草稿含未上传的文件，保存在当前浏览器与站点中。清除站点数据也会清除草稿。
6. 在线上确认发布后，工作台提交到公开仓库。点「查看构建状态」确认部署完成后刷新页面。多人同时修改时，若出现版本冲突，先保留草稿再打开最新版本核对。

## 修改和撤下

在工作台搜索标题并点「编辑」。工作台新建的文章可直接改正文、替换附件或撤下。撤下会把文章存回当前浏览器草稿箱。已上传的文件及 Git 历史仍会保留，请勿上传保密内容。

原有课题页可以改标题、摘要、负责人，补充说明和附件。原来的表格、模型和专用页面组件保留。需要直接修改原组件或通过审核分支提交时，使用「高级编辑器」。指向已有页面的动态只编辑列表信息，正文在对应课题或调研页。

## 维护与本机预览

使用 Python 3.12，在网站目录运行以下命令。

```bash
python3 -m pip install -r tools/requirements-site.txt
python3 tools/preview.py
```

打开 [本机首页](http://127.0.0.1:18262/) 或 [本机工作台](http://127.0.0.1:18262/admin/)。本机发布仅写入临时副本，重启后恢复到工作区版本。按 Ctrl+C 停止。若要保留测试材料，请另存原始文件。

工作台读入构建生成的 `admin/catalog.json`。文章和方向记录在 `content/` 下，整机版本清单为 `content/models/go2.json`，上传文件保存在 `static/uploads/`。工作台将文章或版本清单及新增文件放进同一笔提交，更新前核对原记录版本。线上 GitHub OAuth 登录与 Decap 共用授权服务，令牌仅保存在当前页面内存中。高级编辑器位于 `admin/advanced.html`，使用 Decap 的审核流程。

## 接通 Cloudflare Worker 登录

1. 从 [Sveltia CMS Authenticator](https://github.com/sveltia/sveltia-cms-auth#step-1-deploy-this-project-to-cloudflare-workers) 部署 Worker。这一服务兼容 Decap 的 GitHub 登录回调。记下分配的 HTTPS 地址。
2. 在 GitHub 创建并安装 GitHub App。主页填当前后台地址，回调填 Worker 的 HTTPS 地址加 `/callback`。应用仅安装到 `CJJJ0416/FA-RBPF_GSL.github.io`，授予 Contents 和 Pull requests 读写权限，Metadata 保留默认只读。登录使用编辑者自己的 GitHub 账号。
3. 在 Cloudflare Worker 的运行变量中配置 `GITHUB_CLIENT_ID` 和 `ALLOWED_DOMAINS=cjjj0416.github.io`，将 `GITHUB_CLIENT_SECRET` 保存为 Cloudflare Secret。
4. 在 GitHub 仓库的 Actions Variables 设置 `DECAP_OAUTH_BASE_URL`，填 Worker 的 HTTPS 地址本身，并运行 Pages 工作流。部署后先登录，保存一篇草稿、打开对应 PR，再验证合并后首页能显示新条目。

变量尚未配置时，工作台只支持浏览和本机草稿。按上述方式运行，App 密钥只供 Worker 在服务端使用。

[Authenticator 的 GitHub App 与 Worker 配置](https://github.com/sveltia/sveltia-cms-auth#how-to-use-it)
