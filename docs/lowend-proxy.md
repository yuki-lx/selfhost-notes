# 低配机器跑代理服务：参数取舍

场景：双核 Celeron（无 AVX2）+ 3 GB 内存的老机器，要长期跑一个代理内核。

## 二进制先确认指令集

新版内核常带 AVX2 优化，2013 年前后的 CPU 直接 `Illegal instruction`。
先 `grep -o 'avx2' /proc/cpuinfo | head -1`，没有就用 **compatible** 构建。

## systemd 里温和一点

```ini
[Service]
Nice=19
CPUSchedulingPolicy=idle
IOSchedulingClass=idle
CPUQuota=30%
CPUWeight=10
MemoryHigh=192M
MemoryMax=320M
TasksMax=256
```

- `Nice=19` + `idle` 调度：别人忙的时候让路
- `CPUQuota=30%`：防止某个节点测速把整机拖死
- `MemoryHigh` 先软限、`MemoryMax` 再硬限，比只写 `MemoryMax` 行为更平滑

## 启动别卡在下载

首次启动会去拉 GeoIP / GeoSite 数据库，网络不好就卡住甚至被认为“启动失败”。
提前把 `geoip.metadb`、`geosite.dat` 放到配置目录。

## 探活与重启

不要一探活失败就重启进程：先强制重测节点、切备用组，仍不通才重启。
看门狗 60 s 一次，日志写 `journalctl -u <svc>` 而不是自己 `nohup`。
具体脚本见同账号的 `mihomo-toolkit`。

## 并发没意义

1.7–2 GB 内存上跑两个代理进程只会互相换页。单进程 + 合理的 `url-test`
间隔（120–180 s）足够。
