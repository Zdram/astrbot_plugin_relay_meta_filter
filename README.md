# AstrBot 中转元数据过滤器

部分 OpenAI 兼容中转会把模型的结束状态放进聊天正文。例如：

```text
finishReason: STOP
finishMessage: Model generated function call(s).
```

这个插件会在 AstrBot 处理模型回复和发送消息时清除这类状态文字，保留后面的正常回复。启用后自动运行，无需聊天命令、额外依赖或模型 API 密钥。

## 安装

有仓库读取权限的用户可以将本仓库克隆到 AstrBot 的 `data/plugins/astrbot_plugin_relay_meta_filter` 目录，然后在 AstrBot 插件管理中启用。已安装过的实例可重载插件。

如果只在特定机器人或配置文件中遇到问题，可在对应的插件启用范围内开启此插件。
