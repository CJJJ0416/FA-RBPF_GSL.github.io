# 用 Cloudflare 控制台发布 RBM 网站

公开网站只提供浏览。Cloudflare Pages 的 Direct Upload 接收构建后的整站目录或 ZIP。原来的 GitHub Pages 地址由 GitHub 部署，Cloudflare 发布会得到自己的 `.pages.dev` 地址。

## 第一次发布

1. 打开 [Cloudflare 控制台的 Workers & Pages](https://dash.cloudflare.com/?to=/:account/workers-and-pages)。
2. 进入 **Create application**，切换到 **Pages**，选择 **Get started → Drag and drop your files**。
3. 填写项目名，把构建好的 ZIP 拖进去。ZIP 根目录应包含 `index.html`。选择 **Deploy site**。
4. 打开项目的 `.pages.dev` 地址，检查首页、导航视频和 Go2 三维模型。

以后进入同一个 Pages 项目，在 **Deployments** 里选 **Create a new deployment → Production**，上传新版整站 ZIP。如果要先验收，可选择 **Preview**。[Cloudflare Pages 拖拽上传说明](https://developers.cloudflare.com/pages/get-started/direct-upload/#drag-and-drop)

## 准备新一版内容

文章和研究方向源文件放在 `content/`，Go2 版本记录在 `content/models/go2.json`。调整内容后，在仓库根目录用 Python 3.12 生成整站文件。

```bash
python3 -m pip install -r tools/requirements-site.txt
python3 tools/build_site.py --output _site
python3 tools/check_site.py _site
```

使用一个空的构建目录。Cloudflare Pages 控制台的拖拽限制为 1,000 个文件，每个文件最大 25 MiB。当前原版导航视频超过限制，已为初次包准备压缩版。后续从仓库重新构建时，需要将 `_site/output/group-meeting/assets/navigation-demo.mp4` 换成压缩版再打包。其他超过限制的公开附件可通过 **R2 Object Storage → Bucket → Upload** 上传，再把公开 URL 写入对应页面，重新构建整站。正式对外提供 R2 对象时可绑定自有域名。[Cloudflare Pages 限制](https://developers.cloudflare.com/pages/platform/limits/) · [R2 上传](https://developers.cloudflare.com/r2/objects/upload-objects/) · [R2 公开访问](https://developers.cloudflare.com/r2/buckets/public-buckets/)

从 `_site` 内部压缩文件，确保 ZIP 打开后立即看到 `index.html`、`static/` 和 `output/`。把 ZIP 拖入 Cloudflare 控制台。

## 本机预览

`python3 tools/preview.py` 启动隔离副本。直接打开 [本机预览](http://127.0.0.1:18262/) 或 [本机编辑器](http://127.0.0.1:18262/admin/)。本机编辑仅用于试传，重启会恢复到工作区版本。待发布的源内容需要保存在仓库的 `content/` 和素材目录中，再进行上述构建和上传。
