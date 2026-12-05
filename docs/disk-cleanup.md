# 老机器挤空间：实测清单

一台同时装着 Windows 和 Linux 的老机器，Linux 侧根分区 42% 已用，
一轮清理腾出约 1.8 GB。按“收益/风险”排序：

| 操作 | 释放 | 风险 |
|---|---|---|
| `apt-get clean` | 520 MB | 无 |
| `journalctl --vacuum-size=100M` | 81 MB | 丢旧日志 |
| 清浏览器缓存（只删 `~/.cache/{mozilla,google-chrome}`） | 900 MB | 丢缓存，不丢书签/配置 |
| 删旧内核，保留运行中 + 一个回退版本 | ~200 MB | 回退版本务必留一个 |
| `docker system prune` | 视情况 | 会删停止的容器，先 `docker ps -a` |

**不要动**：`/var/lib/dpkg`、`/boot` 里正在用的内核、`~/.config`、交换分区。

## 盘符先认清

双系统机器上 `lsblk -f` 是第一步：NTFS 的系统盘、ext4 的数据盘、
swap 分区要分清。**Windows 的 C 盘不要从 Linux 侧挂载着清理**，
容易把 hiberfil / 快速启动状态搞坏。

## 顺序

1. `df -h` 找满的那个分区
2. `du -x -d1 / | sort -h` 找大头
3. 只清“可再生”的东西（缓存、日志、包缓存）
4. 清完 `df -h` 复核，把数字记下来（下次不用重新摸索）
