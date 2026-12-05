# selfhost-notes

自建服务与运维的**方法记录**：不含任何真实的地址、域名、密钥或主机名，
只保留可复用的步骤、参数取值和踩过的坑。

| 文档 | 内容 |
|---|---|
| [docs/onion-service.md](docs/onion-service.md) | 把一个静态站点跑成 Tor v3 洋葱服务：目录权限、密钥保管、发布与回收 |
| [docs/disk-cleanup.md](docs/disk-cleanup.md) | 一台 Win+Linux 双系统的老机器挤空间的实测清单 |
| [docs/lowend-proxy.md](docs/lowend-proxy.md) | 低配机器上跑代理服务的参数取舍（Nice/CPUQuota/MemoryMax） |
| [docs/publish-safely.md](docs/publish-safely.md) | 把本地项目公开前的脱敏流程，附 `scrub.py` |
| [docs/ops-checklist.md](docs/ops-checklist.md) | 换机 / 到期 / 备份 / 密钥的检查清单 |

配套可执行代码在同账号的其他仓库：`mihomo-toolkit`（订阅转服务）、
`pgp-key-qr`（密钥纸质备份）、`cnbase`（二进制转汉字文本）。

## 原则

1. **文档和密钥分开**：文档进仓库，密钥只进加密包 + 离线介质
2. **坐标、地址、账号一律写占位符**（`<host>`、`<token>`），写的时候不心疼，泄漏的时候不慌
3. **每个结论都有实测数字**：没有数字的“感觉更快”不算结论
