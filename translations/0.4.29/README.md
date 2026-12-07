# 版本覆盖目录

`translations/<版本>/` 用来放「只对某个 LM Studio 版本生效」的译文，优先级高于 `common/`。

什么时候放这里：

- 新版本改写了某条英文原文（旧译文对不上），需要该版本单独覆盖；
- 新版本新增了界面文案，且不打算回溯到旧版本（放 common 也无害，只是多几个用不到的键）。

命名规则：

- 目录名取 app 版本去掉 build 号：`0.4.29+2` → `translations/0.4.29/`
- 文件名随意，按数字排序加载，常用 `zh_ver.json`
- 语言包缺失键仍写在 `zh_i18n.json`（`{"namespace": {"key": "译文"}}` 结构）

示例：

```json
{
  "Engine Override": "引擎覆盖",
  "Splash Drafter": "Splash 草稿模型"
}
```