# 把一个静态站点跑成 Tor v3 洋葱服务

目标：一个只有几行 HTML 的站点，通过 `.onion` 地址访问，不暴露来源 IP。

## 目录与权限

Tor 对隐藏服务目录的权限很挑，错一位就拒绝启动：

```bash
HS=/var/lib/tor/site/<address>.onion
chown -R debian-tor:debian-tor "$HS"
chmod 700 "$HS"
chmod 600 "$HS/hs_ed25519_secret_key"
```

`/etc/tor/torrc`：

```
HiddenServiceDir /var/lib/tor/site/<address>.onion
HiddenServicePort 80 127.0.0.1:8080
```

站点本体用任意静态服务器挂在 `127.0.0.1:8080`（**只绑 loopback**，
不要 `0.0.0.0`），`systemctl reload tor` 生效，地址在 `hostname` 文件里。

## 密钥就是身份

`hs_ed25519_secret_key` 丢了，地址就永久消失；泄漏了，别人可以冒充这个站点。
所以：

- **绝不进 git**，`.gitignore` 里写死 `*.onion/`、`hs_ed25519_secret_key`
- 备份用 `age` 或 `gpg` 加密后放离线介质，公钥加密、私钥离线
- 备份包里连 `hostname` 一起打，恢复时不用猜
- 公开文档里只写 `<address>.onion` 占位符

## 常见的两个坑

1. **端口写反**：`HiddenServicePort 80 127.0.0.1:8080` 是“洋葱的 80 → 本地 8080”，
   写成 `8080 80` 会得到一个连不上的服务
2. **`tor` 已经以别的用户跑过**：目录属主对不上时错误信息只写 permission denied，
   先 `ps -o user= -C tor` 确认运行用户

## 验证

```bash
curl --socks5-hostname 127.0.0.1:9050 http://<address>.onion/
```

`--socks5-hostname` 不能省：用 `--socks5` 会让本地解析域名，直接失败。
