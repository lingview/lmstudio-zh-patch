# LM Studio 简体中文汉化包

这是一个本地补丁工具，不含 LM Studio 的任何代码，只包含补丁脚本与中文译文。
它在你自己机器上修改已安装的 LM Studio 前端资源。

## 使用方法

1. 需要 Python 3.9+（Windows 若没有，可从 python.org 安装，勾选 "Add to PATH"）
2. Windows：双击 `应用汉化.cmd`
3. macOS / Linux：

   ```bash
   python3 patch_zh.py
   ```

补丁会自动定位 LM Studio 安装目录；也可以手动指定：

```bash
python3 patch_zh.py --install "/Applications/LM Studio.app"
python3 patch_zh.py --install "/home/me/.local/share/LM Studio"
```

## 恢复原版

- Windows：双击 `还原原版.cmd`
- 其他系统：`python3 patch_zh.py --restore`

首次打补丁时会在本目录 `_backup/` 下保存对应版本的原版文件。

## 注意

- **不要把这个目录放进 LM Studio 安装目录**，LM Studio 升级会清空整个安装目录。
- LM Studio 升级后界面会恢复英文，重新运行一次本工具即可。
- `manifest.json` 记录了本包适配的 LM Studio 版本、原版与补丁后文件哈希；
  若版本不一致，补丁仍会尝试应用，但可能漏译新文案。
- 内置文档 / API 参考正文、模型名称与简介、聊天内容不翻译；品牌名保持原文。