# LM Studio 简体中文汉化

为 [LM Studio](https://lmstudio.ai) 桌面客户端提供完整的中文界面补丁。

> 本仓库**不包含、也不再分发 LM Studio 的任何代码**。发布物只有补丁脚本和我们自己编写的译文词典，
> 由用户在自己机器上对已安装的 LM Studio 就地打补丁。

## 为什么需要它

LM Studio 官方虽然内置 `简体中文 (Beta)`，但覆盖很不完整：

- 官方语言包本身缺 ~94 条词条（推理预算、上下文检查点、模型加载护栏、REST API 说明等）；
- 界面里另有 **1800+ 条文案直接硬编码在打包后的 JS 里**，完全不经过 i18n，官方永远不会翻。

本补丁补齐语言包，并按展示位置替换硬编码文案，同时保持品牌名、模型名、运行时数据原样。

## 支持版本

见 [docs/versions.md](docs/versions.md) 或 [versions.json](versions.json)。

| LM Studio | 平台 | 说明 |
| --- | --- | --- |
| 0.4.28+2 | win32-x64 | 已适配 |
| 0.4.29+2 | win32-x64 / darwin-arm64 / linux-x64 | 已适配 |

> LM Studio 每次发版都会重排打包模块 id，补丁通过动态定位语言包模块来适配，但仍需在真实安装包上验证。
> 每个版本的构建都会记录原版与补丁后的 bundle SHA-256，应用前可比对。

## 使用

### 方式一：下载 Release 里的汉化包

1. 到 [Releases](../../releases) 下载对应版本的 `lmstudio-zh-<版本>.zip`
2. 解压到任意目录（**不要放进 LM Studio 安装目录**，升级会被清空）
3. 需要 Python 3.9+，然后：
   - Windows：双击 `应用汉化.cmd`
   - macOS / Linux：`python3 patch_zh.py`
4. 恢复原版：`还原原版.cmd` 或 `python3 patch_zh.py --restore`

补丁会自动定位安装目录（Windows 读 `%USERPROFILE%\.lmstudio\.internal\app-install-location.json`，
macOS 读 `/Applications/LM Studio.app`），也可手动指定：

```bash
python3 patch_zh.py --install "/Applications/LM Studio.app"
python3 patch_zh.py --install "D:\software\lmstudio\LM Studio"
```

### 方式二：直接用仓库源码

```bash
git clone https://github.com/lingview/lmstudio-zh-path.git
cd lmstudio-zh-path
python src/patch_zh.py --install "<安装目录>"
```

## 工作原理

```
src/lsmod.py        定位安装目录；动态找到 webpack 里的 EnglishStrings / ChineseCNStrings 模块
src/patch_zh.py     ① 往 zh_CN 语言包 JSON 里补缺失键  ② 替换展示位硬编码文案
src/verify.py       断言官方语言包 0 缺失（CI 闸门）
src/scan.py         统计仍为英文的展示位文案（覆盖率报告）
translations/       译文词典：common 通用 + <版本> 覆盖
```

替换只发生在展示位置：`children` / `placeholder` / `title` / `label` / `description` / `tooltip` /
`aria-label` / `*Label` / `*Title` 等，以及少量固定的整串（导航数组、相对时间模板、Copy 按钮常量）。
不改路由、类名、枚举、业务逻辑；内置文档正文与模型元数据保持英文。

## 新增一个 LM Studio 版本

1. 取安装包 tag（如 `0.4.30-1`），在 Actions 里运行：

   ```bash
   gh workflow run build-pack.yml -f version=0.4.30-1 -f platforms=win,mac,linux
   ```

2. 构建会下载官方安装包 → 在解包目录上打补丁 → `node --check` → 校验 i18n → 统计覆盖率，
   全部通过后生成 `lmstudio-zh-0.4.30_1.zip`、更新 `versions.json` 并创建 Release。

3. 若覆盖率下降，按 Job Summary 里的「残余英文」补充 `translations/0.4.30/zh_ver.json` 后重跑。

## CI

| workflow | 触发 | 作用 |
| --- | --- | --- |
| `lint.yml` | push / PR | 词典 JSON 校验、占位符守恒、python 编译、workflow 语法 |
| `build-pack.yml` | 手动 / `v*` tag | 三平台下载官方包 → 打补丁 → 校验 → 打包 → Release + 更新版本矩阵 |
| `upstream-reminder.yml` | 每月 1/15 日 | 无公开版本接口，定时开 issue 提醒人工检查新版本 |

构建矩阵使用 `actions/cache` 缓存安装包（win ~654MB / mac ~690MB / linux ~1.09GB），
重复构建同一版本无需重新下载。

## 免责声明

本项目仅修改你本机已安装的 LM Studio 前端资源，用于个人使用的中文化；
LM Studio 及其相关商标归 Element Labs Inc. 所有。补丁可能随版本更新失效，
升级后重新运行即可（工具放在安装目录之外，不会被升级删除）。